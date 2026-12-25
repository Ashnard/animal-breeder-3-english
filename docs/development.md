# Development notes

You need Python 3.10 or newer and Pillow (`pip install pillow`).

Put the original ROM at `rom/animalbreeder3.gbc`, then run `python -X utf8 tools/build.py`. This writes the patched ROM to `build/`. `python -X utf8 tools/release.py 1.0-beta2` builds, makes and verifies the `.bps`, and zips it with the README in `release/`.

`tools/emu.py` drives the gbemu-cli emulator for testing and is not needed to build. Unit numbers in `script/en*.txt` follow the order of the text in the ROM; `python -X utf8 tools/units.py > script/jp.txt` lists them with the Japanese, which is not included here.

The text is in `script/`. Graphics are drawn by `tools/graphics.py`, `tools/lettering.py`, `tools/logo.py` (title logo, colour and monochrome) and `tools/printer.py`.

## Technical notes

- Select in town prints the screen on a Game Boy Printer. That module (bank ff) has its own tiles and maps. The Japanese errors 03 and 04 had blank explanations; the English ones are filled in.
- Name entry opens on Latin letters; kana are still available.
- Direct printing (`1D32`) writes into the tile a map cell shows, so those cells need tiles of their own: `RESERVE` in `tools/graphics.py`.
- The Japanese game gives some animals different names in two tables. Where they are different animals, the English uses the one that fits the description: Merychippus (also Miohippus), Panthera (also Metailurus), Vieraella (also Goliath Frog) and Palaeobatrachus (also Tiger Frog).
- The home screen labels the first two faces "Fit" and "Joy" for lack of room, so the tutorial and messages use the same words.
- Tiles must be 16-byte aligned. Save states from an older build crash; use battery saves.
- The ranking's default names are written when a new game starts; saves made with earlier builds keep the Japanese ones.

## Crashes seen only through test shortcuts

- Ball Catch, started with a pet that lacks the skill, crashes before its result table. The Japanese ROM does the same.
- Pressing A rapidly in the Voice, Ball Riding, Racing and Flying contests, started by a test hack, crashes both the English and the Japanese ROM.
