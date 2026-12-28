"""writelog.py: every write the build makes into an original structure: offset, the clean bytes, the intended bytes
and the writer. insert_check.py holds the built disc to it (romdiff.py --writes, no allowed ranges).

A target is logged once start() gave it the clean original; build.build() clears the log."""

ORIG, LOG = {}, {}  # target -> clean bytes; target -> [(offset, old, new, writer)]


def clear():
    ORIG.clear()
    LOG.clear()


def start(target, original):
    ORIG[target] = bytes(original)
    LOG[target] = []


def put(target, buf, off, data, by):
    """buf[off:] = data, logged against the clean original (bytes past its end count as 0xFF, as in romdiff.py)."""
    data = bytes(data)
    if target in ORIG:
        LOG[target].append((off, ORIG[target][off:off + len(data)].ljust(len(data), b"\xff"), data, by))
    buf[off:off + len(data)] = data


def save(target, path):
    """The log in romdiff.py's --writes form."""
    path.write_text("".join(f"{off:X} {old.hex()} {new.hex()} {by}\n" for off, old, new, by in LOG.get(target, [])),
                    encoding="utf-8", newline="\n")
