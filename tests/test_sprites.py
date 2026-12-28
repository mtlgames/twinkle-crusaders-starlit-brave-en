"""Sprite records: packing round trip, index rebuild, and the edits of gfx/sprites.tsv."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build
import sprites

pytestmark = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


def test_records_round_trip():
    good, other = sprites.records()
    assert len(good) > 6300 and len(other) < 650
    source = {n.split(b"\0")[0].decode("ascii"): b for n, b in sprites.members(sprites.archive()[1])[0]}
    for name, (_, raw) in good.items():
        packed = sprites.pack(raw)
        assert sprites.unpack(packed) == raw
        if source[name][0] == 0xA8:
            assert packed == source[name], name


def test_rebuild_without_edits_is_identical():
    data = sprites.archive()[1]
    assert sprites.rebuild(data, {}) == data


def test_buttons_follow_their_pictures():
    edits, good = sprites.edited(), sprites.records()[0]
    raw = {n: edits.get(n, r) for n, (_, r) in good.items()}
    moved = [n for n in edits if "BASE" in n and n.replace("BASE", "BTN") in good]
    assert moved
    for name in moved:
        button = raw[name.replace("BASE", "BTN")]
        assert button[sprites.POS:sprites.POS + 8] == raw[name][sprites.POS:sprites.POS + 8], name
        assert button[sprites.BOX:sprites.BOX + 8] == raw[name][sprites.CELL + 8:sprites.CELL + 16], name


def test_animations_follow_their_pictures():
    data = sprites.archive("AnmARC.bin")[1]
    source = {n.split(b"\0")[0].decode("ascii"): sprites.unpack(b) for n, b in sprites.members(data)[0]}
    assert all(raw[:3] == b"ANM" for raw in source.values())
    new = sprites.animated(sprites.edited())
    assert len(new) == 9 + len(sprites.WIPE_WIDTH)
    for name, raw in new.items():
        assert len(raw) == len(source[name]) and sprites.unpack(sprites.pack(raw)) == raw
        words = {i // 4 for i in range(len(raw)) if raw[i] != source[name][i]}
        assert words == {9} if name in sprites.WIPE_WIDTH else 3 <= len(words) <= 12, name


def test_location_plates_are_uncovered_in_full():
    """Places and times: the strip the wipe uncovers holds the whole cell, on the left ("yusei Academy") and on the right
    ("Early Morn")."""
    plates = sprites.wipes()
    assert len(plates) == 48
    for name, first, end, width in plates:
        assert first <= 0 and width < end, name
        if name.startswith("SYS_PL_TIME"):
            assert first == 0, name


def test_edits_change_only_their_record():
    edits = sprites.edited()
    data = sprites.archive()[1]
    before, after = dict(sprites.members(data)[0]), dict(sprites.members(sprites.rebuild(data, edits))[0])
    changed = {n.split(b"\0")[0].decode("ascii") for n in before if before[n] != after[n]}
    assert changed <= set(edits)
