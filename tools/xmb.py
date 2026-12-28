"""xmb.py: the PNG images the PSP menu shows (ICON0, PIC1), with the redrawn title logo.

    python -X utf8 tools/xmb.py [SHEET.png]      original beside English, 3x (default work/gfx/xmb.png)

ICON0 and PIC1 are on the disc twice (PSP_GAME, INSDIR) and once more inside GAMEINIT.CPK (entries 77, 78: the save data's
icon and background). INSDIR/ICON0 is ICON0 with the red caption "install data"."""
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx

LOGO = "4a3e9fce9653"
ICON, PIC, INSTALL = "/PSP_GAME/ICON0.PNG", "/PSP_GAME/PIC1.PNG", "/PSP_GAME/INSDIR/ICON0.PNG"
PATHS = (ICON, PIC, INSTALL, "/PSP_GAME/INSDIR/PIC1.PNG")
SAVE = {77: ICON, 78: PIC}  # GAMEINIT.CPK entry -> the same image on the disc
PLACE = {ICON: (0.379, -0.11, 15.72), PIC: (0.581, 100.13, 91.19)}  # scale, x, y of the logo texture (matched on the original)
CAPTION = {"font": "MPLUSRounded1c-Black.ttf", "size": 21, "min": 16, "xmin": 0.8, "fill": "#ff0000", "strokes": [[2, "#ffffff"]]}


def logo(path, size, place):
    """The logo texture scaled onto an empty image: float RGBA, premultiplied."""
    import cv2
    scale, x, y = place
    a = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255
    big = 8  # draw at 8x and average: the logo shrinks to 0.38
    m = np.float32([[scale * big, 0, (x + 0.5) * big - 0.5], [0, scale * big, (y + 0.5) * big - 0.5]])
    m[:, 2] -= scale * big / 2 - 0.5
    out = cv2.warpAffine(a, m, (size[0] * big, size[1] * big), flags=cv2.INTER_LINEAR)
    return cv2.resize(out, size, interpolation=cv2.INTER_AREA)


def draw(png, place, new_logo):
    import cv2
    im = np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).copy()
    size = im.shape[1], im.shape[0]
    old, new = logo(ROOT / f"work/gfx_all/{LOGO}.png", size, place), logo(new_logo, size, place)
    changed = np.abs(old - new).max(-1) > 6
    changed = cv2.dilate(changed.astype(np.uint8), np.ones((3, 3), np.uint8))
    hole = changed & (cv2.dilate((old[..., 3] > 6).astype(np.uint8), np.ones((3, 3), np.uint8)))
    ground = cv2.inpaint(im, hole | ((old[..., 3] > 6).astype(np.uint8) & changed), 4, cv2.INPAINT_TELEA)
    drawn = ground * (1 - new[..., 3:] / 255) + new[..., :3]
    return Image.fromarray(np.where(changed[..., None] > 0, drawn.round().clip(0, 255), im).astype(np.uint8))


def png(im, limit):
    """PNG no larger than the original file (the game may load it into a buffer of that size): where needed, the lowest
    colour bits go, blue first."""
    a = np.asarray(im.convert("RGB"))
    for mask in ((255, 255, 255), (255, 255, 254), (254, 255, 254), (254, 254, 254), (254, 254, 252), (252, 252, 252)):
        f = io.BytesIO()
        Image.fromarray(a & np.uint8(mask)).save(f, "PNG", optimize=True)
        if f.tell() <= limit:
            return f.getvalue()
    raise ValueError(f"PNG of {f.tell()} bytes does not fit {limit}")


def images(disc):
    """{disc path: English PNG} for the originals in disc."""
    new_logo = gfx.OUT / f"{LOGO}.png"
    if not new_logo.exists():
        raise SystemExit("the logo is not drawn yet: python -X utf8 tools/gfx.py render banners")
    icon, pic = (draw(disc[p], PLACE[p], new_logo) for p in (ICON, PIC))
    install = gfx.draw_text(icon.convert("RGBA"), (0, 55, 144, 25), "Install Data", CAPTION, "cm")
    return {p: png(im, len(disc[p])) for p, im in zip(PATHS, (icon, pic, install, pic))}


def main(out="work/gfx/xmb.png"):
    import build
    disc = build.read(*PATHS)
    page, y = Image.new("RGB", (480 * 2 + 10, 272 + 2 * 170), (60, 60, 60)), 0
    for path, new in list(images(disc).items())[:3]:
        k = 1 if path == PIC else 2
        for x, data in ((0, disc[path]), (490, new)):
            im = Image.open(io.BytesIO(data)).convert("RGB")
            page.paste(im.resize((im.width * k, im.height * k), Image.NEAREST), (x, y))
        y += im.height * k + 8
        print(path, len(disc[path]), "->", len(new))
    page.save(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
