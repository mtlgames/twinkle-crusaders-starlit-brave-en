"""Tutorial screenshots: callouts and the words on the pictured battle screen (called by tools/gfx.py, erase `py`).

All panel positions are given on the 480x272 battle screen. The 304x184 shots show that screen at 280x159 from (8,8);
dimmed shots are the same picture at one third of the brightness."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx
import gfx_battle

S =280 / 480
DIM = 1 / 3

ROUND = "MPLUSRounded1c-Black.ttf"
ITAL = "Kanit-BoldItalic.ttf"
COND = "SairaCondensed-ExtraBold.ttf"
BODY = "Nunito-wght.ttf@900"

LV_EDGE = {"dark": "#d000b0", "fire": "#c81800", "aqua": "#1088d8", "thunder": "#d87000", "light": "#089818"}
BTN_EDGE = {"green": "#12960c", "lit": "#00a6c6", "grey": "#4c4c4c"}  # as group `battle` draws the buttons
ROW_EDGE = ["#d08000", "#0868b8", "#b00800", "#b00800"]
# the banners as group `battle` words them (gfx/battle.tsv, a4f35fad55e4)
ACTION = "Please select an action."
TARGET = "Please choose a target to attack."


# tags of the affinity ring on the 304x184 shots: word, left, top (7 px high), colour
TINY_TAGS = [("DARK", 267, 33, "c000a8"), ("FIRE", 251, 40, "e81010"), ("AQUA", 241, 50, "0878e8"),
             ("THUNDER", 258, 50, "e06000"), ("LIGHT", 247, 60, "089808")]
TINY = {"A": ".#. #.# ### #.# #.#", "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..",
        "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#", "I": "# # # # #", "K": "#.# #.# ##. #.# #.#",
        "L": "#.. #.. #.. #.. ###", "N": "##. #.# #.# #.# #.#", "Q": ".#. #.# #.# ##. .##", "R": "##. #.# ##. #.# #.#",
        "T": "### .#. .#. .#. .#.", "U": "#.# #.# #.# #.# ###"}


# ---- erasing ----

def hfill(im, box):
    """Each row of the box runs from the pixel left of it to the pixel right of it (panel, button and pill gradients)."""
    x, y, w, h = box
    a = np.asarray(im).astype(float).copy()
    left, right = a[y:y + h, x - 1], a[y:y + h, x + w]
    t = (np.arange(w) + 1) / (w + 1)
    a[y:y + h, x:x + w] = left[:, None] * (1 - t)[None, :, None] + right[:, None] * t[None, :, None]
    return Image.fromarray(a.round().astype(np.uint8), "RGBA")


def edge_fill(im, box, col):
    """Each row takes the panel colour at column col."""
    x, y, w, h = box
    a = np.asarray(im).copy()
    a[y:y + h, x:x + w] = a[y:y + h, col][:, None]
    return Image.fromarray(a, "RGBA")


def inpaint(im, box, mask=None):
    x, y, w, h = box
    a = np.asarray(im).copy()
    m = np.zeros(a.shape[:2], np.uint8)
    m[y:y + h, x:x + w] = 255 if mask is None else mask
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), m, 3, cv2.INPAINT_TELEA)
    return Image.fromarray(a, "RGBA")


def erase_callout(im, box):
    """Remove the white letters and their red (or, for effect range, pink) edge from a callout on a dimmed picture."""
    x, y, w, h = box
    c = np.asarray(im)[y:y + h, x:x + w, :3].astype(int)
    r, g = c[..., 0], c[..., 1]
    ink = ((r > 115) & (r - g > 55)) | (c.min(-1) > 110)
    return inpaint(im, box, cv2.dilate(ink.astype(np.uint8) * 255, np.ones((3, 3), np.uint8)))


# ---- lettering ----

def write(im, box, text, align="cm", dim=False, **style):
    style.setdefault("min", style["size"] - 2.5)
    style.setdefault("xmin", 0.55)
    layer = gfx.draw_text(Image.new("RGBA", im.size), box, text, style, align)
    if dim:
        a = np.asarray(layer).astype(float).copy()
        a[..., :3] *= DIM
        layer = Image.fromarray(a.round().astype(np.uint8), "RGBA")
    return Image.alpha_composite(im, layer)


class Screen:
    """One texture that pictures the battle screen; small = the 304x184 kind."""

    def __init__(self, im, orig, donor=None):
        self.im = im.copy()
        self.orig = orig
        self.donor = donor
        self.small = im.width == 304

    def restore(self, *boxes):
        """Put back what lies over the battle screen (highlight frames, callout arrows) after redrawing under it."""
        for x, y, w, h in boxes:
            self.im.paste(self.orig.crop((x, y, x + w, y + h)), (x, y))

    def box(self, x, y, w, h):
        if not self.small:
            return x, y, w, h
        x0, y0 = round(8 + x * S), round(8 + y * S)
        return x0, y0, round(8 + (x + w) * S) - x0, round(8 + (y + h) * S) - y0

    def name(self, text, dim, dy=0):
        b = self.box(356, 111 + dy, 84, 15)
        # only the white letters and their dark edge go: the panel's stars stay
        x, y, w, h = b
        white = np.asarray(self.im)[y:y + h, x:x + w, :3].min(-1) > (45 if dim else 120)
        self.im = inpaint(self.im, b, cv2.dilate(white.astype(np.uint8) * 255, np.ones((3, 3), np.uint8)))
        size, edge = (10, 0.7) if self.small else (15, 1.2)
        self.im = write(self.im, b, text, "rm", dim, font=ROUND, size=size, fill="#ffffff",
                        strokes=[[edge, "#a80018"]])

    def level(self, element, total, dim, x=322, dy=0):
        """The attack level label left of the two digits."""
        if not self.small:
            return self.label(element, total, dy)
        b =self.box(x, 136 + dy, 75, 17)
        self.im = edge_fill(self.im, b, self.box(x + 122 if x < 300 else 444, 136, 1, 1)[0])
        if self.small:
            text = "TOTAL LV" if total else "ATTACK LV"
            size, edge = 9, 1
        else:
            text = "TOTAL ATTACK LV" if total else "ATTACK LV"
            size, edge = 13, 1.4
        self.im = write(self.im, b, text, "rm", dim, font=ITAL, size=size, xmin=0.5, min=size - 3, fill="#ffffff",
                        strokes=[[edge, LV_EDGE[element]]])

    def kanji(self, x=340, dy=0):
        """The element kanji on the element icon; the English element name already stands beside it."""
        if not self.small:
            return  # level() replaces the whole label there
        self.im = inpaint(self.im, self.box(x, 121 + dy, 13, 14))

    def label(self, element, total, dy):
        """At full size the element icon, its name and ATTACK LV are one HUD sprite: put the English sprite of group
        `battle` (tools/gfx_battle.py) where the Japanese one stands, so both read the same."""
        sheet = Image.open(gfx.SRC / "f1e36cb7eb51.png").convert("RGBA")
        u, v = gfx_battle.CELLS[element.upper()]
        old = np.asarray(sheet.crop((u, v, u + gfx_battle.W, v + gfx_battle.H)))[..., 3]
        yy, xx = np.mgrid[0:gfx_battle.H, 0:gfx_battle.W]
        text = (old > 16) & ((xx - 17) ** 2 + (yy - 17) ** 2 > 16.3 ** 2)
        self.replace((319, 103 + dy), text, gfx_battle.element_label(sheet, element.upper()))
        if total:
            key = next(k for k, c in gfx_battle.TOTALS.items() if c == gfx_battle.RIMS[element.upper()])
            u, v = key
            old = np.asarray(sheet.crop((u, v, u + 32, v + 14)))[..., 3]
            self.replace((319, 137 + dy), old > 16, gfx_battle.total_cell(sheet, key))

    def replace(self, at, old, new):
        """Repair the panel under the `old` letters of a sprite standing at `at`, then lay the English sprite on top."""
        h, w = old.shape
        grown = cv2.dilate(old.astype(np.uint8) * 255, np.ones((3, 3), np.uint8))
        self.im = inpaint(self.im, (*at, w, h), grown)
        layer = Image.new("RGBA", self.im.size)
        layer.paste(new, at)
        self.im = Image.alpha_composite(self.im, layer)

    def button(self, cx, text, state, dim, half=15):
        b = self.box(cx - half, 166, 2 * half, 17)
        self.im = hfill(self.im, b)
        size, edge = (8.5, 0.6) if self.small else (13, 1.2)
        if self.small:
            b = (b[0] - 1, b[1], b[2] + 2, b[3])
        fill = {"green": "#f6ffd6", "lit": "#ffffff", "grey": "#eeeeee"}[state]
        self.im = write(self.im, b, text, "cm", dim, font=ITAL, size=size, min=size - 2.5, xmin=0.5,
                        fill=fill, strokes=[[edge, BTN_EDGE[state]]])

    def prompt(self, text, cy, dim, wide=False):
        x, w = (298, 170) if wide else (316, 132) if "target" in text else (320, 126)
        b = self.box(x, cy - 7, w, 14)
        self.im = hfill(self.im, b)
        size, edge = (8.5, 0.5) if self.small else (12, 1.3)
        self.im = write(self.im, b, text, "cm", dim, font="Nunito-wght.ttf@800", size=size, min=size - 2, xmin=0.6,
                        fill="#ffffff", strokes=[[edge, "#0a6cfc"]])

    def row(self, i, text, cy, dim):
        """A line of the attack target list; the level on its left stays."""
        # the box starts right of the level label
        b = self.box(357, cy - 6, 82, 13)
        self.im = hfill(self.im, b)
        size, edge = (8.5, 0.6) if self.small else (12, 1)
        self.im = write(self.im, b, text, "rm", dim, font=ITAL, size=size, min=size - 2.5, fill="#ffffff",
                        strokes=[[edge, ROW_EDGE[i]]])

    def ring(self, dy=0, dim=False):
        """The element affinity ring. On the small shots the words are 3x5 pixel capitals."""
        if self.small:
            for x, y, w, h in [(449, 43, 14, 14), (433, 53, 13, 13), (414, 71, 13, 13), (451, 70, 14, 14),
                               (419, 87, 15, 13)]:
                x0, y0, bw, bh = self.box(x, y + dy, w, h)
                c = np.asarray(self.im)[y0:y0 + bh, x0:x0 + bw, :3].astype(int)
                white = (c.min(-1) > (45 if dim else 120)).astype(np.uint8) * 255
                self.im = inpaint(self.im, (x0, y0, bw, bh), cv2.dilate(white, np.ones((2, 2), np.uint8)))
            a = np.asarray(self.im).copy()
            for word, x, y, fill in TINY_TAGS:
                y += round(dy * S)
                ink = np.array([[c == "#" for c in "0".join(TINY[ch].split()[r] for ch in word)] for r in range(5)])
                k = DIM if dim else 1
                a[y:y + 7, x:x + ink.shape[1] + 2, :3] = [round(v * k) for v in bytes.fromhex(fill)]
                a[y + 1:y + 6, x + 1:x + 1 + ink.shape[1], :3][ink] = round(255 * k)
            self.im = Image.fromarray(a, "RGBA")
            return
        # the tags of the HUD sheet as group `battle` draws them (tools/gfx_battle.py, hud); sheet -> screen
        tags = [("Fire", (44, 153, 64, 166), "#e81010", "#ff8a80"), ("Aqua", (22, 171, 47, 184), "#0878e8", "#70c8ff"),
                ("Thunder", (58, 170, 90, 183), "#f07000", "#ffc060"),
                ("Light", (31, 186, 56, 199), "#089808", "#70e070"), ("Dark", (60, 142, 83, 155), "#c000a8", "#ff70f0")]
        for word, (x0, y0, x1, y1), fill, rim in tags:
            x0, x1, y0, y1 = x0 + 389, x1 + 389, y0 - 99 + dy, y1 - 99 + dy
            ImageDraw.Draw(self.im).rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=3, fill=fill, outline=rim)
            self.im = write(self.im, (x0 + 1, y0 + 1, x1 - x0 - 2, y1 - y0 - 2), word, "cm", False, font=COND,
                            size=10, min=7, xmin=0.65, fill="#ffffff", strokes=[[0.6, fill]])

    def callout(self, box, text, align="lm", to=None, effect=False, keep=()):
        """box: the Japanese letters on the small shot; to: where the English goes (default the same place)."""
        x, y, w, h = box
        b = (x - 2, y - 2, w + 4, h + 4)
        if self.donor is None:
            self.im = erase_callout(self.im, b)
        else:
            # the same screen without a callout here: copy it under the letters
            a = np.asarray(self.im).astype(int)
            d = np.asarray(self.donor).astype(int)
            ink = (np.abs(a - d)[..., :3].max(-1) > 14).astype(np.uint8)
            ink = cv2.dilate(ink, np.ones((3, 3), np.uint8)) > 0
            inside = np.zeros(ink.shape, bool)
            inside[b[1]:b[1] + b[3], b[0]:b[0] + b[2]] = True
            out = np.where((ink & inside)[..., None], d, a)
            self.im = Image.fromarray(out.astype(np.uint8), "RGBA")
        self.restore(*keep)
        fill, edge = ("#f0103c", "#ffffff") if effect else ("#ffffff", "#e00010")
        self.im = write(self.im, to or (x - 2, y - 3, w + 4, h + 6), text, align, False, font=ROUND, size=13,
                        min=10, xmin=0.62, fill=fill, strokes=[[1.8, edge]])


# ---- the textures ----

def action_panel(s, who, element, dim=True, lit=None, unison_state="green"):
    """Name, attack level, the Attack / Charge / Unison buttons, the prompt and the ring. lit: the highlighted part."""
    s.name(who, dim)
    s.kanji()
    if lit != "level":
        s.level(element, False, dim)
    for cx, key, text in ((340, "attack", "Attack"), (381, "charge", "Charge"), (421, "unison", "Unison")):
        state = "lit" if lit == key else unison_state if key == "unison" else "green"
        # beside the lit Charge frame the Unison button is redrawn a little narrower, to leave the frame alone
        s.button(cx, text, state, dim and lit != key, half=12 if s.small and lit == "charge" and key == "unison" else 15)
    s.prompt(ACTION, 203, dim)
    s.ring(dim=dim and lit != "ring")


def single_target(s, who, dim):
    s.name("Synn", dim)
    s.kanji()
    s.level("dark", False, dim)
    s.row(0, who, 163, False)
    s.prompt(TARGET, 186, dim)
    s.ring(dim=dim)


def list_target(s, names, dim):
    s.name("Lolotte", dim, dy=-14)
    s.kanji(dy=-14)
    s.level("aqua", False, dim, dy=-14)
    for i, (text, cy) in enumerate(zip(names, (146, 165, 183, 201))):
        s.row(i, text, cy, False)
    s.prompt(TARGET, 221, dim)
    s.ring(dy=-15, dim=dim)


def unison(s, total_buttons, dim):
    s.name("Nanaka", dim)
    s.kanji()
    s.level("fire", True, dim)
    if total_buttons:
        s.button(356, "Attack", "green", dim, half=21)
        s.button(414, "Charge", "green", dim, half=21)
        s.prompt(ACTION, 203, dim)
    else:
        s.button(382, "Confirm", "lit", dim, half=23)
        s.prompt("Please select a Unison leader.", 204, dim, wide=True)
    s.ring(dim=dim)


def rumble(s):
    s.kanji(x=58)
    s.level("aqua", False, False, x=38)
    s.kanji()
    s.level("dark", True, False)
    s.button(382, "Confirm", "lit", False, half=23)
    s.prompt("Please select a Rumble leader.", 204, False, wide=True)
    s.ring()


def hp(s):
    s.callout((92, 20, 66, 13), "HP gauge", to=(90, 18, 90, 17))
    s.callout((152, 143, 66, 13), "HP gauge", to=(150, 141, 80, 17), keep=[(125, 156, 100, 3)])


def stun(s):
    s.callout((193, 24, 90, 12), "STUN gauge", to=(191, 22, 95, 17))
    s.callout((26, 140, 90, 12), "STUN gauge", to=(24, 138, 100, 17), keep=[(16, 153, 110, 3)])


def ex(s):
    s.callout((121, 24, 62, 12), "EX gauge", to=(119, 22, 80, 17))
    s.callout((131, 140, 62, 12), "EX gauge", to=(129, 138, 80, 17), keep=[(194, 146, 4, 10), (124, 153, 70, 3)])


def timeline(s):
    s.callout((33, 11, 78, 13), "Timeline", to=(31, 9, 90, 17), keep=[(16, 23, 120, 4)])


def symbols(s):
    s.callout((9, 63, 56, 12), "Symbol", "cm", to=(8, 60, 56, 17))
    s.callout((132, 73, 56, 12), "Symbol", to=(130, 70, 70, 17))
    s.callout((113, 102, 56, 12), "Symbol", to=(111, 99, 70, 17))


def act(s):
    s.callout((56, 82, 89, 12), "ACT point", to=(54, 79, 90, 17))


def element(s):
    action_panel(s, "Synn", "dark")
    s.restore((192, 66, 26, 14), (192, 79, 40, 12), (221, 65, 12, 14))
    s.im = inpaint(s.im, s.box(340, 121, 13, 14))
    s.callout((235, 66, 28, 12), "Element", to=(233, 63, 54, 17))


def attack(s):
    action_panel(s, "Synn", "dark", lit="attack", unison_state="grey")
    s.restore((201, 122, 14, 14))
    s.callout((217, 123, 27, 12), "Attack", to=(215, 121, 60, 17))


def target(s):
    # the lowercase shot names another enemy than the uppercase one
    single_target(s, s.enemy, True)
    s.restore((195, 114, 14, 14), (192, 95, 79, 4))  # the arrow, and the top of the highlight frame
    s.callout((211, 115, 56, 12), "Attack target", to=(208, 112, 80, 17))


def charge(s):
    action_panel(s, "Synn", "dark", lit="charge", unison_state="grey")
    s.restore((224, 122, 15, 14))
    s.callout((240, 123, 29, 12), "Charge", to=(238, 121, 50, 17))


def level(s):
    action_panel(s, "Synn", "dark", lit="level", unison_state="grey")
    # the label inside the highlight frame
    s.restore((192, 85, 46, 15), (237, 80, 33, 20))
    s.im = hfill(s.im, (196, 89, 41, 9))
    s.im = write(s.im, (196, 89, 41, 9), "ATTACK LV", "rm", False, font=ITAL, size=9, min=6, xmin=0.5,
                 fill="#ffffff", strokes=[[1, LV_EDGE["dark"]]])
    s.callout((204, 101, 70, 13), "Attack level", to=(202, 99, 86, 17))


def ria_charge(s):
    action_panel(s, "Ria", "light", lit="charge", unison_state="grey")
    s.restore((224, 122, 15, 14))
    s.callout((240, 123, 29, 12), "Charge", to=(238, 121, 50, 17))


def nanaka_unison(s):
    action_panel(s, "Nanaka", "fire", lit="unison")
    s.restore((226, 103, 10, 14))
    s.callout((168, 104, 56, 12), "Unison", "rm", to=(150, 101, 76, 17))


def unison_area(s):
    unison(s, False, True)
    s.callout((73, 82, 95, 12), "Unison Area", to=(71, 79, 100, 17))


def affinity(s):
    action_panel(s, "Ria", "light", lit="ring", unison_state="grey")
    s.callout((145, 42, 71, 13), "Element affinity", "rm", to=(108, 40, 110, 17))


def symbol_pair(s):
    s.callout((58, 94, 56, 13), "Symbol", to=(56, 92, 70, 17))


def rumble_shot(s):
    rumble(s)


def boundary(s):
    s.callout((177, 82, 67, 13), "Boundary area", "rm", to=(140, 80, 106, 17))


def lolotte_symbol(s):
    action_panel(s, "Lolotte", "aqua")
    s.callout((163, 73, 56, 12), "Symbol", to=(161, 70, 70, 17))


def lolotte_targets(s):
    list_target(s, ["Tinun", "Mochimochi", "Jangara", "Sally"], True)
    s.restore((192, 85, 79, 4))
    s.callout((210, 71, 57, 12), "Attack target", to=(208, 68, 80, 17))


def effect_rin(s):
    s.callout((180, 81, 48, 13), "Effect range", "cm", to=(172, 79, 82, 17), effect=True)


def effect_tig(s):
    s.callout((79, 81, 48, 13), "Effect range", "cm", to=(72, 79, 82, 17), effect=True)


# 480x272 captures: no callouts, nothing dimmed
def cap(who, element_, **kw):
    return lambda s: action_panel(s, who, element_, False, **kw)


def cap_single(s):
    single_target(s, "Grunt Demon", False)


def cap_unison(s):
    unison(s, True, False)


def cap_list(names):
    return lambda s: list_target(s, names, False)


SHOTS = {
    "02874ed1da68 1e4f10dc2e8e": hp,
    "89aa3c7b013f 5a9cab4c7a72": stun,
    "3b8655c41cee aec6f0b14d51 bc438b28afa1 00cd253083e0 894bd8ca67f9": ex,
    "4480647c145b f82f3e97ec9b": timeline,
    "9ca7ec4620dc b990753cb37c": symbols,
    "fda8482d7a73 e66332574c67 2e960f095fc2 a9a3c823ac9e": act,
    "75ffe5f1f363 0271dbdf0152": element,
    "88d484d2479e 8e2a6482f27d": attack,
    "5e258be38f1c 4b38bdf5ff07": target,
    "5af225b529a8 df3dbf2f15d2": charge,
    "65cf9a653558 5bf3da420a10": level,
    "8760a2aba0aa 58e03ed05048": ria_charge,
    "b53eb139a19f d911c0ec0bd4": nanaka_unison,
    "ad3b69e68f7f 147951afa3a0": unison_area,
    "7b5a50f9e5a7 4a7072c7f74c": affinity,
    "f71894068208 c23797a871fb": symbol_pair,
    "36cb9f8bebcf 8009949ba367": rumble_shot,
    "c7084b6b78b4": boundary,
    "c671e5f2825f": lolotte_symbol,
    "3d0a6a969075 fe077304de99": lolotte_targets,
    "929f177e9bfe": effect_rin,
    "54131a9cce56": effect_tig,
    "1c81ba4e3427": cap("Synn", "dark", unison_state="grey"),
    "bfa3ed77d913": cap("Synn", "dark", lit="attack", unison_state="grey"),
    "7ee110603b0c": cap("Synn", "dark", lit="charge", unison_state="grey"),
    "57f7a86a3d75": cap_single,
    "69f8609e560c": cap_unison,
    "4baf4eb495a4": cap("Misa", "thunder"),
    "674be7d49c4b": cap("Nanaka", "fire"),
    "7ffa87a69e4e 707c2fb7b86e": cap("Lolotte", "aqua"),
    "b697703e1781": cap_list(["Grunt Demon", "Grunt Demon", "Grunt Demon", "Sally-chan"]),
    "f68eeb8fb51e": cap_list(["Tinun", "Mochimochi", "Jangara", "Sally"]),
}


# shots of one and the same dimmed screen: the callout is erased with the pixels of a sibling that has none there
DONORS = {
    "02874ed1da68 1e4f10dc2e8e 89aa3c7b013f 5a9cab4c7a72 4480647c145b f82f3e97ec9b 3b8655c41cee": "9ca7ec4620dc",
    "fda8482d7a73 2e960f095fc2 9ca7ec4620dc b990753cb37c": "02874ed1da68",
}


def draw(key, im, orig):
    donor = next((d for ids, d in DONORS.items() if key in ids.split()), None)
    if donor:
        donor = Image.open(gfx.SRC / f"{donor}.png").convert("RGBA")
    for ids, shot in SHOTS.items():
        if key in ids.split():
            s = Screen(im, orig, donor)
            s.enemy = "Ramen" if key == "5e258be38f1c" else "Grunt Demon"
            shot(s)
            return s.im
    raise ValueError(f"no layout for {key}")
