"""movie.py: the opening movie (DISK2/MOVIE/SB.PMF) with its Japanese in English. Texts and per-shot data: gfx/movie.json.

    english(pmf) -> the finished movie (cached in work/moviecache/ by a hash of the inputs)
    python -X utf8 tools/movie.py build OUT.pmf
    python -X utf8 tools/movie.py sheet OUT.png FIRST LAST STEP     original above English

Character cards: each title is covered by plates that carry the English text and follow the card's motion (a similarity
transform per frame, found by SIFT matches against a sharp reference frame). Coordinates in gfx/movie.json are those of
the 960x544 (twice enlarged) reference frame.
Title logo: only the pixels in which the `banners` group's English title texture differs from the Japanese one are
replaced, with the movie's own zoom, white wash and blur; the letters that fly in are drawn anew in the same lettering.
Copyright lines: the Japanese block is inpainted and covered by a white veil with the English lines.
`sheet` renders only the shots it needs; `build` needs gfx/out/4a3e9fce9653.png and takes a few minutes the first time."""
import hashlib
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx
import pmf as PMF

W, H = 480, 272
DATA = ROOT / "gfx/movie.json"
CACHE = ROOT / "work/moviecache"
SOURCE = ROOT / "work/iso/PSP_GAME/USRDIR/DISK2/MOVIE/SB.PMF"
S, MX, MY = 3, 160, 120     # plate canvas: supersampling and margin around the screen (reference frame pixels)
LOGO_ID = "4a3e9fce9653"


def data():
    return json.loads(DATA.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- tracking

def big(frame):
    return cv2.cvtColor(cv2.resize(frame, (W * 2, H * 2), interpolation=cv2.INTER_CUBIC), cv2.COLOR_RGB2GRAY)


def quad(line, grow=0):
    """Corners (1x) of a line's box along its baseline direction."""
    a, b = np.array(line["p"], float) / 2
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array([-u[1], u[0]]) * (line["h"] / 4 + grow)
    a, b = a - u * grow, b + u * grow
    return np.array([a - n, b - n, b + n, a + n])


def centre(card):
    return np.mean([quad(line) for line in card["lines"]], axis=(0, 1))


def track(frames, card):
    """{frame: [cx, cy, scale, angle]}: where the card's centre is, and how the title is scaled and turned there."""
    sift = cv2.SIFT_create(nfeatures=0, contrastThreshold=0.02)
    mask = np.zeros((H * 2, W * 2), np.uint8)
    for line in card["lines"]:
        cv2.fillPoly(mask, [np.round(quad(line, 2) * 2).astype(np.int32)], 255)
    kref, dref = sift.detectAndCompute(big(frames[card["ref"]]), mask)
    c0 = centre(card)

    def one(f):
        k, d = cv2.SIFT_create(nfeatures=0, contrastThreshold=0.02).detectAndCompute(big(frames[f]), None)
        if d is None or len(k) < 10:
            return f, None
        pairs = cv2.BFMatcher().knnMatch(dref, d, k=2)
        good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < 0.78 * p[1].distance]
        if len(good) < 10:
            return f, None
        src = np.float32([kref[m.queryIdx].pt for m in good]) / 2
        dst = np.float32([k[m.trainIdx].pt for m in good]) / 2
        M, inl = cv2.estimateAffinePartial2D(src, dst, ransacReprojThreshold=2.0, maxIters=5000, confidence=0.999)
        if M is None or inl.sum() < card.get("inliers", 14):
            return f, None
        s = math.hypot(M[0, 0], M[1, 0])
        th = math.atan2(M[1, 0], M[0, 0])
        if not (0.3 < s < 3 and abs(th) < 0.5):
            return f, None
        c = M[:, :2] @ c0 + M[:, 2]
        return f, [float(c[0]), float(c[1]), s, th]

    first, last = card["frames"]
    with ThreadPoolExecutor(8) as pool:
        found = dict(pool.map(one, range(first, last + 1)))
    for f in card.get("drop", []):
        found[f] = None
    found.update({int(f): v for f, v in card.get("keys", {}).items()})
    good = sorted(f for f, v in found.items() if v)
    if len(good) < 8:
        raise ValueError(f"{card['name']}: only {len(good)} frames tracked")
    out = {}
    for f in range(first, last + 1):
        if found[f]:
            out[f] = found[f]
            continue
        before = [g for g in good if g < f]
        after = [g for g in good if g > f]
        if before and after:
            a, b = before[-1], after[0]
        else:       # outside the tracked range: go on at the same speed
            near = good[:6] if not before else good[-6:]
            a, b = near[0], near[-1]
        t = (f - a) / (b - a)
        out[f] = [found[a][i] + (found[b][i] - found[a][i]) * t for i in range(4)]
    return out


# ---------------------------------------------------------------- plates

def canvas():
    return Image.new("RGBA", ((W + 2 * MX) * S, (H + 2 * MY) * S))


def scaled(style, k):
    st = dict(style, size=style["size"] * k, min=style.get("min", style["size"]) * k)
    st["strokes"] = [[w * k, c] for w, c in style.get("strokes", [])]
    if "shadow" in st:
        st["shadow"] = [st["shadow"][0] * k, st["shadow"][1] * k, st["shadow"][2]]
    return st


def line_art(line, look):
    """(plate, lettering) of one title line on the canvas."""
    a, b = (np.array(line["p"], float) / 2 + [MX, MY]) * S
    u = (b - a) / np.linalg.norm(b - a)
    angle = math.degrees(math.atan2(u[1], u[0]))
    mid = (a + b) / 2 + u * line.get("shift", 0) / 2 * S
    kind = line["kind"]
    style = dict(data()["styles"][kind], _align="c")
    style["strokes"] = [[w, look["ink"] if c == "@ink" else c] for w, c in style["strokes"]]
    if "shadow" in style:
        style["shadow"] = style["shadow"][:2] + [look["dark"]]
    height = (line["h"] / 2 + data()["grow"]) * S
    jp = np.linalg.norm(b - a)
    room = line.get("maxw", 440) * S
    img, top, base, _ = gfx.lettering(line["text"], scaled(style, S), int(room), int(height * 1.4))
    ink = img.getbbox()
    length = max(jp, ink[2] - ink[0] - height * 0.2) + 6 * S
    lean = height * 0.22
    half = length / 2 + 2 * lean      # the slanted ends lie outside the Japanese

    # the plate, drawn level and turned about its centre
    pad = 8 * S
    size = (int(2 * half + 2 * pad), int(height + 2 * pad))
    x0, x1, y0, y1 = pad, size[0] - pad, pad, size[1] - pad
    shape = [(x0 + 2 * lean, y0), (x1, y0), (x1 - 2 * lean, y1), (x0, y1)]
    solid = Image.new("L", size)
    ImageDraw.Draw(solid).polygon(shape, fill=255)
    plate = Image.new("RGBA", size)
    shadow = Image.new("RGBA", size, gfx.rgba(look["dark"]))
    shadow.putalpha(solid.filter(ImageFilter.GaussianBlur(S)).point(lambda v: v * 2 // 5))
    plate.alpha_composite(shadow, (2 * S, 2 * S))
    body = gfx.gradient(size, look["plate"], y0, y1)
    body.putalpha(solid)
    plate.alpha_composite(body)
    d = ImageDraw.Draw(plate)
    d.line(shape + [shape[0], shape[1]], fill=gfx.rgba(look["edge"]), width=round(1.8 * S), joint="curve")
    d.line([(x0 + lean * 0.8 + 3 * S, y1 - 3.2 * S), (x1 - 2 * lean - 3 * S, y1 - 3.2 * S)], fill=gfx.rgba(look["stripe"]),
           width=round(1.2 * S))
    d.line([(x0 + 2 * lean + 3 * S, y0 + 3 * S), (x1 - 3 * S - lean * 0.8, y0 + 3 * S)], fill=gfx.rgba(look["stripe"]),
           width=S)

    def turned(picture, at):
        r = picture.rotate(-angle, Image.BICUBIC, expand=True)
        out = canvas()
        out.paste(r, (round(at[0] - r.width / 2), round(at[1] - r.height / 2)))
        return out

    text = Image.new("RGBA", (img.width, img.height + 2 * int(abs(img.height / 2 - (top + base) / 2)) + 2))
    text.paste(img, (0, round(text.height / 2 - (top + base) / 2)))
    n = np.array([-u[1], u[0]])
    return turned(plate, mid), turned(text, mid + n * line.get("dy", 0) / 2 * S), u


def premultiplied(img):
    a = np.asarray(img).astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255
    return a


class Card:
    def __init__(self, frames, card):
        self.card = card
        look = data()["looks"][card["look"]]
        self.art = [line_art(line, look) for line in card["lines"]]
        self.arts = [(premultiplied(p), premultiplied(t), u) for p, t, u in self.art]
        self.path = track(frames, card)
        self.full = self.compose([1.0] * len(self.arts))
        self.c0 = centre(card)

    def compose(self, progress):
        out = np.zeros(((H + 2 * MY) * S, (W + 2 * MX) * S, 4), np.float32)

        def put(layer, p, u):
            if p <= 0:
                return
            if p < 1:       # slides in from the left with a streak
                far = (1 - p) * 110 * S
                shift = np.float32([[1, 0, -u[0] * far], [0, 1, -u[1] * far]])
                layer = cv2.warpAffine(layer, shift, (layer.shape[1], layer.shape[0]))
                layer = cv2.blur(layer, (max(1, int((1 - p) * 70 * S)), 1)) * min(1.0, 0.4 + p)
            box = np.nonzero(layer[..., 3].any(1))[0], np.nonzero(layer[..., 3].any(0))[0]
            if not len(box[0]):
                return
            r = slice(box[0][0], box[0][-1] + 1), slice(box[1][0], box[1][-1] + 1)
            out[r] = layer[r] + out[r] * (1 - layer[r][..., 3:] / 255)

        for i in (0, 1):    # all plates, then all lettering, so no plate hides a neighbour's text
            for (plate, text, u), p in zip(self.arts, progress):
                put((plate, text)[i], p, u)
        return out

    def matrix(self, params):
        cx, cy, s, th = params
        R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]) * s
        t = np.array([cx, cy]) - R @ self.c0
        # canvas pixel -> reference frame -> this frame, twice enlarged
        A = 2 * R / S
        b = 2 * (t - R @ np.array([MX, MY]))
        return np.float32(np.column_stack([A, b]))

    def draw(self, f, frame):
        card = self.card
        progress = []
        for line in card["lines"]:
            a, b = line["wipe"]
            t = min(1.0, max(0.0, (f - a + 1) / (b - a + 1)))
            progress.append(1 - (1 - t) ** 2)
        if not any(progress):
            return frame
        layer = self.full if min(progress) >= 1 else self.compose(progress)
        now = np.array(self.path[f])
        first, last = card["frames"]
        prev = np.array(self.path[max(first, f - 1)])
        nxt = np.array(self.path[min(last, f + 1)])

        def speed(p, q):
            return math.hypot(*(p[:2] - q[:2])) + abs(p[2] - q[2]) * 150

        steps = [now]
        v = min(speed(now, prev), speed(now, nxt))
        if v > 4:       # sustained movement: smear along it
            steps = [now + (nxt - prev) * k for k in np.linspace(-0.18, 0.18, min(9, int(v / 2) + 2))]
        warped = sum(cv2.warpAffine(layer, self.matrix(p), (W * 2, H * 2)) for p in steps) / len(steps)
        warped = cv2.resize(warped, (W, H), interpolation=cv2.INTER_AREA)
        blur = card.get("blur", {}).get(str(f))
        if blur:        # [length, degrees]: the direction of the movie's own smear
            n = int(blur[0]) | 1
            kernel = np.zeros((n, n), np.float32)
            d = np.array([math.cos(math.radians(blur[1])), math.sin(math.radians(blur[1]))]) * (n // 2)
            c = np.array([n // 2, n // 2])
            cv2.line(kernel, tuple(np.round(c - d).astype(int).tolist()), tuple(np.round(c + d).astype(int).tolist()), 1.0)
            warped = cv2.filter2D(warped, -1, kernel / kernel.sum())
        alpha = card.get("alpha", {}).get(str(f), 1.0)
        warped = warped * alpha
        return np.clip(warped[..., :3] + frame * (1 - warped[..., 3:] / 255) + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- copyright lines

class Copyright:
    def __init__(self, frames, spec):
        first, last = spec["frames"]
        x, y, w, h = spec["old"]
        # the lines stand still over changing art: a pixel that is darker than its surroundings in most samples is text
        hats = []
        for f in range(first + 5, last - 5, 11):
            g = cv2.cvtColor(np.array(frames[f, y:y + h, x:x + w]), cv2.COLOR_RGB2GRAY)
            hats.append(cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, np.ones((5, 5), np.uint8)))
        mask = (np.percentile(np.array(hats), 40, axis=0) > spec.get("thresh", 22)).astype(np.uint8)
        self.mask = np.zeros((H, W), np.uint8)
        self.mask[y:y + h, x:x + w] = cv2.dilate(mask, np.ones((3, 3), np.uint8))
        px, py, pw, ph = spec["plate"]
        veil = Image.new("L", (W, H))
        ImageDraw.Draw(veil).rounded_rectangle((px, py, px + pw - 1, py + ph - 1), 4, fill=round(spec["veil"] * 255))
        self.veil = np.asarray(veil).astype(np.float32)[..., None] / 255
        style = dict(data()["styles"]["legal"], _align="c")
        text = Image.new("RGBA", (W, H))
        step = spec["step"]
        for i, line in enumerate(spec["lines"]):
            img, top, base, _ = gfx.lettering(line, style, pw - 4, step + 3)
            mid = py + 3 + step * i + step / 2
            text.alpha_composite(img, (round(px + (pw - img.width) / 2), round(mid - (top + base) / 2)))
        self.text = premultiplied(text)

    def draw(self, f, frame):
        out = cv2.inpaint(np.ascontiguousarray(frame), self.mask * 255, 3, cv2.INPAINT_TELEA).astype(np.float32)
        out = out * (1 - self.veil) + 255 * self.veil
        out = self.text[..., :3] + out * (1 - self.text[..., 3:] / 255)
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- title logo (art of the graphics group `banners`)

def texture(path):
    return premultiplied(Image.open(path).convert("RGBA"))


def warp(layer, M):
    return cv2.warpAffine(layer, np.float32(M), (W, H), flags=cv2.INTER_CUBIC).clip(0, 255)


def over(layer, ground):
    return layer[..., :3] + ground * (1 - layer[..., 3:] / 255)


class Logo:
    """One stretch in which the whole logo stands, flashes in or blurs out. Only the pixels in which the English title
    texture differs from the Japanese one change."""

    def __init__(self, frames, spec):
        self.old = texture(ROOT / f"work/gfx_all/{LOGO_ID}.png")
        art = ROOT / f"gfx/out/{LOGO_ID}.png"
        if not art.exists():
            raise ValueError(f"{art} is missing: render the group `banners` first")
        self.new = texture(art)
        diff = (np.abs(self.old - self.new).max(-1) > 10).astype(np.uint8) * 255
        self.diff = cv2.dilate(diff, np.ones((3, 3), np.uint8)).astype(np.float32)
        self.ground = spec["ground"]
        self.path = self.follow(frames, spec)

    def follow(self, frames, spec):
        """Texture -> frame transform of every frame (scale and shift; the logo never turns)."""
        ref = spec["ref"]
        # texture -> reference frame by features of the logo, composed on a light ground like the movie's
        up = cv2.resize(over(self.old, 235).astype(np.uint8), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        sift = cv2.SIFT_create(contrastThreshold=0.02)
        k0, d0 = sift.detectAndCompute(cv2.cvtColor(up, cv2.COLOR_RGB2GRAY), None)
        k1, d1 = sift.detectAndCompute(big(frames[ref]), None)
        good = [p[0] for p in cv2.BFMatcher().knnMatch(d0, d1, k=2) if p[0].distance < 0.8 * p[1].distance]
        M, _ = cv2.estimateAffinePartial2D(np.float32([k0[m.queryIdx].pt for m in good]) / 3,
                                           np.float32([k1[m.trainIdx].pt for m in good]) / 2, ransacReprojThreshold=1.5)
        base = np.array([math.hypot(M[0, 0], M[1, 0]), M[0, 2], M[1, 2]])

        # every other frame: reference frame -> frame, by features of the logo (it zooms slowly)
        alpha = warp(self.old, [[base[0], 0, base[1]], [0, base[0], base[2]]])[..., 3]
        mask = cv2.resize(cv2.dilate((alpha > 60).astype(np.uint8) * 255, np.ones((5, 5), np.uint8)), (W * 2, H * 2))
        kr, dr = cv2.SIFT_create(contrastThreshold=0.02).detectAndCompute(big(frames[ref]), mask)

        def one(f):
            k, d = cv2.SIFT_create(contrastThreshold=0.02).detectAndCompute(big(frames[f]), None)
            if d is None or len(k) < 10:
                return None
            pairs = cv2.BFMatcher().knnMatch(dr, d, k=2)
            good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < 0.8 * p[1].distance]
            if len(good) < 20:
                return None
            A, inl = cv2.estimateAffinePartial2D(np.float32([kr[m.queryIdx].pt for m in good]) / 2,
                                                 np.float32([k[m.trainIdx].pt for m in good]) / 2,
                                                 ransacReprojThreshold=1.2, maxIters=5000)
            if A is None or inl.sum() < 20:
                return None
            z = math.hypot(A[0, 0], A[1, 0])
            return [base[0] * z, z * base[1] + A[0, 2], z * base[2] + A[1, 2]] if 0.85 < z < 1.18 else None

        first, last = spec["frames"]
        with ThreadPoolExecutor(8) as pool:
            found = dict(zip(range(first, last + 1), pool.map(one, range(first, last + 1))))
        good = [f for f, v in found.items() if v]
        out = {}
        for f in found:
            out[f] = []
            for i in range(3):
                if f < good[0] or f > good[-1]:     # flash and blur-out: the zoom goes on
                    near = good[:40] if f < good[0] else good[-40:]
                    out[f].append(float(np.polyval(np.polyfit(near, [found[g][i] for g in near], 1), f)))
                else:
                    out[f].append(float(np.interp(f, good, [found[g][i] for g in good])))
        return out

    def backdrop(self, frame, hole):
        if self.ground == "gradient":       # one colour across each row, taken from the margins beside the logo
            left, right = np.median(frame[:, :28], 1), np.median(frame[:, -28:], 1)
            t = np.linspace(0, 1, W)[None, :, None]
            return left[:, None] * (1 - t) + right[:, None] * t
        return cv2.inpaint(np.ascontiguousarray(frame), hole, 5, cv2.INPAINT_TELEA).astype(np.float32)

    def draw(self, f, frame):
        s, tx, ty = self.path[f]
        M = [[s, 0, tx], [0, s, ty]]
        old, new = warp(self.old, M), warp(self.new, M)
        F = frame.astype(np.float32)
        hole = cv2.dilate((old[..., 3] > 12).astype(np.uint8) * 255, np.ones((7, 7), np.uint8))
        B = self.backdrop(frame, hole)
        sharp = over(old, B)

        # how much the movie washes the logo towards white, and how much it blurs it
        inside = old[..., 3] > 200

        def fit(sigma):
            r = cv2.GaussianBlur(sharp, (0, 0), sigma) if sigma else sharp
            usable = inside[..., None] & (255 - r > 70)
            ratio = np.where(usable, np.clip((F - r) / np.maximum(255 - r, 1), 0, 1), 0)
            num = cv2.GaussianBlur(ratio.sum(-1).astype(np.float32), (0, 0), 9)
            den = cv2.GaussianBlur(usable.sum(-1).astype(np.float32), (0, 0), 9)
            w = (num / np.maximum(den, 1e-3))[..., None]
            w = np.clip((w - 0.08) / 0.92, 0, 1)
            err = np.abs(r * (1 - w) + 255 * w - F)[inside].mean()
            return err, sigma, w

        # blur only when it explains the frame clearly better than a sharp logo does
        _, sigma, w = min((fit(x) for x in (0, 0.8, 1.5, 2.5, 3.5, 5, 7)), key=lambda t: t[0] * (1.0 if t[1] else 0.88))
        out = over(new, B)
        if sigma:
            out = cv2.GaussianBlur(out, (0, 0), sigma)
        out = out * (1 - w) + 255 * w
        m = warp(self.diff, M)
        if sigma:
            m = cv2.GaussianBlur(cv2.dilate(m, np.ones((2 * int(sigma) + 1,) * 2, np.uint8)), (0, 0), sigma)
        m = (np.clip(m / 255, 0, 1))[..., None]
        return np.clip(F * (1 - m) + out * m + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- the title's letters flying in

class Flight:
    """The frames in which the title's letters fly in over a blue gradient, drawn anew with English letters in the lettering
    of the `banners` logo, then the star and the flash of the original."""

    def __init__(self, frames, spec):
        import gfx_banners as banners
        self.spec = spec
        a, b = spec["columns"]       # the part of the clean frame without the emblem
        clean = np.array(frames[spec["clean"]][:, a:b]).astype(np.float32)
        self.ground = np.median(clean, 1)[:, None].repeat(W, 1)
        spark = np.clip(clean - self.ground[:, :b - a], 0, 255)
        spark = np.concatenate([spark, spark[:, ::-1]], 1)
        self.spark = np.tile(spark, (1, W // spark.shape[1] + 1, 1))[:, :W]
        s, tx, ty = spec["line"]
        self.sprites = []       # (premultiplied sprite at K times its final size, its final centre on screen)
        K = self.K = 4
        tex = lambda x, y: (s * x + tx, s * y + ty)
        order = 0
        for word, left, width, stops in spec["words"]:
            font = gfx.font(banners.ROUND, 29 * K)
            total = font.getlength(word)
            stops = np.array([gfx.rgba(c) for c in stops], float)
            x = 0
            for c in word:
                adv = font.getlength(c)
                at = (x + adv / 2) / total * (len(stops) - 1)
                i = min(int(at), len(stops) - 2)
                col = stops[i] + (stops[i + 1] - stops[i]) * (at - i)
                colour = "#%02x%02x%02x" % tuple(int(v) for v in col[:3])
                part = banners.seg(c, colour, [[0.7 * K, "#8ccaff"], [1.9 * K, "#ffffff"], [1.6 * K, "#00a6ff"]],
                                   font=banners.ROUND, size=29 * K, shadow=(1.2 * K, 1.8 * K, "#0850a4"))
                img, base, lx, ink = banners.art([part], None, 0.24)
                squeeze = width / (total / K)
                cx = left + (x + adv / 2) / K * squeeze + 0.24 * 10      # centre, texture coordinates
                cy = 85 - 10.5
                sprite = img.crop(img.getbbox())
                dx = (img.getbbox()[0] + sprite.width / 2 - (lx + ink / 2)) / K
                dy = (img.getbbox()[1] + sprite.height / 2 - (base - 10.5 * K)) / K
                sprite = sprite.resize((max(1, round(sprite.width * squeeze)), sprite.height), Image.LANCZOS)
                self.sprites.append((premultiplied(sprite), tex(cx + dx * squeeze, cy + dy), order))
                x += adv
                order += 1
        star = Image.open(ROOT / f"work/gfx_all/{LOGO_ID}.png").convert("RGBA").crop((140, 33, 200, 96))
        cut = Image.new("L", star.size)
        ImageDraw.Draw(cut).polygon([(x - 140, y - 33) for x, y in banners.STAR], fill=255)
        cut = cut.filter(ImageFilter.MaxFilter(5))
        rgb = np.asarray(star).astype(int)
        cut = np.asarray(cut).copy()
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        cut[(r > b + 15) | (g > b + 25) | (r > g + 50)] = 0      # wing and letters around it
        star.putalpha(Image.composite(star.getchannel("A"), Image.new("L", star.size), Image.fromarray(cut)))
        star = star.resize((star.width * K, star.height * K), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.6))
        self.star = (premultiplied(star), tex(170, 64.5))
        self.scale = s

    @staticmethod
    def place(out, sprite, centre_, scale, degrees):
        h, w = sprite.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), degrees, scale)
        M[:, 2] += np.array(centre_) * 2 - [w / 2, h / 2]
        layer = cv2.warpAffine(sprite, M, (W * 2, H * 2))
        layer = cv2.resize(layer, (W, H), interpolation=cv2.INTER_AREA)
        out[:] = layer[..., :3] + out * (1 - layer[..., 3:] / 255)

    def draw(self, f, frame):
        first, last = self.spec["frames"]
        out = np.clip(self.ground + np.roll(self.spark, (f - first) * 2, axis=1), 0, 255).astype(np.float32)
        unit = self.scale * 2 / self.K      # sprite pixels -> twice enlarged screen at final size
        land = self.spec["land"]
        flights = []
        for sprite, target, i in self.sprites:
            start = first + i * self.spec["gap"]
            t = (f - start) / land
            if t < 0:
                continue
            t = min(t, 1.0)
            rest = (1 - t) ** 2
            angle = math.radians(i * 137.5 + 40)
            at = (target[0] + rest * 290 * math.cos(angle) + 60 * rest * (1 - t) * math.sin(angle),
                  target[1] + rest * 190 * math.sin(angle))
            flights.append((rest, sprite, at, unit * (1 + 4.5 * rest), rest * (220 if i % 2 else -220)))
        for _, sprite, at, scale, turn in sorted(flights, key=lambda v: v[0]):    # the nearest (largest) on top
            self.place(out, sprite, at, scale, turn)
        # the star swoops from where the original's emblem was to its place between the words
        t = min(1.0, (f - first) / (self.spec["star_lands"] - first))
        e = 1 - (1 - t) ** 2
        p0, p1, p2 = np.array(self.spec["star_from"], float), np.array(self.spec["star_via"], float), np.array(self.star[1])
        at = (1 - e) ** 2 * p0 + 2 * e * (1 - e) * p1 + e * e * p2
        self.place(out, self.star[0], at, unit * (1 + 2.2 * (1 - e)), (1 - e) * 300)

        if f >= self.spec["flash"]:       # the original's white burst and pink comet pass over the line
            F = frame.astype(np.float32)
            floor = np.minimum(self.ground.min(-1) + 6, 251)     # the middle of the gradient is nearly white itself
            white = np.clip((F.min(-1) - floor) / (254 - floor), 0, 1)
            white = cv2.morphologyEx(white, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
            white = cv2.GaussianBlur(white, (0, 0), 2)[..., None]
            out = out * (1 - white) + F * white
            r, g, b = F[..., 0], F[..., 1], F[..., 2]
            pink = ((r > 190) & (b > 150) & (g < 190) & (r - g > 60)).astype(np.float32)
            pink = cv2.GaussianBlur(pink, (0, 0), 0.8)[..., None]
            out = out * (1 - pink) + F * pink
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- whole movie

def shots(frames):
    """[(first, last, maker of draw(f, frame))] of every stretch that changes."""
    d = data()
    out = []
    for card in d["cards"]:
        out.append((*card["frames"], lambda card=card: Card(frames, card)))
    c = d["copyright"]
    out.append((*c["frames"], lambda: Copyright(frames, c)))
    flight = d["flight"]
    out.append((*flight["frames"], lambda: Flight(frames, flight)))
    for logo in d["logos"]:
        out.append((*logo["frames"], lambda logo=logo: Logo(frames, logo)))
    return out


def render(frames, wanted):
    """(frame number, English frame) for the wanted frames that change, shot by shot. The caller may write each one back
    into `frames`: a shot reads no frame of another shot."""
    for first, last, make in shots(frames):
        todo = [f for f in wanted if first <= f <= last]
        if not todo:
            continue
        shot = make()
        with ThreadPoolExecutor(6) as pool:
            yield from zip(todo, pool.map(lambda f: shot.draw(f, np.array(frames[f])), todo))


def key(pmf):
    h = hashlib.sha1(pmf)
    parts = [DATA, Path(__file__), ROOT / "tools/gfx_banners.py", ROOT / "tools/pmf.py", ROOT / "tools/gfx.py",
             ROOT / f"gfx/out/{LOGO_ID}.png", ROOT / f"work/gfx_all/{LOGO_ID}.png", ROOT / "fonts/MPLUSRounded1c-Black.ttf",
             ROOT / "fonts/SairaSemiCondensed-Bold.ttf"]
    for p in parts:
        h.update(p.read_bytes() if p.exists() else b"-")
    return h.hexdigest()[:16]


def english(pmf: bytes) -> bytes:
    cached = CACHE / f"{key(pmf)}.pmf"
    if cached.exists():
        return cached.read_bytes()
    frames = PMF.decode(pmf).copy()         # 1.3 GB: keep only one
    changed = np.zeros(len(frames), bool)
    for f, img in render(frames, range(len(frames))):
        if not np.array_equal(img, frames[f]):
            frames[f], changed[f] = img, True
    out = PMF.rebuild(pmf, frames, changed)
    if bad := PMF.problems(pmf, out):
        raise ValueError("; ".join(bad))
    CACHE.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(out)
    return out


def sheet(path, first, last, step):
    frames = PMF.decode(SOURCE.read_bytes())
    wanted = list(range(first, min(last + 1, len(frames)), step))
    new = dict(render(frames, wanted))
    cols = min(4, len(wanted))
    rows = (len(wanted) + cols - 1) // cols
    out = Image.new("RGB", (cols * (W + 4), rows * (2 * H + 10)), (0, 0, 0))
    for i, f in enumerate(wanted):
        x, y = i % cols * (W + 4), i // cols * (2 * H + 10)
        out.paste(Image.fromarray(np.array(frames[f])), (x, y))
        out.paste(Image.fromarray(np.array(new.get(f, frames[f]))), (x, y + H + 2))
        d = ImageDraw.Draw(out)
        d.rectangle((x, y, x + 30, y + 10), fill=(0, 0, 0))
        d.text((x + 2, y), str(f), fill=(255, 255, 0))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def main(args):
    if len(args) == 2 and args[0] == "build":
        Path(args[1]).write_bytes(english(SOURCE.read_bytes()))
    elif len(args) == 5 and args[0] == "sheet":
        sheet(args[1], *map(int, args[2:]))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
