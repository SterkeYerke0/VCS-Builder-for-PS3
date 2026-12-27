# VCS Builder for PS3

Makes an improved PSP image of *Grand Theft Auto: Vice City Stories* for the PS3 (PS3 minis / PSP Remaster) from **your own copies** of the game.

**[Download the latest version](../../releases/latest)** (Windows 10 or 11, 64-bit)

> This program contains no game files. You need your own PSP image, and for all features also your own PS2 image. Do not ask for images here, and do not share the ones you build.

## What you get

**With only a PSP image**

- PS2 trails, optional in the DISPLAY menu
- Sharp HUD, fonts, menus and weapon icons
- Controls for the DualShock 3, with a page that explains them
- Cutscene sound in sync
- PS2 handling, draw distances, weather and engine pitch
- Vehicle reflections as on PS2
- Detailed vehicle models from 110 m instead of 50 m
- Faster on the PS3: less work for its processor and graphics chip

**With a PS2 image also**

- PS2 lighting, optional in the DISPLAY menu
- The PS2 world: extra ramps and objects, sharper textures, better car models
- The extra PS2 missions, rampages and vehicles to buy
- PS2 cutscene sound, radio and music

## You need

| | |
|---|---|
| PSP image (.iso) | American ULUS10160, European ULES00502 or German ULES00503 |
| PS2 image (.iso), optional | American SLUS-21590 |
| Disk space | 2 GB free |
| Internet | the first time, for the texture pack |
| PS3 | with HEN or custom firmware, and PSP2PS3 to make the package |

## How to use

1. Download the zip under [Releases](../../releases/latest) and unpack it into a folder of its own.
2. Start `VCS Builder for PS3.exe`. It is not signed, so Windows may show a warning: **More info > Run anyway**.
3. Choose the PSP image, the PS2 image if you have it, and click **Build**.
4. Make a package from the new image with PSP2PS3 (PS3 minis):
   - tick **Sign EBOOT.BIN** (required);
   - choose **PSP Remaster**;
   - use the `MINIS2.TXT` next to the image. The game does not start without `SDRAM_SIZE = 02800000`.

More about saves, other versions of the game and the graphics modes is in [README.txt](README.txt).

## Source code

The program itself is in [`app`](app); everything it was made with is in [`source`](source). Start with [SOURCE.txt](source/SOURCE.txt). Without Windows: Python 3 with numpy and pillow, then `python app/main.py`.

## Thanks to

[SonofUgly](https://github.com/SonofUgly/VCS-Texture-Pack) for the Vice City Stories Texture Pack. It is downloaded from that page and is not part of this program.

## Licence

[CC BY-NC-SA 4.0](LICENSE.txt): use it, change it and share it, name VCS Builder for PS3, not for money, and under the same conditions.

Unofficial fan project. Grand Theft Auto: Vice City Stories belongs to Rockstar Games and Take-Two Interactive; they and Sony have nothing to do with this.
