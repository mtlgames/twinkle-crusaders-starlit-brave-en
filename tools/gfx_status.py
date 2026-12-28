"""gfx_status.py: the English of graphics group `status` (rows with erase `py` in gfx/status.tsv).

    python -X utf8 tools/gfx_status.py          write gfx/sprites/status.tsv (the cells this file draws into)

Every text is drawn into a crop of its own cell, so it cannot leave the cell; gfx.draw_text raises if it does not fit."""
import functools
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import gfx
import sprites

ROOT = Path(__file__).resolve().parents[1]

ROUND = "MPLUSRounded1c-Black.ttf"
COND = "SairaCondensed-ExtraBold.ttf"
SEMI = "SairaSemiCondensed-Bold.ttf"
SLANT = "Kanit-BoldItalic.ttf"


def st(font, size, mn, fill="#ffffff", strokes=None, xmin=0.62, **more):
    s = dict(font=font, size=size, min=mn, fill=fill, xmin=xmin, **more)
    if strokes:
        s["strokes"] = strokes
    return s


def put(im, box, text, style, align="cm"):
    """The finished ink (outline, shadow, descenders) lies inside the box; the letter body sits where the alignment
    puts it unless that would push a descender or a shadow out."""
    x, y, w, h = box
    size, low = style["size"], style.get("min", style["size"] - 2)
    extra = max(map(abs, style.get("shadow", [0, 0])[:2]))
    while True:
        try:
            img, top, base, _ = gfx.lettering(text, dict(style, _align=align, size=size, min=size), w - int(extra), h)
        except ValueError as e:
            fail = str(e)
        else:
            x0, y0, x1, y1 = img.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
            if x1 - x0 <= w and y1 - y0 <= h:
                break
            fail = f"ink {x1 - x0}x{y1 - y0}"
        size -= 0.5
        if size < low:
            raise ValueError(f"{text!r} does not fit {box}: {fail}")
    left = {"l": -x0, "c": (w - (x1 - x0)) // 2 - x0, "r": w - x1}[align[0]]
    up = round({"t": -y0, "m": (h - (base - top)) / 2 - top, "b": h - y1}[align[1]])
    up = min(max(up, -y0), h - y1)
    layer = Image.new("RGBA", (w, h))
    layer.paste(img, (left, up))
    part = Image.alpha_composite(im.crop((x, y, x + w, y + h)), layer)
    im.paste(part, (x, y))


def clear(im, box):
    x, y, w, h = box
    im.paste((0, 0, 0, 0), (x, y, x + w, y + h))


def width(text, style):
    return gfx.font(style["font"], round(style["size"] * gfx.SS)).getlength(text) / gfx.SS


# ---- character description paragraphs (cells 480x68 every 64 rows) ----

DESC = {
    "72fa6ee93bb0": [
        "Average in Power, Speed and Charge Speed alike. He can adapt to any situation. His EX Attack lets him borrow the strength of the friends he has made. He carries the Demon Lord's blood, and there is no telling what he can do once that power awakens.",
        "Top class in Power, Speed and Charge Speed alike. He can adapt to any situation. His EX Attack lets him borrow the strength of the friends he has made. Now that the Demon Lord's power has awakened, no one can stop him.",
        "High Power, with average Speed and Charge Speed. As Synn's childhood friend, she makes a perfect match with him. A capable damage dealer, but she has no means of defense. Her attack style follows her get-them-before-they-get-you nature to the letter.",
        "Awakening as a demon has raised all of her stats. As Synn's childhood friend, she makes a perfect match with him. A capable damage dealer, but she has no means of defense. Her attack style follows her get-them-before-they-get-you nature to the letter.",
        "Her Speed is fickle, sometimes fast and sometimes slow, so keeping in step with her is quite hard. A specialist healer, she is indispensable in a war of attrition. Against enemies with high Power in particular, her abilities are tremendous.",
        "Weak Power, but in exchange she has the fastest Speed, attacks often and excels at stopping the opponent's actions. However, Charging takes her a long time, so timing a powered-up attack is very hard. Master her powered-up EX Attack and you gain a big advantage.",
        "Her Speed is slow, but her Charge Speed is on the high side. Her basic stats are standard, but she has a special skill that drains the EX gauge and blows foes away. What's more, her Charged EX Attack can even absorb the opponent's EX gauge.",
    ],
    "c4327ccce10e": [
        "A high-ranking angel who received the revelation of the Re-Create. The power that once led the world to ruin remains intact even after the Re-Create has passed. Her special skills put up a Barrier that nullifies attacks and evaporate the EX gauge.",
        "High firepower, with Charge Speed and Speed on the high side too. Her one flaw is that she cannot take a hit. Her EX Attacks can blow the opponent far away or raise her allies' stats, so she is also very able in a support role.",
        "Most of her stats are set on the high side, leaving no openings. As a trait, she has an ironclad defense that ordinary magic attacks cannot get through. However, she lacks a finishing blow, and her cost is on the high side.",
        "Sally-chan moves fast. Everything else is standard. However, one of her EX Attacks is a self-destruct, so risk comes with her. Her cost is low for her abilities, making her just the little bonus that fills the gaps in your forces.",
        "A body as heavy as it looks. Half-hearted attacks will not blow him away. He also sucks out the opponent's HP and turns it into his own nourishment. Truly, all hail the glutton.",
        "Pasta moves fast and acts often. But she has no decisive move, so she corners you with combo attacks, meow! Today, too, she fights hard for her beloved Master Bylas, nya.",
        "His arm strength is second to none, and his weight makes up for his slow Speed. His EX Attack raises a great roar with the power to stun multiple symbols. Still, the sad part is that he'd be fairly handsome if he just kept quiet.",
    ],
    "c03a054de6e6": [
        "Her stats are high across the board, with no weak points to speak of. As a trait, she can halve ordinary magic attacks. Her cost is high, but she can use a variety of EX Attacks.",
        "A breakthrough type that mainly stresses firepower. His versatility with normal attacks is second to none, and his EX Attack that stuns in one blow is a real threat. But he has no ability at all to support the party. A so-called lone wolf.",
        "The strongest and most vicious stats. He is very heavy and completely ignores knockback from normal attacks. His EX Attacks include a brutal move that can turn a desperate fight around. But his cost is the highest, forcing fewer symbols or weaker forces.",
        "Unlike ordinary Grunt Demons, a special grunt with the Dark attack and guard elements. In exchange, his cost is a little higher than a Grunt Demon's. Even in this form, he is a devoted familiar who returns to his old shape and flies off when the Demon Lord calls.",
        "Your typical, so-called Grunt Demon. His selling points are standard stats and a low cost. But he can't use EX either, so you're best off counting him as one more head.",
        "A Grunt Demon specialized in Speed. In exchange, his Power is low. His selling points are his many attacks and low cost. However, he can't use EX, so he's a bit unreliable for keeping a RUSH going.",
        "A Grunt Demon with Power and weight. However, none of the increases amounts to more than a token. He can't use EX, but his cost is low, so he might be usable as a wall.",
    ],
    "a031ceb282da": [
        "Your typical Grunt Demon, only now more catlike. Not that he has grown any stronger, but his cost is as low as ever. Please take whichever one you like better.",
        "The Speed-type Grunt Demon has become like a cat. His Power is as low as ever, but he specializes in Speed even more than the Grunt Demon. As for everything else, well, it's worse than that.",
        "The Power-type Grunt Demon now has an even fluffier build. Not that much has changed, though. He has his uses, such as putting together an all-cat party.",
        "A super-mobile princess with high Power and fast Speed. However, she has the flaw of being fragile and easily blown away. Her EX Attacks unleash high-powered combos and can also stall the rise of the EX gauge. A very technical character.",
        "Fuse a certain science with magic, and something amazing happens. Her defense is a worry, but her varied EX Attacks and fast Charge Speed are the very best. Electrical Camouflage in particular is a stunning move that makes her invisible.",
        "Very stable stats with no weak points, a truly heroic character. For some reason, the snacks that raise her own stats can't be eaten unless the EX gauge is filled. The spirit Suzuno stays by her side, but strictly as a battle advisor.",
        "A magical girl who wields a wide variety of EX Attacks. With the power of the Engraved Spirit Saber, she can also control the Light and Dark elements. Her tactical range is wide, but her critical rate and weight are on the low side.",
    ],
    "6de377b80d31": [
        "She has both attack and defense worthy of the name of temple knight. With her EX Attack she can use herself as a shield to protect her party members. Still, her slow Charge Speed and long wait time are part of her charm.",
        "Despite her standard stats, her EX Attacks are quite quirky. She also has an aggressive side, with delayed attacks that confuse the opponent and crystal balls thrown at them. As for the all-important fortune-telling, she says she is still in training.",
        "She has no Power at all, but Frusciante protects her from attacks, so she takes little damage and is hard to knock out of bounds. Her EX Attack boosts the party's Power for a moment. But an ally to cheer on is always needed: Ana can't fight alone.",
        "A perfectly ordinary human girl, yet with vicious Power and tough defense. Her EX Attacks give off shock waves around her, her aura crackling. She has plenty of guts for her small size, and her trait is that she is hard to blow away.",
        "All-around skilled at offense and defense; her only weak point is a painfully slow Charge Speed. But her energy for action more than makes up for it, and she toys with opponents in style. Her EX Attack is a special move whose might varies with the EX gauge.",
        "Her EX Attack is the humble Wood Glue, but her stats as a whole are on the high side. Thanks to the deadly weapon Excalibolg, her Power is especially high. The one flaw: her very fickle nature makes her attack element unstable.",
    ],
}


def wrap(text, style, room):
    lines = [""]
    for word in text.split():
        both = (lines[-1] + " " + word).strip()
        if width(both, style) <= room or not lines[-1]:
            lines[-1] = both
        else:
            lines.append(word)
    return lines


def draw_desc(key, orig):
    im = Image.new("RGBA", orig.size)
    for i, text in enumerate(DESC[key]):
        size, y = 12.5, i * 64
        while True:
            style = st(SEMI, size, size, strokes=[[1.1, "#b400e0"]], xmin=0.9, shadow=[1, 1, "#3e004b"], spacing=1)
            lines = wrap(text, style, 456)
            top = 6 if len(lines) < 4 else 4        # rows 0-3 also belong to the cell above, which is 68 high
            try:
                if len(lines) <= 4:
                    put(im, (14, y + top, 466, min(64, orig.size[1] - y) - top), "\n".join(lines), style, "lt")
                    break
            except ValueError:      # four lines, but too tall
                pass
            size -= 0.5
            if size < 10.5:
                raise ValueError(f"paragraph too long: {text[:40]}")
    return im


# ---- EX skill lists ----

KIND = st(COND, 12, 9.5, strokes=[[1.3, "#e6007f"]], shadow=[1, 1, "#a7005e"])
SKILL = st(COND, 15, 10.5, strokes=[[1.4, "#e6007f"]], shadow=[1, 1, "#7a0046"])

POWERED_AREA = "Enhanced Area Attack (when charged)"  # kind labels: the same words as on gfx/plates.tsv
EX = {
    "cdbf64160898": [
        (0, 36, 176, "Attack", "Demon's Rave"), (0, 212, 385, "Attack", "Raging Nova"),
        (1, 36, 176, "Ally Summon (EX 200%+)", "Fatality Force"),
        (1, 212, 385, "Enhanced Attack (when charged)", "Volcanic Melt Swarm"),
        (2, 36, 236, "Attack", "Boost Frenzy"), (2, 276, 387, "Multi-Hit Attack", "Bolt Stinger"),
        (3, 36, 236, "Healing", "Aqua Salvation"), (3, 276, 387, "Wait Speed Support", "Shadow Reactor"),
        (4, 36, 236, "Attack", "Boost Frenzy"), (4, 276, 387, "Multi-Hit Attack", "Bolt Stinger"),
        (5, 36, 236, "Healing", "Aqua Salvation"), (5, 276, 387, "Support Attack", "Heaven's Note"),
        (6, 36, 182, "Attack", "Deadly Assault"),
        (6, 228, 400, "Support Attack", "Hour of Final Judgment: Sanction of Light"),
        (7, 36, 182, "Finishing Attack (EX 300%)", "Ether Banishment"),
        (7, 228, 400, "Support Barrier (EX 200%+)", "Miraculous Blessing: Wall of Light"),
        (8, 36, 196, "Multi-Hit Attack", "Accel Sonic Slash"),
        (8, 244, 400, "Random (Attack/Heal/Self-Destruct)", "Heart-Pounding Demon Mail Order"),
    ],
    "8142c4667b81": [
        (0, 36, 200, "Attack", "Demon's Rave"), (0, 244, 384, "Area Attack", "Taiga Bazooka"),
        (1, 36, 200, "Greater Ally Summon (EX 200%+)", "Arcane Meteor Stream"),
        (1, 244, 384, POWERED_AREA, "Mighty Taiga Bazooka"),
        (2, 36, 195, "Attack", "Prism Flya Fire"), (2, 244, 384, "Attack", "Divine Slash"),
        (3, 36, 195, "Healing Boost", "Secret Snack Stash"), (3, 244, 384, "Guard Healing", "Shining Ruler"),
        (4, 36, 195, "Attack", "Burn Comet Splash"), (4, 244, 384, "Attack", "Grind Voice"),
        (5, 36, 195, "Attack Power Support", "Legionic Weaver"),
        (5, 244, 384, "Enhanced Area Attack (200%+)", "Chaotic Howler"),
        (6, 36, 170, "Combo Attack?", "Fortune Crystal"), (6, 228, 375, "Support Attack", "Cardinal Brightia"),
        (7, 36, 170, "Delayed Attack", "Unlucky Lips"),
        (7, 228, 375, "Enhanced Support Attack (when charged)", "Execute Divinity"),
        (8, 36, 182, "Healing", "Seraphic Whisper"), (8, 228, 374, "Multi-Hit Attack", "Noblesse Razor"),
        (9, 36, 182, "Support Barrier", "Absolute Tears"),
        (9, 228, 374, "Enhanced Multi-Hit Attack (when charged)", "Dimensional Wave"),
    ],
    "c5d149c4f861": [
        (0, 36, 236, "Attack", "Lovely Rabbit Dancing"), (0, 276, 448, "Optical Camouflage", "Electrical Camouflage"),
        (1, 36, 236, "Healing Over Time", "Chee-Kama Squall"),
        (2, 36, 236, "Area Attack", "Scarlet Dracul Anchor"), (2, 276, 448, "Sealing Attack", "Photonic Cage"),
        (3, 36, 236, "Multi-Hit Attack", "Cutting Seven Colors"), (3, 276, 448, "Support Attack", "Little Excalibur"),
        (4, 36, 207, "Stun Attack", "Finality Vortex"), (4, 260, 408, "Support Effect", "Cutieful Cheering"),
        (5, 36, 173, "Absorbing Attack", "Ether Scavenger"), (5, 228, 293, "Wait Speed Down", "Wood Glue"),
        (5, 340, 403, "", "No EX Attack"),
        (6, 36, 224, "Multi-Hit Attack", "Earthlight Limit Break"), (6, 276, 376, "Attack", "Sword of Flame"),
        (7, 36, 224, "EX Support", "Lost Technology: IF"), (7, 276, 376, "All-Enemy Attack", "Crimson Greatsword"),
    ],
}


def draw_ex(key, orig):
    im = orig.copy()
    for row, x, right, kind, name in EX[key]:
        y = row * 32
        w = right - x
        clear(im, (x, y, w, min(32, im.height - y)))
        if kind:
            put(im, (x, y, w, 14), kind, KIND, "lm")
            put(im, (x, y + 13, w, min(19, im.height - y - 13)), name, SKILL, "lm")
        else:
            put(im, (x, y + 7, w, 19), name, SKILL, "lm")
    return im


# ---- big name sheet of the status screen ----

NAME = st(ROUND, 26, 15, strokes=[[2, "#fe0090"]], xmin=0.55, shadow=[1, 1.5, "#3e003c"])
NAMES = [
    (2, [(8, 113, "Synn Sakura"), (136, 140, "Nanaka Yugiri"), (296, 134, "Melilot")]),
    (34, [(8, 246, "Misa B. Cristelis"), (263, 112, "Ria Kujyo"), (392, 110, "Macaroon")]),
    (65, [(8, 165, "Sally-chan"), (200, 139, "Odelock"), (359, 135, "Ardin")]),
    (97, [(7, 191, "Grunt Demon|(Normal)"), (232, 136, "Soltia"), (392, 109, "Bylas")]),
    (129, [(7, 193, "Grunt Demon|(Speed)"), (233, 268, "Lolotte Rosenkreuz")]),
    (162, [(7, 180, "Grunt Demon|(Power)"), (199, 290, "Feena Fam Earthlight")]),
    (193, [(8, 190, "Cat Demon|(Normal)"), (232, 257, "Temari Tokura|(Rabical Temarin)")]),
    (226, [(8, 192, "Cat Demon|(Speed)"), (232, 275, "Yui Inaba|(Flya Donut) & Suzuno")]),
    (258, [(8, 179, "Cat Demon|(Power)"), (200, 293, "New Magical Girl Rin|& Engraved Spirit Saber")]),
    (289, [(8, 166, "Packy Demon"), (200, 283, "Chelsea Arcot")]),
    (321, [(7, 86, "Azel"), (103, 194, "Crystal Hoshikawa"), (327, 181, "Ana Coppola")]),
    (353, [(8, 82, "Pasta"), (104, 115, "Taiga Aisaka"), (232, 83, "Shana"), (329, 164, "Dokuro-chan")]),
    (386, [(8, 162, "Synn Sakura|(Demon Lord)"), (184, 191, "Nanaka Yugiri|(Demon)")]),
    (417, [(8, 159, "Bylas|(Berserk)")]),
]


def draw_names(key, orig):
    im = Image.new("RGBA", orig.size)
    for y, row in NAMES:
        for x, w, text in row:
            main, _, rest = text.partition("|")
            h = min((y // 32 + 1) * 32, im.height) - y      # the next name's cell starts there
            if not rest:
                put(im, (x - 2, y, w + 4, h), main, NAME, "cm")
                continue
            small = dict(NAME, size=17, min=12)
            a, b = width(main, NAME), width(rest, small)
            mine = round((w + 4) * a / (a + b))
            put(im, (x - 2, y, mine, h), main, NAME, "lm")
            put(im, (x - 2 + mine, y + 7, w + 4 - mine, h - 7), rest, small, "lm")
    return im


# ---- stat labels ----

STAT = st(COND, 13, 9.5, strokes=[[1.3, "#a50cfd"]], xmin=0.62)
STATS = [
    [(0, "Power"), (17, "Speed"), (34, "Charge Speed"), (51, "Support"), (68, "Potential"), (85, "Unison"),
     (102, "Soothing"), (119, "Technique")],
    [(0, "Seduction"), (17, "Faith"), (34, "All-In"), (51, "Magic Lore"), (68, "Hunger"), (85, "Starving"),
     (102, "Crush Level"), (119, "Spirit Lore")],
    [(0, "Guts"), (17, "Danger"), (34, "Loves Curves"), (51, "Versatility"), (68, "Charisma"), (85, "Tema~"),
     (102, "Wildness")],
    [(0, "Dexterity"), (17, "Astrology"), (34, "English"), (51, "Ferocity"), (68, "Tsundere"),
     (85, "Sensitivity")],
]


def draw_stats(key, orig):
    im = orig.copy()
    for (x, w), column in zip([(0, 56), (57, 56), (114, 56), (171, 53)], STATS):
        for y, text in column:
            cw = 39 if text == "Wildness" else w
            clear(im, (x, y, cw, 17))
            put(im, (x, y, cw, 17), text, STAT, "lm")
    return im


# ---- orange menu buttons ----

ORANGE = st(COND, 13, 9.5, fill="#fe661d", strokes=[[1.5, "#ffffff"]], xmin=0.6)


def buttons(im, items):
    for box, text in items:
        clear(im, box)
        put(im, box, text, ORANGE, "lm")


def icons(im):
    """Element icons of the character select sheet in place of the one-kanji element badges."""
    src = Image.open(ROOT / "work/gfx_all/01faa365897e.png").convert("RGBA")
    art = [src.crop((93 + 16 * n, 148, 107 + 16 * n, 162)).resize((18, 18), Image.LANCZOS)
           for n in (0, 2, 1, 3, 4)]  # the sheet has fire, aqua, thunder; the badges are fire, thunder, aqua
    for y, grey in ((104, False), (125, True)):
        clear(im, (0, y, 119, 21 if not grey else 19))
        for n, icon in enumerate(art):
            if grey:
                a = np.asarray(icon).astype(float)
                lum = a[..., :3] @ np.array([0.3, 0.6, 0.1]) * 0.75
                a[..., :3] = lum[..., None]
                icon = Image.fromarray(a.round().astype(np.uint8), "RGBA")
            im.alpha_composite(icon, (24 * n + 2, y + (1 if not grey else 0)))


def draw_menu(key, orig):
    im = orig.copy()
    buttons(im, [((17, 46, 57, 17), "Voice Play"), ((91, 46, 54, 17), "EX Attack List"),
                 ((17, 63, 81, 17), "Character Abilities"), ((115, 63, 27, 17), "Back")])
    pink = st(COND, 10.5, 9, strokes=[[1.3, "#e6006e"]], xmin=0.6, leading=0.92)
    for x, w, text in ((0, 54, "Guard\nElement"), (82, 55, "Attack\nElement")):
        clear(im, (x, 80, w, 21))
        cx, cy = x + 10, 89
        points = []
        for i in range(10):
            r = 10 if i % 2 == 0 else 4.5
            t = i * np.pi / 5 - np.pi / 2 - 0.3
            points.append((cx + r * np.cos(t), cy + r * np.sin(t)))
        ImageDraw.Draw(im).polygon(points, fill=(254, 10, 120, 255))
        put(im, (x + 9, 80, w - 9, 21), text, pink, "cm")
    icons(im)
    return im


def draw_result(key, orig):
    im = orig.copy()
    buttons(im, [((17, 0, 65, 18), "Start battle!"), ((102, 0, 26, 18), "Back")])
    rank = st(ROUND, 13, 9.5, strokes=[[2, "#f4482a"]], xmin=0.6)
    for n, text in enumerate(("1st", "2nd", "3rd")):
        box = (23, 44 + 20 * n, 28, 19)
        clear(im, box)
        put(im, box, text, rank, "lm")
    clear(im, (0, 151, 224, 72))
    # the yellow burst behind the words, rebuilt
    s = 4
    burst = Image.new("RGBA", (224 * s, 72 * s))
    points = []
    for i in range(48):
        r = 32 if i % 2 == 0 else 28.5
        t = i * np.pi / 24
        points.append(((107.5 + r * np.cos(t)) * s, (35 + r * np.sin(t)) * s))
    ImageDraw.Draw(burst).polygon(points, fill=(255, 248, 140, 255))
    im.alpha_composite(burst.resize((224, 72), Image.BOX), (0, 151))
    big = st(SLANT, 32, 22, fill=["#fc1c00", "#ff6000", "#ffc000"], strokes=[[2, "#ffffff"], [2, "#6d0025"]])
    put(im, (20, 151, 184, 72), "Battle Start!", big, "cm")
    return im


# ---- character select sheet ----

PNAMES = [
    (0, 72, ["Synn (Demon Lord)", "Nanaka", "Lolotte", "Misa", "Ria", "Azel", "Macaroon", "Taiga"]),
    (71, 72, ["Shana", "Dokuro-chan", "Ana", "Crys", "Feena", "Yui", "Temari", "Chelsea"]),
    (142, 72, ["Rin"]),
    (142, 92, [None, "Azel", "Macaroon", "Taiga", "Shana", "Dokuro-chan", "Crys", "Yui"]),
    (233, 92, ["Temari", "Rin", "Ardin", "Soltia", "Bylas (Berserk)", "Maker All-Stars", "Dengeki All-Stars",
               "Ryusei Crusaders"]),
]


def draw_select(key, orig):
    im = orig.copy()
    buttons(im, [((142, 59, 52, 17), "Start battle!"), ((226, 59, 30, 17), "Back"),
                 ((255, 123, 72, 16), "Done selecting"), ((255, 139, 56, 16), "Cancel")])
    # one blank pill of each colour, made from the pills holding "Rin" (short text), copied over every pill
    blank = {}
    for w, u, v, column in ((72, 142, 167, 154), (92, 233, 183, 245)):
        pill = np.asarray(orig)[v:v + 16, u:u + w].copy()
        pill[:, 12:w - 13] = pill[:, column - u][:, None]
        blank[w] = Image.fromarray(pill, "RGBA")
    for u, w, names in PNAMES:
        for i, name in enumerate(names):
            if name is not None:
                im.paste(blank[w], (u, 167 + 16 * i))
    white = st(COND, 12.5, 9.5, xmin=0.6)
    for u, w, names in PNAMES:
        for i, name in enumerate(names):
            if name is not None:
                put(im, (u + 3, 167 + 16 * i, w - 8, 16), name, white, "cm")
    clear(im, (190, 154, 118, 13))
    put(im, (190, 154, 118, 13), "Ana can't fight alone!",
        st(COND, 12.5, 10, fill="#0a78f0", strokes=[[0.8, "#ffffff"]]), "cm")
    return im


# ---- name buttons (normal and highlighted) ----

BUTTON_NAMES = {
    0: ["Synn", "Synn (Demon Lord)", "Nanaka", "Nanaka (Demon)", "Lolotte", "Misa", "Ria", "Azel", "Macaroon"],
    83: ["Taiga", "Shana", "Dokuro-chan", "Ana", "Crys", "Feena", "Yui", "Temari", "Chelsea", "Rin"],
    166: ["Sally-chan", "Odelock", "Ardin", "Pasta", "Soltia", "Melilot", "Bylas", "Bylas (Berserk)"],
    249: ["Grunt Demon N", "Grunt Demon S", "Grunt Demon P", "Cat Demon N", "Cat Demon S", "Cat Demon P",
          "Packy Demon"],
}
ROWS = [(0, 22), (21, 22), (42, 22), (64, 20), (84, 22), (105, 22), (127, 20), (147, 22), (168, 22), (190, 20)]


def draw_buttons(key, orig):
    a = np.asarray(orig).copy()
    for u, names in BUTTON_NAMES.items():
        for (v, h), _ in zip(ROWS, names):
            # a clean column right of a short name in a button of the same height: Synn (22 px), Ana (20 px)
            cv, cx = (64, 159) if h == 20 else (0, 76)
            a[v + 2:v + h - 2, u + 4:u + 78] = np.asarray(orig)[cv + 2:cv + h - 2, cx][:, None]
    im = Image.fromarray(a, "RGBA")
    shade = "#5a1478" if key == "87bc08c10fcb" else "#d050a0"
    style = st(COND, 13.5, 10, xmin=0.6, shadow=[1, 1, shade])
    for u, names in BUTTON_NAMES.items():
        for (v, h), name in zip(ROWS, names):
            put(im, (u + 4, v, 74, h), name, style, "lm")
    return im


# ---- total level labels ----

def draw_levels(key, orig):
    im = orig.copy()
    style = st(COND, 11.5, 9.5, strokes=[[1.5, "#e30041"]], xmin=0.6)
    for u in (0, 67, 134):
        for row in range(9):
            box = (u, row * 21, 26, 21)
            clear(im, box)
            put(im, (u + 1, row * 21 + 6, 25, 15), "Total", style, "cm")   # column u is also the last of the cell before
    return im


# ---- opponent name lists ----

OPPONENTS = {  # record number: name
    "01": "Taiga", "09": "Shana", "06": "Temari", "07": "Crys", "04": "Yui & Suzuno", "11": "Azel",
    "03": "Dokuro-chan", "05": "Ardin", "12": "Macaroon", "08": "Soltia", "02": "Bylas", "10": "Rin & Saber",
    "13": "Ryusei Crusaders", "14": "Dengeki All-Stars", "15": "Maker All-Stars",
}


def draw_opponents(key, orig):
    im = Image.new("RGBA", orig.size)
    small = key == "09f9cf3f7c4d"
    prefix = "MAP_RES_DUEL_TI" if small else "SYS_BS_STAGE"
    if small:
        style = st(ROUND, 20, 13, fill=["#ffffff", "#fffad6", "#fff070"], strokes=[[1.6, "#fd087e"], [1.4, "#79004f"]],
                   xmin=0.55)
    else:
        style = st(ROUND, 33, 22, strokes=[[2, "#fb037e"], [1.8, "#78004f"]], xmin=0.55)
    for name, x, y, u, v, w, h in original(key):
        put(im, (u, v, w, h), "VS " + OPPONENTS[name[len(prefix):]], style, "cm")
    return im


# ---- captions ----

def draw_caption(key, orig):
    text, edge = {
        "9c6c979f5683": ("Pick who you want to battle!", "#6d0125"),
        "5bc30c1fc9be": ("Choose your destination!", "#0000fe"),
        "0f95a184b28b": ("Choose your destination!", "#6d0125"),
    }[key]
    im = Image.new("RGBA", orig.size)
    style = st(ROUND, 16, 12, fill=["#fff25e", "#fce060", "#f4b058"], strokes=[[2, edge]], xmin=0.65)
    put(im, (0, 0, *orig.size), text, style, "cm")
    return im


# ---- times of day: cells are laid out anew ----

# record number (None: no record), Japanese replaced, column u, row v of the lettering, width
TIMES = [
    (None, "Early Afternoon", 0, 0, 90), ("007", "Evening", 90, 0, 56), ("001", "Early Morning", 146, 0, 84),
    (None, "Lunch Break", 230, 0, 64), ("009", "Late Night", 294, 0, 58),
    (None, "After School", 0, 65, 84), ("008", "Night", 86, 65, 44), ("002", "Morning", 132, 65, 58),
    ("004", "Noon", 192, 65, 42),
]


def draw_times(key, orig):
    im = Image.new("RGBA", orig.size)
    style = st(ROUND, 13, 10, strokes=[[1.6, "#2775f9"]], xmin=0.6)
    for _, text, u, v, w in TIMES:
        put(im, (u, v, w - 1, 17), text, style, "cm")
        alpha = np.asarray(im.crop((u, v, u + w - 1, v + 17)))[..., 3]
        t = np.linspace(0, 1, w - 1)[None, :, None]
        for dy, left, right in ((22, (144, 190, 253), (172, 167, 252)), (44, (136, 140, 253), (136, 140, 253))):
            a = np.zeros((17, w - 1, 4))
            a[..., :3] = np.array(left) * (1 - t) + np.array(right) * t
            a[..., 3] = alpha
            im.paste(Image.fromarray(a.round().astype(np.uint8), "RGBA"), (u + (1 if dy == 44 else 0), v + dy))
    return im


def time_rows():
    out = []
    for n, text, u, v, w in TIMES:
        if n is None:
            continue
        x = 96 - w // 2
        for kind, dy, off in (("B", 0, 0), ("F", 22, 0), ("SHADOW", 44, 1)):
            name = f"SYS_PL_T{'SHADOW' if kind == 'SHADOW' else 'IME' + kind}{n}"
            out.append((name, x + off, 49 + off, u + off, v + dy, w - 1, 17, text))
    return out


# ---- location plates: the English name replaces the Japanese one; the small subtitle is dropped ----

# (used records: number, name) then the plates no record shows
PLATES = {
    "995bfc4c5bc3": (
        [("008", "Ryusei Academy Library Entrance"), ("015", "Ryusei Academy School Gate"),
         ("016", "St. Ophelia Church Entrance"), ("018", "Kujyo Family Mansion"),
         ("019", "Ryusei Academy Student Dorm"), ("020", "Ryusei Academy Indoor Pool"), ("205", "School Route")],
        ["Ryusei Student Council Room", "Old Building Hallway", "Lolotte's Classroom", "Synn's Classroom",
         "Ria's Classroom", "New Building Hallway", "New Building Entrance", "Ryusei Academy Library",
         "Cafeteria Prier", "Ryusei Chairwoman's Office", "Ryusei Academy Grounds",
         "Ryusei Academy Courtyard", "Outside Ryusei Academy", "St. Ophelia Church Interior",
         "Ryusei Academy Culture Hall"]),
    "c9621516fe73": (
        [("023", "Hilltop Plaza"), ("024", "Outside the Tower of Finis"), ("100", "Shiokumi Shopping Street Entrance"),
         ("101", "Inside Shiokumi Shopping Street"), ("102", "Yugirian"), ("104", "Tsukinoo Park"),
         ("200", "Grand Palace Sakura"), ("204", "Ryusei Town Residential Area"), ("206", "Asukai Shrine Grounds"),
         ("207", "Mihoshizaka Park"), ("203", "Synn's Room")],
        ["Ryusei Academy Playground", "Shio's Classroom", "Misa's Classroom", "Grand Palace Sakura Entrance",
         "Grand Palace Sakura Kitchen", "Chocolat le Ours", "Demon Realm", "Archive Stacks", "Azel's Room",
         "Witch World", "Macaroon's Room", "Melilot's Room", "Land of Nibe"]),
}
PLATE_W = 170
PLATE_H = 19


def plate_slots(key):
    """[(number or None, name, u, v, width)]: used plates in three wide columns, the others in four below."""
    used, spare = PLATES[key]
    out, v = [], 0
    for i, (n, name) in enumerate(used):
        out.append((n, name, 170 * (i % 3), v + 57 * (i // 3), PLATE_W))
    v = 57 * ((len(used) + 2) // 3)
    for i, name in enumerate(spare):
        out.append((None, name, 128 * (i % 4), v + 57 * (i // 4), 127))
    return out


def draw_plates(key, orig):
    im = Image.new("RGBA", orig.size)
    style = st(COND, 15, 10, strokes=[[1.8, "#2774f9"]], xmin=0.55)
    for _, name, u, v, w in plate_slots(key):
        put(im, (u, v, w - 1, PLATE_H), name, style, "cm")
        alpha = np.asarray(im.crop((u, v, u + w - 1, v + PLATE_H)))[..., 3]
        for dy, colour in ((PLATE_H, (253, 253, 254)), (2 * PLATE_H, (137, 139, 253))):
            a = np.zeros((PLATE_H, w - 1, 4), np.uint8)
            a[..., :3] = colour
            a[..., 3] = alpha
            im.paste(Image.fromarray(a, "RGBA"), (u, v + dy))
    return im


def plate_rows():
    out = []
    for key in PLATES:
        for n, name, u, v, w in plate_slots(key):
            if n is None:
                continue
            x = 96 - w // 2
            for code, dy, off in (("NAMEJB", 0, 0), ("NAMEJF", PLATE_H, 0), ("PSHADOW", 2 * PLATE_H, 2)):
                out.append((f"SYS_PL_{code}{n}", x + off, 22 + off, u, v + dy, w - 1, PLATE_H, name))
            for code in ("NAMEEB", "NAMEEF"):  # the old subtitle: an empty pixel
                out.append((f"SYS_PL_{code}{n}", "-", "-", 511, 479, 1, 1, "subtitle dropped"))
    return out


# ---- battle name plates ----

def draw_tips(key, orig):
    im = orig.copy()
    left = ["Synn", "Synn (Demon Lord)", "Nanaka", "Nanaka (Demon)", "Lolotte", "Misa", "Ria", "Azel", "Macaroon",
            "Melilot", "Sally-chan", "Odelock", "Pasta", "Ardin", "Soltia", "Grunt Demon", "Grunt Demon"]
    right = ["Bylas", "Bylas (Berserk)", "Packy Demon", "Grunt Demon", "Cat Demon", "Feena",
             "Temari (Rabical Temarin)", "Yui (Flya Donut)", "New Magical Girl Rin", "Chelsea", "Crys", "Ana",
             "Taiga", "Shana", "Dokuro-chan", "Cat Demon", "Cat Demon"]
    style = st(ROUND, 13, 9, strokes=[[1.4, "#e50113"]], xmin=0.68)
    # the one name too long for the rounded font
    narrow = st(COND, 12, 9, strokes=[[1, "#e50113"]], xmin=0.68)
    # the tops of the old glyphs share a row with the foot of the English title: keep only what hangs from a title
    a = np.asarray(im).copy()
    for n in range(17):
        y = 23 * n + 7
        a[y][a[y - 1, :, 3] < 40] = 0
    im = Image.fromarray(a, "RGBA")
    for x, w, names in ((0, 79, left), (80, 79, right)):
        for n, name in enumerate(names):
            y = 23 * n + 8
            box = (x, y, w, min(16, im.height - y))
            clear(im, box)
            put(im, box, name, narrow if len(name) > 20 else style, "rm")
    return im


RED, ORG, BLUE, PINK, GREEN = "#f02000", "#f08000", "#0090f0", "#d000c0", "#20b000"
TARGETS = [  # top of the line, left (name, colour), right (name, colour)
    (2, ("Shana", RED), ("Temari (Rabical Temarin)", RED)), (16, ("Taiga", ORG), ("Temari (Rabical Temarin)", ORG)),
    (30, ("Sally-chan", RED), ("Temari (Rabical Temarin)", BLUE)),
    (43, ("Grunt Demon", RED), ("Cat Demon", RED)), (57, ("Grunt Demon", ORG), ("Cat Demon", ORG)),
    (71, ("Grunt Demon", BLUE), ("Cat Demon", BLUE)), (85, ("Ardin", RED), ("Melilot", BLUE)),
    (100, ("Yui (Flya Donut)", RED), ("Soltia", BLUE)), (114, ("Melilot", RED), ("Crys", BLUE)),
    (128, ("Soltia", RED), ("New Magical Girl Rin", PINK)), (142, ("Macaroon", RED), ("Lolotte", BLUE)),
    (156, ("Nanaka (Demon)", RED), ("Soltia", GREEN)), (169, ("Nanaka", RED), ("Azel", GREEN)),
    (183, ("Dokuro-chan", RED), ("Bylas", GREEN)), (198, ("Dokuro-chan", ORG), ("Ria", GREEN)),
    (211, ("Dokuro-chan", BLUE), ("Packy", PINK)), (225, ("Dokuro-chan", GREEN), ("Odelock", PINK)),
    (239, ("Pasta", ORG), ("Melilot", PINK)), (253, ("Melilot", ORG), ("Bylas", PINK)),
    (268, ("Soltia", ORG), ("Macaroon", PINK)), (282, ("Bylas (Berserk)", PINK), ("Macaroon", BLUE)),
    (296, ("Bylas (Berserk)", GREEN), ("Macaroon", GREEN)), (309, ("Misa", ORG), ("Synn (Demon Lord)", PINK)),
    (324, ("Packy Demon", PINK), ("Synn", PINK)), (338, ("Macaroon", ORG), None),
    (374, ("Feena", GREEN), ("Chelsea", GREEN)), (388, ("Ana", BLUE), None),
]


def draw_targets(key, orig):
    im = orig.copy()
    for y, left, right in TARGETS:
        for x, w, item in ((0, 69, left), (71, 68, right)):
            if item is None:
                continue
            name, colour = item
            box = (x, y - 1, w, min(14, im.height - y + 1))
            clear(im, box)
            long = len(name) > 18
            put(im, box, name, st(COND, 12.5, 9, strokes=[[1 if long else 1.4, colour]], xmin=0.68,
                                  skew=0.1 if long else 0.18), "rm")
    return im


# ---- map sprite sheet ----

def orange(size=12.5):
    return st(COND, size, 9.5, strokes=[[1.5, "#ea6002"]], xmin=0.6)


# the map's name list: top, height, name
CIN = [(113, 13, "Nanaka Yugiri"), (126, 24, "Lolotte\nRosenkreuz"), (150, 35, "Misa\nB.\nCristelis"),
       (185, 13, "Ria Kujyo"), (198, 13, "Azel"), (211, 14, "Sally-chan"), (225, 12, "Shio Asukai"),
       (237, 13, "Helena Kujyo"), (250, 13, "Melilot"), (263, 13, "Sachiho Takahashi"),
       (276, 14, "Ayaka Misasagi")]
# place labels: (old u, old v) of the record's cell, or None for a label no record shows
PLACES = [
    ((75, 113), "Grand Palace Sakura"), ((75, 132), "Hilltop Plaza"), ((75, 152), "Kujyo Family Mansion"),
    ((75, 171), "Lolotte's Classroom"), ((75, 189), "Tower of Finis"), ((75, 208), "Library Interior"),
    ((75, 227), "Mihoshizaka Park"), ((75, 246), "Shiokumi Shopping Street"), ((75, 265), "Shio's Classroom"),
    ((75, 284), "Old Building Hall"), ((75, 303), "Shopping Street Entrance"), (None, "New Building Hall"),
    ((183, 132), "Church"), ((183, 151), "School Gate"), (None, "Path"), ((183, 189), "Courtyard"),
    ((164, 208), "Yugirian"), ((164, 227), "Outside School"), ((164, 246), "Prier"), ((164, 265), "Entrance Hall"),
    ((164, 284), "New Building"), ((164, 303), "Old Building"), ((164, 322), "School Route"),
    ((225, 113), "Ria's Classroom"), ((225, 132), "Culture Hall"), ((225, 151), "Misa's Classroom"),
    ((225, 170), "Asukai Shrine"), ((225, 189), "Synn's Classroom"), ((225, 208), "Tsukinoo Park"),
    ((225, 227), "Synn's Room"), ((225, 246), "Playground"),
    ((314, 113), "Library"), ((314, 132), "Student Dorm"), ((314, 151), "Residential Area"), ((314, 170), "Chocolat"),
    ((314, 189), "Student Council Room"), ((314, 208), "Chairwoman's Office"), ((305, 227), "Church Interior"),
    ((305, 246), "Indoor Pool"),
]
STAR_W = 15
# free runs of the sheet: left, top, width
RUNS = [(75, 113 + 19 * k, 309) for k in range(8)] + [(75, 271 + 19 * k, 150) for k in range(4)] + \
       [(225, 338, 159), (155, 348, 70)]


@functools.lru_cache(maxsize=1)
def place_layout():
    """[(old cell, name, u, v, w)]: longest first into the first run with room."""
    style = orange(12.5)
    want = [(STAR_W + int(width(name, style) * 0.88) + 5, old, name) for old, name in PLACES]
    left = [list(r) for r in RUNS]
    out = []
    for w, old, name in sorted(want, key=lambda t: (-t[0], t[2])):
        for run in left:
            if run[2] >= w:
                out.append((old, name, run[0], run[1], w))
                run[0] += w
                run[2] -= w
                break
        else:
            raise ValueError(f"no room for {name!r} ({w})")
    return tuple(out)


def draw_map(key, orig):
    im = orig.copy()
    blue = st(COND, 11.5, 9.5, strokes=[[1.4, "#2774f9"]], xmin=0.6)
    days = [("Monday", "#ffffff"), ("Tuesday", "#ffffff"), ("Wednesday", "#ffffff"), ("Thursday", "#ffffff"),
            ("Friday", "#ffffff"), ("Saturday", "#80f8ff"), ("Sunday", ["#ff58d8", "#ffd0f4"])]
    for n, (day, fill) in enumerate(days):
        box = (108 + 39 * (n % 3), 1 + 16 * (n // 3), 38, 16)
        clear(im, box)
        put(im, box, day, dict(blue, fill=fill), "cm")
    for y, text in ((0, "To Ryusei Academy Grounds"), (19, "To Ryusei Town Streets")):
        clear(im, (248, y, 112, 17))
        put(im, (248, y, 112, 17), text, st(COND, 13, 10, strokes=[[1.5, "#2774f9"]], xmin=0.6), "cm")
    for y, text in ((48, "Private Ryusei Academy"), (76, "Ryusei Town Streets")):
        clear(im, (106, y, 141, 17))
        put(im, (106, y, 141, 18), text, st(COND, 15.5, 11, strokes=[[1.6, "#2774f9"]], xmin=0.7), "cm")

    clear(im, (0, 112, 75, 178))
    for y, h, name in CIN:
        put(im, (0, y, 74, h), name, dict(orange(12 if "\n" not in name else 11), leading=0.95), "cm")
    for x, name in ((0, "Macaroon"), (80, "Emilina")):
        clear(im, (x, 348, 74, 13))
        put(im, (x, 348, 74, 13), name, orange(12), "cm")

    star = orig.crop((75, 113, 75 + STAR_W, 131))
    clear(im, (75, 112, 309, 159))
    clear(im, (75, 271, 150, 77))
    for old, name, u, v, w in place_layout():
        h = min(18, im.height - v)
        im.paste(star.crop((0, 0, STAR_W, h)), (u, v))
        put(im, (u + STAR_W - 1, v, w - STAR_W + 1, h), name, orange(12.5), "lm")
    return im


def place_rows():
    slot = {old: (u, v, w, name) for old, name, u, v, w in place_layout() if old}
    out = []
    for name, x, y, u, v, w, h in original("89ca0f74d27f"):
        if not name.startswith("MAP_PLNAME"):
            continue
        nu, nv, nw, text = slot[(u, v)]
        nx = min(max(0, x + (w - nw) // 2), 480 - nw)
        out.append((name, nx, "-", nu, nv, nw, "-", text))
    return out


# ---- names shown in the map and battle-select lists ----

def draw_cin(key, orig):
    im = Image.new("RGBA", orig.size)
    rows = [(0, 14, "Ana Coppola"), (14, 14, "Taiga Aisaka"), (28, 14, "Shana"), (42, 14, "Crystal Hoshikawa"),
            (56, 14, "Dokuro-chan"), (70, 14, "Yui Inaba"), (84, 14, "New Magical Girl Rin"),
            (98, 37, "Feena\nFam\nEarthlight"), (135, 25, "Chelsea\nArcot"), (160, 14, "Temari Tokura"),
            (174, 25, "Ryusei\nCrusaders"), (199, 25, "Dengeki\nAll-Stars"), (224, 25, "Maker\nAll-Stars")]
    for y, h, name in rows:
        style = st(COND, 12.5 if "\n" not in name else 12, 9.5, strokes=[[1.4, "#ea6001"]], xmin=0.6,
                   shadow=[1, 1, "#7a2800"], leading=0.95)
        put(im, (0, y, 72, h), name, style, "cm")
    return im


def original(key):
    """sprites.cells without any edit."""
    stems = sprites.files_of(key)
    return [(name, *(round(v) for v in struct.unpack_from("<2f", raw, sprites.POS)),
             *struct.unpack_from("<4i", raw, sprites.CELL))
            for name, (file, raw) in sprites.records()[0].items() if file in stems]


DRAW = {
    "579f71224c4e": draw_cin, "2b08941a56a1": draw_result, "9c6c979f5683": draw_caption,
    "5bc30c1fc9be": draw_caption, "0f95a184b28b": draw_caption, "028afb1fc358": draw_times,
    "89ca0f74d27f": draw_map, "09f9cf3f7c4d": draw_opponents, "fb2f0d125f7c": draw_opponents,
    "c8fc9c708d49": draw_names, "8b434264d630": draw_menu, "ce038c0c6512": draw_stats,
    "87bc08c10fcb": draw_buttons, "371032ab4c97": draw_buttons, "1fa62b437775": draw_levels,
    "01faa365897e": draw_select, "63194282305b": draw_tips, "135282e9fe97": draw_targets,
    "995bfc4c5bc3": draw_plates, "c9621516fe73": draw_plates,
    **{k: draw_ex for k in EX}, **{k: draw_desc for k in DESC},
}


def draw(key, im, orig):
    return DRAW[key](key, orig)


def main():
    rows = [("SYS_BS_BTN01", "-", "-", "-", "-", 90, "-", "wider for Done selecting"),
            ("SYS_CD_PARAM_EX11", "-", "-", "-", "-", 136, "-", "wider for Crimson Greatsword"),
            ("SYS_CD_PARAM_EX20", "-", "-", "-", "-", 192, "-", "wider for Demon Mail Order")]
    rows += time_rows() + plate_rows() + place_rows()
    out = ROOT / "gfx/sprites/status.tsv"
    out.write_text("# written by tools/gfx_status.py\nsprite\tx\ty\tu\tv\tw\th\tnote\n"
                   + "".join("\t".join(map(str, r)) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(out, len(rows), "rows")


if __name__ == "__main__":
    main()
