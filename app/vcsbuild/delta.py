"""Rebuilding a file from pieces of other files. A script is a list of (kind, length, source position): 0 copy, 2 own data, 3 zeros."""
import struct
from bisect import bisect_right


def apply(kinds, lens, srcs, own, own_at, size, sources, tick):
    """sources: list of bytes laid end to end; own: own data; returns the new file and the place in own"""
    starts = [0]
    for s in sources:
        starts.append(starts[-1] + len(s))
    mv = [memoryview(s) for s in sources]
    out = bytearray(size)
    p = 0
    for i, (k, n, a) in enumerate(zip(kinds, lens, srcs)):
        if k == 0:
            j = bisect_right(starts, a) - 1
            o = a - starts[j]
            if o + n <= len(mv[j]):
                out[p:p + n] = mv[j][o:o + n]
            else:                                   # a piece that runs on into the next source
                q = p
                while n:
                    m = min(n, len(mv[j]) - o)
                    out[q:q + m] = mv[j][o:o + m]
                    q += m
                    n -= m
                    p += m
                    j += 1
                    o = 0
                continue
        elif k == 2:
            out[p:p + n] = own[own_at:own_at + n]
            own_at += n
        p += n
        if not i & 0x3fff:
            tick()
    if p != size:
        raise ValueError('script does not fit: %d of %d' % (p, size))
    return out, own_at


def put_ints(v):
    """unsigned numbers, 7 bits at a time"""
    o = bytearray()
    for x in v:
        while x > 127:
            o.append(x & 127 | 128)
            x >>= 7
        o.append(x)
    return bytes(o)


def get_ints(b, n, at=0):
    o = []
    for _ in range(n):
        x = b[at]
        at += 1
        if x > 127:
            x &= 127
            s = 7
            while True:
                y = b[at]
                at += 1
                x |= (y & 127) << s
                s += 7
                if y < 128:
                    break
        o.append(x)
    return o, at


def pack_ops(ops):
    """ops [(kind, length, source)] -> bytes; sources as signed steps from the place expected after the previous copy"""
    kinds = bytes(k for k, _, _ in ops)
    lens = put_ints(n for _, n, _ in ops)
    st = []
    p = d = 0
    for k, n, a in ops:
        if k == 0:
            e = a - p - d
            st.append(e * 2 if e >= 0 else -e * 2 - 1)
            d = a - p
        p += n
    s = put_ints(st)
    return struct.pack('<3I', len(ops), len(lens), len(s)) + kinds + lens + s


def unpack_ops(b, at):
    n, a, c = struct.unpack_from('<3I', b, at)
    at += 12
    kinds = b[at:at + n]
    at += n
    lens, e = get_ints(b, n, at)
    at += a
    st, e = get_ints(b, sum(1 for k in kinds if k == 0), at)
    srcs = []
    p = d = i = 0
    for k, m in zip(kinds, lens):
        if k == 0:
            x = st[i]
            i += 1
            d += x >> 1 if not x & 1 else -(x + 1 >> 1)
            srcs.append(p + d)
        else:
            srcs.append(0)
        p += m
    return kinds, lens, srcs, at + c
