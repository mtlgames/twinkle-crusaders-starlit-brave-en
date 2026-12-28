# Debug tool

`tools/debug/warp.py` (PPSSPPHeadless over its debugger API; `scene_states.py` does not cover PSP). Addresses are for
the original EBOOT; a patched EBOOT must keep the `.bss` layout or update them.

```
python -X utf8 tools/debug/warp.py regen                 # every row of tools/debug/scenes.tsv, from cold boots
python -X utf8 tools/debug/warp.py regen --only map_1    # one scene: work/qa/scenes/map_1.png and .ppst
python -X utf8 tools/debug/warp.py view 146,200-260      # string ids drawn in the message box, one PNG each
```

## Addresses (verified: warps and the viewer use them)

| RAM | Meaning |
|---|---|
| 0x089CE408 | u32 script position: offset in the joined scenario.bin of the next record. Writing it warps |
| 0x089CE504 | u32 pointer to the loaded 16 KB scenario chunk (chunk = position // 0x4000, loaded on demand) |
| 0x089BA190 | u32 that differs per screen (title 16, message box 13, VS battle 45, ...): the menu scenes' proof. Its meaning is unknown (guess: a count of loaded objects). It drifts where clouds move, so `story_pause` is proven by `pixels=` of the MENU sign |

- A warp starts from the first message box of a new game and writes the position; the next circle press runs from
  there. Script variables keep their new-game values, so a scene that tests flags shows its new-game branch.
- The viewer writes a `030080` record and a jump back over the current record, so any string id (index of the non-empty
  string in textdata) is drawn by the game's own box.

## Tours (phase 8)

`PSP_GRAPHICS=vulkan` runs every tool here on the GPU: 4 times faster, same picture within 3 levels.

| Command | Shows |
|---|---|
| `tools/tour.py story` | every message record of the script, from its own record (2,973 shots, resumable); `missing` lists the rest |
| `tools/screens.py run` | menus, battles, results, title cards, staff roll: routes in `tools/debug/screens.tsv` and `flow_*` per section |
| `tools/screens.py dialogs` | the 50 system dialogs, each in place of the autosave notice of a cold boot |
| `tools/debug/texview.py --redrawn` | every redrawn texture, loaded from the disc and drawn by the game; compares the shot with `gfx/out` |

- Script position while a message waits: just behind its record. Lines with a last-but-one argument of 0 play an effect
  first and wait a few records further on. A character is typed every 5 frames; a press completes the line.
- Script commands (op bytes, arguments) the texture viewer uses, found by reading and confirmed by drawing with them:
  `000004` slot, name index in filename.bin, 0 = load a sprite; `010004` slot = drop it; `000180` 0, 1000, 0 and `000104` =
  start a new screen; `050104` layer, slot, alpha = place it; `010104` milliseconds, 0 = show; `050001` ms = wait;
  `020001` offset = jump; `030001` offset = call; `0a0280` = close the text window.
- Texture loader 0x0888BA50 (object in a0): archive at +0x24 is GRAPHIC, at +0x28 BATTLE or KCARD, mounted by 0x0888C844
  (a1 = 0 BATTLE, else KCARD). Names that start with BT go to +0x28 as they are, others to +0x24 with `.zip`. The lookup
  takes the exact path in the archive (`tutorial/tu_cap02.zip`).
- Battle HP: five equal words per side at the start of a battle, the enemy's 0x130 bytes behind the player's (heap).

## Release playtests

Run `python -X utf8 tools/story_battles.py` with the current scene states. It finds each “Skip the battle?”
message in the built scenario and takes the No branch. The screen tour takes Yes on its way to the tutorial.
Review the later frames in each `work/play/battles/<section>/` folder for the combatants and HUD. Some parties
have very low HP when the warp skips recruitment.

The numbered sessions in `docs/bugs.md` use the `play.py` controller. For example, to start a fresh session
on the opening scene after checking the scene stamp against the current ISO, run

```
python -X utf8 tools/skill.py play.py work/play/next01 --rom build/twinkle_en.iso --state work/qa/scenes/taiga_1.ppst --wait 620
```

`tools/release_checks.py textcover` reads each shot's record position from the tour, resolves both speaker and
dialogue pointers in the built script, and runs `textcover.py` on those textdata offsets. This measures the
records reached by the PSP debugger. The visual verdicts cover how they rendered, and `qa_check.py` handles
the separate executable and SFO strings.

## Saves

- Runs use `tools/debug/ppsspp-plain.ini` (`EncryptSave = False`), so game-written saves are plain.
- `SYSTEM.DAT` (32768 bytes): u32 at 0x1C = sum of the u32 words from 0x20 (verified: the game accepts an edited file).
  0x100-0xE00 holds unlock flags: filled with 1, every tutorial and status entry is listed (`tools/debug/save.py`).
- `SAVE000.DAT`: written by the game from the message box menu (START > first item); the `cont` base loads it.
  Not edited: warps set the position directly.

## Menus and keys

START in a message box opens save / load / options / install / controls / title. Title menu: STARLIT BRAVE (new game,
continue, BRAVE MODE, BRAVE MODE last boss), versus, cards, tutorials, status, options, data install.

### The phase 8 check

`tools/screens.py sheets`, `tools/tour.py sheets` and the same for the original's shots (`--names` the English folder) make
the sheets in `work/qa/tour` and `work/qa/tour_jp`; `tools/qa_review.py` has the review agent judge every sheet without a
current verdict (rules: `docs/visual-qa-brief.md`); `tools/qa_check.py` is the one command that proves phase 8.

- Text coverage without Lua hooks: `tour.py missing` (each message record has a shot from its own record),
  `docs/qa-strings.tsv` (strings outside the message window), `screens.py dialogs` and `texview.py --redrawn` stand in for
  the skill's `textcover.py`.
- Stress save: the `unlocked` base (`tools/debug/save.py`) lists every tutorial, status page and guest. The game has no
  variable names or counts in its texts except the card's name and greeting, typed on the firmware keyboard and limited by
  the game; the longest line of each box is measured by `boxes.py` (`docs/boxes.tsv`).
- Data install: run to the end in the emulator (320 MB in `SAVEDATA/ULJS00315DAT`), and the game boots with it.
