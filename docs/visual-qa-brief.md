# Visual-QA reviewer brief - Twinkle Crusaders: Starlit Brave!! (PSP)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only: no edits, no git,
no subagents. When a sheet comes as a pair, the left half is the English build and the right half the Japanese original.

## Judge

Three kinds of sheets, told by the id:
- `story_*`: up to six text windows each, in script order, one below the other. Top line of a window: the speaker.
- `screens_*`: up to two full screens each (menus, battles, title cards, staff roll).
- `tex_*`: up to two redrawn textures each, drawn by the game on a sky background, larger ones cut into screenfuls. A
  texture is a sheet of parts: parts of different labels may lie close together, because the game cuts them out one by one.

An `issue` is any of:
- Japanese still visible (kana or kanji), in text or drawn in the art;
- text overflowing its window, clipped by a frame, covered by the panda at the lower right, or running off screen;
- text off-centre where the original centres it: a button, a label, a bubble, a plate;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters, leftovers of Japanese strokes beside
  or behind the English;
- broken line breaks: a word split over two lines, a line that ends in the middle of a word;
- a window that shows no text, or a text that stops in the middle of a sentence with room left;
- an empty box, button or plate where the original has a label;
- two labels joined or overlapping; a cursor or icon covering a letter, unless it does so in the original too;
- wrong English: a typo, a missing word, a sentence that makes no sense;
- a name that differs from the glossary below.

Say which tile (row and column), which text, and what is wrong. A defect that repeats is an `issue` on every sheet it
shows on. "Minor" or "systematic" is never a reason for `ok`.

Standing non-bugs, `ok`:
- lines are broken by hand and may end well before the right edge;
- single quotes are the story font's one curled apostrophe, the same before and after a word (’Tutorial’, ’Synn Sakura’):
  small, high and without a dot. It is not a question mark;
- in `screens_*`: a line still being typed out letter by letter (its last letters faint, no panda yet). But a place or
  time name in the top left corner that is cut on either side while its purple shadow is whole ("yusei Academy", "Early
  Morn") is an `issue`;
- the wording of `story_*` lines against the Japanese (who interrupts whom, timing in a rule): the story review settled it;
- a plain sky, white or black background behind a story window: the tour jumps into the scene and skips its art;
- an animated screen caught mid-fade, mid-flash or mid-motion, or a battle that runs differently from the original's;
- the sheet of the original showing another moment, or a blank tile there;
- in `tex_*`: labels cut at the edge of a tile when the next tile goes on with them; the same label repeated as a white,
  blurred or outline copy (the game draws it as a glow or shadow under the letters); spare room beside a label;
- in `tex_*`: black letters on the viewer's dark background (the control lists): the game puts them on a light panel, see
  `screens_pause_controls_*` and `screens_vs_controls_*`;
- "TWINKLE CRUSADERS" small above the logo beside the big "Twinkle Crusaders": both are in the art;
- "Shut up, shut up, shut uuuuup!": the Japanese drags out the last word in those lines (うるさーーい);
- Sally's "satis-fraction": she garbles the word in Japanese too (ミョーリ);
- signs in the background art too small to read, when the original's are too;
- the option "Battle Speed: Slow ... High", and labels that overlap on the KuruKuru Card: the original's own;
- element names, "RUSH!!", "CHAIN!", "UNISON!" and the like: English in the original too;
- in battle: "BARRIER BREAK" running off the right edge, the TIME counter over the element wheel while the wheel slides
  in, big words such as "RUSH!!" and "DAMAGE!" over a skill name: the original's own art and layout;
- the entry keyboard with kana keys: the emulator's own, not the game's (it scrolls a long greeting);
- the skill buttons in battle say "Demon Mail Order": no room there for "Heart-Pounding Demon Mail Order";
- blurred white, grey or blue copies of text (credits, name labels, attack levels): the glow under the sharp copy;
- "Asukai Shrine Grounds" crossing the plaque of the shrine gate: place labels cross the background in the original too;
- narrow lettering on the small name and skill labels, and element names on the miniature battle screens of the tutorial:
  the original is as small; report them only if you can't read them on the tile at full size;
- in `screens_flow_*`: the place and time labels at the top left start as plain white letters or half a word and get their
  colour a moment later (a wipe); a message left over from the tour's start ("Mm... Mmmh... Mumble", in the original
  sometimes another one) while the next scene opens behind it;
- on the miniature battle screens: red callouts ("Element", "Symbol", ...) lie over the dimmed screen and cover parts of
  its names, in the original at the same places;
- on the miniature battle screens: the tiny titles above the names ("SWORD MASTER", "ELEMENTAL MUSE") are the original's
  own pixels, and the skill list on "Choosing an Extra Attack" is as small as the original's;
- the menu item "KuruKuru Cards" (the glossary's "KuruKuru Card" is one card);
- a white cloud behind the white letters of the staff roll;
- anything identical in the original.
