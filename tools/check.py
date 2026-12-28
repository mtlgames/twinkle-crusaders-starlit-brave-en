"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

    python -X utf8 tools/check.py

Runs pytest, then `batches.py lint` once tools/batches.py exists. Exits with the first failing step's code."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    return subprocess.call([sys.executable, "-X", "utf8", *args], cwd=ROOT)


def main():
    rc = run(["-m", "pytest", "-q", "tests"])
    if rc:
        return rc
    if (ROOT / "tools" / "batches.py").exists():
        return run(["tools/batches.py", "lint"])  # check, and no line without English
    return 0


if __name__ == "__main__":
    sys.exit(main())
