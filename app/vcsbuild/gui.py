"""The window."""
import json
import os
import queue
import sys
import threading
import tkinter as tk
import traceback
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import VERSION, hudpack
from .build import Builder, Cancelled, data_file
from .iso import BuildError

T = dict(
    title='VCS Builder for PS3', head='VCS Builder for PS3',
    sub='Makes an improved image of Grand Theft Auto: Vice City Stories for the PS3, from your own copies. Version %s',
    psp='PSP image', ps2='PS2 image (optional)', out='New image', browse='Browse ...', pack='Texture pack for the HUD, menus and text',
    without='Without a PS2 image: PS2 trails, sharp HUD and text, controls for the DualShock 3, correct lip sync,\nPS2 handling and draw distances, and everything that makes it run faster.',
    full='With a PS2 image also: the PS2 lighting, world, textures, extra missions and sound.',
    auto='Download automatically', zip='Use a zip on this computer', about='About the pack', audio='Sound from the PS2 version',
    cut='Cutscenes (clearer voices, +0.1 GB)', music='Radio and music (slightly clearer, +0.5 GB)', rsx='Show the graphics load on screen (DEBUG.GRAPHICS)',
    size='Size of the new image: about %.1f GB. Free space on that drive: %s.', build='Build', cancel='Cancel', ready='Ready.',
    check='Checking the images ...', texp='Preparing the texture pack ...', textures='Converting the textures ...', convert='Converting ...', write='Writing the new image ...', verify='Checking the new image ...', done='Done.',
    ok='The new image is ready:\n%s\n\nNow make the package with PSP2PS3 (PS3 minis):\n- tick "Sign EBOOT.BIN" (required)\n- choose PSP Remaster\n- use the MINIS2.TXT next to the image', okt='Done', err='It did not work', need='Choose a PSP image and a place for the new one first.', nofile='This file does not exist:\n%s',
    same='The new image must not replace one of the original images.', over='%s already exists. Replace it?', stopq='Stop building? The unfinished image is removed.', stopped='Stopped.', space='There is not enough free space on that drive: %.1f GB is needed.',
    own='This program contains no game files. American, European and German PSP versions work; the American PS2 version is known to work.', iso='ISO images', all='All files', zips='Zip files', bug='An unexpected error occurred. The details below help to find the cause.', disk='Writing failed: %s',
    warn='Please note', go='\n\nContinue?')


def home():
    d = os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~/.config'), 'vcsbuild')
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        return None
    return d


def free(path):
    d = os.path.dirname(os.path.abspath(path)) if path else ''
    try:
        import shutil
        return shutil.disk_usage(d).free if d and os.path.isdir(d) else None
    except OSError:
        return None


class App:
    def __init__(self, root):
        self.root, self.T = root, T
        self.q = queue.Queue()
        self.th = None
        self.halt = threading.Event()
        self.home = home()
        s = {}
        try:
            s = json.load(open(os.path.join(self.home, 'settings.json'), encoding='utf-8'))
        except Exception:
            pass
        root.title(T['title'])
        try:
            root.iconphoto(True, *[tk.PhotoImage(file=data_file('icon%d.png' % k)) for k in (64, 32, 16)])
        except Exception:
            pass
        v = lambda k, d: s.get(k, d) if isinstance(s.get(k, d), type(d)) else d
        self.v = dict(psp=tk.StringVar(value=v('psp', '')), ps2=tk.StringVar(value=v('ps2', '')), out=tk.StringVar(value=v('out', '')), zip=tk.StringVar(value=v('zip', '')),
                      auto=tk.IntVar(value=v('auto', 1)), cut=tk.IntVar(value=v('cut', 1)), music=tk.IntVar(value=v('music', 1)), rsx=tk.IntVar(value=v('rsx', 0)))
        f = ttk.Frame(root, padding=16)
        f.grid(sticky='nsew')
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        f.columnconfigure(1, weight=1)
        big = ttk.Label(f, text=T['head'], font=('Segoe UI', 16, 'bold'))
        big.grid(row=0, column=0, columnspan=3, sticky='w')
        ttk.Label(f, text=T['sub'] % VERSION).grid(row=1, column=0, columnspan=3, sticky='w')
        ttk.Label(f, text=T['own']).grid(row=2, column=0, columnspan=3, sticky='w', pady=(0, 12))
        self.w = []
        for r, (k, cmd) in enumerate((('psp', self.open_psp), ('ps2', self.open_ps2), ('out', self.save_out)), 3):
            ttk.Label(f, text=T[k]).grid(row=r, column=0, sticky='w', padx=(0, 10), pady=3)
            e = ttk.Entry(f, textvariable=self.v[k], width=62)
            e.grid(row=r, column=1, sticky='ew', pady=3)
            b = ttk.Button(f, text=T['browse'], command=cmd)
            b.grid(row=r, column=2, padx=(8, 0), pady=3)
            self.w += [e, b]
        p = ttk.LabelFrame(f, text=T['pack'], padding=8)
        ttk.Label(f, text=T['without'], justify='left').grid(row=6, column=0, columnspan=3, sticky='w', pady=(8, 0))
        ttk.Label(f, text=T['full']).grid(row=7, column=0, columnspan=3, sticky='w', pady=(0, 4))
        p.grid(row=8, column=0, columnspan=3, sticky='ew', pady=(10, 4))
        p.columnconfigure(1, weight=1)
        a = ttk.Radiobutton(p, text=T['auto'], variable=self.v['auto'], value=1, command=self.show)
        a.grid(row=0, column=0, sticky='w')
        l = ttk.Button(p, text=T['about'], command=lambda: webbrowser.open(hudpack.PAGE))
        l.grid(row=0, column=2, sticky='e')
        z = ttk.Radiobutton(p, text=T['zip'], variable=self.v['auto'], value=0, command=self.show)
        z.grid(row=1, column=0, sticky='w')
        self.ze = ttk.Entry(p, textvariable=self.v['zip'])
        self.ze.grid(row=1, column=1, sticky='ew', padx=(8, 0))
        self.zb = ttk.Button(p, text=T['browse'], command=self.open_zip)
        self.zb.grid(row=1, column=2, padx=(8, 0))
        g = ttk.LabelFrame(f, text=T['audio'], padding=8)
        g.grid(row=9, column=0, columnspan=3, sticky='ew', pady=4)
        c1 = ttk.Checkbutton(g, text=T['cut'], variable=self.v['cut'], command=self.show)
        c1.grid(sticky='w')
        c2 = ttk.Checkbutton(g, text=T['music'], variable=self.v['music'], command=self.show)
        c2.grid(sticky='w')
        c3 = ttk.Checkbutton(f, text=T['rsx'], variable=self.v['rsx'])
        c3.grid(row=10, column=0, columnspan=3, sticky='w', pady=(4, 0))
        self.w += [a, z, c3]
        self.two = [c1, c2]
        self.size = ttk.Label(f)
        self.size.grid(row=11, column=0, columnspan=3, sticky='w', pady=(8, 8))
        self.bar = ttk.Progressbar(f, maximum=1000)
        self.bar.grid(row=12, column=0, columnspan=2, sticky='ew')
        self.go = ttk.Button(f, text=T['build'], command=self.start, default='active')
        self.go.grid(row=12, column=2, padx=(8, 0), sticky='ew')
        self.state = ttk.Label(f, text=T['ready'])
        self.state.grid(row=13, column=0, columnspan=3, sticky='w', pady=(4, 6))
        h = ttk.Frame(f)
        h.grid(row=14, column=0, columnspan=3, sticky='nsew')
        f.rowconfigure(14, weight=1)
        h.columnconfigure(0, weight=1)
        h.rowconfigure(0, weight=1)
        self.txt = tk.Text(h, height=9, wrap='word', state='disabled', relief='solid', borderwidth=1, font=('Consolas', 9))
        self.txt.grid(row=0, column=0, sticky='nsew')
        y = ttk.Scrollbar(h, command=self.txt.yview)
        y.grid(row=0, column=1, sticky='ns')
        self.txt['yscrollcommand'] = y.set
        for k in ('out', 'ps2'):
            self.v[k].trace_add('write', lambda *_: self.show())
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.show()
        root.update_idletasks()
        root.minsize(root.winfo_reqwidth(), root.winfo_reqheight())

    # ---- small things
    def show(self):
        on = not self.v['auto'].get() and not self.th
        for w in (self.ze, self.zb):
            w.state(['!disabled'] if on else ['disabled'])
        on = bool(self.v['ps2'].get().strip()) and not self.th
        for w in self.two:
            w.state(['!disabled'] if on else ['disabled'])
        n = free(self.v['out'].get())
        self.size['text'] = self.T['size'] % (self.need() / 1e9, '%.1f GB' % (n / 1e9) if n is not None else '-')

    def need(self):
        if not self.v['ps2'].get().strip():
            return 1.09e9
        return 1.13e9 + (.12e9 if self.v['cut'].get() else 0) + (.53e9 if self.v['music'].get() else 0)

    def pick(self, k, kind):
        d = os.path.dirname(self.v[k].get())
        p = filedialog.askopenfilename(parent=self.root, initialdir=d or None, filetypes=[kind, (self.T['all'], '*.*')])
        if p:
            self.v[k].set(os.path.normpath(p))
        return p

    def open_psp(self):
        p = self.pick('psp', (self.T['iso'], '*.iso'))
        if p and not self.v['out'].get():
            self.v['out'].set(os.path.normpath(os.path.join(os.path.dirname(p), 'NP.ISO')))

    def open_ps2(self):
        self.pick('ps2', (self.T['iso'], '*.iso'))

    def open_zip(self):
        self.pick('zip', (self.T['zips'], '*.zip'))

    def save_out(self):
        o = self.v['out'].get()
        p = filedialog.asksaveasfilename(parent=self.root, initialdir=os.path.dirname(o) or None, initialfile=os.path.basename(o) or 'NP.ISO', defaultextension='.iso',
                                         confirmoverwrite=False, filetypes=[(self.T['iso'], '*.iso')])
        if p:
            self.v['out'].set(os.path.normpath(p))

    def say(self, s):
        self.txt['state'] = 'normal'
        self.txt.insert('end', s + '\n')
        self.txt.see('end')
        self.txt['state'] = 'disabled'

    # ---- building
    def start(self):
        T = self.T
        if self.th:
            if messagebox.askyesno(T['cancel'], T['stopq'], parent=self.root):
                self.halt.set()
            return
        psp, ps2, out = (self.v[k].get().strip().strip('"') for k in ('psp', 'ps2', 'out'))
        zp = None if self.v['auto'].get() else self.v['zip'].get().strip().strip('"')
        if not psp or not out or zp == '':
            messagebox.showwarning(T['title'], T['need'], parent=self.root)
            return
        for x in (psp, ps2, zp):
            if x and not os.path.isfile(x):
                messagebox.showwarning(T['title'], T['nofile'] % x, parent=self.root)
                return
        if not os.path.isdir(os.path.dirname(os.path.abspath(out))):
            messagebox.showwarning(T['title'], T['nofile'] % os.path.dirname(os.path.abspath(out)), parent=self.root)
            return
        same = lambda a, b: os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
        if same(out, psp) or ps2 and same(out, ps2):
            messagebox.showwarning(T['title'], T['same'], parent=self.root)
            return
        n = free(out)
        have = os.path.getsize(out) if os.path.isfile(out) else 0
        if n is not None and n + have < self.need() * 1.03:
            messagebox.showwarning(T['title'], T['space'] % (self.need() * 1.03 / 1e9), parent=self.root)
            return
        if have and not messagebox.askyesno(T['title'], T['over'] % out, parent=self.root):
            return
        self.save()
        self.halt.clear()
        self.txt['state'] = 'normal'
        self.txt.delete('1.0', 'end')
        self.txt['state'] = 'disabled'
        for w in self.w:
            w.state(['disabled'])
        self.go['text'] = T['cancel']
        b = Builder(psp, ps2 or None, out, pack=zp, cut=bool(self.v['cut'].get()), music=bool(self.v['music'].get()), debug=bool(self.v['rsx'].get()),
                    log=lambda s: self.q.put(('log', s)), progress=lambda f, t: self.q.put(('bar', f, t)), stop=self.halt.is_set,
                    cache=os.path.join(self.home, 'texturepack.zip') if self.home else None, confirm=self.ask)

        def work():
            try:
                b.run()
                self.q.put(('ok', out))
            except Cancelled:
                self.q.put(('stop',))
            except BuildError as e:
                self.q.put(('err', str(e)))
            except OSError as e:
                self.q.put(('err', T['disk'] % e))
            except Exception:
                self.q.put(('bug', traceback.format_exc()))
        self.th = threading.Thread(target=work, daemon=True)
        self.th.start()
        self.show()
        self.poll()

    def ask(self, warnings):
        """called from the building thread: shows the warnings and waits for the answer"""
        a = {}
        e = threading.Event()
        self.q.put(('ask', warnings, a, e))
        while not e.wait(.2):
            if self.halt.is_set():
                return False
        return a['go']

    def poll(self):
        T = self.T
        end = None
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == 'log':
                    self.say(m[1])
                elif m[0] == 'ask':
                    m[2]['go'] = messagebox.askyesno(T['warn'], '\n\n'.join(m[1]) + T['go'], icon='warning', parent=self.root)
                    m[3].set()
                elif m[0] == 'bar':
                    self.bar['value'] = m[1] * 1000
                    self.state['text'] = T.get({'pack': 'texp'}.get(m[2], m[2]), self.state['text'])
                else:
                    end = m
        except queue.Empty:
            pass
        if not end:
            self.root.after(80, self.poll)
            return
        self.th = None
        for w in self.w:
            w.state(['!disabled'])
        self.go['text'] = T['build']
        self.show()
        if end[0] == 'ok':
            self.state['text'] = T['done']
            messagebox.showinfo(T['okt'], T['ok'] % end[1], parent=self.root)
            return
        self.bar['value'] = 0
        self.state['text'] = T['stopped'] if end[0] == 'stop' else T['err'] + '.'
        if end[0] == 'stop':
            return
        self.say('')
        self.say(end[1])
        messagebox.showerror(T['err'], T['bug'] if end[0] == 'bug' else end[1], parent=self.root)

    def save(self):
        try:
            json.dump({k: v.get() for k, v in self.v.items()}, open(os.path.join(self.home, 'settings.json'), 'w', encoding='utf-8'))
        except Exception:
            pass

    def close(self):
        if self.th:
            if not messagebox.askyesno(self.T['cancel'], self.T['stopq'], parent=self.root):
                return
            self.halt.set()
            self.th.join(15)
        self.save()
        self.root.destroy()


def main():
    if sys.platform == 'win32':
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    try:
        ttk.Style().theme_use('vista' if sys.platform == 'win32' else 'clam')
    except tk.TclError:
        pass
    App(root)
    root.mainloop()
