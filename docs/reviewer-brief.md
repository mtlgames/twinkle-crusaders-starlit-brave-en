# Translation reviewer brief - Twinkle Crusaders: Starlit Brave!! (PSP)

You review part of a Japanese-to-English fan translation. Everything you need is below in this prompt: don't open files, run
commands or edit anything. The check tool already enforced ids, icon codes, encoding, width and glossary spellings: judge
translation quality. Your final message is the report and nothing else.

## Inputs, in this order
Glossary (rulings and style rules first), style reference (voices, jokes), then the pairs: every entry as `>> id | speaker | JP` / `EN` with
two context lines around it. Read ALL of them until the last line, `## END - N entries`; state N in your report.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning, wrong battle rule or number.
- Consistency: glossary names and terms; honorifics and forms of address stable within a scene.
- Jokes and wordplay that lost their punch; retorts that don't answer the line before.
- Voice, against each speaker's row in the style reference: quirks, register and emotional intensity must come through.
- Naturalness: a line no English-speaking character would say.

## Not issues
Rulings in the glossary (kept honorifics; harmless rebuilt jokes about characters who look like minors; "Demon Lord" without
-sama); rebuilt wordplay that works; matters of taste. `\s01`-`\s04` are drawn icons. Lines are word-wrapped by the game.

## Report
### Issues
#### Critical (meaning reversed, wrong speaker, a rule explained wrongly)
#### Important (clear mistranslation, glossary inconsistency, a voice flattened, a joke dead)
#### Minor (style; deferred to one polish pass; at most 12)
Each on one line: `id - JP gist - problem - suggested EN` with the complete corrected English line, in ASCII, at most about 135
characters, ready to insert (keep quotes and icon codes).
### Assessment
Approved | Needs fixes - one sentence why.
