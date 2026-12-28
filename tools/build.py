"""build.py: build the English ISO from the clean dump.

    python -X utf8 tools/build.py [--out build/twinkle_en.iso]

Checks the dump against rom.sha1, collects the replaced disc files and patches them into a copy of the ISO.
replacements() is empty until the insertion code exists, so the output is still a copy of the original."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import iso9660

ISO = ROOT / "rom" / "Twinkle Crusaders - Starlit Brave.iso"
OUT = ROOT / "build" / "twinkle_en.iso"


def replacements():
    """{disc path: bytes} of every file the translation changes."""
    return {}


def build(out=OUT):
    check_rom.check()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    iso9660.patch(str(ISO), str(out), replacements())
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(OUT))
    out = build(ap.parse_args().out)
    print(f"built {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
