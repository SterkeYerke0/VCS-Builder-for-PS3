"""Reading ISO 9660 images (PSP and PS2) and writing the new PSP image."""
import os
import struct

import numpy as np

SECTOR = 2048


class BuildError(Exception):
    pass


class Iso:
    """Read-only view of an ISO 9660 image."""

    def __init__(self, path):
        self.path = path
        self.f = open(path, 'rb')
        self.f.seek(0, 2)
        self.size = self.f.tell()
        pvd = self.read(16, 1)
        if len(pvd) < SECTOR or pvd[1:6] != b'CD001' or pvd[0] != 1:
            self.f.close()
            raise BuildError('%s is not an ISO image (ISO 9660). CSO, BIN/CUE and other formats must be converted to .iso first.' % os.path.basename(path))
        self.pvd = pvd
        self.files = {}                  # upper case path -> (record sector, offset in sector, lba, size)
        self.renamed = {}
        self.dirs = {}                   # upper case path -> (lba, size, record positions)
        root = pvd[156:190]
        self._walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '', set())

    def close(self):
        self.f.close()

    def read(self, sector, count):
        self.f.seek(sector * SECTOR)
        return self.f.read(count * SECTOR)

    def _walk(self, lba, size, path, seen):
        if lba in seen:
            return
        seen.add(lba)
        self.dirs[path] = (lba, size)
        data = self.read(lba, (size + SECTOR - 1) // SECTOR)
        p = 0
        while p < size:
            ln = data[p] if p < len(data) else 0
            if ln == 0:
                p = (p // SECTOR + 1) * SECTOR
                continue
            r = data[p:p + ln]
            raw = r[33:33 + r[32]]
            if raw not in (b'\x00', b'\x01'):
                name = raw.decode('ascii', 'replace').split(';')[0].upper()
                ext, sz = struct.unpack_from('<I', r, 2)[0], struct.unpack_from('<I', r, 10)[0]
                if r[25] & 2:
                    self._walk(ext, sz, path + name + '/', seen)
                else:
                    self.files[path + name] = (lba + p // SECTOR, p % SECTOR, ext, sz)
            p += ln

    def find(self, name):
        """full path of a file, by its full path or by its bare name when that is unique"""
        name = name.upper()
        if name in self.files:
            return name
        hits = [k for k in self.files if k.rsplit('/', 1)[-1] == name]
        return hits[0] if len(hits) == 1 else None

    def rename(self, old, new):
        """another name of the same length; write_iso puts it in the directory"""
        self.files[new] = self.files.pop(old)
        self.renamed[old] = new

    def view(self, path):
        """content of a large file, read from the disk when used"""
        k = self.find(path)
        if not k:
            return self.file(path)
        n, at = self.files[k][3], self.files[k][2] * 2048
        if at + n > os.path.getsize(self.path):
            return self.file(path)
        return np.memmap(self.path, np.uint8, 'r', at, n)

    def file(self, path):
        k = self.find(path)
        if not k:
            raise BuildError('%s is missing in %s' % (path, os.path.basename(self.path)))
        _, _, lba, sz = self.files[k]
        self.f.seek(lba * SECTOR)
        d = self.f.read(sz)
        if len(d) != sz:
            raise BuildError('%s is incomplete: %s ends too early' % (os.path.basename(self.path), path))
        return d


def _record(name, lba, size, like):
    n = name.encode('ascii')
    ln = 33 + len(n) + (len(n) + 1) % 2
    tail = like[33 + like[32] + (like[32] + 1) % 2:like[0]]       # system use area (CD-XA), same as the neighbours
    r = bytearray(ln) + tail
    r[0] = len(r)
    struct.pack_into('<I', r, 2, lba)
    struct.pack_into('>I', r, 6, lba)
    struct.pack_into('<I', r, 10, size)
    struct.pack_into('>I', r, 14, size)
    r[18:32] = like[18:32]
    r[32] = len(n)
    r[33:33 + len(n)] = n
    return bytes(r)


def write_iso(src, out, new, drop, add, progress, tick):
    """Writes a new image: directories stay where they are, files follow each other without gaps.
    new: {path: bytes or function returning bytes}; drop: paths that become empty; add: {path: same} files that are not in the source."""
    g = open(out, 'w+b')
    try:
        fixed = {}
        for l in range(0, 18):
            fixed[l] = src.read(l, 1)
        s = 17
        while src.read(s, 1)[0] != 255 and s < 40:                # volume descriptors
            fixed[s] = src.read(s, 1)
            s += 1
        fixed[s] = src.read(s, 1)
        n = (struct.unpack_from('<I', src.pvd, 132)[0] + SECTOR - 1) // SECTOR
        for off, fmt in ((140, '<I'), (144, '<I'), (148, '>I'), (152, '>I')):
            l = struct.unpack_from(fmt, src.pvd, off)[0]
            for k in range(n if l else 0):
                fixed[l + k] = src.read(l + k, 1)
        dirs = {}
        for path, (lba, size) in src.dirs.items():
            b = src.read(lba, (size + SECTOR - 1) // SECTOR)
            for old, name in src.renamed.items():
                d, old = old.rsplit('/', 1)
                if d + '/' == path:
                    b = b.replace(old.encode('ascii'), name.rsplit('/', 1)[1].encode('ascii'))
            dirs[path] = bytearray(b)
            for k in range(len(dirs[path]) // SECTOR):
                fixed[lba + k] = None
        # new files get a record in their directory, in alphabetical order
        moved = {}
        for path in sorted(add):
            d, name = path.rsplit('/', 1)
            recs = []
            b = dirs[d + '/']
            p = 0
            while p < len(b):
                if not b[p]:
                    p = (p // SECTOR + 1) * SECTOR
                    continue
                recs.append(bytes(b[p:p + b[p]]))
                p += b[p]
            like = recs[-1]
            suffix = ';1' if b';' in like[33:33 + like[32]] else ''
            recs.append(_record(name + suffix, 0, 0, like))
            recs = recs[:2] + sorted(recs[2:], key=lambda r: r[33:33 + r[32]])
            o = bytearray()
            for r in recs:
                if len(o) % SECTOR + len(r) > SECTOR:
                    o += bytes(-len(o) % SECTOR)
                o += r
            o += bytes(-len(o) % SECTOR)
            if len(o) > len(b):
                raise BuildError('no room for %s in its directory' % path)
            dirs[d + '/'] = o + bytes(len(b) - len(o))
        # where is every record now
        where = {}
        for d, b in dirs.items():
            p = 0
            while p < len(b):
                if not b[p]:
                    p = (p // SECTOR + 1) * SECTOR
                    continue
                raw = bytes(b[p + 33:p + 33 + b[p + 32]])
                if raw not in (b'\0', b'\1') and not b[p + 25] & 2:
                    where[d + raw.decode('ascii', 'replace').split(';')[0].upper()] = (d, p)
                p += b[p]
        order = sorted(src.files, key=lambda k: src.files[k][2])
        for path in sorted(add):                                   # behind the last file of the same directory
            d = path.rsplit('/', 1)[0] + '/'
            i = max(k for k, q in enumerate(order) if q.startswith(d))
            order.insert(i + 1, path)
        cur = max(k for k in fixed if k < 64) + 1
        done = 0
        total = sum(src.files[k][3] for k in src.files)
        for k in order:
            if k in drop:
                size, lba = 0, 0
            else:
                h = new.get(k, add.get(k))
                if h is not None:
                    data = h() if callable(h) else h
                    size = len(data)
                else:
                    data = None
                    size = src.files[k][3]
                n = (size + SECTOR - 1) // SECTOR
                lba = cur
                again = True
                while again:                                       # step over directories and tables
                    again = False
                    for q in range(lba, lba + max(n, 1)):
                        if q in fixed:
                            lba = q + 1
                            again = True
                            break
                    if n > 4096 and not again:
                        break
                g.seek(lba * SECTOR)
                if data is not None:
                    g.write(data)
                else:
                    src.f.seek(src.files[k][2] * SECTOR)
                    left = size
                    while left:
                        b = src.f.read(min(left, 1 << 22))
                        if not b:
                            raise BuildError('%s ends too early' % os.path.basename(src.path))
                        g.write(b)
                        left -= len(b)
                        tick()
                g.write(bytes(-size % SECTOR))
                data = None
                cur = lba + n
                if not size:
                    lba = 0
            d, p = where[k]
            b = dirs[d]
            struct.pack_into('<I', b, p + 2, lba)
            struct.pack_into('>I', b, p + 6, lba)
            struct.pack_into('<I', b, p + 10, size)
            struct.pack_into('>I', b, p + 14, size)
            done += src.files[k][3] if k in src.files else 0
            progress(done / max(total, 1), k)
            tick()
        for path, (lba, size) in src.dirs.items():
            g.seek(lba * SECTOR)
            g.write(dirs[path])
            cur = max(cur, lba + len(dirs[path]) // SECTOR)
        for l, b in fixed.items():
            if b is not None:
                g.seek(l * SECTOR)
                g.write(b)
        cur = max(cur, max(fixed) + 1)
        g.seek(16 * SECTOR + 80)
        g.write(struct.pack('<I', cur) + struct.pack('>I', cur))
        g.truncate(cur * SECTOR)
        g.close()
        return cur * SECTOR
    except BaseException:
        g.close()
        try:
            os.remove(out)
        except OSError:
            pass
        raise
