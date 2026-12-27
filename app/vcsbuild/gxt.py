"""Text files of the game (.GXT): reading, and adding or replacing lines."""
import struct


def read(d):
    """-> [table name, extra head, [(key, place)], text data]"""
    o = 0 if d[:4] == b'TABL' else 4
    if d[o:o + 4] != b'TABL':
        raise ValueError('not a text file')
    n = struct.unpack_from('<I', d, o + 4)[0] // 12
    out = []
    for i in range(n):
        name = d[o + 8 + 12 * i:o + 16 + 12 * i]
        a = struct.unpack_from('<I', d, o + 16 + 12 * i)[0]
        head = b''
        if d[a:a + 4] != b'TKEY':
            head = d[a:a + 8]
            a += 8
        if d[a:a + 4] != b'TKEY':
            raise ValueError('not a text file')
        kn = struct.unpack_from('<I', d, a + 4)[0]
        b = a + 8 + kn
        dn = struct.unpack_from('<I', d, b + 4)[0]
        keys = [(d[a + 12 + 12 * k:a + 20 + 12 * k], struct.unpack_from('<I', d, a + 8 + 12 * k)[0]) for k in range(kn // 12)]
        out.append([name, head, keys, bytearray(d[b + 8:b + 8 + dn])])
    return d[:o], out


def write(pre, tabs):
    pos = len(pre) + 8 + 12 * len(tabs)
    top = body = b''
    for name, head, keys, dat in tabs:
        top += name + struct.pack('<I', pos + len(body))
        body += head + b'TKEY' + struct.pack('<I', 12 * len(keys)) + b''.join(struct.pack('<I', v) + k for k, v in keys)
        body += b'TDAT' + struct.pack('<I', len(dat)) + bytes(dat)
        body += bytes(-len(body) % 4)
    return pre + b'TABL' + struct.pack('<I', len(top)) + top + body


def _name(b):
    return b.split(b'\0')[0].decode('latin-1')


def _text(dat, at):
    e = at
    while dat[e:e + 2] not in (b'\0\0', b''):
        e += 2
    return bytes(dat[at:e]).decode('utf-16le', 'replace')


def lines(d):
    return {(_name(t[0]), _name(k)): _text(t[3], v) for t in read(d)[1] for k, v in t[2]}


def merge(d, own, ps2=(), wanted=()):
    """own: {'TABLE/KEY': text}; from the PS2 files (later ones first choice) the lines in 'wanted'"""
    pre, tabs = read(d)
    by = {_name(t[0]): t for t in tabs}
    new = {}
    have = {}
    for p in ps2:
        have.update(lines(p))
    for w in wanted:
        k = tuple(w.split('/'))
        if k in have:
            new[k] = have[k]
    new.update((tuple(k.split('/')), v) for k, v in own.items())
    for (t, k), v in new.items():
        if t not in by:
            continue
        r = by[t]
        kb = k.encode('latin-1').ljust(8, b'\0')
        r[2] = [x for x in r[2] if x[0] != kb] + [(kb, len(r[3]))]
        r[3] += v.encode('utf-16le') + b'\0\0'
        r[3] += bytes(-len(r[3]) % 4)
    for r in tabs:
        r[2].sort(key=lambda x: x[0].split(b'\0')[0])
    return write(pre, tabs)
