"""qa_check.py: phase 8's done-when, one command (docs/status.json). About a minute; it starts one emulator.

    python -X utf8 tools/qa_check.py

1. the built ISO boots to the title menu from cold (emu.py --smoke)
2. every debug-tool scene has its proof shot from this build (work/qa/scenes)
3. text coverage: every message record has a shot (tour.py missing), every other in-scope string is accounted for in
   docs/qa-strings.tsv, and every system dialog has a shot
4. graphics: every survey row is redrawn or kept with a reason (gfx.py check), and every redrawn texture has shots the
   game drew that match it (texview.py)
5. centred boxes: docs/centred.tsv holds within its tolerance on the tour's shots
6. every sheet of the tours has a current verdict of a read-only reviewer, on this build; docs/polish.md is ticked
   (qa_gate.py check)
Each tour folder's build.sha1 must say that the tour is complete for the current ISO (warp.claim, warp.finish)."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import screens
import texview
import warp

ISO = ROOT / "build/twinkle_en.iso"
QA = ROOT / "work/qa"
TOURS = "scenes", "story_en", "screens_en", "tex_en"


def rows(path):
    with (ROOT / path).open(encoding="utf-8") as f:
        lines = [l for l in f.read().splitlines() if l and not l.startswith("#")]
    return list(csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE))


def run(*args):
    return subprocess.call([sys.executable, "-X", "utf8", *args], cwd=ROOT)


def stamps():
    want = f"{warp.sha1(ISO)} complete"
    out = []
    for name in TOURS:
        path = QA / name / "build.sha1"
        if not path.exists() or path.read_text(encoding="ascii") != want:
            out.append(f"{name}: no complete tour of this build")
    out += [f"route {name}: no shots" for name in screens.routes(ISO) if not any((QA / "screens_en" / name).glob("*.png"))]
    return out


def scenes():
    return [f"scene {r['name']}: no proof shot" for r in warp.read_scenes(warp.SCENES)
            if not (QA / "scenes" / f"{r['name']}.png").exists()]


def strings():
    known = {r["id"]: r["shown"] for r in rows("docs/qa-strings.tsv")}
    out = []
    for path in sorted((ROOT / "script").glob("*.json")):
        for r in json.loads(path.read_text(encoding="utf-8")):
            if r["status"] == "data" or r["box"] in ("dialogue", "prompt", "tutorial"):
                continue
            if r["box"] == "dialog":
                if not (QA / "screens_en/dialogs" / f"{r['id'][4:]}.png").exists():
                    out.append(f"{r['id']}: dialog not shown")
            elif r["box"] != "speaker" and not known.get(r["id"]):     # speakers stand in the messages' shots
                out.append(f"{r['id']} ({r['box']}): not in docs/qa-strings.tsv")
    return out


def textures():
    shots = {}
    for path in (QA / "tex_en").glob("*/*_*.png"):
        shots.setdefault(path.stem.split("_")[0], []).append(path)
    known, out = texview.textures(), []
    for texture in sorted((ROOT / "gfx/out").glob("*.png")):
        _, _, _, w, h = known[texture.stem]
        parts = [(x, y) for y in range(0, h, 272) for x in range(0, w, 480)]
        found = {int(p.stem.split("_")[1]): p for p in shots.get(texture.stem, [])}
        at = max(0, (480 - w) // 2), max(0, (272 - h) // 2)
        for k, (left, top) in enumerate(parts):
            if k not in found:
                out.append(f"texture {texture.stem}: screenful {k} not shot")
            elif texview.distance(found[k], texture, *at, left, top) > 12:
                out.append(f"texture {texture.stem}: shot {k} differs from gfx/out")
    return out


def centred():
    """docs/centred.tsv through the skill's inkbox.py: shot, box x,y,w,h, ink R,G,B, diff, tol, note."""
    return [f"{r['shot']} {r['box']}: not centred ({r['note']})" for r in rows("docs/centred.tsv")
            if run("tools/skill.py", "inkbox.py", str(QA / r["shot"]), r["box"], "--ink", r["ink"], "--diff", r["diff"],
                   "--tol", r["tol"])]


def main():
    bad = []
    if run("tools/skill.py", "emu.py", str(ISO), "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"):
        bad.append("smoke failed")
    for check in (stamps, scenes, strings, textures, centred):
        found = check()
        print(f"{check.__name__}: {len(found) or 'ok'}")
        bad += found
    if run("tools/tour.py", "missing", "work/qa/story_en"):
        bad.append("messages without a shot")
    if run("tools/gfx.py", "check"):
        bad.append("gfx.py check failed")
    if run("tools/skill.py", "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"):
        bad.append("visual QA gate failed")
    print("\n".join(bad[:60]) or "phase 8 checks passed")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
