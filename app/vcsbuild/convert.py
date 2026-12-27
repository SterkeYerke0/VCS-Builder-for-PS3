"""PS2 data in the form the PSP game wants. Whole numbers only (or plain IEEE steps), so that every computer gets the same bytes."""
import struct
import numpy as np


def _unswizzle8(a, w, h):
    y, x = np.mgrid[0:h, 0:w]
    bl = (y & ~0xf) * w + (x & ~0xf) * 2
    sw = (((y + 2) >> 2) & 1) * 4
    py = (((y & ~3) >> 1) + (y & 1)) & 7
    cl = py * w * 2 + ((x + sw) & 7) * 4
    bn = ((y >> 1) & 1) + ((x >> 2) & 2)
    return a[(bl + cl + bn).clip(0, w * h - 1)].reshape(h, w)


def ps2_texture(pix, pal, w, h, dep, sw, mark):
    if dep == 8:
        a = np.frombuffer(pix, np.uint8, w * h)
        i = _unswizzle8(a, w, h) if sw else a.reshape(h, w)
        c = np.frombuffer(pal, np.uint8, 1024).reshape(256, 4)
        k = np.arange(256)
        c = c[(k & ~0x18) | ((k & 8) << 1) | ((k & 16) >> 1)]
    else:
        a = np.frombuffer(pix, np.uint8, w * h // 2)
        i = np.stack([a & 15, a >> 4], -1).reshape(h, w)
        c = np.frombuffer(pal, np.uint8, 64).reshape(16, 4)
    c = c.copy()
    c[:, 3] = np.minimum(255, c[:, 3].astype(int) * 255 // 128)
    if mark == 2:                                   # 8 bit, but only the first 16 colours are used: becomes 4 bit
        return i, c[:16]
    if mark:                                        # recognised by the renderer
        c[0, 3], c[1, 3] = 253, 251
    return i, c


def swizzle(b, st, h):
    if h < 8:
        return b.tobytes()
    return b.reshape(h // 8, 8, st // 16, 16).transpose(0, 2, 1, 3).tobytes()


def psp_texture(i, pal, dep):
    """index image + palette -> PSP data, with mip levels for 4 bit"""
    h, w = i.shape
    out = b''
    mips = 1
    P = pal.astype(np.int64)
    if dep == 4:
        while min(w >> mips, h >> mips) >= 2:
            mips += 1
        c = P[i]
        A = c[..., 3]
        S = np.concatenate([c[..., :3] * A[..., None], A[..., None]], -1)
    for k in range(mips):
        W, H = w >> k, h >> k
        if k == 0:
            ix = i
        else:
            S = S.reshape(H, 2, W, 2, 4).sum((1, 3))
            n = 1 << 2 * k
            a = S[..., 3:]
            q = np.where(a > 0, (S[..., :3] * 2 + a) // np.maximum(2 * a, 1), 0)
            al = (2 * a + n) // (2 * n)
            d = 2 * ((q.reshape(-1, 1, 3) - P[None, :, :3]) ** 2).sum(-1) + 3 * (al.reshape(-1, 1) - P[None, :, 3]) ** 2
            ix = d.argmin(1).reshape(H, W)
        ix = ix.astype(np.uint8)
        b = (ix[:, 0::2] | ix[:, 1::2] << 4) if dep == 4 else ix
        st = max(W * dep // 8, 16)
        if b.shape[1] < st:
            b = np.pad(b, ((0, 0), (0, st - b.shape[1])))
        out += swizzle(b.astype(np.uint8), st, H)
    return out + pal.astype(np.uint8).tobytes()


def weave(d, at, scale=None):
    """one VIF batch (positions, texture places, colours or normals) at this place -> vertices of the PSP"""
    n = d[at + 2]
    size = n * 6 + 3 & ~3
    p = np.frombuffer(d, np.uint8, n * 6, at + 4).reshape(n, 6)
    at += 4 + size
    while d[at + 3] & 0x7f != 0x76 or d[at + 2] != n:
        at += 4
    u = np.frombuffer(d, np.uint8, n * 2, at + 4).reshape(n, 2)
    at += 4 + (n * 2 + 3 & ~3)
    while d[at + 3] & 0x7f not in (0x6f, 0x6a) or d[at + 2] != n:
        at += 4
    if d[at + 3] & 0x7f == 0x6f:
        v = np.zeros((n, 10), np.uint8)
        v[:, 2:4] = np.frombuffer(d, np.uint8, n * 2, at + 4).reshape(n, 2)
        v[:, :2] = u
    else:
        a = np.frombuffer(d, np.uint8, n * 3, at + 4).reshape(n, 3)
        e = at + 4 + (n * 3 + 3 & ~3)
        skin = False
        for k in range(e, min(e + 24, len(d) - 4), 4):
            if d[k + 3] & 0x7f == 0x6c and d[k + 2] == n:
                skin = True
            if d[k + 3] & 0x7f in (0x6c, 0x79):
                break
        v = np.zeros((n, 20 if skin else 12), np.uint8)
        o = 8 if skin else 0
        v[:, o:o + 2] = u
        v[:, o + 2:o + 5] = a
    if scale is not None:
        s2, p2, mv, sc, po = np.frombuffer(scale, '<f8').reshape(5, 3)
        q = np.frombuffer(p.tobytes(), '<i2').reshape(-1, 3)
        q = np.rint((q / 32768. * s2 + p2 + mv - po) / sc * 32768).clip(-32768, 32767).astype('<i2')
        p = np.frombuffer(q.tobytes(), np.uint8).reshape(-1, 6)
    v[:, -6:] = p
    return v.tobytes()


# ---- AES-128-CBC decryption with tables, all blocks at once
def _tables():
    p = q = 1
    s = [0] * 256
    while True:                                     # the S-box from its definition
        p ^= (p << 1) & 255 ^ (0x1b if p & 128 else 0)
        q ^= q << 1
        q ^= q << 2
        q ^= q << 4
        q &= 255
        if q & 128:
            q ^= 9
        x = q ^ (q << 1 | q >> 7) & 255 ^ (q << 2 | q >> 6) & 255 ^ (q << 3 | q >> 5) & 255 ^ (q << 4 | q >> 4) & 255
        s[p] = x ^ 0x63
        if p == 1:
            break
    s[0] = 0x63
    inv = [0] * 256
    for i, v in enumerate(s):
        inv[v] = i
    return s, inv


def aes_cbc_decrypt(key, data):
    s, inv = _tables()
    w = [list(key[i:i + 4]) for i in range(0, 16, 4)]
    r = 1
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = [s[t[1]] ^ r, s[t[2]], s[t[3]], s[t[0]]]
            r = r << 1 ^ (0x11b if r & 128 else 0)
        w.append([a ^ b for a, b in zip(w[i - 4], t)])
    rk = [np.array(sum(w[4 * k:4 * k + 4], []), np.uint8) for k in range(11)]
    inv = np.array(inv, np.uint8)

    def mul(x, m):
        o = 0
        while m:
            if m & 1:
                o ^= x
            x = x << 1 ^ (0x11b if x & 128 else 0)
            m >>= 1
        return o
    M = {m: np.array([mul(x, m) for x in range(256)], np.uint8) for m in (9, 11, 13, 14)}
    c = np.frombuffer(data, np.uint8).reshape(-1, 16)
    shift = np.array([0, 13, 10, 7, 4, 1, 14, 11, 8, 5, 2, 15, 12, 9, 6, 3])
    x = c ^ rk[10]
    for k in range(9, -1, -1):
        x = inv[x[:, shift]] ^ rk[k]
        if k:
            y = x.reshape(-1, 4, 4)
            a = [y[:, :, j] for j in range(4)]
            z = np.empty_like(y)
            for j in range(4):
                z[:, :, j] = M[14][a[j]] ^ M[11][a[(j + 1) % 4]] ^ M[13][a[(j + 2) % 4]] ^ M[9][a[(j + 3) % 4]]
            x = z.reshape(-1, 16)
    x = x.copy()
    x[1:] ^= c[:-1]
    return x.tobytes()
