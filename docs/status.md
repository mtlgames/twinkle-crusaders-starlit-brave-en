# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release 1.0 built and verified locally on 2026-12-28. All phases passed. Phase 8's 82 scenes and 1,675 reviewed sheets
  cover every message record, the other text groups, redrawn textures and centred boxes.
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
  - Phase 9 has three playtesters' results for all 19 chapters in `docs/bugs.md`, plus the No branch of all 12 story
    battle prompts. Four full frames from this candidate are in `docs/screenshots/`. See D16 for the movie audit.
  - `python -X utf8 tools/release.py --version 1.0 --force` passed. 37 tests, cold boot, 2,805/2,805 message and
    speaker strings, both manifests current, zero scenes to re-tour. The patch reproduced the tested ISO byte for byte.
    `build/twinkle_en.iso` SHA-1 `56ebe91892af5506e98ed409de47fce179c48642`, CRC32 `E61A0481`.
    `release/Twinkle_Crusaders_Starlit_Brave_EN_v1.0.zip` contains just the audited xdelta and README.
- **After 1.0 (user report, D17):** letters are spaced by their own width, no more gaps after i and l (`docs/re/font.md`,
  Proportional pitch). `build/twinkle_en.iso` SHA-1 `73f742f9b4a4fc95a7014b370e2d1564c91b32ba` has it; the 1.0 zip and
  its hashes above do not. `tools/insert_check.py` passed, every tour was redone, and all 2,973 story shots were compared
  with the font (2,939 to the pixel, 32 with inline effects and 2 short shouts by eye).
- **Next:** a release with the new spacing (`tools/release.py`), when the user wants it. Keep the zip and ISO local. Never publish from the harness.
  - After any change to the build: `sh tools/retour.sh`, `tools/qa_review.py`, `tools/qa_check.py`
    (`docs/re/debug.md`, Tours; about 20 minutes in all). Verdicts of sheets whose pixels did not change stay.
  - A new disc file or archive entry must be added to `tools/insert_check.py`; a new write into the executable, script,
    font or a texture goes through `writelog`; new Japanese in `jp_scan.py` needs a read and a reason.
- **Test limits**
  - A real PSP and its XMB. Link battles and card exchange (they need two consoles); their texts and textures were seen
    through the dialog tour and the texture viewer.
  - Continuous story progression. Sessions sampled each chapter. The story battle routes use new-game party data.
  - The maker logo (`13eb0ad2c222`) is clean in the built ISO, but no boot, movie or title frame showed it: probably unused.
  - TUTORIAL05 is a stub, black when warped to. Warped story scenes may show a plain background: the warp skips its script.
  - The warp addresses assume the original `.bss` layout; check them after any EBOOT patch.
- **Open bugs:** none.
- **Waiting on the user:** no blocking question. If you know better readings for the staff and voice actor names listed as
  unsure at the end of `glossary.md`, change them there and in `gfx/`.
