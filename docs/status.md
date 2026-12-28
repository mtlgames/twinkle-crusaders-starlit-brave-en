# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Last build: unmodified copy of the ISO, boots to the title menu (2026-12-28).
- **Done:** phase 0 setup: tools, hooks, emulator, boot route (`tools/routes/boot.txt`), build/check/smoke commands.
- **Next:** phase 1. `work/iso/` holds the extracted disc (`python -X utf8 tools/iso9660.py x "rom/Twinkle Crusaders - Starlit Brave.iso" work/iso` recreates it).
  - Archives: `USRDIR/DISK2/{BATTLE,GAMEINIT,GRAPHIC,KCARD}.CPK`, sound in `DISK2/SOUND/*.CPK`, opening movie `DISK2/MOVIE/SB.PMF`.
  - `INSDIR/DATA1-6.DAT` (about 336 MB) is unexamined; from its folder it is probably the memory-stick install data. Check whether the game reads it instead of the CPKs, since edits may be needed in both.
  - `SYSDIR/BOOT.BIN` (1,700,516 bytes) may be a plain copy of the encrypted `EBOOT.BIN`: check before decrypting.
  - Japanese already seen: the system-data and autosave dialogs (firmware message dialog, text from the game), the title menu items (graphics or font unknown), and names in the opening movie, which carries Japanese name cards and voice credits.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
