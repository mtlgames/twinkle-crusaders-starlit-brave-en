# Font

Files in `GAMEINIT.CPK font/` (CRILAYLA; `tools/crilayla.py`, `tools/tm2.py`).

| File | Content |
|---|---|
| `sulakyapi12/font12_0.tm2`, `font12_1.tm2` | 512x512 4-bit glyph sheets, 12 px bitmap font, with half-width ASCII and JIS kana/kanji (verified by render) |
| `sulakyapi12/abc.w_abc` | 146,502 bytes, per-character metrics, header `05 00 00 00`, float 19.0 (guess; format not decoded) |
| `sulakyapi8/`, `sulakyapi12_save/` | small digit/label sheets (64x64) |

Message text uses the 12 px font; ASCII is drawn half-width and fixed (verified by boot). Whether a VWF is possible
through `abc.w_abc` alone is a phase 5 question. The EBOOT's system dialogs are drawn by the firmware.
