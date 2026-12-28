"""English engine changes used by both the marker and translation builds."""
import struct
import tempfile
from pathlib import Path

import pyeboot

import cpk
import crilayla
import extract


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
    count_at = 26 + 2 * struct.unpack_from("<H", abc, 20)[0]
    count, = struct.unpack_from("<I", abc, count_at)
    if len(abc) != count_at + 4 + 18 * count or count != 1511 or len(tex) != 131200:
        raise ValueError("unexpected sulakyapi12 layout")
    for i, (char, rows) in enumerate(GLYPHS.items()):
        x, y = 100 + 12 * i, 461
        at = 22 + ord(char) * 2
        if abc[at:at + 2] != bytes(2):
            raise ValueError(f"glyph already present: {char}")
        struct.pack_into("<H", abc, at, count + i)
        abc.extend(struct.pack("<9H", x, y, x + 9, y + 19, 1, 9, 1, 0, 1))
        dots = {(u + 2, v + 5) for v, bits in enumerate(rows) for u in range(5) if bits & (16 >> u)}
        for u in range(9):
            for v in range(19):
                addr = 64 + (y + v) * 256 + (x + u) // 2
                shift = (x + u) % 2 * 4
                if tex[addr] >> shift & 15 != 14:
                    raise ValueError("font extension overlaps existing ink")
                if any(abs(dx - u) <= 2 and abs(dy - v) <= 2 for dx, dy in dots):
                    ink = 15 if (u, v) in dots else 13
                    tex[addr] = (tex[addr] & ~(15 << shift)) | (ink << shift)
    struct.pack_into("<I", abc, count_at, count + len(GLYPHS))
    return bytes(abc), bytes(tex)


def with_font(gameinit):
    arc = cpk.Archive(gameinit)
    ids = {e.name: i for i, e in enumerate(arc.entries) if e.dir == "font/sulakyapi12"}
    files = [ids[name] for name in ("abc.w_abc", "font12_1.tm2")]
    edited = punctuation(*(crilayla.decompress(arc.read(i)) for i in files))
    return arc.rebuild(dict(zip(files, edited)))


def disc_archives(elf):
    """Pass a null install filename to the mount routine for the three translated archives."""
    result = bytearray(elf)
    for at, imm in [(0x88824, 0x3cb4), (0x88910, 0x3ccc), (0x88978, 0x3ce4)]:
        if struct.unpack_from("<II", result, at) != (0x24c60000 | imm, 0x0e2418f1):
            raise ValueError(f"unexpected mount at {at:#x}")
        struct.pack_into("<I", result, at, 0x00003021)  # addu a2, zero, zero
    return result


def english_dialogs(elf):
    """The original dialog builder inserts U+2122 at hard-coded Japanese offsets."""
    result = bytearray(elf)
    for at, count in [(0x109384, 1), (0x109428, 1), (0x109524, 1), (0x109a8c, 2), (0x109af4, 1)]:
        if struct.unpack_from("<I", result, at)[0] != 0x24110000 | count:
            raise ValueError(f"unexpected dialog fixup at {at:#x}")
        struct.pack_into("<I", result, at, 0x24110000)  # addiu s1, zero, 0
    return result


def sign(elf):
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in.elf", Path(tmp) / "out.bin"
        src.write_bytes(elf)
        pyeboot.sign(str(src), str(dst), "1")
        result = dst.read_bytes()
        if not result.startswith(b"~PSP") or extract.executable(result) != elf:
            raise ValueError("EBOOT signing failed readback")
        return result
