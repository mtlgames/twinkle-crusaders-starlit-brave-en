# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation and graphics (not started). Phase 5 passed 2026-12-28.
- **Done:** phase 0 setup; phase 1 recon (`docs/re/`, `tools/recon_check.py`); phase 2 debug tool
  (`tools/debug/warp.py`, `docs/re/debug.md`): 82 scenes from cold boots (menus, VS and tutorial battles, BRAVE MODE,
  load, every `###` script section), save editor `tools/debug/save.py`, string viewer `warp.py view <ids>`.
  Phase 3 (`tests/test_identity.py`): byte-identical disc after repacking the four DISK2 CPKs and all 93 chunks
  of textdata, scenario and filename. See `docs/re/archives.md` for `tools/cpk.py` and `tools/pjchunks.py`.
  Phase 4 (`tests/test_extract.py`): 3,126 entries in 41 JSON files including EBOOT, PARAM.SFO and three possible
  battle captions. See `docs/re/text.md` for controls, protected keys and offsets. The relocation probe
  (`work/relocated.iso`) moved all 2,959 PJADV strings. 82/82 scenes passed, 81 identical shots and one changed
  save timestamp (`work/qa/relocated`). Normal `build/twinkle_en.iso` remains the unmodified smoke-tested ISO.
  Phase 5 (`python -X utf8 tools/marker.py check`): signed `build/markers.iso`, 340,231 textdata bytes,
  smoke passed, 7/7 scenes, keyboard and six viewer shots under `work/qa/boxes/`, printable ASCII and all
  seven window groups passed. See `docs/boxes.tsv`, `docs/re/font.md` and `docs/re/text.md`.
- **Next:** phase 6. Prepare the batches and graphics work from the skill. Use codex for independent reviews
  per D7. Translate 2,865 entries (including seven XMB fields), skip 261 data rows. Use
  `tools/windows_text.py` for word wrapping and fit. Keep the inline effects, adapt the four ruby lines
  to ordinary English (ASCII ruby cut off the line). Follow D1-D5 for naming, art and credits.
- **For later phases:**
  - Not covered by a scene: the staff roll and endings as such (only their script sections), TUTORIAL05 (stub, black
    when warped to), link battles. Story battles are reached only through VS/tutorial/BRAVE routes so far.
  - Menu scenes are proven by a screen word (`docs/re/debug.md`); re-read the values if the English build changes them.
  - Reuse `tools/engine.py` in the insertion build for punctuation, disc mounts, dialog fixups and signing.
    No physical PSP, installed-data or XMB display test yet. Watch for Nanaka captions during battle QA.
  - EBOOT ptr fields list literal addresses only. Trace instruction references before moving strings.
  - The warp addresses assume the original `.bss` layout; check them after any EBOOT patch.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
