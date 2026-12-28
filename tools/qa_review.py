"""qa_review.py: visual-QA verdicts for every tour sheet that has none yet (docs/re/debug.md, Tours).

    python -X utf8 tools/qa_review.py [--agent codex] [--jobs 5] [--size 24] [--again]

Records the sheets of work/qa/tour in the manifest (qa_gate.py init, with the built ISO's hash), splits the ones without a
current verdict into chunks and runs one vqa.py per chunk, --jobs at a time: vqa.py prepares its image pairs one after the
other, so one call for all chunks waits long before the first review. Verdicts are written as each chunk ends; a second
run takes what is left. Prints the open issues; exit 1 while a sheet has no ok/fixed verdict."""
import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QA = "work/qa"


def skill(*args, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", *args], cwd=ROOT, encoding="utf-8",
                          errors="replace", **kw)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", default="codex")
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--size", type=int, default=24)
    ap.add_argument("--again", action="store_true", help="also re-read the sheets whose verdict is an issue: after a "
                    "false alarm was looked at and explained in the brief")
    a = ap.parse_args()
    if skill("qa_gate.py", "init", f"{QA}/manifest.tsv", f"{QA}/tour", "--glob", "*.png", "--build",
             "build/twinkle_en.iso").returncode:
        sys.exit("qa_gate.py init failed")
    listed = skill("qa_gate.py", "todo", f"{QA}/manifest.tsv", f"{QA}/verdicts", "--size", str(a.size), "--out-dir",
                   f"{QA}/chunks", capture_output=True)
    chunks = [line.strip() for line in listed.stdout.splitlines() if line.strip().endswith(".txt")]
    print(listed.stderr.strip(), flush=True)
    if a.again:
        state = skill("qa_gate.py", "check", f"{QA}/manifest.tsv", f"{QA}/verdicts", capture_output=True).stdout
        issues = [line.split()[1] for line in state.splitlines() if line.startswith("ISSUE ")]
        for n in range(0, len(issues), a.size):
            chunk = f"{QA}/chunks/again_{int(time.time())}_{n // a.size:02d}.txt"
            (ROOT / chunk).write_text("".join(f"{i}\t{QA}/tour/{i}.png\n" for i in issues[n:n + a.size]),
                                      encoding="utf-8", newline="\n")
            chunks.append(chunk)
        print(f"{len(issues)} sheets with an issue read again", flush=True)

    def review(chunk):
        r = skill("vqa.py", a.agent, chunk, "--verdicts", f"{QA}/verdicts", "--brief", "docs/visual-qa-brief.md",
                  "--glossary", "glossary.md", "--jp", f"{QA}/tour_jp", "--batch", "8", "--jobs", "1", capture_output=True)
        print((r.stdout + r.stderr).strip()[-400:], flush=True)

    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(review, chunks))
    sys.exit(skill("qa_gate.py", "check", f"{QA}/manifest.tsv", f"{QA}/verdicts").returncode)


if __name__ == "__main__":
    main()
