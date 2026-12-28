"""Tutorial cards of the EX attacks and assists (gfx.py `py` rows).

First call on a card: remove the Japanese. The name pill and the card background are the same on every card of one
colour (apart from palette noise), so they are rebuilt from a card of that colour whose own text is short.
Second call (after the title row has been drawn in white): turn the right part of the title yellow, as the original."""
import cv2
import numpy as np
from PIL import Image

from gfx import SRC

# colour at (183,20) identifies the theme
THEMES = [
    # pill donor, background donors as (first row, id)
    ("ca677bf580b2", [(96, "ca677bf580b2"), (101, "7d38fd6c266e")]),  # yellow
    ("8eef088d8435", [(90, "8eef088d8435")]),  # red
    ("8ef5126ba95c", [(96, "79a5263af0a9")]),  # light blue
    ("cf590a67a444", [(90, "cf590a67a444")]),  # green
    ("20d9f34eeb98", [(90, "20d9f34eeb98")]),  # pink
    ("149bc2a51649", [(90, "149bc2a51649")]),  # purple
    ("e0b548e758ed", [(90, "65e0cb14e520")]),  # blue (assist)
]


def load(key):
    return np.asarray(Image.open(SRC / f"{key}.png").convert("RGBA"))


def clean(a):
    ref = a[20, 183, :3].astype(int)
    pill, plates = min(THEMES, key=lambda t: np.abs(load(t[0])[20, 183, :3].astype(int) - ref).sum())
    out = a.copy()
    p = load(pill)
    # the pill's rounded bottom corners show the card's own artwork: leave them alone
    out[10:22, 14:144] = p[10:22, 14:144]
    out[10:25, 20:140] = p[10:25, 130:131]
    # column 183 is bare background; its dither is smoothed so that it does not turn into stripes
    column = a[5:138, 182:184].astype(float).mean(1)
    column = np.median([column[:-2], column[1:-1], column[2:]], 0).round().astype(np.uint8)
    for y in range(6, 136):  # row 136 is the thin line inside the frame: no text on it, and the median would lose it
        out[y, 184:right_edge(y)] = column[y - 6]
    for first, key in plates:
        out[first:137, 276:374] = load(key)[first:137, 276:374]  # the stars start right of x 276
    return out


def right_edge(y):
    """First column of the card's inner border on row y (rounded top corner)."""
    return {6: 368, 7: 369, 8: 371, 9: 372, 10: 373, 11: 373}.get(y, 374)


def yellow(a):
    out = a.copy()
    part = out[7:33, 184:376].astype(float)
    low = part[..., :3].min(-1)
    white = np.clip((low - 140) / 100, 0, 1)
    for y in range(7, 33):  # not the white frame of the card
        white[y - 7, right_edge(y) - 184:] = 0
        low[y - 7, right_edge(y) - 184:] = 0
    xs = np.nonzero((low > 215).any(0))[0]
    if len(xs):
        x0, x1 = xs.min(), xs.max()
        t = np.clip(((np.arange(part.shape[1]) - x0) / max(1, x1 - x0) - 0.3) / 0.35, 0, 1)
        part[..., 2] *= 1 - 0.72 * white * t[None, :]
        out[7:33, 184:376] = part.round().astype(np.uint8)
    return out


def brush_art(a):
    """Packy's card: take the brush kanji out of the cut-in picture (cream and brown on purple)."""
    rgb = a[..., :3].astype(int)
    warm = (rgb[..., 0] - rgb[..., 2] > 8) & ~((rgb[..., 0] - rgb[..., 2] > 90) & (rgb[..., 1] > 150))  # not the bat
    inside = np.zeros(warm.shape, bool)
    inside[27:122, 21:53] = True
    inside[25:116, 139:171] = True
    mask = cv2.dilate((warm & inside).astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
    out = a.copy()
    out[..., :3] = cv2.inpaint(a[..., :3].copy(), mask, 4, cv2.INPAINT_TELEA)
    return out


def draw(key, im, orig):
    a = np.asarray(im)
    if not np.array_equal(a, np.asarray(orig)):
        return Image.fromarray(yellow(a), "RGBA")
    out = clean(a)
    if key == "f5e97ba5b701":
        out = brush_art(out)
    return Image.fromarray(out, "RGBA")
