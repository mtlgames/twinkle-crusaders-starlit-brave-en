"""findings.py: every Critical/Important review finding needs a disposition in docs/review-findings.tsv.

    python -X utf8 tools/findings.py          findings without a valid disposition (exit 1 if any)
    python -X utf8 tools/findings.py list     every finding with the Japanese, the reviewed and the current English

Reads the reports in work/review/bNNN.md and work/qa/story/reports*/*.md. docs/review-findings.tsv columns:
  report       b003, or reports_round1/06_ana_...
  id           script entry
  disposition  fixed (the English was changed for it) | ruled (kept or worded otherwise on purpose; the note says why)
  english      the English that was compared with the finding and accepted. A later change of the line reopens it.
  note         what settles it; for `ruled` the glossary or docs/decisions.md rule, or the reason
Minor findings on lines nobody has changed since the review must be in docs/polish.md."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches

TABLE = ROOT / "docs/review-findings.tsv"
HEAD = ["report", "id", "disposition", "english", "note"]
SERIOUS = ("critical", "important")


def parse(text):
    """Report -> ([(severity, id, line)], [lines that can't be read as a finding])."""
    found, bad, section, seen = [], [], "", set()
    for line in text.splitlines():
        if head := re.match(r"#{2,4}\s*(\w+)", line):
            section = head[1].lower()
            seen.add(section)
            continue
        line = line.strip()
        if section not in (*SERIOUS, "minor") or not line or re.fullmatch(r"(?i)[\W_]*none[\W_]*", line):
            continue
        ids, dash, _ = line.partition(" - ")
        ids = [i.strip(" `*-") for i in ids.split(",")]
        if dash and all(re.fullmatch(r"\w+", i) for i in ids):
            found += [(section, i, line) for i in ids]
        else:
            bad.append(line)
    bad += [f"no '{s}' section" for s in SERIOUS if s not in seen]
    return found, bad


def reports(root=ROOT):
    """(name, text, id -> digest of the reviewed English, or None where it wasn't kept) per report."""
    for path in sorted((root / "work/review").glob("b???.md")):
        hashes = path.with_name(f"{path.stem}.txt.hashes")
        rows = batches.read_tsv(hashes) if hashes.exists() else []
        yield path.stem, path.read_text(encoding="utf-8-sig"), dict(r[:2] for r in rows)
    for path in sorted((root / "work/qa/story").glob("reports*/*.md")):
        yield f"{path.parent.name}/{path.stem}", path.read_text(encoding="utf-8-sig"), None


def table(path=TABLE):
    """(report, id) -> row, and the problems of the file itself."""
    rows, bad = {}, []
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if not lines or lines[0].split("\t") != HEAD:
        return rows, [f"{path.name}: missing, or its first line is not {HEAD}"]
    for n, line in enumerate(lines[1:], 2):
        row = line.split("\t")
        if len(row) != len(HEAD) or not all(c.strip() for c in row) or row[2] not in ("fixed", "ruled"):
            bad.append(f"{path.name}:{n}: needs 5 filled columns and fixed|ruled")
        elif tuple(row[:2]) in rows:
            bad.append(f"{path.name}:{n}: {row[0]} {row[1]} twice")
        else:
            rows[row[0], row[1]] = dict(zip(HEAD, row))
    return rows, bad


def problems(texts, rows, english, polish):
    """texts: reports(); rows: table(); english: id -> current English; polish: text of docs/polish.md."""
    bad = []
    noted = {i for line in polish.splitlines() if (m := re.match(r"- \[.\] (.+?) - ", line)) for i in m[1].split(", ")}
    for name, text, reviewed in texts:
        found, unread = parse(text)
        bad += [f"{name}: can't read: {line[:90]}" for line in unread]
        for severity, key, _ in found:
            if key not in english:
                bad.append(f"{name} {key}: no such entry")
                continue
            now = english[key]
            same = reviewed is not None and reviewed.get(key) == batches.digest(now)
            if severity == "minor":
                if same and key not in noted:
                    bad.append(f"{name} {key}: Minor finding, line unchanged, not in docs/polish.md")
                continue
            row = rows.get((name, key))
            if not row:
                bad.append(f"{name} {key}: {severity} finding without a disposition")
            elif row["english"] != now:
                bad.append(f"{name} {key}: the line changed after its disposition; compare it again")
            elif row["disposition"] == "fixed" and same:
                bad.append(f"{name} {key}: marked fixed, but the line is as reviewed")
    return bad


def current():
    return {key: entry.get("en", "") for key, entry in batches.index().items()}


def check():
    rows, bad = table()
    return bad + problems(reports(), rows, current(), (ROOT / "docs/polish.md").read_text(encoding="utf-8"))


def show():
    index = batches.index()
    for name, text, reviewed in reports():
        old = {}
        if reviewed is not None:
            pairs = (ROOT / f"work/review/{name}.txt").read_text(encoding="utf-8").splitlines()
            old = {m[1]: pairs[n + 1].strip() for n, line in enumerate(pairs) if (m := re.match(r">> (\w+) \|", line))}
        for severity, key, line in parse(text)[0]:
            if severity != "minor":
                entry = index.get(key, {})
                print(f"{name} [{severity}] {line}\n  JP  {entry.get('jp')}\n  WAS {old.get(key, '?')}\n  NOW {entry.get('en')}")


def main():
    if sys.argv[1:] == ["list"]:
        show()
        return 0
    bad = check()
    print(f"findings: {len(bad)} problems", *bad, sep="\n  ")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
