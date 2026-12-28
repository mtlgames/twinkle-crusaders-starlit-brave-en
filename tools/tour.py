"""tour.py: play the story text in the emulator and shoot every message (docs/re/debug.md, Story tour).

    python -X utf8 tools/tour.py story [--iso ISO] [--out work/qa/story_en] [--only taiga_1,..] [--jobs 5]
    python -X utf8 tools/tour.py sheets work/qa/story_en work/qa/tour     # text-box crops, story_<section>_NN.png
    python -X utf8 tools/tour.py missing work/qa/story_en                       # exit 1 while a message has no shot

story warps to the start of each script section and presses circle through it. A battle, menu or untaken branch leaves
messages behind: it then warps to the first message that has no shot yet, until every message record of the section
has one. Shots are <out>/<section>/<record offset>_<string id>.png, so a second run goes on where the first stopped.
Offsets are the same in the original and the English build: a shot has the same name in both."""
import argparse
import bisect
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import pjadv
import warp

MESSAGE = "030080"
SIZE = 28                       # bytes of a message record: the script position waits just behind it
BOX = (32, 164, 416, 104)       # the text window with its name plate
PER_SHEET = 6


def messages(iso):
    """[(section, record offset, string id, text)] of the message records, in script order."""
    textdata, scenario = pjadv.scripts(iso)
    index = {offset: n for n, (offset, _) in enumerate(pjadv.strings(textdata))}
    table = pjadv.strings(textdata)
    labels = pjadv.labels(textdata, scenario)
    starts = [o for _, o in labels]
    out = []
    for offset, code, args in pjadv.records(scenario):
        if code == MESSAGE and args[2]:         # two records have no text (string 0), in the original too
            n = index[args[2]]
            section = labels[max(0, bisect.bisect(starts, offset) - 1)][0]
            out.append((section, offset, n, table[n][1]))
    return out


class Player:
    def __init__(self, game, rows, folder):
        self.g, self.folder = game, folder
        self.at = {offset + SIZE: (offset, n, text) for _, offset, n, text in rows}

        order = sorted(self.at)
        self.next = {a: b - SIZE for a, b in zip(order, order[1:])}   # behind one message: the record of the next

    def path(self, offset, n):
        return self.folder / f"{offset:06x}_{n:05d}.png"

    def missing(self):
        return [o for o, n, _ in self.at.values() if not self.path(o, n).exists()]

    def wait(self, old, frames):
        """Step until another message is up; its script position, or None."""
        for _ in range(0, frames, 10):
            self.g.step((), 10)
            pc = self.g.u32(warp.PC)
            if pc != old and pc in self.at:
                return pc
        return None

    def shoot(self, pc):
        offset, n, text = self.at[pc]
        if len(text) > 12:              # a press while the line is typed out completes it
            self.g.step(("circle",), 4)
            self.g.step((), 30)
            for _ in range(12):         # some lines play an effect first and wait a few records further on
                if pc <= self.g.u32(warp.PC) <= self.next.get(pc, pc):
                    break
                self.g.step((), 10)
            else:
                return False            # it was already complete and went on: a later round takes it
        else:
            self.g.step((), 70)
        self.g.run.shot("v.png")
        shutil.move(self.g.out / "v.png", self.path(offset, n))
        return True

    def timed(self, offset, attempt):
        """A message that goes on by itself (a shout before an effect) or whose wait is elsewhere: shoot it by the clock."""
        _, n, text = self.at[offset + SIZE]
        warp.warp(self.g, offset)
        self.g.step(("circle",), 6)
        for _ in range(60):             # the script has read the record
            if self.g.u32(warp.PC) != offset:
                break
            self.g.step((), 2)
        self.g.step((), 5 * len(text) + (30 if attempt == 2 else 5))   # typed at 5 frames a character
        self.g.run.shot("v.png")
        if warp.psp.blank(str(self.g.out / "v.png")):
            return
        shutil.move(self.g.out / "v.png", self.path(offset, n))
        with (self.folder / "timed.txt").open("a", encoding="utf-8") as f:
            f.write(f"{offset:06x}_{n:05d}\n")

    def run(self, start, budget=400):
        """Warp to a script offset and play on while new messages come."""
        warp.warp(self.g, start)
        old, empty, seen = None, 0, set()
        while empty < 2 and len(seen) < budget:      # a new warp is cheaper than waiting in a battle
            self.g.step(("circle",), 6)
            pc = self.wait(old, 150)
            if pc is None:
                empty += 1
                continue
            empty = 0
            old = pc
            if pc in seen:
                break
            seen.add(pc)
            offset, n, _ = self.at[pc]
            if not self.path(offset, n).exists():
                self.shoot(pc)
        return len(seen)


class Worker:
    """One emulator for many sections: every warp starts from the reloaded state, a crash from a new emulator."""

    def __init__(self, a, base, n):
        self.a, self.base, self.game = a, base, None
        self.out = Path(a.out) / "runs" / str(n)

    def fresh(self):
        if self.game:
            try:
                self.game.reload(self.base / "base.ppst")
                return self.game
            except (OSError, EOFError, RuntimeError):
                self.close()
        self.game = warp.Game(self.a.iso, self.out, state=self.base / "base.ppst",
                              memstick_from=self.base / "memstick")
        self.game.run.ws.s.settimeout(30)
        return self.game

    def close(self):
        if self.game:
            self.game.run.close()
        self.game = None

    def play(self, name, rows, start):
        folder = Path(self.a.out) / name
        folder.mkdir(parents=True, exist_ok=True)
        tried, t0, target = {}, time.time(), start
        while left := Player(None, rows, folder).missing():
            if target is None:
                again = [o for o in left if tried.get(o, 0) < 3]
                if not again:               # `left` still names what has no shot: the section fails
                    break
                target = again[0]
                tried[target] = tried.get(target, 0) + 1
            try:
                player = Player(self.fresh(), rows, folder)
                if tried.get(target, 0) > 1:
                    player.timed(target, tried[target])
                else:
                    player.run(target)
            except (OSError, EOFError, RuntimeError) as e:
                print(f"     {name}: {target:#x} ended with {type(e).__name__}", flush=True)
                self.close()
            target = None
        print(f"{'FAIL' if left else 'ok  '} {name}: {len(rows) - len(left)}/{len(rows)} in {time.time() - t0:.0f}s, "
              f"{sum(tried.values())} extra warps", flush=True)
        return len(left)


def parts(rows, size=50):
    """Long sections split into pieces: {name: (rows, start offset or None for the label)}."""
    out = {}
    for row in rows:
        out.setdefault(row[0], []).append(row)
    split = {}
    for name, group in out.items():
        for i in range(0, len(group), size):
            split[name if i == 0 else f"{name}+{i // size}"] = group[i:i + size]
    return split


def story(a):
    rows = messages(a.iso)
    if not warp.claim(a.out, a.iso):        # shots of another build: every message again
        for name in parts(rows):
            shutil.rmtree(Path(a.out) / name, ignore_errors=True)
    base = warp.bases(a.iso, Path(a.out), {"msg"})["msg"]
    labels = dict(pjadv.labels(*pjadv.scripts(a.iso)))
    todo = {n: g for n, g in parts(rows).items() if not a.only or n.split("+")[0] in a.only.split(",")}
    queue = sorted(todo.items(), key=lambda i: -len(i[1]))

    def work(n):
        worker, left = Worker(a, base, n), 0
        while queue:
            name, group = queue.pop(0)
            left += worker.play(name, group, labels.get(name, group[0][1]))
        worker.close()
        return left

    with ThreadPoolExecutor(a.jobs) as pool:
        left = sum(pool.map(work, range(a.jobs)))
    print(f"{sum(map(len, todo.values()))} messages, {left} without a shot")
    if not left and not a.only:
        warp.finish(a.out, a.iso)
    sys.exit(bool(left))


def missing(a):
    left = [(name, f"{o:06x}_{n:05d}") for name, group in parts(messages(a.iso)).items() for _, o, n, _ in group
            if not (Path(a.dir) / name / f"{o:06x}_{n:05d}.png").exists()]
    print(f"{len(left)} messages without a shot", left[:20])
    sys.exit(bool(left))


def sheet_dir(a):
    """The folder for this tour's sheets, without the ones of the last round."""
    out = Path(a.to)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob(f"{a.prefix}*.png"):
        old.unlink()
    return out


def sheets(a):
    from PIL import Image
    out = sheet_dir(a)
    x, y, w, h = BOX
    made = 0
    for folder in sorted(p for p in Path(a.dir).iterdir() if p.is_dir() and p.name not in ("runs", "bases")):
        shots = sorted(folder.glob("*.png"))
        for i in range(0, len(shots), PER_SHEET):
            group = shots[i:i + PER_SHEET]
            sheet = Image.new("RGB", (2 * w, len(group) * (2 * h + 8)), (64, 0, 64))   # one column: pairs stay readable
            for k, shot in enumerate(group):
                tile = Image.open(shot).convert("RGB").crop((x, y, x + w, y + h)).resize((2 * w, 2 * h), Image.NEAREST)
                sheet.paste(tile, (0, k * (2 * h + 8)))
            name = folder.name.replace("+", ".")        # vqa.py drops the answer for an id with a +
            sheet.save(out / f"{a.prefix}{name}_{i // PER_SHEET:02d}.png")
            made += 1
    print(f"{made} sheets in {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("story")
    s.add_argument("--out", default=str(ROOT / "work/qa/story_en"))
    s.add_argument("--only")
    s.add_argument("--jobs", type=int, default=5)
    m = sub.add_parser("missing")
    m.add_argument("dir")
    t = sub.add_parser("sheets")
    t.add_argument("dir")
    t.add_argument("to")
    t.add_argument("--prefix", default="story_")
    for p in (s, m):
        p.add_argument("--iso", default=str(warp.ISO))
    a = ap.parse_args()
    {"story": story, "missing": missing, "sheets": sheets}[a.cmd](a)


if __name__ == "__main__":
    main()
