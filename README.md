# Twinkle Crusaders: Starlit Brave!! English translation

Unofficial English fan translation of **Twinkle Crusaders: Starlit Brave!!** (PSP, ASCII Media Works, 2010): the source
text and tools that build the patch.

**Work in progress:** there is no patch to download yet. This repository holds no game data you can play; you need your
own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, cards, skills, system messages | Not started |
| Title screen, graphics with text | Not started |
| Credits, songs, voiced lines | Not started |

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite, including disc identity and Japanese text roundtrip checks against the original ISO. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+ and your own dump of the Japanese game (ULJS00315). The checks also use pytest and pyeboot (tested with pyeboot 0.3.0).

```sh
git clone https://github.com/mtlgames/twinkle-crusaders-starlit-brave-en
cd twinkle-crusaders-starlit-brave-en
# copy your dump to: rom/Twinkle Crusaders - Starlit Brave.iso
#   (1111523328 bytes, SHA-1 2ad2d342d2d9b87cc75828b41bdb47e3ef433c86; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/twinkle_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. Twinkle Crusaders: Starlit Brave!! is (c) its rights
holders; this project is not affiliated with them. Do not share patched ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
