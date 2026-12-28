"""The phase 6 review gates: an open finding, or a script changed after its story review, must fail."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import findings
import translate_check

REPORT = """### Issues
#### Critical
None.
#### Important
312 - reading - dropped - "New."
#### Minor
1058 - tea - added - "Sweets."
### Assessment
Needs fixes - one."""
REVIEWED = {"312": batches.digest("Old."), "1058": batches.digest("Tea.")}
POLISH = "- [ ] 1058 - tea - added\n"


def run(disposition=None, accepted="New.", now="New.", polish=POLISH, report=REPORT):
    rows = {("b003", "312"): {"disposition": disposition, "english": accepted}} if disposition else {}
    return findings.problems([("b003", report, REVIEWED)], rows, {"312": now, "1058": "Tea."}, polish)


def test_findings_need_a_disposition():
    assert run("fixed") == []
    assert run("ruled", "Old.", "Old.") == []
    assert "without a disposition" in run()[0]
    assert "as reviewed" in run("fixed", "Old.", "Old.")[0]
    assert "changed after" in run("fixed", now="Newer.")[0]


def test_unchanged_minor_must_be_in_polish():
    assert "docs/polish.md" in run("fixed", polish="")[0]


def test_unreadable_report_fails():
    assert run("fixed", report=REPORT.replace("312 - reading - ", "Line 312: "))
    assert run("fixed", report="Sorry, I could not review this.")


def test_changed_chapter_is_stale(tmp_path):
    chapter = tmp_path / "01_a.txt"
    chapter.write_text("one", encoding="utf-8")
    seen = {"01_a": translate_check.sha1(chapter)}
    assert translate_check.chapter_problems(seen, tmp_path) == []
    chapter.write_text("two", encoding="utf-8")
    assert "changed after" in translate_check.chapter_problems(seen, tmp_path)[0]
    assert len(translate_check.chapter_problems({"02_b": "x"}, tmp_path)) == 2
