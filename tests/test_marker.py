"""Marker gate invariants independent of the live emulator run."""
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
    arc = cpk.Archive(next(extract.disc_files(pjadv.CPK)))
    abc, tex = (crilayla.decompress(arc.read(i)) for i in (68, 69))
    count_at = 26 + 2 * struct.unpack_from("<H", abc, 20)[0]

    def columns(sheet, char):
        """(ink columns, drawn columns) of a letter, from its cell's left edge."""
        i, = struct.unpack_from("<H", abc, 22 + 2 * ord(char))
        x0, y0, x1, y1, offset, *_ = struct.unpack_from("<9H", abc, count_at + 4 + 18 * i)
        dots = [(x, sheet[64 + y * 256 + x // 2] >> x % 2 * 4 & 15) for y in range(y0, y1) for x in range(x0, x1)]
        return {x - x0 + offset for x, v in dots if v == 15}, {x - x0 + offset for x, v in dots if v != 14}

    def covered(sheet):
        shapes = {c: columns(sheet, c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,!?"}
        return {a + b for a, (ink, _) in shapes.items() for b, (_, drawn) in shapes.items()
                if ink & {x + 7 for x in drawn}}

    assert {"Ry", "By"} <= covered(tex)
    assert covered(engine.letter_edges(abc, tex)) == set()


def test_calendar_modes():
    _, scenario = pjadv.scripts(marker.build.ISO)
    modes = [(op, args[-1]) for _, op, args in pjadv.records(scenario)
             if op in ("060301", "070301", "080301")]
    assert modes == [("070301", 110), ("080301", 121)]
