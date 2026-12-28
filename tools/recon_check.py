"""recon_check.py: re-prove the phase 1 findings in docs/re/ against the dump.

    python -X utf8 tools/recon_check.py

Extracts the disc to work/iso when missing. Fails when the text format, the script's string offsets, the battle-data
cipher or the graphics list no longer match the disc.
"""
import csv
import glob
import hashlib
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import crilayla
from gfxdump import members, tm2

ISO = ROOT / "rom" / "Twinkle Crusaders - Starlit Brave.iso"
DISC = ROOT / "work" / "iso"


def joined(data):
    """The file split into zlib chunks behind an index of (u32 offset, char name[24]) entries."""
    count = struct.unpack_from("<I", data)[0] // 28
    offsets = [struct.unpack_from("<I", data, i * 28)[0] for i in range(count)]
    out = b""
    for start, end in zip(offsets, offsets[1:]):
        csize, usize = struct.unpack_from(">II", data, start)
        chunk = zlib.decompress(data[start + 8:start + 8 + csize])
        assert len(chunk) == usize and start + 8 + csize <= end
        out += chunk
    return out


def strings(textdata):
    """{offset: text} of the NUL-terminated cp932 strings."""
    found, i = {}, 16
    while i < len(textdata):
        j = textdata.index(b"\0", i) if b"\0" in textdata[i:] else len(textdata)
        if j > i:
            found[i] = textdata[i:j].decode("cp932")
        i = j + 1
    return found


def records(scenario):
    """Yield (opcode hex, args) for each script record; words with a zero length are not records."""
    i = 32
    while i + 4 <= len(scenario):
        words = scenario[i]
        if not words or i + 4 * words > len(scenario):
            i += 4
            continue
        yield scenario[i + 1:i + 4].hex(), struct.unpack_from(f"<{words - 1}I", scenario, i + 4)
        i += 4 * words


def main():
    check_rom.check()
    if not (DISC / "PSP_GAME").is_dir():
        subprocess.check_call([sys.executable, str(ROOT / "tools" / "iso9660.py"), "x", str(ISO), str(DISC)])
    files = dict(members(DISC))

    text = joined(files["GAMEINIT/scenario/textdata.bin"])
    script = joined(files["GAMEINIT/scenario/scenario.bin"])
    found = strings(text)
    assert text.startswith(b"PJADV_TF0001") and len(found) == struct.unpack_from("<I", text, 12)[0] == 2959
    messages = [args for op, args in records(script) if op == "030080"]
    hits = sum(args[1] in found for args in messages), sum(args[2] in found for args in messages)
    assert len(messages) == 2975 and hits[0] > 2900 and hits[1] > 2900, (len(messages), hits)

    chara = crilayla.decompress(files["BATTLE/Battle/chara.bbn"])
    plain = bytes(c ^ ((0xC5 + i * 0x5C) & 255) for i, c in enumerate(chara)).decode("cp932")
    assert "Assist = " in plain

    ids = set()
    for data in files.values():
        if data[:4] == b"TIM2":
            for head, pix, pal in tm2.pictures(data):
                ids.add(hashlib.md5(pix + pal + str((head["w"], head["h"])).encode()).hexdigest()[:12])
    with open(ROOT / "docs" / "re" / "graphics.tsv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    missing = [r["id"] for r in rows if r["id"] not in ids]
    assert len(rows) >= 447 and not missing, (len(rows), missing[:5])
    for name in glob.glob(str(ROOT / "docs" / "re" / "*.md")):
        assert Path(name).stat().st_size > 200, name
    print(f"recon ok: {len(found)} strings, {len(messages)} messages, {len(ids)} textures, {len(rows)} graphics rows")


if __name__ == "__main__":
    main()
