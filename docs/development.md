# Development notes

Put the original ROM at `rom/animalbreeder3.gbc`, then run `python -X utf8 tools/build.py`. This writes the patched ROM to `build/`. `python -X utf8 tools/release.py 1.0-beta` builds, makes and verifies the `.bps`, and zips it with the README in `release/`.

`tools/emu.py` drives the gbemu-cli emulator for testing and is not needed to build. Unit numbers in `script/en*.txt` follow the order of the text in the ROM.

The text is in `script/`. Graphics are drawn by `tools/graphics.py`, `tools/lettering.py`, `tools/logo.py` (title logo, colour and monochrome) and `tools/printer.py`.

## Technical notes

- Select in town prints the screen on a Game Boy Printer. That module (bank ff) has its own tiles and maps. The Japanese errors 03 and 04 had blank explanations; the English ones are filled in.
- Name entry opens on Latin letters; kana are still available.
- Direct printing (`1D32`) writes into the tile a map cell shows, so those cells need tiles of their own: `RESERVE` in `tools/graphics.py`.
- Tiles must be 16-byte aligned. Save states from an older build crash; use battery saves.
- The ranking's default names are written when a new game starts; saves made with earlier builds keep the Japanese ones.

## Crashes seen only through test shortcuts

- Ball Catch, started with a pet that lacks the skill, crashes before its result table. The Japanese ROM does the same.
- Mashing A in the Voice and Ball Riding contests, started by a test hack, crashed the Japanese ROM as well.
