# Skill gotchas

- emulator-qa.md: PSP has no scene_states.py; a repo runner on psp.Run (load a base state, memory.write, shot, save state) is quick: 82 scenes in 4 min with 3 jobs.
- emulator-qa.md: PPSSPP memory.write of a script interpreter's position word (found by searching RAM for the next record's offset) warps to any scene with no EBOOT patch.
- platform-psp.md: a state loaded on a fresh memstick has no system data, so the game asks to create it on save; copy the base run's memstick with the state.

- platform-psp.md: CRI CRILAYLA entries can have the 8-byte magic zeroed (size check: 16 + csize + 256 = length).
- platform-psp.md: TIM2 8-bit palettes with cluttype bit 0x80 clear are CSM1-swizzled (swap entries 8-15 and 16-23 of each 32); gim.py covers GIM only, so TIM2 games need their own reader.
- platform-psp.md: pyeboot.decrypt takes file paths (in, out), not bytes.
- platform-psp.md: an EBOOT can be non-relocatable (one LOAD segment, empty .rel sections): disasm.py --arch mips --base <vaddr - file offset> then works.
- platform-psp.md: the skill's cpk.py rebuild assumes a leading TOC. When TocOffset > ContentOffset, pad the last file and relocate the trailing TOC, GTOC and ETOC together (BATTLE and KCARD here).
- pipeline.md §Extract: PJADV offsets can be odd and span chunks. Classify operands by opcode and argument index before moving text. Even a 100% pointer match for one record can be a coordinate or a menu index.
- pipeline.md §Marker: an executable's name table can form section keys with a suffix. Restore just that table in RAM and replay the same battle before translating names.
- platform-psp.md: the firmware dialog builder can insert trademark signs at hard-coded offsets after conversion. Check the final rendered message even when the source contains no trademark character.
- emulator-qa.md: for long PSP markers let the typewriter finish both before reading the viewer PC and after each step. A press while printing completes the old line instead of advancing.
- platform-psp.md: menu sprites can be named records in a packed archive (GraphicARC.bin here), not a table in the executable. Look for the texture's file name inside each unpacked entry; the cell integers sit at the end of the record.
- translation.md §Review: the pairs file lists no speaker, so a reviewer guesses who talks (3 wrong voice fixes here, caught by the story pass). Pairs should carry the speaker column.
- assets/batches.py: `check` passes a script with no English at all; only `lint` proves that every line is translated. Use lint for the phase 6 check.
- translation.md §Review: a line shared by several scenes appears once in the chapter file. Print the script's message order around it before accepting a sign-off or retort fix.
- graphics.md §Parallel redraws: a texture that pastes another group's result (title screens with the logo) must draw it on demand and never fall back to the original without an error; on a fresh clone the fallback ships Japanese.
- scripts/review_agent.py: a codex review can hang without an end. Give each call a timeout and list the reports with their times before writing verdicts: an old report looks like a fresh one.
- platform-psp.md: a menu item whose sprite cell was moved can vanish although record and texture are right: the button's box and its animation record hold copies of the cell. Search for the old numbers scaled (here x2 and x2.4), and dump the drawn vertices from RAM.
- emulator-qa.md §Debug tool: a fixed-press route to "the first message" stops earlier in the English build, because longer lines take longer to type out. End the route with a long wait and one more press.
- emulator-qa.md §Debug tool: a RAM word used as a screen's proof may count objects and drift. A few exact pixels of art that is the same in both languages are a safer proof.
- platform-psp.md: two RGB copies of a whole 114 s movie (1.3 GB each) kill a Python build without a message on a 16 GB machine; keep one.
