"""HD textures for the HUD, fonts, icons and weapon icons, made from the 'Vice City Stories Texture Pack' by SonofUgly.
The pack is not part of this program: it is downloaded from the author's page (or read from a zip the user picks)."""
import hashlib
import io
import json
import os
import re
import ssl
import struct
import unicodedata
import urllib.request
import zipfile
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .iso import BuildError

COMMIT = '93944f237e1c348c2d61645b4b859a7f4b5cd73e'
PAGE = 'https://github.com/SonofUgly/VCS-Texture-Pack'
URLS = ('https://codeload.github.com/SonofUgly/VCS-Texture-Pack/zip/' + COMMIT,
        PAGE + '/archive/' + COMMIT + '.zip',
        PAGE + '/archive/refs/heads/master.zip')
FONT = {0x80000000: 0}
RASTERS = {'gametext': 0, 'fancytext': 0, 'bigtext': 0}         # filled from hud.json


def context():
    """certificates of the system plus those of certifi: a new Windows does not have all of them yet"""
    c = ssl.create_default_context()
    try:
        import certifi
        c.load_verify_locations(certifi.where())
    except Exception:
        pass
    return c


def download(cache, log, tick):
    """returns the bytes of the zip; keeps a copy next to the output so that a second build needs no internet"""
    if cache and os.path.isfile(cache):
        try:
            d = open(cache, 'rb').read()
            Pack(d)
            log('  the copy from last time')
            return d
        except Exception:
            pass
    err = None
    log('  downloading from ' + PAGE)
    for u in URLS:
        try:
            req = urllib.request.Request(u, headers={'User-Agent': 'vcsbuild'})
            with urllib.request.urlopen(req, timeout=30, context=context()) as r:
                o = io.BytesIO()
                while True:
                    b = r.read(1 << 16)
                    if not b:
                        break
                    o.write(b)
                    tick()
            d = o.getvalue()
            Pack(d)
            if cache:
                try:
                    open(cache, 'wb').write(d)
                except OSError:
                    pass
            return d
        except Exception as e:                                    # next address
            if type(e).__name__ == 'Cancelled':
                raise
            err = e
    raise BuildError('The texture pack could not be downloaded (%s).\nCheck your internet connection, or download the zip yourself from\n%s\nand select it in the program.' % (err, PAGE))


class Pack:
    def __init__(self, data):
        self.z = zipfile.ZipFile(io.BytesIO(data))
        self.n = {}
        for i in self.z.namelist():
            m = re.search(r'(?:^|/)((?:Text|HUD|Buttons|Misc)/.*\.png)$', i)
            if m:
                self.n[m.group(1).lower()] = i
        if 'text/main_text.png' not in self.n or 'hud/health.png' not in self.n:
            raise BuildError('The selected zip is not the VCS Texture Pack.')

    def open(self, path):
        k = self.n.get(path.lower())
        if not k:
            raise BuildError('the texture pack has no %s' % path)
        return Image.open(io.BytesIO(self.z.read(k)))


# ---- the textures of the game itself (GAME.DTZ, unpacked)
class Game:
    def __init__(self, d):
        self.d = d
        w = np.frombuffer(d[:len(d) & ~3], '<u4')
        R = {}
        hi = 0x579970
        b = np.frombuffer(d, np.uint8)
        o = np.arange(0x30, hi, 4)
        p, dp, lw, lh, y = w[o >> 2], b[o + 8], b[o + 6], b[o + 7], b[o + 11]
        ok = (y == 0x45) & np.isin(dp, (4, 8, 16, 32)) & (lw >= 2) & (lw <= 9) & (lh <= 9) & (p > 0x30) & (p < len(d))
        for q in o[ok].tolist():
            v = struct.unpack_from('<IHBBBBBB', d, q)
            R[q - 4] = (v[0], v[1], 1 << v[2], 1 << v[3], v[4], v[5])
        self.R = R
        self.N = {}
        keys = np.array(sorted(R), dtype=np.uint32)
        for q in o[np.isin(w[o >> 2], keys)].tolist():
            r = struct.unpack_from('<I', d, q)[0]
            nm = d[q + 16:q + 48].split(b'\0')[0]
            if len(nm) >= 2 and all(32 <= c < 127 for c in nm) and (r < 0x3d6000 or r > 0x530000):
                self.N[nm.decode()] = r

    def image(self, n):
        p, s, w, h, dp, m = self.R[self.N[n]]
        hh = max(h, 8)
        a = np.frombuffer(self.d, np.uint8, s * hh, p).reshape(hh // 8, s // 16, 8, 16).transpose(0, 2, 1, 3).reshape(hh, s)
        if dp == 4:
            i, nc = np.stack([a & 15, a >> 4], -1).reshape(hh, -1)[:h, :w], 16
        else:
            i, nc = a[:h, :w], 256
        q = p + s * hh
        if m & 15 > 1:
            q = p + 0xabe0
        return Image.fromarray(np.frombuffer(self.d, np.uint8, nc * 4, q).reshape(nc, 4)[i], 'RGBA')


# ---- 16 colours
def quantise(a, n=16):
    """RGBA float array -> index, palette. Error weighted by alpha; always the same outcome for the same picture"""
    h, w = a.shape[:2]
    x = a.reshape(-1, 4).astype(np.float64)
    al = x[:, 3:] / 255
    f = np.concatenate([x[:, :3] * al, x[:, 3:]], 1)
    u, inv, c = np.unique(np.round(f).astype(np.int64), axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    v = u.astype(np.float64)
    if len(u) <= n:
        cen, lab = v.copy(), np.arange(len(u))
    else:
        wt = np.sqrt(c.astype(np.float64))
        first = int(np.argmax(c))
        best = None
        for start in (first, int(np.argmax(((v - v[first]) ** 2).sum(-1) * wt))):
            k = [start]
            d = ((v - v[start]) ** 2).sum(-1)
            while len(k) < n:                               # the colour that is served worst
                j = int(np.argmax(d * wt))
                k.append(j)
                d = np.minimum(d, ((v - v[j]) ** 2).sum(-1))
            cen = v[k].copy()
            lab = None
            for _ in range(60):
                q = ((v[:, None] - cen[None]) ** 2).sum(-1)
                l2 = q.argmin(1)
                if lab is not None and (l2 == lab).all():
                    break
                lab = l2
                s = np.bincount(lab, wt, n)
                for t in range(4):
                    m = np.bincount(lab, wt * v[:, t], n)
                    cen[:, t] = np.where(s > 0, m / np.maximum(s, 1e-9), cen[:, t])
            e = float((q.min(1) * wt).sum())
            if best is None or e < best[0]:
                best = (e, cen, lab)
        _, cen, lab = best
    for i in range(len(cen)):                                # flat areas keep their exact colour
        s = lab == i
        if s.any():
            j = int(np.argmax(c * s))
            if c[j] * 2 > (c * s).sum():
                cen[i] = v[j]
    lab = ((v[:, None] - cen[None]) ** 2).sum(-1).argmin(1)
    p = np.zeros((n, 4))
    al = np.clip(cen[:, 3], 0, 255)
    p[:len(cen), 3] = al
    p[:len(cen), :3] = np.where(al[:, None] > 0.5, cen[:, :3] * 255 / np.maximum(al[:, None], .5), 0)
    return lab[inv].reshape(h, w).astype(np.uint8), np.clip(np.round(p), 0, 255).astype(np.uint8)


def resize(im, sz):
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255
    f = Image.LANCZOS if sz[0] < im.size[0] else Image.BICUBIC
    a = np.stack([np.asarray(Image.fromarray(a[..., i]).resize(sz, f)) for i in range(4)], -1)
    A = np.clip(a[..., 3:], 0, 255)
    rgb = np.where(A > 0.5, a[..., :3] * 255 / np.maximum(A, .5), 0)
    return np.clip(np.concatenate([rgb, A], -1), 0, 255)


def bleed(idx, p):
    """transparent entries get the colour that borders them most, so that filtering shows no dark edge"""
    t = [i for i in range(16) if p[i, 3] == 0]
    for i in t:
        m = idx == i
        if not m.any():
            continue
        n = np.zeros(16)
        for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            n += np.bincount(np.roll(idx, s, ax)[m], minlength=16)
        n[t] = 0
        if n.sum():
            p[i, :3] = np.round((p[:, :3] * n[:, None]).sum(0) / n.sum())
    return p


def encode(im, sz):
    idx, p = quantise(resize(im, sz))
    p = bleed(idx, p)
    h, w = idx.shape
    b = (idx[:, 0::2] | idx[:, 1::2] << 4).astype(np.uint8)
    s = b.shape[1]
    return b.reshape(h // 8, 8, s // 16, 16).transpose(0, 2, 1, 3).tobytes() + p.tobytes()


# ---- fonts: letters from the pack; accented letters are put together from the plain letter and a drawn accent
S = 4
KIND = {'\u0301': 'acute', '\u0300': 'grave', '\u0302': 'circ', '\u0308': 'uml', '\u030a': 'ring', '\u0303': 'tilde', '\u0327': 'ced', '\u030c': 'caron'}


def _ch(g):
    return chr(g[6]) if g[6] > 255 else bytes([g[6]]).decode('cp1252', 'replace')


def _cells(L, W=256):
    R = {}
    for g in L:
        row = sorted({q[0] for q in L if q[1] == g[1] and q[0] > g[0]})
        x1 = row[0] if row else min(W, g[0] + max(g[3] + 6, 12))
        ys = sorted({q[1] for q in L if q[1] > g[1]})
        R[_ch(g)] = (g[0], g[1], x1, min(g[1] + g[5], ys[0] if ys else W))
    return R


def _ink(im):
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    return a[..., :3].mean(-1) * a[..., 3]


def _bbox(m, t=.35):
    y = np.where((m > t).any(1))[0]
    x = np.where((m > t).any(0))[0]
    return (int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1) if len(x) else None


def _accent(kind, box, size):
    q = 4
    x0, y0, x1, y1 = [v * q for v in box]
    w, h = x1 - x0, y1 - y0
    im = Image.new('L', (size[0] * q, size[1] * q), 0)
    d = ImageDraw.Draw(im)
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2

    def poly(p):
        d.polygon(p, fill=255)

    def line(p, t):
        d.line(p, fill=255, width=int(t), joint='curve')
        for a, b in (p[0], p[-1]):
            d.ellipse((a - t / 2, b - t / 2, a + t / 2, b + t / 2), fill=255)
    if kind == 'acute':
        poly([(x0, y1), (x0 + w * .45, y0), (x1, y0), (x0 + w * .42, y1)])
    elif kind == 'grave':
        poly([(x1, y1), (x1 - w * .45, y0), (x0, y0), (x1 - w * .42, y1)])
    elif kind == 'circ':
        t = w * .27
        poly([(x0, y1), (cx - t * .55, y0), (cx + t * .55, y0), (x1, y1), (x1 - t, y1), (cx, y0 + h * .42), (x0 + t, y1)])
    elif kind == 'uml':
        r = min(h, w * .4) / 2
        for c in (x0 + r, x1 - r):
            d.ellipse((c - r, cy - r, c + r, cy + r), fill=255)
    elif kind == 'ring':
        r = min(w, h) / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        r *= .42
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=0)
    elif kind == 'tilde':
        t = h * .42
        n = 24
        line([(x0 + t / 2 + (w - t) * i / n, cy - np.sin(i / n * 2 * np.pi) * (h - t) / 2) for i in range(n + 1)], t)
    elif kind == 'ced':
        t = w * .3
        line([(cx, y0), (cx + w * .02, y0 + h * .3), (x1 - t / 2, y0 + h * .55), (cx + w * .1, y1 - t / 2), (x0 + t / 2, y1 - t / 2)], t)
    return im.resize(size, Image.LANCZOS)


def _offset(o, b):
    H, W = o.shape
    bb = _bbox(b, .2)
    b = b[bb[1]:bb[3], bb[0]:bb[2]]
    h, w = b.shape
    r = None
    for y in range(max(1, H - h + 1)):
        for x in range(max(1, W - w + 1)):
            c = o[y:y + h, x:x + w]
            s = -np.abs(c - b[:c.shape[0], :c.shape[1]]).sum()
            if r is None or s > r[0]:
                r = (s, x, y)
    return r[1] - bb[0], r[2] - bb[1]


def _layer(m, outline):
    lay = Image.new('RGBA', m.size, (0, 0, 0, 0))
    if outline:
        om = m.filter(ImageFilter.MaxFilter(2 * outline + 1)).filter(ImageFilter.GaussianBlur(.8))
        lay = Image.merge('RGBA', (*[Image.new('L', m.size, 0)] * 3, om))
    return lay


def _white(m):
    return Image.merge('RGBA', (*[Image.new('L', m.size, 255)] * 3, m))


def make_font(pack, game, L, name, file, outline, slant, ttf):
    O = game.image(name).convert('RGBA')
    H = pack.open(file).convert('RGBA')
    H = H.resize((256 * S, 256 * S), Image.LANCZOS) if H.size[0] != 256 * S else H.copy()
    C = _cells(L)
    left = []
    src = H.copy()
    hd = lambda r: src.crop([v * S for v in r])
    for c, r in C.items():
        if ord(c) < 0x7f:
            continue
        o = _ink(O.crop(r))
        W, Hh = (r[2] - r[0]) * S, (r[3] - r[1]) * S
        cell = Image.new('RGBA', (W, Hh), (0, 0, 0, 0))
        if c in '¡¿':
            b = '!' if c == '¡' else '?'
            if b not in C:
                left.append(c)
                continue
            hb = hd(C[b]).rotate(180)
            bi, oi = _bbox(_ink(hb), .3), _bbox(o)
            cell.paste(hb, (int((oi[0] + oi[2]) / 2 * S - (bi[0] + bi[2]) / 2), int(oi[3] * S - bi[3])))
            H.paste(cell, (r[0] * S, r[1] * S))
            continue
        d = unicodedata.normalize('NFD', c)
        if not (len(d) == 2 and d[1] in KIND and d[0] in C and KIND[d[1]] != 'caron'):
            left.append(c)
            continue
        base, acc = d[0], KIND[d[1]]
        bO, bH = _ink(O.crop(C[base])), hd(C[base])
        if base in 'ij' and acc != 'ced':                    # without the dot
            rows = (_ink(bH) > .3).any(1)
            ys = np.where(rows)[0]
            gap = [y for y in range(ys[0], ys[-1]) if not rows[y]]
            if gap:
                a = np.asarray(bH).copy()
                cut = (gap[0] + gap[-1]) // 2
                a[:cut + 1] = 0
                bH = Image.fromarray(a)
                bO = bO.copy()
                bO[:int(round((cut + 1) / S))] = 0
        dx, dy = _offset(o, bO)
        cell.paste(bH, (dx * S, dy * S))
        bi = _bbox(bO, .3)
        o2 = o.copy()
        if acc == 'ced':
            o2[:bi[3] + dy] = 0
        else:
            o2[max(bi[1] + dy, 1):] = 0
        ab = _bbox(o2, .3)
        if ab is None:
            left.append(c)
            continue
        x0, y0, x1, y1 = [v * S for v in ab]
        cx = (x0 + x1) / 2
        mw = {'acute': 3.2, 'grave': 3.2, 'circ': 5.2, 'uml': 5.6, 'ring': 4, 'tilde': 6, 'ced': 3.4}[acc] * S
        mh = {'uml': 2.2, 'tilde': 2.4, 'circ': 2.6, 'acute': 2.8, 'grave': 2.8, 'ring': 4, 'ced': 3}[acc] * S
        if x1 - x0 < mw:
            x0, x1 = cx - mw / 2, cx + mw / 2
        if y1 - y0 < mh:
            if acc == 'ced':
                y1 = y0 + mh
            else:
                y0 = max(1.0 * S if outline else 0, y1 - mh)
        x0, x1 = max(outline, x0), min(W - outline, x1)
        m = _accent(acc, (x0, y0, x1, y1), (W, Hh))
        if slant:
            m = m.transform(m.size, Image.AFFINE, (1, slant, -slant * (y0 + y1) / 2, 0, 1, 0), Image.BICUBIC)
        if outline:
            cell = Image.alpha_composite(_layer(m, outline), cell)
        H.paste(Image.alpha_composite(cell, _white(m)), (r[0] * S, r[1] * S))

    def put(r, m):
        H.paste(Image.alpha_composite(_layer(m, outline), _white(m)), (r[0] * S, r[1] * S))
    for c in left:
        if c == '\u20ac':
            continue
        r = C[c]
        o = _ink(O.crop(r))
        W, Hh = (r[2] - r[0]) * S, (r[3] - r[1]) * S
        oi = _bbox(o, .4)
        if name == 'gametext' and oi is not None:            # other signs from a free font
            f = ImageFont.truetype(ttf, 400)
            b = f.getbbox(c)
            w, h = b[2] - b[0], b[3] - b[1]
            if w > 0 and h > 0:
                q = 4
                x0, y0, x1, y1 = [v * S * q for v in oi]
                sw = min(int(1.6 * q / ((y1 - y0) / h)), 26)
                b = f.getbbox(c, stroke_width=sw)
                im = Image.new('L', (int(b[2] - b[0]), int(b[3] - b[1])), 0)
                ImageDraw.Draw(im).text((-b[0], -b[1]), c, font=f, fill=255, stroke_width=sw)
                im = im.resize((max(1, x1 - x0), max(1, y1 - y0)), Image.LANCZOS)
                m = Image.new('L', (W * q, Hh * q), 0)
                m.paste(im, (x0, y0))
                put(r, m.resize((W, Hh), Image.LANCZOS))
                continue
        if o.max() <= 0:
            continue
        m = np.pad(o, 2, mode='edge' if not outline else 'constant')
        m = Image.fromarray((m * 255).astype(np.uint8)).resize((W + 4 * S, Hh + 4 * S), Image.NEAREST).filter(ImageFilter.GaussianBlur(2.2)).crop((2 * S, 2 * S, W + 2 * S, Hh + 2 * S))
        a = np.clip((np.asarray(m).astype(float) / 255 - .5) * 3.2 + .5, 0, 1)
        put(r, Image.fromarray((a * 255).astype(np.uint8)))
    if name == 'gametext':
        for c in '<>':
            r = C[c]
            x0, y0, x1, y1 = [v * S * 4 for v in _bbox(_ink(O.crop(r)), .4)]
            W, Hh = (r[2] - r[0]) * S, (r[3] - r[1]) * S
            m = Image.new('L', (W * 4, Hh * 4), 0)
            cy = (y0 + y1) / 2
            ImageDraw.Draw(m).polygon([(x1, y0), (x1, y1), (x0, cy)] if c == '<' else [(x0, y0), (x0, y1), (x1, cy)], fill=255)
            put(r, m.resize((W, Hh), Image.LANCZOS))
    return H


def _scale2x(a):
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode='edge').astype(int)
    E, B, H, D, F = p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    eq = lambda x, y: (x == y).all(-1)
    c = ~eq(B, H) & ~eq(D, F)
    h, w = a.shape[:2]
    o = np.zeros((2 * h, 2 * w, 4), np.uint8)
    pick = lambda cond, x: np.where((c & cond)[..., None], x, E)
    o[0::2, 0::2] = pick(eq(D, B), D)
    o[0::2, 1::2] = pick(eq(B, F), F)
    o[1::2, 0::2] = pick(eq(D, H), D)
    o[1::2, 1::2] = pick(eq(H, F), F)
    return o


OWN = 'radar_cshop property radar_rampage radar_bcase radar_mpbomb radar_balloon radar_usj radar_boat radar_heli phone radar_powerup arrow'.split()


def build(pack, dtz, info, ttf, tick):
    """the block that the game loads as SMALLPAD.DAT"""
    game = Game(dtz)
    L = [('hudnumbers', 'Text/HUD_Numbers.png', 512, 256), ('fist', 'HUD/Weapons/Fist.png', 128, 128),
         ('gren_rem', 'HUD/Weapons/Remote_Grenades.png', 128, 128), ('radardisc', 'HUD/Radar/Radar_Ring.png', 256, 256),
         ('sitem16', 'HUD/Free_Aim_Reticle.png', 128, 128), ('bar_outline', 'HUD/Health_Outline.png', 256, 64),
         ('bar_inside1', 'HUD/Armor.png', 128, 32), ('bar_inside1dark', 'HUD/Armor_Background.png', 128, 32),
         ('bar_inside2', 'HUD/Health.png', 128, 32), ('bar_inside2dark', 'HUD/Health_Background.png', 128, 32),
         ('laserdot', 'Misc/Weapons/Dragunov_Red_Dot.png', 32, 32)] + [tuple(x) for x in info['icons']]
    tab = []
    data = bytearray()

    def add(at, im, w, h):
        d = encode(im, (w, h))
        data.extend(bytes(-len(data) % 64))
        tab.append((at, len(data), (w // 2) | (w.bit_length() - 1) << 16 | (h.bit_length() - 1) << 24))
        data.extend(d)
        tick()
    f0 = info['glyphs'][0]
    k = [i for i, g in enumerate(f0) if g[6] == 32]
    F = {'gametext': (info['glyphs'][2], 'Text/Main_Text.png', 5, 0), 'fancytext': (f0[:k[1]] if len(k) > 1 else f0, 'Text/Street_Text.png', 0, .3),
         'bigtext': (info['glyphs'][1], 'Text/Pricedown.png', 0, 0)}
    for n, (g, f, ol, sl) in F.items():
        add(0x80000000 | info['fonts'][n], make_font(pack, game, g, n, f, ol, sl, ttf), 512, 512)
    for n, f, w, h in L:
        add(game.N[n], pack.open(f), w, h)
    for n in OWN:                                            # not in the pack: the game's own icon, drawn finer
        a = np.asarray(game.image(n).convert('RGBA')).copy()
        a[a[..., 3] == 0] = 0
        for _ in range(3):
            a = _scale2x(a)
        add(game.N[n], Image.fromarray(a), 64, 64)
    wt = []
    wd = bytearray()
    for n, f in info['weapons'].items():
        z = zlib.compress(encode(pack.open('HUD/Weapons/%s.png' % f), (128, 128)), 9)
        wd.extend(bytes(-len(wd) % 4))
        wt.append((n.encode(), len(wd)))
        wd.extend(z)
        tick()
    texs = 32
    weps = texs + 12 * len(tab)
    save = weps + 16 * len(wt)
    ds = save + 16 * len(tab) + 63 & ~63
    ws = ds + len(data) + 63 & ~63
    slot = ws + len(wd) + 63 & ~63
    size = slot + 2 * (8192 + 64)
    o = struct.pack('<8I', 0x33444856, size, len(tab), len(wt), texs, weps, save, slot)
    o += b''.join(struct.pack('<3I', a, ds + x, d) for a, x, d in tab)
    o += b''.join(struct.pack('<12sI', n[:12], ws + x) for n, x in wt)
    o = o.ljust(ds, b'\0') + bytes(data)
    o = o.ljust(ws, b'\0') + bytes(wd)
    return o.ljust(size, b'\0'), len(tab), len(wt)
