# Text

Engine: PJADV (file magics `PJADV_SF0001`, `PJADV_TF0001`, `PJADV_FL0001`). Encoding: Shift-JIS (cp932)
except the UTF-8 disc title in PARAM.SFO.

## Extraction (verified by `python -X utf8 -m pytest -q tests/test_extract.py`)

`python -X utf8 tools/extract.py dump` reads the verified disc directly and refuses to overwrite existing
files. Run it only to populate a new script directory. The tests regenerate the source fields in memory
and compare to the checked-in JSON. They require pyeboot and the original ISO, no work/ cache.

- `script/pj_NNNN_section.json` starts at each unique ### label in pool order. Decimal IDs match
  `warp.py view`. Offsets are bytes in joined textdata. Each ptr is a list of byte positions in joined
  scenario. Shared lines have one entry with all their references and distinct speakers. These are pool
  sections, not a transcript of execution order.
- `eboot.json` uses decrypted file offsets, `bv_sb002_nan1.json` uses decoded .ini offsets and
  `param.json` uses the SFO data slot. size is original payload bytes excluding terminators, not a box
  width. The SFO title has 127 bytes available before its final NUL.
- `tools/pjtext.py` builds the tbl.py codec from canonical cp932 mappings. It preserves unknown bytes
  as hex escapes. Literal LF and TAB in system dialogs become `{lf}` and `{tab}`. Preserve printf
  fields. The story uses literal backslash sequences: 32 `\s01` through `\s04` controls, three `\n`
  breaks and four `\{base|reading}` ruby spans. Keep the controls visible to translators and lint.
- Of 3,126 entries, 2,944 start as todo, 179 as data (never translate), and three as investigate.
  Graphics, voices, video and the banned-word list are outside this text gate.

## textdata (verified: all 2959 strings decode; corrupt-and-boot drew the replaced lines)

- 136,410 bytes joined: `PJADV_TF0001`, u32 count 2959, then from offset 0x10 the strings, each NUL-terminated and
  followed by a second NUL. 65,935 characters, 1401 distinct.
- 2,774 messages, 31 speakers, ten digits and 144 data entries. 1,079 starts are odd, 16 strings span
  chunks. ID 2 is an ideographic space used in the label field. Never strip whitespace.

## scenario (verified: the whole file walks as records; 4 resync points)

- 836,484 bytes joined: `PJADV_SF0001`, u32 2976, 16 bytes `bbbbccccddddeeee`, records from 0x20.
- Record: `u8 nwords` (record length in u32), 3 opcode bytes, `nwords-1` u32 arguments. 0x3000000x / 0x1000xxxx /
  0x2000xxxx arguments are variable references. Two 8-byte runs (0xB76F0, 0xB7DAC) are not records: skip 4 bytes.
- **Pointers = absolute byte offsets into the joined textdata.** String-bearing opcodes (hex of the 3 bytes):

| Opcode | Arguments | Refers to |
|---|---|---|
| `030080` (6 args, 2975 records) | arg1, arg2 | speaker name, message text (verified with the string viewer) |
| `030003` | arg1 | digits / counters |
| `0d0001` | arg0 | `###` labels |
| `2001f0` | arg0 | stage keys (49 uses) |
| `0001f0` | arg0 | eight mode keys and three tutorial keys |
| `000106` | arg0 | character keys (49 uses) |

These fields account for 6,119 references to all 2,959 starts. No interior targets. 36 speaker and two message
fields are null. Numeric matches elsewhere are insufficient evidence to repoint them: for example `010201`
at 0x1560 has args 3 and 7 equal to offsets 220 and 26, in sequences of coordinates and indices.

`pjtext.relocate` rewrites only typed fields. `python -X utf8 tools/extract.py probe` rotates the last string
to the front, moving every target, and repacks both members into work/relocated.iso. Only the probe changes
viewer numbering. Test with `python -X utf8 tools/debug/warp.py regen --iso work/relocated.iso --out work/qa/relocated`.

## filename

`PJADV_FL0001`, u32 5997: 32-byte asset names used by the script. Not text.

## EBOOT strings (verified by reading; file offsets in the decrypted ELF)

| Range | Content |
|---|---|
| 0x17DD74-0x17DEB4 | save-data title and details |
| 0x190820-0x19088C | calendar and time-of-day words |
| 0x1908BC-0x19093B, 0x190954-0x190964 | mode keys, space and title label |
| 0x1917A8-0x1917C0, 0x191CE0-0x191D14 | default greeting and two entry prompts |
| 0x19200C-0x192092 | install data title and details |
| 0x192404-0x1924B4, 0x1924BC-0x192540, 0x192818-0x193404 | memory-stick, save/load, install and network messages |
| 0x19417C-0x19436C | character and enemy names |
| 0x194850-0x194954 | character keys and F/E tags, keep as data |

Ends exclusive. ELF ptr lists cover only literal addresses (calendar base and 46 battle names).
Code references such as LUI/ADDIU pairs need separate work before moving these strings. Do not overwrite
the flag at 0x19093B. The apparent menu strings are compared to script keys (first call to the string
comparison routine at 0x08817D4C from ELF offset 0xAE27C, then branches on the result).

## Battle data (.ini)

Japanese values are section names and references (identifiers). `bv_sb002_nan1` has three caption strings inside a
voice list; other `bv_*` files only have them in comments (guess: not displayed; check in phase 5 with a battle).
`GAMEINIT/NG_WORD.txt` is the banned-word list for name entry (no translation needed).

## Text box (verified in one scene)

Message box draws half-width ASCII with the game font, about 58 characters per line, at least 3 lines, wrapping by
character (no word wrap): the inserter must wrap lines itself. Box geometry is measured in phase 5.

## Free space

No fixed text ranges: textdata is rebuilt and its chunk index rewritten, and the CPK can grow (`cpk.py rebuild`).
Unknown: whether the EBOOT reads textdata into a fixed-size buffer (guess: sized from the chunk headers; phase 5 must
boot a larger file).
