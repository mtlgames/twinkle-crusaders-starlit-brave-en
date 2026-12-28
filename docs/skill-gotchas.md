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
