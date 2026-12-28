# Twinkle Crusaders: Starlit Brave!! — English patch {VERSION}

Unofficial fan translation for PSP. Use your own Japanese UMD dump. No game image is included.
Please share only the patch and this README. Do not distribute pre-patched ISOs.

## Apply the patch

1. Extract the zip and put your clean ISO in the same folder. Name it `original.iso`.
2. Check that the size and hashes match the Japanese disc below.
3. With xdelta3 3.1.0 on your PATH, run this command in that folder.

```sh
xdelta3 -d -B 1111523328 -s original.iso Twinkle_Crusaders_Starlit_Brave_EN_v{VERSION}.xdelta twinkle_en.iso
```

4. Check the result against the English ISO below. Boot it from a cold start. Old emulator states can restore
   Japanese code and graphics. Circle confirms and cross cancels. On a fresh memory stick choose Yes to create
   system data and use cross to dismiss the notices.

## Disc checks

- [Japanese disc, Redump data](https://data.spludlow.co.uk/redump/redump/Sony%20-%20PlayStation%20Portable/Twinkle%20Crusaders%20Starlit%20Brave%20%28Japan%29)
  (ULJS00315, version 1.01) — {BASE}, MD5 284e7d7af79ac90b224bbba7fec6da6f
- English ISO — {PATCHED}

## Translation status

| Part | Language |
|---|---|
| Story, choices, tutorials | English with honorifics. Some jokes were adapted. |
| Menus, cards, abilities, battle graphics, system messages | English |
| Name and greeting entry | English prompts with the original keyboard and name filter |
| Title, opening movie text and credits | English. Some readings of staff and cast names are uncertain. |
| Voices and song | Japanese audio, English dialogue text, no lyric subtitles |

Tested in PPSSPPHeadless qa-4. Playtests sampled each chapter from scene saves. Physical PSP hardware,
existing hardware installs, multiplayer and card exchange between consoles are untested.

## Credits and support

The original game belongs to its rights holders, including Pencil and ASCII Media Works. This independent
mtlgames translation used extensive AI assistance from Claude and Codex. See the
[project](https://github.com/mtlgames/twinkle-crusaders-starlit-brave-en) for source, font credits and licences.
Please [report issues](https://github.com/mtlgames/twinkle-crusaders-starlit-brave-en/issues) with the scene,
steps, emulator version and a screenshot or save if available.
