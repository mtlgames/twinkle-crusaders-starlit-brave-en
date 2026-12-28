# Translator brief - Twinkle Crusaders: Starlit Brave!! (PSP, 2010)

You translate part of the Japanese script into English for a fan patch. A festival crossover comedy: visual novel scenes
with quick manzai banter, card-like battles and fourth-wall-breaking tutorials. Hero: Synn Sakura, broke student council
president and reluctant Demon Lord. All-ages console release: lewd jokes stay as light and non-explicit as the Japanese.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Read files over ~4 KB in parts (Read with offset/limit).

## Read first
1. `docs/style-reference.md` - the rules for everybody, then the voices of the speakers in your batches, and "Jokes that need rebuilding".
2. `glossary.md`, "Rulings", "Style rules" and "Fixed lines"; `build/terms_<batch>.txt` - the binding rows of this batch.
3. `docs/synopsis.md` - who is who, forms of address, late reveals, shared lines, and the chapters of your batches
   (`## ` headings name their script files; ids are in the file names). Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. Lines are in story order: use the neighbours. Several speakers
("シン / 大河") mean the same line is reused in several scenes: neutral wording that fits all of them.
Forms: `dialogue` (three lines of 50/50/48 characters = about 140 with word wrap; the game wraps by word, so write one
flowing text), `speaker` (a name plate, 24 max), `dialog` (system message: five lines of 22, and a byte limit for the
whole message; `{lf}` = line break, optional), `save_info`/`install_info`/`disc_title` (byte limit), `input_prompt`,
`greeting` (22).

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII. Write `\n` in dialogue only where a break must fall (rare).

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line with `python -X utf8 tools/batches.py fit "text" --id ID`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Wordplay is
  rebuilt so the joke lands (no translator notes).
- Write what an English-speaking character would say, not the shape of the Japanese sentence. Read each exchange aloud:
  the retort must answer the line before it.
- Keep the speaker audible. A line any speaker could have said is a mistake; so is piling three markers on one line.
- Quotes: a line in 「」 is in straight double quotes; a sentence running over several boxes still opens and closes each box
  as the Japanese does. Lines without 「」 are narration, choices or tutorial prompts: no quotes.
- Copy every `\s01`-`\s04` icon code where the Japanese has it. No `\{base|reading}` ruby in English.
- Honorifics kept (-san, -chan, -kun, -senpai, -sama, -dono), Western name order. ♪ -> `~`, ・・・ -> `...`, ！？ -> `!?`.
- Pronouns: Japanese drops them; take the sex from the synopsis table. Unknown people stay "someone"/"they".
- Buttons: ○ Circle, × Cross, △ Triangle, □ Square, L / R.
- If a line can't fit without losing meaning, keep the meaning, condense the padding, and report it as `LONG: id`.

## Consistency
Never edit `glossary.md` or `tools/`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
