"""Checks on the release records and zip, without running an emulator or building the disc."""
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import release
import release_checks


def test_playtest_record_tracks_the_candidate_and_each_chapter():
    report = "ISO SHA-1 `abc`\n| 01 | 0005 | Start |\n| 02 | 0010 | Save |\n"
    chapters = ["01", "02"]
    check = release_checks.playtests
    assert not check(report, chapters, "abc")
    assert check(report, chapters, "def")
    assert check(report, chapters + ["03"], "abc")
    assert check(report + "| 02 | 0001 | Duplicate |\n", chapters, "abc")
    assert check(report.replace("0010", "0000"), chapters, "abc")


def test_zip_only_includes_verified_patch_and_filled_readme(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "ROOT", tmp_path)
    monkeypatch.setattr(release, "ORIGINAL", "clean.iso")
    monkeypatch.setattr(release, "BUILT", "built.iso")
    monkeypatch.setattr(release, "ZIP_README", "README.md")
    (tmp_path / "clean.iso").write_bytes(b"123456789")
    (tmp_path / "built.iso").write_bytes(b"abc")
    patch = tmp_path / "test.xdelta"
    patch.write_bytes(b"patch")
    dest = tmp_path / "test.zip"
    readme = tmp_path / "README.md"
    readme.write_text("{VERSION}\n{BASE}\n{PATCHED}", encoding="utf-8")
    release.make_zip([patch], dest, "1.0")
    with zipfile.ZipFile(dest) as z:
        assert z.namelist() == ["test.xdelta", "README.md"]
        assert z.read("test.xdelta") == patch.read_bytes()
        version, base, built = z.read("README.md").decode().splitlines()
        assert version == "1.0"
        assert "9 bytes, CRC32 CBF43926" in base
        assert "3 bytes, CRC32 352441C2" in built
    readme.write_text("{BAD_TOKEN}", encoding="utf-8")
    with pytest.raises(SystemExit, match="BAD_TOKEN"):
        release.make_zip([patch], dest, "1.0")
