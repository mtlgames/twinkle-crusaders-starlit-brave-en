"""Phase 4. Compare the checked-in extraction to the verified dump, never a work/ cache."""
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import extract
import pjtext
from debug import pjadv


@pytest.fixture(scope="module")
def original():
    check_rom.check()
    return extract.originals()


@pytest.fixture(scope="module")
def docs(original):
    expected = extract.documents(*original)
    result = {}
    for name, entries in expected.items():
        rows = json.loads((extract.SCRIPT / (name + ".json")).read_text(encoding="utf-8"))
        assert len(rows) == len(entries), name
        for actual, wanted in zip(rows, entries):
            for field in ("id", "offset", "jp", "ptr", "size", "speaker"):
                assert actual.get(field) == wanted.get(field), (name, wanted["id"], field)
            if wanted["status"] == "data":
                assert actual["status"] == "data" and not actual["en"]
        result[name] = rows
    ids = [r["id"] for rows in result.values() for r in rows]
    assert len(set(ids)) == len(ids) == 3126
    return result


def test_pjadv_roundtrip(original, docs):
    text, scenario = original[:2]
    rows = [r for name, entries in docs.items() if name.startswith("pj_") for r in entries]
    assert len(rows) == 2959
    pool = bytearray(struct.pack("<12sI", b"PJADV_TF0001", len(rows)))
    ptrs = {}
    for i, row in enumerate(rows):
        assert row["id"] == str(i)
        assert row["offset"] == len(pool)
        assert row["ptr"]
        for at in row["ptr"]:
            assert at not in ptrs
            ptrs[at] = len(pool)
            assert struct.unpack_from("<I", scenario, at)[0] == len(pool)
        pool.extend(pjtext.JP.encode(row["jp"]) + b"\0\0")
    assert pool == text
    assert len(ptrs) == 6119
    assert pjtext.relocate(text, scenario) == (text, scenario)
    assert rows[2]["jp"] == "　"
    assert rows[61]["speaker"] == "シン"
    assert sum(r["jp"].count("\\s") for r in rows) == 32
    assert sum(r["jp"].count("\\{") for r in rows) == 4
    assert sum(r["jp"].count("\\n") for r in rows) == 3


def test_moved_targets(original):
    text, scenario = original[:2]
    moved, script = pjtext.relocate(text, scenario, rotate=True)
    before, after = dict(pjadv.strings(text)), dict(pjadv.strings(moved))
    assert len(before) == len(after) == 2959
    assert pjadv.labels(text, scenario) == pjadv.labels(moved, script)
    refs = list(pjtext.references(scenario))
    assert {target for _, target, _, _ in refs} == before.keys()
    assert Counter(role for _, _, role, _ in refs) == {
        "dialogue": 2973, "speaker": 2939, "label": 88, "mode_key": 11,
        "character_key": 49, "stage_key": 49, "digit": 10,
    }
    restored = bytearray(script)
    for at, old, _, _ in refs:
        new, = struct.unpack_from("<I", script, at)
        assert old != new and before[old] == after[new]
        struct.pack_into("<I", restored, at, old)
    assert restored == scenario  # no changes to nulls, jumps, or numerical lookalikes


def test_resize_and_bad_pointer(original):
    text, scenario = original[:2]
    pos, payload = pjadv.strings(text)[61]
    longer = payload + b"!"
    pool, script = pjtext.relocate(text, scenario, {pos: longer})
    assert len(pool) == len(text) + 1
    assert pjtext.relocate(pool, script, {pos: payload}) == (text, scenario)
    at, target, _, _ = next(pjtext.references(scenario))
    bad = bytearray(scenario)
    struct.pack_into("<I", bad, at, target + 1)
    with pytest.raises(ValueError, match="outside string starts"):
        list(pjtext.entries(text, bad))


def test_executable_and_title(original, docs):
    elf, sfo = original[2:4]
    rows = docs["eboot"]
    assert len(rows) == 163
    assert sum(len(row["ptr"]) for row in rows) == 47
    # Reconstruct every non-padding byte. The ranges exclude binary flags and tables.
    for lo, hi, box in extract.ELF_RANGES:
        data = bytearray(hi - lo)
        for row in rows:
            pos = row["offset"]
            if lo <= pos < hi:
                assert row["box"] == box
                value = pjtext.JP.encode(row["jp"])
                assert len(value) == row["size"] and elf[pos + len(value)] == 0
                data[pos - lo:pos - lo + len(value)] = value
                for at in row["ptr"]:
                    assert struct.unpack_from("<I", elf, at)[0] == pos + 0x08803FAC
        assert data == elf[lo:hi]
    # Independent, unmasked sweep over the entire ELF, including the code.
    kana = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){3,}"
    for m in re.finditer(kana, elf):
        assert any(r["offset"] <= m.start() and m.end() <= r["offset"] + r["size"] for r in rows)
    title, = docs["param"]
    start = title["offset"]
    assert title["jp"].encode("utf-8") + b"\0" == sfo[start:start + title["size"] + 1]


def test_battle(original, docs):
    files = original[4]
    assert len(files) == 54
    rows = docs["bv_sb002_nan1"]
    assert len(rows) == 3
    payloads = {r["offset"]: pjtext.JP.encode(r["jp"]) for r in rows}
    # Classify every non-ASCII line outside comments, including the other 53 lists.
    for name, data in files.items():
        for m in re.finditer(rb"[^\r\n]+", data):
            line = m[0].partition(b"//")[0].partition(b";")[0].strip()
            if line.isascii():
                continue
            if name.startswith("bv_"):
                assert name == extract.CAPTIONS
                at = m.start() + m[0].index("【".encode("cp932"))
                assert payloads.pop(at) == data[at:m.end()]
            elif not line.startswith(b"["):
                assert line.partition(b"=")[0].strip() in {
                    b"Assist", b"ChipSection", b"ExBonusUnisonPair", b"ExBonusUnisonPairRoot",
                    b"ExtraChara", b"Enemy", b"Friend",
                }, (name, line)
    assert not payloads


def test_dump_preserves_existing_translation(tmp_path):
    existing = tmp_path / "second.json"
    existing.write_text('[{"en":"Keep me"}]', encoding="utf-8")
    with pytest.raises(FileExistsError):
        extract.dump({"first": [], "second": []}, tmp_path)
    assert not (tmp_path / "first.json").exists()
    assert json.loads(existing.read_text(encoding="utf-8"))[0]["en"] == "Keep me"
