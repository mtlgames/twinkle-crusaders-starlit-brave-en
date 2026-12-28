"""Glow layers of the `joins` group, derived from the redrawn text.

Name banners (C_NAME_*_CHILD), measured on the originals (work/gfx/joins/fit.py): an opaque grey picture, two cells.
Each is the banner's alpha at half size, centred horizontally and moved 1 px right and down, no extra blur, times a
horizontal ramp: cell 0 runs from black at 12% of the width to full at 80%, cell 1 is its mirror."""
import functools

import cv2
import numpy as np
from PIL import Image

import gfx

# glow layer -> (banner, cell height)
CHILDREN = {
    "8c84dcec44e2": ("3ff2e3930c5b", 35), "f855550b8850": ("39858e53c193", 28), "1b195e8f5b2c": ("06e106d80a3a", 28),
    "f50753acad75": ("b100ed5af67d", 28), "bd4cbc6f5711": ("58e3f35dccd4", 35), "ed5624ab819e": ("dc068113033e", 28),
    "8ea33609f2c2": ("720f3149a22e", 35), "836f6e7fdf1b": ("4670a1be1942", 28), "bf219134a308": ("525165b0d4e0", 35),
    "aee2adc67f62": ("ea62b449b2ac", 28), "4573594d2d0d": ("218c6850a7cd", 35), "589f1e2216ad": ("6db5b4fa1019", 28),
}


@functools.lru_cache(maxsize=None)
def banner(key):
    return gfx.render("joins", {key})[key]


def silhouette(alpha, width, height):
    """Half-size copy of the banner's alpha inside one cell."""
    ox = (width - alpha.shape[1] * 0.5) / 2 + 1
    m = np.float32([[0.5, 0, ox - 0.25], [0, 0.5, 1 - 0.25]])
    return cv2.warpAffine(cv2.GaussianBlur(alpha, (0, 0), 0.6), m, (width, height), flags=cv2.INTER_LINEAR)


def child(key, orig):
    big, ch = CHILDREN[key]
    alpha = np.asarray(banner(big))[..., 3].astype(np.float32) / 255
    old = np.asarray(orig)[..., 0]
    levels = np.unique(old).astype(float)
    top = levels.max()
    w = orig.width
    x = (np.arange(w) + 0.5) / w
    ramp = np.clip((x - 0.12) / 0.68, 0, 1)
    shape = silhouette(alpha, w, ch)
    out = np.zeros((orig.height, w), float)
    for cell, g in enumerate((ramp, ramp[::-1])):
        out[cell * ch:(cell + 1) * ch] = shape * g * top
    out = levels[np.abs(out[..., None] - levels).argmin(-1)].astype(np.uint8)
    rgba = np.dstack([out, out, out, np.full_like(out, 255)])
    return Image.fromarray(rgba, "RGBA")


# ---- staff roll ----

GLOWS = {"36217936d93d": "c898a8b46fda", "081fa33ba9a4": "5953c423ce2e", "5518ad398f30": "7abb6ba85de7"}

LOOK = {"fill": "#f4fdfe", "strokes": [[0.7, "#01acff"]], "glow": [1.5, "#0083fc", 1.1]}
WIDE = dict(LOOK, font="Nunito-wght.ttf@800", xmin=0.8, tracking=0.2)
NARROW = dict(LOOK, font="SairaSemiCondensed-Bold.ttf", xmin=0.6, tracking=0.3)
STARRED = dict(LOOK, font="MPLUSRounded1c-Black.ttf", xmin=0.8)  # Nunito has no star
EDGE = 0.7


def put(im, cell, y0, y1, text, size, x=None, width=None, font=WIDE):
    """One line whose capitals are centred on rows y0..y1 of the cell: centred in the cell, or from x to the right.
    A line too wide for `font` at its size is set in the narrow face."""
    cx, cy, cw, _ = cell
    if x is None:
        width = width or cw - (8 if cx == 0 else 4)  # the glow must stay on the texture
        left, align = cx + (cw - width) / 2, "cm"
    else:
        width = width or cw - x - 3
        left, align = cx + x, "lm"
    rect = (round(left - EDGE), cy + y0 - 4, round(width + 2 * EDGE), y1 - y0 + 8)
    if font is WIDE:
        try:
            return gfx.draw_text(im, rect, text, dict(font, size=size, min=size - 1), align)
        except ValueError:
            font = NARROW
            size += 0.5
    return gfx.draw_text(im, rect, text, dict(font, size=size, min=size - 2.5), align)


def stack(im, cell, lines):
    """Centred lines: (y0, y1, text) is a name, (y0, y1, text, 'h') a heading."""
    for y0, y1, text, *heading in lines:
        im = put(im, cell, y0, y1, text, 12 if heading else 13)
    return im


def guests(im, cell, column, rows):
    for y0, y1, source, name in rows:
        im = put(im, cell, y0, y1, f"From '{source}'", 13, x=10, width=column - 16)
        im = put(im, cell, y0, y1, name, 13, x=column)
    return im


PSP = "PSP\u00ae (PlayStation\u00aePortable) Edition"

# cell (x, y, w, h) -> centred lines
STACKS = {
    "c898a8b46fda": {
        (343, 180, 81, 91): [(11, 18, "Demon Design", "h"), (29, 39, "Ryoji"),
                             (54, 61, "Demon Art", "h"), (70, 80, "Nyantamaru")],
        (0, 288, 190, 143): [(12, 18, "Graphics", "h"), (28, 38, "FC-G Co., Ltd."),
                             (44, 54, "Sky Fish Limited Partnership"), (60, 70, "Toya Fujiwara"), (77, 86, "Suka"),
                             (93, 101, "ORETO"), (108, 118, "Mikan"), (125, 133, "Nectar-II")],
        (190, 289, 96, 144): [(11, 18, "Script & Direction", "h"), (28, 38, "Kyohei Tokimatsuri"),
                              (44, 54, "Mogutan"), (60, 70, "Mitsuhiro Kamishiro"), (77, 85, "MS-238"),
                              (93, 101, ".Oru"), (108, 118, "Shigeta"), (125, 134, "Tristy")],
        (286, 289, 104, 137): [(11, 17, "Battle Design", "h"), (28, 38, "Rei Kannagi"), (45, 54, "Shigeta"),
                               (60, 70, "Ikoraiza"), (84, 91, "Battle Effects", "h"), (102, 111, "Totomes"),
                               (118, 127, "Shubecchi")],
        (331, 426, 76, 67): [(11, 17, "Sales", "h"), (29, 38, "Sakai"), (45, 54, "Akaneko")],
        (84, 432, 86, 49): [(12, 18, "Producer", "h"), (29, 39, "Tomoyuki Miyashita")],
        (259, 432, 71, 49): [(8, 15, "Executive", "h"), (19, 26, "Producer", "h"), (33, 43, "Kiyoshi Takano")],
        (0, 433, 84, 46): [(10, 16, "BGM", "h"), (26, 36, "Amedio")],
        (170, 433, 89, 48): [(11, 17, "Program", "h"), (28, 38, "Ikoraiza")],
    },
    "5953c423ce2e": {
        (0, 0, 236, 215): [(11, 18, f"{PSP} Staff", "h"), (30, 36, "Programmers", "h"), (47, 57, "Masahiro Izumi"),
                           (63, 73, "Mitsutoshi Onoda"), (79, 89, "Kayoko Yamauchi"), (104, 110, "Designers", "h"),
                           (120, 130, "Hiroaki Kanemura"), (136, 146, "Mai Murakami"),
                           (152, 162, "Koichiro Iwashita"), (177, 183, "Planner", "h"), (193, 203, "Yusuke Fujino")],
        (237, 0, 244, 91): [(11, 17, "Casting", "h"), (28, 38, "Dash Enomoto (WAYUTA Co., Ltd.)"),
                            (53, 60, "Sound Effects Production", "h"),
                            (70, 80, "Hiroyuki Suzuki (WAYUTA Co., Ltd.)")],
        (273, 91, 90, 121): [(11, 18, "Promotion", "h"), (27, 37, "Yuko Fujimoto"), (43, 53, "Yasuyuki Yaguchi"),
                             (59, 69, "Akina Kikuchi"), (84, 90, "Publicity", "h"), (100, 110, "Satoko Amikura")],
        (398, 91, 108, 175): [(11, 17, "Special Thanks", "h"), (27, 37, "Nekoura"),
                              (43, 53, "Ashihata Ironworks"), (59, 69, "Keiichi"), (75, 85, "Kazuhiko Shinonome"),
                              (92, 101, "Hiroyuki Nagano"), (107, 117, "Yone Hattori"), (124, 133, "Hiroaki Okuma"),
                              (139, 149, "Mikio Okuma"), (156, 165, "Isao Okamoto")],
        (293, 212, 100, 49): [(11, 18, "Website", "h"), (28, 38, "Yori Asahina")],
        (0, 244, 134, 112): [(11, 17, "Graphics", "h"), (27, 37, "Tomomimi Shimon"), (44, 53, "Totomes"),
                             (60, 69, "Shubecchi"), (75, 85, "Yori Asahina"), (92, 102, "Lump of Sugar")],
        (134, 244, 116, 106): [(11, 18, "Background Art", "h"), (28, 38, "Charlie Ueshima"),
                               (45, 54, "Shubecchi"), (69, 76, "Extra Character Art", "h"), (87, 95, "Yaski")],
        (250, 266, 252, 49): [(11, 18, "Planning & Production", "h"), (28, 38, "ASCII Media Works Inc.")],
        (250, 315, 146, 48): [(11, 18, "Character Design & Art", "h"), (28, 38, "Rei Kannagi")],
        (396, 316, 107, 69): [(11, 17, "General Producers", "h"), (28, 38, "Norimichi Suzuki"),
                              (49, 58, "Goro Fukagawa")],
        (0, 359, 100, 147): [(11, 17, "Sales", "h"), (28, 38, "Hiroki Kano"), (47, 57, "Kadokawa Games"),
                             (67, 77, "Kozo Takahashi"), (87, 97, "Takahiro Oguma"),
                             (107, 117, "Toshinao Yamazoe"), (126, 136, "Masaki Noguchi")],
        (106, 359, 147, 107): [(11, 17, "Assistants", "h"), (28, 38, "Rie Oneda"), (47, 57, "Fumiya Abe"),
                               (69, 75, "Assistant Producer", "h"), (87, 96, "Kanae Maruo")],
    },
    "7abb6ba85de7": {
        (309, 0, 76, 95): [(10, 16, "Scenario", "h"), (28, 36, "Shigeta"), (44, 53, "Hideto Maruya"),
                           (59, 69, "Hozumi Nakamoto"), (76, 84, "Fumiya")],
    },
}

# cell -> x of the character column, (y0, y1, work, character)
GUESTS = {
    "c898a8b46fda": {
        (0, 0, 353, 87): (208, [(27, 38, "Fate/stay night", "New Magical Girl Rin"),
                                (47, 58, "Fate/stay night", "Engraved Spirit Saber"),
                                (67, 77, "Tetote Trion!", "Temari Tokura")]),
        (0, 88, 423, 91): (238, [(11, 22, "Flyable Heart", "Yui Inaba"),
                                 (31, 42, "Flyable Heart", "Suzuno Yukishiro"),
                                 (51, 61, "Shukufuku no Campanella", "Chelsea Arcot"),
                                 (70, 80, "Yoake Mae yori Ruriiro na", "Feena Fam Earthlight")]),
        (0, 180, 343, 108): (233, [(11, 20, "Shakugan no Shana", "Shana"),
                                   (29, 39, "Toradora!", "Taiga Aisaka"),
                                   (50, 59, "Strawberry Marshmallow", "Ana Coppola"),
                                   (69, 79, "Bludgeoning Angel Dokuro-chan", "Dokuro-chan"),
                                   (88, 98, "Ohime-sama Navigation", "Crystal Hoshikawa")]),
    },
}


def songs(im):
    theme = (0, 107, 261, 122)
    im = put(im, theme, 11, 17, "Theme Song", 12)
    im = put(im, theme, 28, 37, "'STAR\u2606CARNIVAL'", 13.5, font=STARRED)
    for y0, y1, label, value in [(42, 48, "Lyrics", "yuki-ka"),
                                 (53, 59, "Music & Arrangement", "Satoshi Yaginuma (fripSide)"),
                                 (64, 71, "VOCAL", "Emilina (CV: Asami Imai) /"),
                                 (76, 82, "", "Shio Asukai (CV: Akiko Hasegawa)")]:
        if label:
            im = put(im, theme, y0, y1, label, 11.5, x=9, width=96, font=NARROW)
        im = put(im, theme, y0, y1, value, 11.5, x=110, font=NARROW)
    main = (263, 107, 147, 70)
    im = put(im, main, 11, 17, "Main Theme", 12)
    im = put(im, main, 28, 36, "'Hoshi no Yuuki'", 13.5)
    for y0, y1, label, value in [(42, 48, "Lyrics/Music/Arrangement", "ESTi"), (53, 59, "VOCAL", "Sanch")]:
        im = put(im, main, y0, y1, label, 11.5, x=7, width=101, font=NARROW)
        im = put(im, main, y0, y1, value, 11.5, x=113, font=NARROW)
    return im


def edited_cells(key):
    cells = list(STACKS[key]) + list(GUESTS.get(key, {}))
    if key == "7abb6ba85de7":
        cells += [(0, 107, 261, 122), (263, 107, 147, 70)]
    return cells


@functools.lru_cache(maxsize=None)
def credits(key):
    im = Image.open(gfx.SRC / f"{key}.png").convert("RGBA")
    a = np.asarray(im).copy()
    for x, y, w, h in edited_cells(key):
        a[y:y + h, x:x + w] = 0
    im = Image.fromarray(a, "RGBA")
    for cell, lines in STACKS[key].items():
        im = stack(im, cell, lines)
    for cell, (column, rows) in GUESTS.get(key, {}).items():
        im = guests(im, cell, column, rows)
    if key == "c898a8b46fda":
        im = put(im, (0, 0, 353, 87), 10, 17, f"{PSP} Guest Characters", 12)
    return songs(im) if key == "7abb6ba85de7" else im


def glow(key, orig):
    """Measured on the originals: an opaque picture, the sharp layer's green channel (times alpha) blurred with sigma
    3.75 and no offset, x 1.24, tinted (0.30, 0.78, 1) and capped at the original's brightest blue. Only the redrawn
    cells are replaced, so the logos keep their own colours."""
    sharp = np.asarray(credits(GLOWS[key])).astype(np.float32)
    old = np.asarray(orig).copy()
    v = cv2.GaussianBlur(sharp[..., 1] * sharp[..., 3] / 255, (0, 0), 3.75) * 1.24
    v = np.minimum(v, old[..., 2].max())
    new = np.dstack([v * 0.30, v * 0.78, v, np.full_like(v, 255)]).round().astype(np.uint8)
    colours = np.unique(old.reshape(-1, 4), axis=0)
    if len(colours) <= 16:
        flat = new.reshape(-1, 4)
        new = colours[gfx.nearest(flat.astype(float), colours.astype(float))].reshape(new.shape)
    for x, y, w, h in edited_cells(GLOWS[key]):
        old[y:y + h, x:x + w] = new[y:y + h, x:x + w]
    return Image.fromarray(old, "RGBA")


def draw(key, im, orig):
    if key in CHILDREN:
        return child(key, orig)
    return glow(key, orig) if key in GLOWS else credits(key)
