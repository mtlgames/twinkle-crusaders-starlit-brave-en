"""save.py: edit a plain SYSTEM.DAT written by the game (runs use ppsspp-plain.ini, so saves are unencrypted).

    python -X utf8 tools/debug/save.py unlock SAVEDATA/ULJS00315/SYSTEM.DAT

unlock fills the flag area with 1, which opens every tutorial and status entry. The u32 at 0x1C is the sum of the u32
words from 0x20 to the end."""
import struct
import sys
from pathlib import Path

FLAGS = (0x100, 0xE00)


def checksum(data):
    return sum(struct.unpack_from(f"<{(len(data) - 0x20) // 4}I", data, 0x20)) & 0xFFFFFFFF


def unlock(path):
    data = bytearray(Path(path).read_bytes())
    assert struct.unpack_from("<I", data, 0x1C)[0] == checksum(data), f"{path}: bad checksum (encrypted save?)"
    lo, hi = FLAGS
    data[lo:hi] = b"\1" * (hi - lo)
    struct.pack_into("<I", data, 0x1C, checksum(data))
    Path(path).write_bytes(data)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "unlock":
        sys.exit(__doc__)
    unlock(sys.argv[2])
