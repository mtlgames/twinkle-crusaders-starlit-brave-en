"""build.py: build the English ISO from the clean dump.

    python -X utf8 tools/build.py [--out build/twinkle_en.iso] [--no-gfx] [--draft]

Checks the dump against rom.sha1, inserts script/*.json (text) and gfx/*.tsv (redrawn textures) and patches the
changed files into a copy of the ISO. --draft leaves untranslated lines in Japanese instead of failing."""
import argparse
import json
import struct
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import iso9660
import writelog

ISO = ROOT / "rom" / "Twinkle Crusaders - Starlit Brave.iso"
OUT = ROOT / "build" / "twinkle_en.iso"
DISK = "/PSP_GAME/USRDIR/DISK2/{}.CPK"
MOVIE = "/PSP_GAME/USRDIR/DISK2/MOVIE/SB.PMF"


def read(*paths, iso=ISO):
    """Files of the clean disc, or of another image."""
    out = {}
    with Path(iso).open("rb") as f:
        for path, lba, length, _ in iso9660.listing(f):
            if path in paths:
                f.seek(lba * 2048)
                out[path] = f.read(length)
    if missing := set(paths) - set(out):
        raise ValueError(f"not on the disc: {missing}")
    return out


def text(draft, gfx=True):
    """{disc path: bytes} of the script archive, the executable and PARAM.SFO in English. gfx: also move the HUD cells."""
    import engine
    import extract
    import pjtext
    import windows_text
    from debug import pjadv
    original, eboot, param = extract.disc_files(pjadv.CPK, extract.EBOOT, extract.SFO)
    elf, sfo = bytearray(extract.executable(eboot)), bytearray(param)
    scripts = pjadv.scripts(ISO)
    writelog.start("eboot", elf)
    writelog.start("sfo", sfo)
    writelog.start("scenario", scripts[1])
    edits = {}
    for path in sorted(extract.SCRIPT.glob("*.json")):
        for row in json.loads(path.read_text(encoding="utf-8")):
            if row["status"] == "data":
                continue
            if not row["en"]:
                if draft:
                    continue
                raise SystemExit(f"{path.name}: {row['id']} has no English (--draft builds anyway)")
            value = windows_text.final(row)
            data = value.encode("ascii")
            pos = row["offset"]
            if row["id"].isdecimal():
                edits[pos] = data
            elif row["box"] == "disc_title":
                keys, _, count = struct.unpack_from("<III", sfo, 8)
                for at in range(20, 20 + 16 * count, 16):
                    if sfo.startswith(b"TITLE\0", keys + struct.unpack_from("<H", sfo, at)[0]):
                        writelog.put("sfo", sfo, at + 4, struct.pack("<I", len(data) + 1), "title length")
                writelog.put("sfo", sfo, pos, data.ljust(row["max"], b"\0"), row["id"])
            else:
                writelog.put("eboot", elf, pos, data.ljust(row["size"], b"\0"), row["id"])
    if gfx:
        import cells
        cells.apply(elf)
        elf = engine.card_stars(elf)
    textdata, scenario = pjtext.relocate(*scripts, edits)
    elf, scenario = engine.backlog(elf, scenario)
    elf = engine.proportional(elf, original)
    moved = textdata, scenario
    return {pjadv.CPK: engine.with_font(extract.script_archive(original, *moved)),
            extract.EBOOT: engine.sign(engine.english_dialogs(engine.disc_archives(elf))), extract.SFO: bytes(sfo)}


def graphics(files):
    """Add the redrawn textures to the archives, on top of what files already changed."""
    import cpk
    import gfx
    import insert_gfx
    import movie
    import sprites
    import xmb
    index = ROOT / "work/gfx_all.tsv"
    if not index.exists():
        if not (ROOT / "work/iso/PSP_GAME").exists():
            subprocess.run([sys.executable, "-X", "utf8", "tools/iso9660.py", "x", str(ISO), "work/iso"], check=True, cwd=ROOT)
        subprocess.run([sys.executable, "-X", "utf8", "tools/gfxdump.py"], check=True, cwd=ROOT)
    images = {}
    # first the title logo: the scenes group, the XMB images and the movie paste gfx/out's copy of it
    gfx.OUT.mkdir(parents=True, exist_ok=True)
    gfx.render("banners", [xmb.LOGO])[xmb.LOGO].save(gfx.OUT / f"{xmb.LOGO}.png")
    with ProcessPoolExecutor(6) as pool:
        drawn = list(pool.map(gfx.render, gfx.groups()))
    for done in drawn:
        if both := set(images) & set(done):
            raise SystemExit(f"drawn by two groups: {both}")
        images.update(done)
    names = {name: DISK.format(name) for name in ("BATTLE", "GAMEINIT", "GRAPHIC", "KCARD")}
    disc = read(*names.values())
    raw = {name: files.get(path, disc[path]) for name, path in names.items()}
    menu = xmb.images(read(*xmb.PATHS))
    parts = {entry: menu[path] for entry, path in xmb.SAVE.items()}
    if edits := sprites.edited():
        at, table = sprites.archive()
        parts[at] = sprites.rebuild(table, edits)
        at, table = sprites.archive("AnmARC.bin")
        parts[at] = sprites.rebuild(table, sprites.animated(edits), "AnmARC.bin")
        print(len(edits), "sprite cells")
    raw["GAMEINIT"] = cpk.Archive(raw["GAMEINIT"]).rebuild(parts)
    files[names["GAMEINIT"]] = raw["GAMEINIT"]
    print(len(images), "textures")
    out = {names[name]: data for name, data in insert_gfx.archives(images, raw).items()}
    return {**out, **menu, MOVIE: movie.english(read(MOVIE)[MOVIE])}


def replacements(draft=False, gfx=True):
    """{disc path: bytes} of every file the translation changes."""
    files = text(draft, gfx)
    if gfx:
        files.update(graphics(files))
    return files


def build(out=OUT, **options):
    check_rom.check()
    writelog.clear()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    files = replacements(**options)
    iso9660.patch(str(ISO), str(out), files)
    with out.open("rb") as f:
        for path, lba, length, _ in iso9660.listing(f):
            if path in files:
                f.seek(lba * 2048)
                if f.read(length) != files.pop(path):
                    raise ValueError(f"disc readback failed: {path}")
    if files:
        raise ValueError(f"files missing from disc: {list(files)}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--no-gfx", action="store_true")
    a = ap.parse_args()
    out = build(a.out, draft=a.draft, gfx=not a.no_gfx)
    print(f"built {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
