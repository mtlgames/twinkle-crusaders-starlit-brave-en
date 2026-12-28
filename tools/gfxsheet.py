"""gfxsheet.py: pack textures of docs/re/graphics.tsv onto labelled sheets at 1:1 or larger, on a dark or light mat.

    python -X utf8 tools/gfxsheet.py OUT_PREFIX [--grep REGEX] [--ids a,b] [--zoom 2] [--dir work/gfx_all] [--width 1400]

Writes OUT_PREFIX_1.png .. and prints the ids on each. --grep matches the whole row (group, source, id, what, text)."""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def rows():
    lines = (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, line.split("\t"))) for line in lines[1:]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--grep", default="")
    ap.add_argument("--ids", default="")
    ap.add_argument("--zoom", type=int, default=2)
    ap.add_argument("--dir", default="work/gfx_all")
    ap.add_argument("--width", type=int, default=1400)
    ap.add_argument("--height", type=int, default=1400)
    ap.add_argument("--mat", default="70,90,80")
    a = ap.parse_args()
    ids = a.ids.split(",") if a.ids else [r["id"] for r in rows() if re.search(a.grep, "\t".join(r.values()))]
    mat = tuple(map(int, a.mat.split(",")))
    x = y = h = 0
    n, page, names = 1, Image.new("RGB", (a.width, a.height), mat), []

    def flush():
        path = f"{a.out}_{n}.png"
        page.crop((0, 0, a.width, min(a.height, y + h))).save(path)
        print(path, " ".join(names))

    for i in ids:
        im = Image.open(ROOT / a.dir / f"{i}.png").convert("RGBA")
        im = im.resize((im.width * a.zoom, im.height * a.zoom), Image.NEAREST)
        if x and x + im.width > a.width:
            x, y, h = 0, y + h, 0
        if y and y + im.height + 14 > a.height:
            flush()
            n, page, names = n + 1, Image.new("RGB", (a.width, a.height), mat), []
            x = y = h = 0
        page.paste(im, (x, y + 13), im)
        ImageDraw.Draw(page).text((x + 2, y), i, fill=(255, 255, 0))
        names.append(i)
        x, h = x + im.width + 6, max(h, im.height + 16)
    if names:
        flush()


if __name__ == "__main__":
    main()
