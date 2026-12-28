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
| D8 | 2026-12-28 | Publishing | - | Commit and push to main; never `gh release create`, never change the repo's visibility. The run ends at a verified release zip. |
