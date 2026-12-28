"""The dump's file listing: the game data the build will patch is where the notes say it is."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import iso9660


@pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")
def test_listing_has_the_game_archives():
    with open(build.ISO, "rb") as f:
        files = {path: size for path, _, size, _ in iso9660.listing(f)}
    assert files["/PSP_GAME/SYSDIR/EBOOT.BIN"] == 1700864
    for name in ("BATTLE", "GAMEINIT", "GRAPHIC", "KCARD"):
        assert f"/PSP_GAME/USRDIR/DISK2/{name}.CPK" in files


def test_replacements_name_disc_files():
    assert all(p.startswith("/PSP_GAME/") and isinstance(d, bytes) for p, d in build.replacements().items())
