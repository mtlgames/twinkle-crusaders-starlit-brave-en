# Skill gotchas

- platform-psp.md: CRI CRILAYLA entries can have the 8-byte magic zeroed (size check: 16 + csize + 256 = length).
- platform-psp.md: TIM2 8-bit palettes with cluttype bit 0x80 clear are CSM1-swizzled (swap entries 8-15 and 16-23 of each 32); gim.py covers GIM only, so TIM2 games need their own reader.
- platform-psp.md: pyeboot.decrypt takes file paths (in, out), not bytes.
- platform-psp.md: an EBOOT can be non-relocatable (one LOAD segment, empty .rel sections): disasm.py --arch mips --base <vaddr - file offset> then works.
