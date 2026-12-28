# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Phase 4 passed 2026-12-28.
- **Done:** phase 0 setup; phase 1 recon (`docs/re/`, `tools/recon_check.py`); phase 2 debug tool
  (`tools/debug/warp.py`, `docs/re/debug.md`): 82 scenes from cold boots (menus, VS and tutorial battles, BRAVE MODE,
  load, every `###` script section), save editor `tools/debug/save.py`, string viewer `warp.py view <ids>`.
  Phase 3 (`tests/test_identity.py`): byte-identical disc after repacking the four DISK2 CPKs and all 93 chunks
  of textdata, scenario and filename. See `docs/re/archives.md` for `tools/cpk.py` and `tools/pjchunks.py`.
  Phase 4 (`tests/test_extract.py`): 3,126 entries in 41 JSON files including EBOOT, PARAM.SFO and three possible
  battle captions. See `docs/re/text.md` for controls, protected keys and offsets. The relocation probe
  (`work/relocated.iso`) moved all 2,959 PJADV strings. 82/82 scenes passed, 81 identical shots and one changed
  save timestamp (`work/qa/relocated`). Normal `build/twinkle_en.iso` remains the unmodified smoke-tested ISO.
- **Next:** phase 5: use `pjtext.relocate` and `extract.script_archive` for the marker build. Preserve pool order
  (never rotate except in the probe). Decide font and wrapping, test textdata growth, sign any EBOOT changes,
  verify markers and measure every group in-game for the boxes.py gate. Exclude status=data from translation.
- **For later phases:**
  - Not covered by a scene: the staff roll and endings as such (only their script sections), TUTORIAL05 (stub, black
    when warped to), link battles. Story battles are reached only through VS/tutorial/BRAVE routes so far.
  - Menu scenes are proven by a screen word (`docs/re/debug.md`); re-read the values if the English build changes them.
  - Install data (`INSDIR/*.DAT`) shadows GRAPHIC/BATTLE/KCARD: ignore it in the EBOOT or rebuild it (phase 5).
    Lines wrap by character, so the inserter wraps. Check the three `bv_sb002_nan1` candidates in battle.
  - EBOOT ptr fields list literal addresses only. Trace instruction references before moving strings.
  - The warp addresses assume the original `.bss` layout; check them after any EBOOT patch.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
