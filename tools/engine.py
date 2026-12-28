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


INK = 3    # column of a letter's cell where its white body starts; the two-pixel edge comes before it
GAP = 2    # px between the bodies of two letters: the edge of the next one just fits
SPACE = 5  # px a space moves the pen


def bodies(metrics, sheets):
    """{ASCII code: (glyph record offset, first and last column with white ink)}; no entry for the space."""
    count_at = 26 + 2 * struct.unpack_from("<H", metrics, 20)[0]
    found = {}
    for c in range(33, 127):
        i, = struct.unpack_from("<H", metrics, 22 + 2 * c)
        at = count_at + 4 + 18 * i
        x0, y0, x1, y1, *_, page = struct.unpack_from("<9H", metrics, at)
        ink = [x - x0 for y in range(y0, y1) for x in range(x0, x1)
               if sheets[page][64 + y * 256 + x // 2] >> x % 2 * 4 & 15 == 15]
        if not i or not ink:
            raise ValueError(f"no glyph for {chr(c)}")
        found[c] = at, min(ink), max(ink)
    return found


def bearings(metrics, sheets):
    """Every ASCII letter's body starts at the same column of its cell, so the pen steps of advances() space them evenly."""
    abc = bytearray(metrics)
    for c, (at, first, _) in bodies(metrics, sheets).items():
        new = struct.pack("<H", INK - first)
        if abc[at + 8:at + 10] != new:  # the nine new signs already have it
            writelog.put("abc.w_abc", abc, at + 8, new, f"bearing {c:#x}")
    return bytes(abc)


def advances(metrics, sheets):
    """Pen step in px of each byte below 0x80. Cells without a letter (line ends) keep the original 7."""
    steps = bytearray([7] * 128)
    steps[32] = SPACE
    for c, (_, first, last) in bodies(metrics, sheets).items():
        steps[c] = last - first + 1 + GAP
    return bytes(steps)


def font(gameinit):
    """(archive, {file name: entry index}, metrics, both sheets) with the nine new signs."""
    arc = cpk.Archive(gameinit)
    ids = {e.name: i for i, e in enumerate(arc.entries) if e.dir == "font/sulakyapi12"}
    metrics, first, second = (crilayla.decompress(arc.read(ids[n])) for n in ("abc.w_abc", "font12_0.tm2", "font12_1.tm2"))
    metrics, second = punctuation(metrics, second)
    return arc, ids, metrics, (first, second)


def with_font(gameinit, even=True):
    """even: the letters of the proportional pitch (proportional()); False: as they sit in the original's 7 px cells."""
    arc, ids, metrics, sheets = font(gameinit)
    if even:
        metrics = bearings(metrics, sheets)
    return arc.rebuild({ids["abc.w_abc"]: metrics, ids["font12_1.tm2"]: sheets[1]})


# Proportional pitch. The original puts every ASCII letter 7 px after the last one, so i and l stood in wide gaps.
# text_width (RAM 0x8822B2C) adds up the steps of advances() instead; it and its table replace 0x8822AAC, a function nothing
# calls or points to. It takes t3 = first character, t2 = number of bytes, f0 = the text object's pitch (7.0 = 1:1) and
# returns v1 = px; a Shift-JIS character counts 14, and so does an icon (\s01-\s04: a low byte, then 0xFF). It changes only t2-t7, f0, f1 (docs/re/font.md, Proportional pitch).
STEPS_AT = 0x1EB00  # ELF offset of the table, 128 bytes, RAM 0x8822AAC
PITCH_CODE = {  # ELF offset -> (original words, new words); RAM = offset + 0x8803FAC
    0x1EB80: ([0x00642821, 0xC4C00008, 0x3C03089C, 0x2463A134, 0xE4A00000, 0x00649021, 0xC4C0000C, 0x3C03089C,
               0x2463A138, 0xE6400000, 0x00648821, 0xC4C00010, 0x3C03089C, 0x2463A13C, 0x00648021, 0xE6200000,
               0xC4C00014, 0x3C03089C, 0x2463A140, 0x00642021, 0xE6000000, 0x3C03089C, 0xC4C00018, 0x8C63A100,
               0x10620003, 0xE4800000, 0x1000006F, 0x8FBF001C, 0xC5020000, 0xC4E10000, 0xC4A00000, 0x3C023F80,
               0x46001307, 0x46000B47, 0x46000387],
              [0x3C0C0882, 0x258C2AAC, 0x00006825,  # t4 = table; t5 = sum = 0
               0x19400010, 0x254AFFFF,              # loop: blez t2, done; t2 -= 1
               0x916E0000, 0x256B0001,              # t6 = character; t3 += 1
               0x2DCF0080, 0x15E00008, 0x018E7821,  # below 0x80: go to half with t7 = table + t6
               0x25CFFF01, 0x11E0FFF7, 0x25AD0007,  # sum += 7; 0xFF, the second byte of an icon: go to loop
               0x25AD0007, 0x254AFFFF,              # Shift-JIS: sum += 7 more, t2 -= 1
               0x1000FFF3, 0x256B0001,              # b loop; t3 += 1
               0x91EF0000, 0x1000FFF0, 0x01AF6821,  # half: b loop; sum += step
               0x448D0800, 0x46800860, 0x3C0E40E0,  # done: f1 = sum; t6 = 7.0
               0x46010002, 0x448E0800, 0x46010003,  # f0 = pitch * sum / 7
               0x4600000D, 0x03E00008, 0x44030000,  # jr ra; v1 = trunc(f0)
               0x02005825, 0x0A208ACB, 0x240A0001,  # name_step 0x8822BA0: t3 = s0, t2 = 1, j text_width
               0x02805825, 0x0A208ACB, 0x240A0001]),  # line_step 0x8822BAC: t3 = s4, t2 = 1, j text_width
    # Message window, one character drawn at its grid cell: x = left + pitch * column. Now left + the row's text so far.
    0xF46A4: ([0x00001810, 0x44830800, 0x46800860, 0x46010002, 0x4600000D, 0x44030000],  # Shift-JIS character
              [0x00005010, 0x8E2B003C, 0x01675821,  # mfhi t2 (column); lw t3, characters; addu t3, t3, a3 (cell)
               0x0E208ACB, 0x016A5823, 0]),         # jal text_width; subu t3, t3, t2 (row start)
    0xF4AD0: ([0x00001810, 0x44830800, 0x46800860, 0x46010002, 0x4600000D, 0x44030000],  # ASCII character
              [0x00005010, 0x8E2B003C, 0x01685821, 0x0E208ACB, 0x016A5823, 0]),          # the same, the cell is in t0
    # Centred windows (0x88F8F00): the width of the row in a3, then each letter's x.
    0xF504C: ([0x04600004, 0x00A49021, 0x44830000, 0x10000007, 0x46800060, 0x00032042, 0x30630001, 0x00832025,
               0x44840000, 0x46800060, 0x46010840, 0xC6A00044, 0x26830001, 0x8EA6005C, 0x46000802, 0x8EA50054,
               0x8EA4004C, 0x0043082B, 0x00409821, 0x4600000D, 0x44070000],
              [0x00A49021, 0xC6A00044, 0x00605025,  # addu s2, a1, a0; lwc1 f0, pitch; t2 = v1 (cells - 1)
               0x8EAB003C, 0x0E208ACB, 0x01625821,  # lw t3, characters; jal text_width; addu t3, t3, v0 (first cell)
               0x00603825, 0, 0, 0, 0, 0,           # a3 = v1
               0x26830001, 0x8EA6005C, 0, 0x8EA50054, 0x8EA4004C, 0x0043082B, 0x00409825, 0, 0]),  # as before
    0xF50CC: ([0x06620004, 0x00131842, 0x44930000, 0x10000006, 0x46800060, 0x32620001, 0x00621825, 0x44830000,
               0x46800060, 0x46010840, 0xC6A00044, 0x3C0208A7, 0x8C427664, 0x46000802, 0x4600000D, 0x44030000],
              [0xC6A00044, 0x02605025, 0x0E208ACB, 0x8EAB003C,  # f0 = pitch; t2 = s3 (cell); jal; lw t3, characters
               0, 0, 0, 0, 0, 0, 0, 0x3C0208A7, 0x8C427664, 0, 0, 0]),
    # Backlog (0x88FC738): the step after each letter of the name and of the message.
    0xF8E78: ([0xC6A00024, 0x8FA2004C, 0x4600000D, 0x44030000],
              [0x0E208AE8, 0xC6A00024, 0x8FA2004C, 0]),   # jal name_step; lwc1 f0, pitch; lw v0, 0x4c(sp)
    0xF9454: ([0xC6A00028, 0x4600000D, 0x44020000, 0x02429021],
              [0x0E208AEB, 0xC6A00028, 0, 0x02439021]),   # jal line_step; lwc1 f0, pitch; addu s2, s2, v1
}


def proportional(elf, gameinit):
    """The executable with the proportional pitch; gameinit is the original archive (its font gives the steps)."""
    _, _, metrics, sheets = font(gameinit)
    out = bytearray(elf)
    writelog.put("eboot", out, STEPS_AT, advances(metrics, sheets), "letter steps")
    for at, (old, new) in PITCH_CODE.items():
        if out[at:at + 4 * len(old)] != struct.pack(f"<{len(old)}I", *old):
            raise ValueError(f"unexpected eboot bytes at {at:#x}")
        writelog.put("eboot", out, at, struct.pack(f"<{len(new)}I", *new), "proportional pitch")
    return out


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
