"""pjadv.py: read the PJADV script and string files out of an ISO (original or built).

scripts(iso) -> (textdata, scenario), both joined from their zlib chunks. Record format: docs/re/text.md."""
import io
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import iso9660
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import cpk

CPK = "/PSP_GAME/USRDIR/DISK2/GAMEINIT.CPK"
BAD_WORDS = (0xB76F0, 0xB7DAC)   # two 8-byte runs in scenario.bin that are not records


def joined(data):
    """A file split into zlib chunks behind an index of (u32 offset, char name[24]) entries."""
    count = struct.unpack_from("<I", data)[0] // 28
    offsets = [struct.unpack_from("<I", data, i * 28)[0] for i in range(count)]
    out = b""
    for start in offsets[:-1]:
        csize, _ = struct.unpack_from(">II", data, start)
        out += zlib.decompress(data[start + 8:start + 8 + csize])
    return out


def scripts(iso):
    with open(iso, "rb") as f:
        lba, length = next((lba, n) for p, lba, n, _ in iso9660.listing(f) if p == CPK)
        f.seek(lba * 2048)
        blob = f.read(length)
    _, _, entries = cpk.parse(blob[:0x800], io.BytesIO(blob))
    found = {}
    for e in entries:
        if e.name in ("textdata.bin", "scenario.bin"):
            assert e.csize == e.size, f"{e.name} is compressed in the CPK"
            found[e.name] = joined(blob[e.off:e.off + e.csize])
    return found["textdata.bin"], found["scenario.bin"]


def strings(textdata):
    """[(offset, bytes)] of the non-empty NUL-terminated strings, in file order: a string's id is its index here."""
    out, i = [], 16
    while i < len(textdata):
        j = textdata.find(b"\0", i)
        j = len(textdata) if j < 0 else j
        if j > i:
            out.append((i, textdata[i:j]))
        i = j + 1
    return out


def records(scenario):
    """Yield (offset, opcode hex, args)."""
    i = 32
    while i + 4 <= len(scenario):
        n = scenario[i]
        if i in BAD_WORDS or not n or i + 4 * n > len(scenario):
            i += 4
            continue
        yield i, scenario[i + 1:i + 4].hex(), struct.unpack_from(f"<{n - 1}I", scenario, i + 4)
        i += 4 * n


def labels(textdata, scenario):
    """[(name, offset)] of the script's ### labels; name is <label>_<nth occurrence>."""
    seen, out = {}, []
    for off, op, args in records(scenario):
        if op != "0d0001":
            continue
        text = textdata[args[0]:textdata.index(b"\0", args[0])].decode("cp932")
        if not text.startswith("###"):
            continue
        seen[text] = seen.get(text, 0) + 1
        out.append((f"{text[3:]}_{seen[text]}", off))
    return out
