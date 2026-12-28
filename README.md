# Twinkle Crusaders: Starlit Brave!! English translation

An unofficial English fan translation of **Twinkle Crusaders: Starlit Brave!!** (PSP, ASCII Media Works, 2010).
Use your own dump of the Japanese UMD. This project does not distribute pre-patched ISOs.

![English title menu](docs/screenshots/01-title.png)
![Story dialogue](docs/screenshots/02-dialogue.png)
![Battle](docs/screenshots/03-battle.png)
![BRAVE map](docs/screenshots/04-map.png)

## Apply the 1.0 patch

The release archive contains an xdelta patch and a README. Extract both. With xdelta3 3.1.0 on your PATH,
put the patch beside your clean dump, name the dump `original.iso` and run

```sh
xdelta3 -d -B 1111523328 -s original.iso Twinkle_Crusaders_Starlit_Brave_EN_v1.0.xdelta twinkle_en.iso
```

Boot `twinkle_en.iso` from a cold start. Loading an old emulator state can restore the Japanese code and graphics.
Circle confirms and cross backs out. On first boot, choose Yes to create system data, then dismiss the notices with cross.

### Supported disc

[Twinkle Crusaders Starlit Brave (Japan), Redump data](https://data.spludlow.co.uk/redump/redump/Sony%20-%20PlayStation%20Portable/Twinkle%20Crusaders%20Starlit%20Brave%20%28Japan%29)
matches this dump of ULJS00315, version 1.01.

| Check | Japanese ISO |
|---|---|
| Bytes | 1,111,523,328 |
| CRC32 | `9C8F064B` |
| MD5 | `284e7d7af79ac90b224bbba7fec6da6f` |
| SHA-1 | `2ad2d342d2d9b87cc75828b41bdb47e3ef433c86` |

The 1.0 English ISO is 1,212,497,920 bytes, CRC32 `8A46D9DD`, SHA-1 `626259569133a94ac618f711f2803818d5ea867f`.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story, choices and tutorials | English, with Japanese honorifics. Some jokes were rewritten. |
| Menus, cards, abilities, battle graphics and system messages | English |
| Name and greeting entry | English prompts. The original keyboard and name filter remain. |
| Title, opening movie text and credits | English. Some staff and cast name readings are tentative. |
| Song and voices | Original Japanese audio. Dialogue has English text. The song has no lyric subtitles. |

Tested in PPSSPPHeadless qa-4. Chapter playtests sampled the story from scene saves.
Hardware, existing hardware installs, multiplayer and card exchange between consoles are untested.
See the [playtest record](docs/bugs.md) and [translation decisions](docs/decisions.md) for details.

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

Use Python 3.12+ and FFmpeg with libx264 on your PATH. The first build extracts the artwork and renders the opening.

```sh
git clone https://github.com/mtlgames/twinkle-crusaders-starlit-brave-en
cd twinkle-crusaders-starlit-brave-en
python -m pip install pyeboot==0.3.0 Pillow numpy opencv-python pytest unicorn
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

The mtlgames project used extensive AI assistance from Claude and Codex for translation, engineering and QA.
See [font credits and licences](docs/fonts.md). Corrections are welcome.
