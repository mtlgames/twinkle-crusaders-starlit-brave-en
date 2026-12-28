"""verify.py: read the built disc's contents back, decoded, and hold them to their sources and to the write log.

Used by insert_check.py, after build.build() in the same process. Every function returns a list of problems."""
import hashlib
import io
import struct
import subprocess
import sys
import zipfile
import zlib
from collections import Counter
from pathlib import Path

import build
import cpk
import crilayla
import engine
import extract
import gfx
import pjchunks
import romdiff
import sprites
import tm2
import windows_text
import writelog
import xmb
from debug import pjadv

ROOT = Path(__file__).resolve().parents[1]


def payload(row):
    return windows_text.final(row).encode("ascii")


def script(rows, textdata, scenario, new_textdata, new_scenario):
    """rows: the story entries in id order. Every string is its source (the original bytes for data entries), laid out
    back to back; every pointer slot holds its string's new start; besides these and the backlog's box, no scenario byte
    differs."""
    old, new = pjadv.strings(textdata), pjadv.strings(new_textdata)
    if len(new) != len(rows) or len(old) != len(rows) or new_textdata[:16] != textdata[:16]:
        return [f"textdata: {len(new)} strings for {len(rows)} entries, or another header"]
    bad, end = [], 16
    expected = bytearray(scenario)
    slots = {}
    for row, (_, original), (at, value) in zip(rows, old, new):
        stop = at + len(value)
        if at != end or new_textdata[stop:stop + 2] != b"\0\0":
            bad.append(f"textdata: string {row['id']} is not where the one before it ends")
        end = stop + 2
        if value != (original if row["status"] == "data" else payload(row)):
            bad.append(f"textdata: string {row['id']} is not its source")
        for slot in row["ptr"]:
            struct.pack_into("<I", expected, slot, at)
            slots[slot] = row["id"]
    for at, (_, value) in engine.BACKLOG_BOX.items():
        struct.pack_into("<I", expected, at, value)
    if end != len(new_textdata):
        bad.append("textdata: bytes after the last string")
    if len(new_scenario) != len(expected):
        return bad + ["scenario: size changed"]
    if new_scenario != bytes(expected):
        wrong = [i for i, (x, y) in enumerate(zip(expected, new_scenario)) if x != y]
        slot = wrong[0] - wrong[0] % 4
        what = f"the pointer of string {slots[slot]}" if slot in slots else "a byte that no pointer owns"
        bad.append(f"scenario: {len(wrong)} wrong bytes, first at {wrong[0]:#x}, {what}")
    return bad


def slots(rows, elf, sfo):
    """The strings the build puts into the executable and PARAM.SFO, read back from their slots."""
    bad = []
    for row in rows:
        if row["status"] != "data" and row["id"].startswith(("elf_", "sfo_")):
            data, at, size = (sfo, row["offset"], row["max"]) if row["id"].startswith("sfo_") else (
                elf, row["offset"], row["size"])
            if data[at:at + size] != payload(row).ljust(size, b"\0"):
                bad.append(f"{row['id']}: the built slot is not its source")
    return bad


def logged(label, old, new, writes):
    """romdiff.py --writes with no allowed range, and a length that the writes explain."""
    errors = romdiff.check(old, new, [], writes)[0]
    if len(new) != max([len(old)] + [at + len(data) for at, _, data, _ in writes]):
        errors.append("size differs from the writes")
    return [f"{label}: {e}" for e in errors[:3]]


def leaves(name, stored):
    """{leaf: bytes} of one archive member, decoded. Leaf names are insert_gfx.member's."""
    raw = crilayla.decompress(stored)
    if not name.endswith(".zip"):
        return {"": raw}
    if raw[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            return {str(n): z.read(info) for n, info in enumerate(z.infolist())}
    csize, usize = struct.unpack_from(">II", raw)
    data = zlib.decompress(raw[8:8 + csize])
    if len(data) != usize:
        raise ValueError(f"{name}: wrong unpacked size")
    return {"": data}


def zip_names(stored):
    raw = crilayla.decompress(stored)
    if raw[:2] != b"PK":
        return []
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        return [i.filename for i in z.infolist()]


def pictures(data):
    """{pixel offset: texture id} of a TIM2 file."""
    return {head["off"] + head["hdr"]: hashlib.md5(pix + pal + str((head["w"], head["h"])).encode()).hexdigest()[:12]
            for head, pix, pal in tm2.pictures(data)}


def sprite_records(member, old, new, plan):
    """The sprite or animation archive: each planned record is the plan's and matches its log; the rest are untouched."""
    (a, a_last), (b, b_last) = sprites.members(old), sprites.members(new)
    if [n for n, _ in a] != [n for n, _ in b] or a_last != b_last:
        return [f"{member}: the record list changed"]
    bad, seen = [], set()
    for (name, before), (_, after) in zip(a, b):
        key = name.split(b"\0")[0].decode("ascii")
        if key in plan:
            seen.add(key)
            if sprites.unpack(after) != plan[key]:
                bad.append(f"{member}: {key} is not the planned record")
            bad += logged(f"{member}/{key}", sprites.unpack(before), sprites.unpack(after),
                          writelog.LOG.pop(f"{member}/{key}", []))
        elif before != after:
            bad.append(f"{member}: {key} changed without a planned edit")
    if seen != set(plan):
        bad.append(f"{member}: planned records missing: {sorted(set(plan) - seen)[:5]}")
    return bad


def script_members(old, new, rows):
    """textdata.bin and scenario.bin of GAMEINIT: {name: stored bytes} old and new."""
    bad = []
    for name, stored in new.items():
        prefix = name.removesuffix(".bin")
        names = [n.rstrip(b"\0").decode("ascii") for _, n in pjchunks.INDEX.iter_unpack(
            stored[:pjchunks.INDEX.unpack_from(stored)[0]])][:-1]
        if names != [f"{prefix}{i:03}.zip" for i in range(len(names))]:
            bad.append(f"{name}: chunk names changed")
    textdata, scenario = (pjchunks.joined(old[n]) for n in ("textdata.bin", "scenario.bin"))
    new_textdata, new_scenario = (pjchunks.joined(new[n]) for n in ("textdata.bin", "scenario.bin"))
    bad += script(rows, textdata, scenario, new_textdata, new_scenario)
    return bad + logged("scenario", scenario, new_scenario, writelog.LOG.pop("scenario", []))


def archive(name, old, new, rows, disc_files, names):
    """Every changed member of one CPK, decoded. disc_files: the built XMB images; names: member names, .dupN added.
    Returns (problems, Counter of (archive, member, texture id) written)."""
    a, b = cpk.Archive(old), cpk.Archive(new)
    bad, textures, scripts = [], Counter(), ({}, {})
    for i, e in enumerate(a.entries):
        before, after = a.read(i), b.read(i)
        if before == after:
            continue
        label = f"{name}/{names[i]}"
        if name == "GAMEINIT" and e.dir == "scenario" and e.name in ("textdata.bin", "scenario.bin"):
            scripts[0][e.name], scripts[1][e.name] = before, after
        elif e.name in ("GraphicARC.bin", "AnmARC.bin"):
            edits = sprites.edited()
            plan = edits if e.name == "GraphicARC.bin" else sprites.animated(edits)
            bad += sprite_records(e.name, crilayla.decompress(before), crilayla.decompress(after), plan)
        elif name == "GAMEINIT" and i in xmb.SAVE:
            if after != disc_files[xmb.SAVE[i]]:
                bad.append(f"{label}: not the built XMB image")
        else:
            x, y = leaves(e.name, before), leaves(e.name, after)
            if x.keys() != y.keys() or (e.name.endswith(".zip") and zip_names(before) != zip_names(after)):
                bad.append(f"{label}: the files inside changed")
                continue
            for leaf, data in x.items():
                writes = writelog.LOG.pop(f"{name}/{i}/{leaf}", [])
                if writes:
                    found = pictures(data)
                    for at, _, _, key in writes:
                        if found.get(at) != key:
                            bad.append(f"{label}: texture {key} written at {at:#x}, which is not its picture")
                        textures[name, names[i], key] += 1
                if e.dir == "font/sulakyapi12":
                    writes += writelog.LOG.pop(e.name, [])
                if writes or data != y[leaf]:
                    bad += logged(f"{label}:{leaf}", data, y[leaf], writes)
    if scripts[0]:
        bad += script_members(*scripts, rows)
    return bad, textures


def planned_textures(ids):
    """Counter of (archive, member, texture id): every copy the disc has of a redrawn texture."""
    out = Counter()
    for line in (ROOT / "work/gfx_all.tsv").read_text(encoding="utf-8").splitlines():
        key, source = line.split("\t")[:2]
        if key in ids:
            archive_name, _, member = source.partition("/")
            if ".zip/" in member:
                member = member[:member.index(".zip/") + 4]
            out[archive_name, member, key] += 1
    return out


def write_logs(files, work):
    """files: {log target: (clean, built)}. romdiff.py --writes on each, with no allowed range."""
    bad = []
    for target, (before, after) in files.items():
        paths = [work / f"{target}_old.bin", work / f"{target}_new.bin", work / f"writes_{target}.txt"]
        paths[0].write_bytes(before)
        paths[1].write_bytes(after)
        writelog.save(target, paths[2])
        writelog.LOG.pop(target, None)
        if subprocess.call([sys.executable, "-X", "utf8", "tools/romdiff.py", *map(str, paths[:2]), "--writes",
                            str(paths[2])], cwd=ROOT):
            bad.append(f"romdiff.py --writes: {target}")
    return bad
