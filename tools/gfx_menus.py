"""Drawing for gfx/menus.tsv: menus, option and save screens, data install pages, controls help, banners, result.

One function per kind of sheet; draw(id, image, original) is called by tools/gfx.py. SPILL collects text that left the
box it was meant for (sprite cell or line box)."""
import numpy as np
from PIL import Image

import gfx

ROUND = "MPLUSRounded1c-Black.ttf"
BODY = "Nunito-wght.ttf@800"
HEAVY = "Nunito-wght.ttf@900"
SLANT = "Kanit-BlackItalic.ttf"
SPILL = []


def style(font, size, fill, edge=(), **more):
    return dict({"font": font, "size": size, "min": size - 4, "xmin": 0.62, "fill": fill, "pad": 1,
                 "strokes": [list(e) for e in edge]}, **more)


def outlined(fill, size=13, font=ROUND, edge="#ffffff", width=1.5, **more):
    return style(font, size, fill, [(width, edge)], **more)


ORANGE = outlined("#fe651d", 12)


class Page:
    def __init__(self, key, im, orig):
        self.key, self.im, self.orig = key, im, orig

    def erase(self, rect, how="clear"):
        self.im = gfx.erase(self.im, rect, how, self.orig)

    def text(self, rect, text, st, align="cm", box=None, **more):
        before = np.asarray(self.im).astype(int)
        self.im = gfx.draw_text(self.im, rect, text, dict(st, **more), align)
        ys, xs = np.nonzero(np.abs(np.asarray(self.im).astype(int) - before).max(2) > 40)
        x, y, w, h = box or rect
        if len(xs) and (xs.min() < x or ys.min() < y or xs.max() >= x + w or ys.max() >= y + h):
            SPILL.append(f"{self.key}: {text!r} ink {xs.min()},{ys.min()}-{xs.max()},{ys.max()} box {x},{y},{w},{h}")

    def label(self, rect, text, st, align="cm", how="clear", box=None, **more):
        self.erase(rect, how)
        self.text(rect, text, st, align, box, **more)


# ---- unlock messages ----

def kaikin(p):
    names = ["Feena", "Chelsea", "Temari", "Rin", "Yui", "Dokuro-chan", "Taiga", "Shana", "Crys", "Ana",
             "Macaroon", "Azel"]
    st = style(ROUND, 12.5, ["#fe502e", "#fe7b42"], [(1.2, "#fffec8"), (1.3, "#fe4791")])
    for n, name in enumerate(names):
        cell = (0, 2 + 21 * n, 288, 18)
        p.label(cell, f"{name} is now available in Versus Mode", st, "rm", dy=-1.4 if name in ("Taiga", "Crys") else -0.8)


# ---- in-game menu ----

def main_menu(p):
    for dx, colour in ((0, "#d50062"), (166, "#fe00a3")):
        st = outlined(colour, 13)
        for cell, text in (((108, 0, 40, 17), "Save"), ((108, 16, 40, 17), "Load"), ((97, 32, 60, 17), "Options"),
                           ((183, 0, 54, 17), "Controls"), ((179, 16, 61, 17), "Status")):
            x, y, w, h = cell
            if dx and w == 40:
                w = 38 if y == 16 else 40
            p.label((x + dx, y, w, h), text, st, dy=-1.3 if "p" in text else 0)
    # widened cells, see gfx/sprites/menus.tsv
    p.erase((169, 33, 82, 15))
    p.text((162, 33, 94, 15), "Return to Title", outlined("#d50062", 12.5))
    p.erase((334, 32, 84, 17))
    p.text((327, 32, 96, 17), "Return to Title", outlined("#fe00a3", 12.5))
    p.label((0, 68, 111, 17), "Data Install", outlined("#d50062", 13))
    p.label((130, 69, 101, 17), "Data Install", outlined("#fe00a3", 13))
    p.label((435, 1, 37, 16), "Close", ORANGE)


# ---- option screen headers ----

def option_headers(p):
    st = outlined("#d50062", 13)
    for cell, text in (((112, 0, 85, 19), "Text Settings"), ((198, 0, 145, 20), "Sound Settings 2 / Voice"),
                       ((112, 22, 85, 19), "Battle Settings"), ((198, 22, 170, 20), "Sound Settings 1 / Volume")):
        p.label(cell, text, st, "lm")
    # moved to the free end of the bottom row, see gfx/sprites/menus.tsv
    p.erase((368, 22, 61, 20))
    p.label((272, 66, 100, 19), "Versus Settings", st, "lm")
    blue = outlined("#1e72f9", 12.5)
    p.label((0, 66, 107, 17), "Auto-Approve Friends", blue, "lm", dy=-1)
    p.label((107, 66, 160, 17), "Show Opponent's Character", blue, "lm", dy=-1)
    p.label((363, 1, 63, 16), "Reset Settings", ORANGE, size=11)
    p.erase((443, 1, 27, 17))
    p.text((445, 1, 25, 16), "Back", ORANGE, size=11.5)


def option_window(p):
    st = style(BODY, 12, "#ffffff", [(1, "#404040")])
    p.label((69, 83, 63, 18), "Reset Settings", st, size=11, xmin=0.55)
    p.label((150, 83, 27, 18), "Back", st)


# ---- yes/no, confirmations ----

def yes_no(p):
    for x, text, colour in ((0, "Yes", "#0777fd"), (56, "Yes", "#fe6deb"), (112, "No", "#0777fd"),
                            (168, "No", "#fe6deb")):
        st = style(ROUND, 17, colour, shadow=[1.2, 1.2, "#01feff"])
        p.label((x, 0, 56, 19), text, st, dy=-0.5)


def confirm(p):
    st = style(BODY, 11.5, "#0777fd")
    p.erase((0, 0, 224, 48))
    # row, box (widened cells: gfx/sprites/menus.tsv), text
    for box, text in (((42, 0, 77, 12), "Are you sure?"), ((0, 12, 216, 12), "All settings will be reset to default."),
                      ((12, 24, 200, 12), "Returning to the title screen."),
                      ((0, 37, 206, 11), "All BRAVE MODE scores will be reset.")):
        p.text((box[0], box[1], box[2], 10), text, st, box=(box[0], box[1], box[2], 12), dy=0.3)


# ---- option labels ----

BLUE = outlined("#2373f8", 12)


def option_labels(p):
    rows = ["Text Display Speed", "Autoplay Wait Time", "Keep Waiting After Voice Ends", "Normal Window Transparency",
            "Event Window Transparency", "Continue Autoplay After Choices", "Resume Skip After Unread Text",
            "Message Skip"]
    for n, text in enumerate(rows):
        p.label((1, 20 * n, 141, 17), text, BLUE, "lm", dy=-0.7)
    p.label((143, 0, 145, 16), "Volume", BLUE, "lm", pad=1)
    for y, text in ((37, "Character Voices"), (57, "Sound Effects"), (77, "System Voice"), (97, "Movies"),
                    (134, "BGM Volume During Voices")):
        p.label((143, y, 151, 17), text, BLUE, "lm", pad=2, dy=-0.7)
    p.label((297, 0, 127, 16), "Voice on Text Advance", BLUE, "lm", pad=1)
    p.label((297, 29, 127, 17), "Character Voice Playback", BLUE, "lm", pad=1)
    for y, text in ((101, "System Voice Type"), (120, "Difficulty"), (148, "Battle Voice Playback"),
                    (178, "Battle Speed Adjustment")):
        p.label((297, y, 119, 17), text, BLUE, "lm", pad=1)
    # number font: the seconds sign
    p.label((425, 65, 16, 16), "s", BLUE, size=13)
    # slider ends and units
    p.label((1, 161, 25, 17), "Slow", BLUE, size=11.5)
    p.label((191, 161, 40, 17), "Instant", BLUE, "lm", size=11.5, pad=1)
    p.label((1, 181, 25, 17), "Short", BLUE, size=11.5)
    p.erase((191, 181, 40, 17))
    p.text((191, 181, 28, 17), "Long", BLUE, "lm", size=11, xmin=0.6, pad=0)  # the seconds start 28 px in
    p.label((254, 181, 22, 16), "sec", BLUE, size=11.5)
    p.erase((216, 194, 64, 16))
    p.text((217, 196, 62, 13), "(per character)", BLUE, size=9.5, dy=-0.8)
    # section headings
    for rect, text in (((304, 200, 84, 19), "Text Settings"), ((392, 200, 84, 19), "Battle Settings"),
                       ((304, 224, 172, 19), "Sound Settings 1 / Volume"),
                       ((304, 248, 172, 19), "Sound Settings 2 / Voice")):
        p.label(rect, text, BLUE, "lm", size=13.5, dy=-1)
    p.label((304, 271, 100, 29), "Options", outlined("#2373f8", 21, width=2), "lm", pad=2, dy=-1.2)


# ---- option choice buttons ----

CHOICES = {
    101: {(0, 0): "On", (0, 16): "Off", (0, 32): "Read Text Only", (0, 48): "All Text"},
    81: {(122, 49): "Stop at Once", (122, 64): "Fade Out", (122, 80): "Stop at Next Line", (122, 97): "Don't Stop",
         (122, 240): "Auto-Approve", (0, 256): "Ask Every Time", (80, 256): "Don't Approve"},
    77: {(122, 112): "Synn", (122, 128): "Male Cast", (122, 144): "Female Cast", (122, 160): "Others"},
    60: {(1, 65): "Nanaka", (1, 81): "Lolotte", (1, 97): "Misa", (1, 113): "Ria", (1, 129): "Azel",
         (1, 161): "Shio", (1, 177): "Helena", (1, 193): "Packy", (1, 209): "Riesling", (1, 225): "Temari",
         (62, 225): "Crys", (123, 225): "Shana", (1, 240): "Rin"},
    # (61, 208) has no sprite record
    62: {(61, 64): "Taiga", (61, 80): "Feena", (61, 96): "Dokuro-chan", (61, 112): "Yui", (61, 128): "Macaroon",
         (0, 144): "Sally-chan", (61, 144): "Other Female", (61, 160): "Other Male", (61, 176): "Others",
         (61, 192): "Suzuno", (61, 208): "Others", (61, 240): "Saber",
         (122, 176): "Synn", (122, 192): "Ana", (122, 208): "Chelsea"},
}


def choice_buttons(p, shadow):
    st = style(HEAVY, 12, "#ffffff", shadow=[1, 1, shadow], xmin=0.66, min=9.5)
    heights = {(122, 49): 16, (122, 97): 16}
    for w, cells in CHOICES.items():
        for (x, y), text in cells.items():
            h = heights.get((x, y), 15 if w == 60 else 17 if w != 101 else 16)
            face = (x + 4, y + 2, w - 8, h - 4)
            p.erase(face, f"rowfill:{x + 4}")
            p.text((x + 3, y + 1, w - 6, h - 2), text, st, box=(x, y, w, h), dy=-0.7 if "y" in text else 0)


# ---- option tabs ----

TABS = ["Text Settings", "Sound Settings 1", "Sound Settings 2", "Battle Settings", "Versus Settings"]


def tabs_off(p):
    st = style(SLANT, 11.5, "#ffffff", [(1, "#8d8d8d")], xmin=0.66, min=9)
    for (x, w), text in zip(((13, 62), (81, 63), (149, 65), (219, 63), (288, 63)), TABS):
        p.label((x, 4, w, 15), text, st, how="fill:#ffffffb3", dy=-0.5)


def tabs_on(p):
    st = style(SLANT, 12, ["#3ecbff", "#52a8fd"], [(0.8, "#ceeeff")], xmin=0.66, min=9)
    for n, text in enumerate(TABS):
        p.label((12 + 89 * n, 4, 66, 16), text, st, how="fill:#ffffff", dy=-0.5)


# ---- save / load ----

PURPLE = style(ROUND, 12, "#ffffff", [(1.5, "#3d026b")], pad=1)


def save_messages(p):
    p.erase((0, 0, 352, 112))
    p.text((0, 0, 163, 19), "Data loaded!", PURPLE, size=15)
    p.text((0, 19, 163, 19), "Save complete!", PURPLE, size=15, dy=-1.8)
    for cell, text in (((0, 39, 122, 15), "Load this data."), ((0, 53, 113, 15), "Save in this slot."),
                       ((0, 68, 142, 15), "Overwrite this slot's data."), ((205, 85, 104, 14), "Delete this data.")):
        p.text(cell, text, PURPLE, size=11.5, dy=-0.5)
    for y, verb in ((1, "Loading..."), (29, "Saving..."), (57, "Deleting...")):
        p.text((168, y, 181, 12), verb, PURPLE, box=(168, y, 181, 25), size=11, dy=-0.5)
        p.text((168, y + 13, 181, 12), "Do not remove the Memory Stick\u2122.", PURPLE, box=(168, y, 181, 27),
               size=11, dy=-0.5)
    p.text((0, 84, 36, 19), "Yes", PURPLE, size=15)
    p.text((74, 84, 52, 19), "No", PURPLE, size=15)


def save_prompts(p):
    p.label((18, 47, 72, 17), "Delete Data", ORANGE)
    p.label((110, 47, 27, 17), "Back", ORANGE)


def save_times(p):
    st = style(HEAVY, 14, "#ffffff", [(1.3, "#030303")])
    for x, w, text in ((115, 30, "h"), (165, 20, "m"), (201, 17, "s")):
        p.label((x, 34, w, 17), text, st, "lm", dy=-1.5)


# ---- result menu ----

def result_menu(p):
    for y, colour in ((54, "#0071fd"), (73, "#fe6deb")):
        st = style(ROUND, 14, colour, shadow=[1.3, 1.3, "#01feff"])
        for x, w, text in ((0, 113, "Fight Again!!"), (113, 121, "Return to Map"), (234, 110, "Return to Title")):
            p.label((x, y, w, 19), text, st, how="fill:#ffffff", dy=-0.5)
    for x, w, text, colour in ((0, 34, "Yes", "#0071fd"), (34, 48, "No", "#0071fd"), (83, 34, "Yes", "#fe6deb"),
                               (117, 48, "No", "#fe6deb")):
        st = style(ROUND, 14, colour, shadow=[1.3, 1.3, "#01feff"])
        p.label((x, 93, w, 18), text, st, how="fill:#ffffff", dy=-0.5)


# ---- banners ----

def trophy(p):
    st = style(ROUND, 14, ["#fe412e", "#fe4590"], [(1.5, "#ffffff"), (0.8, "#fe97c1")], skew=0.12)
    p.label((0, 32, 176, 21), "You got a trophy!", st)


def ranking(p):
    # the text sits on a faintly dotted white ground: repair only the coloured letters and their outline
    import cv2
    out = np.asarray(p.im).copy()
    for block in (0, 99, 198):
        part = out[block + 40:block + 70, 58:307]
        rgb = part[..., :3].astype(int)
        mask = ((rgb.max(2) - rgb.min(2) > 22) & (part[..., 3] > 0)).astype(np.uint8) * 255
        mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
        colour = cv2.inpaint(part[..., :3].copy(), mask, 3, cv2.INPAINT_TELEA)
        alpha = cv2.inpaint(part[..., 3].copy(), mask, 3, cv2.INPAINT_TELEA)
        part[..., :3], part[..., 3] = colour, alpha
    p.im = Image.fromarray(out, "RGBA")
    for n, (place, fill, inner, outer) in enumerate((("1st", "#fea4ff", "#b42f78", "#feacd9"),
                                                      ("2nd", "#fefe88", "#01acff", "#72fdfd"),
                                                      ("3rd", "#fefe88", "#01acff", "#72fdfd"))):
        st = style(ROUND, 16, fill, [(1.7, inner), (1.5, outer)])
        p.text((55, 99 * n + 43, 256, 28), f"You placed {place} in the rankings!", st)


# ---- data install ----

PINK = outlined("#d60364", 12.5, width=1.6)


def banner(p, box, cut, text):
    """Title on the star-and-bar plate. The Japanese covers most of the big star and the bar, so both are drawn again;
    everything from column `cut` (the small star at the right end) is the original with the letter ends removed."""
    import cv2
    from PIL import ImageDraw
    x, y, w, h = box
    a = np.asarray(p.orig)[y:y + h, x:x + w].copy()
    r, g, b = (a[..., i].astype(int) for i in range(3))
    yellow = (r > 235) & (g > 215) & (b < 185) & (a[..., 3] > 200)
    bar_rows = np.nonzero(((r == 181) & (g == 20) & (b == 95))[:, cut - 6:cut].any(1))[0]
    top, bottom = int(bar_rows.min()), int(bar_rows.max())
    # letters that reach over the right star
    zone = np.zeros(yellow.shape, bool)
    zone[6:40, cut:cut + 12] = True
    letters = zone & ~yellow & (a[..., 3] > 0) & (b > 120)
    mask = cv2.dilate(letters.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & zone & ~yellow
    a[mask] = 0
    rows = np.zeros(mask.shape, bool)
    rows[top:bottom + 1] = True
    a[mask & rows] = (181, 20, 95, 255)
    # bar, then the big star over it, at 4x
    plate = Image.new("RGBA", (cut * 4, h * 4))
    d = ImageDraw.Draw(plate)
    d.rectangle((40, top * 4, cut * 4 - 1, (bottom + 1) * 4 - 1), fill=(181, 20, 95, 255))
    star = [(-4, 20), (6, 1), (16, 10.5), (33, 9), (26, 21), (30, 36.5), (14.5, 36), (1, 44.5), (-4, 36)]
    points = [(px * 4, py * 4) for px, py in star]
    d.polygon(points, fill=(255, 248, 139, 255))
    d.line(points + points[:1], fill=(232, 62, 128, 255), width=5, joint="curve")
    a[:, :cut] = np.asarray(plate.resize((cut, h), Image.LANCZOS))
    # the small star under the last letter, whole again
    small = Image.new("RGBA", (w * 4, h * 4))
    d = ImageDraw.Draw(small)
    star = [(1, -9), (3.5, -3), (10, -1), (5, 2.5), (5, 9), (0, 5.5), (-8, 9), (-5.5, 2), (-9, -3), (-2.5, -3.5)]
    points = [((cut + 9 + px) * 4, (31 + py) * 4) for px, py in star]
    d.polygon(points, fill=(255, 248, 139, 255))
    d.line(points + points[:1], fill=(232, 62, 128, 255), width=5, joint="curve")
    a = np.asarray(Image.alpha_composite(Image.fromarray(a, "RGBA"), small.resize((w, h), Image.LANCZOS)))
    whole = np.asarray(p.im).copy()
    whole[y:y + h, x:x + w] = a
    p.im = Image.fromarray(whole, "RGBA")
    st = style(ROUND, 18, ["#ffffff", "#f1ddfb"], [(1.3, "#9d08cc"), (1.4, "#ee006e")], xmin=0.6)
    p.text((x + 4, y + 8, cut - 4, 26), text, st, box=box)


def lines(p, cx, width, rows, st=PINK):
    """Centred lines at given tops, one line per 18 px row as in the original."""
    for y, text in rows:
        left = round(cx - width / 2)
        left = max(0, min(left, p.im.width - width))
        p.text((left, y, width, 17), text, st, box=(0, y - 1, p.im.width, 20), dy=-0.5)


def install_about(p):
    p.erase((0, 0, 384, 472))
    lines(p, 134, 262, [(2, "<About Data Install>")], outlined("#d60364", 17, width=1.8))
    lines(p, 135, 262, [(29, "With <<Data Install>>, part of the data is"), (47, "saved to your storage media as"),
                        (65, "<<Install Data>>. Loading from both it"), (83, "and the UMD\u00ae shortens"),
                        (101, "the load times.")])
    lines(p, 178, 260, [(119, "To save the install data,"), (137, "at least 321MB is required.")])
    lines(p, 177, 354, [(173, "* Storage media smaller than 512MB"), (191, "lacks the free space to save it."),
                        (209, "* To save system data and at least one save file,"),
                        (227, "another 608KB of free space is required.")])
    lines(p, 130, 258, [(245, "Do you want to save the install data?")])
    lines(p, 130, 258, [(309, "* Saving takes about 3 minutes."), (326, "* We recommend saving with a full"),
                        (345, "battery or with the AC adaptor."), (363, "Save your settings to the system data?")])
    lines(p, 133, 264, [(381, "While install data is loading, the"), (399, "Memory Stick\u2122 access indicator"),
                        (417, "will blink. During that time, please"), (434, "do not remove the Memory Stick\u2122."),
                        (453, "Saving the install data was canceled.")])


def install_needs(p):
    p.erase((0, 0, 352, 328))
    lines(p, 166, 296, [(1, "To use the Data Install feature, you need to"),
                        (19, "save both the system data and the install"),
                        (37, "data to the same storage media.")])
    lines(p, 166, 296, [(73, "* You can also copy the system data later to"),
                        (91, "the storage media holding the install data.")])
    lines(p, 154, 290, [(127, "To enable the Data Install feature,"),
                        (145, "you need to set <<Data Install>>"), (163, "in Options to <<ON>>.")])
    lines(p, 154, 300, [(199, "Data Install has been set to <<ON>>.")])
    lines(p, 69, 132, [(217, "Saving..."), (253, "Do not remove the"), (271, "Memory Stick\u2122.")])
    lines(p, 244, 208, [(217, "To save the install data,"), (235, "at least 321MB is required."),
                        (253, "Delete other data"), (271, "to free up space?")])
    lines(p, 114, 226, [(289, "Install data already exists."), (307, "Is it okay to overwrite it?")])


def install_header(p):
    banner(p, (0, 0, 174, 46), 146, "Data Install")
    p.label((0, 46, 157, 23), "Data Install", outlined("#d50062", 18, width=2))
    orange = outlined("#fe9e01", 12.5, width=1.6)
    p.erase((174, 0, 322, 56))
    for y, text in ((1, "- Caution -"), (19, "First, save the data to be installed from"),
                    (37, "<<Data Install>> on the title screen.")):
        p.text((174, y, 322, 17), text, orange, box=(174, 0, 322, 56), dy=-0.5)
    p.label((0, 72, 402, 18), "Loads from both the UMD\u00ae and storage media to shorten load times.",
            outlined("#d50062", 12.5), dy=-0.5)
    p.label((457, 55, 26, 17), "Back", ORANGE, size=11.5)


def install_buttons(p):
    st = style(HEAVY, 11.5, "#ffffff", shadow=[1, 1, "#8c1450"])
    for x, text in ((25, "Yes"), (130, "No"), (192, "Yes"), (254, "No")):
        p.erase((x, 28, 48, 11), f"rowfill:{x - 1}")
        p.text((x, 26, 48, 15), text, st)
    p.erase((325, 25, 30, 18))
    p.erase((415, 25, 30, 17))
    for x, w, text in ((327, 25, "Next"), (373, 25, "Cancel"), (415, 25, "Back")):  # no wider than the Japanese
        # "Cancel" has the least room between two button symbols: a condensed face keeps its height
        st = dict(ORANGE, size=11.5, xmin=0.6)
        if text == "Cancel":
            st.update(font="SairaCondensed-Bold.ttf", size=13, pad=0)
        p.label((x, 25, w, 17), text, st)


# ---- controls help ----

def controls(p):
    banner(p, (0, 0, 110, 47), 77, "Controls")
    st = style(HEAVY, 12, "#ffffff", xmin=0.66)

    def pill(x, y, w, symbol, word):
        face = (x + 4, y + 3, w - 8, 12)
        mark = None
        if symbol:
            a = np.asarray(p.orig)[face[1]:face[1] + 12, face[0]:face[0] + w - 8]
            cols = np.nonzero((a[..., 1] > 120).any(0))[0]
            end = cols[0]
            while end + 1 in cols and end - cols[0] < 9:  # a symbol is at most 10 px; it may touch the next letter
                end += 1
            mark = p.orig.crop((face[0] + int(cols[0]), face[1], face[0] + int(end) + 1, face[1] + 12))
        p.erase((x + 4, y + 2, w - 8, 14), "fill:#d50062")
        if not symbol:
            p.text(face, word, st, box=(x, y, w, 18))
            return
        width = mark.width + 3 + 38
        left = x + (w - width) // 2
        p.im.paste(mark, (left, face[1]))
        p.text((left + mark.width + 3, face[1], 38, 12), word, st, "lm", box=(x, y, w, 18))

    # the direction pill takes the width of the pills below it
    wide = p.orig.crop((17, 61, 118, 79))
    p.im.alpha_composite(wide, (17, 40))
    pill(127, 9, 71, None, "L Button")
    pill(277, 9, 71, None, "R Button")
    for y, symbol in ((16, True), (37, True), (58, True), (79, True)):
        pill(362, y, 71, symbol, "Button")
    pill(362, 101, 100, None, "START Button")
    pill(17, 40, 101, None, "Directional Buttons")
    pill(17, 61, 101, None, "Analog Stick")
    pill(17, 82, 101, None, "PS Button")
    pill(17, 103, 101, None, "SELECT Button")

    rows = [None, None, None, None, "L Button", "R Button", "Directional Buttons", "START Button", "SELECT Button",
            "PS Button"]
    ground = "#%02x%02x%02x" % p.orig.getpixel((60, 149))[:3]
    for i, word in enumerate(rows):
        y = 144 + 11 * i
        face = (60, y + 1, 122, 9)
        p.erase((60, y, 122, 11 if i == 9 else 10), f"fill:{ground}")  # the Japanese reaches a row past the letters
        if word is None:  # keep the button symbol, replace the word after it
            a = np.asarray(p.orig)[y + 1:y + 10, 60:182]
            cols = np.nonzero((a[..., 1] > 120).any(0))[0]
            end = cols[0]
            while end + 1 in cols:
                end += 1
            mark = p.orig.crop((60 + int(cols[0]), y + 1, 60 + int(end) + 1, y + 10))
            p.erase(face, f"fill:{ground}")
            left = 118 - (mark.width + 3 + 32) // 2
            p.im.paste(mark, (left, y + 1))
            p.text((left + mark.width + 3, y + 1, 32, 9), "Button", st, "lm", box=(54, y, 128, 11), size=10.5)
        else:
            p.erase(face, f"fill:{ground}")
            p.text(face, word, st, box=(54, y, 128, 11), size=10.5)
    p.label((235, 255, 40, 17), "Back", ORANGE)


def controls_table(p):
    head = style(HEAVY, 11.5, "#ffffff")
    for x, text in ((8, "Adventure Screen"), (184, "Battle Screen"), (360, "Menu Screen")):
        p.label((x, 0, 99, 13), text, head)
    st = style(BODY, 10.5, "#000000", xmin=0.7, min=9)
    columns = (
        (8, 169, ["Advance", "Show / Hide Text Window", "Replay Voice", "Auto Mode", "Show Backlog",
                  "Force Message Skip", "", "Show Menu Window", "Message Skip", "Quit Game Screen"]),
        (184, 169, ["Confirm", "Back / Cancel", "", "Hide Status", "Substitute for Left or Up",
                    "Substitute for Right or Down", "Choose Target / Attack Method", "Show Menu Window", "",
                    "Quit Game Screen"]),
        (360, 152, ["Confirm / Advance", "Back / Cancel", "", "", "Move Tab Left", "Move Tab Right", "",
                    "Show Menu Window", "", "Quit Game Screen"]))
    p.erase((8, 13, 504, 112))
    for x, w, words in columns:
        for i, text in enumerate(words):
            if text:
                p.text((x, 14 + 11 * i, w, 9), text, st, "lm", box=(x, 13 + 11 * i, w, 13))


# ---- title menu ----

# cell, English
TITLE = [((1, 1, 158, 15), "BRAVE MODE Score Reset"), ((161, 1, 81, 15), "KuruKuru Cards"),
         ((244, 1, 55, 15), "View Cards"), ((300, 1, 54, 15), "Continue"), ((355, 1, 45, 15), "New Game"),
         ((0, 16, 105, 15), "STARLIT BRAVE"), ((106, 16, 89, 15), "Quit Game"), ((195, 16, 72, 15), "Tutorial"),
         ((268, 16, 54, 15), "Versus Mode"), ((324, 16, 51, 15), "VS CPU"), ((1, 31, 90, 15), "Friend List"),
         ((92, 31, 89, 15), "BRAVE MODE"), ((182, 31, 74, 15), "VS PLAYER"), ((257, 31, 56, 15), "Edit Cards"),
         ((313, 31, 53, 15), "Options"), ((367, 31, 24, 15), "Back"), ((0, 46, 98, 15), "Data Install"),
         ((99, 47, 57, 14), "Create Cards"), ((158, 46, 55, 15), "Status")] + \
        [((1 + 48 * n, 61, 46, 15), f"Lobby {n + 1}") for n in range(5)]


def title_items(p, st, items):
    for cell, text in items:
        p.erase(cell)
    for cell, text in items:
        x, y, w, h = MOVED.get(text, cell)
        p.text((x + 1, y, w - 2, h), text, st, "rm", box=(x, y, w, h), dy=-1)  # 1 px left for the offset shadow


# items too long for their cell, drawn in the free lower right corner (gfx/sprites/menus.tsv moves and widens them)
MOVED = {"Versus Mode": (214, 46, 76, 15), "New Game": (292, 46, 62, 15), "Create Cards": (241, 61, 74, 15),
         "Back": (317, 61, 34, 15), "View Cards": (353, 61, 62, 15)}


def title_style(edge, shade):
    return style(SLANT, 12.5, "#ffffff", [(1, edge)], shadow=[-1, 1, shade], xmin=0.6, min=10)


def title_plain(p):
    st = style(SLANT, 12.5, "#ffffff", [(0.7, "#888888")], shadow=[-1, 1, "#7f7f7f"], xmin=0.6, min=10)
    title_items(p, st, [((0, 22, 158, 15), "BRAVE MODE Score Reset"), ((0, 38, 91, 15), "BRAVE MODE")])


# ---- result screen ----

def result(p):
    st = style(ROUND, 11.5, "#fffdf0", [(1.4, "#cd3c14")])
    p.erase((349, 84, 82, 15), "colfill:84")  # stops above the tab's rounded bottom row
    p.text((348, 85, 82, 15), "Perfect Wins", st)
    for rect, text in (((183, 122, 150, 16), "Total Frames (All Stages)"), ((183, 140, 150, 16), "Max Combo"),
                       ((183, 158, 150, 16), "Max Damage"), ((183, 176, 150, 16), "Total Damage (All Stages)"),
                       ((183, 195, 108, 16), "Characters Used")):
        p.label(rect, text, st, "lm", pad=1, dy=-0.5)
    p.label((183, 218, 170, 21), "Total Score (All Stages)", st, "lm", size=14, pad=1)
    # names as the glossary spells them
    chip = style("SairaSemiCondensed-Bold.ttf", 11.5, "#ffffff", [(0.6, "#b026c8")], glow=[2, "#b026c8", 1.6], pad=0)
    for rect, text in (((201, 30, 46, 15), "BYLAS"), ((375, 30, 44, 15), "ARDIN"), ((201, 55, 46, 15), "SOLTIA")):
        x, y, w, h = rect
        p.label(rect, text, chip, "lm", box=(x - 1, y - 1, w + 2, h + 2))


SHEETS = {
    "e63602599465": kaikin, "d68da32dc6ad": main_menu, "2a7b4a8427b4": option_headers, "ff066b1ba6de": yes_no,
    "691e8fe95b28": confirm, "449d82817cd1": option_labels, "6109416b0bac": option_window,
    "611ee669b675": lambda p: choice_buttons(p, "#1450c8"), "dfe4f5a12c78": lambda p: choice_buttons(p, "#0a80a8"),
    "58306241e828": tabs_off, "f39f962f513c": tabs_on, "c6d7218fff1f": save_messages, "64edac6e6452": save_prompts,
    "6ff5f64414df": save_times, "5fe7a9c32a1e": result_menu, "6970e5c9cebe": trophy, "c2c36f7bf7f7": ranking,
    "675a05886e7f": install_buttons, "2cd8a1324f07": install_about, "2aec8850c2ac": install_needs,
    "b97f911e4bea": install_header, "c9e699e6c39f": controls, "36284db46dbd": controls_table,
    "95c603dc1262": lambda p: title_items(p, title_style("#ea0889", "#15a9f5"), TITLE),
    "922d9f79136a": lambda p: title_items(p, title_style("#e8c410", "#13baec"), TITLE),
    "a1733926ba9c": title_plain, "424f8755fcac": result,
}


def draw(key, im, orig):
    page = Page(key, im.copy(), orig)
    SHEETS[key](page)
    return page.im
