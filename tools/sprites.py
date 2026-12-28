"""sprites.py: the sprite records of GAMEINIT.CPK scenario/GraphicARC.bin (docs/re/graphics.md, Sprite records).

    python -X utf8 tools/sprites.py ID|FILE [..]           sprites cut from a texture: name, screen x,y, cell u,v,w,h
    python -X utf8 tools/sprites.py sheet ID OUT.png [--zoom 2]   the texture (the redraw if gfx/out has it), cells outlined

Each record names its texture file, screen position and cell. Text drawn outside its cell is cut off, so either keep to
the cell or change the record: rows of gfx/sprites/GROUP.tsv (sprite, x, y, u, v, w, h, note; - keeps a value) are
written by the build, title menu buttons with their box and animation (AnmARC.bin). `gfx.py check` reports text that no
single cell holds."""
import argparse
import functools
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import writelog
EDITS = ROOT / "gfx/sprites"
SIZE = 3692
POS, CELL, FILE = 3580, 3660, 100  # f32 x, y; i32 u, v, w, h; char[64]
WIPE = 3676  # i32 x, y, x, y: where the strip that uncovers a plate's text starts, from the text's left (SYS_PL_NAMEJ*)
# The strip's width is in the plates' animations (AnmARC.bin), i32 at 36 in 1/1024 of the screen's width. It must cover
# the whole cell: a name's 169 px from WIPE = -4 on, a time's 83 px from 0. {animation: (original, new)}
WIPE_WIDTH = {"SYS_PL_NAMEJF": (358, 384), "SYS_PL_NAMEJB": (358, 384),    # 168 -> 180 px
              "SYS_PL_TIMEF": (128, 192), "SYS_PL_TIMEB": (128, 192)}      # 60 -> 90 px
BOX = 3572  # i32 w, h of a record without a picture of its own: title menu buttons (SYS_TB01_BTN02), effects


LZ = {0xA1: 9, 0xA2: 10, 0xA3: 11}  # bits of the distance in a match; the other bits hold the length - 3


def unpack_lz(d):
    """Flag words as in unpack: flag 0 = one byte, flag 1 = u16be match."""
    end, bits = 4 + int.from_bytes(d[1:4], "big"), LZ[d[0]]
    p, out = 4, bytearray()
    while p < end:
        flags = int.from_bytes(d[p:p + 4], "big")
        p += 4
        for i in range(32):
            if p >= end:
                break
            if flags >> i & 1:
                v = int.from_bytes(d[p:p + 2], "big")
                p += 2
                back = v & (1 << bits) - 1
                if not 0 < back <= len(out):
                    raise ValueError("match before the start")
                for _ in range((v >> bits) + 3):
                    out.append(out[-back])
            else:
                out.append(d[p])
                p += 1
    if p != end:
        raise ValueError("packed length")
    return bytes(out)


def unpack(d):
    """Run-length packing: 0xA8 counts u16 of bytes, 0xA6 u8 of bytes, 0xA9 u16 of 16-bit units. 0xA1-0xA3: LZ."""
    if d[0] in LZ:
        return unpack_lz(d)
    count, unit = {0xA8: (2, 1), 0xA6: (1, 1), 0xA9: (2, 2)}[d[0]]
    end = 4 + int.from_bytes(d[1:4], "big")
    p, out = 4, bytearray()
    while p < end:
        flags = int.from_bytes(d[p:p + 4], "big")
        p += 4
        for i in range(32):
            if p >= end:
                break
            n = int.from_bytes(d[p:p + count], "big")
            p += count
            if flags >> i & 1:
                out += d[p:p + unit] * n
                p += unit
            else:
                out += d[p:p + n * unit]
                p += n * unit
    if p != end:
        raise ValueError("packed length")
    return bytes(out)


def pack(raw):
    """0xA8 form."""
    parts, i, lit = [], 0, 0
    while i < len(raw):
        j = i
        while j < len(raw) and raw[j] == raw[i] and j - i < 0xFFFF:
            j += 1
        if j - i > 2:  # the original packer's choice: every 0xA8 record comes back byte for byte
            if i > lit:
                parts.append((0, raw[lit:i]))
            parts.append((1, j - i, raw[i]))
            lit = j
        i = j
    if lit < len(raw):
        parts.append((0, raw[lit:]))
    body = bytearray()
    for n in range(0, len(parts), 32):
        group = parts[n:n + 32]
        body += sum(1 << i for i, p in enumerate(group) if p[0]).to_bytes(4, "big")
        for p in group:
            body += p[1].to_bytes(2, "big") + bytes([p[2]]) if p[0] else len(p[1]).to_bytes(2, "big") + p[1]
    out = b"\xa8" + len(body).to_bytes(3, "big") + body
    return out + b"\xff" * (-len(out) % 4)


def members(data):
    """[(name, bytes)] of an index + data file (28-byte entries, the last one has no name)."""
    index, p = [], 0
    while True:
        at, name = struct.unpack_from("<I24s", data, p)
        index.append((at, name))
        p += 28
        if not name.strip(b"\0"):
            break
    if index[0][0] != p:
        raise ValueError(f"index ends at {p:#x}, data starts at {index[0][0]:#x}")
    return [(name, data[at:end]) for (at, name), (end, _) in zip(index, index[1:])], index[-1][1]


def rebuild(data, edits, member="GraphicARC.bin"):
    """The archive with edits {sprite name: raw 3692-byte record}, logged word by word as member/sprite."""
    files, last = members(data)
    edits = dict(edits)
    at, index, body = 28 * (len(files) + 1), bytearray(), bytearray()
    for name, blob in files:
        key = name.split(b"\0")[0].decode("ascii")
        if key in edits:
            old, new = unpack(blob), edits.pop(key)
            if len(old) != len(new):
                raise ValueError(f"{key}: record size changed")
            writelog.LOG[f"{member}/{key}"] = [(i, old[i:i + 4], new[i:i + 4], f"sprite {key}")
                                               for i in range(0, len(old), 4) if old[i:i + 4] != new[i:i + 4]]
            blob = pack(new)
        index += struct.pack("<I24s", at + len(body), name)
        body += blob
    if edits:
        raise ValueError(f"no such sprites: {sorted(edits)}")
    return bytes(index + struct.pack("<I24s", at + len(body), last) + body)


@functools.lru_cache(maxsize=None)
def archive(member="GraphicARC.bin"):
    """(entry number in GAMEINIT.CPK, bytes) of the sprite archive, or of AnmARC.bin."""
    import build
    import cpk
    import crilayla
    path = build.DISK.format("GAMEINIT")
    a = cpk.Archive(build.read(path)[path])
    i = next(i for i, e in enumerate(a.entries) if e.name == member)
    return i, crilayla.decompress(a.read(i))


def animated(edits):
    """{animation: raw record} of AnmARC.bin for edited sprites {name: raw record}. A title menu button's animation holds
    its own copy of the cell of its pictures: i32 w and h times about 2.4, u and v times 2."""
    out = {}
    files = {n.split(b"\0")[0].decode("ascii"): b for n, b in members(archive("AnmARC.bin")[1])[0]}
    for name, raw in edits.items():
        button = re.sub(r"BASE(?=\d+$)", "BTN", name)
        if button == name or button not in files:
            continue
        old, new = (struct.unpack_from("<4i", r, CELL) for r in (records()[0][name][1], raw))
        anm = unpack(files[button])
        was = [k for k in range(224, len(anm) - 15, 4) if struct.unpack_from("<2i", anm, k + 8) == (2 * old[0], 2 * old[1])
               and abs(2.4 * old[2] - struct.unpack_from("<i", anm, k)[0]) < 4]
        if len(was) != 3:
            raise ValueError(f"{button}: {len(was)} cells like {name}'s, not 3")
        anm = bytearray(anm)
        for k in was:
            struct.pack_into("<4i", anm, k, int(2.4 * new[2]), int(2.4 * new[3]), 2 * new[0], 2 * new[1])
        out[button] = bytes(anm)
    for name, (old, new) in WIPE_WIDTH.items():
        if any(sprite.startswith(name) for sprite in edits):
            anm = bytearray(unpack(files[name]))
            if struct.unpack_from("<i", anm, 36)[0] != old:
                raise ValueError(f"{name}: the wipe is not {old} wide")
            struct.pack_into("<i", anm, 36, new)
            out[name] = bytes(anm)
    return out


def wipes():
    """[(sprite, first, end, cell width)]: the px of a plate's cell that its wipe uncovers, for tests."""
    out = []
    for name, raw in edited().items():
        width = WIPE_WIDTH.get(name[:-3])
        if width:
            start = struct.unpack_from("<i", raw, WIPE)[0]
            out.append((name, start, start + width[1] * 480 // 1024, struct.unpack_from("<i", raw, CELL + 8)[0]))
    return out


@functools.lru_cache(maxsize=1)
def records():
    """{sprite: (texture file, raw record)}, and the names of the records packed another way."""
    good, other = {}, []
    for name, blob in members(archive()[1])[0]:
        key = name.split(b"\0")[0].decode("ascii")
        raw = unpack(blob)
        if len(raw) == SIZE:
            good[key] = raw[FILE:FILE + 64].split(b"\0")[0].decode("cp932").lower(), raw
        else:
            other.append(key)
    return good, other


def files_of(key):
    """Texture ids and file names both work: the file stems that hold a texture."""
    out = set()
    for line in (ROOT / "work/gfx_all.tsv").read_text(encoding="utf-8").splitlines():
        k, source = line.split("\t")[:2]
        if k == key:
            out.add(source.rsplit("/", 1)[-1].split(".")[0].lower())
    return out or {key.lower()}


def cells(key):
    """[(sprite, x, y, u, v, w, h)] with the edits applied; w = 0: the whole texture."""
    stems = files_of(key)
    out, new = [], edited()
    for name, (file, raw) in records()[0].items():
        if file in stems:
            raw = new.get(name, raw)
            out.append((name, *(round(v) for v in struct.unpack_from("<2f", raw, POS)), *struct.unpack_from("<4i", raw, CELL)))
    return sorted(out, key=lambda r: (r[4], r[3], r[0]))


def edited():
    """{sprite: raw record} from gfx/sprites/*.tsv."""
    out = {}
    for path in sorted(EDITS.glob("*.tsv")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith(("#", "sprite\t")):
                continue
            name, *values = line.split("\t")[:7]
            if name in out:
                raise ValueError(f"{path.name}: {name} is edited twice")
            if len(values) != 6 or name not in records()[0]:
                raise ValueError(f"{path.name}: bad row {line!r}")
            raw = bytearray(records()[0][name][1])
            for i, v in enumerate(values):
                if v != "-":
                    if i < 2:
                        struct.pack_into("<f", raw, POS + 4 * i, float(v))
                    else:
                        struct.pack_into("<i", raw, CELL + 4 * (i - 2), int(v))
            if name.startswith("SYS_PL_NAMEJ"):
                for at in (WIPE, WIPE + 8):
                    struct.pack_into("<i", raw, at, -4)
            out[name] = bytes(raw)
    for name, raw in list(out.items()):  # the title menu draws a button's pictures into the button's own box
        button = re.sub(r"BASE(?=\d+$)", "BTN", name)
        if button != name and button in records()[0] and button not in out:
            box = bytearray(records()[0][button][1])
            box[POS:POS + 8] = raw[POS:POS + 8]
            box[BOX:BOX + 8] = raw[CELL + 8:CELL + 16]
            out[button] = bytes(box)
    return out


def problems(key, new, orig, rects):
    """Texts of a redrawn texture that no single cell holds: rects are the boxes they were drawn into."""
    import numpy as np
    boxes = [(u, v, u + w, v + h) for _, _, _, u, v, w, h in cells(key)]
    if not boxes or any(b[0] == b[2] for b in boxes):
        return []  # not a script sprite, or one that shows the whole texture
    a, b = np.asarray(new).astype(int), np.asarray(orig).astype(int)
    drawn = (a[..., 3] > 40) & (abs(a - b).max(2) > 24)
    shown = np.zeros(drawn.shape, bool)
    for u0, v0, u1, v1 in boxes:
        shown[v0:v1, u0:u1] = True
    out = []
    for x, y, w, h in rects:
        ys, xs = np.nonzero(drawn[y:y + h, x:x + w])
        old = b[y:y + h, x:x + w, 3] > 40
        if old.any() and (old & shown[y:y + h, x:x + w]).sum() < 0.1 * old.sum():
            continue  # no record shows the original text either: unused, or cut out by the program
        if len(xs):
            x0, y0, x1, y1 = x + xs.min(), y + ys.min(), x + xs.max() + 1, y + ys.max() + 1
            if not any(u0 <= x0 and v0 <= y0 and x1 <= u1 and y1 <= v1 for u0, v0, u1, v1 in boxes):
                out.append(f"{key}: ink {x0},{y0},{x1 - x0},{y1 - y0} of rect {x},{y},{w},{h} is in no single sprite cell")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("args", nargs="+")
    ap.add_argument("--zoom", type=int, default=2)
    a = ap.parse_args()
    if a.args[0] == "sheet":
        from PIL import Image, ImageDraw
        key, out = a.args[1:3]
        new = ROOT / f"gfx/out/{key}.png"
        im = Image.open(new if new.exists() else ROOT / f"work/gfx_all/{key}.png").convert("RGBA")
        page = Image.new("RGBA", im.size, (70, 90, 80, 255))
        page.alpha_composite(im)
        z = a.zoom
        page = page.resize((im.width * z, im.height * z), Image.NEAREST)
        d = ImageDraw.Draw(page)
        for _, _, _, u, v, w, h in cells(key):
            if w:
                d.rectangle((u * z, v * z, (u + w) * z - 1, (v + h) * z - 1), outline=(255, 255, 0))
        page.convert("RGB").save(out)
        return 0
    for key in a.args:
        print(key, "files:", " ".join(sorted(files_of(key))))
        for name, x, y, u, v, w, h in cells(key):
            print(f"  {name}  screen {x},{y}  cell " + (f"{u},{v},{w},{h}" if w else "whole texture"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
