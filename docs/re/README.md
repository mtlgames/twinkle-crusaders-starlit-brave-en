# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [archives.md](archives.md) | CPK, zlib chunks, CRILAYLA, `.bbn` cipher, install data, EBOOT, movie | verified; install-data mapping is a guess |
| [text.md](text.md) | PJADV, scenario references, EBOOT, SFO, voice lists and JSON extraction | byte roundtrips and relocation verified, captions unconfirmed |
| [font.md](font.md) | bitmap font sheets, metrics and English limits | ABC extension and ASCII verified in game |
| [graphics.md](graphics.md) | textures that carry Japanese text | survey of every unique texture |
| [debug.md](debug.md) | scene warp, RAM addresses, save layout, string viewer | verified by `tools/debug/warp.py regen` |

No earlier English patch or public tool for this game or the PJADV container was found (web search, 2026-12-28).
