"""review.py: run the review agent (docs/decisions.md D7) over pairs files or story chapters, several at a time.

    python -X utf8 tools/review.py pairs work/review/b001.txt [..]           -> work/review/b001.md
    python -X utf8 tools/review.py story work/qa/story/chapters/01_x.txt [..] -> work/qa/story/reports/01_x.md

The reviewer can't open files, so the brief, glossary, style reference (story: synopsis too) and the text go into the prompt."""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL

DOCS = {"pairs": ["docs/reviewer-brief.md", "glossary.md", "docs/style-reference.md"],
        "story": ["docs/story-reviewer-brief.md", "glossary.md", "docs/style-reference.md", "docs/synopsis.md"]}


def run(kind, path, spec):
    path = Path(path)
    out = path.with_suffix(".md") if kind == "pairs" else ROOT / "work/qa/story/reports" / f"{path.stem}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    prompt = "\n\n".join(f"===== {name} =====\n" + (ROOT / name).read_text(encoding="utf-8") for name in DOCS[kind])
    prompt += f"\n\n===== TEXT TO REVIEW: {path.name} =====\n" + path.read_text(encoding="utf-8")
    out.unlink(missing_ok=True)  # an old report must not pass for this run's
    try:
        p = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out", str(out)],
                           input=prompt, encoding="utf-8", errors="replace", capture_output=True, cwd=ROOT, timeout=900)
    except subprocess.TimeoutExpired:
        return path.name, 1, "no answer in 15 minutes: run it again"
    return path.name, p.returncode, (p.stderr or p.stdout)[-300:] if p.returncode else str(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=DOCS)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--agent", default="codex")
    ap.add_argument("--jobs", type=int, default=5)
    a = ap.parse_args()
    bad = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for name, code, note in pool.map(lambda f: run(a.kind, f, a.agent), a.files):
            print("FAIL" if code else "ok  ", name, note, flush=True)
            bad |= code
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
