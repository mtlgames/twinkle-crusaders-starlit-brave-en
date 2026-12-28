# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (not started). Phase 8 passed 2026-12-28 (`python -X utf8 tools/qa_check.py`: smoke, 82 debug-tool
  scenes, a shot of every message record and every other string, every redrawn texture as the game draws it, centred
  boxes, and a codex verdict for each of about 1,700 tour sheets of the final build).
- **Done:** phases 0-5: setup, recon (`docs/re/`), debug tool (`tools/debug/warp.py`), identity, extraction, engine
  (`docs/boxes.tsv`, `docs/re/font.md`, `docs/re/text.md`). Phases 6-7: script, graphics, movie, insertion:
  - Text: 3,126 entries; `python -X utf8 tools/translate_check.py`. A script change makes that chapter's story verdict stale:
    `batches.py chapters`, `qa_gate.py init`, `review.py story`, `qa_gate.py verdict` again. Review findings and their
    dispositions: `docs/review-findings.tsv` (`tools/findings.py`).
  - Graphics: 447 textures in 11 groups (`gfx/*.tsv`, `tools/gfx_*.py`), sprite cells (`gfx/sprites/`, `gfx/cells/`), XMB
    icons (`tools/xmb.py`), opening movie (`tools/movie.py`, `tools/pmf.py`).
  - `tools/build.py` makes `build/twinkle_en.iso` in about 1 minute (first time 5: the movie); don't run it beside other
    heavy jobs, it runs out of memory. `tools/insert_check.py` (pre-commit hook) compares a fresh build with the disc.
  - Phase 8 fixed: the backlog's line breaks and lost spaces, letters cut by the next letter's edge ("Ryusei" read
    "Fyusei"), location plates cut by their wipe, battle target names with wrong colours, Thunder and Aqua swapped on the
    status pages, selection stars on the card settings, element names missing on the tutorial's pictures, leftover jokes that broke ruling D10, and small layout faults.
- **Next:** phase 9: `tools/release.py` (from the skill's `assets/release.py`), agent playtests of every chapter on the
  release candidate with `docs/bugs.md`, README with the base ROM hashes, 4 page screenshots, patch and zip. Never publish.
  - After any change to the build: `sh tools/retour.sh`, `tools/qa_review.py`, `tools/qa_check.py`
    (`docs/re/debug.md`, Tours; about 20 minutes in all). Verdicts of sheets whose pixels did not change stay.
  - A new disc file or archive entry must be added to `tools/insert_check.py`; a new write into the executable, script,
    font or a texture goes through `writelog`; new Japanese in `jp_scan.py` needs a read and a reason.
- **Not covered by phase 8:**
  - A real PSP and its XMB. Link battles and card exchange (they need two consoles); their texts and textures were seen
    through the dialog tour and the texture viewer.
  - Story battles in their own story order: battles were reached through VS, tutorial and BRAVE routes. The playtests of
    phase 9 cover it.
  - The maker logo (`13eb0ad2c222`) is clean in the built ISO, but no boot, movie or title frame showed it: probably unused.
  - TUTORIAL05 is a stub, black when warped to. Warped story scenes may show a plain background: the warp skips its script.
  - The warp addresses assume the original `.bss` layout; check them after any EBOOT patch.
- **Open bugs:** none.
- **Waiting on the user:** no blocking question. If you know better readings for the staff and voice actor names listed as
  unsure at the end of `glossary.md`, change them there and in `gfx/`.
