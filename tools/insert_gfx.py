"""insert_gfx.py: write redrawn textures into every copy in the four DISK2 archives.

    archives(images, raw)   images {texture id: PIL image}, raw {archive name: CPK bytes} -> {archive name: new bytes}

The copies of a texture are found through work/gfx_all.tsv (tools/gfxdump.py writes it; run it once per clone)."""
import io
import struct
import zipfile
import zlib
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cpk
import crilayla
import gfx
import writelog

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "work/gfx_all.tsv"


def member(raw, images, zipped):
    """New stored bytes of one archive member, the ids written, and {leaf: writes} for writelog. A leaf is the file
    number in a real zip, else ""."""
    logs = defaultdict(list)
    if not zipped:
        data, hits = gfx.replace(raw, images, logs[""])
        return data, hits, dict(logs)
    if raw[:2] == b"PK":
        out, hits = io.BytesIO(), []
        with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
            for n, info in enumerate(src.infolist()):
                data = src.read(info)
                if data[:4] == b"TIM2":
                    data, hit = gfx.replace(data, images, logs[str(n)])
                    hits += hit
                dst.writestr(info, data, info.compress_type)
        return out.getvalue(), hits, dict(logs)
    csize, usize = struct.unpack_from(">II", raw)
    data, hits = gfx.replace(zlib.decompress(raw[8:8 + csize]), images, logs[""])
    if len(data) != usize:
        raise ValueError("texture size changed")
    packed = zlib.compress(data, 9)
    out = struct.pack(">II", len(packed), usize) + packed
    out = out.ljust(len(raw), b"\0") if len(out) <= len(raw) else out + b"\0" * (-len(out) % 4)
    return out, hits, dict(logs)


def packed(args):
    return member(crilayla.decompress(args[0]), *args[1:])


def archives(images, raw, jobs=8):
    want = defaultdict(lambda: defaultdict(set))  # archive -> member name (with .dupN) -> the ids in it
    copies = Counter()
    for line in INDEX.read_text(encoding="utf-8").splitlines():
        key, source = line.split("\t")[:2]
        if key in images:
            name, _, rest = source.partition("/")
            for suffix in (".zip/", ".zip.dup"):  # a member of a real zip, or a duplicate name
                if suffix == ".zip/" and suffix in rest:
                    rest = rest[:rest.index(suffix) + 4]
            want[name][rest].add(key)
            copies[key] += 1
    if missing := set(images) - set(copies):
        raise ValueError(f"textures not in {INDEX}: {sorted(missing)[:8]}")
    result = {}
    with ProcessPoolExecutor(jobs) as pool:
        for name, sources in want.items():
            archive = cpk.Archive(raw[name])
            seen, tasks = Counter(), {}
            for i, e in enumerate(archive.entries):
                key = f"{e.dir}/{e.name}" if e.dir else e.name
                seen[key] += 1
                source = key + (f".dup{seen[key] - 1}" if seen[key] > 1 else "")
                if source in sources:
                    tasks[i] = archive.read(i), {k: images[k] for k in sources.pop(source)}, key.endswith(".zip")
            if sources:
                raise ValueError(f"members not found in {name}: {sorted(sources)[:5]}")
            edits = {}
            for i, (data, hits, logs) in zip(tasks, pool.map(packed, tasks.values())):
                edits[i] = data
                copies.subtract(hits)
                writelog.LOG.update({f"{name}/{i}/{leaf}": writes for leaf, writes in logs.items() if writes})
            result[name] = archive.rebuild(edits)
    if left := {k: n for k, n in copies.items() if n}:
        raise ValueError(f"copies not written: {left}")
    return result
