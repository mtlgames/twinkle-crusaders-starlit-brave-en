# Twinkle Crusaders: Starlit Brave!! (PSP) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; the skill's directory is printed by `python tools/skill.py`). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`  -> build/twinkle_en.iso (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint)
- Gate:     `python -X utf8 tools/insert_check.py`  (check + a fresh build compared with the disc; the pre-commit hook runs this, a few minutes)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/twinkle_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke` (cold boot -> title menu)
- Warp:     `python -X utf8 tools/debug/warp.py regen [--only NAME]` (any scene from a cold boot); `warp.py view 147,200-260` shows string ids in the game's box (`docs/re/debug.md`)
- Tours:    `sh tools/retour.sh` (all shots and sheets of the current build, 15 minutes), `python -X utf8 tools/qa_review.py` (codex verdicts), `python -X utf8 tools/qa_check.py` (the phase 8 check); parts: `docs/re/debug.md` §Tours
- Release:  `python -X utf8 tools/release.py --version X.Y` (written in phase 9; patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)

## Paths
- Original ISO: `rom/Twinkle Crusaders - Starlit Brave.iso` (ULJS00315, disc version 1.01; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: PPSSPPHeadless QA build `qa-4` (https://github.com/mtlgames/ppsspp/releases/tag/qa-4; one per machine, `%LOCALAPPDATA%/translate-retro-game/ppsspp-headless/`, via `tools/skill.py fetch_emu.py ppsspp-headless`). xdelta3 v3.1.0 in `tools/xdelta3/` (gitignored). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- PSP: OK = circle, cancel = cross. A fresh memstick opens two system-data dialogs before the logos (`tools/routes/boot.txt`). Ship a signed EBOOT, never a decrypted one.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
