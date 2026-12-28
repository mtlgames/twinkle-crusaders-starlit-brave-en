"""pixcheck.py: every story shot against its line, drawn from the font with the proportional steps. Half a minute.

    python -X utf8 tools/pixcheck.py [--shots work/qa/story_en] [--iso build/twinkle_en.iso]

Each white pixel of each letter must be where engine.advances() puts it, also behind an inline icon (\\s01-\\s04, 14 px).
It does not look at the icons, the speaker's name or pixels that should not be there: the visual review does. Lists the
shots with missing pixels, exit 1 if there are any. A shout that closes by itself can be shot too late: view that string
id with `warp.py view`."""
import argparse
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import engine
import extract
import pjadv

LEFT, TOP, ROW = 50, 191, 21    # the pen at the first letter, the glyph cell's top, the rows' distance (fitted on 8 shots)
ICON = 14


def glyphs():
    """({ASCII code: white pixels from the pen}, pen steps)"""
    _, _, metrics, sheets = engine.font(next(extract.disc_files(pjadv.CPK)))
    even, steps = engine.bearings(metrics, sheets), engine.advances(metrics, sheets)
    count_at = 26 + 2 * struct.unpack_from("<H", even, 20)[0]
    out = {}
    for c in range(33, 127):
        i, = struct.unpack_from("<H", even, 22 + 2 * c)
        x0, y0, x1, y1, off, *_, page = struct.unpack_from("<9H", even, count_at + 4 + 18 * i)
        out[c] = [(x - x0 + off, y - y0) for y in range(y0, y1) for x in range(x0, x1)
                  if sheets[page][64 + y * 256 + x // 2] >> x % 2 * 4 & 15 == 15]
    return out, steps


def expected(text, font, steps):
    """The white pixels of a line's letters on the screen."""
    dots = set()
    for r, line in enumerate(text.split(b"\\n")):
        x = LEFT
        for part in re.split(rb"(\\s0[1-4])", line):
            if part.startswith(b"\\s0"):
                x += ICON
                continue
            for c in part:
                dots |= {(x + u, TOP + r * ROW + v) for u, v in font.get(c, ())}
                x += steps[c]
    return dots


def missing(job):
    path, dots = job
    white = np.asarray(Image.open(path).convert("RGB")).min(axis=2) >= 215
    return path, sum(not white[y, x] for x, y in dots), len(dots)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shots", type=Path, default=ROOT / "work/qa/story_en")
    ap.add_argument("--iso", type=Path, default=ROOT / "build/twinkle_en.iso")
    a = ap.parse_args()
    font, steps = glyphs()
    table = pjadv.strings(pjadv.scripts(a.iso)[0])
    jobs = [(p, expected(table[int(p.stem[-5:])][1], font, steps)) for p in sorted(a.shots.glob("*/??????_?????.png"))]
    if not jobs:
        sys.exit(f"no shots in {a.shots}")
    with ProcessPoolExecutor(3) as pool:
        bad = [g for g in pool.map(missing, jobs, chunksize=50) if g[1]]
    print(f"{len(jobs)} shots, {len(jobs) - len(bad)} exact")
    for path, n, total in bad:
        print(f"  {path.parent.name}/{path.name}: {n} of {total} pixels missing")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
