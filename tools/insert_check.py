"""insert_check.py: phase 7's done-when, one command (docs/status.json).

    python -X utf8 tools/insert_check.py

1. tests and the text lint (check.py), which covers control codes
2. docs/polish.md is fully ticked
3. every English line fits its measured box (the skill's boxes.py over the text the build writes)
4. a fresh build writes only where it should: the listed disc files and their directory records, the listed
   archive entries (every redrawn texture and sprite record among them), the string slots and known patches of the
   executable, and the title in PARAM.SFO
5. read back and decoded, it holds what it should (verify.py): every string and pointer, every sprite record and
   texture copy, and no byte without a logged write behind it
6. no Japanese is left but what docs/jp-known.tsv lists (jp_scan.py)

The pre-commit hook runs this."""
import json
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import cpk
import engine
import extract
import gfx
import iso9660
import jp_scan
import sprites
import verify
import windows_text
import writelog
import xmb
from debug import pjadv

WORK = ROOT / "work/check"
ARCHIVES = {name: build.DISK.format(name) for name in ("BATTLE", "GAMEINIT", "GRAPHIC", "KCARD")}
FILES = {extract.EBOOT, extract.SFO, build.MOVIE, *ARCHIVES.values(), *xmb.PATHS}


def run(*args):
    return subprocess.call([sys.executable, "-X", "utf8", *args], cwd=ROOT)


def rows():
    for path in sorted(extract.SCRIPT.glob("*.json")):
        yield from json.loads(path.read_text(encoding="utf-8"))


def boxes():
    WORK.mkdir(parents=True, exist_ok=True)
    text = WORK / "text.tsv"
    windows_text.export(rows(), windows_text.final, text)
    return run("tools/skill.py", "boxes.py", str(text), "docs/boxes.tsv")


def listing(path):
    with path.open("rb") as f:
        return {p: (lba, size, rec) for p, lba, size, rec in iso9660.listing(f)}


def file_bytes(f, entry):
    f.seek(entry[0] * 2048)
    return f.read(entry[1])


def sectors(size):
    return (size + 2047) // 2048


def outside(old_path, new_path, old, new, changed):
    """Problems with bytes that differ anywhere but in the changed files, their directory records and the volume size."""
    free = {s for p in changed for s in range(old[p][0], old[p][0] + sectors(old[p][1]))}
    records = [(16 * 2048 + 80, 16 * 2048 + 88)]
    for p in changed:
        records.append((old[p][2] + 2, old[p][2] + 18))
    patched = {b for start, end in records for b in range(start, end)}
    bad = []
    size = old_path.stat().st_size
    with old_path.open("rb") as a, new_path.open("rb") as b:
        for at in range(0, size, 1 << 20):
            x, y = a.read(1 << 20), b.read(1 << 20)
            if x == y[:len(x)]:
                continue
            for s in range(0, len(x), 2048):
                if x[s:s + 2048] == y[s:s + 2048] or (at + s) // 2048 in free:
                    continue
                wrong = [at + i for i in range(s, min(s + 2048, len(x))) if x[i] != y[i] and at + i not in patched]
                if wrong:
                    bad.append(f"disc byte {wrong[0]:#x} changed outside the translated files")
    appended = {s for p in changed for s in range(new[p][0], new[p][0] + sectors(new[p][1]))}
    stray = set(range(size // 2048, new_path.stat().st_size // 2048)) - appended
    if stray:
        bad.append(f"{len(stray)} appended sectors belong to no changed file")
    return bad[:10]


def executable(a, b):
    """The decrypted executables through romdiff.py, with every range the build may write."""
    if len(a) != len(b):
        return ["the executable changed size"]
    ranges = [(row["offset"], row["size"]) for row in rows()
              if row["id"].startswith("elf_") and row["status"] != "data"]
    import cells
    ranges += [(at, 24) for at, _, _ in cells.patches()]
    # engine.py: the three archive mounts and the five dialog fixups
    ranges += [(at, 4) for at in (0x88824, 0x88910, 0x88978, 0x109384, 0x109428, 0x109524, 0x109a8c, 0x109af4)]
    ranges += [(at, 4 * len(new)) for at, (_, new) in
               (engine.BACKLOG_CODE | engine.CARD_STARS | engine.PITCH_CODE).items()]
    ranges.append((engine.STEPS_AT, 128))
    paths = WORK / "eboot_old.elf", WORK / "eboot_new.elf"
    for path, data in zip(paths, (a, b)):
        path.write_bytes(data)
    allowed = [f"{at:X}-{at + size - 1:X}" for at, size in ranges]
    return ["romdiff.py: writes outside the executable's ranges"] if run(
        "tools/romdiff.py", *map(str, paths), *allowed) else []


def title(old, new):
    keys, _, count = struct.unpack_from("<III", old, 8)
    allowed = set()
    row = extract.title_entry(old, "en")
    allowed.update(range(row["offset"], row["offset"] + row["max"]))
    for at in range(20, 20 + 16 * count, 16):
        if old.startswith(b"TITLE\0", keys + struct.unpack_from("<H", old, at)[0]):
            allowed.update(range(at + 4, at + 8))
    if len(old) != len(new) or any(x != y and i not in allowed for i, (x, y) in enumerate(zip(old, new))):
        return ["PARAM.SFO changed outside its title"]
    return []


def textures():
    """Ids the build redraws."""
    ids = {xmb.LOGO}
    for group in gfx.groups():
        ids.update(key for row in gfx.parse(group) if row["style"] != "keep" for key in row["ids"])
    return ids


def member_names(archive):
    """Entry names as work/gfx_all.tsv spells them: dir/name, .dupN from the second copy on."""
    seen = {}
    for e in archive.entries:
        key = f"{e.dir}/{e.name}" if e.dir else e.name
        seen[key] = seen.get(key, -1) + 1
        yield key + (f".dup{seen[key]}" if seen[key] else "")


def archive_entries(name, old, new, ids):
    """Only the entries the translation owns changed, and all of them did."""
    want = set()
    for line in (ROOT / "work/gfx_all.tsv").read_text(encoding="utf-8").splitlines():
        key, source = line.split("\t")[:2]
        archive, _, member = source.partition("/")
        if key in ids and archive == name:
            if ".zip/" in member:
                member = member[:member.index(".zip/") + 4]
            want.add(member)
    a, b = cpk.Archive(old), cpk.Archive(new)
    names = list(member_names(a))
    if names != list(member_names(b)):
        return [f"{name}: the entry list changed"]
    if name == "GAMEINIT":
        want |= {names[i] for i, e in enumerate(a.entries)
                 if (e.dir == "scenario" and e.name in ("textdata.bin", "scenario.bin"))
                 or (e.dir == "font/sulakyapi12" and e.name in ("abc.w_abc", "font12_1.tm2"))
                 or i in xmb.SAVE or (sprites.edited() and e.name in ("GraphicARC.bin", "AnmARC.bin"))}
    got = {names[i] for i in range(len(names)) if a.read(i) != b.read(i)}
    return ([f"{name}: changed but not the translation's: {sorted(got - want)[:5]}"] if got - want else []) + \
           ([f"{name}: not re-imported: {sorted(want - got)[:5]}"] if want - got else [])


def disc():
    out = build.build()
    old, new = listing(build.ISO), listing(out)
    if old.keys() != new.keys():
        return ["the disc's file list changed"]
    bad = []
    with build.ISO.open("rb") as a, out.open("rb") as b:
        changed = {p for p in old if old[p][1] != new[p][1] or file_bytes(a, old[p]) != file_bytes(b, new[p])}
        if changed != FILES:
            bad.append(f"changed files differ from the expected list: {sorted(changed ^ FILES)}")
        if moved := [p for p in old if p not in changed and old[p] != new[p]]:
            bad.append(f"unchanged files moved: {moved[:5]}")
        elf = [extract.executable(file_bytes(f, t[extract.EBOOT])) for f, t in ((a, old), (b, new))]
        sfo = [file_bytes(a, old[extract.SFO]), file_bytes(b, new[extract.SFO])]
        bad += executable(*elf)
        bad += title(*sfo)
        bad += verify.write_logs({"eboot": elf, "sfo": sfo}, WORK)
        entries = list(rows())
        story = sorted((row for row in entries if row["id"].isdecimal()), key=lambda row: int(row["id"]))
        bad += verify.slots(entries, elf[1], sfo[1])
        ids, written = textures(), Counter()
        images = {entry: file_bytes(b, new[path]) for entry, path in xmb.SAVE.items()}
        for name, path in ARCHIVES.items():
            before, after = file_bytes(a, old[path]), file_bytes(b, new[path])
            if problems := archive_entries(name, before, after, ids):
                bad += problems
                continue
            problems, done = verify.archive(name, before, after, story, {p: images[i] for i, p in xmb.SAVE.items()},
                                            list(member_names(cpk.Archive(before))))
            bad += problems
            written += done
        planned = verify.planned_textures(ids)
        if planned != written:
            bad.append(f"texture copies: {sum((planned - written).values())} not written, "
                       f"{sum((written - planned).values())} not planned")
        if writelog.LOG:
            bad.append(f"logged writes for unchanged data: {sorted(writelog.LOG)[:5]}")
    return bad + outside(build.ISO, out, old, new, changed)


def open_polish(text):
    """Unticked tasks, indented ones included."""
    return [line for line in text.splitlines() if line.lstrip().startswith("- [ ]")]


def main():
    failed = []
    if run("tools/check.py"):
        failed.append("check.py")
    ticks = open_polish((ROOT / "docs/polish.md").read_text(encoding="utf-8"))
    print(f"polish: {len(ticks)} open lines")
    if ticks:
        failed.append("polish")
    if boxes():
        failed.append("boxes")
    bad = disc()
    print(f"disc: {len(bad)} problems", *bad, sep="\n  ")
    if bad:
        failed.append("disc")
    bad = jp_scan.problems(jp_scan.hits(build.OUT), jp_scan.known())
    print(f"japanese: {len(bad)} problems", *bad[:30], sep="\n  ")
    if bad:
        failed.append("japanese")
    print("FAILED: " + ", ".join(failed) if failed else "phase 7 holds")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
