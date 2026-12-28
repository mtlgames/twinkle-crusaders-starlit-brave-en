"""Textures of group `battle` that the TSV generator cannot draw; called for rows whose erase is `py`."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import gfx

FONT_SLANT = "Kanit-BoldItalic.ttf"
FONT_ROUND = "MPLUSRounded1c-Black.ttf"
FONT_COND = "SairaCondensed-ExtraBold.ttf"


def put(im, rect, text, align="cm", **style):
    base = {"font": FONT_SLANT, "size": 12, "min": 7, "xmin": 0.6, "fill": "#ffffff", "spill": 1}
    return gfx.draw_text(im, rect, text, {**base, **style}, align)


def turned(im, centre, text, angle, **style):
    """Text rotated by angle (degrees, counter-clockwise) about centre."""
    base = {"font": FONT_ROUND, "size": 40, "min": 10, "xmin": 0.6, "fill": "#ffffff", "_align": "cm"}
    style = {**base, **style}
    layer, *_ = gfx.lettering(text, style, style.pop("width", 200), style.pop("height", 80))
    layer = layer.crop(layer.getbbox()).rotate(angle, Image.BICUBIC, expand=True)
    full = Image.new("RGBA", im.size)
    full.paste(layer, (round(centre[0] - layer.width / 2), round(centre[1] - layer.height / 2)))
    return Image.alpha_composite(im, full)


def clear(im, x0, y0, x1, y1):
    im.paste((0, 0, 0, 0), (x0, y0, x1, y1))


# ---- element attack-level labels (btl_filesE2_1), their silhouettes and glow mask ----

CELLS = {"FIRE": (1, 1), "AQUA": (78, 1), "THUNDER": (155, 1), "LIGHT": (1, 51), "DARK": (78, 51),
         "RANDOM": (155, 51), "NEUTRAL": (1, 237)}
RIMS = {"FIRE": "#e8200c", "AQUA": "#008cf0", "THUNDER": "#ee7800", "LIGHT": "#0cac0c", "DARK": "#d000b8",
        "RANDOM": "#6c6c70", "NEUTRAL": "#1c4a98"}
TOTALS = {(0, 202): "#e8200c", (32, 202): "#008cf0", (64, 202): "#ee7800", (96, 202): "#0cac0c",
          (128, 202): "#d000b8", (160, 202): "#6c6c70", (160, 231): "#1c4a98"}
W, H = 76, 49
PINK = np.array((241, 127, 136), float)


def element_label(orig, name):
    u, v = CELLS[name]
    cell = np.asarray(orig.crop((u, v, u + W, v + H))).copy()
    yy, xx = np.mgrid[0:H, 0:W]
    inside = (xx - 17) ** 2 + (yy - 17) ** 2 <= 16.3 ** 2
    mirrored = cell[yy, np.clip(34 - xx, 0, W - 1)]
    hidden = (xx >= (18 if name == "THUNDER" else 20)) & (yy >= 18)
    cell[hidden & inside] = mirrored[hidden & inside]
    if name == "THUNDER":  # the bolt is not symmetric: plain background inside the rim instead
        core = hidden & ((xx - 17) ** 2 + (yy - 17) ** 2 <= 13 ** 2)
        cell[core] = cell[yy, 6][core]
    cell[~inside] = 0
    im = Image.fromarray(cell, "RGBA")
    rim = RIMS[name]
    look = dict(strokes=[[1.5, rim]], xmin=0.6)
    # element name: a large initial where the kanji stood, the rest small (as "RANDOM" is set in the original)
    big = 15
    im = put(im, (21, 19, 13, 15), name[0], "lb", size=big, **look)
    start = 21 + round(gfx.font(FONT_SLANT, 60).getlength(name[0]) * big / 60) + (-1 if name[0] == "A" else 1)
    rest = name[1:]
    wide = gfx.font(FONT_SLANT, 80).getlength(rest) * 9 / 80 + 4
    im = put(im, (start, 23, min(W - start, round(wide) + 1), 11), rest, "lb", size=9, **look)
    im = put(im, (28, 35, 48, 13), "ATTACK LV", "rb", size=11.5, font=FONT_COND, skew=0.2, **look)
    return im


def total_cell(orig, key):
    u, v = key
    im = orig.crop((u, v, u + 32, v + 16))
    clear(im, 0, 0, 30, 14)
    return put(im, (0, 1, 28, 13), "TOTAL", "cm", size=10.5, font=FONT_COND, skew=0.2, strokes=[[1.4, TOTALS[key]]])


def silhouette(alpha, size):
    """The pink-on-white layer under a label, `size` = (w, h)."""
    a = np.zeros((size[1], size[0]), np.uint8)
    a[:alpha.shape[0], :alpha.shape[1]] = alpha
    a = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    a = np.clip(a.astype(float) * 1.6 / 255, 0, 1)[..., None]
    rgb = 255 * (1 - a) + PINK * a
    return Image.fromarray(np.dstack([rgb, np.full(a.shape[:2], 255.0)]).round().astype(np.uint8), "RGBA")


def labels(orig):
    out = orig.copy()
    done = {}
    for name, (u, v) in CELLS.items():
        done[name] = element_label(orig, name)
        out.paste(done[name], (u, v))
        at = (78, 237) if name == "NEUTRAL" else (u, v + 100)
        out.paste(silhouette(np.asarray(done[name])[..., 3], (W, H)), at)
    for key in TOTALS:
        out.paste(total_cell(orig, key), key)
    # silhouette of TOTAL and its bar
    shape = np.zeros((25, 30), np.uint8)
    shape[:16] = np.asarray(out.crop((0, 202, 30, 218)))[..., 3]
    shape[15:25] = np.maximum(shape[15:25], np.asarray(out.crop((0, 217, 30, 227)))[..., 3])
    out.paste(silhouette(shape, (30, 25)), (192, 202))
    return out


def glow_mask(orig):
    src = Image.open(gfx.SRC / "f1e36cb7eb51.png").convert("RGBA")
    out = orig.copy()
    thunder = element_label(src, "THUNDER")
    for top, extra, at in ((0, total_cell(src, (64, 202)), (1, 31)), (60, src.crop((64, 217, 94, 231)), (0, 34))):
        both = Image.new("RGBA", (85, 59))
        label = Image.new("RGBA", both.size)
        label.paste(thunder, (5, 4))
        small = Image.new("RGBA", both.size)
        small.paste(extra, (5 + at[0], 4 + at[1]))
        both = Image.alpha_composite(label, small)
        px = np.asarray(both).astype(int)
        shape = px[..., 3] > 60
        # letters and icon white, their outlines grey, as in the original mask
        letters = shape & (px[..., :3].min(-1) > 170)
        icon = np.zeros(shape.shape, bool)
        icon[4:38, 5:40] = shape[4:38, 5:40] & ~((np.arange(35) >= 20) & (np.arange(34)[:, None] >= 20))
        core = np.where(letters | icon, 255, np.where(shape, 165, 0)).astype(np.uint8)
        soft = cv2.GaussianBlur(core, (0, 0), 3).astype(float) * 1.25
        light = np.maximum(core, soft.clip(0, 255)).astype(np.uint8)
        grey = Image.fromarray(light, "L")
        out.paste(Image.merge("RGBA", [grey, grey, grey, Image.new("L", grey.size, 255)]), (0, top))
    return out


# ---- total attack level labels (btl_total_vs_files01) ----

def totals(orig):
    out = orig.copy()
    looks = [[[1.8, "#006afc"], [1.4, "#30dcff"]], [[1.8, "#e40008"], [1.4, "#fd40d5"]]]
    for col, (x, strokes) in enumerate(zip((0, 133), looks)):
        for row in range(6):
            y = 1 + 29 * row
            a = np.asarray(out).copy()
            yy, xx = np.mgrid[0:29, 0:133]
            beside = (xx >= 22) & ((xx - 14) ** 2 + (yy - 14) ** 2 > 12.4 ** 2)
            a[y - 1:y + 28, x:x + 133][beside] = 0
            out = Image.fromarray(a, "RGBA")
            out = put(out, (x + 27, y + 1, 104, 26), "TOTAL ATTACK LV", "cm", size=20, min=12, font=FONT_COND,
                      skew=0.2, strokes=strokes)
    for x in (0, 133):
        shape = np.asarray(out.crop((x, 1, x + 133, 29)))[..., 3]
        old = np.asarray(orig.crop((x, 175, x + 133, 208)))
        solid = old[old[..., 3] > 100]
        colour = tuple(int(c) for c in np.median(solid, 0)) if len(solid) else (40, 90, 160, 255)
        clear(out, x, 175, x + 133, 208)
        flat = Image.new("RGBA", (133, 28), colour[:3] + (0,))
        flat.putalpha(Image.fromarray((shape.astype(int) * colour[3] // 255).astype(np.uint8)))
        out.paste(flat, (x, 175))
    return out


# ---- battle HUD sheet (btl_files02) ----

def hud(orig):
    out = orig.copy()
    d = ImageDraw.Draw(out)
    tags = [("Fire", (44, 153, 64, 166), "#e81010", "#ff8a80"),
            ("Aqua", (22, 171, 47, 184), "#0878e8", "#70c8ff"),
            ("Thunder", (58, 170, 90, 183), "#f07000", "#ffc060"),
            ("Light", (31, 186, 56, 199), "#089808", "#70e070"),
            ("Dark", (60, 142, 83, 155), "#c000a8", "#ff70f0")]
    for text, (x0, y0, x1, y1), fill, rim in tags:
        d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=3, fill=fill, outline=rim)
        out = put(out, (x0 + 1, y0 + 1, x1 - x0 - 2, y1 - y0 - 2), text, "cm", size=10, font=FONT_COND,
                  xmin=0.65, strokes=[[0.6, fill]])
        d = ImageDraw.Draw(out)
    # out-of-bounds markers: moved to the empty strip at the foot of the sheet (gfx/cells/battle.tsv)
    for (ox, oy), (nx, ny), colour in (((140, 104), (172, 398), "#e81008"), ((140, 121), (248, 398), "#0878f0")):
        clear(out, nx, ny, nx + 75, ny + 17)
        d = ImageDraw.Draw(out)
        d.polygon([(nx + 65, ny + 2), (nx + 74, ny + 8), (nx + 65, ny + 14)], fill=colour)
        out = put(out, (nx, ny + 1, 64, 15), "OUT OF BOUNDS", "cm", size=10.5, font=FONT_COND, skew=0.2,
                  xmin=0.65, strokes=[[1.6, colour]])
        clear(out, ox, oy, ox + 34, oy + 17)
    # EX disabled: keep the prohibition sign
    clear(out, 182, 286, 222, 308)
    out = put(out, (184, 287, 36, 10), "EX", "cm", size=11.5, strokes=[[1.4, "#f01810"]])
    out = put(out, (181, 297, 41, 10), "DISABLED", "cm", size=10.5, font=FONT_COND, skew=0.2, xmin=0.65,
              strokes=[[1.4, "#f01810"]])
    return out


# ---- status badges (btl_time_announce) ----

BADGES = [  # box, big lines, small line, glow colour, rim colour
    ((0, 0, 94, 47), "BOUNDARY DAMAGE", "OUT OF BOUNDS!", "#e80c10", "#e50013"),
    ((94, 0, 179, 47), "UNISON\nATTACK!", "", "#48e000", "#22a800"),
    ((179, 0, 262, 47), "POWER\nUP!", "", "#f83c08", "#fe5f00"),
    ((262, 0, 318, 47), "HEALING!", "", "#00c8e8", "#0098d8"),
    ((318, 0, 400, 47), "BARRIER!", "", "#f84808", "#fe5f00"),
    ((0, 48, 93, 95), "SPEED\nDOWN!", "", "#f84808", "#fe5f00"),
    ((93, 48, 178, 95), "RUMBLE\nATTACK!", "", "#f00078", "#e50013"),
    ((178, 48, 258, 95), "DAMAGE!", "", "#f83808", "#e50013"),
    ((258, 48, 312, 95), "CHARGE!", "", "#b800e8", "#e000e0"),
    ((312, 48, 392, 95), "STEALTH!", "", "#f84808", "#fe5f00"),
]


def halo(size, box, colour):
    """A soft oval of colour behind the words."""
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse(box, fill=235)
    m = m.filter(ImageFilter.GaussianBlur(6))
    layer = Image.new("RGBA", size, gfx.rgba(colour)[:3] + (0,))
    layer.putalpha(m)
    return layer


def badges(orig):
    out = Image.new("RGBA", orig.size)
    for (x0, y0, x1, y1), big, small, glow, rim in BADGES:
        w, h = x1 - x0, y1 - y0
        cell = halo((w, h), (9, 11, w - 9, h - 11), glow)
        look = dict(font=FONT_COND, strokes=[[1.5, rim]], glow=[2, glow, 1.6], spill=1)
        if small:
            cell = put(cell, (2, 8, w - 4, 19), big, size=17, min=12, **look)
            cell = put(cell, (2, 28, w - 4, 12), small, size=11.5, **look)
        elif "\n" in big:
            cell = put(cell, (3, 6, w - 6, 35), big, size=17.5, min=13, leading=1.0, **look)
        else:
            cell = put(cell, (3, 9, w - 6, 29), big, size=20, min=12, **look)
        out.paste(cell, (x0, y0))
    return out


# ---- attack effect art ----

def dokuro(orig):
    a = np.asarray(orig).copy()
    rgb = a[..., :3].astype(int)
    ink = (rgb[..., 0] - rgb[..., 1] > 90) & (rgb[..., 2] > 55) & (rgb[..., 2] < 190)
    area = np.zeros(ink.shape, bool)
    area[18:122, 14:234] = True
    mask = (ink & area).astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), mask, 5, cv2.INPAINT_TELEA)
    im = Image.fromarray(a, "RGBA")
    return put(im, (14, 21, 212, 94), "DOKURO", "cm", font="Creepster-Regular.ttf", size=88, min=50,
               tracking=5, fill="#ee376a", strokes=[[1.4, "#c81c58"], [1.2, "#ffd0dc"]])


def glue(orig):
    a = np.asarray(orig).copy()
    old = a[..., :3].astype(float)

    def disc(grow):  # the red disc, an ellipse fitted to its red pixels
        out = np.zeros(a.shape[:2], np.uint8)
        cv2.ellipse(out, ((147, 179.4), (121.9 + 2 * grow, 168.3 + 2 * grow), 17), 1, -1)
        return out
    # stroke ends that leave the disc and sit on the yellow bottle
    ends = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in ((76, 160, 104, 215), (92, 105, 130, 145), (170, 92, 192, 115), (106, 244, 142, 272)):
        ends[y0:y1, x0:x1] = True
    strokes = cv2.dilate((ends & (old[..., 2] > 100)).astype(np.uint8), np.ones((5, 5), np.uint8))
    bottle = cv2.inpaint(a[..., :3].copy(), (strokes | disc(3)) * 255, 5, cv2.INPAINT_TELEA).astype(float)
    red = cv2.GaussianBlur(disc(0).astype(float), (0, 0), 1.5)[..., None]
    new = bottle * (1 - red) + np.array([254, 0, 28.0]) * red
    yellow = (np.clip((old[..., 1] - old[..., 2]) / 190, 0, 1) * disc(-5))[..., None]  # the word Woodworking stays
    new = new * (1 - yellow) + np.array([255, 222, 0.0]) * yellow
    a[..., :3] = new.round().astype(np.uint8)
    im = Image.fromarray(a, "RGBA")
    im = turned(im, (131, 147), "GLUE", 34, size=44, width=118, height=44)
    return turned(im, (171, 221), "CLUB", 34, size=40, width=100, height=40)


# ---- command buttons (btl_files03) ----

# text box, label, column of a text-free part with the same vertical gradient, its row offset, look
GREEN = dict(fill="#f6ffd6", strokes=[[1, "#12960c"]])
CYAN = dict(fill="#ffffff", strokes=[[1, "#00a6c6"]])
GREY = dict(fill="#eeeeee", strokes=[[1, "#4c4c4c"]])
BUTTONS = [
    ((30, 7, 29, 18), "Attack", 7, 0, GREEN), ((70, 7, 29, 18), "Charge", 7, 0, GREEN),
    ((110, 7, 30, 18), "Unison", 7, 0, GREEN), ((200, 6, 42, 19), "Attack", 175, 0, CYAN),
    ((9, 38, 40, 19), "Attack", 7, 32, GREEN), ((65, 38, 40, 19), "Charge", 7, 32, GREEN),
    ((121, 38, 43, 19), "Confirm", 7, 32, GREEN), ((206, 38, 41, 19), "Charge", 175, 32, CYAN),
    ((6, 70, 29, 19), "Attack", 175, 65, CYAN), ((46, 70, 29, 19), "Charge", 175, 65, CYAN),
    ((86, 70, 29, 19), "Unison", 175, 65, CYAN), ((129, 70, 44, 19), "Confirm", 175, 65, CYAN),
    ((187, 71, 27, 17), "Unison", None, 0, GREY),  # no grey piece without text: its own left edge
]


def buttons(orig):
    a, src = np.asarray(orig).copy(), np.asarray(orig)
    for (x, y, w, h), _, column, offset, _ in BUTTONS:
        if column is None:
            a[y:y + h, x:x + w] = src[np.clip(np.arange(y, y + h), 73, 86), 186][:, None]
        else:
            a[y:y + h, x:x + w] = src[y - offset:y - offset + h, column][:, None]
    out = Image.fromarray(a, "RGBA")
    for (x, y, w, h), text, _, _, look in BUTTONS:
        out = put(out, (x - 1, y, w + 2, h), text, "cm", size=14 if w > 35 else 12.5, min=9.5, **look)
    return out


def draw(key, im, orig):
    return {"848b5ee1efad": buttons,"f1e36cb7eb51": labels, "68e3b6467649": glow_mask, "ed0aa73a60f1": totals, "33bf2ea81bf5": hud,
            "4f57790fd79a": badges, "5136f82ac665": dokuro, "c1752b983e8f": glue}[key](orig)
