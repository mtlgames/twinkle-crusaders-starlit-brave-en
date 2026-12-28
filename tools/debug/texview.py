"""texview.py: show any texture of the disc through the game's own loader and sprite renderer (docs/re/debug.md).

    python -X utf8 tools/debug/texview.py bg101m,btl_res_sb_d01 [--iso ISO] [--out work/qa/tex]
    python -X utf8 tools/debug/texview.py --redrawn       # every redrawn texture, from a cold boot of the build

From the first story message: the packed record of SYS_TI_LOGO in the loaded sprite archive (GraphicARC.bin) is replaced
by one that names the wanted file, and a short script loads and draws it. GRAPHIC files load as in the story. For files of
BATTLE and KCARD, which only their own modes mount, the loader is patched in RAM to mount that archive and read from it.
Shots: <out>/<survey group>/<texture id>_<n>.png, one for each screenful of the texture. Exit 1 when a file did not load
or its shot does not match the texture (gfx/out; with --original work/gfx_all)."""
import argparse
import csv
import re
import shutil
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import sprites
import warp

ROOT = HERE.parents[1]
NAME, NAME_ID = "SYS_TI_LOGO", 8   # its index in filename.bin
ROOM = "BTL_EX02_CHAR"             # a record long enough to hold ours; nothing here draws it
ROOM_SIZE = 152
SLOT = 0x62
RAM = (0x08800000, 0x1800000)
# loader at 0x0888BA50: picks the archive (+0x24 GRAPHIC, +0x28 BATTLE or KCARD) and the extension by the name's "BT"
LOADER, MOUNT = 0x0888BA50, 0x0888C844
NOP = 0
ARCHIVES = "GRAPHIC", "GAMEINIT", "BATTLE", "KCARD"


def op(code, *args):
    return bytes([len(args) + 1]) + bytes.fromhex(code) + struct.pack(f"<{len(args)}I", *args)


def textures():
    """{texture id: (archive, file name, width, height)} of the disc's textures, first copy of each."""
    out = {}
    with (ROOT / "work/gfx_all.tsv").open(encoding="utf-8") as f:
        for tid, path, picture, w, h in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if picture == "0":
                archive, inside = path.split(".dup")[0].split("/", 1)
                kind = inside.rsplit(".", 1)[1]
                name = inside if archive in ("BATTLE", "KCARD") else Path(inside).stem
                out.setdefault(tid, (archive, name, kind, int(w), int(h)))
    return out


def stub(at, mode):
    """Mount BATTLE (mode 0) or KCARD (mode 1) when nothing is mounted, then go on with the loader."""
    import keystone
    code = f"""
        addiu $sp, $sp, -0x20
        sw $ra, 0($sp)
        sw $a0, 4($sp)
        sw $a1, 8($sp)
        sw $a2, 12($sp)
        sw $a3, 16($sp)
        sw $t0, 20($sp)
        lw $v1, 0x28($a0)
        bnez $v1, done
        nop
        lui $t9, {MOUNT >> 16:#x}
        ori $t9, $t9, {MOUNT & 0xFFFF:#x}
        jalr $t9
        addiu $a1, $zero, {mode}
        done:
        lw $ra, 0($sp)
        lw $a0, 4($sp)
        lw $a1, 8($sp)
        lw $a2, 12($sp)
        lw $a3, 16($sp)
        lw $t0, 20($sp)
        addiu $sp, $sp, 0x20
        lui $t9, {LOADER >> 16:#x}
        ori $t9, $t9, {(LOADER & 0xFFFF) + 8:#x}
        addiu $sp, $sp, -0xb0
        jr $t9
        sw $ra, 0x1c($sp)
    """
    ks = keystone.Ks(keystone.KS_ARCH_MIPS, keystone.KS_MODE_MIPS32 + keystone.KS_MODE_LITTLE_ENDIAN)
    return bytes(ks.asm(".set noreorder\n" + code, at)[0])


class Viewer:
    def __init__(self, game, archive):
        self.g, self.archive = game, archive
        game.run.ws.s.settimeout(30)
        ram = b"".join(game.run.ws.mem(RAM[0] + i, 0x100000) for i in range(0, RAM[1], 0x100000))
        at = ram.find(sprites.members(sprites.archive()[1])[0][0][0])   # the archive's first name
        assert at > 0, "GraphicARC.bin is not in RAM"
        self.arc, index, entries, p = RAM[0] + at - 4, ram[at - 4:], {}, 0
        while True:
            off, name = struct.unpack_from("<I24s", index, p)
            if not name.strip(b"\0"):
                break
            entries[name.split(b"\0")[0].decode()] = (p, off)
            p += 28
        entry, logo = entries[NAME]
        self.room = entries[ROOM][1]
        self.record = sprites.unpack(index[logo:logo + 4 + int.from_bytes(index[logo + 1:logo + 4], "big")])
        self.base = game.u32(warp.PC)
        self.addr = game.u32(warp.CHUNK_PTR) + self.base % warp.CHUNK
        assert self.base % warp.CHUNK + 0x400 <= warp.CHUNK
        game.write(self.arc + entry, struct.pack("<I", self.room))
        self.n, self.hold = 0, None
        if archive in ("BATTLE", "KCARD"):
            at = self.addr + 0x300
            game.write(at, stub(at, int(archive == "KCARD")))
            game.write(LOADER, struct.pack("<2I", 0x08000000 | at >> 2 & 0x3FFFFFF, NOP))

    def program(self, stem, kind, x, y):
        if self.archive in ("BATTLE", "KCARD"):
            path = self.addr + 0x280   # stands in for the loader's "%s": the archive wants the exact path
            self.g.write(path, stem.encode("ascii") + b"\0")
            hi, lo = path + 0x8000 >> 16, path & 0xFFFF
            for at, word in ((0x0888BAAC, 0x24150000), (0x0888BADC, NOP),   # keep the name's extension
                             (0x0888BAE0, 0x3C050000 | hi), (0x0888BAE8, 0x24A50000 | lo),
                             (0x0888BB48, 0x24020000 | (kind == "zip")),    # the branch that unzips, or the plain one
                             (0x0888BB68, 0x8E850028), (0x0888BBA0, 0x8E850028)):   # but from this archive
                self.g.write(at, struct.pack("<I", word))
            stem = f"texview{self.n}"
        raw = bytearray(self.record)
        raw[sprites.FILE:sprites.FILE + 64] = stem.encode("ascii").ljust(64, b"\0")
        struct.pack_into("<2f", raw, sprites.POS, x, y)
        blob = sprites.pack(bytes(raw))
        assert len(blob) <= ROOM_SIZE, len(blob)
        self.g.write(self.arc + self.room, blob)
        at = 0x100 * (self.n % 2)
        code = op("010004", SLOT) if self.n else op("0a0280", 1)   # drop the last picture / close the text window
        code += op("000104") + op("010104", 1, 0)                  # an empty screen shows a file that did not load
        code += (op("000004", SLOT, NAME_ID, 0) + op("000180", 0, 1000, 0) + op("000104")
                 + op("050104", 0, SLOT, 0xFF) + op("010104", 100, 0))
        wait = at + len(code)
        code += op("050001", 100) + op("020001", self.base + wait)
        self.g.write(self.addr + at, code)
        if self.hold is not None:                                  # leave the last program's idle loop
            self.g.write(self.addr + self.hold, op("020001", self.base + at))
        self.hold = at + len(code) - 8
        self.n += 1

    def show(self, stem, kind, size, out, left=0, top=0):
        """Shoot the part of the texture from (left, top) on; small ones in the middle of the screen."""
        x, y = (max(0, (screen - side) // 2) for screen, side in zip((480, 272), size))
        self.program(stem, kind, x - left, y - top)
        if self.n == 1:
            self.g.press("circle")
        self.g.step((), 60)
        self.g.run.shot("v.png")
        shutil.copy(self.g.out / "v.png", out)
        return x, y


def distance(shot, texture, x, y, left=0, top=0):
    """Mean colour difference (0-255) of the texture's opaque pixels against the shot."""
    import numpy as np
    from PIL import Image
    want = np.asarray(Image.open(texture).convert("RGBA")).astype(int)[top:top + 272 - y, left:left + 480 - x]
    got = np.asarray(Image.open(shot).convert("RGB")).astype(int)[y:y + want.shape[0], x:x + want.shape[1]]
    solid = want[..., 3] > 250
    return float(np.abs(got - want[..., :3])[solid].mean()) if solid.any() else 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="?", default="")
    ap.add_argument("--redrawn", action="store_true")
    ap.add_argument("--iso", default=str(warp.ISO))
    ap.add_argument("--original", action="store_true", help="the ISO is the Japanese one: compare with its own textures")
    ap.add_argument("--out", default=str(ROOT / "work/qa/tex_en"))
    ap.add_argument("--jobs", type=int, default=5)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    known = textures()
    drawn = {p.stem for p in (ROOT / "gfx/out").glob("*.png")}
    want = ROOT / ("work/gfx_all" if a.original else "gfx/out")
    with (ROOT / "docs/re/graphics.tsv").open(encoding="utf-8") as f:
        groups = {r["id"]: re.sub("[^a-z]+", "_", r["group"]) for r in csv.DictReader(f, delimiter="\t",
                                                                                      quoting=csv.QUOTE_NONE)}
    names = {n.lower() for n in a.files.split(",") if n}
    todo = [t for t in known if (t in drawn if a.redrawn else t in names or Path(known[t][1]).stem.lower() in names)]
    warp.claim(out, a.iso)
    base = warp.bases(a.iso, out, {"msg"})["msg"]
    parts = []
    for archive in ARCHIVES:
        mine = [t for t in todo if known[t][0] == archive]
        parts += [(archive, mine[i:i + 60]) for i in range(0, len(mine), 60)]
    failed = []

    def job(part):
        n, (archive, ids) = part
        while ids:
            with warp.Game(a.iso, out / "runs" / str(n), state=base / "base.ppst", memstick_from=base / "memstick") as g:
                try:
                    view = Viewer(g, archive)
                    while ids:
                        tid = ids[0]
                        _, stem, kind, w, h = known[tid]
                        folder = out / groups.get(tid, "other")
                        folder.mkdir(exist_ok=True)
                        for k, (left, top) in enumerate((x, y) for y in range(0, h, 272) for x in range(0, w, 480)):
                            shot = folder / f"{tid}_{k}.png"
                            at = view.show(stem, kind, (w, h), shot, left, top)
                            if (want / f"{tid}.png").exists() and (
                                    d := distance(shot, want / f"{tid}.png", *at, left, top)) > 12:
                                failed.append(tid)
                                print(f"DIFF {tid} {archive}/{stem}.{kind} {d:.0f}", flush=True)
                        ids = ids[1:]
                except Exception as e:   # the loader crashed on this file: go on with the next in a new run
                    failed.append(ids[0])
                    print(f"FAIL {ids[0]} {archive}/{known[ids[0]][1]} {type(e).__name__}", flush=True)
                    ids = ids[1:]

    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(job, enumerate(parts)))
    print(f"{len(todo)} textures, {len(failed)} failed, shots in {out}")
    if a.redrawn and not failed:
        warp.finish(out, a.iso)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
