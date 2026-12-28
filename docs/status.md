# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check (not started; most of the insertion already runs in the build). Phase 6 passed 2026-12-28.
- **Done:** phases 0-5: setup, recon (`docs/re/`), debug tool (`tools/debug/warp.py`, 82 scenes from cold boots), identity,
  extraction, engine (`docs/boxes.tsv`, `docs/re/font.md`, `docs/re/text.md`).
  Phase 6 (`python -X utf8 tools/translate_check.py`):
  - Text: 3,126 entries, `batches.py lint` 0 problems; codex reviews and fixes; story pass on 19 chapters
    (`work/qa/story/`). A script change makes that chapter's verdict stale and `translate_check.py` fail:
    `batches.py chapters`, `qa_gate.py init`, `review.py story`, `qa_gate.py verdict` again.
  - Every Critical/Important review finding has its disposition in `docs/review-findings.tsv` (`tools/findings.py`; `list`
    shows them beside the script). Changing one of those lines reopens its row: compare it again, then update `english`.
  - Graphics: 447 textures in 11 groups (`gfx/*.tsv`, `tools/gfx_*.py`, `docs/graphics-brief.md`), moved sprite cells
    (`gfx/sprites/`, `gfx/cells/`), XMB icons (`tools/xmb.py`), opening movie (`tools/movie.py`, `tools/pmf.py`).
  - `tools/build.py` puts all of it into `build/twinkle_en.iso` in about 1 minute (first time 5: the movie). Smoke passed,
    the movie plays through in the emulator (`tools/routes/movie.txt`), `tools/check.py` 27 tests passed.
- **Next:** phase 7. Set its `check` (suggestion: `tools/check.py` plus a check that `docs/polish.md` is fully ticked and that
  only expected disc files differ, `romdiff.py`). Decide the 13 open Minor lines in `docs/polish.md`.
- **For later phases:**
  - Phase 8, look at these graphics in the game: the out-of-bounds marker (`33bf2ea81bf5`), the EX DISABLED sign, friend card
    sheets, the squeezed names in the credits and lists, title banners, the bright gap at movie frame 221, dark patches in
    the wing behind the logo.
  - The maker logo (`13eb0ad2c222`) is clean in the built ISO, but no boot, movie or title frame showed it: probably unused.
  - Not covered by a scene: the staff roll and endings as such (only their script sections), TUTORIAL05 (stub, black
    when warped to), link battles, card exchange. Story battles are reached only through VS/tutorial/BRAVE routes so far.
  - Warped story scenes may show a white background: the warp skips the script that loads it.
  - No physical PSP, installed-data or XMB display test yet. Watch for Nanaka captions during battle QA.
  - EBOOT ptr fields list literal addresses only. Trace instruction references before moving strings.
  - The warp addresses assume the original `.bss` layout; check them after any EBOOT patch.
- **Open bugs:** none.
- **Waiting on the user:** no blocking question. If you know better readings for the staff and voice actor names listed as
  unsure at the end of `glossary.md`, change them there and in `gfx/`.
