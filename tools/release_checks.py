"""Release-only checks on the disc and the evidence from this build's tours."""
import argparse
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import build
import extract
import insert_check
import movie
import pmf
import tour
from debug import pjadv

ROOT = build.ROOT
QA = ROOT / "work/qa"


def textcover():
    """Convert the PSP tour's observed message PCs into textdata offsets for textcover.py.

    No Lua read hook on PSP. tour.py names each shot after the record actually reached.
    Read both pointers from that record in the built scenario. qa_check covers the ELF and SFO.
    """
    with build.OUT.open("rb") as f:
        stamp = hashlib.file_digest(f, "sha1").hexdigest()
    shots = QA / "story_en"
    if (shots / "build.sha1").read_text().strip() != stamp + " complete":
        sys.exit("story tour missing or stale")
    text, scenario = pjadv.scripts(build.OUT)
    table = pjadv.strings(text)
    wanted = [int(row["id"]) for row in insert_check.rows()
              if row["id"].isdecimal() and row["status"] != "data"]
    pointers = {pc: args[1:3] for pc, op, args in pjadv.records(scenario) if op == tour.MESSAGE}
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        strings = folder / "strings.tsv"
        strings.write_text("".join(f"{i}\t{table[i][0]:x}\n" for i in wanted), encoding="ascii")
        with (folder / "log.txt").open("w", encoding="utf-8") as log:
            for part, messages in tour.parts(tour.messages(build.OUT)).items():
                for _, pc, i, _ in messages:
                    shot = shots / part / f"{pc:06x}_{i:05d}.png"
                    if not shot.is_file() or not shot.stat().st_size:
                        sys.exit(f"missing message shot: {shot}")
                    for offset in pointers[pc]:
                        if offset:
                            print(f"TEXT {offset:x} {shot.name}", file=log)
        return subprocess.call([sys.executable, "-X", "utf8", "tools/skill.py", "textcover.py", folder, strings],
                               cwd=ROOT)


def movie_checks(old, new):
    """Only video groups containing translated art may be re-encoded. Check the clocks and audio too."""
    errors = pmf.problems(old, new)
    if errors:
        return errors
    before, after = pmf.packs(old), pmf.packs(new)
    ranges = [(start, end) for start, end, _ in movie.shots(None)]
    first = changed = 0
    for a, b, count in pmf.gops(before):
        drawn = any(start < first + count and end >= first for start, end in ranges)
        if (before[a:b] != after[a:b]) != drawn:
            errors.append(f"unexpected movie edit or missing translation at frame {first}")
        first += count
        changed += drawn
    print(f"opening: {changed}/{len(pmf.gops(before))} groups with translated art, {first} frames")
    return errors


def playtests(report, chapters, sha1):
    if f"ISO SHA-1 `{sha1}`" not in report:
        return ["no playtest record for this ISO"]
    tested = re.findall(r"^\| (\d\d) \| (\d{4}) \| .+ \|$", report, re.M)
    if not chapters or [n for n, step in tested if int(step)] != chapters:
        return ["missing or duplicate playtest chapter in docs/bugs.md"]
    return []


def candidate():
    # The warp lives in the host debugger. The release build uses only the changes allowed by
    # insert_check.executable. Also compare the EBOOT directly against the non-debug, signed encoder.
    files = build.read(extract.EBOOT, build.MOVIE, iso=build.OUT)
    eboot = files[extract.EBOOT]
    if not eboot.startswith(b"~PSP") or eboot != build.text(False)[extract.EBOOT]:
        sys.exit("EBOOT differs from the signed production build")
    errors = movie_checks(build.read(build.MOVIE)[build.MOVIE], files[build.MOVIE])
    chapters = [line.split("_", 1)[0] for line in (QA / "story/manifest.tsv").read_text().splitlines() if line]
    with build.OUT.open("rb") as f:
        sha1 = hashlib.file_digest(f, "sha1").hexdigest()
    errors += playtests((ROOT / "docs/bugs.md").read_text(encoding="utf-8"), chapters, sha1)
    if errors:
        sys.exit("\n".join(errors))
    print(f"signed production EBOOT, {len(chapters)} chapters playtested on {sha1}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("check", choices=["textcover", "candidate"])
    sys.exit({"textcover": textcover, "candidate": candidate}[parser.parse_args().check]())
