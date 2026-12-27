"""The build itself: checks both images, makes the new files and writes the new PSP image."""
import bz2
import hashlib
import json
import lzma
import os
import struct
import sys
import zlib

import numpy as np

from . import convert, delta, gxt, hudpack
from .iso import BuildError, Iso, write_iso

RUN = 'PSP_GAME/USRDIR/RUNDATA/'
AUD = 'PSP_GAME/USRDIR/AUDIO/'
PAD = 'PSP_GAME/USRDIR/SMALLPAD.DAT'
UNUSED = ('PSP_GAME/SYSDIR/UPDATE/DATA.BIN', 'PSP_GAME/SYSDIR/UPDATE/EBOOT.BIN')       # firmware update for a real PSP
BOOT = 'PSP_GAME/SYSDIR/BOOT.BIN'
# PS3 minis (PSP2PS3) accepts 1,734,240 KB, after signing. Signing appends EBOOT.BIN again (always 10,481,216 bytes) and an empty OPNSSMP.BIN.
SIGNED = 5119 * 2048
LIMIT = 1734240 * 1024 - SIGNED
STATIONS = ['FLASH', 'VROCK', 'PARADISE', 'VCPR', 'VCFL', 'WAVE_AM', 'FRESH', 'ESPANT', 'EMOTION', 'CITY']
LANGUAGES = {'ENGLISH': ('ENGLISH.GXT', 'AMERICAN.GXT'), 'FRENCH': ('FRENCH.GXT',), 'GERMAN': ('GERMAN.GXT',), 'ITALIAN': ('ITALIAN.GXT',), 'SPANISH': ('SPANISH.GXT',)}
SAME = .5                                                       # a changed file is used when at least this part of it is as expected
SKIP = 29                                                       # the PS2 streams start this many samples earlier


class Cancelled(Exception):
    pass


def data_file(name):
    base = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, 'data', name)


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def inflate(b):
    try:
        return zlib.decompressobj(15 if b[0] == 0x78 else 31).decompress(b)
    except zlib.error:
        raise BuildError('a compressed file on the disc is damaged')


def bspatch(d, p):
    """BSDIFF40: the European or German executable -> the American one"""
    a, b, n = struct.unpack_from('<3q', p, 8)
    ctl = np.frombuffer(bz2.decompress(p[32:32 + a]), '<i8').reshape(-1, 3)
    dif = np.frombuffer(bz2.decompress(p[32 + a:32 + a + b]), np.uint8)
    ext = bz2.decompress(p[32 + a + b:])
    d = np.frombuffer(d, np.uint8)
    o = bytearray()
    x = y = at = 0
    for t in ctl.tolist():
        q = [v if v >= 0 else -(v & (1 << 63) - 1) for v in t]                  # sign and size apart
        o += (d[at:at + q[0]] + dif[x:x + q[0]]).tobytes() + ext[y:y + q[1]]
        x += q[0]
        y += q[1]
        at += q[0] + q[2]
    if len(o) != n:
        raise ValueError
    return bytes(o)


def pack_stream(d, total):
    """PS2 .VB -> stream for the new player. Lossless: only the empty flag byte of every frame and a second, equal channel go"""
    n = len(d) // 16384
    a = np.frombuffer(d, np.uint8, n * 16384).reshape(n, 2, 512, 16)
    if a[..., 1].any() or (a[..., 0] & 15).max() > 12 or (a[..., 0] >> 4).max() > 4:
        raise ValueError
    mono = bool((a[:, 0] == a[:, 1]).all())
    if mono:
        a = a[:, :1]
    body = np.concatenate([a[..., :1], a[..., 2:]], -1).tobytes()
    length = (n * 14336 - SKIP) * 441 // 320
    return struct.pack('<4s4I', b'VB39', len(body), min(total, length) if total else length, 1 if mono else 2, SKIP).ljust(2048, b'\0') + body


def at3_length(d):
    j = d.find(b'fact', 0, 400)
    return struct.unpack_from('<I', d, j + 8)[0] if j > 0 else 0


class Builder:
    """psp: the PSP image; ps2: the PS2 image or None. confirm(list of warnings) -> go on or not"""

    def __init__(self, psp, ps2, out, pack=None, cut=True, music=True, debug=False, log=print, progress=None, stop=None, cache=None, confirm=None):
        self.o = dict(psp=psp, ps2=ps2, out=out, pack=pack, cut=cut, music=music, debug=debug, cache=cache)
        self.log, self.stop = log, stop
        self.progress = progress or (lambda f, t: None)
        self.confirm = confirm or (lambda w: True)
        self.kept = {}
        self.state = {}
        self.sums = {}

    def tick(self):
        if self.stop and self.stop():
            raise Cancelled()

    # ---- sources
    def open_exe(self):
        """the executable, decrypted and brought to the American release -> (content or None, release)"""
        rel = self.meta['releases']
        for name in ('PSP_GAME/SYSDIR/EBOOT.BIN', 'PSP_GAME/SYSDIR/BOOT.BIN'):
            if not self.psp.find(name):
                continue
            d = self.psp.file(name)
            tries = []
            if d[:4] == b'\x7fELF':                              # decrypted already
                tries = [(r, d) for r in rel]
            elif d[:4] == b'~PSP':
                n = struct.unpack_from('<I', d, 0x28)[0]
                b = d[0x150:]
                for r in rel:
                    if r['size'] == n:
                        x = convert.aes_cbc_decrypt(bytes.fromhex(r['key']), b[:len(b) // 16 * 16])
                        if x[:4] == b'\x7fELF':
                            tries.append((r, x))
            tries = [(r, x[:r['size']].ljust(r['size'], b'\0')) for r, x in tries]
            tries.sort(key=lambda t: sha1(t[1]) != t[0]['sha1'])            # an exact one first
            best = None
            for r, x in tries:
                exact = sha1(x) == r['sha1']
                if r['id'] != 'ULUS10160':
                    try:
                        x = bspatch(x, open(data_file(r['id'] + '.bsdiff'), 'rb').read())
                    except ValueError:
                        continue
                if exact:
                    return x, r
                q = self.likeness('eboot', x)
                if q >= SAME and (not best or q > best[0]):
                    best = q, x, r
            if best:
                return best[1], best[2]
        return None, None

    def likeness(self, k, d):
        """which part of a file is as in the original release, in blocks"""
        size, _, bs, at = self.meta['sources'][k][3:7]
        n = (size + bs - 1) // bs
        want = self.crc[at:at + n]
        return sum(zlib.crc32(d[i * bs:min((i + 1) * bs, size)]) == int(want[i]) for i in range(n)) / n

    def check(self, k):
        """ok, changed (usable), other (not usable) or missing; the content is kept, the very large ones stay on the disk"""
        if k in self.state:
            return self.state[k]
        disc, path, how, size, want = self.meta['sources'][k][:5]
        iso = self.psp if disc == 'psp' else self.ps2
        st = 'missing'
        d = None
        if k == 'eboot':
            d, self.release = self.open_exe()
            st = 'other' if d is None else 'ok' if sha1(d) == want else 'changed'
        elif iso and iso.find(path):
            st = 'other'
            try:
                d = iso.view(path) if size > 60 << 20 and not how else iso.file(path)
                if how == 'z':
                    d = inflate(d)
                if len(d) == size and sha1(d) == want:
                    st = 'ok'
                elif self.likeness(k, d) >= SAME:
                    st = 'changed'
                    d = bytes(d[:size]).ljust(size, b'\0')
            except BuildError:
                pass
        self.tick()
        self.state[k] = st
        self.kept[k] = d if st in ('ok', 'changed') else None
        return st

    def usable(self, ks):
        return all([self.check(k) in ('ok', 'changed') for k in ks])

    def source(self, k):
        if k == '*':
            if k not in self.kept:
                self.kept[k] = self.derive()
            return self.kept[k]
        self.check(k)
        return self.kept[k]

    def derive(self):
        r = self.meta['derive']
        o = bytearray()
        for i, (s, at, w, h, dep, q, sw, mk) in enumerate(r['tex']):
            b = bytes(self.source(s)[at:at + q + (4 << dep)])
            ix, c = convert.ps2_texture(b[:w * h * dep // 8], b[q:], w, h, dep, sw, mk)
            x = convert.psp_texture(ix, c, 4 if mk == 2 else dep)
            o += x + bytes(-len(x) % 16)
            if not i & 31:
                self.tick()
                self.progress(.07 + .05 * i / len(r['tex']), 'textures')
        for s, at in r['vif']:
            o += convert.weave(bytes(self.source(s)[at:at + 4096]), 0)
        g = self.source('gta2')
        for pa, use in r['scaled']:
            pa = np.array(pa, '<f8').tobytes()
            for at in use:
                o += convert.weave(g, at, pa)
        for at in r['vif2']:
            o += convert.weave(g, at)
        size, want = self.meta['derived']
        if len(o) != size or (sha1(o) != want and not self.changed('ps2')):
            raise ValueError('converting the PS2 data gave a different result')
        return bytes(o)

    def changed(self, disc):
        return any(v == 'changed' and self.meta['sources'][k][0] == disc for k, v in self.state.items())

    # ---- targets
    def target(self, i):
        f = self.meta['files'][i]
        kinds, lens, srcs, own_at = self.scripts[i]
        d, _ = delta.apply(kinds, lens, srcs, self.own, own_at, f['size'], [self.source(k) for k in f['src']], self.tick)
        if sha1(d) != f['sha1'] and all(self.state.get(k) == 'ok' for k in f['src'] if k != '*') and not ('*' in f['src'] and self.changed('ps2')):
            raise BuildError('%s did not come out right. Please report this together with the log.' % f['path'])
        if f['how'] == 'z':
            d = zlib.compress(d, 9)
        return self.note(f['path'], d)

    def note(self, path, d):
        self.sums[path] = (len(d), sha1(d))
        self.log('  ' + path.split('USRDIR/')[-1])
        return d

    def stream(self, vb, path, at3):
        return self.note(path, pack_stream(self.ps2.file(vb), at3_length(at3) if at3 else 0))

    # ---- all steps
    def run(self):
        o = self.o
        self.psp = self.ps2 = None
        try:
            return self._run(o)
        finally:
            self.kept = {}
            for i in (self.psp, self.ps2):
                if i:
                    i.close()

    def load(self):
        b = open(data_file('recipe.bin'), 'rb').read()
        r = lzma.decompress(b[8:])
        a, c, n, m = struct.unpack_from('<4I', r, 0)
        self.meta = json.loads(r[16:16 + a])
        self.own = r[16 + a + c:16 + a + c + n]
        self.crc = np.frombuffer(r, '<u4', m // 4, 16 + a + c + n)
        at = 16 + a
        self.scripts = []
        own = 0
        for f in self.meta['files']:
            k, l, s, at = delta.unpack_ops(r, at)
            self.scripts.append((k, l, s, own))
            own += sum(m for t, m in zip(k, l) if t == 2)
            self.tick()

    def judge(self):
        """what can be made of these two images: self.core (the program), self.full (the PS2 world and missions too); returns warnings"""
        warn = []
        src = self.meta['sources']
        name = lambda k: src[k][1].rsplit('/', 1)[-1]
        self.core = self.usable(['eboot', 'dtz1'])
        if not self.core:
            sfo = self.psp.file('PSP_GAME/PARAM.SFO')
            if self.check('eboot') == 'other':
                warn.append('The program (EBOOT.BIN) in this PSP image is not one that can be converted%s. The American, European and German versions of Vice City Stories can.'
                            % (' (this looks like the Japanese version)' if b'ULJM' in sfo else ''))
            else:
                warn.append('GAME.DTZ in this PSP image is a different version.')
            warn.append('None of the improvements can be applied: the new image will be a copy without the PSP firmware update.')
            self.full = False
            return warn
        r = self.release
        self.log('  PSP: %s version (%s)%s' % (r['name'], r['id'], ', original' if self.state['eboot'] == 'ok' else ', changed'))
        if r['id'] != 'ULUS10160':
            self.log('  It is converted to the American version (ULUS10160); all five languages stay.')
        need = sorted({k for f in self.meta['files'] if f['when'] != 'psp' for k in f['src'] if k != '*'})
        self.full = False
        if self.ps2:
            self.log('  PS2: %s' % ('American version (SLUS-21590)' if self.ps2.find('SLUS_215.90') else 'another release'))
            more = [k for s in ('tex', 'vif') for k in {x[0] for x in self.meta['derive'][s]}]
            need = sorted(set(need) | set(more))
            for i, k in enumerate(need):
                self.check(k)
                self.progress(.03 * i / len(need), 'check')
            bad = [k for k in need if self.state[k] in ('other', 'missing')]
            self.full = not [k for k in bad if not k.startswith('fe')]
            if not self.full:
                warn.append('The PS2 world, textures and missions are left out, because these files are missing or a different version: '
                            + ', '.join('%s (%s)' % (name(k), src[k][0].upper()) for k in bad) + '. Everything else is still built.')
        else:
            self.log('  PS2: none')
        for i, f in enumerate(self.meta['files']):
            if f['when'] == '' and not self.usable(f['src']):
                warn.append('%s in the PSP image is a different version and stays as it is; menu options may be missing.' % f['path'].rsplit('/', 1)[-1])
        use = {k for f in self.meta['files'] if f['when'] != ('psp' if self.full else 'ps2') for k in f['src'] if k != '*'} | {'eboot', 'dtz1'}
        ch = sorted(k for k in use if self.state.get(k) == 'changed')
        if ch:
            warn.append('These files are not the original ones: ' + ', '.join('%s (%s)' % (name(k), src[k][0].upper()) for k in ch)
                        + '. Their changes are kept where possible, but the result cannot be checked and may not work.')
        return warn

    def _run(self, o):
        self.log('Checking the images ...')
        self.progress(0, 'check')
        self.psp = Iso(o['psp'])
        if not self.psp.find('PSP_GAME/PARAM.SFO'):
            raise BuildError('The first image is not a PSP game.' + (' It looks like the PS2 disc: swap the two.' if self.psp.find('SYSTEM.CNF') else ''))
        if o['ps2']:
            self.ps2 = Iso(o['ps2'])
            if not self.ps2.find('SYSTEM.CNF') and not self.ps2.find('SLUS_215.90'):
                raise BuildError('The second image is not a PS2 game.')
        out = o['out']
        for p in (o['psp'], o['ps2']):
            if p and os.path.abspath(p).lower() == os.path.abspath(out).lower():
                raise BuildError('The new image must not replace one of the original images.')
        self.load()
        warn = self.judge()
        for w in warn:
            self.log('  WARNING: ' + w)
        if warn and not self.confirm(warn):
            raise Cancelled()
        self.progress(.03, 'pack')
        new = {}
        add = {}
        late = []
        if self.core:
            self.improve(o, new, add, late)
        self.log('Writing the new image ...')
        drop = set(k for k in UNUSED if self.psp.find(k))
        if self.core and self.psp.find(BOOT):
            # 4.5 MB of zeros; the game starts from EBOOT.BIN. One sector stays: PS3 minis puts its own BOOT.BIN here,
            # and would write over the start of the image if the file were empty.
            new[BOOT] = lambda: self.note(BOOT, bytes(2048))
        size = write_iso(self.psp, out, new, drop, add, lambda f, k: self.progress(.14 + .76 * f, 'write'), self.tick)
        self.log('Checking the new image ...')
        try:
            t = Iso(out)
            try:
                for i, (k, (n, h)) in enumerate(self.sums.items()):
                    d = t.file(k)
                    if len(d) != n or sha1(d) != h:
                        raise BuildError('%s was not written correctly. Is the disk full or damaged?' % k)
                    self.tick()
                    self.progress(.9 + .1 * i / len(self.sums), 'verify')
                for k, (_, _, _, n) in self.psp.files.items():
                    if k not in self.sums and k not in drop and (k not in t.files or t.files[k][3] != n):
                        raise BuildError('%s is missing in the new image' % k)
            finally:
                t.close()
        except BaseException:
            os.remove(out)
            raise
        lines = [l for l in open(data_file('minis2.txt')).read().split('\n') if l.strip()]
        if o['debug']:
            lines.append('DEBUG.GRAPHICS = 1')
        mini = os.path.join(os.path.dirname(os.path.abspath(out)), 'MINIS2.TXT')
        open(mini, 'wb').write(('\r\n'.join(lines) + '\r\n').encode('ascii'))
        if size > LIMIT:
            late.append('The new image is %d KB too large for PS3 minis, which adds 10 MB when it signs the game. Build it again without the PS2 cutscenes or music.' % -(-(size - LIMIT) // 1024))
        for w in late:
            self.log('  WARNING: ' + w)
        self.progress(1, 'done')
        self.log('In PSP2PS3 (PS3 minis): tick "Sign EBOOT.BIN" (required), choose PSP Remaster and use the MINIS2.TXT next to the image.')
        self.log('Done: %s (%.2f GB)' % (out, size / 1e9))
        return size

    def improve(self, o, new, add, late):
        """fills new and add: path -> function that makes the file"""
        self.log('Texture pack ...')
        if o['pack']:
            try:
                pk = hudpack.Pack(open(o['pack'], 'rb').read())
            except (OSError, hudpack.zipfile.BadZipFile):
                raise BuildError('The selected texture pack cannot be read as a zip file.')
        else:
            pk = hudpack.Pack(hudpack.download(o['cache'], self.log, self.tick))
        info = json.load(open(data_file('hud.json'), encoding='utf-8'))
        hud, nt, nw = hudpack.build(pk, self.source('dtz1'), info, data_file('LiberationSans-Regular.ttf'), self.tick)
        self.log('  %d textures and %d weapon icons made' % (nt, nw))
        new[PAD] = lambda: self.note(PAD, hud)
        self.progress(.07, 'convert')
        if self.full:
            self.log('Converting the PS2 data ...')
            try:
                self.source('*')
            except (ValueError, IndexError, struct.error) as e:
                if not self.changed('ps2'):
                    raise BuildError('Converting the PS2 data failed (%s). Please report this together with the log.' % e)
                self.full = False
                late.append('The PS2 world, textures and missions were left out: the changed PS2 files could not be converted.')
        for i, f in enumerate(self.meta['files']):
            if f['when'] != ('psp' if self.full else 'ps2') and self.usable(f['src'] if '*' not in f['src'] else ()):
                new[f['path']] = lambda i=i: self.target(i)
        # the American names
        if self.release['id'] != 'ULUS10160':
            for a, b in (('AT3HEDEU.BIN', 'AT3HEDAM.BIN'), ('MUSIC/WAVE_EU.AT3', 'MUSIC/WAVE_AM.AT3')):
                if self.psp.find(AUD + a) and not self.psp.find(AUD + b):
                    self.psp.rename(AUD + a, AUD + b)
            sfo = self.psp.file('PSP_GAME/PARAM.SFO').replace(self.release['id'].encode(), b'ULUS10160')
            new['PSP_GAME/PARAM.SFO'] = lambda: self.note('PSP_GAME/PARAM.SFO', sfo)
            if self.psp.find('UMD_DATA.BIN'):
                umd = b'ULUS-10160' + self.psp.file('UMD_DATA.BIN')[10:]
                new['UMD_DATA.BIN'] = lambda: self.note('UMD_DATA.BIN', umd)
        # text files: line by line, so that changed or translated ones work too
        text = json.load(open(data_file('text.json'), encoding='utf-8'))
        for l, names in LANGUAGES.items():
            path = RUN + l + '.GXT'
            if not self.psp.find(path):
                continue
            two = [self.ps2.file(n) for n in names if self.ps2.find(n)] if self.full else []
            try:
                d = gxt.merge(self.psp.file(path), text['own'][l], two, text['ps2'])
            except (ValueError, struct.error, IndexError):
                late.append('%s.GXT is not a normal text file and stays as it is.' % l)
                continue
            if self.full and not two:
                late.append('%s is missing on the PS2 disc: some lines of the PS2 missions have no text.' % names[0])
            new[path] = lambda path=path, d=d: self.note(path, d)
        if self.ps2:
            self.sound(o, new, add, late)

    def sound(self, o, new, add, late):
        heads = {}
        gone = []
        for vb, rel, kind, size in json.load(open(data_file('audio.json'))):
            if not o['cut' if kind == 'cut' else 'music']:
                continue
            path = AUD + rel
            k = self.ps2.find(vb) or self.ps2.find(vb.replace('WAVE_AM', 'WAVE_EU'))
            old = self.psp.find(path)
            head = None
            if old:
                self.psp.f.seek(self.psp.files[old][2] * 2048)
                head = self.psp.f.read(2048)
            if vb == 'WAVE_AM.VB' and self.release['id'] != 'ULUS10160':        # the European station is another recording
                head = None
            if k and self.ps2.files[k][3] != size:              # its own length counts
                head = None
                try:
                    pack_stream(self.ps2.file(k), 0)
                except ValueError:
                    k = None
            if not k:
                gone.append(vb)
                continue
            (new if old else add)[path] = lambda vb=k, path=path, head=head: self.stream(vb, path, head)
            st = rel[6:-4]
            if rel.startswith('MUSIC/') and st in STATIONS:
                heads[STATIONS.index(st)] = (k, head)
        if heads and self.psp.find(AUD + 'AT3HEDAM.BIN'):       # the game keeps the first 2 KB of the stations apart
            h = bytearray(self.psp.file(AUD + 'AT3HEDAM.BIN'))
            for i, (vb, head) in heads.items():
                h[2048 * i:2048 * i + 2048] = pack_stream(self.ps2.file(vb), at3_length(head) if head else 0)[:2048]
                self.tick()
            new[AUD + 'AT3HEDAM.BIN'] = lambda: self.note(AUD + 'AT3HEDAM.BIN', bytes(h))
        if gone:
            late.append('missing or different on the PS2 disc, so the PSP recording stays: ' + ', '.join(gone))
