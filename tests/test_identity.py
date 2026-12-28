"""Rebuild the four editable archives from the verified dump and compare the entire disc."""
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import check_rom
import cpk
import iso9660
import pjchunks

DISK = "/PSP_GAME/USRDIR/DISK2/"
ARCHIVES = {"BATTLE": 2913, "GAMEINIT": 152, "GRAPHIC": 2648, "KCARD": 191}
JOINED = {"scenario.bin": 836484, "textdata.bin": 136410, "filename.bin": 191936}


@pytest.fixture(scope="module")
def disc():
    check_rom.check()
    with build.ISO.open("rb") as f:
        files = {p: (lba, n) for p, lba, n, _ in iso9660.listing(f)}

        def read_archive(name):
            lba, length = files[DISK + name + ".CPK"]
            f.seek(lba * 2048)
            return cpk.Archive(f.read(length))

        yield read_archive


def compare(original, rebuilt, label):
    if original != rebuilt:
        offset = next((i for i, pair in enumerate(zip(original, rebuilt)) if pair[0] != pair[1]),
                      min(len(original), len(rebuilt)))
        pytest.fail(f"{label} differs at +{offset:#x} (sizes {len(original)} and {len(rebuilt)})")


def test_identity(disc):
    replacements = {}
    for name, count in ARCHIVES.items():
        archive = disc(name)
        assert len(archive.entries) == count
        members = {}
        if name == "GAMEINIT":
            for i, e in enumerate(archive.entries):
                if e.dir == "scenario" and e.name in JOINED:
                    original = archive.read(i)
                    raw = pjchunks.joined(original)
                    assert len(raw) == JOINED[e.name]
                    members[i] = pjchunks.repack(original, raw)
                    compare(original, members[i], e.name)
            assert sorted(archive.entries[i].name for i in members) == sorted(JOINED)
        rebuilt = archive.rebuild(members)
        compare(archive.data, rebuilt, name)
        replacements[DISK + name + ".CPK"] = rebuilt

    # Keep the gigabyte-sized test image out of both build/ and pytest's retained temp directories.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "identity.iso"
        iso9660.patch(build.ISO, out, replacements)
        with build.ISO.open("rb") as source, out.open("rb") as result:
            while True:
                offset = source.tell()
                block = source.read(1024 * 1024)
                compare(block, result.read(1024 * 1024), f"ISO block {offset:#x}")
                if not block:
                    break


def test_edited_chunks(disc):
    archive = disc("GAMEINIT")
    i = next(i for i, e in enumerate(archive.entries) if e.name == "textdata.bin")
    original = archive.read(i)
    raw = pjchunks.joined(original)
    for edited in (raw[:8192], raw[:8191] + b"AB" + raw[8193:] + bytes(8192)):
        packed = pjchunks.repack(original, edited)
        assert pjchunks.joined(packed) == edited


@pytest.mark.parametrize("name", ["GAMEINIT", "KCARD"])
def test_growing_member_moves_following_data(disc, name):
    before = disc(name)
    first = min(range(len(before.entries)), key=lambda i: before.entries[i].off)
    larger = before.read(first) + bytes(2048)
    after = cpk.Archive(before.rebuild({first: larger}))
    assert len(after.entries) == len(before.entries)
    for i, e in enumerate(before.entries):
        if i == first:
            assert after.entries[i].size == after.entries[i].csize == len(larger)
            assert after.read(i) == larger
        else:
            assert after.entries[i].off == e.off + 2048
            compare(before.read(i), after.read(i), e.name)
    for field in ("TocOffset", "GtocOffset", "EtocOffset"):
        old = before.header.rows[0].get(field)
        if old:
            new = after.header.rows[0][field]
            assert new == old + (2048 if name == "KCARD" else 0)
            assert after.data[new:new + 4] == before.data[old:old + 4]
