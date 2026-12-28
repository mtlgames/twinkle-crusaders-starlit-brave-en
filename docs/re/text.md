# Text

Engine: PJADV (file magics `PJADV_SF0001`, `PJADV_TF0001`, `PJADV_FL0001`). Encoding everywhere: Shift-JIS (cp932).

## textdata (verified: all 2959 strings decode; corrupt-and-boot drew the replaced lines)

- 136,410 bytes joined: `PJADV_TF0001`, u32 count 2959, then from offset 0x10 the strings, each NUL-terminated and
  followed by a second NUL. 65,935 characters, 1401 distinct.
- Holds every story message and speaker name, plus `###` section labels, a few system menu words near the start
  (フリーバトル, クルくるカード, ...; no script reference found), battle-stage ids (`ＤＵＥＬ１２_HARD`) and digits.
  Labels and ids are identifiers: do not translate (guess for the ids; verify before touching).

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
| `2001f0`, `0001f0` | arg0 | stage ids and similar |
| `010201` (choice menu, guess) | arg3+ | choice labels not yet identified |

  2845 of the strings are named by `030080`/`010201`; 114 are not (labels, ids, system words). So English may be any
  length: rebuild textdata and rewrite the offsets. Which other opcodes hold string offsets must be settled in phase 4
  (roundtrip with every string moved, then boot).

## filename

`PJADV_FL0001`, u32 5997: 32-byte asset names used by the script. Not text.

## EBOOT strings (verified by reading; file offsets in the decrypted ELF)

| Range | Content |
|---|---|
| 0x17DD74-0x17DF00 | save-data title and details |
| 0x19082C-0x19093C | calendar and time-of-day words, 通信バトル, クルくるカード, フレンドリスト |
| 0x191CE0-0x191D10 | name and greeting entry prompts |
| 0x19200C-0x192080 | install data title and details |
| 0x192404-0x1933F0 | memory-stick, save/load, install and network messages (firmware dialogs) |
| 0x19417C-0x194360 | character and enemy names |
| 0x194850-0x194940 | `..._SB` / `シンＴ` ids matching `.ini` section names: identifiers, leave Japanese |

In-place slots are tight; longer English needs a repointed string (no relocations to maintain).

## Battle data (.ini)

Japanese values are section names and references (identifiers). `bv_sb002_nan1` has three caption strings inside a
voice list; other `bv_*` files only have them in comments (guess: not displayed; check in phase 2 with a battle).
`GAMEINIT/NG_WORD.txt` is the banned-word list for name entry (no translation needed).

## Text box (verified in one scene)

Message box draws half-width ASCII with the game font, about 58 characters per line, at least 3 lines, wrapping by
character (no word wrap): the inserter must wrap lines itself. Box geometry is measured in phase 5.

## Free space

No fixed text ranges: textdata is rebuilt and its chunk index rewritten, and the CPK can grow (`cpk.py rebuild`).
Unknown: whether the EBOOT reads textdata into a fixed-size buffer (guess: sized from the chunk headers; phase 5 must
boot a larger file).
