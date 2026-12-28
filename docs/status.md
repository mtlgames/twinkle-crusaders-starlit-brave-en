# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started). Phase 1 passed 2026-12-28. Last build: unmodified copy of the ISO, boots to the title menu.
- **Done:** phase 0 setup; phase 1 recon: `docs/re/` (archives, text, font, graphics), `tools/recon_check.py`, unpackers
  `tools/crilayla.py`, `tools/tm2.py`, `tools/gfxdump.py`.
- **Next:** phase 2. Reach any scene from a cold boot.
  - Story scenes are PJADV records in `scenario.bin` (`docs/re/text.md`): a warp could patch the start record, or a
    save editor could set the script position. Saves are `SAVE0xx.DAT` / `SYSTEM.DAT`.
  - From a fresh memstick, `tools/routes/boot.txt` reaches the title menu; circle, circle from there starts a new game
    (menu item STARLIT BRAVE, then 最初から) and a chapter card, then the first message box.
  - Battle scenes need their own route (stage table: `Battle/stage.ini` after XOR, `docs/re/archives.md`).
- **For later phases:** install data (`INSDIR/*.DAT`) shadows GRAPHIC/BATTLE/KCARD: ignore it in the EBOOT or rebuild
  it (phase 5). Lines wrap by character, so the inserter wraps. Scenario string offsets must all be rewritten
  (phase 4). `bv_sb002_nan1` captions: check in a battle.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
