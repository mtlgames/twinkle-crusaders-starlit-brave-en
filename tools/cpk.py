"""Named CRI CPKs in DISK2. Entry and @UTF reader from translate-retro-game/scripts/cpk.py."""
import struct
from collections import namedtuple

Entry = namedtuple('Entry', 'dir name off size csize id')
SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 9: 8, 0xA: 4, 0xB: 8}

class Utf:
    """@UTF table. rows[i][col] = value; pos[i][col] = absolute file offset of the row cell (for in-place patching)."""
    def __init__(self, b, base=0):
        assert b[base:base + 4] == b'@UTF', b[base:base + 4]
        self.base = base; t = base + 8
        size, rows_off, str_off, data_off, name_off, ncols, rowlen, nrows = struct.unpack_from('>IIIIIHHI', b, base + 4)
        self.t = t; self.rows_off = rows_off; self.rowlen = rowlen
        strs = b[t + str_off:t + data_off]
        self.s = lambda o: strs[o:strs.index(b'\0', o)].decode('utf-8', 'replace')
        p = base + 32; self.cols = []
        for _ in range(ncols):
            flag = b[p]; p += 1
            nm = self.s(struct.unpack_from('>I', b, p)[0]); p += 4
            ty, st = flag & 0xF, flag & 0xF0
            const = None
            if st == 0x30: const, p = self.val(b, p, ty, data_off)
            self.cols.append((nm, ty, st, const))
        self.rows, self.pos = [], []
        for r in range(nrows):
            q = t + rows_off + r * rowlen; row, pos = {}, {}
            for nm, ty, st, const in self.cols:
                if st == 0x30: row[nm] = const
                elif st == 0x50:
                    pos[nm] = q; row[nm], q = self.val(b, q, ty, data_off)
                else: row[nm] = None
            self.rows.append(row); self.pos.append(pos)
        self.types = {nm: ty for nm, ty, st, c in self.cols}

    def val(self, b, p, ty, data_off):
        if ty in (0, 1): return b[p], p + 1
        if ty in (2, 3): return struct.unpack_from('>H', b, p)[0], p + 2
        if ty in (4, 5): return struct.unpack_from('>I', b, p)[0], p + 4
        if ty in (6, 7): return struct.unpack_from('>Q', b, p)[0], p + 8
        if ty == 8: return struct.unpack_from('>f', b, p)[0], p + 4
        if ty == 0xA: return self.s(struct.unpack_from('>I', b, p)[0]), p + 4
        if ty == 0xB:
            o, n = struct.unpack_from('>II', b, p); return ('data', self.t + data_off + o, n), p + 8
        raise ValueError(ty)

    def set(self, buf, i, col, v, shift=0):
        """Patch row i's cell in bytearray buf (only row-stored numeric columns)."""
        ty = self.types[col]; p = self.pos[i][col] + shift
        buf[p:p + SIZES[ty]] = v.to_bytes(SIZES[ty], 'big')


class Archive:
    """Members are indexed by TOC row. Even (directory, name, ID) can repeat."""

    def __init__(self, data):
        self.data = data
        self.header = Utf(data, 16)
        h = self.header.rows[0]
        self.toc = Utf(data, h["TocOffset"] + 16)
        self.base = min(h["ContentOffset"], h["TocOffset"])
        self.entries = [
            Entry(t["DirName"], t["FileName"], self.base + t["FileOffset"],
                  t["ExtractSize"], t["FileSize"], t["ID"])
            for t in self.toc.rows
        ]

    def read(self, index):
        """Stored bytes, including any CRILAYLA wrapper."""
        e = self.entries[index]
        return self.data[e.off:e.off + e.csize]

    def rebuild(self, replacements):
        """Repack in physical order, storing replacements (TOC row -> bytes) uncompressed."""
        if replacements.keys() - range(len(self.entries)):
            raise ValueError("unknown CPK row")
        h = self.header.rows[0]
        start, toc = h["ContentOffset"], h["TocOffset"]
        trailing = toc > start
        out = bytearray(self.data[:start])
        offsets = {}
        sizes = {}
        for i in sorted(range(len(self.entries)), key=lambda i: self.entries[i].off):
            out.extend(bytes(-len(out) % h["Align"]))
            offsets[i] = len(out) - self.base
            if i in replacements:
                data = replacements[i]
                sizes[i] = (len(data), len(data))
            else:
                data = self.read(i)
                sizes[i] = (len(data), self.entries[i].size)
            out.extend(data)

        # v3 keeps TOC, GTOC and ETOC together after the last padded member.
        # v7 puts the tables in the prefix and omits the final sector padding.
        shift = 0
        pad = -len(out) % h["Align"]
        if trailing:
            out.extend(bytes(pad))
            shift = len(out) - toc
            out.extend(self.data[toc:])
            for key in ("TocOffset", "GtocOffset", "EtocOffset"):
                self.header.set(out, 0, key, h[key] + shift)
        else:
            self.header.set(out, 0, "ContentSize", len(out) + pad - start)

        # Both v7 totals include an extra copy of the extracted byte count.
        stored_total = sum(c for c, u in sizes.values())
        extracted_total = sum(u for c, u in sizes.values())
        extra = extracted_total if h["Version"] == 7 else 0
        self.header.set(out, 0, "EnabledDataSize", stored_total + extra)
        self.header.set(out, 0, "EnabledPackedSize", extracted_total + extra)
        for i, (stored, extracted) in sizes.items():
            self.toc.set(out, i, "FileOffset", offsets[i], shift)
            self.toc.set(out, i, "FileSize", stored, shift)
            self.toc.set(out, i, "ExtractSize", extracted, shift)
        return bytes(out)
