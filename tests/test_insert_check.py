"""Phase 7's gate: what it must refuse, on the game's own script (negative cases made in memory)."""
import json
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import engine
import extract
import insert_check
import jp_scan
import pjtext
import verify
from debug import pjadv

pytestmark = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def built():
    """(story rows, original textdata, original scenario, translated textdata, translated scenario)"""
    rows = [row for path in extract.SCRIPT.glob("pj_*.json") for row in json.loads(path.read_text(encoding="utf-8"))]
    rows.sort(key=lambda row: int(row["id"]))
    textdata, scenario = pjadv.scripts(build.ISO)
    edits = {row["offset"]: verify.payload(row) for row in rows if row["status"] != "data"}
    new_textdata, new_scenario = pjtext.relocate(textdata, scenario, edits)
    elf = extract.executable(build.read(extract.EBOOT)[extract.EBOOT])
    return rows, textdata, scenario, new_textdata, engine.backlog(elf, new_scenario)[1]


def test_translated_script_passes(built):
    assert verify.script(*built) == []


def test_pointer_one_byte_off(built):
    rows, *original, textdata, scenario = built
    assert 0x8DD0 in rows[61]["ptr"]
    bad = bytearray(scenario)
    at, = struct.unpack_from("<I", bad, 0x8DD0)
    struct.pack_into("<I", bad, 0x8DD0, at + 1)  # skips the opening quote
    problem, = verify.script(rows, *original, textdata, bytes(bad))
    assert "0x8dd0" in problem and "pointer of string 61" in problem


def test_wrong_string_and_stray_byte(built):
    rows, *original, textdata, scenario = built
    text = bytearray(textdata)
    text[pjadv.strings(textdata)[61][0]] ^= 1
    assert verify.script(rows, *original, bytes(text), scenario) == ["textdata: string 61 is not its source"]
    bad = bytearray(scenario)
    bad[0x1560] ^= 1
    assert "no pointer owns" in verify.script(rows, *original, textdata, bytes(bad))[0]


def test_unlogged_and_overwritten_bytes():
    writes = [(2, b"\x02\x03", b"ab", "text")]
    old = bytes(range(8))
    good = old[:2] + b"ab" + old[4:]
    assert verify.logged("x", old, good, writes) == []
    assert verify.logged("x", old, good[:7] + b"z", writes)  # no write behind it
    assert verify.logged("x", old, old[:2] + b"az" + old[4:], writes)  # overwritten later
    assert verify.logged("x", old, good + b"\xff", writes)  # grew without a write


def test_new_japanese_and_indented_polish_task():
    found = [("textdata", "1", "フリ"), ("textdata", "99", "こんにちは")]
    assert len(jp_scan.problems(found, {found[0]: "key"})) == 1
    assert len(jp_scan.problems(found[:1], {found[0]: "key", found[1]: "gone"})) == 1
    assert insert_check.open_polish("- [x] a\n  - [ ] b\n- [ ] c") == ["  - [ ] b", "- [ ] c"]
