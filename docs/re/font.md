# Font

Files in `GAMEINIT.CPK font/` (CRILAYLA; `tools/crilayla.py`, `tools/tm2.py`).

| File | Content |
|---|---|
| `sulakyapi12/font12_0.tm2`, `font12_1.tm2` | 512x512 4-bit glyph sheets, 12 px bitmap font, with half-width ASCII and JIS kana/kanji (verified by render) |
| `sulakyapi12/abc.w_abc` | 146,502 bytes, glyph index and metrics, header `05 00 00 00`, float 19.0 |
| `sulakyapi8/`, `sulakyapi12_save/` | small digit/label sheets (64x64) |

## English rendering (verified with `python -X utf8 tools/marker.py check`)

The marker build keeps the original's fixed 7 px ASCII pitch: it measures the widest case. The English build spaces
letters by their width, see Proportional pitch. No external font needed. The main ABC table maps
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

## Proportional pitch

The original puts every ASCII letter 7 px after the last one, so i, l and I (1 px of ink) stood in wide gaps ("tal king",
"ori gi nal"). `engine.proportional` moves the pen by the letter's ink width plus 2 px instead, 5 px for a space. Verified
in the viewer (IDs 113, 62-66), the unnamed prompt, the pink tutorial window, the card greeting and the backlog.

- `text_width`, RAM 0x08822B2C (ELF 0x1EB80), adds up the steps in the 128-byte table before it (0x08822AAC). Both replace a
  function of 704 bytes that no jump, address pair or data word refers to; 0x08822BB8-0x08822D6B is still free.
- In the grid a Shift-JIS character has its first byte first, but an icon (`\s01`-`\s04`) is a low byte and then 0xFF. Both
  take 14 px. Taking the 0xFF for a first byte made the gap behind every icon 7 px too wide; `tools/pixcheck.py` compares
  every story shot with the font, text behind icons included.
- Message window object (s1 or s5 in the code): +0x10 columns, +0x14 rows, +0x3C character grid, +0x40 cell of the next
  character, +0x44 pitch (float), +0x4C left, +0x50 top, +0x70 glyph pointers. The grid stays 52 cells a row, so line
  breaks don't change and `docs/boxes.tsv` (measured at 7 px a letter) is an upper bound.
- x of a character: 0x088F8650 (Shift-JIS) and 0x088F8A7C (ASCII). Centred windows, 0x088F8F00: 0x088F8FF8 and 0x088F9078.
  Backlog: 0x088FCE24 (name) and 0x088FD400 (message). Each called with the object's own pitch, 7.0 = 1:1.
- A glyph record's fifth halfword is its offset from the pen. `engine.bearings` sets it so that every letter's ink starts at
  column 3. The original's offsets let the two-pixel edge of f j t v x y z and others cover the last ink column of a wide
  letter before them ("Ry" read "Fy"); with an even gap of 2 px that can't happen. `tests/test_marker.py` checks every pair.

## Backlog

L in a message box opens the backlog. It reads the message window's grid (rows of 52 cells, zero cells behind a line break)
from a ring of 0x578-byte records at 0x089D40A0 and up. The text routine is 0x088FC738 (used only here): it skipped zero
cells and wrapped at the box's right edge, 45 letters, so words ran together ("HolyNight") and broke anywhere.
`engine.backlog` changes two things:
- code (ELF 0xF9184 and 0xF9378-0xF93B3, RAM = offset + 0x8803FAC): a zero cell ends the line, once. The new code stands in
  the room of a font-mode test that repeats itself;
- the box: record `0b0380` at joined scenario offset 0xA35CC holds left 70, right 394, pitches, line height, colours. Right
  is now 446, room for a row of 52. The scroll bar starts at x 462.
