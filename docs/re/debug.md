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

## Saves

- Runs use `tools/debug/ppsspp-plain.ini` (`EncryptSave = False`), so game-written saves are plain.
- `SYSTEM.DAT` (32768 bytes): u32 at 0x1C = sum of the u32 words from 0x20 (verified: the game accepts an edited file).
  0x100-0xE00 holds unlock flags: filled with 1, every tutorial and status entry is listed (`tools/debug/save.py`).
- `SAVE000.DAT`: written by the game from the message box menu (START > first item); the `cont` base loads it.
  Not edited: warps set the position directly.

## Menus and keys

START in a message box opens save / load / options / install / controls / title. Title menu: STARLIT BRAVE (new game,
continue, BRAVE MODE, BRAVE MODE last boss), versus, cards, tutorials, status, options, data install.
