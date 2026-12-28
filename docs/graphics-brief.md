# Graphics brief - Twinkle Crusaders: Starlit Brave!! (PSP)

You redraw Japanese text that is part of a texture in English for a fan patch (480x272 screen, 1:1 pixels).
Work only on the group named in your dispatch, every row of it. Do all the drawing yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit).

## Read first
1. `work/gfx/<group>.txt`: your rows (id, size, source file, what it is, Japanese as surveyed: often incomplete or misread,
   so read the texture itself). Originals: `work/gfx_all/<id>.png`.
2. The docstring at the top of `tools/gfx.py` (the generator: TSV columns, erase modes, options), `gfx/styles.json`, and
   `gfx/pilot.tsv`, which shows the approach. `python -X utf8 tools/gfx.py compare pilot build/tmp.png` shows the result.
3. `glossary.md`: names and terms exactly as there. `docs/style-reference.md` only if your textures hold character speech.

## You may write only
`gfx/<group>.tsv`; your own styles in `gfx/styles/<group>.json` (style names prefixed `<group>_`; "base" inherits);
`tools/gfx_<group>.py` with `draw(id, im, orig)` if the generator can't do something; `gfx/sprites/<group>.tsv` and
`gfx/cells/<group>.tsv` (below); `gfx/out/` through the generator; scratch files in `work/gfx/<group>/`. Edit files with the
Write/Edit tools, not heredocs or `sed -i`. Don't touch `tools/gfx.py`, the build, `glossary.md` or another group's files,
don't run the build or an emulator, don't commit. Only fonts from `fonts/`.

## Working method
- Look at originals enlarged: `python -X utf8 tools/gfxsheet.py work/gfx/<group>/a --ids id1,id2 --zoom 3`, or crop with your own
  read-only script. Put several textures on one sheet; don't open every PNG alone.
- `python -X utf8 tools/gfx.py measure ID [x,y,w,h]` gives the text rows and columns.
- Every row of the TSV has 7 tab-separated columns; write `-` where a column has no value.
- Many textures of one kind: fix the layout on one, then fill in the others.
- A texture that holds nothing to translate (unreadable squiggle, decoration, English already) gets one row with style
  `keep`, rect `-`, and the reason in `text`.

## Sprite cells: text outside its cell is cut off
- `python -X utf8 tools/sprites.py ID` lists the cells the game cuts from the texture and where each lands on screen;
  `sprites.py sheet ID OUT.png` draws them. "whole texture" or an empty list: no cells known.
- English may use the whole cell. If it still doesn't fit in a readable size, enlarge or move the cell with a row in
  `gfx/sprites/<group>.tsv`: `sprite, x, y, u, v, w, h, note` (`-` keeps a value; changing u,v lets you use an empty area of the
  texture). Watch the screen neighbours, and change every state of the button (ON, N, highlighted) alike.
- The battle HUD sheet has its cells in the executable instead: `tools/cells.py` (`gfx/cells/<group>.tsv`).

## Style
- Translate everything, faithfully and in full words; no abbreviations. Squeeze (`xmin`), a narrower font or a wider cell come
  first; if it still can't fit, use shorter wording with the same meaning and report it.
- Match the original's colour, outline, glow, weight and position. Smallest readable size on this screen: about 10 px for
  bold text, 9 px capitals. Paragraphs: reflow them in the same box, same line spacing or a bit tighter.
- Over artwork use `inpaint`, not a flat colour; nothing of the Japanese may remain.
- Highlighted or greyed twins and glow or silhouette layers are separate textures: same text, same place, same size.
- Colour count: a texture has 16 or 256 colours including the art, so don't add new hues without need.
- Sentence case for messages, Title Case for names, buttons and headings. Plain hyphen or "..." as in the glossary.
- Buttons: the circle, cross, triangle, square, L and R symbols stay as drawn.

## Check
- `python -X utf8 tools/gfx.py render <group>` runs clean; `gfx.py check <group>` reports 0 problems (text in no single cell:
  fix it, or explain in the report why it is right).
- `python -X utf8 tools/gfx.py compare <group> work/gfx/<group>/cmp.png --ids a,b --zoom 2` and look at every texture once:
  readable, inside its box, no Japanese left, no collision.
- Every id of your list appears in `gfx/<group>.tsv`.

## Report (reply with only this, short)
Rows done; rows kept and why; `NEW TERM: jp -> en`; `UNSURE: id - note`; cells changed; shared-code changes you need.
