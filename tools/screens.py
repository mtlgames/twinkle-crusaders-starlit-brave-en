"""screens.py: tour of everything that is not a dialogue box: menus, battles, title cards, staff roll (docs/re/debug.md).

    python -X utf8 tools/screens.py run [--iso ISO] [--states work/qa/scenes] [--out work/qa/screens_en] [--only a,b*]
    python -X utf8 tools/screens.py sheets work/qa/screens_en work/qa/tour [--prefix screens_] [--names work/qa/screens_en]
    python -X utf8 tools/screens.py dialogs [--iso ISO] [--out work/qa/screens_en]    # the 50 system dialogs (run does it too)
    python -X utf8 tools/screens.py list

Routes are the rows of tools/debug/screens.tsv (name, state, keys); the states come from `warp.py regen` on the same ISO.
Besides those, every script section gets flow_<section>_in (from its label to the first message: title cards) and
flow_<section>_out (from its last message on: notices, result pages, the way back to the menu). plate_<place>_<time>
shows every place name and time of day once, after its wipe.

keys: a button or a+b presses it and waits 60 frames; "-" waits 60; "." shoots; "N(...)" repeats; "@HEX" warps the
script; "roll:EVERY:COUNT" shoots COUNT times, EVERY frames apart, keeping the frames that changed; "mash:EVERY:COUNT"
does the same while pressing circle, "play:EVERY:COUNT" presses without shooting; "ko:enemy" or "ko:player" leaves that
side 50 HP (battle just begun). Shots: <out>/<name>/NNN.png; the number is the place in the route, so the original's shot
of the same step has the same name."""
import argparse
import csv
import fnmatch
import re
import shutil
import struct
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import pjadv
import tour
import warp

ROUTES = ROOT / "tools/debug/screens.tsv"
PER_SHEET = 2
HEAP, SPAN = 0x09000000, 0x1000000


def expand(keys):
    """Tokens of a route, repeats written out."""
    while m := re.search(r"(\d+)\(([^()]*)\)", keys):
        keys = keys[:m.start()] + " ".join([m[2]] * int(m[1])) + keys[m.end():]
    return keys.split()


def routes(iso):
    out = {}
    with ROUTES.open(encoding="utf-8") as f:
        lines = [l.rstrip("\n") for l in f if l.strip() and not l.startswith("#")]
    for name, state, keys in csv.reader(lines[1:], delimiter="\t", quoting=csv.QUOTE_NONE):
        assert name not in out, name
        out[name] = (state, keys)
    sections = {}
    for name, offset, _, _ in tour.messages(iso):
        sections.setdefault(name, []).append(offset)
    for name, start in pjadv.labels(*pjadv.scripts(iso)):
        if name in sections:
            out[f"flow_{name}_in"] = ("msg", f"@{start:x} circle roll:30:24")
            out[f"flow_{name}_out"] = ("msg", f"@{sections[name][-1]:x} circle roll:40:6 mash:40:30")
    for name, start in plates(iso):
        out[f"plate_{name}"] = ("msg", f"@{start:x} circle 4(-) .")
    return out


def plates(iso):
    """[(names, offset)]: script spots that show each place name (SYS_PL_P*) and time of day (SYS_PL_T*) at least once."""
    names, load = pjadv.filenames(iso), "000004"
    found, shown = [], set()
    records = list(pjadv.records(pjadv.scripts(iso)[1]))
    for before, (_, op, args), (_, op2, args2) in zip(records, records[1:], records[2:]):
        if op == op2 == load and max(args[1], args2[1]) < len(names):
            pair = names[args[1]], names[args2[1]]
            if pair[0].startswith("SYS_PL_P") and pair[1].startswith("SYS_PL_T") and not shown >= set(pair):
                shown |= set(pair)
                found.append(("_".join(n[7:] for n in pair), before[0]))
    return found


def weaken(g, side):
    """Leave one side of a battle that has just begun 50 HP. Its record holds five equal HP words (start, maximum, current
    among them), the player's 0x130 bytes before the enemy's."""
    if not hasattr(g, "hp"):      # a later ko: in the same battle (healing) writes the same place
        words = struct.unpack("<" + "I" * (SPAN // 4), b"".join(
            g.run.ws.mem(HEAP + i, 0x100000) for i in range(0, SPAN, 0x100000)))

        def five(i):
            return 300 <= words[i] <= 60000 and words[i:i + 5] == words[i:i + 1] * 5

        found = [i for i in range(len(words) - 0x60) if five(i) and five(i + 0x130 // 4)
                 and words[i - 1] != words[i] != words[i + 5]]
        if len(found) != 1:
            raise RuntimeError(f"{len(found)} places look like battle HP")
        g.hp = HEAP + 4 * found[0]
    g.write(g.hp + (0x130 if side == "enemy" else 0), struct.pack("<5I", *[50] * 5))


def differs(a, b, share=0.04):
    import numpy as np
    from PIL import Image
    x, y = (np.asarray(Image.open(p).convert("RGB")).astype(int) for p in (a, b))
    return (np.abs(x - y).max(axis=2) > 40).mean() > share


def play(a, name, state, keys):
    from PIL import Image
    out, states, t0 = Path(a.out), Path(a.states), time.time()
    folder, base = out / name, states / "bases"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    start = base / state / "base.ppst" if (base / state).is_dir() else states / f"{state}.ppst"
    kind = state if (base / state).is_dir() else {r["name"]: r["base"] for r in warp.read_scenes(warp.SCENES)}[state]
    n, last, note = 0, None, "ok  "
    try:
        with warp.Game(a.iso, out / "runs" / name, state=start, memstick_from=base / kind / "memstick") as g:
            g.run.ws.s.settimeout(60)
            g.step((), 10)      # the first frame after a load can still be the last screen's

            def shoot(always=True):
                nonlocal n, last
                n += 1
                shot = g.out / "v.png"
                for _ in range(12):     # just after a load the emulator may return raw screen memory, 512 pixels wide
                    g.run.shot("v.png")
                    if (size := Image.open(shot).size) == (480, 272):
                        break
                    g.step((), 5)
                else:
                    raise RuntimeError(f"shot of {size}")
                if always or (not warp.psp.blank(str(shot)) and (last is None or differs(shot, last))):
                    last = shutil.copy(shot, folder / f"{n:03d}.png")

            for token in expand(keys):
                if token == ".":
                    shoot()
                elif token == "-":
                    g.step((), 60)
                elif token.startswith("@"):
                    warp.warp(g, int(token[1:], 16))
                elif token.startswith("ko:"):
                    weaken(g, token[3:])
                elif ":" in token:
                    kind, every, count = token.split(":")
                    for _ in range(int(count)):
                        if kind != "roll":
                            g.step(("circle",), 6)
                        g.step((), int(every) - (0 if kind == "roll" else 6))
                        if kind != "play":
                            shoot(always=False)
                else:
                    g.step(token.split("+"), 6)
                    g.step((), 60)
    except (OSError, EOFError, RuntimeError) as e:
        note = f"FAIL {type(e).__name__}"
    shutil.rmtree(out / "runs" / name, ignore_errors=True)
    print(f"{note} {name}: {len(list(folder.glob('*.png')))} shots, {time.time() - t0:.0f}s", flush=True)
    return note == "ok  "


def dialogs(a):
    """Every system dialog text of the executable in the firmware's own box: each stands in for the autosave notice of a
    cold boot. Values of printf fields are samples."""
    import json
    import extract
    from PIL import Image, ImageChops
    out = Path(a.out) / "dialogs"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    plain = bytes(extract.executable(build_read(a.iso)))
    rows = [r for r in json.loads((ROOT / "script/eboot.json").read_text(encoding="utf-8")) if r["box"] == "dialog"]
    slot = next(r for r in rows if r["id"] == "elf_1931b0")
    with warp.Game(a.iso, Path(a.out) / "runs" / "dialogs") as g:
        g.run.ws.s.settimeout(60)
        for frames, keys in ((300, ()), (6, ("left",)), (60, ()), (6, ("circle",)), (280, ())):
            g.step(keys, frames)
        g.run.save_state(g.out / "notice.ppst")
        for row in rows:
            text = plain[row["offset"]:plain.index(b"\0", row["offset"])]
            text = text.replace(b"%s", b"1024 KB").replace(b"%x", b"80110305").replace(b"%d", b"1024")
            assert len(text) <= slot["size"], row["id"]     # the byte behind the slot is its terminator
            g.reload(g.out / "notice.ppst")
            g.write(0x08803FAC + slot["offset"], text.ljust(slot["size"], b"\0"))
            g.step(("cross",), 6)
            g.step((), 240)
            g.run.shot("v.png")
            shutil.copy(g.out / "v.png", out / f"{row['id'][4:]}.png")
    shutil.rmtree(Path(a.out) / "runs" / "dialogs", ignore_errors=True)
    shots = sorted(out.glob("*.png"))
    first = Image.open(shots[0]).convert("RGB")
    same = sum(ImageChops.difference(first, Image.open(p).convert("RGB")).getbbox() is None for p in shots[1:])
    print(f"{len(shots)} dialogs, {same} look like the first")
    return len(shots) == len(rows) and same <= 1


def build_read(iso):
    import build
    import extract
    return build.read(extract.EBOOT, iso=iso)[extract.EBOOT]


def chosen(a):
    every = routes(a.iso)
    return {n: r for n, r in every.items() if not a.only or any(fnmatch.fnmatch(n, p) for p in a.only.split(","))}


def run(a):
    todo = chosen(a)
    warp.claim(a.out, a.iso)
    with ThreadPoolExecutor(a.jobs) as pool:
        shown = pool.submit(dialogs, a) if not a.only else None
        ok = list(pool.map(lambda i: play(a, i[0], *i[1]), todo.items()))
        ok += [shown.result()] if shown else []
    print(f"{sum(ok)}/{len(ok)} routes in {a.out}")
    if all(ok) and not a.only:
        warp.finish(a.out, a.iso)
    sys.exit(not all(ok))


def sheets(a):
    """Two full frames at double size, one below the other (reviewers could not read small labels at 1:1); --names DIR takes the shot list of that tour (the English one) instead of a.dir's."""
    from PIL import Image
    out = tour.sheet_dir(a)
    made = 0
    names = Path(a.names or a.dir)
    for folder in sorted(p for p in names.iterdir() if p.is_dir() and p.name not in ("runs", "bases")):
        shots = [p.name for p in sorted(folder.glob("*.png"))]
        for i in range(0, len(shots), PER_SHEET):
            group = shots[i:i + PER_SHEET]
            sheet = Image.new("RGB", (960, len(group) * 552 - 8), (64, 0, 64))
            for k, shot in enumerate(group):
                if (path := Path(a.dir) / folder.name / shot).exists():
                    sheet.paste(Image.open(path).convert("RGB").resize((960, 544), Image.NEAREST), (0, k * 552))
            sheet.save(out / f"{a.prefix}{folder.name}_{i // PER_SHEET:02d}.png")
            made += 1
    print(f"{made} sheets in {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r, ls, s, d = (sub.add_parser(c) for c in ("run", "list", "sheets", "dialogs"))
    r.add_argument("--states", default=str(ROOT / "work/qa/scenes"))
    r.add_argument("--jobs", type=int, default=5)
    for p in (r, d):
        p.add_argument("--out", default=str(ROOT / "work/qa/screens_en"))
    for p in (r, ls, d):
        p.add_argument("--iso", default=str(warp.ISO))
        p.add_argument("--only")
    s.add_argument("dir")
    s.add_argument("to")
    s.add_argument("--names")
    s.add_argument("--prefix", default="screens_")
    a = ap.parse_args()
    if a.cmd == "list":
        for name, (state, keys) in chosen(a).items():
            print(name, state, keys, sep="\t")
    else:
        sys.exit({"run": run, "sheets": sheets, "dialogs": lambda a: not dialogs(a)}[a.cmd](a))


if __name__ == "__main__":
    main()
