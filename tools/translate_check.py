"""translate_check.py: phase 6's done-when, one command (docs/status.json).

    python -X utf8 tools/translate_check.py

1. every line has English that passes the batch checks (batches.py lint)
2. every batch was reviewed, and no Critical/Important item of a review is open (work/review/open.tsv is empty)
3. every chapter has a current story-pass verdict (qa_gate.py check)
4. every row of the graphics-text survey is redrawn or kept with a reason (gfx.py check)
5. the art outside the textures (opening movie, XMB images) is built in English and keeps its layout"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def reviews():
    """Batches without a review report, and findings listed as open."""
    folder = ROOT / "work/review"
    seen = set()
    for report in folder.glob("b???.md"):
        hashes = folder / f"{report.stem}.txt.hashes"
        if report.stat().st_size and hashes.exists():
            seen |= {line.split("\t")[0] for line in hashes.read_text(encoding="utf-8").splitlines()}
    want = {line.split("\t")[0] for p in (ROOT / "work/tl").glob("b???.tsv")
            for line in p.read_text(encoding="utf-8").splitlines() if line}
    bad = [f"{len(want - seen)} lines in no reviewed batch: {sorted(want - seen)[:5]}"] if want - seen else []
    if not want:
        bad.append("no batches in work/tl")
    still = folder / "open.tsv"
    if still.exists():
        bad += [f"open finding: {line}" for line in still.read_text(encoding="utf-8").splitlines() if line.strip()]
    return bad


def other_art():
    import build
    import movie
    import pmf
    import xmb
    disc = build.read(build.MOVIE, *xmb.PATHS)
    old = disc[build.MOVIE]
    new = movie.english(old)
    bad = ["the opening movie is unchanged"] if new == old else pmf.problems(old, new)
    for path, data in xmb.images(disc).items():
        if data == disc[path] or data[:4] != b"\x89PNG":
            bad.append(f"{path} is unchanged or no PNG")
    return bad


def main():
    failed = []
    for name, args in (("text", ["tools/batches.py", "lint"]),
                       ("story pass", ["tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv",
                                       "work/qa/story/verdicts"]),
                       ("graphics", ["tools/gfx.py", "check"])):
        code = subprocess.call([sys.executable, "-X", "utf8", *args], cwd=ROOT)
        print(f"{name}: exit {code}", flush=True)
        failed += [name] * bool(code)
    for name, check in (("reviews", reviews), ("other art", other_art)):
        bad = check()
        print(f"{name}: {len(bad)} problems", *bad, sep="\n  ", flush=True)
        failed += [name] * bool(bad)
    print("FAILED: " + ", ".join(failed) if failed else "phase 6 holds")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
