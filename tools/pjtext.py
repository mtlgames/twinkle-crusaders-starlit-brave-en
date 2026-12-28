"""PJADV textdata, typed scenario references and relocation. Offsets are in joined files."""
import struct
from collections import defaultdict

import writelog
from debug import pjadv
from tbl import Table


def cp932_lines():
    """Use Python's canonical CP932 mappings. Table escapes unknown and alternate bytes."""
    yield "09={tab}"
    yield "0A={lf}"
    yield r"20=\s"
    for code in range(0x21, 0x10000):
        if 0x100 <= code < 0x8140:
            continue
        raw = code.to_bytes(1 if code < 256 else 2, "big")
        try:
            char = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(char) == 1 and char.encode("cp932") == raw:
            yield f"{code:02X}={char}"


JP = Table(cp932_lines())

# Opcode -> argument index -> use. A zero name or message means absent.
FIELDS = {
    "030080": {1: "speaker", 2: "dialogue"},
    "030003": {1: "digit"},
    "0d0001": {0: "label"},
    "0001f0": {0: "mode_key"},
    "000106": {0: "character_key"},
    "2001f0": {0: "stage_key"},
}
DATA = {"label", "mode_key", "character_key", "stage_key", "battle_name", "digit", "battle_caption", "calendar"}


def references(scenario):
    """Yield (pointer field offset, target, use, speaker offset) for every non-null reference."""
    if scenario[:12] != b"PJADV_SF0001":
        raise ValueError("bad scenario header")
    end = 32
    for pos, op, args in pjadv.records(scenario):
        if end in pjadv.BAD_WORDS and scenario[end:end + 8] == struct.pack("<II", 0x30000000, 0x40000000):
            end += 8
        if pos != end:
            raise ValueError(f"unparsed scenario at {end:#x}")
        end = pos + 4 * (1 + len(args))
        for index, role in FIELDS.get(op, {}).items():
            target = args[index]
            if not target and op == "030080":
                continue
            yield pos + 4 * (index + 1), target, role, args[1] if role == "dialogue" else 0
    if end != len(scenario):
        raise ValueError(f"unparsed scenario tail at {end:#x}")


def entries(textdata, scenario, lang="en"):
    """Keep the viewer's zero-based IDs even for keys and whitespace."""
    raw = pjadv.strings(textdata)
    if textdata[:16] != struct.pack("<12sI", b"PJADV_TF0001", len(raw)):
        raise ValueError("bad textdata count or signature")
    lines = {pos: JP.decode(value, length=len(value))[0] for pos, value in raw}
    pointers = defaultdict(list)
    speakers = defaultdict(dict)
    roles = {}
    for at, target, role, who in references(scenario):
        if target not in lines:
            raise ValueError(f"scenario {at:#x} points outside string starts: {target:#x}")
        if roles.setdefault(target, role) != role:
            raise ValueError(f"mixed uses at {target:#x}")
        pointers[target].append(at)
        if who:
            speakers[target][lines[who]] = None

    end = 16
    for number, (pos, value) in enumerate(raw):
        end_expected = pos + len(value) + 2
        if pos != end or textdata[end_expected - 2:end_expected] != b"\0\0":
            raise ValueError(f"bad string boundary at {pos:#x}")
        end = end_expected
        role = roles[pos]
        yield dict(id=str(number), offset=pos, ptr=pointers[pos], jp=lines[pos], **{lang: ""},
                   box=role, speaker=" / ".join(speakers[pos]), status="data" if role in DATA else "todo")
    if end != len(textdata):
        raise ValueError(f"unparsed textdata at {end:#x}")


def relocate(textdata, scenario, replacements=None, *, rotate=False):
    """Rebuild both joined files. replacements maps original byte offsets to encoded payloads.
    rotate moves the last item to the front for the relocation probe only.
    """
    replacements = replacements or {}
    rows = pjadv.strings(textdata)
    if rotate:
        rows = rows[-1:] + rows[:-1]
    pool = bytearray(textdata[:16])
    moved = {}
    for pos, raw in rows:
        value = replacements.get(pos, raw)
        if not value or b"\0" in value:
            raise ValueError(f"invalid payload at {pos:#x}")
        moved[pos] = len(pool)
        pool.extend(value + b"\0\0")
    if replacements.keys() - moved.keys():
        raise ValueError("unknown textdata offset")
    script = bytearray(scenario)
    for at, target, _, _ in references(scenario):
        writelog.put("scenario", script, at, struct.pack("<I", moved[target]), f"pointer to {target:#x}")
    return bytes(pool), bytes(script)
