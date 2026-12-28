"""PJADV indexed zlib files in GAMEINIT.CPK/scenario. See docs/re/archives.md."""
import struct
import zlib

INDEX = struct.Struct("<I24s")
SIZES = struct.Struct(">II")
CHUNK_SIZE = {"textdata": 8192, "scenario": 16384, "filename_after": 8000}


def chunks(data):
    """Yield (uncompressed bytes, original zlib stream) for each indexed chunk."""
    first, _ = INDEX.unpack_from(data)
    if first % INDEX.size or not 2 * INDEX.size <= first <= len(data):
        raise ValueError("invalid PJADV index size")
    rows = list(INDEX.iter_unpack(data[:first]))
    if rows[-1] != (len(data), bytes(24)):
        raise ValueError("invalid PJADV end entry")
    for (start, _), (end, _) in zip(rows, rows[1:]):
        csize, usize = SIZES.unpack_from(data, start)
        pos = start + SIZES.size
        if end != ((pos + csize + 3) & ~3):
            raise ValueError(f"invalid PJADV chunk extent at {start}")
        stream = data[pos:pos + csize]
        raw = zlib.decompress(stream)
        if len(raw) != usize:
            raise ValueError(f"invalid PJADV chunk size at {start}")
        yield raw, stream


def joined(data):
    return b"".join(raw for raw, _ in chunks(data))


def repack(original, content):
    """Rebuild the index and chunk headers. Keep unchanged streams byte-exact across zlib versions."""
    _, name = INDEX.unpack_from(original)
    prefix = name.rstrip(b"\0").decode("ascii").removesuffix("000.zip")
    step = CHUNK_SIZE[prefix]
    old = list(chunks(original))
    count = (len(content) + step - 1) // step
    if not 1 <= count <= 1000:
        raise ValueError(f"invalid PJADV chunk count {count}")
    out = bytearray((count + 1) * INDEX.size)
    for i in range(count):
        raw = content[i * step:(i + 1) * step]
        if i < len(old) and raw == old[i][0]:
            stream = old[i][1]
        else:
            stream = zlib.compress(raw, 9)
        INDEX.pack_into(out, i * INDEX.size, len(out), f"{prefix}{i:03}.zip".encode("ascii"))
        out.extend(SIZES.pack(len(stream), len(raw)))
        out.extend(stream)
        out.extend(b"\xff" * (-len(out) % 4))
    INDEX.pack_into(out, count * INDEX.size, len(out), b"")
    return bytes(out)
