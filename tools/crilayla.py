"""crilayla.py: decompress CRI CRILAYLA streams (the font files inside GAMEINIT.CPK).

    python tools/crilayla.py IN OUT
"""
import struct
import sys


def decompress(data):
    """Decompress one CRILAYLA stream; data that lacks the magic is returned unchanged."""
    if len(data) < 16 or data[:8] not in (b"CRILAYLA", bytes(8)):
        return data
    size, csize = struct.unpack_from("<II", data, 8)
    if 16 + csize + 0x100 != len(data):  # the .bbn files zero the magic; anything else with 8 zeros is not ours
        return data
    prefix = data[16 + csize:16 + csize + 0x100]
    out = bytearray(size)
    pos = 16 + csize - 1
    pool = 0
    left = 0

    def bits(n):
        nonlocal pos, pool, left
        v = 0
        while n:
            if not left:
                pool, left, pos = data[pos], 8, pos - 1
            take = min(left, n)
            v = (v << take) | ((pool >> (left - take)) & ((1 << take) - 1))
            left -= take
            n -= take
        return v

    end = size - 1
    done = 0
    while done < size:
        if bits(1):
            src = end - done + bits(13) + 3
            length = 3
            for width in (2, 3, 5, 8):
                v = bits(width)
                length += v
                if v != (1 << width) - 1:
                    break
            else:
                while True:
                    v = bits(8)
                    length += v
                    if v != 255:
                        break
            for _ in range(min(length, size - done)):
                out[end - done] = out[src]
                src -= 1
                done += 1
        else:
            out[end - done] = bits(8)
            done += 1
    return prefix + bytes(out)


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as f:
        raw = f.read()
    with open(sys.argv[2], "wb") as f:
        f.write(decompress(raw))
