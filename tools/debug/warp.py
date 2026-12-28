"""warp.py: reach any scene from a cold boot in PPSSPPHeadless (docs/re/debug.md).

    python -X utf8 tools/debug/warp.py regen [tools/debug/scenes.tsv] [--iso ISO] [--out work/qa/scenes] [--jobs 3]
    python -X utf8 tools/debug/warp.py regen --only NAME,NAME     # some scenes (their bases are still booted)
    python -X utf8 tools/debug/warp.py view 146,200-210 [--iso ISO] [--out work/qa/view]   # string ids in the game's box
    python -X utf8 tools/debug/warp.py list                       # label scenes, ready to paste into scenes.tsv

regen cold-boots the bases it needs (title, msg, unlocked, cont), then loads a base state for each row of scenes.tsv
(name, base, kind, arg, proof), acts, checks the proof and writes <out>/<name>.png and .ppst. Exit 0: every row passed.
  kind warp: arg = a label scene name or a hex script offset. keys: arg = presses ("circle down -"; "-" waits).
  proof pc=LO-HI: the script position was inside that range. screen=N: the screen word ends at N.
  pixels=x,y,RRGGBB;..: those points of the shot have those colours (for screens whose object count drifts)."""
import argparse
import base64
import csv
import hashlib
import os
import shutil
import struct
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import pjadv
import save
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import psp

ISO = ROOT / "build" / "twinkle_en.iso"
SCENES = HERE / "scenes.tsv"
INI = f"--appendconfig={HERE / 'ppsspp-plain.ini'}"
# PSP_GRAPHICS=vulkan: 4 times faster than the software renderer, the same picture within 3 levels (directx11: black)
GRAPHICS = [f"--graphics={os.environ['PSP_GRAPHICS']}"] if os.environ.get("PSP_GRAPHICS") else []
PC = 0x089CE408          # u32: script offset of the next record
CHUNK_PTR = 0x089CE504   # u32: address of the loaded 16 KB script chunk
SCREEN = 0x089BA190      # u32: differs per screen (title 16, message box 13, ...)
CHUNK = 0x4000
SAVEDIR = "PSP/SAVEDATA/ULJS00315"
WAIT = 150
# START menu > save > first slot > confirm, then close the notice (from the msg base, which has system data)
SAVE_KEYS = "start - circle - circle - left circle - - - - circle - cross - -"


def sha1(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def claim(out, iso):
    """Start a tour in a folder: False when its shots come from another build (they no longer count). Only finish() makes
    the folder complete for this build; <out>/build.sha1 holds "<sha1> partial" or "<sha1> complete"."""
    mark, now = Path(out) / "build.sha1", sha1(iso)
    if mark.exists() and mark.read_text(encoding="ascii").split()[0] == now:
        return True
    Path(out).mkdir(parents=True, exist_ok=True)
    mark.write_text(f"{now} partial", encoding="ascii")
    return False


def finish(out, iso):
    (Path(out) / "build.sha1").write_text(f"{sha1(iso)} complete", encoding="ascii")


class Game:
    """One emulator run on its own memstick."""

    def __init__(self, iso, out, state=None, memstick_from=None):
        out = Path(out)
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        ms = out / "memstick"
        if memstick_from:
            shutil.copytree(memstick_from, ms)
        self.out = out
        self.run = psp.Run(psp.find_emu(None), str(iso), str(out), state=str(state) if state else None,
                           memstick=str(ms), extra=[INI, *GRAPHICS])
        self.run.ws.s.settimeout(600)
        self.f = 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.run.close()

    def reload(self, state):
        """Back to a state without a new emulator (and a new wait for a free slot)."""
        self.run.ws.call("game.state.load", path=str(Path(state).resolve()), wait=True)
        self.run.base = self.run.ws.call("cpu.status")["us"]
        self.run.keys, self.f = None, 0

    def u32(self, addr):
        return struct.unpack("<I", self.run.ws.mem(addr, 4))[0]

    def write(self, addr, data):
        self.run.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

    def step(self, keys, frames):
        self.run.press(set(keys))
        self.f += frames
        self.run.run_to(self.f)

    def press(self, token):
        if token != "-":
            self.step(token.split("+"), 8)
        self.step((), WAIT)

    def route(self, path):
        for frames, keys in psp.parse_route(Path(path).read_text(encoding="utf-8")):
            self.step(keys, frames)
        self.step((), 1)


def boot(iso, work, name, sav=None):
    """Cold boot to a base; returns the folder holding base.ppst and the memstick it left."""
    out = work / "bases" / name
    with Game(iso, out, memstick_from=sav) as g:
        g.route(ROOT / "tools" / "routes" / ("newgame.txt" if name == "msg" else "boot.txt"))
        g.run.shot("base.png")
        g.run.save_state(out / "base.ppst")
    return out


def bases(iso, work, need):
    made = {}
    if need & {"title", "unlocked"}:
        made["title"] = boot(iso, work, "title")
    if need & {"msg", "cont"}:
        made["msg"] = boot(iso, work, "msg")
    if "unlocked" in need:
        edited = work / "saves" / "unlocked"
        shutil.rmtree(edited, ignore_errors=True)
        shutil.copytree(made["title"] / "memstick", edited)
        save.unlock(edited / SAVEDIR / "SYSTEM.DAT")
        made["unlocked"] = boot(iso, work, "unlocked", sav=edited)
    if "cont" in need:
        written = work / "saves" / "story"
        with Game(iso, written / "run", state=made["msg"] / "base.ppst",
                  memstick_from=made["msg"] / "memstick") as g:
            for token in SAVE_KEYS.split():
                g.press(token)
        assert (written / "run" / "memstick" / SAVEDIR / "SAVE000.DAT").exists(), "the game wrote no save"
        made["cont"] = boot(iso, work, "cont", sav=written / "run" / "memstick")
    return made


def warp(g, target):
    g.write(PC, struct.pack("<I", target))


def pixels(value, shot):
    """x,y,RRGGBB;.. all found in the 480x272 shot, within 12 levels."""
    from PIL import Image
    im, seen = Image.open(shot).convert("RGB"), []
    for point in value.split(";"):
        x, y, colour = point.split(",")
        seen.append((im.getpixel((int(x), int(y))), tuple(bytes.fromhex(colour))))
    ok = all(abs(a - b) <= 12 for got, want in seen for a, b in zip(got, want))
    return ok, "pixels=" + ";".join("%02x%02x%02x" % got for got, _ in seen)


def check(proof, seen_pc, screen, shot):
    kind, value = proof.split("=")
    if kind == "pixels":
        return pixels(value, shot)
    if kind == "screen":
        return screen == int(value), f"screen={screen}"
    lo, hi = (int(x, 16) for x in value.split("-"))
    return any(lo <= p < hi for p in seen_pc), "pc=" + ",".join(hex(p) for p in seen_pc[-3:])


def scene(row, iso, out, base, targets):
    name = row["name"]
    with Game(iso, out / "runs" / name, state=base / "base.ppst", memstick_from=base / "memstick") as g:
        seen = []
        if row["kind"] == "warp":
            warp(g, targets[row["arg"]] if row["arg"] in targets else int(row["arg"], 16))
            first = g.out / "first.png"
            for i in range(16):
                g.press("circle")
                seen.append(g.u32(PC))
                if i >= 2 and (not first.exists() or psp.blank(str(first))):   # skip fades and loading screens
                    g.run.shot("first.png")
                if i >= 7 and not psp.blank(str(first)):
                    break
        else:
            for token in row["arg"].split():
                g.press(token)
                seen.append(g.u32(PC))
        shot = g.out / "first.png"
        if not shot.exists():
            g.run.shot("first.png")
        ok, got = check(row["proof"], seen, g.u32(SCREEN), shot)
        if psp.blank(str(shot)):
            ok, got = False, got + " (blank proof shot)"
        shutil.copy(shot, out / f"{name}.png")
        g.run.save_state(out / f"{name}.ppst")
    shutil.rmtree(out / "runs" / name, ignore_errors=True)
    return name, ok, got


def read_scenes(path):
    lines = [l for l in Path(path).read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    return list(csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE))


def regen(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = read_scenes(a.scenes)
    if a.only:
        rows = [r for r in rows if r["name"] in a.only.split(",")]
    assert len({r["name"] for r in rows}) == len(rows), "duplicate scene names"
    targets = dict(pjadv.labels(*pjadv.scripts(a.iso)))
    t0 = time.time()
    claim(out, a.iso)
    made = bases(a.iso, out, {r["base"] for r in rows})

    def job(row):
        for attempt in (1, 2):
            try:
                res = scene(row, a.iso, out, made[row["base"]], targets)
            except Exception as e:
                res = (row["name"], False, f"error: {e}")
            if res[1]:
                break
        print(("ok  " if res[1] else "FAIL"), res[0], res[2], flush=True)
        return res

    with ThreadPoolExecutor(a.jobs) as pool:
        results = list(pool.map(job, rows))
    failed = [n for n, ok, _ in results if not ok]
    print(f"{len(results) - len(failed)}/{len(results)} scenes reached in {time.time() - t0:.0f}s")
    if failed:
        sys.exit("failed: " + ",".join(failed))
    if not a.only:
        finish(out, a.iso)


def view(a):
    """Show string ids in the message box: the current record becomes [message(id), jump back to it]."""
    textdata, scenario = pjadv.scripts(a.iso)
    table = pjadv.strings(textdata)
    ids = []
    for part in a.ids.split(","):
        lo, _, hi = part.partition("-")
        ids += range(int(lo), int(hi or lo) + 1)
    speaker = next(args for _, op, args in pjadv.records(scenario) if op == "030080")[1]
    out = Path(a.out)
    base = bases(a.iso, out, {"msg"})["msg"]
    with Game(a.iso, out / "run", state=base / "base.ppst", memstick_from=base / "memstick") as g:
        if a.settle:
            g.step((), a.settle)
        here = g.u32(PC)
        addr = g.u32(CHUNK_PTR) + here % CHUNK
        assert here % CHUNK + 36 <= CHUNK
        for n in ids:
            who = 0 if n in a.narration else speaker
            message = struct.pack("<4B6I", 7, 3, 0, 0x80, 0, who, table[n][0], 0, 0x30000, 1)
            g.write(addr, message + struct.pack("<4BI", 2, 2, 0, 1, here))
            g.press("circle")
            g.step((), a.settle or max(WAIT, 3 * len(table[n][1])))  # long lines: let the typewriter finish
            g.run.shot("v.png")
            shutil.copy(g.out / "v.png", out / f"{n:05d}.png")
            assert here <= g.u32(PC) <= here + 36, f"string {n}: the script left the viewer"
    print(f"{len(ids)} strings shot in {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("regen")
    r.add_argument("scenes", nargs="?", default=str(SCENES))
    r.add_argument("--only")
    r.add_argument("--jobs", type=int, default=3)
    r.add_argument("--out", default=str(ROOT / "work" / "qa" / "scenes"))
    v = sub.add_parser("view")
    v.add_argument("ids")
    v.add_argument("--settle", type=int, default=0, help="extra frames to finish long messages")
    v.add_argument("--narration", type=int, action="append", default=[], help="omit name for this ID")
    v.add_argument("--out", default=str(ROOT / "work" / "qa" / "view"))
    ls = sub.add_parser("list")
    for p in (r, v, ls):
        p.add_argument("--iso", default=str(ISO))
    a = ap.parse_args()
    if a.cmd == "regen":
        regen(a)
    elif a.cmd == "view":
        view(a)
    else:
        found = pjadv.labels(*pjadv.scripts(a.iso))
        ends = [o for _, o in found[1:]] + [len(pjadv.scripts(a.iso)[1])]
        for (name, lo), hi in zip(found, ends):
            print(f"{name}\tmsg\twarp\t{name}\tpc={lo:x}-{hi:x}")


if __name__ == "__main__":
    main()
