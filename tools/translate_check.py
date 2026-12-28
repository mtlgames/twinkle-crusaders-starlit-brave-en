"""translate_check.py: phase 6's done-when, one command (docs/status.json).

    python -X utf8 tools/translate_check.py

1. every line has English that passes the batch checks (batches.py lint)
2. every batch was reviewed, and every Critical/Important finding of a review has a valid disposition in
   docs/review-findings.tsv (findings.py)
3. every chapter has a current story-pass verdict (qa_gate.py check), given on the text the script holds now
4. every row of the graphics-text survey is redrawn or kept with a reason (gfx.py check)
5. the art outside the textures (opening movie, XMB images) is built in English and keeps its layout"""
import contextlib
import hashlib
import io
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def chapter_problems(manifest, fresh):
    """The reviewed chapter files (manifest: id -> sha1) against the ones the script gives now (folder `fresh`)."""
    now = {p.stem: sha1(p) for p in Path(fresh).glob("*.txt")}
    bad = [f"{name}: the script or synopsis changed after its review" for name in sorted(now.keys() & manifest.keys())
           if now[name] != manifest[name]]
    bad += [f"{name}: never reviewed" for name in sorted(now.keys() - manifest.keys())]
    bad += [f"{name}: reviewed, but the script no longer gives this chapter" for name in sorted(manifest.keys() - now.keys())]
    return bad if now else ["the script gives no chapters"]


def chapters():
    import batches
    rows = [line.split("\t") for line in (ROOT / "work/qa/story/manifest.tsv").read_text(encoding="utf-8").splitlines() if line]
    with tempfile.TemporaryDirectory() as folder:
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = batches.chapters(ROOT / "docs/synopsis.md", Path(folder))
        return ([said.getvalue().strip()] if code else []) + chapter_problems({r[0]: r[2] for r in rows}, folder)


def reviews():
    """Batches without a review report, and findings without a disposition."""
    import findings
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
    return bad + findings.check()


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
    for name, check in (("reviews", reviews), ("chapters", chapters), ("other art", other_art)):
        bad = check()
        print(f"{name}: {len(bad)} problems", *bad, sep="\n  ", flush=True)
        failed += [name] * bool(bad)
    print("FAILED: " + ", ".join(failed) if failed else "phase 6 holds")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
