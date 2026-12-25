# Animal Breeder 3 - English translation

Unofficial English fan translation of *Animal Breeder 3* (J-Wing, 1999) for Game Boy Color. The story, menus, animal names and graphics are all in English. The current version is **v1.0-beta2**.

<img src="preview/title.png" alt="Title screen" width="480">

## How to patch

You need your own clean copy of the Japanese game. No ROM is included.

1. Download the zip from [Releases](https://github.com/Ashnard/animal-breeder-3-english/releases) and unzip it to get `Animal_Breeder_3_EN_v1.0-beta2.bps`.
2. Open [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) in your browser, or use [Flips](https://github.com/Alcaro/Flips) on your computer.
3. Choose your Japanese ROM as the original file and the `.bps` as the patch.
4. Apply the patch and save the new `.gbc` file.
5. Open the new file in a Game Boy Color emulator and start a new game. Don't load a save state made with the Japanese game or an older patch; it can crash.

If the patcher reports a wrong checksum, your ROM isn't the clean Japanese version. Compare it with these values:

| | Japanese original | Patched v1.0-beta2 |
|---|---|---|
| Size | 4,194,304 bytes | 4,194,304 bytes |
| CRC32 | `C62A4C30` | `B09BDBFA` |
| MD5 | `3f0f1cc327ff1be267b226b85b7a11c6` | `abeb2aec63d066686382f2e041546781` |
| SHA-1 | `f5e6e770a681bb6eba255e2584f9ed343e5d9f98` | `afe0807c606908e68ccecf90049298f5c7b24732` |

## Screenshots

| | | |
|:---:|:---:|:---:|
| ![Feeding a pet at home](preview/home.png) | ![Playing janken](preview/janken.png) | ![Town](preview/town.png) |
| ![Grooming at the pet shop](preview/vet.png) | ![Ball riding practice](preview/stage.png) | ![Talking to a resident](preview/talk.png) |

## Status

Everything is translated. Testing was done in an emulator, partly with shortcuts to reach later scenes. If you find odd or cut-off text, please [open an issue](https://github.com/Ashnard/animal-breeder-3-english/issues).

| Part of the game | Translated | Tested |
|---|:---:|---|
| Title, intro and name entry | ✅ | ✅ |
| Home, pet care and activities | ✅ | ✅ |
| Town, shops and conversations | ✅ | ✅ |
| Breeding, proposal and wedding | ✅ | ✅ |
| Endings and credits | ✅ | ✅ |
| Contests | ✅ | 11 of 12; Ball Catch results not seen |
| Zoo | ✅ | Prompts for pets left in care not seen |
| Link cable and trading | ✅ | Menus only, not between two consoles |
| Game Boy Printer | ✅ | Messages only, not on a real printer |
| Monochrome Game Boy mode | ✅ | Main scenes |
| Real hardware | - | Not tested |

## Credits

- **English translation project:** [Ashnard](https://github.com/Ashnard)
- **Original game:** J-Wing, 1999. All rights belong to their holders. This fan project is not affiliated with or endorsed by them.
- **AI disclaimer:** the translation, redrawn graphics, tools and testing were made with AI assistance.

To build the patch yourself, see the [development notes](docs/development.md).
