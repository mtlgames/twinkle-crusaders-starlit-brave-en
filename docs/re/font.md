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
