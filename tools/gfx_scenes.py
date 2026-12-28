"""draw() for gfx/scenes.tsv: signs in perspective, curved or rotated lettering, label sheets and the title screens."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx

SS = 8
STYLES = None


def load(key):
    return Image.open(gfx.SRC / f"{key}.png").convert("RGBA")


def arr(im):
    return np.asarray(im).copy()


def polymask(size, poly):
    m = Image.new("L", (size[0] * 4, size[1] * 4), 0)
    ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in poly], fill=255)
    return np.asarray(m.resize(size, Image.BOX)) > 100


# ---- painted signs ----

def plane_fill(a, mask, tol=18):
    """Fill mask with a smooth colour plane fitted to its background pixels (outliers = letters are dropped).
    Returns the filled colour field and how far each pixel was from it."""
    ys, xs = np.nonzero(mask)
    pix = a[ys, xs, :3].astype(float)
    design = np.stack([xs, ys, np.ones(len(xs))], 1)
    med = np.median(pix, 0)
    use = np.abs(pix - med).max(1) <= np.percentile(np.abs(pix - med).max(1), 55)
    for _ in range(4):
        coef = np.linalg.lstsq(design[use], pix[use], rcond=None)[0]
        res = np.abs(pix - design @ coef).max(1)
        use = res <= max(tol, np.percentile(res, 45))
    field = design @ coef
    dist = np.zeros(mask.shape)
    dist[ys, xs] = np.abs(pix - field).max(1)
    a[ys, xs, :3] = field.round().clip(0, 255).astype(np.uint8)
    return dist


def letter_colour(orig, mask, dist, share=15):
    m = mask & (dist >= np.percentile(dist[mask], 100 - share))
    return tuple(int(v) for v in np.median(arr(orig)[m][:, :3], 0))


def flat_text(size, lines, fontname, px, fill_h=1.0, pad=1.0, curve=0.0):
    """Alpha mask (at SS) of lines centred in a flat canvas of size w,h; squeezed to fit the width."""
    w, h = round(size[0] * SS), round(size[1] * SS)
    out = Image.new("L", (w, h), 0)
    f = gfx.font(fontname, round(px * SS))
    cap = -f.getbbox("H", anchor="ls")[1]
    gap = round(px * SS * 0.98)
    total = cap + gap * (len(lines) - 1)
    for i, line in enumerate(lines):
        lw = int(f.getlength(line)) + 2 * SS
        m = Image.new("L", (lw, cap * 3), 0)
        ImageDraw.Draw(m).text((SS, cap * 2), line, font=f, fill=255, anchor="ls")
        room = w - round(2 * pad * SS)
        if lw > room:
            m = m.resize((room, m.height), Image.LANCZOS)
        base = (h - total) // 2 + cap + i * gap
        layer = Image.new("L", (w, h), 0)
        layer.paste(m, ((w - m.width) // 2, base - cap * 2))
        out = Image.fromarray(np.maximum(np.asarray(out), np.asarray(layer)))
    if curve:
        a = np.asarray(out)
        xx, yy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        bend = curve * SS * ((xx - w / 2) / (w / 2)) ** 2
        out = Image.fromarray(cv2.remap(a, xx, (yy - bend).astype(np.float32), cv2.INTER_LINEAR))
    return out


def warp(mask, quad, size):
    """Put a flat mask onto quad (image corners for its TL, TR, BR, BL); returns alpha 0..1 of image size."""
    w, h = mask.size
    src = np.float32([(0, 0), (w, 0), (w, h), (0, h)])
    dst = np.float32([(x * SS, y * SS) for x, y in quad])
    mat = cv2.getPerspectiveTransform(src, dst)
    big = cv2.warpPerspective(np.asarray(mask), mat, (size[0] * SS, size[1] * SS), flags=cv2.INTER_LINEAR)
    return cv2.resize(big, size, interpolation=cv2.INTER_AREA).astype(float) / 255


def blend(a, alpha, colour):
    al = alpha[..., None]
    a[..., :3] = (a[..., :3] * (1 - al) + np.array(colour, float) * al).round().clip(0, 255).astype(np.uint8)


def paint(a, quad, lines, colour, px, vertical=False, fontname="SairaCondensed-ExtraBold.ttf", shadow=None,
          pad=1.0, curve=0.0, gain=1.0):
    """Letter `lines` onto the image array inside quad (TL, TR, BR, BL as seen); vertical = reads top to bottom."""
    q = [quad[1], quad[2], quad[3], quad[0]] if vertical else list(quad)

    def side(i, j):
        return float(np.hypot(q[i][0] - q[j][0], q[i][1] - q[j][1]))

    mask = flat_text(((side(0, 1) + side(3, 2)) / 2, (side(0, 3) + side(1, 2)) / 2), lines, fontname, px,
                     pad=pad, curve=curve)
    alpha = np.clip(warp(mask, q, (a.shape[1], a.shape[0])) * gain, 0, 1)
    if shadow:
        dx, dy, c, strength = shadow
        blend(a, np.roll(np.roll(alpha, dy, 0), dx, 1) * strength, c)
    blend(a, alpha, colour)


def keep_front(a, orig, base):
    """Give back what stands in front of the sign in this variant (garlands, stars, characters)."""
    o, b = arr(orig), arr(load(base))
    front = (np.abs(o[..., :3].astype(int) - b[..., :3].astype(int)).max(-1) > 34).astype(np.uint8)
    front = cv2.morphologyEx(front, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    a[front > 0] = o[front > 0]


def plate(a, orig, poly, quad, lines, px, tone=None, shade=0.55, **kw):
    """Erase a sign's plate (poly) and letter it in the colour of its own old letters."""
    mask = polymask(orig.size, poly)
    dist = plane_fill(a, mask)
    colour = tone or letter_colour(orig, mask, dist)
    bg = np.median(a[mask][:, :3], 0)
    kw.setdefault("shadow", (-1, 1, tuple(bg * shade), 0.8))
    paint(a, quad, lines, colour, px, **kw)


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def punch(colour, bg_sample, amount=1.25):
    """Push a muted letter colour away from the plate so blurred signs stay readable."""
    c, b = np.array(colour, float), np.array(bg_sample, float)
    return tuple((b + (c - b) * amount).clip(0, 255))


# ---- shop street ----

STREET_DAY, STREET_EVE, STREET_NIGHT = "46604945231a", "1e44ce13fc7a", "7229bbb9f67f"
STREET = {
    STREET_DAY: STREET_DAY, STREET_EVE: STREET_EVE, STREET_NIGHT: STREET_NIGHT, "dae04d694093": STREET_NIGHT,
    "74ec157cf005": STREET_DAY, "b3c00c1353d9": STREET_DAY, "25b0517f5161": STREET_DAY, "3be60e7cf117": STREET_DAY,
}


def street(key, orig):
    base = STREET[key]
    clean = load(base)
    a = arr(clean)

    def sign(poly, quad, lines, px, amount=1.25, **kw):
        mask = polymask(clean.size, poly)
        probe = arr(clean)
        dist = plane_fill(probe, mask)
        colour = punch(letter_colour(clean, mask, dist), np.median(probe[mask][:, :3], 0), amount)
        plate(a, clean, poly, quad, lines, px, tone=colour, **kw)

    # vertical hanging signs: Health First, Books, Rare Books
    sign(box(178, 0, 191, 37), box(178, 0, 191, 36), ["Health First"], 11.5, 1.4, vertical=True, pad=0.5)
    sign(box(116, 0, 126, 18), box(116, 0, 126, 18), ["Books"], 10.5, 2.0, vertical=True, pad=0.5)
    sign(box(117, 23, 126, 65), box(117, 24, 126, 64), ["Rare Books"], 10.5, 1.35, vertical=True, pad=0.5)
    # shop boards, in perspective
    sign([(300, 29), (373, 10), (373, 29), (300, 46.5)], [(301, 30), (372, 11.5), (372, 28.5), (301, 45.5)],
         ["Five-Star Diner"], 14.5, fontname="SairaCondensed-ExtraBold.ttf", pad=1.5)
    sign([(237, 49.5), (294, 33.5), (294, 46.5), (237, 61)], [(238, 49.5), (293, 34), (293, 46), (238, 60.5)],
         ["Hatsune Spicy"], 12, pad=1.5)
    if key != base:
        # everything in this variant that is not the plain street stays on top of the English signs
        out = a
        keep_front(out, orig, base)
        full = arr(orig)
        changed = np.zeros(a.shape[:2], bool)
        for poly in (box(178, 0, 191, 37), box(116, 0, 126, 18), box(117, 23, 126, 65),
                     [(299, 28), (374, 9), (374, 30), (299, 48)], [(236, 48), (295, 32), (295, 48), (236, 62)]):
            changed |= polymask(clean.size, poly)
        full[changed] = out[changed]
        return Image.fromarray(full, "RGBA")
    return Image.fromarray(a, "RGBA")


# ---- school gate, shrine, fortune booth ----

def school(key, orig):
    base = "df631d7d3dbe" if key == "f6454da0177c" else key
    clean = load(base)
    a = arr(clean)
    dy = 24 if key == "5f7c12d5b3f8" else 0
    plate_box = box(301, 92 + dy, 311, 152 + dy)
    mask = polymask(clean.size, plate_box)
    probe = arr(clean)
    dist = plane_fill(probe, mask)
    bg = np.median(probe[mask][:, :3], 0)
    colour = punch(letter_colour(clean, mask, dist, 8), bg, 1.3)
    plate(a, clean, plate_box, box(301, 93 + dy, 311, 151 + dy), ["Ryusei Academy"], 10.5, tone=colour,
          vertical=True, pad=0.5, shadow=None, gain=1.15)
    if base != key:
        keep_front(a, orig, base)
        full = arr(orig)
        full[mask] = a[mask]
        a = full
    return Image.fromarray(a, "RGBA")


TORII_BOX = box(151, 17, 171, 52)


def torii(key, orig):
    a = arr(orig)
    mask = polymask(orig.size, TORII_BOX)
    probe = arr(orig)
    dist = plane_fill(probe, mask)
    bg = np.median(probe[mask][:, :3], 0)
    colour = punch(letter_colour(orig, mask, dist, 10), bg, 1.35)
    plate(a, orig, TORII_BOX, box(151, 17, 171, 52), ["Asukai", "Shrine"], 10.5, tone=colour, vertical=True, pad=0.5,
          shadow=None, gain=1.1)
    return Image.fromarray(a, "RGBA")


TORII_LAYER = {"0b19fbe9e9db": "850fa237dcd8", "16a5d089dd2a": "30e901d2fbc1", "3548c1251f63": "68b73665d175"}


def torii_layer(key, orig):
    """The sky layers carry scraps of the plaque: swap those pixels for the English plaque's."""
    fg_key = TORII_LAYER[key]
    fg = load(fg_key)
    english = arr(torii(fg_key, fg))[:orig.height]
    a = arr(orig)
    # whatever differs from the sky of its own row inside the plaque is a scrap of the plaque
    sky = np.median(a[:, 128:143, :3].astype(float), 1)[:, None]
    scrap = polymask(orig.size, TORII_BOX) & (np.abs(a[..., :3] - sky).max(-1) > 20)
    a[scrap, :3] = english[scrap, :3]
    return Image.fromarray(a, "RGBA")


def booth(key, orig):
    a = arr(orig)
    # ribbon: white hiragana on light blue, between the stars
    zone = polymask(orig.size, [(303.5, 89), (315, 86), (329, 86), (338.5, 89), (337.5, 101), (326, 99), (314, 99),
                                (304, 102.5)])
    r = a[..., 0].astype(int)
    ribbon = np.median(r[zone])
    white = (zone & (r > ribbon + 22)).astype(np.uint8)
    shade = zone & (r < ribbon - 25) & (a[..., 2] > 150)
    hole = cv2.dilate(white | shade.astype(np.uint8), np.ones((3, 3), np.uint8)) * zone
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), hole, 3, cv2.INPAINT_TELEA)
    bg = np.median(a[zone][:, :3], 0)
    paint(a, box(304.5, 85.5, 337.5, 101.5), ["Fortune"], (255, 255, 255), 12.5, fontname="MPLUSRounded1c-Black.ttf",
          shadow=(1, 1, tuple(bg * [0.45, 0.6, 0.9]), 0.9), pad=0.5, curve=3.0)
    # sandwich board
    board = [(337, 175.5), (360.5, 175.5), (360.5, 194), (336, 194)]
    mask = polymask(orig.size, board)
    plane_fill(a, mask, 14)
    bg = np.median(a[mask][:, :3], 0)
    dark = tuple(bg * 0.55)
    paint(a, box(337, 175, 361, 185), ["Fortune"], (255, 244, 205), 10.5, shadow=(1, 1, dark, 0.8), pad=0.3, gain=1.1)
    paint(a, box(336.5, 184.5, 360.5, 194.5), ["¥100"], (255, 232, 140), 11.5, fontname="MPLUSRounded1c-Black.ttf",
          shadow=(1, 1, dark, 0.8), pad=0.5, gain=1.1)
    return Image.fromarray(a, "RGBA")


# ---- small art ----

def rotated_text(a, centre, angle, text, colour, px, width, fontname="MPLUSRounded1c-Black.ttf", edge=None):
    """Text centred on a point, turned `angle` degrees counterclockwise."""
    t = np.radians(angle)
    u = np.array([np.cos(t), -np.sin(t)])
    v = np.array([np.sin(t), np.cos(t)])
    c, hw, hh = np.array(centre, float), width / 2, px * 0.75
    quad = [tuple(c - u * hw - v * hh), tuple(c + u * hw - v * hh), tuple(c + u * hw + v * hh),
            tuple(c - u * hw + v * hh)]
    mask = flat_text((width, hh * 2), [text], fontname, px, pad=0.2)
    alpha = warp(mask, quad, (a.shape[1], a.shape[0]))
    if edge:
        big = cv2.dilate((alpha * 255).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
        blend(a, big.astype(float) / 255 * edge[1], edge[0])
    blend(a, alpha, colour)


def glue(key, orig):
    a = arr(orig)
    for cx, cy, r, px in ((41.3, 38.2, 17.3, 11.5), (112, 32.3, 10.4, 7.6)):
        yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
        disc = (xx + .5 - cx) ** 2 + (yy + .5 - cy) ** 2 <= r * r
        red = disc & (a[..., 0] > 200) & (a[..., 1] < 80)
        base = np.median(a[red][:, :3], 0)
        a[disc, :3] = base.astype(np.uint8)
        t = np.radians(34)
        u, v = np.array([np.cos(t), -np.sin(t)]), np.array([np.sin(t), np.cos(t)])
        along = (xx + .5 - cx) * v[0] + (yy + .5 - cy) * v[1]
        a[disc & (np.abs(along) < 0.8), :3] = (255, 176, 40)
        for text, side in (("GLUE", -1), ("CLUB", 1)):
            centre = np.array([cx, cy]) + v * side * r * 0.42
            rotated_text(a, centre, 34, text, (255, 255, 255), px, r * 1.65, "SairaCondensed-ExtraBold.ttf")
    return Image.fromarray(a, "RGBA")


def sausage(key, orig):
    """The whole label is new: a fish instead of the original's picture (docs/decisions.md, D10)."""
    a = arr(orig)
    label = [(56, 80), (66, 68), (74, 60), (84, 50), (94, 41), (98, 36), (106, 37), (115, 39), (121, 44), (125, 49),
             (128, 55), (131, 61), (134, 67), (130, 73), (123, 81), (118, 88), (111, 95), (106, 101), (100, 106),
             (92, 115), (87, 109), (82, 104), (76, 97), (71, 92), (64, 86)]

    def shape(draw):
        m = Image.new("L", (orig.width * SS, orig.height * SS), 0)
        draw(ImageDraw.Draw(m))
        return np.asarray(m.resize(orig.size, Image.BOX)).astype(float) / 255

    def points(*uv):    # u right, v down on the label, which is turned 45 degrees
        c, s = (92.5, 77.5), 0.5 ** 0.5
        return [((c[0] + (u - v) * s) * SS, (c[1] + (u + v) * s) * SS) for u, v in uv]

    paper = shape(lambda d: d.polygon([(x * SS, y * SS) for x, y in label], fill=255))
    yy, xx = np.mgrid[:orig.height, :orig.width]
    across = np.abs((xx - 95) + (yy - 75)) / 2 ** 0.5 / 26      # 0 on the sausage's axis, 1 at its sides
    blend(a, paper, np.array([253, 252, 250]) - 38 * np.clip(across[..., None], 0, 1.1) ** 3)
    angle = np.linspace(0, 2 * np.pi, 60)
    fish = shape(lambda d: (d.polygon(points(*zip(-2 + 12 * np.cos(angle), 5.5 * np.sin(angle))), fill=255),
                            d.polygon(points((8, 0), (16, -6), (14, 0), (16, 6)), fill=255)))
    blend(a, fish, (62, 132, 214))
    blend(a, shape(lambda d: d.polygon(points(*zip(-9 + 1.4 * np.cos(angle), -1.2 + 1.4 * np.sin(angle))), fill=255)),
          (255, 255, 255))
    rotated_text(a, (106, 64), -45, "Top Secret", (240, 62, 128), 10, 42)
    return Image.fromarray(a, "RGBA")


def bat(key, orig):
    a = arr(orig)
    # the bat tapers towards (173, 126): its shading is constant along rays from there, so take a clean stretch
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]].astype(np.float32)
    clean = cv2.remap(a, 173 + (xx - 173) * 0.55, 126 + (yy - 126) * 0.55, cv2.INTER_LINEAR)
    zone = polymask(orig.size, [(12, 0), (64, 0), (80, 22), (58, 34)]) & (a[..., 3] > 0)
    a[zone, :3] = clean[zone, :3]
    rotated_text(a, (55.5, 23), -43, "Bat", (58, 40, 0), 19, 40, "KaushanScript-Regular.ttf")
    a[..., 3] = arr(orig)[..., 3]
    return Image.fromarray(a, "RGBA")


def heart(key, orig):
    a = arr(orig)
    zone = polymask(orig.size, [(347, 191), (368, 174), (414, 168), (417, 186), (416, 198), (404, 201),
                                (396, 200), (385, 200), (372, 204), (356, 208)])
    white = zone & (a[..., 1] > 222) & (a[..., 2] > 235)
    hole = cv2.dilate(white.astype(np.uint8), np.ones((3, 3), np.uint8))
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), hole, 3, cv2.INPAINT_TELEA)
    rotated_text(a, (381.5, 187), 22, "Shi-kun", (255, 255, 255), 17, 58, edge=((240, 130, 195), 0.45))
    return Image.fromarray(a, "RGBA")


# ---- cards and sheets ----

def put(im, rect, text, style, align="cm", erase="clear", orig=None, **opts):
    global STYLES
    STYLES = STYLES or gfx.styles()
    s = gfx.style_for({"style": style, "opts": ""}, STYLES)
    s.update(opts)
    if erase:
        im = gfx.erase(im, rect, erase, orig)
    return gfx.draw_text(im, rect, text, s, align) if text else im


def apology(key, orig):
    im = put(orig, (107, 1, 273, 42), "I'm Sorry", "scenes_sorry")
    im = gfx.erase(im, (158, 70, 322, 135), "clear", orig)
    im = put(im, (170, 76, 308, 84), "We sincerely apologize for the\nvery unsightly content shown\n"
             "and for the trouble it caused.", "scenes_apology", "lm", erase=None)
    return put(im, (264, 183, 192, 32), "Wood Glue Club", "scenes_apology", "rm", size=19)


def card(key, orig):
    im = gfx.erase(orig, (18, 53, 105, 97), "clear", orig)
    im = gfx.erase(im, (18, 157, 105, 42), "clear", orig)
    for y, text in ((54, "Fastest KO"), (73, "Max Damage"), (92, "Max Combo"), (111, "Max EX Bonus"),
                    (130, "Max Score"), (159, "Wins vs. CPU"), (178, "Versus Wins")):
        im = put(im, (19, y, 101, 18), text, "scenes_label", "lm", erase=None)
    for y in (161, 180):
        im = put(im, (232, y, 28, 16), "wins", "scenes_label", "lm", size=11)
    return im


def friend_labels(key, orig):
    im = gfx.erase(orig, (0, 29, 124, 18), "clear", orig)
    im = gfx.erase(im, (139, 29, 19, 18), "clear", orig)
    im = put(im, (0, 29, 60, 17), "Friends", "scenes_friend", erase=None)
    return put(im, (64, 29, 61, 17), "Connections", "scenes_friend", erase=None)


# Cells in the executable (u, v, w, h; from file 0x191B3C, 24 bytes each with the screen x, y; from 0x191EEC, 16 bytes):
# 0,0,283 and 0,77,283 whole rows; 117,0,166; 239,0,44; 0,19,103/104; 103,19,77/78; 0,38,274; 0,77,84; 0,94,96;
# 117,94,96; 0,111,118; 0,58,54; 63,58,45; 128,58,74; 223,58,44. Text past a cell's right edge is cut off.
# "Accept / Decline" (cells of 36 and 25 px for the text) answer "Accept the battle?": Yes / No.
BUTTONS = [
    (1, [(18, 87, "Add Friend"), (135, 70, "Challenge"), (256, 26, "Back")]),
    (20, [(18, 84, "Show Friends Only"), (122, 57, "Show All"), (200, 26, "Yes"), (244, 36, "No")]),
    (39, [(18, 110, "Reset My Card"), (176, 26, "Edit"), (247, 26, "Back")]),
    (59, [(18, 35, "Yes"), (82, 25, "No"), (146, 55, "Cancel"), (242, 25, "Next")]),
    (78, [(18, 65, "Delete Card"), (134, 80, "View Details"), (256, 26, "Back")]),
    (95, [(18, 77, "Sort by Name"), (134, 78, "Sort by Update Date")]),
    (112, [(18, 99, "Sort by Versus Wins")]),
]


def buttons(key, orig):
    im = orig
    for y, items in BUTTONS:
        for x, w, text in items:
            # the sheet ends right under the last row: only the faint glow may spill off it
            im = put(im, (x, y, w, 15), text, "scenes_btn", "lm", spill=1)
    return im


def friend_head(key, orig):
    im = gfx.erase(orig, (20, 7, 180, 24), "clear", orig)
    # the star behind the first letters is art: take it back and mend it under the old glyphs
    a, o = arr(im), arr(orig)
    star = polymask(orig.size, [(2, 5), (15, 8), (22, 1), (23, 12), (23.5, 27), (21, 33), (13, 24), (2, 27), (7, 17)])
    r, g, b = (o[..., i].astype(int) for i in range(3))
    body = star & (r > 200) & (g > 160) & (b > 240)
    edge = star & (r > 180) & (g < 110) & (b > 200)
    fill = np.median(o[body][:, :3], 0)
    a[star] = (*fill.astype(np.uint8), 255)
    a[edge] = o[edge]
    a[:, :20] = o[:, :20]
    ring = (star & ~cv2.erode(star.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool))
    a[ring] = (*np.median(o[edge][:, :3], 0).astype(np.uint8), 255) if edge.any() else (255, 60, 255, 255)
    im = Image.fromarray(a, "RGBA")
    return put(im, (13, 6, 186, 25), "KuruKuru Card Friend List", "scenes_title", erase=None)


def card_edit(key, orig):
    im = put(orig, (14, 0, 98, 19), "Greeting", "scenes_head")
    im = put(im, (14, 22, 98, 19), "Wallpaper Color", "scenes_head")
    im = put(im, (0, 66, 128, 19), "Wallpaper Character", "scenes_head", size=14, min=10)
    return put(im, (34, 132, 58, 19), "OK", "scenes_head")


LEFT_NAMES = ["Synn", "Synn (Demon Lord)", "Nanaka", "Nanaka (Demon)", "Lolotte", "Misa", "Ria", "Azel",
              "Macaroon", "Melilot", "Sally-chan", "Odelock", "Pasta", "Ardin", "Soltia", "Bylas",
              "Bylas (Berserk)"]
RIGHT_NAMES = ["Packy Demon", "Grunt Demon N", "Grunt Demon S", "Grunt Demon P", "Cat Demon N", "Cat Demon S",
               "Cat Demon P", "Feena", "Temari", "Yui", "Rin", "Chelsea", "Crys", "Ana", "Taiga", "Shana",
               "Dokuro-chan"]


def name_sheet(key, orig):
    im = orig
    for x, w, names in ((0, 106, LEFT_NAMES), (106, 106, RIGHT_NAMES)):
        for i, text in enumerate(names):
            im = put(im, (x, 1 + 20 * i, w, 19), text, "scenes_name")
    return put(im, (1, 341, 96, 19), "Packy", "scenes_name")


BUTTON_NAMES = [
    ["Synn", "Synn (Demon Lord)", "Nanaka", "Nanaka (Demon)", "Lolotte", "Misa", "Ria"],
    ["Azel", "Macaroon", "Melilot", "Sally-chan", "Odelock", "Pasta", "Ardin"],
    ["Soltia", "Bylas", "Bylas (Berserk)", "", "Packy Demon", "Grunt Demon N", "Grunt Demon S"],
    ["Grunt Demon P", "Cat Demon N", "Cat Demon S", "Cat Demon P", "Feena", "Temari", "Yui"],
    ["Rin", "Chelsea", "Crys", "Ana", "Taiga", "Shana", "Dokuro-chan"],
]


def name_buttons(key, orig):
    im = orig
    for top in (1, 114):
        for col, names in enumerate(BUTTON_NAMES):
            x = 1 + 71 * col
            for i, text in enumerate(names):
                if not text:
                    continue
                y = top + 16 * i + (1 if top == 1 and i > 6 else 0)
                im = gfx.erase(im, (x + 3, y, 64, 15), f"rowfill:{x + 3}", orig)
                im = put(im, (x + 2, y, 66, 15), text, "scenes_plate", erase=None)
    return im


def searching(key, orig):
    return put(orig, (0, 0, 256, 30), "Searching for an opponent...", "scenes_search", spill=1)


def rank_up(key, orig):
    a, o = arr(orig), arr(orig)
    # the dotted white inside the oval repeats every 7x6 px: tile a clean patch over the old lettering
    for x0, x1 in ((60, 128), (161, 307)):
        for y in range(39, 68):
            a[y, x0:x1] = o[66 + (y - 66) % 6, 180 + (np.arange(x0, x1) - 180) % 7]
    im = Image.fromarray(a, "RGBA")
    # the game puts the number between the two, left of the middle: "Rank 5 Achieved!" fills the oval as the original does
    im = put(im, (48, 41, 76, 25), "Rank", "scenes_rank", "rm", erase=None)
    return put(im, (168, 41, 132, 25), "Achieved!", "scenes_rank", "lm", erase=None)


# ---- title screens ----

PLAIN_TITLE, FADED_TITLE, INSTALL_TITLE = "e7d15dec7631", "314c711703cc", "5d5e5b402fab"
LOGO = "4a3e9fce9653"


def logo_placement(screen):
    """2x3 matrix that carries the logo texture onto the title screen (matched on the Japanese originals)."""
    logo, bg = load(LOGO), screen
    sift = cv2.SIFT_create(contrastThreshold=0.01)

    def features(a):
        return sift.detectAndCompute(cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2GRAY), None)

    flat = Image.new("RGBA", logo.size, (222, 160, 200, 255))
    flat.alpha_composite(logo)
    big = lambda a: cv2.resize(a, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    k1, d1 = features(big(arr(flat)))
    k2, d2 = features(big(arr(bg)))
    good = [m for m, n in cv2.BFMatcher().knnMatch(d1, d2, k=2) if m.distance < 0.8 * n.distance]
    src = np.float32([k1[m.queryIdx].pt for m in good]) / 3
    dst = np.float32([k2[m.trainIdx].pt for m in good]) / 3
    mat, inliers = cv2.estimateAffinePartial2D(src, dst, ransacReprojThreshold=2)
    if mat is None or inliers.sum() < 8:
        raise ValueError("logo not found on the title screen")
    return mat


def title_plain():
    """The plain title screen with the English logo of the `banners` group (gfx/out's copy: build.py draws it first)."""
    path = gfx.OUT / f"{LOGO}.png"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        gfx.render("banners", [LOGO])[LOGO].save(path)
    orig = load(PLAIN_TITLE)
    mat = logo_placement(orig)

    def place(im):
        # premultiplied, so transparent texels do not bleed into the edge
        p = arr(im).astype(np.float32)
        p[..., :3] *= p[..., 3:] / 255
        return cv2.warpAffine(p, mat, orig.size, flags=cv2.INTER_LINEAR)

    old, new = place(load(LOGO)), place(Image.open(path).convert("RGBA"))
    # only where the two logos differ: the wing and STARLIT BRAVE!! stay the screen's own pixels
    changed = cv2.dilate((np.abs(old - new).max(-1) > 6).astype(np.uint8), np.ones((3, 3), np.uint8))
    a = arr(orig)
    keep = a.copy()
    # the screen shows the logo under a pink veil: fit it per channel on the original's opaque pixels
    solid = old[..., 3] > 250
    for c in range(3):
        slope, offset = np.polyfit(old[..., c][solid], a[..., c][solid].astype(np.float32), 1)
        new[..., c] = new[..., c] * slope + offset * new[..., 3] / 255
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), changed, 5, cv2.INPAINT_TELEA)
    al = new[..., 3:] / 255
    a[..., :3] = (a[..., :3] * (1 - al) + new[..., :3]).round().clip(0, 255).astype(np.uint8)
    return Image.fromarray(np.where(changed[..., None] > 0, a, keep), "RGBA")


def install_banner(im, orig):
    a = arr(im)
    zone = np.zeros(a.shape[:2], bool)
    zone[13:36, 3:156] = True
    r, g, b = (arr(orig)[..., i].astype(int) for i in range(3))
    white = (r > 215) & (g > 215) & (b > 215)
    purple = (b > 185) & (g < 200)
    glyphs = cv2.dilate((zone & (white | purple)).astype(np.uint8), np.ones((5, 5), np.uint8)) * zone
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), glyphs.astype(np.uint8), 4, cv2.INPAINT_TELEA)
    return put(Image.fromarray(a, "RGBA"), (6, 13, 148, 23), "Data Install", "scenes_install", erase=None)


def title(key, orig):
    english = title_plain()
    if key == PLAIN_TITLE:
        return english
    if key == INSTALL_TITLE:
        # everything but the banner is the plain screen
        a, o, p, e = arr(orig), arr(orig), arr(load(PLAIN_TITLE)), arr(english)
        same = np.abs(o[..., :3].astype(int) - p[..., :3].astype(int)).max(-1) < 24
        a[same] = e[same]
        return install_banner(Image.fromarray(a, "RGBA"), orig)
    # the faded screen: the same linear fade, fitted per channel, applied to the English one
    plain, faded, e = arr(load(PLAIN_TITLE)).astype(float), arr(orig).astype(float), arr(english).astype(float)
    a = arr(orig)
    for c in range(3):
        slope, offset = np.polyfit(plain[..., c].ravel(), faded[..., c].ravel(), 1)
        changed = np.abs(e[..., c] - plain[..., c]) > 0.5
        a[..., c][changed] = (e[..., c][changed] * slope + offset).round().clip(0, 255)
    return Image.fromarray(a, "RGBA")


def draw(key, im, orig):
    if key in STREET:
        return street(key, orig)
    for ids, fn in DRAW:
        if key in ids.split():
            return fn(key, orig)
    raise ValueError(f"nothing to draw for {key}")


DRAW = [
    ("f6454da0177c 1de1b2c5389b 1c5041cefb61 daf71c6a0043 df631d7d3dbe 5f7c12d5b3f8", school),
    ("850fa237dcd8 30e901d2fbc1 68b73665d175", torii),
    (" ".join(TORII_LAYER), torii_layer),
    ("d0fb172fdf79 eafd52c179f7 3290385f45c4 bf12df974f54 600d98c4ec71 11ef0ccab3d9", booth),
    ("0e4a140427bd", glue), ("f9adde4e1918", sausage), ("faf719c6fffb", bat), ("c7d820fd06fc", heart),
    ("6297e40fbda5", apology),
    ("cf193bf1dc59 a38c9315c9c7 c8c5d4933f66 fa1cd492bb80 0f3e58fdefee 6eb7757fe8c9 73e9f99a7c7f 92667f48efc9", card),
    ("faf71831c8c5", friend_labels), ("ea2082ac3917", buttons), ("c2e16d4a7e5c", friend_head),
    ("413b54146a61", card_edit), ("9f8f49a68c10", name_sheet), ("be9bb2e48c61", name_buttons),
    ("8b3019b253be", searching), ("882809baeb66", rank_up),
    (f"{PLAIN_TITLE} {FADED_TITLE} {INSTALL_TITLE}", title),
]
