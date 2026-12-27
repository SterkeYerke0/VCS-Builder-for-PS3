# VCS Builder for PS3

After being disappointed in the official PS2 Classics release of *Grand Theft Auto: Vice City Stories* for years, it was time to see if we could do any better. The PS2 Classics version suffers from poor performance. Besides, it's always been stuck on SD, as this is the only resolution the PS3's emulator supports. SD won't do on a modern flat-panel display though!

Therefore, I decided to look into the PSP version of Vice City Stories instead. This would allow for a higher internal render resolution by presenting it to the PS3 as a PSP Remaster. Besides, the PS3's PSP emulator might be more efficient than the PS2 emulator. However, for years the PSP game never gave more than a black screen on PS3. 

This turned out to be easy enough to solve. After making a few optimizations, this tool makes an improved PSP image of *Grand Theft Auto: Vice City Stories* for the PS3 (PS3 minis / PSP Remaster) from **your own copies** of the game.

**[Download the latest version](../../releases/latest)** (Windows 10 or 11, 64-bit)

> This program contains no game files. You need your own PSP image, and for all features also your own PS2 image. Do not ask for images here, and do not share the ones you build.

## What you get

**With only a PSP image**

- A fully blown 1080p presentation at a mostly solid 30 fps
- Controls for the DualShock 3, including camera control on the right analog stick
- PS2 trails, optional in the DISPLAY menu
- Sharp HUD, fonts, menus and weapon icons
- PS2 handling, draw distances, weather and engine pitch
- Vehicle reflections as on PS2
- Detailed vehicle models from 110 m instead of 50 m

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
4. Make a package from the new image with PSP2PS3 from Aldo's [PS3Toolset](https://consolemods.org/wiki/PS3:Aldos_Tools):
   - tick **Sign EBOOT.BIN** (required);
   - choose **PSP Remaster**;
   - use the `MINIS2.TXT` next to the image. The game does not start without `SDRAM_SIZE = 02800000`.
5. Install the .pkg on your PS3.
6. Make sure to set PSP Remasters to fullscreen in your PS3's system settings.
7. Enjoy!

More about saves, other versions of the game and the graphics modes is in [README.txt](README.txt).

## Limitations

- Because we're using the PS3's PSP emulator, the control scheme of the PS2 version is not entirely available. Luckily the PS3 supports use of the right analog stick on PSP games, but L2, R2, L3 and R3 are not available.
- I'd love to add anti-aliasing and anisotropic filtering, but I haven't found a way of implementing this yet. 
- 60 fps isn't on the cards. While I'm sure the PS3 would be capable of this with the original source code, we're still emulating PSP code. While the PS3's PSP emulator is fairly efficient, there's not enough overhead to enable 60 fps. None of the static recompilations I tried are efficient enough for this either.
- It's probably very easy to make a fork of this for Liberty City Stories. Be my guest! However, as LCS has been decompiled for years, I'd imagine that's probably a better way of making a PS3 version for that game. 

## Source code

The program itself is in [`app`](app); everything it was made with is in [`source`](source). Start with [SOURCE.txt](source/SOURCE.txt). Without Windows: Python 3 with numpy and pillow, then `python app/main.py`.

## Thanks to

[SonofUgly](https://github.com/SonofUgly/VCS-Texture-Pack) for the Vice City Stories Texture Pack. It is downloaded from that page and is not part of this program.

## Licence

[CC BY-NC-SA 4.0](LICENSE.txt): use it, change it and share it, credit "VCS Builder for PS3 by SterkeYerke0", not for money, and under the same conditions.

Unofficial fan project. Grand Theft Auto: Vice City Stories belongs to Rockstar Games and Take-Two Interactive; they and Sony have nothing to do with this.
