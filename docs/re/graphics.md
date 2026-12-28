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

## Unsure (look again in game, phase 8)

- Neon rings behind the ball and mascot cut-ins (`d06564dee7c4`, `444db789749f`, `c306228fbe04`, `f6f42b54efff`,
  `5f660d90670f`, `d5fafdbfea65`): kana-like, unreadable, not listed.
- Runes in the magic circles of the character cards: read as decoration, not listed.
- Soba-shop wall menus (`66c3f4f56b80`, `ddef01a9ffa9`): listed, too small to read.
- Card captions for element logos: tiny, probably Latin, not listed.

## How it was surveyed

Static sweep of every TIM2 in the four CPKs, shown on contact sheets to read-only reviewers; textures with a CSM1
palette got a second pass after `tm2.py` learnt to unswizzle it. 620 character sprites and face parts were excluded
from the reviewer sheets; the large ones were checked by eye (no text except three snack-wrapper item icons, which
are listed). The EBOOT holds no TIM2/GIM/PNG images. A sweep cannot prove completeness: the phase 8 tour (and
`ocr_jp.py` on its frames) is the backstop; add any miss to the list.
