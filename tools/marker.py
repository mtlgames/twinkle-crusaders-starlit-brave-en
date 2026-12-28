"""Build the isolated width probe, or rebuild, cold boot, tour and run the width gate."""
import argparse
import json
import re
import struct
import subprocess
import sys

from PIL import Image

import build
import check_rom
import engine
import extract
import iso9660
import pjtext
import windows_text
from debug import pjadv, warp

ISO = build.ROOT / "build" / "markers.iso"
QA = build.ROOT / "work" / "qa" / "boxes"
FOX = "The quick brown fox jumps over the lazy dog. 1234567890 "


def entries():
    for path in sorted(extract.SCRIPT.glob("*.json")):
        yield from json.loads(path.read_text(encoding="utf-8"))


def fill(tag, width):
    return (tag + " " + FOX * 4)[:width - 1] + "!"


def marker(row):
    key, box = row["id"], row["box"]
    if box == "dialogue":
        if key == "62":
            chars = "".join(chr(i) for i in range(32, 127))
            return r"[62]  ASCII\n" + chars[:48] + r"\n" + chars[48:]
        if key == "63":
            return r"\n".join(fill(f"[63.{n}]", w) for n, w in enumerate((50, 50, 48), 1))
        if key == "64":
            return r"[64] A short line."
        if key == "66":
            return r"[66] Testing speed.\s02"
        if int(key) < 80:
            return fill(f"[{key}]", 26)
        widths = (50, 50, 48) if key in ("111", "2402", "2438", "2897") else (50, 50, 16)
        return r"\n".join(fill(f"[{key}]", w) for w in widths)
    if box == "speaker":
        return fill(f"[{key}]", 24)
    if box == "disc_title":
        return fill("[SFO]", 42)
    n = int(key[-4:], 16)
    if box == "dialog":
        suffix = " ".join(re.findall(r"%[dsx]", row["jp"]))
        if n == 0x31b0:
            return "\n".join([fill("[31B0]", 22), "W" * 22, "M" * 22, "w" * 22, fill("[31B0]", 22)])
        if n == 0x2d28:
            return "[2D28] Create data?\n" + "W" * 22
        count = min(row["size"] - len(suffix), 22 if not suffix else 10)
        return fill(f"[{n:04X}]", count) + suffix
    if box == "input_prompt":
        return fill(f"[{n:04X}]", 22)
    return fill(f"[{n:04X}]", min(row["size"], 40))


def make():
    check_rom.check()
    original, eboot, param = extract.disc_files(pjadv.CPK, extract.EBOOT, extract.SFO)
    elf, sfo = bytearray(extract.executable(eboot)), bytearray(param)
    edits = {}
    for row in entries():
        if (row["box"] in pjtext.DATA) != (row["status"] == "data"):
            raise ValueError(f"unexpected text classification: {row['id']}")
        if row["status"] == "data":
            continue
        value = marker(row)
        windows_text.check_fit(row, value)
        data = value.encode("ascii")
        pos = row["offset"]
        if row["id"].isdecimal():
            edits[pos] = data
        elif row["box"] == "disc_title":
            keys, _, count = struct.unpack_from("<III", sfo, 8)
            for i in range(count):
                at = 20 + 16 * i
                if sfo.startswith(b"TITLE\0", keys + struct.unpack_from("<H", sfo, at)[0]):
                    struct.pack_into("<I", sfo, at + 4, len(data) + 1)
            sfo[pos:pos + row["max"]] = data.ljust(row["max"], b"\0")
        else:
            if len(data) > row["size"]:
                raise ValueError(row)
            elf[pos:pos + row["size"]] = data.ljust(row["size"], b"\0")
    moved = pjtext.relocate(*pjadv.scripts(build.ISO), edits)
    print(len(moved[0]), "textdata bytes")
    files = {pjadv.CPK: engine.with_font(extract.script_archive(original, *moved), even=False),
             extract.EBOOT: engine.sign(engine.english_dialogs(engine.disc_archives(elf))), extract.SFO: sfo}
    ISO.parent.mkdir(exist_ok=True)
    iso9660.patch(build.ISO, ISO, files)
    if pjadv.scripts(ISO) != moved:
        raise ValueError("script readback failed")
    with ISO.open("rb") as f:
        for path, lba, length, _ in iso9660.listing(f):
            if path in files:
                f.seek(lba * 2048)
                if f.read(length) != files.pop(path):
                    raise ValueError(f"disc readback failed: {path}")
    if files:
        raise ValueError(f"files missing from disc: {list(files)}")
    print(ISO)


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], check=True, cwd=build.ROOT)


def keyboard():
    tour = QA / "tour"
    with warp.Game(ISO, QA / "keyboard", state=tour / "menu_card.ppst",
                   memstick_from=tour / "bases/unlocked/memstick") as g:
        g.press("circle")
        g.press("-")
        g.run.shot("prompt.png")


def check_ink():
    def ink(image, x, y, width):
        return any(min(image.getpixel((i, j))) >= 225
                   for i in range(x, x + width) for j in range(y, y + 13))

    sample = Image.open(QA / "view/00062.png").convert("RGB")
    for i in range(95):
        line, col = divmod(i, 48)
        if ink(sample, 51 + col * 7, 214 + line * 21, 7) != bool(i):
            raise ValueError(f"printable glyph test failed at {i + 32:#x}")
    for path in ("view/00063.png", "view/02897.png", "tour/taiga_2.png", "tour/makaron_tu_1.png"):
        frame = Image.open(QA / path).convert("RGB")
        for y, last in [(193, 397), (214, 397), (235, 383)]:
            if not ink(frame, 51, y, 7) or not ink(frame, last, y, 1):
                raise ValueError(f"{path}: missing marker or final punctuation at y={y}")
    save = (QA / "tour/bases/title/memstick" / warp.SAVEDIR / "PARAM.SFO").read_bytes()
    for row in entries():
        if row["box"] == "save_info" and marker(row).encode("ascii") + b"\0" not in save:
            raise ValueError(f"missing saved metadata: {row['id']}")


def gate():
    check_ink()
    table = QA / "text.tsv"
    windows_text.export(entries(), marker, table)
    run("tools/skill.py", "boxes.py", table, "docs/boxes.tsv")


def check():
    run("tools/skill.py", "emu.py", ISO, "--out", QA / "boot", "--route", "tools/routes/boot.txt",
        "--smoke", "--shots", "290,650,955,3000", "--timeout", "480")
    run("tools/debug/warp.py", "regen", "--iso", ISO, "--out", QA / "tour", "--jobs", "2",
        "--only", "menu_card,battle_vs,battle_tutorial,load_saved,taiga_2,menu_install,makaron_tu_1")
    keyboard()
    run("tools/debug/warp.py", "view", "62-64,66,111,2897", "--settle", "850", "--narration", "111",
        "--iso", ISO, "--out", QA / "view")
    gate()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    make()
    if args.command == "check":
        check()
