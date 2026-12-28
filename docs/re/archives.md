# Disc, archives, executable

Dump in `rom.sha1` (ULJS00315 1.01). Extract: `python -X utf8 tools/iso9660.py x "rom/Twinkle Crusaders - Starlit Brave.iso" work/iso`.

## Containers (verified: unpacked every file)

| Layer | Format |
|---|---|
| `USRDIR/DISK2/*.CPK` | CRI CPK with TOC and names (`cpk.py`). Duplicate names exist in BATTLE/GRAPHIC/KCARD. Some entries are CRILAYLA (`tools/crilayla.py`); `.bbn` files are CRILAYLA with the 8-byte magic zeroed |
| `*.zip` inside the CPKs | usually not zip: `u32be csize, u32be usize, zlib stream`. A few in BATTLE are real zip files |
| `GAMEINIT.CPK scenario/{scenario,textdata,filename,GraphicARC,AnmARC}.bin` | index of 28-byte entries `u32le offset, char name[24]` (the last entry has an empty name, offset = end), then per-entry data. For scenario/textdata/filename each entry is a `csize/usize/zlib` chunk; concatenated chunks form one file (chunks 16384 / 8192 / 8000 bytes) |
| `.bbn` in `BATTLE.CPK Battle/` | after CRILAYLA: XOR, `key[i] = (0xC5 + i*0x5C) & 0xFF` (routine at 0x088EA8C4, called from 0x08926310). Plain text is Shift-JIS `.ini` (chara, stage, setting, think, assist, pattern, battle-voice lists) |
| `*.tm2` | TIM2 textures (`tools/tm2.py`): 5836 pictures, 3713 unique, mostly 4/8-bit |

## Repacking (verified by `tests/test_identity.py`)

`tools/cpk.py` uses TOC row numbers to distinguish duplicate members. `Archive.read(i)` gives stored bytes.
`Archive.rebuild({i: raw_bytes})` writes replacements uncompressed and keeps untouched members in their original
form. The four DISK2 archives align member starts to 2048 bytes. BATTLE and KCARD (v3) have TOC, GTOC and ETOC
after the padded last member. GAMEINIT and GRAPHIC (v7) put tables before the data and end at the last byte of
the last member. Their ContentSize still includes sector padding. EnabledDataSize and EnabledPackedSize equal
the stored and extracted totals respectively, plus the extracted total again in v7.

For scenario, textdata and filename, use `pjchunks.joined(member)` and `pjchunks.repack(member, edited_bytes)`.
Chunk names have a three-digit index starting at 000, with prefix scenario, textdata or filename_after and
suffix .zip. Pad each stream with FF to a four-byte boundary. Unchanged chunks reuse their zlib stream because
level 9 recompression can differ. The test rebuilds all 93 chunks, all four archives and the ISO, then compares
every byte to the verified dump. Separate edit tests check chunk resizing and table relocation in memory.

## Install data (guess, from the EBOOT path table at file 0x191F7C and 0x18FCFC, and matching sizes)

`INSDIR/DATA1-6.DAT` are PGD-encrypted copies of CPKs for the memory-stick install: DATA1=GRAPHIC, DATA2=BATTLE,
DATA6=KCARD, DATA3=SE, DATA4=VOICE_A, DATA5=VOICE_B (the last three by size only). `GAMEINIT.CPK` is not among them,
so script, fonts and system textures are always read from the disc.

`tools/engine.py` passes a null install filename in register a2 for GRAPHIC/BATTLE/KCARD at ELF
0x88824, 0x88910 and 0x88978. The mount routine at 0x102418 takes the disc path at 0x1024ac
when this argument is zero. Sound archive mounts and the install files are unchanged. The signed
marker build booted and reached the card and battle screens with this change. An existing install
on physical hardware remains untested. Use `engine.disc_archives` in the translation build too.

## Executable (verified)

- `SYSDIR/EBOOT.BIN` is `~PSP` encrypted; `pyeboot.decrypt(in, out)` gives a plain ELF (1,700,516 bytes).
  `SYSDIR/BOOT.BIN` is zero-filled.
- The ELF is not relocatable: one LOAD segment at 0x08804000 (file 0x54); vaddr = file offset + 0x08803FAC in
  `.text`/`.data`. `.data` also holds the read-only strings.
- Ship it re-signed (`pyeboot.sign`), never decrypted.

## Movie

`MOVIE/SB.PMF` (114 s, 480x272): the opening. Japanese on screen: title logo, a name card per guest and original
character with the source work and voice actor (`CV:`), and a block of copyright lines. Rulings D3/D5: translated.
`tools/movie.py` draws the English into the frames (texts in `gfx/movie.json`) and `tools/pmf.py` puts them back: a PMF is
a 0x800 byte PSMF header and 2048 byte MPEG-PS packs (H.264 Main@2.1, 29.97 fps, ATRAC3plus). Only groups of pictures with
a changed frame are encoded again, into their own packs, so the file keeps its size and layout (`pmf.py problems`). The
first build of the movie takes about 4 minutes and 3 GB of memory; `work/moviecache/` keeps the result. ffmpeg with
libx264 must be on PATH. Route to watch it in the game: `tools/routes/movie.txt`.
