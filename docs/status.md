# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (not started). Phase 3 passed 2026-12-28. Last build: unmodified ISO, smoke reached title menu.
- **Done:** phase 0 setup; phase 1 recon (`docs/re/`, `tools/recon_check.py`); phase 2 debug tool
  (`tools/debug/warp.py`, `docs/re/debug.md`): 82 scenes from cold boots (menus, VS and tutorial battles, BRAVE MODE,
  load, every `###` script section), save editor `tools/debug/save.py`, string viewer `warp.py view <ids>`.
  Phase 3 (`tests/test_identity.py`): byte-identical disc after repacking the four DISK2 CPKs and all 93 chunks
  of textdata, scenario and filename. See `docs/re/archives.md` for `tools/cpk.py` and `tools/pjchunks.py`.
- **Next:** phase 4: extract the text ranges in `docs/re/text.md` to `script/`, prove byte-exact encoding roundtrips
  and coverage, and verify scenario pointers with moved strings. Preserve the string viewer's zero-based IDs.
- **For later phases:**
  - Not covered by a scene: the staff roll and endings as such (only their script sections), TUTORIAL05 (stub, black
    when warped to), link battles. Story battles are reached only through VS/tutorial/BRAVE routes so far.
  - Menu scenes are proven by a screen word (`docs/re/debug.md`); re-read the values if the English build changes them.
  - Install data (`INSDIR/*.DAT`) shadows GRAPHIC/BATTLE/KCARD: ignore it in the EBOOT or rebuild it (phase 5).
    Lines wrap by character, so the inserter wraps. Scenario string offsets must all be rewritten (phase 4).
    `bv_sb002_nan1` captions: check in a battle.
  - The warp addresses assume the original `.bss` layout; check them after any EBOOT patch.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
