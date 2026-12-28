"""Measured limits for the English script. See docs/boxes.tsv and docs/re/font.md."""
import re

# XMB fields have storage limits but no in-game window.
METADATA = {"save_info", "install_info", "disc_title"}
LINES = {"dialogue": (50, 50, 48), "prompt": (50, 50, 48), "speaker": (24,),
         "tutorial": (50, 50, 48), "input_prompt": (22,), "greeting": (22,), "dialog": (22,) * 5}
VARIABLE = {"%x": "FFFFFFFF", "%d": "-2147483648", "%s": "999999999 KB"}


def group(row):
    if row["box"] == "dialogue" and not row["speaker"]:
        return "prompt"
    return row["box"]


def windows(row):
    """The pink tutorial window can reuse earlier story dialogue."""
    box = group(row)
    if box == "dialogue":
        return sorted({"tutorial" if 0x521ec <= p < 0x67e20 else box for p in row["ptr"]})
    return [box]


def visible(text):
    """Return display text for the width gate, including one cell for each inline effect."""
    text = re.sub(r"\\\{([^|{}]+)\|[^{}]+\}", r"\1", text)
    text = re.sub(r"\\s0[1-4]", "*", text)
    text = re.sub(r"%[dsx]", lambda match: VARIABLE[match[0]], text)
    return text.replace("{lf}", "\n").replace("{tab}", "    ").replace(r"\n", "\n")


SHORT = 12  # a wrapped last line below this many cells looks like an orphan: spread the paragraph instead


def wrap(text, box):
    """Word wrap printable ASCII, respecting deliberate breaks and inline icons."""
    lines = greedy(text, box)
    if r"\n" not in text and 1 < len(lines) and len(visible(lines[-1])) < SHORT:
        lines = balance(text, box, len(lines)) or lines
    return r"\n".join(lines)


def balance(text, box, count):
    """The split into count lines whose shortest line is longest, or None."""
    words, limits = text.split(" "), LINES[box]
    best = None

    def walk(start, line, done):
        nonlocal best
        if line == count - 1:
            last = " ".join(words[start:])
            if start < len(words) and len(visible(last)) <= limits[line]:
                rows = done + [last]
                score = min(len(visible(r)) for r in rows)
                if best is None or score > best[0]:
                    best = score, rows
            return
        for end in range(start + 1, len(words)):
            row = " ".join(words[start:end])
            if len(visible(row)) > limits[line]:
                break
            walk(end, line + 1, done + [row])

    walk(0, 0, [])
    return best and best[1]


def greedy(text, box):
    limits = LINES[box]
    lines = []
    pending = text.split(r"\n")
    while pending:
        if len(lines) == len(limits):
            raise ValueError(f"too many lines for {box}: {text}")
        limit = limits[len(lines)]
        line = pending.pop(0)
        if len(visible(line)) > limit:
            cuts = [i for i, c in enumerate(line) if c == " " and i and len(visible(line[:i])) <= limit]
            if not cuts or box not in ("dialogue", "prompt", "tutorial", "dialog"):
                raise ValueError(f"cannot fit {box}: {line}")
            cut = cuts[-1]
            pending.insert(0, line[cut + 1:])
            line = line[:cut]
        lines.append(line)
    return lines


def final(row):
    """The bytes-to-be of one translated entry: story text word wrapped, dialogs with real line feeds, checked."""
    value = row["en"]
    box = group(row)
    if row["box"] == "dialogue":
        value = wrap(value, box)
    elif row["box"] == "dialog":
        value = "\n".join(greedy(value.replace("{lf}", r"\n"), "dialog"))
    else:
        value = value.replace("{lf}", "\n")
    check_fit(row, value)
    return value


def check_fit(row, value):
    """Check the final encoded layout. Never silently discard an overlong line or a format argument."""
    box = group(row)
    if not value or not value.isascii() or any(c != "\n" and not c.isprintable() for c in value):
        raise ValueError(f"invalid English in {row['id']}")
    if re.findall(r"%[dsx]", row["jp"]) != re.findall(r"%[dsx]", value):
        raise ValueError(f"format fields changed in {row['id']}")
    if not row["id"].isdecimal() and len(value) > row.get("max", row["size"]):
        raise ValueError(f"slot overflow in {row['id']}")
    if box in METADATA:
        return
    lines = visible(value).split("\n")
    limits = LINES[box]
    if len(lines) > len(limits) or any(len(line) > width for line, width in zip(lines, limits)):
        raise ValueError(f"{row['id']} exceeds {box} {limits}: {value}")


def export(rows, render, path):
    """One record per in-game text window. The caller also checks all XMB slots."""
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("#id\tgroup\tjp\ten\n")
        for row in rows:
            if row["status"] == "data":
                continue
            value = render(row)
            check_fit(row, value)
            if group(row) in METADATA:
                continue
            jp, en = (visible(s).replace("\n", r"\n") for s in (row["jp"], value))
            for i, box in enumerate(windows(row)):
                key = row["id"] if not i else f"{row['id']}#{i + 1}"
                f.write(f"{key}\t{box}\t{jp}\t{en}\n")
