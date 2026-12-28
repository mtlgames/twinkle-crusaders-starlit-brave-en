"""Custom drawing for group `banners` (see gfx/banners.tsv). draw(id, image, original) -> image.

Glow layers, silhouette masks, animation frames and logo copies are all derived from the redrawn master textures."""
import functools

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import gfx
import sprites

SS = 4
GOTHIC = "Kanit-BoldItalic.ttf"
ROUND = "MPLUSRounded1c-Black.ttf"
SERIF = "PlayfairDisplay-wght.ttf@900"


def load(key):
    return Image.open(gfx.SRC / f"{key}.png").convert("RGBA")


def arr(im):
    return np.asarray(im).astype(float)


def image(a):
    return Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), "RGBA")


# ---- lettering ----

def seg(text, fill, strokes=(), font=GOTHIC, size=14, hgrad=None, shadow=None, track=0):
    return dict(text=text, fill=fill, strokes=list(strokes), font=font, size=size, hgrad=hgrad, shadow=shadow, track=track)


def art(segs, maxw=None, skew=0.0, bounce=None):
    """Segments on one baseline. Returns (RGBA layer, baseline y in it, ink left x, ink width).
    bounce: list of (dy, degrees) applied per letter in turn."""
    fonts = [gfx.font(s["font"], round(s["size"] * SS)) for s in segs]
    pad = 10 * SS
    total = sum(f.getlength(s["text"]) + s["track"] * SS * len(s["text"]) for s, f in zip(segs, fonts))
    asc = max(f.getmetrics()[0] for f in fonts)
    desc = max(f.getmetrics()[1] for f in fonts)
    base = pad + asc
    size = (int(total) + 2 * pad + int(skew * (asc + desc)), asc + desc + 2 * pad)
    masks, x = [], pad
    n = 0
    for s, f in zip(segs, fonts):
        m = Image.new("L", size, 0)
        d = ImageDraw.Draw(m)
        if s["track"] or bounce:
            for c in s["text"]:
                adv = f.getlength(c)
                if bounce and c != " ":
                    dy, deg = bounce[n % len(bounce)]
                    n += 1
                    g = Image.new("L", size, 0)
                    ImageDraw.Draw(g).text((x, base + dy * SS), c, font=f, fill=255, anchor="ls")
                    g = g.rotate(deg, Image.BICUBIC, center=(x + adv / 2, base - s["size"] * SS * 0.35))
                    m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(g)))
                    d = ImageDraw.Draw(m)
                else:
                    d.text((x, base), c, font=f, fill=255, anchor="ls")
                x += adv + s["track"] * SS
        else:
            d.text((x, base), s["text"], font=f, fill=255, anchor="ls")
            x += f.getlength(s["text"])
        if skew:
            m = m.transform(size, Image.AFFINE, (1, skew, -skew * base, 0, 1, 0), Image.BICUBIC)
        masks.append(m)

    layer = Image.new("RGBA", size)

    def lay(mask, colour):
        img = colour.copy() if isinstance(colour, Image.Image) else Image.new("RGBA", size, gfx.rgba(colour))
        a = np.asarray(img.getchannel("A")).astype(float) * np.asarray(mask) / 255
        img.putalpha(Image.fromarray(a.round().astype(np.uint8)))
        layer.alpha_composite(img)

    rings = []
    for s, m in zip(segs, masks):
        r, out = 0, []
        for w, c in s["strokes"]:
            r += w
            out.append((gfx.dilate(m, r), c))
        rings.append(out)
    for s, m, ring in zip(segs, masks, rings):
        if s["shadow"]:
            dx, dy, colour = s["shadow"]
            outer = ring[-1][0] if ring else m
            moved = Image.new("L", size, 0)
            moved.paste(outer, (round(dx * SS), round(dy * SS)))
            lay(moved, colour)
    depth = max(len(r) for r in rings)
    for level in range(depth - 1, -1, -1):
        for ring in rings:
            if level < len(ring):
                lay(*ring[level])
    for s, m, f in zip(segs, masks, fonts):
        cap = -f.getbbox("H", anchor="ls")[1]
        box = m.getbbox()
        if not box:
            continue
        if s["hgrad"]:
            stops = np.array([gfx.rgba(c) for c in s["hgrad"]], float)
            t = np.clip((np.arange(size[0]) - box[0]) / max(1, box[2] - box[0]), 0, 1) * (len(stops) - 1)
            i = np.minimum(t.astype(int), len(stops) - 2)
            row = stops[i] + (stops[i + 1] - stops[i]) * (t - i)[:, None]
            fill = image(np.repeat(row[None], size[1], 0))
        else:
            fill = gfx.gradient(size, s["fill"], base - cap, base)
        lay(m, fill)

    box = layer.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    ink_w = box[2] - box[0]
    xs = min(1.0, maxw * SS / ink_w) if maxw else 1.0
    if maxw and xs < 0.6:
        raise ValueError(f"does not fit {maxw}px: {[s['text'] for s in segs]} (needs {ink_w / SS:.0f})")
    if xs < 1:
        layer = layer.convert("RGBa").resize((round(size[0] * xs), size[1]), Image.LANCZOS).convert("RGBA")
    w, h = layer.size[0] - layer.size[0] % SS, layer.size[1] - layer.size[1] % SS
    small = layer.crop((0, 0, w, h)).convert("RGBa").resize((w // SS, h // SS), Image.BOX).convert("RGBA")
    return small, base / SS, box[0] * xs / SS, ink_w * xs / SS


def put(im, x, baseline, segs, align="l", maxw=None, skew=0.0, slope=0.0, bounce=None):
    """Composite lettering with its ink's left/centre/right at x and its baseline at `baseline`."""
    small, base, left, width = art(segs, maxw, skew, bounce)
    at = x - {"l": 0, "c": width / 2, "r": width}[align] - left
    layer = Image.new("RGBA", im.size)
    layer.paste(small, (round(at), round(baseline - base)))
    if slope:
        x0 = x - {"l": 0, "c": width / 2, "r": width}[align]
        layer = layer.convert("RGBa").transform(layer.size, Image.AFFINE, (1, 0, 0, -slope, 1, slope * x0),
                                                Image.BICUBIC).convert("RGBA")
    return Image.alpha_composite(im, layer)


# ---- erasing ----

def ink_mask(a, rect, colours=("white", "yellow", "red"), grow=3):
    """Boolean mask (full image) of text-coloured pixels inside rect, grown to take the outline."""
    x, y, w, h = rect
    r, g, b = (a[y:y + h, x:x + w, i] for i in range(3))
    hit = np.zeros(r.shape, bool)
    if "white" in colours:
        hit |= (r > 170) & (g > 185) & (b > 200)
    if "yellow" in colours:
        hit |= (r > 170) & (g > 140) & (b < 150)
    if "red" in colours:
        hit |= (r > 170) & (g < 110) & (b < 120)
    full = np.zeros(a.shape[:2], np.uint8)
    full[y:y + h, x:x + w] = hit
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
    return cv2.dilate(full, k).astype(bool)


def fill_rows(im, mask):
    """Each masked pixel is interpolated from its row (keeps the panel's scan lines)."""
    a = arr(im).copy()
    for y in range(a.shape[0]):
        bad = mask[y]
        if not bad.any():
            continue
        good = np.nonzero(~bad)[0]
        for c in range(4):
            a[y, bad, c] = np.interp(np.nonzero(bad)[0], good, a[y, good, c])
    return image(a)


def fill_art(im, mask):
    a = np.asarray(im).copy()
    a[..., :3] = cv2.inpaint(np.ascontiguousarray(a[..., :3]), mask.astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)
    return Image.fromarray(a, "RGBA")


def wipe(im, rect, how="rows", shot=None, **kw):
    """Remove the lettering in rect. how: rows (striped panel), art (inpaint), mix (inpaint inside the screenshot
    box `shot` = x0, y0, x1, y1, scan lines outside it)."""
    if how != "mix":
        mask = ink_mask(arr(im), rect, **kw)
        return fill_rows(im, mask) if how == "rows" else fill_art(im, mask)
    mask = ink_mask(arr(im), rect, **{"grow": 4, **kw})
    inside = np.zeros_like(mask)
    inside[shot[1]:shot[3], shot[0]:shot[2]] = True
    a = arr(im).copy()
    for y in np.nonzero((mask & ~inside).any(1))[0]:
        bad = mask[y] & ~inside[y]
        good = np.nonzero(~mask[y] & ~inside[y])[0]
        for c in range(4):
            a[y, bad, c] = np.interp(np.nonzero(bad)[0], good, a[y, good, c])
    return fill_art(image(a), mask & inside)


def nearest_fill(a, mask):
    """Masked pixels take the value of the closest unmasked ones (flat cartoon art)."""
    a, todo = a.copy(), mask.copy()
    while todo.any():
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            src, known = np.roll(a, step, axis), np.roll(~todo, step, axis)
            take = todo & known
            a[take] = src[take]
            todo &= ~take
    return a


# ---- title logo and its copies ----

LOGO, LOGO_BLACK = "4a3e9fce9653", "9ea2c72ca982"
STAR = [(175, 39), (180, 57), (193, 57), (178, 69), (178, 91), (170, 81), (147, 90), (156, 71), (147, 56), (167, 57)]


def logo_background(orig):
    a = np.asarray(orig)
    hsv = cv2.cvtColor(np.ascontiguousarray(a[..., :3]), cv2.COLOR_RGB2HSV).astype(int)
    hue, sat, val = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    cool = (hue > 35) & (hue < 262) & (sat > 0.2)
    pale = (sat < 0.35) & (val > 0.7)
    text = (cool | pale) & (a[..., 3] > 30)
    band = np.zeros(text.shape, bool)
    band[54:95, 28:356] = True
    small = np.zeros(text.shape, bool)
    small[42:56, 226:358] = True  # the small English "TWINKLE CRUSADERS"
    text &= band & ~small
    star = Image.new("L", orig.size, 0)
    ImageDraw.Draw(star).polygon(STAR, fill=255)
    star = np.asarray(star) > 0
    text &= ~star
    grown = cv2.dilate(text.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    grown &= ~star & band & ~small
    # the small "TWINKLE CRUSADERS" stays, but must not seed the fill below it
    label = small & (a[..., 3] > 30) & (cool | pale | ((hue > 15) & (hue < 65) & (sat > 0.4) & (val > 0.8)))
    bg = nearest_fill(a, grown | label)
    bg[label] = a[label]
    # soften the stair steps of the fill, then redraw the thin rule that runs behind the title
    soft = cv2.medianBlur(np.ascontiguousarray(bg), 5)
    bg[grown] = soft[grown]
    for y in range(86, 95):
        ref = a[y, 14:30]
        if (ref[:, 3] > 60).mean() > 0.9:
            line = np.median(ref, 0).astype(np.uint8)
            run = grown[y].copy()
            run[:30] = run[352:] = False
            bg[y, run] = line
    # the katakana reading beside STARLIT BRAVE!!
    bg[92:119, 299:384] = 0
    return Image.fromarray(bg, "RGBA"), star


@functools.lru_cache(maxsize=None)
def new_logo():
    orig = load(LOGO)
    im, star = logo_background(orig)

    def word(text, stops):
        return seg(text, "#ffffff", [[0.7, "#8ccaff"], [1.9, "#ffffff"], [1.6, "#00a6ff"]], font=ROUND, size=29,
                   hgrad=stops, shadow=(1.2, 1.8, "#0850a4"))

    im = put(im, 33, 85, [word("Twinkle", ["#ffff18", "#e0fc18", "#78f018"])], maxw=128, skew=0.24)
    im = put(im, 184, 85, [word("Crusaders", ["#10d010", "#10d010", "#00bcae", "#00a8f8", "#00a0ff"])], maxw=166,
             skew=0.24)
    a = np.asarray(im).copy()
    a[star] = np.asarray(orig)[star]  # the star sits on top, as before
    return Image.fromarray(a, "RGBA")


def premult(a):
    return np.concatenate([a[..., :3] * a[..., 3:] / 255, a[..., 3:] / 255], -1)


def thumbnail(orig):
    """Find where and how strongly the logo sits on the save panel, then put the new one there."""
    a = arr(orig)
    logo, fresh = load(LOGO), new_logo()
    gray = cv2.cvtColor(np.ascontiguousarray(a[:80, :216, :3]).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    best = None
    for w in range(188, 222):
        h = round(128 * w / 384)
        small = arr(logo.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA"))
        flat = small[..., :3] * small[..., 3:] / 255 + np.median(a[8:70, 8:200, :3], (0, 1)) * (1 - small[..., 3:] / 255)
        t = cv2.cvtColor(flat.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        # match the lettering only: the middle of the logo
        ty0, ty1, tx0, tx1 = int(h * .4), int(h * .85), int(w * .1), int(w * .9)
        res = cv2.matchTemplate(gray, t[ty0:ty1, tx0:tx1], cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        if best is None or score > best[0]:
            best = (score, w, h, loc[0] - tx0, loc[1] - ty0)
    _, w, h, ox, oy = best

    def placed(source):
        layer = Image.new("RGBa", orig.size)
        layer.paste(source.convert("RGBa").resize((w, h), Image.LANCZOS), (ox, oy))
        return premult(arr(layer.convert("RGBA")))

    old, new = placed(logo), placed(fresh)
    # panel interior and its background: one colour per row, from pixels the old logo does not touch
    inner = np.zeros(a.shape[:2], bool)
    inner[4:71, 5:208] = True
    keep = np.zeros_like(inner)
    keep[4:23, 5:70] = True  # "NO DATA" / "01"
    near = cv2.dilate((old[..., 3] > 0.02).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    rows, ys = [], []
    for y in range(4, 71):
        free = inner[y] & ~near[y] & ~keep[y]
        if free.sum() >= 4:
            rows.append(np.median(a[y][free], 0))
            ys.append(y)
    rows = np.array(rows)
    back = np.zeros_like(a)
    for c in range(4):
        fit = np.interp(np.arange(a.shape[0]), ys, rows[:, c])
        back[..., c] = fit[:, None]
    # strength: T = B (1 - k a) + k P
    solid = inner & ~keep & (old[..., 3] > 0.9)
    u = (old[..., :3] - back[..., :3] * old[..., 3:])[solid]
    v = (a - back)[..., :3][solid]
    k = float(np.clip((u * v).sum() / (u * u).sum(), 0.15, 1.0))
    out = a.copy()
    merged = back[..., :3] * (1 - k * new[..., 3:]) + k * new[..., :3]
    used = ((old[..., 3] > 0.02) | (new[..., 3] > 0.02)).astype(np.uint8)
    zone = inner & ~keep & cv2.dilate(used, np.ones((3, 3), np.uint8)).astype(bool)
    out[..., :3][zone] = merged[zone]
    out[..., 3][zone] = np.maximum(back[..., 3], new[..., 3] * 255)[zone]
    # keep the labels' own pixels, but not old logo pixels around them
    label = keep & (a[..., :3].min(-1) < 250) & near
    label &= ~cv2.dilate((a[..., :3].min(-1) > 235).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    out[..., :3][label] = merged[label]
    return image(out)


# ---- PHASE banners, their glow layers and silhouette masks ----

PHASES = {  # banner: (time of day, night colours)
    "1a24f28fdaaf": ("Morning", False),
    "231400282032": ("Noon", False),
    "44e4bd57c76a": ("Evening", False),
    "5053f559e660": ("Night", True),
    "283931ff8049": ("Night", True),
    "995ce75e5b5e": ("Late Night", True),
}
GLOWS = {"1a5a389443cf": "1a24f28fdaaf", "b2f5340716fd": "231400282032", "f52f4d869736": "44e4bd57c76a",
         "6f61b5b4a452": "5053f559e660", "87cadbf8e1e3": "283931ff8049", "f5bd43032d4d": "995ce75e5b5e"}
MASKS = {"bf56df834c92": "1a24f28fdaaf", "cf25fdfb5fe3": "231400282032", "a1a67fc5735e": "44e4bd57c76a",
         "d995a9933b01": "5053f559e660", "9015ad6705a8": "995ce75e5b5e"}
LINE2 = (0, 75, 136, 26)  # x, y, w, h of "Dec.25 <time>" in a banner


def line2_layer(key):
    time, night = PHASES[key]
    fill = ["#ff8c00", "#ffac08"] if night else ["#0038ff", "#0014f4"]
    edge = "#6c0028" if night else "#0030ff"

    def word(t, size):
        # the fill is emboldened by its own colour so the serif's hairlines (the bar of "e") survive the white rim
        return seg(t, fill, [[0.35, fill[0]], [1.0, "#ffffff"], [1.4, edge]], font=SERIF, size=size,
                   shadow=(0, 0.8, edge))

    # "Dec.25" is the original lettering, moved left to make room for the word
    used = np.nonzero((np.asarray(load(key))[75:100, 10:134, 3] > 60).any(0))[0]
    first = 10 + int(used[0])  # the left edge of "Dec.25" differs with the length of the Japanese word
    wide = 63
    old = load(key).crop((first - 1, 75, first + wide, 101))
    small, base, left, width = art([word(time, 15 if " " in time else 17)], maxw=132 - wide - 2, skew=0.2)
    gap = 2
    start = max(1, round(71 - (wide + gap + width) / 2))
    layer = Image.new("RGBA", (224, 112))
    layer.paste(old, (start - 1, 75))
    word_layer = Image.new("RGBA", layer.size)
    word_layer.paste(small, (round(start + wide + gap - left), round(90.5 - base)))
    return Image.alpha_composite(layer, word_layer)


@functools.lru_cache(maxsize=None)
def banner(key):
    a = np.asarray(load(key)).copy()
    x, y, w, h = LINE2
    a[y:y + h, x:x + w] = 0
    a[74:75, 28:136] = 0
    return Image.alpha_composite(Image.fromarray(a, "RGBA"), line2_layer(key))


def offset_of(big, small):
    """(dx, dy) such that big[y, x] matches small[y - dy, x - dx]."""
    pad = 60
    canvas = np.pad(big.astype(np.float32), pad)
    res = cv2.matchTemplate(canvas, small.astype(np.float32), cv2.TM_CCOEFF_NORMED)
    loc = cv2.minMaxLoc(res)[3]
    return loc[0] - pad, loc[1] - pad


def shifted(a, dx, dy, shape):
    out = np.zeros(shape, a.dtype)
    h, w = a.shape[:2]
    x0, y0 = max(0, dx), max(0, dy)
    x1, y1 = min(shape[1], w + dx), min(shape[0], h + dy)
    out[y0:y1, x0:x1] = a[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    return out


def glow(key, orig):
    src = load(GLOWS[key])
    a = arr(orig).copy()
    lum = a[..., :3].mean(-1)
    # where the glow layer sits on its banner: match the PHASE line
    dx, dy = offset_of(np.asarray(src)[30:74, :, 3].astype(float), (lum[:36] > 100) * 255.0)
    dy += 30
    split = 73 - dy  # first glow row of the second line
    colour = np.zeros((a.shape[1], 3))
    for x in range(a.shape[1]):
        col = a[:split, x, :3]
        lit = col[col.mean(-1) > 200]
        colour[x] = np.median(lit, 0) if len(lit) else np.nan
    for c in range(3):
        good = ~np.isnan(colour[:, c])
        colour[:, c] = np.interp(np.arange(a.shape[1]), np.nonzero(good)[0], colour[good, c])
    colour = cv2.GaussianBlur(colour[None], (0, 0), 6)[0]
    line = np.asarray(line2_layer(GLOWS[key]))[..., 3]
    line = shifted(line, -dx, -dy, lum.shape)
    soft = np.clip(cv2.GaussianBlur(line, (0, 0), 0.7).astype(float) * 1.3 / 255, 0, 1)
    a[split:, :, :3] = soft[split:, :, None] * colour[None]
    return image(a)


def silhouette(key, orig):
    src = np.asarray(load(MASKS[key]))[..., 3]
    a = np.asarray(orig).copy()
    alpha = a[..., 3].astype(int)
    top = alpha.max()
    yy, xx = np.mgrid[:alpha.shape[0], :alpha.shape[1]]
    circles = ((xx - 55) ** 2 + (yy - 83) ** 2 <= 31 ** 2) | ((xx - 201.5) ** 2 + (yy - 57.5) ** 2 <= 60 ** 2)
    zone = (yy >= 83) & ~circles  # the second line's part of the silhouette
    # where the mask sits on the banner and how far it reaches beyond the lettering: fit the original pair
    part = np.zeros_like(src)
    x, y, w, h = LINE2
    part[y:y + h, x:x + w] = src[y:y + h, x:x + w]
    want = (alpha > 90)[zone]
    scores = []
    for r in range(1, 7):
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        wide = cv2.dilate(part, k)
        for dx in range(35, 42):
            for dy in range(1, 8):
                scores.append((((shifted(wide, dx, dy, alpha.shape) > 90)[zone] != want).sum(), r, dx, dy))
    _, r, dx, dy = min(scores)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    line = np.asarray(line2_layer(MASKS[key]))[..., 3]
    line = shifted(cv2.dilate(line, k), dx, dy, alpha.shape).astype(int) * top // 255
    out = np.where(zone, 0, alpha)
    out = np.where(yy >= 76 + dy, np.maximum(out, line), out)
    a[..., 3] = out
    a[..., :3] = 255
    return Image.fromarray(a, "RGBA")


# ---- Tutorial Corner banners ----

CORNERS = {  # id: (top line, centre x of the top line, its baseline, heart shift, stars, outer rim on the top line)
    "344750bd31e6": ("Ria-senpai's", 69, 24, 0, True, False),
    "b07c5c8b5468": ("Ria-senpai & Packy's", 101, 27, 0, True, False),
    "e53ce28765f2": ("Macaroon & Packy's", 95, 17, -15, False, True),
    "e243d4db3361": ("KuruKuru STARLIT BRAVE!!", 124, 21, -15, False, True),
}
# hearts in the coordinates of tu_title01: box (x0, y0, x1, y1)
HEARTS = [(19, 37, 46, 62), (67, 21, 95, 47), (100, 30, 126, 52), (126, 38, 153, 59), (52, 57, 72, 76),
          (81, 52, 119, 86), (301, 31, 331, 57), (340, 59, 368, 82), (376, 35, 396, 53), (377, 51, 402, 76),
          (421, 27, 459, 60), (409, 72, 430, 91)]
BIG_STAR = [(414, 7), (423, 25), (440, 30), (427, 45), (423, 72), (403, 62), (388, 62), (390, 45), (378, 24),
            (399, 21)]


def pinkness(a):
    """Pixels that belong to a heart (not the lettering, not a star)."""
    r, g, b, al = (a[..., i].astype(int) for i in range(4))
    return (al > 200) & (r > 205) & (g > 30) & (g < 175) & (b > 140) & (b < 235)


def lettering_of(a):
    r, g, b, al = (a[..., i].astype(int) for i in range(4))
    white = (al > 100) & (r > 205) & (g > 165) & (b > 200)
    dark = (al > 100) & (r < 195) & (b > 90)
    return cv2.dilate((white | dark).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)


@functools.lru_cache(maxsize=None)
def heart_layer():
    """The hearts without the lettering: the one unobstructed big heart, fitted onto every other heart."""
    src = np.asarray(load("344750bd31e6"))
    box = HEARTS[5]
    crop = src[box[1] - 2:box[3] + 3, box[0] - 2:box[2] + 3].copy()
    solid = (crop[..., 0] > 190) & (crop[..., 1] < 180) & (crop[..., 3] > 60)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid.astype(np.uint8))
    main = 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
    near = cv2.dilate((lab == main).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    crop[~near | (crop[..., 1] > 180) | (crop[..., 0] < 180)] = 0  # no scraps of the lettering's rim
    # and no thin tail where a stroke of the lettering touched it: keep the round body only
    ring = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    round_body = cv2.morphologyEx(np.pad((crop[..., 3] > 100).astype(np.uint8), 4), cv2.MORPH_OPEN, ring)[4:-4, 4:-4]
    crop[~cv2.dilate(round_body, np.ones((3, 3), np.uint8)).astype(bool)] = 0
    crop = np.pad(crop, ((2, 2), (2, 2), (0, 0)))
    ys, xs = np.nonzero(crop[..., 3] > 128)
    crop = crop[ys.min() - 1:ys.max() + 2, xs.min() - 1:xs.max() + 2]
    th, tw = crop.shape[:2]
    tmpl = crop.astype(np.float32)
    tmpl[..., :3] *= tmpl[..., 3:] / 255
    base = np.median(crop[crop[..., 3] > 250][:, :3], 0)
    src = np.pad(src, ((20, 20), (20, 20), (0, 0)))
    pink, letters = pinkness(src), lettering_of(src)
    out = Image.new("RGBA", (520, 136))
    for i, (x0, y0, x1, y1) in enumerate(HEARTS):
        x0, y0, x1, y1 = x0 + 20, y0 + 20, x1 + 20, y1 + 20
        wx, wy = x0 - 5, y0 - 5
        ww, wh = x1 - x0 + 11, y1 - y0 + 11
        want = pink[wy:wy + wh, wx:wx + ww]
        care = ~letters[wy:wy + wh, wx:wx + ww]

        def warp(p):
            cx, cy, sx, sy, deg = p
            m = cv2.getRotationMatrix2D((tw / 2, th / 2), deg, 1)
            m = np.diag([sx, sy]) @ m
            m[0, 2] += cx - wx - sx * tw / 2
            m[1, 2] += cy - wy - sy * th / 2
            return cv2.warpAffine(tmpl, m, (ww, wh), flags=cv2.INTER_LINEAR)

        def cost(p):
            got = warp(p)[..., 3] > 128
            others = cv2.dilate(want.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
            return ((want & ~got & care).sum() * 0.6 + (got & ~others & care).sum())

        best = None
        for deg in (-30, -15, 0, 15, 30):
            p = [(x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / tw, (y1 - y0) / th, deg]
            c = cost(p)
            steps = [2, 2, 0.08, 0.08, 8]
            for _ in range(5):
                moved = True
                while moved:
                    moved = False
                    for j in range(5):
                        for s in (-steps[j], steps[j]):
                            q = list(p)
                            q[j] += s
                            cq = cost(q)
                            if cq < c:
                                p, c, moved = q, cq, True
                steps = [s / 1.7 for s in steps]
            if best is None or c < best[0]:
                best = (c, p)
        got = warp(best[1])
        al = got[..., 3:]
        rgb = got[..., :3] * 255 / np.maximum(al, 1)
        seen = (got[..., 3] > 250) & want & care
        if i != 5 and seen.sum() > 10:
            tone = np.median(src[wy:wy + wh, wx:wx + ww][seen][:, :3], 0)
            rgb = rgb + (tone - np.median(rgb[seen], 0))
        layer = np.zeros((136, 520, 4), np.float32)
        layer[wy:wy + wh, wx:wx + ww] = np.concatenate([np.clip(rgb, 0, 255), al], -1)
        out = Image.alpha_composite(out, image(layer))
    return out.crop((20, 20, 500, 116))


def stars_layer():
    src = np.asarray(load("344750bd31e6"))
    out = np.zeros_like(src)
    poly = Image.new("L", (480 * SS, 96 * SS), 0)
    d = ImageDraw.Draw(poly)
    pts = [(x * SS, y * SS) for x, y in BIG_STAR]
    d.polygon(pts, fill=255)
    rim = Image.new("L", poly.size, 0)
    ImageDraw.Draw(rim).line(pts + pts[:1], fill=255, width=int(1.6 * SS), joint="curve")
    cover = np.asarray(poly.resize((480, 96), Image.BOX))
    edge = np.asarray(rim.resize((480, 96), Image.BOX)).astype(float)[..., None] / 255
    stripe = (src[..., 2] > 245) & (src[..., 3] > 240) & (src[..., 0] > 240) & (src[..., 1] > 100) & (src[..., 1] < 175)
    rows = {y: np.median(src[y, stripe[y] & (cover[y] > 250)], 0) for y in range(96)
            if (stripe[y] & (cover[y] > 250)).sum() > 3}
    for y in range(96):
        near = min(rows, key=lambda r: (abs(r - y) + (0 if (r - y) % 2 == 0 else 100)))
        out[y, :] = rows[near]
    out = out.astype(float)
    out[..., :3] = out[..., :3] * (1 - edge) + np.array([200, 200, 200]) * edge
    out[..., 3] = cover
    # the small star is not covered by anything: take it as it is
    small = src[0:39, 334:376].copy()
    out[0:39, 334:376] = np.where(small[..., 3:] > 0, small, out[0:39, 334:376])
    return image(out)


@functools.lru_cache(maxsize=None)
def corner(key):
    top, cx, base, shift, stars, rim = CORNERS[key]
    im = Image.new("RGBA", load(key).size)
    back = Image.new("RGBA", (480, 96))
    if stars:
        back.alpha_composite(stars_layer())
    back.alpha_composite(heart_layer())
    moved = Image.new("RGBA", im.size)
    moved.paste(back, (shift, 0))
    im.alpha_composite(moved)
    strokes = [[1.5, "#ffffff"], [1.5, "#cc1c84"]]
    big = seg("Tutorial☆Corner~♪", "#a02098", strokes, font=ROUND, size=41,
              hgrad=["#b83070", "#b03090", "#a028b0", "#9028d0"], track=1)
    im = put(im, 20 + shift, 61, [big], maxw=438, skew=0.12, slope=0.014)
    line = [[2.1, "#0830b4"]] + ([[1.0, "#d8dcf0"]] if rim else [])
    return put(im, cx, base, [seg(top, "#ffffff", line, font=ROUND, size=17, track=0.6)], align="c", maxw=236)


# ---- animation frames: blurred vertical slices of the banners ----

FRAMES = {"d95bcbe0738d": {"TU_TITLE01": "344750bd31e6", "TU_TITLE02": "b07c5c8b5468"},
          "5b6064372fd8": {"TU_TITLE09": "e53ce28765f2"},
          "4d1f37f9038e": {"TU_TITLE10": "e243d4db3361"}}


def on_black(im):
    a = arr(im)
    return (a[..., :3] * a[..., 3:] / 255).astype(np.float32)


def blurred(rgb, sigma, length, angle):
    out = cv2.copyMakeBorder(rgb, 60, 60, 60, 60, cv2.BORDER_CONSTANT)
    if length > 1:
        k = np.zeros((length, length), np.float32)
        k[length // 2] = 1
        m = cv2.getRotationMatrix2D((length // 2, length // 2), angle, 1)
        k = cv2.warpAffine(k, m, (length, length))
        out = cv2.filter2D(out, -1, k / k.sum())
    return cv2.GaussianBlur(out, (0, 0), sigma)


def frames(key, orig):
    a = np.asarray(orig)[..., :3].astype(np.float32)
    names = FRAMES[key]
    # read the records directly: this group moves no cells
    stems = sprites.files_of(key)
    cells = [(name, *(round(v) for v in np.frombuffer(raw, "<f4", 2, sprites.POS)),
              *np.frombuffer(raw, "<i4", 4, sprites.CELL).tolist())
             for name, (file, raw) in sprites.records()[0].items() if file in stems]
    old = {p: on_black(load(b)) for p, b in names.items()}
    # the blur the artist used: the one under which the Japanese banner reproduces the frames best
    # A sprite's screen position is its place on the banner, give or take one shared offset. Find that offset and the
    # blur the artist used: the pair under which the Japanese banner reproduces the frames best.
    options = [(s, n, g) for s in (1.0, 1.5, 2.0, 2.5, 3.0) for n, g in ((1, 0), (5, 0), (5, 45), (5, -45))]
    reach, pad = 14, 60

    def scores(o):
        soft = {p: blurred(rgb, *o) for p, rgb in old.items()}
        total = 0
        for name, sx, sy, u, v, w, h in cells:
            big = soft[name.rsplit("_", 1)[0]]
            window = big[pad + sy - reach:pad + sy + h + reach, pad + sx - reach:pad + sx + w + reach]
            total = total + cv2.matchTemplate(window, a[v:v + h, u:u + w], cv2.TM_CCOEFF_NORMED)
        return total

    _, best, at = max((float(m.max()), o, cv2.minMaxLoc(m)[3]) for o in options for m in [scores(o)])
    ox, oy = at[0] - reach, at[1] - reach
    soft = {p: blurred(rgb, *best) for p, rgb in old.items()}
    new = {p: blurred(on_black(corner(b)), *best) for p, b in names.items()}
    out = np.asarray(orig).copy()
    out[..., :3] = 0
    for name, sx, sy, u, v, w, h in cells:
        prefix = name.rsplit("_", 1)[0]
        patch = a[v:v + h, u:u + w]
        x, y = pad + sx + ox, pad + sy + oy
        was = soft[prefix][y:y + h, x:x + w]
        # the slice's fade: how much of each column of the banner the frame shows
        have, full = patch.sum((0, 2)), was.sum((0, 2))
        ratio = np.where(full > 300, have / np.maximum(full, 1), 0)
        weight = cv2.GaussianBlur(np.clip(ratio, 0, 1.1).astype(np.float32)[None], (0, 0), 2.5)[0]
        got = new[prefix][y:y + h, x:x + w] * weight[None, :, None]
        out[v:v + h, u:u + w, :3] = np.clip(got, 0, 255).round().astype(np.uint8)
    return Image.fromarray(out, "RGBA")


# ---- tutorial panels ----

BLUE, NAVY = "#1468e0", "#0c4cc0"


def title(text, size=14.5):
    return [seg(text, "#ffffff", [[1.8, "#1450d0"]], size=size)]


def white(text, size=12):
    return seg(text, "#ffffff", [[1.8, BLUE]], size=size)


def red(text, size=13):
    return seg(text, "#f01020", [[1.8, "#ffffff"], [0.7, "#f0a0b0"]], size=size)


def yellow(text, size=19):
    return seg(text, "#ffec10", [[1.8, NAVY], [0.5, "#80c0ff"]], size=size)


def chart_word(text, fill, edge, size=12):
    return seg(text, fill, [[1.6, edge]], size=size)


ELEMENT = {"Fire": "#f03000", "Aqua": "#00a8f8", "Thunder": "#f89000", "Light": "#10c000", "Dark": "#e000c8"}


def element_label(im, kanji, name, right):
    """Swap the kanji beside an element orb for its English name."""
    x, y, w, h = kanji
    im = wipe(im, (kanji[0] - 2, kanji[1] - 3, kanji[2] + 3, kanji[3] + 3), "art", colours=("white",), grow=4)
    return put(im, right, y + h - 3, [chart_word(name, "#ffffff", ELEMENT[name], 12.5)], align="r", maxw=42)


def chart(key, im):
    labels = {
        "357e3eb96af4": [((74, 31, 18, 19), "Fire", 94), ((74, 79, 18, 19), "Aqua", 94),
                         ((74, 129, 19, 18), "Thunder", 96)],
        "b9b992879607": [((74, 55, 19, 19), "Light", 95), ((74, 104, 19, 19), "Dark", 95)],
    }[key]
    labels += [((177, 31, 19, 19), "Thunder", 199), ((177, 79, 19, 19), "Fire", 197),
               ((177, 129, 19, 18), "Aqua", 197)]
    for kanji, name, right in labels:
        im = element_label(im, kanji, name, right)
    return im


def pill(im, box, lines):
    x, y, w, h = box
    big = Image.new("RGBA", (im.width * SS, im.height * SS))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle((x * SS, y * SS, (x + w) * SS, (y + h) * SS), radius=min(h, 14) * SS // 2,
                        fill=(56, 196, 248, 255), outline=(255, 255, 255, 255), width=SS)
    im = Image.alpha_composite(im, big.convert("RGBa").resize(im.size, Image.BOX).convert("RGBA"))
    for i, line in enumerate(lines):
        base = y + h / 2 + 3.5 + (i - (len(lines) - 1) / 2) * 10
        im = put(im, x + w / 2, base, [seg(line, "#ffffff", [[0.7, "#1878d8"]], font=ROUND, size=9)], align="c", maxw=w - 5)
    return im


def affinity(im):
    im = wipe(im, (11, 11, 58, 19), "art", colours=("white",))
    im = put(im, 13, 25, title("Element Affinity", 12), maxw=66)
    # each kanji and the small English beside it become one larger English word in the same colour
    for rect, name, x, base in (((118, 35, 44, 19), "Fire", 121, 49), ((6, 53, 50, 19), "Dark", 7, 68),
                                ((175, 53, 53, 19), "Light", 177, 68), ((83, 96, 49, 19), "Aqua", 85, 111),
                                ((129, 135, 71, 19), "Thunder", 131, 150)):
        im = wipe(im, rect, "art", colours=("white",), grow=3)
        im = put(im, x, base, [chart_word(name.upper(), "#ffffff", ELEMENT[name], 13)], maxw=rect[2] - 3)
    # pills: circle = strong against, cross = weak against
    im = pill(im, (87, 20, 76, 13), ["\u00d7Aqua \u25cbThunder"])
    im = pill(im, (3, 107, 63, 23), ["\u25cbFire, Aqua,", "Thunder"])
    im = pill(im, (171, 107, 63, 23), ["\u25cbFire, Aqua,", "Thunder"])
    im = pill(im, (41, 138, 75, 13), ["\u00d7Thunder \u25cbFire"])
    return pill(im, (151, 127, 64, 13), ["\u00d7Fire \u25cbAqua"])


def ui(im, x, baseline, text, size, fill="#ffffff", edge="#1060c0", align="c", maxw=None, stroke=1.0, font=GOTHIC):
    return put(im, x, baseline, [seg(text, fill, [[stroke, edge]], font=font, size=size)], align=align, maxw=maxw)


def blank(im, rect, column=None):
    """Clear a flat bar or button: each row takes the colour at `column` (default: just left of the rect)."""
    x, y, w, h = rect
    a = np.asarray(im).copy()
    a[y:y + h, x:x + w] = a[y:y + h, x - 1 if column is None else column][:, None]
    return Image.fromarray(a, "RGBA")


def skill_list(im, rows):
    """The four lines of the on-screen EX Attack list: (icon right x, centre y, width to clear)."""
    names = [("Seraphic Whisper", "#10c010"), ("Seraphic Whisper", "#10c010"), ("Absolute Tears", "#f08000"),
             ("Absolute Tears", "#f08000")]
    for (x, y, w), (name, colour) in zip(rows, names):
        rect = (x, y - 3, w, 7)
        mask = np.zeros((im.height, im.width), bool)
        mask[rect[1]:rect[1] + rect[3], rect[0]:rect[0] + rect[2]] = True
        im = fill_art(im, mask)
        small = w < 30  # the shrunken screenshot of page 21: a few pixels high in the original too
        im = ui(im, x, y + 2.5, name, 4.4 if small else 6, colour, "#ffffff", "l", maxw=w + 2 if small else w,
                stroke=0.4 if small else 0.6)
    return im


def page04(im):
    shot = (91, 97, 222, 178)
    im = wipe(im, (11, 11, 103, 19), "art", colours=("white",))
    im = put(im, 13, 26, title("About Follow-Up Attacks"), maxw=132)
    im = wipe(im, (10, 136, 132, 19), "mix", shot)
    im = wipe(im, (22, 153, 145, 21), "mix", shot, colours=("yellow",))
    im = put(im, 11, 150, [white("On top of your "), red("usual attack"), white("...")], maxw=200)
    return put(im, 26, 171, [yellow("Unison Attack!!")], maxw=190)


def page05(im):
    shot = (93, 81, 218, 155)
    im = wipe(im, (11, 11, 125, 19), "art", colours=("white",))
    im = put(im, 13, 26, title("About Big Damage"), maxw=150)
    im = wipe(im, (13, 137, 146, 18), "mix", shot)
    im = wipe(im, (15, 153, 108, 23), "mix", shot, colours=("yellow", "white"))
    im = put(im, 13, 150, [white("In a Unison, "), red("the more who join...")], maxw=214)
    return put(im, 16, 172, [yellow("The bigger the damage!!")], maxw=210)


def page06(im):
    # the battle screen in the middle: card, buttons and prompt
    im = blank(im, (192, 74, 24, 13), 190)
    im = ui(im, 215, 84, "Ria", 11, edge="#b01018", align="r", maxw=25)
    im = wipe(im, (166, 85, 8, 8), "art", colours=("white",), grow=1)
    im = blank(im, (157, 90, 37, 11), 156)
    im = ui(im, 175, 98, "Total LV", 7.5, edge="#b04000", maxw=37)
    im = blank(im, (165, 103, 20, 11), 164)
    im = ui(im, 175, 111.5, "Attack", 7.5, edge="#208000", maxw=22)
    im = blank(im, (193, 103, 20, 11), 192)
    im = ui(im, 203, 111.5, "Charge", 7.5, edge="#0878b8", maxw=22)
    im = blank(im, (158, 119, 59, 9), 157)
    im = ui(im, 187.5, 126, "Choose an action.", 7.5, maxw=60)
    for rect in ((211, 49, 8, 9), (204, 68, 9, 9)):
        im = wipe(im, rect, "art", colours=("white", "yellow", "red"), grow=1)
    shot = (15, 36, 221, 155)
    im = wipe(im, (11, 11, 79, 19), "art", colours=("white",))
    im = put(im, 13, 26, title("About Charging"), maxw=130)
    im = wipe(im, (11, 140, 92, 18), "mix", shot, colours=("white", "red"))
    im = wipe(im, (27, 155, 126, 23), "mix", shot, colours=("yellow",))
    im = put(im, 13, 153, [red("Charge together"), white(" and")], maxw=190)
    return put(im, 36, 173, [yellow("Power up!!")], maxw=180)


def page21(im):
    shot = (92, 81, 218, 156)
    im = skill_list(im, [(196, 131, 25), (196, 136, 25), (193, 141, 25), (193, 146, 25)])
    im = wipe(im, (11, 11, 127, 19), "art", colours=("white",))
    im = put(im, 13, 26, title("Unleashing Extra Attacks"), maxw=145)
    im = wipe(im, (15, 137, 133, 18), "mix", shot, colours=("white",))
    im = wipe(im, (16, 153, 120, 23), "mix", shot, colours=("yellow", "white"))
    im = put(im, 17, 150, [white("While the Extra gauge "), red("is showing,")], maxw=210)
    return put(im, 19, 172, [yellow("Unleash it with a button!")], maxw=207)


def page28(im):
    shot = (15, 35, 221, 159)
    im = skill_list(im, [(177, 117, 37), (171, 124, 37), (164, 131, 37), (158, 138, 37)])
    im = wipe(im, (11, 11, 136, 19), "art", colours=("white",))
    im = put(im, 13, 26, title("Choosing an Extra Attack"), maxw=160)
    im = wipe(im, (10, 144, 81, 18), "mix", shot, colours=("white", "red"))
    im = wipe(im, (31, 160, 198, 19), "mix", shot, colours=("white", "yellow"))
    im = put(im, 13, 157, [white("For an "), red("EX Attack"), white(",")], maxw=180)
    return put(im, 228, 173.5, [yellow("press its button", 13.5), white(" to choose it!", 13)], align="r", maxw=200)


def plus_attack(im):
    shot = (15, 35, 221, 147)
    im = wipe(im, (11, 11, 59, 19), "art", colours=("white",))
    im = put(im, 13, 26, title("Attack Element"), maxw=150)
    im = wipe(im, (107, 53, 90, 15), "art", colours=("white", "yellow"))
    im = put(im, 196, 64.5, [seg("Attack element: ", "#ffffff", [[1.6, "#1080e0"]], size=9.5),
                            seg("Dark magic", "#ffec10", [[1.6, "#1080e0"]], size=9.5)], align="r", maxw=130)
    for rect, colours in (((10, 126, 168, 17), ("white", "red")), ((12, 141, 209, 22), ("white", "yellow")),
                          ((10, 162, 217, 18), ("white", "red"))):
        im = wipe(im, rect, "mix", shot, colours=colours)
    im = put(im, 13, 139, [white("For "), red("normal attacks, Rumble Attacks"), white(", etc.,")], maxw=214)
    im = put(im, 14, 158, [white("this counts as the "), yellow("attacking element", 16)], maxw=214)
    return put(im, 13, 176, [white("Some demons use ", 11), red("several kinds", 14), white(" of it", 11)], maxw=214)


def plus_guard(im):
    shot = (15, 35, 221, 160)
    im = wipe(im, (11, 11, 59, 19), "art", colours=("white",))
    im = put(im, 13, 26, title("Guard Element"), maxw=150)
    # the pale "guard element" label lies over the list: take it away before the names are written
    im = wipe(im, (135, 46, 93, 15), "art", colours=("white", "yellow"))
    # enemy names and the prompt on the battle screen
    for rect, column, text, edge in (((112, 39, 63, 11), 111, "Mochimochi", "#0878c8"),
                                     ((107, 57, 68, 15), 106, "Jangara", "#c02000"),
                                     ((130, 80, 46, 13), 128, "Sally", "#c02000")):
        im = blank(im, rect, column)
        im = ui(im, 172, rect[1] + rect[3] - 2, text, 10.5, edge=edge, align="r", maxw=rect[2])
    im = blank(im, (45, 100, 147, 16), 43)
    im = ui(im, 119, 112.5, "Choose a target to attack.", 10, maxw=140)
    im = put(im, 228, 56.5, [seg("Guard element: ", "#ffffff", [[1.6, "#1080e0"]], size=9.5),
                            seg("Fire", "#ffec10", [[1.6, "#1080e0"]], size=9.5)], align="r", maxw=130)
    for rect, colours in (((12, 130, 204, 18), ("white", "yellow")), ((12, 149, 76, 16), ("white",)),
                          ((10, 166, 205, 17), ("white", "red"))):
        im = wipe(im, rect, "mix", shot, colours=colours)
    im = put(im, 14, 144, [white("Mainly counts as the "), yellow("defending element", 15)], maxw=214)
    im = put(im, 14, 160.5, [white("Hit a weak point for", 11.5)], maxw=200)
    return put(im, 13, 178, [red("extra damage"), white(" and other perks!!")], maxw=214)


PAGES = {"9e7315a97e78": affinity, "d9543b1843c8": page04, "1a663f951e5b": page05, "e211b1f0dbac": page06,
         "64fa4086d5ea": page21, "e64b94dea905": page28, "793c390c1e32": plus_attack, "65d1eb9650cf": plus_guard}


# ---- big title of the food corner ----

def banzai(orig):
    black = [[4.0, "#000000"]]
    im = Image.new("RGBA", orig.size)

    def word(text, size, strokes=black, track=0):
        return seg(text, "#ffffff", strokes, font=ROUND, size=size, shadow=(0, 0.6, "#00000080"), track=track)

    im = put(im, 10, 34, [word("Nanaka & Packy's", 29, [[3.2, "#000000"]])], maxw=300)
    im = put(im, 45, 82, [word("Tasty Eats!", 50, track=1)], maxw=320, bounce=[(0, 5), (-3, -4), (2, 3), (-1, -5)])
    return put(im, 396, 131, [word("Banzai!", 54, track=2)], align="r", maxw=300,
               bounce=[(0, -5), (-3, 4), (2, -3), (-1, 5)])


def draw(key, im, orig):
    if key == LOGO:
        return new_logo()
    if key == LOGO_BLACK:
        return Image.alpha_composite(Image.new("RGBA", orig.size, (0, 0, 0, 255)), new_logo())
    if key in ("dd700a52d3f7", "81de23b057f0"):
        return thumbnail(orig)
    if key in PHASES:
        return banner(key)
    if key in GLOWS:
        return glow(key, orig)
    if key in MASKS:
        return silhouette(key, orig)
    if key in CORNERS:
        return corner(key)
    if key in FRAMES:
        return frames(key, orig)
    if key in PAGES:
        return PAGES[key](orig)
    if key in ("357e3eb96af4", "b9b992879607"):
        return chart(key, orig)
    if key == "fcd6c2b42819":
        return banzai(orig)
    raise KeyError(key)
