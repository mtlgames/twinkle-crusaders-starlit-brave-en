"""gfx.py: redraw the Japanese textures in English from gfx/*.tsv, and encode them back to TIM2.

    python -X utf8 tools/gfx.py render GROUP [GROUP ..] [--ids a,b]   gfx/GROUP.tsv -> gfx/out/<id>.png
    python -X utf8 tools/gfx.py measure ID [x,y,w,h]                 ink rows and columns (rects of text) of a texture
    python -X utf8 tools/gfx.py check [GROUP ..]                     every row drawn, encodable; every survey id covered
    python -X utf8 tools/gfx.py compare GROUP OUT.png [--ids a,b] [--zoom 2]   original beside English

gfx/GROUP.tsv columns (tab separated, # comments, empty lines ignored):
  ids     texture id, or several joined by commas (the same edit in each)
  rect    x,y,w,h: cleared by `erase`, and the box the text is fitted into
  erase   none | clear (transparent) | fill:#RRGGBB[AA] | rowfill:X (each row takes the pixel at column X of the row,
          for buttons with a vertical gradient) | colfill:Y | inpaint[:T] (repair the background under the ink; the ink is
          every pixel that differs from the local median by more than T, default 60, grown by 2) | inpaintall (repair
          the whole rect) | copy:X,Y (take the rect's pixels from X,Y of the ORIGINAL image)
  style   a name in gfx/styles.json, or - to only erase
  align   l c r + t m b, e.g. lm
  text    English; \\n breaks a line
  opts    key=value pairs separated by spaces, overriding the style: size= xmin= fill= pad= dx= dy= rot= spacing= ...
          Values are JSON without spaces, e.g. strokes=[[2,"#ffffff"]]. A colour may be "@ink" (the original's commonest
          strong colour inside the rect) or "@x,y" (that pixel of the original)
Write - in a column that has no value (all 7 columns in every row: a trailing tab gets lost).
A row whose erase is `py` calls draw(id, image, original) in tools/gfx_GROUP.py and uses the image it returns.
A row whose style is `keep` marks a texture that needs no redraw; text gives the reason.

styles.json: font (file in fonts/, "@700" appended selects a variable weight), size (px, cap+descender em size), fill
(#hex, or a list for a vertical gradient), strokes [[width, #hex], ...] from the inside out, glow [radius, #hex,
strength], shadow [dx, dy, #hex], skew (0.2 = italic), xmin (narrowest horizontal squeeze, default 0.62), min
(smallest size tried after that, default size-2), spacing (extra line gap), tracking, upper (true = capitals).
Text that does not fit at xmin and min is an error: widen the rect or reword; never drop it silently."""
import argparse
import functools
import hashlib
import importlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import sprites
import tm2

GFX = ROOT / "gfx"
SRC = ROOT / "work/gfx_all"
OUT = GFX / "out"
SS = 4  # supersampling


def rgba(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in range(0, len(value), 2)) + ((255,) if len(value) == 6 else ())


@functools.lru_cache(maxsize=None)
def font(name, size):
    name, _, weight = name.partition("@")
    f = ImageFont.truetype(str(ROOT / "fonts" / name), size)
    if weight:
        f.set_variation_by_axes([int(weight)])
    return f


def mask_of(text, style, size):
    """Alpha mask of the bare letters at SS scale, all lines, trimmed left and right only."""
    f = font(style["font"], round(size * SS))
    track = style.get("tracking", 0) * SS
    lines = text.split("\n")

    def width(line):
        return f.getlength(line) + track * max(0, len(line) - 1)

    asc, desc = f.getmetrics()
    cap = -f.getbbox("H", anchor="ls")[1]
    gap = round((size * style.get("leading", 1.12) + style.get("spacing", 0)) * SS)
    pad = 2 * SS
    w = int(max(width(s) for s in lines)) + 2 * pad
    h = asc + desc + gap * (len(lines) - 1)
    m = Image.new("L", (max(1, w), h), 0)
    d = ImageDraw.Draw(m)
    for i, line in enumerate(lines):
        x = pad + {"l": 0, "c": (w - 2 * pad - width(line)) / 2, "r": w - 2 * pad - width(line)}[style["_align"][0]]
        y = asc + i * gap
        if track:
            for c in line:
                d.text((x, y), c, font=f, fill=255, anchor="ls")
                x += f.getlength(c) + track
        else:
            d.text((x, y), line, font=f, fill=255, anchor="ls")
    # the text body runs from the first line's cap top to the last baseline; descenders hang below it
    return m, asc - cap, asc + gap * (len(lines) - 1)


def dilate(mask, r):
    """Grow by r px (final scale) with a round brush."""
    r = r * SS
    n = int(np.ceil(r))
    out = mask
    a = np.asarray(mask).astype(np.uint8)
    import cv2
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))
    return Image.fromarray(cv2.dilate(a, k)) if n else out


def gradient(size, fill, top, bottom):
    w, h = size
    if isinstance(fill, str):
        return Image.new("RGBA", size, rgba(fill))
    stops = np.array([rgba(f) for f in fill], float)
    t = np.clip((np.arange(h) - top) / max(1, bottom - top), 0, 1) * (len(stops) - 1)
    i = np.minimum(t.astype(int), len(stops) - 2)
    rows = stops[i] + (stops[i + 1] - stops[i]) * (t - i)[:, None]
    return Image.fromarray(np.repeat(rows[:, None, :], w, 1).round().astype(np.uint8), "RGBA")


def lettering(text, style, box_w, box_h):
    """RGBA layer with the finished text at final scale, plus (body top, body bottom) and the margin around it."""
    if style.get("upper"):
        text = text.upper()
    edge = sum(w for w, _ in style.get("strokes", []))
    glow = style.get("glow")
    margin = int(np.ceil(edge + (glow[0] * 2 if glow else 0) + max(map(abs, style.get("shadow", [0, 0])[:2])))) + 1
    # the glow may spill out of the box; the strokes may not
    room_w, room_h = box_w - 2 * edge, box_h - 2 * edge
    size, low = style["size"], style.get("min", style["size"] - 2)
    while True:
        m, top, base = mask_of(text, style, size)
        skew = style.get("skew", 0)
        extra = skew * (base - top)
        need = (m.width - 4 * SS + extra) / SS
        xs = min(1.0, room_w / need) * 1.0
        tall = (base - top) / SS
        if xs >= style.get("xmin", 0.62) and tall <= room_h + 0.5:
            break
        size -= 0.5
        if size < low:
            raise ValueError(f"does not fit {box_w}x{box_h}: {text!r} (needs {need:.0f}x{tall:.0f} at {size + .5})")
    if skew:
        grow = int(np.ceil(skew * m.height))
        wide = Image.new("L", (m.width + grow, m.height))
        wide.paste(m, (0, 0))
        m = wide.transform(wide.size, Image.AFFINE, (1, skew, -skew * base, 0, 1, 0), Image.BICUBIC)
    if xs < 1:
        m = m.resize((max(1, round(m.width * xs)), m.height), Image.LANCZOS)
    pad = margin * SS
    pad_b = pad + (-(m.height + 2 * pad)) % SS
    pad_r = pad + (-(m.width + 2 * pad)) % SS
    full = Image.new("L", (m.width + pad + pad_r, m.height + pad + pad_b))
    full.paste(m, (pad, pad))
    layer = Image.new("RGBA", full.size)
    r, rings = 0, []
    for w, c in style.get("strokes", []):
        r += w
        rings.append((dilate(full, r), c))
    outer = rings[-1][0] if rings else full

    def lay(mask, colour):
        nonlocal layer
        img = colour if isinstance(colour, Image.Image) else Image.new("RGBA", full.size, rgba(colour))
        img = img.copy()
        img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
        layer = Image.alpha_composite(layer, img)

    if glow:
        radius, colour, strength = glow
        soft = outer.filter(ImageFilter.GaussianBlur(radius * SS / 1.5))
        lay(soft.point(lambda v: min(255, int(v * strength))), colour)
    if "shadow" in style:
        dx, dy, colour = style["shadow"]
        lay(ImageChops.offset(outer, round(dx * SS), round(dy * SS)), colour)
    for mask, colour in reversed(rings):
        lay(mask, colour)
    lay(full, gradient(full.size, style.get("fill", "#ffffff"), pad + top, pad + base))
    # box filter in premultiplied alpha
    a = np.asarray(layer).astype(float)
    a[..., :3] *= a[..., 3:] / 255
    a = a.reshape(a.shape[0] // SS, SS, a.shape[1] // SS, SS, 4).mean((1, 3))
    al = a[..., 3:]
    a[..., :3] = np.where(al > 0, a[..., :3] * 255 / np.maximum(al, 1e-6), 0)
    img = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")
    return img, (pad + top) / SS, (pad + base) / SS, margin + 2 * xs


def draw_text(im, rect, text, style, align):
    x, y, w, h = rect
    p = style.get("pad", 0)
    x, w = x + p, w - 2 * p
    style = dict(style, _align=align)
    img, top, base, margin = lettering(text, style, w, h)
    edge = sum(s for s, _ in style.get("strokes", []))
    left = {"l": x + edge - margin, "c": x + (w - img.width) / 2, "r": x + w - edge - img.width + margin}[align[0]]
    if align[0] == "c" and style.get("skew"):
        left += 0
    up = {"t": y + edge - top, "m": y + (h - (base - top)) / 2 - top, "b": y + h - edge - base}[align[1]]
    left, up = round(left + style.get("dx", 0)), round(up + style.get("dy", 0))
    if style.get("rot"):
        img = img.rotate(style["rot"], Image.BICUBIC, expand=True)
        left, up = round(x + (w - img.width) / 2 + style.get("dx", 0)), round(y + (h - img.height) / 2 + style.get("dy", 0))
    layer = Image.new("RGBA", im.size)
    layer.paste(img, (left, up))
    ink = np.asarray(img)[..., 3] > 40
    ys, xs = np.nonzero(ink)
    if len(xs) and not style.get("spill") and (left + xs.min() < 0 or up + ys.min() < 0 or left + xs.max() >= im.width
                                               or up + ys.max() >= im.height):
        raise ValueError(f"text leaves the image: {text!r}")
    return Image.alpha_composite(im, layer)


def erase(im, rect, how, orig):
    import cv2
    x, y, w, h = rect
    kind, _, arg = how.partition(":")
    a = np.asarray(im).copy()
    part = a[y:y + h, x:x + w]
    if kind == "none":
        return im
    if kind == "clear":
        part[:] = 0
    elif kind == "fill":
        part[:] = rgba(arg)
    elif kind == "rowfill":
        part[:] = a[y:y + h, int(arg)][:, None]
    elif kind == "colfill":
        part[:] = a[int(arg), x:x + w][None]
    elif kind == "copy":
        sx, sy = map(int, arg.split(","))
        part[:] = np.asarray(orig)[sy:sy + h, sx:sx + w]
    elif kind in ("inpaint", "inpaintall"):
        pad = 6
        x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(im.width, x + w + pad), min(im.height, y + h + pad)
        region = a[y0:y1, x0:x1, :3].copy()
        mask = np.zeros(region.shape[:2], np.uint8)
        inner = mask[y - y0:y - y0 + h, x - x0:x - x0 + w]
        if kind == "inpaintall":
            inner[:] = 255
        else:
            k = min(max(3, min(h, w) | 1), 41)
            med = np.stack([cv2.medianBlur(region[..., c].copy(), k) for c in range(3)], -1).astype(int)
            diff = np.abs(region.astype(int) - med).max(-1)[y - y0:y - y0 + h, x - x0:x - x0 + w]
            inner[:] = cv2.dilate((diff > int(arg or 60)).astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
        a[y0:y1, x0:x1, :3] = cv2.inpaint(region, mask, 4, cv2.INPAINT_TELEA)
    else:
        raise ValueError(f"unknown erase {how!r}")
    return Image.fromarray(a, "RGBA")


def styles():
    """gfx/styles.json plus each group's own gfx/styles/GROUP.json."""
    table = json.loads((GFX / "styles.json").read_text(encoding="utf-8"))
    for path in sorted((GFX / "styles").glob("*.json")):
        own = json.loads(path.read_text(encoding="utf-8"))
        if both := own.keys() & table.keys():
            raise ValueError(f"{path.name}: style names already used: {sorted(both)}")
        table.update(own)
    return table


def parse(group):
    out = []
    for n, line in enumerate((GFX / f"{group}.tsv").read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#") or line.startswith("ids\t"):
            continue
        cells = line.split("\t") + [""] * 7
        ids, rect, how, style, align, text, opts = cells[:3] + [cells[3]] + ["" if c == "-" else c for c in cells[4:7]]
        rect = "" if rect == "-" else rect
        out.append(dict(line=n, ids=ids.split(","), rect=tuple(map(int, rect.split(","))) if rect else None, erase=how,
                        style=style, align=align or "cm", text=text.replace("\\n", "\n"), opts=opts))
    return out


def style_for(row, table):
    if row["style"] not in table:
        raise ValueError(f"no style {row['style']!r}")
    s = dict(table[row["style"]])
    while "base" in s:
        parent = dict(table[s.pop("base")])
        s = {**parent, **s}
    for pair in row["opts"].split():
        k, _, v = pair.partition("=")
        try:
            s[k] = json.loads(v)
        except json.JSONDecodeError:
            s[k] = v
    return s


def ink(orig, rect):
    """The commonest strongly coloured, fairly opaque colour of the original inside rect (a glow or fill colour)."""
    x, y, w, h = rect
    a = np.asarray(orig)[y:y + h, x:x + w].reshape(-1, 4).astype(int)
    a = a[(a[:, 3] > 110) & (a[:, :3].max(1) - a[:, :3].min(1) > 90)]
    if not len(a):
        raise ValueError("@ink: no strong colour in the rect")
    keys, counts = np.unique(a[:, :3] // 24, axis=0, return_counts=True)
    near = (a[:, :3] // 24 == keys[counts.argmax()]).all(1)
    return "#" + "".join(f"{v:02x}" for v in np.median(a[near][:, :3], 0).astype(int))


def resolve(style, orig, rect):
    """'@ink' = ink(rect), '@x,y' = that pixel of the original."""
    def one(v):
        if isinstance(v, list):
            return [one(i) for i in v]
        if v == "@ink":
            return ink(orig, rect)
        if isinstance(v, str) and v.startswith("@") and "," in v:
            return "#" + "".join(f"{c:02x}" for c in orig.getpixel(tuple(map(int, v[1:].split(",")))))
        return v
    return {k: v if k == "font" else one(v) for k, v in style.items()}


def render(group, only=None):
    """{id: PIL image} for a group; ids marked keep are left out."""
    rows, table, done = parse(group), styles(), {}
    for row in rows:
        for key in row["ids"]:
            if only and key not in only or row["style"] == "keep":
                continue
            orig = Image.open(SRC / f"{key}.png").convert("RGBA")
            im = done.get(key, orig)
            try:
                if row["erase"] == "py":
                    done[key] = importlib.import_module(f"gfx_{group}").draw(key, im, orig)
                    continue
                if row["rect"]:
                    im = erase(im, row["rect"], row["erase"] or "none", orig)
                if row["style"] not in ("-", ""):
                    im = draw_text(im, row["rect"], row["text"], resolve(style_for(row, table), orig, row["rect"]),
                                   row["align"])
            except Exception as e:
                raise SystemExit(f"gfx/{group}.tsv:{row['line']} {key}: {type(e).__name__}: {e}")
            done[key] = im
    return done


def groups():
    return sorted(p.stem for p in GFX.glob("*.tsv"))


# ---- encoding ----

def order(kind, n):
    """Position in the file's palette of logical entry i (CSM1 swizzle for 256 colours)."""
    return [(i & ~0x18) | ((i & 8) << 1) | ((i & 16) >> 1) if kind == 5 else i for i in range(n)]


# the battle's target names are drawn with the palette of the buttons behind them (btl_btarget_base*.zip hold the same one)
SHARED_PALETTE = {"135282e9fe97"}


def encode(head, pix, pal, orig, new, fixed_palette=False):
    """New (pixels, palette) bytes of the same sizes. Untouched pixels keep their index and palette entry; entries that
    no untouched pixel uses are given to the new colours, unless fixed_palette: then the palette stays as it is."""
    kind, w, h = head["imgtype"], head["w"], head["h"]
    if kind not in (4, 5) or head["cluttype"] != 3:
        raise ValueError("unsupported TIM2 format")
    raw = np.frombuffer(pix, np.uint8)
    idx = (raw[:w * h] if kind == 5 else np.stack([raw & 15, raw >> 4], 1).reshape(-1)[:w * h]).copy()
    n = min(head["colors"], 256 if kind == 5 else 16)
    where = order(kind, n)
    table = np.frombuffer(pal, np.uint8).reshape(-1, 4)[where].copy()
    a, b = np.asarray(orig).reshape(-1, 4), np.asarray(new.convert("RGBA")).reshape(-1, 4).copy()
    b[b[:, 3] < 3] = 0
    same = (a == b).all(1) | ((a[:, 3] == 0) & (b[:, 3] == 0))
    kept = np.full(n, fixed_palette)
    kept[np.unique(idx[same])] = True
    todo = np.nonzero(~same)[0]
    if len(todo):
        colours, inverse, count = np.unique(b[todo], axis=0, return_inverse=True, return_counts=True)
        inverse = inverse.reshape(-1)
        spare = np.nonzero(~kept)[0]
        # weigh by alpha: compare premultiplied colour and alpha together
        def space(c):
            c = c.astype(float)
            return np.concatenate([c[:, :3] * c[:, 3:] / 255, c[:, 3:]], 1)
        target = space(colours)
        fixed = space(table[kept]) if kept.any() else np.zeros((0, 4))
        centres = fresh = None
        if len(spare):
            centres, fresh = kmeans(target, colours, count, fixed, len(spare))
            for slot, c in zip(spare, fresh):
                table[slot] = c
            for slot in spare[len(fresh):]:
                table[slot] = 0
        use = np.concatenate([np.nonzero(kept)[0], spare[:len(fresh)] if fresh is not None else []]).astype(int)
        near = nearest(target, space(table[use]))
        idx[todo] = use[near][inverse]
    out = np.zeros_like(np.frombuffer(pal, np.uint8)).reshape(-1, 4) + np.frombuffer(pal, np.uint8).reshape(-1, 4)
    out[where] = table
    if kind == 5:
        data = idx.astype(np.uint8).tobytes()
    else:
        full = np.append(idx, 0) if len(idx) % 2 else idx
        data = (full[0::2] | full[1::2] << 4).astype(np.uint8).tobytes()
    return data + pix[len(data):], out.astype(np.uint8).tobytes()


def nearest(points, centres, chunk=4096):
    out = np.empty(len(points), int)
    for i in range(0, len(points), chunk):
        d = ((points[i:i + chunk, None] - centres[None]) ** 2).sum(-1)
        out[i:i + chunk] = d.argmin(1)
    return out


def kmeans(points, colours, count, fixed, k):
    """Up to k RGBA colours that, with the fixed ones, cover the points: farthest-first seeds, then a few Lloyd steps."""
    weight = np.sqrt(count)
    dist = ((points[:, None] - fixed[None]) ** 2).sum(-1).min(1) if len(fixed) and len(points) * len(fixed) < 6e7 \
        else np.full(len(points), 1e12)
    if len(fixed) and len(points) * len(fixed) >= 6e7:
        dist = ((points - fixed[nearest(points, fixed)]) ** 2).sum(1)
    seeds = []
    for _ in range(min(k, len(points))):
        i = int((dist * weight).argmax())
        if dist[i] <= 0:
            break
        seeds.append(i)
        dist = np.minimum(dist, ((points - points[i]) ** 2).sum(1))
    if not seeds:
        return points[:0], colours[:0]
    centres = points[seeds].copy()
    for _ in range(6):
        near = nearest(points, np.concatenate([fixed, centres])) - len(fixed)
        for j in range(len(centres)):
            mine = near == j
            if mine.any():
                centres[j] = np.average(points[mine], axis=0, weights=count[mine])
    al = centres[:, 3:]
    rgb = np.where(al > 0, centres[:, :3] * 255 / np.maximum(al, 1e-6), 0)
    return centres, np.concatenate([rgb, al], 1).round().clip(0, 255).astype(np.uint8)


def replace(data, images, writes=None):
    """TIM2 file bytes with every picture whose key is in images re-encoded; the size never changes.
    writes: a list that gets (offset, old, new, key) of each picture written, for writelog."""
    out = bytearray(data)
    hit = []
    for head, pix, pal in tm2.pictures(data):
        key = hashlib.md5(pix + pal + str((head["w"], head["h"])).encode()).hexdigest()[:12]
        if key in images:
            new_pix, new_pal = encode(head, pix, pal, tm2.decode(head, pix, pal), images[key],
                                      key in SHARED_PALETTE)
            if (len(new_pix), len(new_pal)) != (len(pix), len(pal)):
                raise ValueError("encoded size changed")
            at = head["off"] + head["hdr"]
            out[at:at + len(pix)] = new_pix
            out[at + len(pix):at + len(pix) + len(pal)] = new_pal
            hit.append(key)
            if writes is not None:
                writes.append((at, data[at:at + len(pix) + len(pal)], new_pix + new_pal, key))
    return bytes(out), hit


# ---- commands ----

def measure(key, rect, white=False):
    """Text rows and, in each, the runs of ink (gaps over 8 px split them)."""
    im = Image.open(SRC / f"{key}.png").convert("RGBA")
    x0, y0, w, h = rect or (0, 0, *im.size)
    a = np.asarray(im)[y0:y0 + h, x0:x0 + w]
    ink = a[..., 3] > 24
    if white:
        ink = (a[..., 3] > 200) & (a[..., :3].min(-1) > 200)
    if ink.mean() > 0.9:
        print("mostly opaque: rects by eye (crop and zoom)")

    def runs(flags, gap):
        out = []
        for i in np.nonzero(flags)[0]:
            if out and i - out[-1][1] <= gap:
                out[-1][1] = int(i)
            else:
                out.append([int(i), int(i)])
        return out

    print(f"{key} {im.width}x{im.height}")
    for top, bottom in runs(ink.any(1), 1):
        parts = [f"{x0 + l},{y0 + top},{r - l + 1},{bottom - top + 1}" for l, r in runs(ink[top:bottom + 1].any(0), 8)]
        print("  row", y0 + top, y0 + bottom, " ".join(parts))


def compare(group, out, only, zoom):
    done = render(group, only)
    mat = Image.new("RGBA", (1, 1), (70, 90, 80, 255))
    cells = []
    for key, im in done.items():
        a = Image.open(SRC / f"{key}.png").convert("RGBA")
        w = a.width * 2 + 8 if a.width < 320 else a.width
        h = a.height if a.width < 320 else a.height * 2 + 6
        cell = mat.resize((w, h))
        cell.alpha_composite(a, (0, 0))
        cell.alpha_composite(im, (a.width + 8, 0) if a.width < 320 else (0, a.height + 6))
        cells.append((key, cell.resize((w * zoom, h * zoom), Image.NEAREST)))
    width = max(1500, max(c.width for _, c in cells))
    x = y = tall = 0
    place = []
    for key, c in cells:
        if x and x + c.width > width:
            x, y, tall = 0, y + tall + 16, 0
        place.append((key, c, x, y))
        x, tall = x + c.width + 10, max(tall, c.height)
    page = Image.new("RGB", (width, y + tall + 16), (30, 30, 30))
    d = ImageDraw.Draw(page)
    for key, c, x, y in place:
        d.text((x, y + 1), key, fill=(255, 255, 0))
        page.paste(c.convert("RGB"), (x, y + 13))
    page.save(out)
    print(out, page.size)


def check(names):
    """Every survey row is redrawn or marked keep, and each image survives encoding with little error."""
    survey = {line.split("\t")[2] for line in (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()[1:]}
    seen, bad = set(), []
    for group in names or groups():
        for row in parse(group):
            for key in row["ids"]:
                seen.add(key)
                if row["style"] == "keep" and not row["text"].strip():
                    bad.append(f"{group}: {key} kept without a reason")
                if JAPANESE(row["text"]) and row["style"] != "keep":
                    bad.append(f"{group}:{row['line']}: Japanese in the text")
        for key, im in render(group).items():
            orig = Image.open(SRC / f"{key}.png").convert("RGBA")
            if im.size != orig.size:
                bad.append(f"{group}: {key} changed size")
                continue
            bad += [f"{group}: {p}" for p in sprites.problems(key, im, orig, [
                r["rect"] for r in parse(group) if key in r["ids"] and r["rect"] and r["style"] not in ("-", "", "keep")])]
    if not names:
        bad += [f"no redraw for survey row {k}" for k in sorted(survey - seen)]
        bad += [f"{k} is not in docs/re/graphics.tsv" for k in sorted(seen - survey)]
    print(f"{len(seen)} textures in {len(names or groups())} groups, {len(bad)} problems")
    print("\n".join(bad[:60]))
    return 1 if bad else 0


def JAPANESE(text):
    return any("぀" <= c <= "ヿ" or "一" <= c <= "鿿" for c in text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["render", "measure", "check", "compare"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--ids", default="")
    ap.add_argument("--zoom", type=int, default=2)
    ap.add_argument("--white", action="store_true", help="measure: only the white letter bodies, not outline or glow")
    a = ap.parse_args()
    only = set(a.ids.split(",")) if a.ids else None
    if a.cmd == "measure":
        return measure(a.args[0], tuple(map(int, a.args[1].split(","))) if len(a.args) > 1 else None, a.white)
    if a.cmd == "check":
        return check(a.args)
    if a.cmd == "compare":
        return compare(a.args[0], a.args[1], only, a.zoom)
    OUT.mkdir(parents=True, exist_ok=True)
    for group in a.args or groups():
        done = render(group, only)
        for key, im in done.items():
            im.save(OUT / f"{key}.png")
        print(group, len(done), "images")


if __name__ == "__main__":
    sys.exit(main())
