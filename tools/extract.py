"""Extract untranslated script JSON, or build an isolated pointer relocation probe.

    python -X utf8 tools/extract.py dump
    python -X utf8 tools/extract.py probe
"""
import argparse
import json
import re
import struct
import tempfile
from pathlib import Path

import pyeboot

import build
import check_rom
import cpk
import crilayla
import iso9660
import pjchunks
import pjtext
from debug import pjadv

SCRIPT = build.ROOT / "script"
PROBE = build.ROOT / "work" / "relocated.iso"
BATTLE = "/PSP_GAME/USRDIR/DISK2/BATTLE.CPK"
EBOOT = "/PSP_GAME/SYSDIR/EBOOT.BIN"
SFO = "/PSP_GAME/PARAM.SFO"
CAPTIONS = "bv_sb002_nan1.bbn"


def disc_files(*paths):
    with build.ISO.open("rb") as f:
        files = {p: (lba, n) for p, lba, n, _ in iso9660.listing(f)}
        for path in paths:
            lba, size = files[path]
            f.seek(lba * 2048)
            yield f.read(size)


def executable(data):
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "EBOOT.BIN", Path(tmp) / "EBOOT.ELF"
        src.write_bytes(data)
        if not pyeboot.decrypt(str(src), str(dst)):
            raise ValueError("cannot read EBOOT")
        return dst.read_bytes()


def battle_files(data):
    archive = cpk.Archive(data)
    for i, entry in enumerate(archive.entries):
        if entry.name.endswith(".bbn"):
            raw = crilayla.decompress(archive.read(i))
            yield entry.name, bytes(c ^ ((0xC5 + j * 0x5C) & 255) for j, c in enumerate(raw))


def originals():
    eboot, sfo, battle = disc_files(EBOOT, SFO, BATTLE)
    return (*pjadv.scripts(build.ISO), executable(eboot), sfo, dict(battle_files(battle)))


# Half-open byte spans of NUL-delimited strings including verified padding.
# The byte immediately after the last menu key is a flag, not alignment.
ELF_RANGES = (
    (0x17DD74, 0x17DEB4, "save_info"),
    (0x190820, 0x19088C, "calendar"),
    (0x1908BC, 0x19093B, "mode_key"),
    (0x190954, 0x190964, "label"),
    (0x1917A8, 0x1917C0, "greeting"),
    (0x191CE0, 0x191D14, "input_prompt"),
    (0x19200C, 0x192092, "install_info"),
    (0x192404, 0x1924B4, "dialog"),
    (0x1924BC, 0x192540, "dialog"),
    (0x192818, 0x193404, "dialog"),
    (0x19417C, 0x19436C, "battle_name"),
    (0x194850, 0x194954, "character_key"),
)


def slot(source, offset, raw, box, lang):
    return dict(id=f"{source}_{offset:06x}", offset=offset, size=len(raw),
                jp=pjtext.JP.decode(raw, length=len(raw))[0], **{lang: ""}, box=box,
                status="data" if box in pjtext.DATA else "todo")


def elf_entries(elf, lang):
    """ptr is for literal file pointers only. Instructions require separate code analysis."""
    for start, end, box in ELF_RANGES:
        pos = start
        while pos < end:
            stop = elf.index(0, pos, end)
            if stop == pos:
                raise ValueError(f"unexpected empty ELF string at {pos:#x}")
            row = slot("elf", pos, elf[pos:stop], box, lang)
            addr = struct.pack("<I", pos + 0x08803FAC)
            row["ptr"] = [m.start() for m in re.finditer(re.escape(addr), elf)]
            yield row
            pos = stop + 1
            while pos < end and not elf[pos]:
                pos += 1


def title_entry(sfo, lang):
    keys, data, count = struct.unpack_from("<III", sfo, 8)
    for i in range(count):
        key, fmt, length, capacity, offset = struct.unpack_from("<HHIII", sfo, 20 + 16 * i)
        if sfo.startswith(b"TITLE\0", keys + key):
            pos = data + offset
            if fmt != 0x204 or sfo[pos + length - 1] or length > capacity:
                raise ValueError("unexpected SFO TITLE layout")
            return dict(id="sfo_title", offset=pos, size=length - 1, max=capacity - 1,
                        jp=sfo[pos:pos + length - 1].decode("utf-8"), **{lang: ""},
                        box="disc_title", status="todo")
    raise ValueError("missing SFO TITLE")


def captions(files, lang):
    """Only uncommented, non-ASCII portions of voice list rows are possible captions."""
    for name, data in files.items():
        if not name.startswith("bv_"):
            continue
        for m in re.finditer(rb"[^\r\n]+", data):
            line = m[0].partition(b"//")[0].rstrip(b" \t")
            if line.isascii():
                continue
            if name != CAPTIONS or b'.ogg"' not in line:
                raise ValueError(f"unclassified voice list text in {name} at {m.start()}")
            start = line.index(b'.ogg"') + 5
            value = line[start:].lstrip(b", \t")
            row = slot("nan1", m.start() + len(line) - len(value), value, "battle_caption", lang)
            row["status"] = "investigate"
            yield row


def documents(textdata, scenario, elf, sfo, files, lang="en"):
    docs = {}
    for row in pjtext.entries(textdata, scenario, lang):
        if row["jp"].startswith("###"):
            section = f"pj_{int(row['id']):04d}_{row['jp'][3:]}"
            docs[section] = []
        docs[section].append(row)
    docs["eboot"] = list(elf_entries(elf, lang))
    docs["param"] = [title_entry(sfo, lang)]
    docs["bv_sb002_nan1"] = list(captions(files, lang))
    return docs


def dump(docs, folder=SCRIPT):
    folder.mkdir(exist_ok=True, parents=True)
    for name, rows in docs.items():
        path = folder / (name + ".json")
        if path.exists():
            raise FileExistsError(f"refusing to overwrite {path}")
    for name, rows in docs.items():
        with (folder / (name + ".json")).open("x", encoding="utf-8", newline="\n") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print(f"{sum(map(len, docs.values()))} entries in {len(docs)} files under {folder}")


def script_archive(original, textdata, scenario):
    archive = cpk.Archive(original)
    payloads = {"textdata.bin": textdata, "scenario.bin": scenario}
    edits = {i: pjchunks.repack(archive.read(i), payloads[e.name])
             for i, e in enumerate(archive.entries) if e.dir == "scenario" and e.name in payloads}
    if len(edits) != len(payloads):
        raise ValueError("unexpected GAMEINIT scenario directory")
    return archive.rebuild(edits)


def probe():
    moved = pjtext.relocate(*pjadv.scripts(build.ISO), rotate=True)
    original, = disc_files(pjadv.CPK)
    PROBE.parent.mkdir(exist_ok=True)
    iso9660.patch(build.ISO, PROBE, {pjadv.CPK: script_archive(original, *moved)})
    if pjadv.scripts(PROBE) != moved:
        raise ValueError("relocation probe readback failed")
    print(PROBE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("dump", "probe"))
    args = parser.parse_args()
    check_rom.check()
    if args.command == "dump":
        dump(documents(*originals()))
    else:
        probe()
