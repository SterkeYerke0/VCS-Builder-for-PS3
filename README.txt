VCS Builder for PS3 - version 1.3
by SterkeYerke0 (https://github.com/SterkeYerke0)

Makes an improved PSP image of Grand Theft Auto: Vice City Stories for the PS3,
from your own copies of the game.
This program contains no game files: everything of the game comes from your own
images. Only some separate settings of the PS2 version are written down in it,
such as the colours of the trails, handling and draw distances.

YOU NEED
- A PSP image (.iso): American (ULUS10160), European (ULES00502) or German
  (ULES00503). The European and German versions are converted to the American
  one; all five languages stay.
- Optional: a PS2 image (.iso), American (SLUS-21590).
- An internet connection for the texture pack (first time only).
- 2 GB of free disk space, Windows 10 or 11 (64-bit).

HOW TO USE
1. Unpack the whole zip into a folder of its own.
2. Start "VCS Builder for PS3.exe". The program is not signed, so Windows may
   show a warning: choose More info > Run anyway.
3. Choose the PSP image, the PS2 image if you have it, and click Build.
4. Make a package from the new image with PSP2PS3 (PS3 minis):
   - tick "Sign EBOOT.BIN": this is required, because the program in the new
     image is not signed;
   - choose PSP Remaster;
   - use the MINIS2.TXT next to the image. Keep SDRAM_SIZE = 02800000: the game
     does not start without it.
   Signing makes the image about 10 MB larger. There is room for that.

WITH ONLY A PSP IMAGE (1.08 GB)
- PS2 trails, optional in the DISPLAY menu
- Sharp HUD, fonts, menus and weapon icons
- Controls for the DualShock 3, with a page that explains them
- Cutscene sound in sync: the original starts it about 0.1 second late
- The newest save is loaded at the start, also on the PS3
- PS2 handling, draw distances, weather and engine pitch
- Vehicle reflections as on PS2; stored cars no longer disappear
- Detailed vehicle models from 110 m instead of 50 m
- Faster on the PS3: less work for its processor and graphics chip

WITH A PS2 IMAGE ALSO (up to 1.76 GB)
- PS2 lighting, optional in the DISPLAY menu
- The PS2 world: extra ramps and objects, sharper textures, better car models
- The extra PS2 missions, rampages and vehicles to buy
- PS2 cutscene sound (+0.1 GB) and radio and music (+0.5 GB), not compressed
  again: the game reads the PS2 recordings directly

OTHER OR CHANGED IMAGES
You get a warning, not a refusal. Changes in your image are kept where possible.
What cannot be used is left out and the rest is still built. The Japanese PSP
version is too different: nothing can be applied to it.

SAVES
Saves of the American version work, with and without the PS2 parts, also when
you switch. Saves of the European and German versions are not found, because the
result is the American version.

IN THE GAME
Hold R1 + D-pad up in a vehicle to switch the graphics mode: normal, PSP-size
textures (only with the PS2 parts), fewer refreshes, without RSX savings, no
reflections on vehicles.

THANKS TO
SonofUgly, for the Vice City Stories Texture Pack:
https://github.com/SonofUgly/VCS-Texture-Pack
The pack is downloaded from that page and is not part of this program.

LICENCE
CC BY-NC-SA 4.0: use it, change it and share it, name VCS Builder for PS3, not
for money, and under the same conditions. See LICENSE.txt. Do not share the
images that you build: they contain the game.

SOURCE CODE
The program is in the app folder; everything it was made with is in the source
folder, see SOURCE.txt there. Licences of Python, NumPy, Pillow, certifi, Tcl/Tk,
OpenSSL and the Liberation Sans font are in the licenses folder.
Without Windows: Python 3 with numpy and pillow, then "python app/main.py".
