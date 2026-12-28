# Graphics text

Every piece of Japanese drawn as pixels. The full list is [graphics.tsv](graphics.tsv): **447 unique textures**
(610 copies) out of 3713 unique TIM2 pictures, one row each with id, source file, size, copy count, what it is and
the Japanese as read from the image (readings are for locating, not for translating: re-read the full texture).

Rebuild the textures: `python -X utf8 tools/gfxdump.py` writes `work/gfx_all/<id>.png` and `work/gfx_all.tsv`
(every copy of each id: the build must write a redraw to all of them).

| Group | Textures | Notes |
|---|---|---|
| menus, buttons, messages, other | 130 | title and in-game menus, save/load, options, unlock notices, time of day, staff |
| name plates | 87 | character and skill-name plates (`BATTLE/Chara/*/btl_exname_*`) |
| tutorial pages and banners | 80 | full tutorial screens with paragraphs: the largest redraw job |
| battle UI, skill plates | 47 | includes brush-kanji skills split one character per texture |
| background signs | 32 | shop signs, shrine plaques, labels in the art |
| sound-effect lettering | 26 | katakana cut-in effects |
| title logo | 24 | logo, save thumbnails, banners |
| card game | 18 | friend-card templates, handwriting on card art |
| font sheet | 3 | not redrawn (the engine font) |

## Outside the textures

| Where | What |
|---|---|
| `MOVIE/SB.PMF` | name cards, voice credits, copyright lines (see [archives.md](archives.md)) |
| `PSP_GAME/ICON0.PNG`, `PIC1.PNG` (and the `INSDIR` and `GAMEINIT save/` copies) | XMB art with the Japanese logo |
| `PSP_GAME/PARAM.SFO` | XMB title ティンクル☆くるせいだーす STARLIT BRAVE!! |
| title menu, chapter cards (リ・クリエの終焉) | textures, in the list (seen on screen in the recon boot) |

Ruling D5: all of it is translated; the Japanese logo stays only if it has no official English version (the art
itself carries "TWINKLE CRUSADERS" and "STARLIT BRAVE!!": decide in phase 6).

## Sprite records (menus, map, status, credits)

`GAMEINIT.CPK scenario/GraphicARC.bin` defines the 6,977 sprites the scripts draw by name (`SYS_TU_BTN01`): texture file,
screen position, cell. `tools/sprites.py` reads, checks and changes them; the build applies `gfx/sprites/*.tsv`.

- An entry is byte 0 = scheme, u24be packed length, then blocks of a u32be flag word and up to 32 tokens (LSB first):
  flag 0 = count + that many units, flag 1 = count + one unit repeated. Scheme 0xA8: u16be counts of bytes (6,345
  entries); 0xA6: u8 counts of bytes; 0xA9: u16be counts of 16-bit units. 0xA1-0xA3 are LZ (584
  entries): flag 0 = one byte, flag 1 = u16be match, distance in the low 9, 10 or 11 bits, length - 3 above them.
- Unpacked: 3,692 bytes. char[64] texture file (lower case stem) at 100, further files at 164 and 804; f32 screen x, y at
  3580, 3584; i32 u, v, w, h at 3660-3672 (all zero: the whole texture).
- The original packer makes a run from 3 equal bytes on; `pack()` returns all 0xA8 entries byte for byte (tests).
- Title menu buttons need three records in step. Sprite `SYS_TB01_BASE02` (also OFF, ON) is the picture; sprite
  `SYS_TB01_BTN02` is the button, a box of its own (i32 w, h at 3572); animation `SYS_TB01_BTN02` in `scenario/AnmARC.bin`
  (same index and packing) holds the picture's cell three more times: w and h times 2.4, u and v times 2. Move only the
  first and the item vanishes. `sprites.edited()` and `sprites.animated()` carry a change over to all of them.
- Place and time names in the top left corner (`SYS_PL_NAMEJ*`, `SYS_PL_TIME*`) are uncovered by a wipe: a strip that starts
  at i32 3676 (px from the text's left) and is as wide as i32 36 of the animation of that name says, in 1/1024 of the
  screen's width (358 = 168 px, 128 = 60 px). Text outside the strip never shows; its shadow does. `sprites.WIPE_WIDTH`
  widens the strips to hold the English cells. No other widened sprite has such a wipe.
- No other animation cuts text out of a redrawn texture (`TEXT_GOSYA` and `TEXT_TURU` show the whole texture).

## Sprite tables (battle HUD)

The battle HUD's cells are six-int records (screen x, y, u, v, w, h) in the executable at file offsets
0x17ED08-0x184400. They do not name their texture. `tools/cells.py` finds them; the build applies `gfx/cells/*.tsv`.
The card screens' buttons have a second table at 0x191B3C-0x191F54 (listed at BUTTONS in `tools/gfx_scenes.py`); their
English keeps to those cells.

## Redraws

`gfx/<group>.tsv` holds every redraw (`tools/gfx.py`, rules in `docs/graphics-brief.md`), `gfx/keep.tsv` the rows that need
none. `python -X utf8 tools/gfx.py check` proves that every row of graphics.tsv is redrawn or kept with a reason.

## Looked at again in phase 8: decoration, left as it is

- Neon rings behind the ball and mascot cut-ins (`d06564dee7c4`, `444db789749f`, `c306228fbe04`, `f6f42b54efff`,
  `5f660d90670f`, `d5fafdbfea65`): zigzag strokes that only resemble kana; no readable word at full size.
- Runes in the magic circles of the character cards.
- Soba-shop wall menus (`66c3f4f56b80`, `ddef01a9ffa9`): smudges of 2-3 px, kept (`gfx/scenes.tsv`).
- Card captions for element logos: tiny, probably Latin, not listed.

## How it was surveyed

Static sweep of every TIM2 in the four CPKs, shown on contact sheets to read-only reviewers; textures with a CSM1
palette got a second pass after `tm2.py` learnt to unswizzle it. 620 character sprites and face parts were excluded
from the reviewer sheets; the large ones were checked by eye (no text except three snack-wrapper item icons, which
are listed). The EBOOT holds no TIM2/GIM/PNG images. A sweep cannot prove completeness: the phase 8 tour (and
`ocr_jp.py` on its frames) is the backstop; add any miss to the list.
