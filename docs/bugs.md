# Release playtests

## 1.0 candidate, 2026-12-28

ISO SHA-1 `56ebe91892af5506e98ed409de47fce179c48642`. Three Codex playtesters used the same PPSSPPHeadless
qa-4 build as the tours. Each session starts on a scene state from this ISO. The local evidence is in
`work/play/NN/` with the inputs in `log.tsv`, numbered shots and states, and the tester's `report.md`.
No tester reported an issue. There are no fixes or waivers outstanding.

The numbers follow the story manifest. Sessions 01–17 sampled at least five new complete pages each.

| Chapter | Last step | Route checked |
|---|---|---|
| 01 | 0007 | Synn's recap through dawn and the morning narration |
| 02 | 0009 | Bylas's attack and Taiga's reply, story menu and Controls |
| 03 | 0007 | Halo exchange, Auto, replay and backlog comparison |
| 04 | 0006 | Riesling's apology, Lolotte's entrance and Synn's reply |
| 05 | 0005 | Cranky Cream Donuts through Feena's reply |
| 06 | 0006 | Feather clue through Taiga and Packy's argument |
| 07 | 0010 | School gate, Save and cancel back to the same line |
| 08 | 0006 | Shrine, Shio's apology and Packy's hair ribbon remark |
| 09 | 0008 | Fortune stall through Crys's invitation, Auto |
| 10 | 0005 | Dormitory, portrait and speaker changes through Temari's confirmation |
| 11 | 0005 | Pool, three-line question and offscreen call |
| 12 | 0005 | Soba shop, Sally's cutaway through Ana's greeting |
| 13 | 0005 | Blue flame through Dokuro-chan's chant |
| 14 | 0006 | Fortune through Feena's reaction |
| 15 | 0006 | Helena and Ria through Synn's reply |
| 16 | 0005 | Tower of Finis explanation through Rin's question |
| 17 | 0007 | Azel through Macaroon's challenge and Synn's response |
| 18 | 0015 | Tutorial diagrams, HP, STUN, EX, timeline, symbols, ACT and the Attack and Charge explanation |
| 19 | 0015 | New Game, create system data, save and verify slot 01, text and sound settings, return to menu |

### Story battles

`PSP_GRAPHICS=vulkan python -X utf8 tools/story_battles.py` selected No at all 12 “Skip the battle?” prompts.
The selection and battle HUD appeared on every route. See frames 003 and 024–030 under
`work/play/battles/<section>/`. This complements the Yes branch on the screen tour and the separate VS win
and loss routes. Warping straight to a prompt retains new-game flags and can give a different party and HP.
The tests cover entry and opening turns. They do not establish that a continuous playthrough can finish every fight.

Physical PSP hardware, two-console modes and existing installs remain untested. Report player issues through
[GitHub](https://github.com/mtlgames/twinkle-crusaders-starlit-brave-en/issues) with a save or a screenshot.
