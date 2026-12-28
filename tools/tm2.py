"""tm2.py: read TIM2 images (the game's textures) and render them to PNG.

    python -X utf8 tools/tm2.py png OUTDIR FILE.tm2 [FILE.tm2 ...]
    python -X utf8 tools/tm2.py info FILE.tm2 [FILE.tm2 ...]
"""
import struct
import sys
from pathlib import Path

from PIL import Image


def pictures(data):
    """Yield (header dict, pixel bytes, palette bytes) for each picture."""
    if data[:4] != b"TIM2":
        raise ValueError("not TIM2")
    count = struct.unpack_from("<H", data, 6)[0]
    pos = 0x80 if data[5] == 1 else 0x10
    for _ in range(count):
        total, clut, img, hdr, colors, fmt, mips, cluttype, imgtype, w, h = struct.unpack_from("<IIIHHBBBBHH", data, pos)
        head = dict(off=pos, clut=clut, img=img, hdr=hdr, colors=colors, fmt=fmt, mips=mips, cluttype=cluttype,
                    imgtype=imgtype, w=w, h=h)
        yield head, data[pos + hdr:pos + hdr + img], data[pos + hdr + img:pos + hdr + img + clut]
        pos += total


def colour(raw, kind):
    """A list of RGBA tuples from 16-, 24- or 32-bit colour data."""
    if kind == 3:
        return [tuple(raw[i:i + 4]) for i in range(0, len(raw) - 3, 4)]
    if kind == 2:
        return [(*raw[i:i + 3], 255) for i in range(0, len(raw) - 2, 3)]
    out = []
    for (v,) in struct.iter_unpack("<H", raw[:len(raw) // 2 * 2]):
        out.append(((v & 31) * 255 // 31, ((v >> 5) & 31) * 255 // 31, ((v >> 10) & 31) * 255 // 31,
                    255 if v & 0x8000 else 0))
    return out


def decode(head, pix, pal):
    """One picture as an RGBA PIL image (mip level 0)."""
    w, h, kind = head["w"], head["h"], head["imgtype"]
    if kind in (4, 5):
        palette = colour(pal, head["cluttype"] & 0x3F)
        if kind == 5 and not head["cluttype"] & 0x80:  # CSM1: entries 8-15 and 16-23 of each 32 are swapped
            palette = [palette[(i & ~0x18) | ((i & 8) << 1) | ((i & 16) >> 1)] for i in range(len(palette))]
        if kind == 4:
            idx = [n for b in pix[:(w * h + 1) // 2] for n in (b & 15, b >> 4)]
        else:
            idx = list(pix[:w * h])
        px = [palette[i] if i < len(palette) else (255, 0, 255, 255) for i in idx[:w * h]]
    else:
        px = colour(pix, kind)[:w * h]
    im = Image.new("RGBA", (w, h))
    im.putdata(px)
    return im


def main(argv):
    if len(argv) < 2 or argv[0] not in ("png", "info"):
        print(__doc__)
        return 2
    if argv[0] == "info":
        for name in argv[1:]:
            for head, _, _ in pictures(Path(name).read_bytes()):
                print(name, head)
        return 0
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name in argv[2:]:
        for i, (head, pix, pal) in enumerate(pictures(Path(name).read_bytes())):
            decode(head, pix, pal).save(out / f"{Path(name).stem}{'_%d' % i if i else ''}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
