"""English engine changes used by both the marker and translation builds."""
import struct
import tempfile
from pathlib import Path

import pyeboot

import cpk
import crilayla
import extract
import writelog


# New 5x9 punctuation. The two-pixel edge uses the same ink indices as the existing sheet.
GLYPHS = {
    "$": (4, 15, 20, 20, 14, 5, 5, 30, 4),
    "%": (24, 24, 1, 2, 4, 8, 16, 3, 3),
    "&": (12, 18, 18, 12, 8, 21, 18, 18, 13),
    "*": (0, 4, 21, 14, 21, 4, 0, 0, 0),
    "+": (0, 0, 4, 4, 31, 4, 4, 0, 0),
    "-": (0, 0, 0, 0, 31, 0, 0, 0, 0),
    "=": (0, 0, 0, 31, 0, 31, 0, 0, 0),
    "^": (4, 10, 17, 0, 0, 0, 0, 0, 0),
    "~": (0, 0, 0, 8, 21, 2, 0, 0, 0),
}


def punctuation(metrics, sheet):
    abc = bytearray(metrics)
    tex = bytearray(sheet)
    writelog.start("abc.w_abc", metrics)
    writelog.start("font12_1.tm2", sheet)
    count_at = 26 + 2 * struct.unpack_from("<H", abc, 20)[0]
    count, = struct.unpack_from("<I", abc, count_at)
    if len(abc) != count_at + 4 + 18 * count or count != 1511 or len(tex) != 131200:
        raise ValueError("unexpected sulakyapi12 layout")
    for i, (char, rows) in enumerate(GLYPHS.items()):
        x, y = 100 + 12 * i, 461
        at = 22 + ord(char) * 2
        if abc[at:at + 2] != bytes(2):
            raise ValueError(f"glyph already present: {char}")
        writelog.put("abc.w_abc", abc, at, struct.pack("<H", count + i), f"map {ord(char):#x}")
        writelog.put("abc.w_abc", abc, len(abc), struct.pack("<9H", x, y, x + 9, y + 19, 1, 9, 1, 0, 1),
                     f"record {ord(char):#x}")
        dots = {(u + 2, v + 5) for v, bits in enumerate(rows) for u in range(5) if bits & (16 >> u)}
        for v in range(19):
            start = 64 + (y + v) * 256 + x // 2  # x is even: a row of the glyph has its own 5 bytes
            line = bytearray(tex[start:start + 5])
            for u in range(9):
                shift = u % 2 * 4
                if line[u // 2] >> shift & 15 != 14:
                    raise ValueError("font extension overlaps existing ink")
                if any(abs(dx - u) <= 2 and abs(dy - v) <= 2 for dx, dy in dots):
                    ink = 15 if (u, v) in dots else 13
                    line[u // 2] = (line[u // 2] & ~(15 << shift)) | (ink << shift)
            writelog.put("font12_1.tm2", tex, start, line, f"glyph {ord(char):#x} row {v}")
    writelog.put("abc.w_abc", abc, count_at, struct.pack("<I", count + len(GLYPHS)), "glyph count")
    return bytes(abc), bytes(tex)


def letter_edges(metrics, sheet):
    """Letters are drawn left to right, 7 px apart. f j t v x y z, S T V W X Y Z and a few signs start 1 px early (offset 0)
    and their two-pixel edge covered the last ink column of a wide letter before them: "Ry" read "Fy", "By" read "Ey".
    Clear the first edge column of those glyphs."""
    tex = bytearray(sheet)
    writelog.start("font12_0.tm2", sheet)
    count_at = 26 + 2 * struct.unpack_from("<H", metrics, 20)[0]
    for c in range(33, 127):
        i, = struct.unpack_from("<H", metrics, 22 + 2 * c)
        x, y, _, bottom, offset, _, _, _, page = struct.unpack_from("<9H", metrics, count_at + 4 + 18 * i)
        if not i or offset or page:
            continue
        for v in range(y, bottom):
            at, shift = 64 + v * 256 + x // 2, x % 2 * 4
            if tex[at] >> shift & 15 == 15:
                raise ValueError(f"ink in the first column of {chr(c)}")
            new = tex[at] & ~(15 << shift) | 14 << shift
            if new != tex[at]:
                writelog.put("font12_0.tm2", tex, at, bytes([new]), f"edge {c:#x}")
    return bytes(tex)


def with_font(gameinit):
    arc = cpk.Archive(gameinit)
    ids = {e.name: i for i, e in enumerate(arc.entries) if e.dir == "font/sulakyapi12"}
    metrics, first, second = (crilayla.decompress(arc.read(ids[n])) for n in ("abc.w_abc", "font12_0.tm2", "font12_1.tm2"))
    first = letter_edges(metrics, first)
    metrics, second = punctuation(metrics, second)
    return arc.rebuild({ids["abc.w_abc"]: metrics, ids["font12_0.tm2"]: first, ids["font12_1.tm2"]: second})


def disc_archives(elf):
    """Pass a null install filename to the mount routine for the three translated archives."""
    result = bytearray(elf)
    for at, imm in [(0x88824, 0x3cb4), (0x88910, 0x3ccc), (0x88978, 0x3ce4)]:
        if struct.unpack_from("<II", result, at) != (0x24c60000 | imm, 0x0e2418f1):
            raise ValueError(f"unexpected mount at {at:#x}")
        writelog.put("eboot", result, at, struct.pack("<I", 0x00003021), "disc mount")  # addu a2, zero, zero
    return result


def english_dialogs(elf):
    """The original dialog builder inserts U+2122 at hard-coded Japanese offsets."""
    result = bytearray(elf)
    for at, count in [(0x109384, 1), (0x109428, 1), (0x109524, 1), (0x109a8c, 2), (0x109af4, 1)]:
        if struct.unpack_from("<I", result, at)[0] != 0x24110000 | count:
            raise ValueError(f"unexpected dialog fixup at {at:#x}")
        writelog.put("eboot", result, at, struct.pack("<I", 0x24110000), "dialog fixup")  # addiu s1, zero, 0
    return result


# The backlog draws the message window's rows of 52 cells. The original skips the empty cells and wraps every 45 letters, so
# words ran together and broke anywhere. Now an empty cell ends the line, and the box is wide enough for a whole row.
# ELF offset -> (original words, new words); RAM = offset + 0x8803FAC (docs/re/font.md, Backlog).
BACKLOG_CODE = {
    0xF9184: ([0x504000C2], [0x50400081]),        # beql v0, zero: an empty cell now goes to the code at 0xF938C
    0xF9378: ([0x50620014, 0x00008021, 0x24020003, 0x10620010, 0x00000000, 0x24020002, 0x1062000D, 0x00000000,
               0x24020001, 0x50620005, 0x27A5006C, 0x10600008, 0x00000000, 0x10000006, 0x00000000],
              [0x24020001,                        # the same test, shorter: only font mode 1 has glyphs
               0x5062000D, 0x27A5006C,            # beql v1, v0 -> load the glyph; addiu a1, sp, 0x6c
               0x10000010, 0x00000000,            # b -> no glyph
               0x12560040, 0x8EA30030,            # beq s2, s6 -> next cell (already at the left edge); lw v1, line height
               0x8FA2003C, 0x02238821,            # lw v0, bottom; addu s1, s1, v1
               0x0051082A, 0x1420004C,            # slt at, v0, s1; bnez at -> box full
               0x02C09021,                        # move s2, s6
               0x10000039, 0x00000000, 0x00000000]),  # b -> next cell
}
# joined scenario.bin offset -> (original, new): the right edge of the backlog's text box (record 0b0380, left edge 70)
BACKLOG_BOX = {0xA35D4: (394, 446)}


def backlog(elf, scenario):
    """(executable, joined scenario.bin) with the backlog showing each line as the message window did."""
    code, script = bytearray(elf), bytearray(scenario)
    for target, data, edits in (("eboot", code, BACKLOG_CODE), ("scenario", script, BACKLOG_BOX)):
        for at, (old, new) in edits.items():
            old, new = (struct.pack(f"<{len(v)}I", *v) for v in ((old, new) if target == "eboot" else ([old], [new])))
            if data[at:at + len(old)] != old:
                raise ValueError(f"unexpected {target} bytes at {at:#x}")
            writelog.put(target, data, at, new, "backlog")
    return code, bytes(script)


# Card settings (function 0xFE7B0): x of the selection stars beside the item, as the upper half of a float (lui v0).
CARD_STARS = {
    0xFE810: ([0x3C024340], [0x3C024336]),    # Greeting: left star 192 -> 182
    0xFE820: ([0x3C024387], [0x3C02438C]),    # right star 270 -> 280
    0xFE808: ([0x3C024340], [0x3C02432C]),    # Wallpaper Color: 192 -> 172
    0xFE840: ([0x3C024387], [0x3C024391]),    # 270 -> 290
}


def card_stars(elf):
    """The English items are wider than the Japanese ones: move the stars off their first and last letters."""
    out = bytearray(elf)
    for at, (old, new) in CARD_STARS.items():
        if out[at:at + 4] != struct.pack("<I", *old):
            raise ValueError(f"unexpected eboot bytes at {at:#x}")
        writelog.put("eboot", out, at, struct.pack("<I", *new), "card stars")
    return out


def sign(elf):
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in.elf", Path(tmp) / "out.bin"
        src.write_bytes(elf)
        pyeboot.sign(str(src), str(dst), "1")
        result = dst.read_bytes()
        if not result.startswith(b"~PSP") or extract.executable(result) != elf:
            raise ValueError("EBOOT signing failed readback")
        return result
