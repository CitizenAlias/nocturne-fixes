# Notes: resolution and frame rate

Findings from testing that are not bugs in the game, so the patch does not
change them. They are kept here because they are easy to mistake for bugs.
Addresses are virtual addresses in the USA v1.00.52 `nocturne.exe` (see
[ANALYSIS.md](ANALYSIS.md)).

1. [Resolution stuck at 640x480](#1-resolution-stuck-at-640x480)
2. [Frame rate capped at 60 FPS](#2-frame-rate-capped-at-60-fps)

# 1. Resolution stuck at 640x480

## Symptom

A resolution picked in Options > Graphic Options snaps back to 640x480, and
editing `gamePIXX`/`gamePIXY` in `SYSTEM\nocturne.ini` has no effect: the game
still sets a 640x480 display mode.

## Cause: 3D Hardware is off by default

**To use a higher resolution, turn on "3D Hardware" in Options > Graphic
Options, then pick the resolution.**

The resolution is only honoured with **3D Hardware : On** (`useDirect3D=1`,
global `0x02DC9D60`). With it off, the software renderer is used, and the
engine caps that at 640x480:

* Graphic Options (`0x004D0080`) clamps any height above 480 to 640x480 every
  time the menu is drawn while `useDirect3D == 0`.
* The menu's resolution cycle above 640x480 also depends on the video memory
  the 3D driver reports (`0x00532CD0`): more than 12 MB for 800x600, more than
  24 MB for 1024x768 and 1280x1024. Without a loaded 3D driver it reports 0,
  and the cycle goes 640x480 → 320x240 → 512x384.

3D hardware starts off on every install:

* The installer copies a default `SYSTEM\nocturne.ini` from `_USER1.CAB` with
  `useDirect3D=0` and `firstTimeFlag=1`.
* On the first run (`firstTimeFlag=1`), `main` resets the settings to 640x480,
  32 bpp, **useDirect3D=0**, clears the flag and shows monitor calibration:

  ```
  4C8D81  mov  eax, [0x005B9354]     ; settings struct (+0 X, +4 Y, +8 bpp)
  4C8D86  xor  esi, esi
  4C8D88  mov  dword [eax], 640
  4C8D8E  mov  [0x01CAE37C], esi     ; firstTimeFlag = 0
  4C8D94  mov  dword [eax+4], 480
  4C8D9B  mov  [0x02DC9D60], esi     ; useDirect3D = 0
  4C8DA1  mov  dword [eax+8], 32
  4C8DA8  call 0x004CFFA0            ; monitor calibration
  ```

* The 3D driver DLL is only loaded when `useDirect3D` is set, so Graphic
  Options also says "No 3D Hardware detected". That looks like a detection
  failure, but it is only the setting.

Turning 3D Hardware on in the menu works under Wine/D7VK. The menu loads
`tridx6.dll`, reports the GPU, offers 800x600/1024x768/1280x1024, saves the
choice, and the game then runs at that mode with the Direct3D 6 renderer
(tested at 1024x768 in Volume 1).

## The mode must exist on the display

Separately, `CGame::setGameRes` (`0x0049D870`) falls back to 640x480 if setting
the chosen mode fails (`0x00552E00` tries the depth, then 24 bpp for 32). Pick
a resolution no taller than your display. The game is 4:3 only; widescreen
output is pillarboxed.

Under Wine:

* **320x240 and 512x384 don't work.** Wine offers no display modes smaller
  than 640x480, so the game falls back to 640x480 (the INI keeps the chosen
  value).
* **Only modes that fit the current output are offered.** In the 1280x800
  test VM, 1280x1024 failed (`SetDisplayMode: 1280x1024:32`, then `:24`, then
  640x480).
* **Gamescope can hide the higher modes.** Run inside gamescope, the game may
  see only modes that fit gamescope's output, and resolutions above that fall
  back to 640x480. Turn gamescope off in the bottle, or give it an output at
  least as large as the mode you want. This, not the game, is why the
  resolution first looked stuck on the user's machine.

`tools/restest.sh` (set a resolution in the INI) and `tools/menures.sh` (pick
one in Graphic Options) start Volume 1 and report the display modes the game
actually set.

## The dropped first-run change

One version of the patcher (patched SHA1
`f7138b03ab4c1f7382c2138cd7d73b3b54a3dfbf`, commit `267bada`) changed the
first-run block above to turn 3D hardware on instead of off. It replaced
`mov [useDirect3D], esi` with a call to a 24-byte helper in the spare tail of
the timer slot (`0x00558AB4`) that did what the Graphic Options toggle does
(`0x004D0AC1`): set `useDirect3D = 1`, call `0x005322B0` (unload any API DLL)
and `0x00531780(0)` (load the configured DLL; on failure it resets
`useDirect3D` to 0 itself). It also dropped the relocation for `0x004C8D9D`
and added one for the helper's operand at `0x00558AB9`.

It worked (fresh installs came up with 3D Hardware on and could run at
1024x768), but it was removed: the 640x480 default is a setting the player can
change in the menu, not a bug, and the original report of a stuck
resolution came from gamescope hiding the modes. The source
(`src/first_run_3d.S`) is in that commit. The current patcher recognises an exe patched by that version and
rebuilds it from `nocturne.exe.bak`.

# 2. Frame rate capped at 60 FPS

Under D7VK (DXVK) the game runs at 60 FPS in-game even on high refresh rate
monitors. The game has no frame limiter of its own: it waits for vsync, but
it sets its fullscreen mode without asking for a refresh rate, so the mode
comes up at 60 Hz, and DXVK's built-in limiter then holds the game to that
rate. Its log shows `Detected frame rate (~73) higher than selected refresh
rate of ~60 Hz. Engaging frame rate limiter.` The menus run through Wine's
own renderer instead, so they aren't capped (MangoHud can show thousands of
FPS there).

To turn the limiter off, add this environment variable to the bottle
(vsync stays on, so the game runs at your monitor's refresh rate):

```
DXVK_CONFIG=d3d9.maxFrameRate=-1
```

To pick a cap yourself, use a positive value instead, such as
`d3d9.maxFrameRate=144`. Gamescope is not needed for a frame cap.
