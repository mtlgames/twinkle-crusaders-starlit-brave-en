"""jp_scan.py: Japanese left in the built disc, which the script lint can't see (rows marked data are never built).

    python -X utf8 tools/jp_scan.py [ISO] [--list]     ISO: default build/twinkle_en.iso

Runs the skill's jp_left.py twice (ordinary, and `--kanji-runs --min 2`) over the decrypted executable, the joined
textdata (slot targets taken from the built scenario) and the decoded voice lists of BATTLE.CPK. Every hit must be
listed, with a reason, in docs/jp-known.tsv (file, where, text); a new hit and a listed one that is gone both fail.
--list prints the hits in that file's form, unexplained ones with an empty reason.
Not scanned: scenario (compared byte for byte by verify.py), NG_WORD.txt (banned names, never drawn) and the two
Unicode conversion tables."""
import argparse
import bisect
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import extract
import pjtext
from debug import pjadv
from skill import SKILL

KNOWN = ROOT / "docs/jp-known.tsv"
WORK = ROOT / "work/check/jp"
RUN = re.compile(r"^0x([0-9A-F]+) +(\d+)B  (.*?)(?:  <- 0x[0-9A-F]+(?: \+\d+)?)?$")
SPACED = re.compile(r"^0x([0-9A-F]+) spaced, every (\d+)B  (.*)$")


def jp_left(path, *options):
    """[(offset, text)] of every run jp_left.py reports."""
    done = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/jp_left.py"), str(path), "--sjis",
                           "--limit", "0", *options], capture_output=True, encoding="utf-8")
    lines = done.stdout.splitlines()
    if done.returncode not in (0, 1) or not lines or "Japanese runs" not in lines[-1]:
        raise RuntimeError(f"jp_left.py failed on {path.name}: {done.stderr[-500:]}")
    out = []
    for line in lines[:-1]:
        if m := SPACED.match(line):
            out.append((int(m[1], 16), f"every {m[2]}B: {m[3]}"))
        elif m := RUN.match(line):
            out.append((int(m[1], 16), m[3]))
        else:
            raise RuntimeError(f"unreadable jp_left.py line: {line!r}")
    return out


def scan(path, *options):
    """Both passes, as a sorted list without repeats."""
    return sorted(set(jp_left(path, *options)) | set(jp_left(path, *options, "--kanji-runs", "--min", "2")))


def targets(iso):
    """(name, bytes, extra options, offset -> where) of every file to scan."""
    eboot, battle = (build.read(p, iso=iso)[p] for p in (extract.EBOOT, extract.BATTLE))
    yield "eboot", extract.executable(eboot), [], lambda at: f"0x{at:06x}"

    textdata, scenario = pjadv.scripts(iso)
    starts = [at for at, _ in pjadv.strings(textdata)]
    slots = WORK / "textdata.slots"
    slots.write_text("".join(f"{at:X} {target:X}\n" for at, target, _, _ in pjtext.references(scenario)), encoding="ascii")
    yield "textdata", textdata, ["--slots", str(slots)], lambda at: str(bisect.bisect_right(starts, at) - 1)

    for name, data in sorted(extract.battle_files(battle)):
        yield name, uncommented(data), [], lambda at: f"0x{at:06x}"


def uncommented(data):
    """A voice list with its // and ; comments blanked, offsets unchanged. The engine reads no comment; a note that
    lacks its marker (Nanaka's three) stays in the scan."""
    return re.sub(rb"(?://|;)[^\r\n]*", lambda m: b" " * len(m[0]), data)


def hits(iso):
    """[(file, where, text)] in file order."""
    WORK.mkdir(parents=True, exist_ok=True)
    out = []
    for name, data, options, where in targets(iso):
        path = WORK / f"{name}.bin"
        path.write_bytes(data)
        out += [(name, where(at), text) for at, text in scan(path, *options)]
    return out


def known():
    """{(file, where, text): reason}."""
    out = {}
    for line in KNOWN.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, where, text, reason = line.split("\t")
            if not reason:
                raise ValueError(f"{KNOWN.name}: no reason for {name} {where} {text}")
            if (name, where, text) in out:
                raise ValueError(f"{KNOWN.name}: {name} {where} {text} is listed twice")
            out[name, where, text] = reason
    return out


def problems(found, reasons):
    return ([f"Japanese not in docs/jp-known.tsv: {' | '.join(h)}" for h in found if h not in reasons]
            + [f"listed in docs/jp-known.tsv but gone: {' | '.join(k)}" for k in reasons if k not in set(found)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso", nargs="?", default=str(build.OUT))
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    found = hits(Path(a.iso))
    reasons = known() if KNOWN.exists() else {}
    if a.list:
        for h in found:
            print(*h, reasons.get(h, ""), sep="\t")
        return 0
    bad = problems(found, reasons)
    print(f"japanese: {len(found)} known runs, {len(bad)} problems", *bad[:30], sep="\n  ")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
