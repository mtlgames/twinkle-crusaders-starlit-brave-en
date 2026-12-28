# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3, D5-D8 are the owner's standing answers, given in the run's prompt; D4 is the skill's default.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-28 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | Default: full names and terms, engine work before shortening. |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The original Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-28 | Review agent for independent reviews | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` / `vqa.py`. |
| D9 | 2026-12-28 | Names and terms fixed in phase 6 (agent's choice under D2, D6) | see glossary.md | Synn (on the disc: "Synn's Room"), Demon Lord / Demon Realm (over Demon King / World), the Re-Create, Cristelis, Tohsaka, Bylas (asset code `byl`; earlier fan pages have Bylous). |
| D10 | 2026-12-28 | Jokes sexualising characters who are or look like minors (2099-2128, 410-412, 1570-1571; since phase 8 also 1052, 1103, 1647-1648, 1692-1694, 2724; before the 1.0 release 394-395, 416, 419-421, 424 and the sausage label `f9adde4e1918`, redrawn with a fish, plus 1595 and the rest of the Ria scene, 2096-2149: おっぱい占い is "tickle fortune-telling") (agent's choice) | translate literally, rebuild | Rebuilt as harmless jokes (tickling, palm reading, swimming, peeling glue off your hands, a dog that licks faces) with the same rhythm. |
| D11 | 2026-12-28 | Logo (agent's choice under D5) | keep the Japanese logo, redraw | Redraw the line ティンクル☆くるせいだーす as "Twinkle Crusaders" in the original colours; the art already carries TWINKLE CRUSADERS and STARLIT BRAVE!! in English. |
| D12 | 2026-12-28 | 24 neon cut-in textures listed as sound effects (agent's choice) | redraw, keep | Keep: at full size they are lightning and light arcs, not kana. |
| D13 | 2026-12-28 | Opening movie (agent's choice under D3, D5) | subtitles, redraw | Name cards, copyright block and logo redrawn in the frames; sung lyrics are not subtitled. |
| D8 | 2026-12-28 | Publishing | - | Commit and push to main; never `gh release create`, never change the repo's visibility. The run ends at a verified release zip. |
| D14 | 2026-12-28 | Graphics wording where English repeats or cannot fit (agent's choice under D4, D5) | squeeze, shorten, drop | Status screen element badges use the game's own element icons ("Thunder" cannot fit 23 px); location plates lose their small English subtitle, because the title now says the same; 巨乳好き on the status screen is "Loves Curves" (D10). |
| D15 | 2026-12-28 | Staff names with several readings (agent's choice under D3) | keep kanji, best reading | Best reading in the credits; the unsure ones are listed at the end of glossary.md. |
| D16 | 2026-12-28 | 1.0 patch size (agent's choice under the harness's blanket preapproval and D13) | reduce movie quality, omit translated cards, allow the measured change | Keep the reviewed opening at full quality. The default 16 MiB audit rejected 20,313,017 bytes (19.37 MiB) including 7.1 MiB for the opening. Set the project limit to 19.5 MiB. Verify that precisely the 37 of 71 video groups containing English artwork changed, preserving all 919 audio packs and the timing. Keep the verbatim-data and signed EBOOT checks. |
| D17 | 2026-12-28 | Gaps after i and l in dialogue | (user's report) | The user finds the original's fixed pitch annoying in English: fix it. Letters are spaced by their own width (`docs/re/font.md`, Proportional pitch); line breaks stay as they were. |
| D18 | 2026-12-28 | Publishing 1.0 | keep the repo private, make it public | The user asked for the 1.0 release and chose a public repository. Replaces D8 for this release. |
