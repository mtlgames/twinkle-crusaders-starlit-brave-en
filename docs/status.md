# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release 1.0 built and verified on 2026-12-29. All phases passed. Phase 8's 82 scenes and 1,684 reviewed sheets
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
    battle prompts. Four full frames are in `docs/screenshots/`. See D16 for the movie audit.
- **Release 1.0 (D17, D18):** published 2026-12-29, tag `v1.0`, repo public:
  https://github.com/mtlgames/twinkle-crusaders-starlit-brave-en/releases/tag/v1.0. English ISO SHA-1
  `626259569133a94ac618f711f2803818d5ea867f`, CRC32 `8A46D9DD`; the public zip, applied to the dump, gives that ISO.
  - `clean.py` then deleted `build/`, tools downloads and most of `work/`. Before the next build: `fetch_emu.py xdelta3`; the
    build redoes the art and movie; `warp.py regen` and the tours need the original's shots again (`docs/re/debug.md`).
  - Earlier local 1.0 zips were never published. Since then: letters spaced by their own width, no gaps after i and l
    (`docs/re/font.md`, Proportional pitch) or behind inline icons (`tests/test_marker.py`); jokes against D10 rebuilt; save
    prompts that read as questions; place and time names whole at both ends (`sprites.WIPE_WIDTH`).
  - `tools/pixcheck.py` compares every story shot with the font; `plate_*` in the screen tour shows every place and time.
- **Next:** player reports on GitHub, and the cosmetic items under "Accepted for 1.0" in `docs/bugs.md` with the next build.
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
- **Open bugs:** five cosmetic or wording items, listed in `docs/bugs.md` (Accepted for 1.0).
- **Waiting on the user:** no blocking question. If you know better readings for the staff and voice actor names listed as
  unsure at the end of `glossary.md`, change them there and in `gfx/`.
