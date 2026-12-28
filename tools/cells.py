"""cells.py: sprite cells of the system textures, from the executable's tables (docs/re/graphics.md, Sprite tables).

    python -X utf8 tools/cells.py ID [ID ..]      cells that fit the ink of a texture: elf offset, screen x,y, u,v,w,h
    python -X utf8 tools/cells.py near OFFSET [N] N records before and after an elf offset, as raw numbers
    python -X utf8 tools/cells.py sheet ID OUT.png [--zoom 2]   the texture with every such cell outlined

A record is six 32-bit integers: screen x, screen y, u, v, width, height. The table does not name its texture, so a
listed cell is a candidate: trust runs of neighbouring offsets, not single hits. Text drawn outside its cell is cut.
gfx/cells/*.tsv hold the changes the build makes (elf offset, old six numbers, new six numbers, note).
Menu and map sprites are not here but in GraphicARC.bin: tools/sprites.py."""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ELF = ROOT / "work/elf/EBOOT.ELF"
START, END = 0x17ED08, 0x184400
PATCH = ROOT / "gfx/cells"
sys.path.insert(0, str(ROOT / "tools"))
import writelog


def elf():
    if not ELF.exists():
        sys.path.insert(0, str(ROOT / "tools"))
        import build
        import extract
        ELF.parent.mkdir(parents=True, exist_ok=True)
        ELF.write_bytes(extract.executable(build.read(extract.EBOOT)[extract.EBOOT]))
    return ELF.read_bytes()


def find(key):
    """[(offset, (x, y, u, v, w, h))] of records whose cell holds whole pieces of the texture's ink."""
    im = Image.open(ROOT / f"work/gfx_all/{key}.png").convert("RGBA")
    ink = np.asarray(im)[..., 3] > 60
    total = np.pad(ink.cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    def count(x0, y0, x1, y1):
        return total[y1, x1] - total[y0, x1] - total[y1, x0] + total[y0, x0]

    data = np.frombuffer(elf()[START:END], "<i4")
    hits = []
    for i in range(len(data) - 5):
        x, y, u, v, w, h = map(int, data[i:i + 6])
        if not (-600 <= x <= 600 and -400 <= y <= 400 and u >= 0 and v >= 0 and w >= 8 and h >= 8):
            continue
        if u + w > im.width + 1 or v + h > im.height + 1:
            continue
        x1, y1 = min(u + w, im.width), min(v + h, im.height)
        n = count(u, v, x1, y1)
        if n < 0.1 * w * h:
            continue
        # no ink may cross the border (ink one pixel inside and one pixel outside)
        cut = 0
        if u:
            cut += (ink[v:y1, u - 1] & ink[v:y1, u]).sum()
        if x1 < im.width:
            cut += (ink[v:y1, x1 - 1] & ink[v:y1, x1]).sum()
        if v:
            cut += (ink[v - 1, u:x1] & ink[v, u:x1]).sum()
        if y1 < im.height:
            cut += (ink[y1 - 1, u:x1] & ink[y1, u:x1]).sum()
        ys, xs = np.nonzero(ink[v:y1, u:x1])
        slack = max(xs.min(), ys.min(), w - 1 - xs.max(), h - 1 - ys.max())
        if cut <= 1 and slack <= 12:
            hits.append((START + 4 * i, (x, y, u, v, w, h)))
    return hits


def patches():
    """[(offset, old, new)] from gfx/cells/*.tsv."""
    rows = []
    for path in sorted(PATCH.glob("*.tsv")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith(("#", "offset")):
                at, old, new = line.split("\t")[:3]
                rows.append((int(at, 16), tuple(map(int, old.split(","))), tuple(map(int, new.split(",")))))
    return rows


def apply(image):
    """Write the cell changes into a decrypted executable (bytearray)."""
    for at, old, new in patches():
        if len(old) != 6 or len(new) != 6 or not START <= at < END:
            raise ValueError(f"bad cell row {at:#x}")
        if tuple(np.frombuffer(bytes(image[at:at + 24]), "<i4")) != old:
            raise ValueError(f"cell {at:#x} is not {old}")
        writelog.put("eboot", image, at, np.array(new, "<i4").tobytes(), "sprite cell")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("args", nargs="+")
    ap.add_argument("--zoom", type=int, default=2)
    a = ap.parse_args()
    if a.args[0] == "near":
        at, n = int(a.args[1], 16), int(a.args[2]) if len(a.args) > 2 else 6
        for i in range(-n, n + 1):
            print(hex(at + 24 * i), tuple(map(int, np.frombuffer(elf()[at + 24 * i:at + 24 * i + 24], "<i4"))))
        return 0
    if a.args[0] == "sheet":
        key, out = a.args[1:3]
        im = Image.open(ROOT / f"work/gfx_all/{key}.png").convert("RGBA")
        page = Image.new("RGBA", im.size, (70, 90, 80, 255))
        page.alpha_composite(im)
        page = page.resize((im.width * a.zoom, im.height * a.zoom), Image.NEAREST)
        d = ImageDraw.Draw(page)
        for at, (_, _, u, v, w, h) in find(key):
            z = a.zoom
            d.rectangle((u * z, v * z, (u + w) * z - 1, (v + h) * z - 1), outline=(255, 255, 0))
        page.convert("RGB").save(out)
        return 0
    for key in a.args:
        print(key)
        for at, r in find(key):
            print(f"  {at:#x}  screen {r[0]},{r[1]}  cell {r[2]},{r[3]},{r[4]},{r[5]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
