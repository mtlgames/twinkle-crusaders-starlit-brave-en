# Release playtests

## 1.0, 2026-12-29

ISO SHA-1 `626259569133a94ac618f711f2803818d5ea867f`. Three Claude playtesters used the same PPSSPPHeadless qa-4 build as the
tours. Each session starts on a scene state from this ISO, chapter 19 from a cold boot. The clean-up after the release
deleted the shots and states (`work/play/`, folders below); each session's inputs and report stay in `work/review/playtests-1.0/`.

The numbers follow the story manifest. Sessions 01-17 sampled at least six complete pages each.

| Chapter | Last step | Route checked |
|---|---|---|
| 01 | 0015 | `final-62625956/01`: Synn's recap, "Synn's Room" / "Early Morning", five more pages |
| 02 | 0013 | `final-62625956/02`: Bylas's attack, story menu, both Controls pages and back to the same line |
| 03 | 0010 | `final-62625956/03`: Halo exchange, Auto, backlog |
| 04 | 0007 | `final-62625956/04`: Riesling's apology to Taiga's question about the wings |
| 05 | 0006 | `final-62625956/05`: Bylas's attack to Taiga's "everyday thing" |
| 06 | 0006 | `final-62625956/06`: Cranky Cream Donuts |
| 07 | 0010 | `final-62625956/07`: School gate, Save and cancel back to the same line |
| 08 | 0007 | `final/08b`: Feena and the school uniform to Temari |
| 09 | 0007 | `final/09b`: fortune stall, three pages turned by Auto |
| 10 | 0006 | `final/10b`: girls' dorm |
| 11 | 0006 | `final/11b`: pool |
| 12 | 0025 | `final/12b`: soba shop, then the shopping street with its place name |
| 13 | 0006 | `final/13b`: blue flame |
| 14 | 0008 | `final/14b`: fortune to Ana's "My eyes!" |
| 15 | 0007 | `final/15-rc2`: Helena and Ria |
| 16 | 0008 | `final/16-rc2`: Tower of Finis |
| 17 | 0008 | `final/17-rc2`: Azel to Macaroon's challenges |
| 18 | 0037 | `final/18-rc2`: Extra Attack tutorial, Basic Combat up to Charge |
| 19 | 0061 | `final/19-rc2`: cold boot, New Game, save, overwrite, load, delete, all Options pages, Return to Title |

### Accepted for 1.0

All of these are cosmetic or wording. None hides or cuts text. Fix them together in the next build.

- Auto mode turns a page about a second after its last letter. The page stays up about as long as in the original, but English
  spends more of that time typing (session 09).
- Backlog: about 2 px too much space behind the opening bracket of a speaker's name (`[ Taiga]`).
- Controls, Battle Screen: the "g" of "Right" touches the "A" of "Attack" in the row below (session 02, step 0010).
- Options: Battle Speed Adjustment runs from "Slow" to "High"; "Fast" is the better word (session 19, step 0044).
- Options: the first line of the Reset Settings question is as wide as its bubble (session 19, step 0046).

Checked and not bugs:

- The story font has one curled apostrophe, the same before and after a word (`docs/visual-qa-brief.md`).
- The empty Directional Buttons row on the Adventure Screen page is empty on the Japanese disc.
- Helena's speech bubble in chapter 15 has the original's position: only text offsets differ from the Japanese script.
- After a warped start of chapter 15 the game asks about Synn's tutorial. The script's question there names Ria Kujyo.

### Earlier candidates of 1.0

Playtests of the builds `7abe25ab…` and `f53f17fe…` found a wide gap behind inline icons, jokes against ruling D10, save prompts
that did not read as questions, place and time names cut by their wipe, and a missing border line on 24 cards. All are fixed.

### Story battles

`python -X utf8 tools/story_battles.py --out work/play/final/battles` selected No at all 12 "Skip the battle?" prompts.
The selection and battle HUD appeared on every route. This complements the Yes branch on the screen tour and the separate VS
win and loss routes. Warping straight to a prompt retains new-game flags and can give a different party and HP.
The tests cover entry and opening turns. They do not establish that a continuous playthrough can finish every fight.

Physical PSP hardware, two-console modes and existing installs remain untested. Report player issues through
[GitHub](https://github.com/mtlgames/twinkle-crusaders-starlit-brave-en/issues) with a save or a screenshot.
