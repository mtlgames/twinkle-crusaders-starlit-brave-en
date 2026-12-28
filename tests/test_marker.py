"""Marker gate invariants independent of the live emulator run."""
import faulthandler
import struct
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import cpk
import crilayla
import engine
import extract
import marker
import pjtext
import windows_text as layout
from debug import pjadv


def test_coverage_and_slots(tmp_path):
    rows = list(marker.entries())
    assert len(rows) == 3126
    assert all((r["status"] == "data") == (r["box"] in pjtext.DATA) for r in rows)
    marked = [r for r in rows if r["status"] != "data"]
    assert len(marked) == 2865
    assert len({marker.marker(r) for r in marked}) == len(marked)
    path = tmp_path / "text.tsv"
    layout.export(rows, marker.marker, path)
    table = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    assert all(len(line) == 4 for line in table)
    assert Counter(line[1] for line in table) == {
        "dialogue": 2261, "tutorial": 521, "speaker": 31, "prompt": 21,
        "input_prompt": 2, "dialog": 50, "greeting": 1,
    }
    assert {line[0].partition("#")[0] for line in table} == {
        r["id"] for r in marked if r["box"] not in layout.METADATA
    }


def test_word_breaks_and_cursor():
    line = "W" * 50
    text = line + " " + line + " " + "x" * 47 + r"\s01"
    assert layout.wrap(text, "dialogue") == text.replace(" ", r"\n")
    row = {"id": "63", "jp": "", "speaker": "Shin", "box": "dialogue"}
    layout.check_fit(row, layout.wrap(text, "dialogue"))
    with pytest.raises(ValueError):
        layout.wrap(text + "!", "dialogue")
    with pytest.raises(ValueError):
        layout.check_fit(row, r"A\nB\nC\nD")
    with pytest.raises(ValueError):
        layout.wrap("X" * 51, "prompt")
    with pytest.raises(ValueError):
        layout.check_fit(dict(row, box="dialog", jp="%d"), "Space: %s")


def test_font_extension():
    arc = cpk.Archive(next(extract.disc_files(pjadv.CPK)))
    abc, tex = (crilayla.decompress(arc.read(i)) for i in (68, 70))
    new, texture = engine.punctuation(abc, tex)
    assert new[119304:len(abc)] == abc[119304:]
    assert len(tex) == len(texture) and tex != texture
    for code in range(32, 127):
        off = 22 + 2 * code
        old, = struct.unpack_from("<H", abc, off)
        glyph, = struct.unpack_from("<H", new, off)
        if old:
            assert glyph == old
        else:
            assert chr(code) in engine.GLYPHS and 1511 <= glyph < 1520


def test_no_letter_covers_the_one_before():
    _, _, metrics, sheets = engine.font(next(extract.disc_files(pjadv.CPK)))
    count_at = 26 + 2 * struct.unpack_from("<H", metrics, 20)[0]
    signs = [chr(c) for c in range(33, 127)]

    def columns(abc, char):
        """(ink columns, drawn columns) of a letter, from the pen."""
        i, = struct.unpack_from("<H", abc, 22 + 2 * ord(char))
        x0, y0, x1, y1, offset, *_, page = struct.unpack_from("<9H", abc, count_at + 4 + 18 * i)
        dots = [(x, sheets[page][64 + y * 256 + x // 2] >> x % 2 * 4 & 15) for y in range(y0, y1) for x in range(x0, x1)]
        return {x - x0 + offset for x, v in dots if v == 15}, {x - x0 + offset for x, v in dots if v != 14}

    def covered(abc, steps):
        shapes = {c: columns(abc, c) for c in signs}
        return {a + b for a, (ink, _) in shapes.items() for b, (_, drawn) in shapes.items()
                if ink & {x + steps[ord(a)] for x in drawn}}

    steps = engine.advances(metrics, sheets)
    even = engine.bearings(metrics, sheets)
    assert {"Ry", "By"} <= covered(metrics, [7] * 128)  # the original's cells: "Ryusei" read "Fyusei"
    assert covered(even, steps) == set()
    # the same gap between every two letters, i and l included
    ink = {c: columns(even, c)[0] for c in signs}
    assert {min(ink[b]) + steps[ord(a)] - max(ink[a]) - 1 for a in signs for b in signs} == {engine.GAP}


def test_proportional_lines_fit_the_measured_boxes():
    """docs/boxes.tsv was measured with 7 px a letter: no line may be wider than its letters were then."""
    _, _, metrics, sheets = engine.font(next(extract.disc_files(pjadv.CPK)))
    steps = engine.advances(metrics, sheets)
    for row in marker.entries():
        if row["status"] == "data" or layout.group(row) not in ("dialogue", "tutorial", "prompt", "speaker", "greeting"):
            continue
        for line, limit in zip(layout.visible(layout.final(row)).split("\n"), layout.LINES[layout.group(row)]):
            assert sum(steps[ord(c)] for c in line) <= 7 * limit, row["id"]


def test_text_width_routine():
    """The patched routine itself, run on a CPU: letters by the table, a Shift-JIS pair and an icon (nn FF) 14 px each."""
    unicorn = pytest.importorskip("unicorn")
    from unicorn import mips_const as reg
    faulthandler.disable()  # on Windows it prints a stack for memory exceptions that unicorn handles itself
    _, _, metrics, sheets = engine.font(next(extract.disc_files(pjadv.CPK)))
    steps = engine.advances(metrics, sheets)
    base, text, stop, table = 0x8822000, 0x8830000, 0x8831000, engine.STEPS_AT + 0x8803FAC
    code = struct.pack(f"<{len(engine.PITCH_CODE[0x1EB80][1])}I", *engine.PITCH_CODE[0x1EB80][1])

    def width(data):
        cpu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(base, 0x10000)
        cpu.mem_write(table, bytes(steps))
        cpu.mem_write(0x1EB80 + 0x8803FAC, code)
        cpu.mem_write(text, data)
        cpu.reg_write(reg.UC_MIPS_REG_CP0_STATUS, cpu.reg_read(reg.UC_MIPS_REG_CP0_STATUS) | 1 << 29)  # FPU on
        for name, value in (("T3", text), ("T2", len(data)), ("RA", stop), ("F0", 0x40E00000)):  # pitch 7.0
            cpu.reg_write(getattr(reg, f"UC_MIPS_REG_{name}"), value)
        cpu.emu_start(0x1EB80 + 0x8803FAC, stop, count=10000)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) == stop
        return cpu.reg_read(reg.UC_MIPS_REG_V1)

    word = sum(steps[c] for c in b"illicit")
    assert width(b"") == 0
    assert width(b"illicit") == word
    for icon in range(1, 5):
        assert width(b"illicit" + bytes((icon, 0xFF)) + b"illicit") == 2 * word + 14
    assert width("ハill".encode("cp932")) == 14 + sum(steps[c] for c in b"ill")


def test_calendar_modes():
    _, scenario = pjadv.scripts(marker.build.ISO)
    modes = [(op, args[-1]) for _, op, args in pjadv.records(scenario)
             if op in ("060301", "070301", "080301")]
    assert modes == [("070301", 110), ("080301", 121)]
