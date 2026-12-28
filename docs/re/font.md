# Font

Files in `GAMEINIT.CPK font/` (CRILAYLA; `tools/crilayla.py`, `tools/tm2.py`).

| File | Content |
|---|---|
| `sulakyapi12/font12_0.tm2`, `font12_1.tm2` | 512x512 4-bit glyph sheets, 12 px bitmap font, with half-width ASCII and JIS kana/kanji (verified by render) |
| `sulakyapi12/abc.w_abc` | 146,502 bytes, glyph index and metrics, header `05 00 00 00`, float 19.0 |
| `sulakyapi8/`, `sulakyapi12_save/` | small digit/label sheets (64x64) |

## English rendering (verified with `python -X utf8 tools/marker.py check`)

Keep the game's fixed 7 px ASCII pitch. No VWF patch or external font needed. The main ABC table maps
character code c at byte 22 + 2c to a u16 glyph index. At 119300 is the u32 count (1511), followed by
18 bytes per entry. The nine little-endian halfwords give left, top, right, bottom, three spacing fields,
an unknown field and the zero-based sheet number. The loader uses both the extended table and the new ink.
`engine.with_font` adds nine original punctuation glyphs in vacant cells on sheet 1, y461, without
touching existing glyphs. Index 14 is clear, 13 is the recolored outline and 15 the white face.
ID 62 exercises ASCII 32-126 and double spaces. The gate checks every nonspace cell for ink
in `work/qa/boxes/view/00062.png`.

See `docs/boxes.tsv` for shots and `tools/windows_text.py` for the budgets. The window starts at x33.
Body rows start at x51, y193/214/235, with a 21 px baseline interval. The automatic break can split a word
after 52 letters. Use `wrap` with stored PJADV backslash-n breaks before encoding. IDs 63, 111, 2402 and
2897 test 50/50/48 cells with the last exclamation marks at x397/397/383, clear of the lower right icon.
The limit works for the pink tutorial and unnamed questions too. ID 64 tests a short last row.
The name field starts at x45 one row above the message. The one-line 24-character test ends at x209.
The small save font requires full-width digits. The firmware uses proportional lettering in prompts and
dialogs. PPSSPP clipped 25 W with an ellipsis, while 22 fit. Test actual dialog breaks again in phase 8.

Inline `\s01` through `\s04` are effects. Reserve one space in the width calculation.
ID 66 demonstrates `\s02`. ASCII `\{test|ruby}` cut the displayed text at the control in the viewer.
For the four Japanese ruby lines, integrate both meanings into the English sentence and check the
result in the viewer. Do not introduce ASCII ruby in the translation.

## Letter edges

Letters are drawn left to right with a two-pixel edge. A glyph record's fifth halfword is its offset in the 7 px cell:
f j t v x y z, S T V W X Y Z and some signs have 0, the others 1. The edge of a glyph with offset 0 covered the last ink
column of a wide letter before it ("Ry" read "Fy", "By" read "Ey"). `engine.letter_edges` clears the first edge column of
those glyphs in `font12_0.tm2`; no metric changes. `tests/test_marker.py` checks every pair of letters.

## Backlog

L in a message box opens the backlog. It reads the message window's grid (rows of 52 cells, zero cells behind a line break)
from a ring of 0x578-byte records at 0x089D40A0 and up. The text routine is 0x088FC738 (used only here): it skipped zero
cells and wrapped at the box's right edge, 45 letters, so words ran together ("HolyNight") and broke anywhere.
`engine.backlog` changes two things:
- code (ELF 0xF9184 and 0xF9378-0xF93B3, RAM = offset + 0x8803FAC): a zero cell ends the line, once. The new code stands in
  the room of a font-mode test that repeats itself;
- the box: record `0b0380` at joined scenario offset 0xA35CC holds left 70, right 394, pitches, line height, colours. Right
  is now 446, room for a row of 52. The scroll bar starts at x 462.
