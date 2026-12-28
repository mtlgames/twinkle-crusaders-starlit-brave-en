"""gfxdump.py: unpack every CPK and dump each unique texture, keyed as in docs/re/graphics.tsv.

    python -X utf8 tools/gfxdump.py [--disc work/iso] [--out work/gfx_all]

Writes <out>/<key>.png (key = md5 of pixels, palette and size, 12 hex digits) and <out>.tsv with one row per copy:
key, source (CPK/name[.dupN][/member]), picture index, width, height.
"""
import argparse
import hashlib
import io
import struct
import sys
import zipfile
import zlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import crilayla
import tm2
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import cpk

ARCHIVES = ("BATTLE", "GAMEINIT", "GRAPHIC", "KCARD")


def members(disc):
    """Yield (source name, bytes) for every file in the CPKs, with the zip wrappers opened."""
    for name in ARCHIVES:
        path = disc / "PSP_GAME" / "USRDIR" / "DISK2" / f"{name}.CPK"
        _, entries = cpk.open_cpk(str(path))
        data = path.read_bytes()
        seen = Counter()
        for e in entries:
            key = f"{e.dir}/{e.name}" if e.dir else e.name
            seen[key] += 1
            source = f"{name}/{key}" + (f".dup{seen[key] - 1}" if seen[key] > 1 else "")
            raw = crilayla.decompress(data[e.off:e.off + e.csize])
            if not key.endswith(".zip"):
                yield source, raw
            elif raw[:2] == b"PK":
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    for member in z.namelist():
                        yield f"{source}/{member}", z.read(member)
            else:
                csize, usize = struct.unpack_from(">II", raw)
                if csize:
                    out = zlib.decompress(raw[8:8 + csize])
                    assert len(out) == usize, source
                    yield source, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--disc", default=str(ROOT / "work" / "iso"))
    ap.add_argument("--out", default=str(ROOT / "work" / "gfx_all"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, seen = [], set()
    for source, data in members(Path(args.disc)):
        if data[:4] != b"TIM2":
            continue
        for i, (head, pix, pal) in enumerate(tm2.pictures(data)):
            key = hashlib.md5(pix + pal + str((head["w"], head["h"])).encode()).hexdigest()[:12]
            if key not in seen:
                tm2.decode(head, pix, pal).save(out / f"{key}.png")
                seen.add(key)
            rows.append((key, source, i, head["w"], head["h"]))
    Path(f"{out}.tsv").write_text("".join("\t".join(map(str, r)) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} pictures, {len(seen)} unique")


if __name__ == "__main__":
    main()
