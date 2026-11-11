# Analysis

This covers the three problems the patcher fixes:

1. [Slow and unresponsive menus](#1-slow-and-unresponsive-menus)
2. [Bogus "0.0MB of system RAM" warning](#2-bogus-00mb-of-system-ram-warning)
3. [Resolution stuck at 640x480](#3-resolution-stuck-at-640x480)

Target: `nocturne.exe` from the USA release (v1.00.52), 1,948,160 bytes,
SHA1 `c07307239723bd6db62acecde9d92f0597190d89`. Image base `0x00400000`,
compiled with Watcom C/C++ (sections `AUTO`, `DGROUP`, `.bss`). All addresses
below are virtual addresses in that image.

# 1. Slow and unresponsive menus

## Symptom

"Press any key" screens (RAM warning, monitor calibration), Customize Keys
(opening, closing, rebinding), Start → volume select and the in-game pause
menu take seconds, sometimes tens of seconds, to respond. The rest of the
game is fine.

## Root cause: the game timer loses time when polled quickly

### The timer routine, `0x00558A30`

Init (`0x005587F0`) calls `QueryPerformanceFrequency`. If it succeeds, it stores
the frequency as a double at `0x02DE07E8` and the first counter sample at
`0x02DE07D8`. If it fails, it sets the flag at `0x02DE07F4` and uses
`timeGetTime`.

On each call, the timer routine:

1. copies the last sample (`0x02DE07D8`) to "previous" (`0x02DE07D0`) and
   calls `QueryPerformanceCounter(0x02DE07D8)`;
2. computes `(now - previous) / frequency * 65536.0 * 18.0` (constants at
   `0x00597F39` and `0x00597F41`);
3. rounds that with `0x00563A30`, a helper that sets the x87 rounding control
   to **truncate** (`RC=11`) before `frndint`;
4. adds the result to the accumulator at `0x02DE07F0` and returns it.

The units are 65536 × 18 ≈ 1.18 M per second, so the upper 16 bits tick about
18 times per second, like the PC timer the engine was written around. The
`timeGetTime` fallback uses the same scale (`ms * 0x49C`).

The fractional part of each increment is lost, because "previous" is
overwritten on every call. With a 1.19 MHz performance counter (Windows 9x on
1999 hardware), one counter tick was worth about 1 unit, so the loss was
small. Windows 10/11 and Wine/Proton report **10 MHz**, so one counter tick is
worth only about **0.118** units:

* a call less than about 0.85 µs after the previous one adds **0**;
* every call throws away up to one unit.

In a tight polling loop on a modern CPU, most calls land inside that window,
and the game clock nearly stops.

### Who busy-waits on it

`0x00403F50` is an input flush/settle routine. It clears the key-state tables
(600 bytes at `0x01C02598`) and the character ring buffer (`0x00558AE0`). Then
it spins:

```
t0 = timer();
while ((timer() >> 16) == (t0 >> 16))
    clear_char_buffer();          /* 0x00558AE0 */
```

That should take at most 1/18 s. It is called on menu transitions, after
"press any key" screens, on window activation, and so on. Its loop calls only
the timer and a trivial clear, so it is about as tight as a loop gets. That is
exactly when the timer stops advancing, and the wait stretches to seconds. How
long it lasts depends on CPU speed, scheduling and how long each
`QueryPerformanceCounter` call takes, which is why the delay is random.

Other menu waits use the same timer. For example, the splash wait in
`0x004C90E0` counts down `0xA0000` timer units, and the key-rebind loops in
`0x004D2D00` go through the same frame and flush path.

### Evidence

* `perf` sampling of the main thread during a stall shows it running inside
  `0x00558A30`–`0x00558AB0`, the rounding helper `0x00563A39`/`0x00563A41`,
  `NtQueryPerformanceCounter` and the vDSO clock. It is not in the
  graphics or input code.
* `WINEDEBUG=+message` shows each `WM_KEYDOWN`/`WM_CHAR` dispatched right
  away when the game polls. The delay comes between polls, not in message
  delivery.
* Replacing only the timer routine removes every delay (see below).

### Things ruled out along the way

* **winmm joystick polling.** The game calls `joyGetDevCapsA(0)` once at
  start-up (`0x00559E20`). When no joystick is found, it disables joystick
  polling (`0x00559EB0`) completely.
* **DirectInput.** Not used. Keyboard input comes from window messages
  (wndproc `0x00558D90`): `WM_KEYDOWN` → key-state table, `WM_CHAR` → a
  20-entry ring buffer read by `0x00558B00`.
* **The 2D DirectDraw path.** Each menu frame (`0x00553910`) locks the
  primary surface, copies the frame in and pumps messages (`0x005591C0`). It
  takes about 10 ms per frame under wined3d, which costs some frame rate but
  isn't the stall.

## The fix

`0x00558A30` is replaced in place (176 bytes available; the new routine
uses 130, and fix 3 puts a 24-byte helper at `0x00558AB4` in the spare tail)
by `src/timer_fix.S`, which computes

```
timer = low32( round( (QPC_now - QPC_origin) / QPF * 65536 * 18 ) )
```

`QPC_origin` is the first sample, kept in the old "previous" slot
`0x02DE07D0`. No time is lost between calls. The units, the start value
(about 0 on the first call), the 32-bit wrap (about every 60 minutes, as
before) and the `timeGetTime` fallback all match the original. The x87 control
word is set to 64-bit precision and round-to-nearest for the calculation, then
restored, because Direct3D may have left the FPU in 24-bit precision mode. The
routine keeps the original's register contract: result in `EAX`, `ECX`/`EDX`
may be clobbered, `EBX`/`ESI`/`EDI`/`EBP` are preserved, and the FPU stack is
left empty.

Only `0x005587F0` and `0x00558A30` touch the timer globals
(`0x02DE07D0`–`0x02DE07F4`), so nothing else depends on how the timer works
internally.

### Base relocations

The exe has a `.reloc` section. In the `0x00558000` block (file offset
`0x1D5294`, 174 entries), the 16 `HIGHLOW` entries in slots 67–82 covered the
old routine's absolute operands. The patch replaces them with 8 entries for
the absolute operands now in that slot (7 in the new routine, 1 in the fix 3
helper), compacts the block, and pads the end with
`IMAGE_REL_BASED_ABSOLUTE` (no-op) entries. The block size and all other
entries are unchanged. The exe isn't marked `DYNAMIC_BASE` and normally loads
at its preferred base, but the patch stays correct if it is ever relocated.

The first release of the patcher contained only this fix (patched SHA1
`76ec98ca43baa98bc4db42504d1c761f9cc6d419`). The current patcher recognises
that file and upgrades it from `nocturne.exe.bak`.

## Results

Measured with `tools/bench.py`, `tools/pausebench.py` and `tools/rebind.py`.
Times run from the key press to the visible screen change, and about 0.1–0.15 s
of that is screenshot polling overhead. Test environment: Fedora 45 VM with
Venus/virgl GPU passthrough, the Bottles flatpak, soda-11.0-10, D7VK 2.3,
`WINE_CPU_TOPOLOGY=1:0`, ntsync, MangoHud. No gamescope, which crashes inside
the VM's Vulkan driver.

| Action | Original | Patched |
|---|---|---|
| Boot "press any key" screens (5 per run) | 0.12 – 2.23 s (5 runs) | 0.12 – 0.17 s (3 runs) |
| Open Customize Keys | 0.52 – 3.00 s (3 runs) | 0.14 – 0.15 s (3 runs) |
| Close Customize Keys | 1.42 – 3.66 s (3 runs) | 0.08 s (3 runs) |
| Open pause menu (in game) | 0.28 – 1.63 s (3×) | 0.08 – 0.12 s (3×) |
| Close pause menu | 2.67 – 5.25 s (3×) | 0.16 – 0.17 s (3×) |
| Rebind a key | 0.06 – 6.03 s (5×) | 0.24 s (6×) |

With the original exe, MangoHud also logged a single 9.1 s frame when the
pause menu was opened during the Volume 1 intro. The in-engine cutscene,
gameplay and the 3D main menu run normally with the patch (75 FPS, normal
animation speed).

The delays in this VM are shorter than the 10–30 s reported on real hardware
under gamescope. The size of the stall depends on how fast the wait loop
spins, which is why it varies so much between machines and runs.

With all three fixes applied, the pause menu still opens and closes in
0.17 – 0.23 s (3×) and pause → Options takes 0.05 s.

# 2. Bogus "0.0MB of system RAM" warning

## Symptom

Every start shows a "Windows is reporting 0.0MB of system RAM. Nocturne
requires at least 64MB of system RAM." box, which must be dismissed with a key
press. On the same code path there is a matching "MB of free swap disk space"
warning.

## Root cause: signed comparisons of `GlobalMemoryStatus` values

Start-up (`0x005594B9`) calls `GlobalMemoryStatus` and stores
`dwTotalPhys` at `0x02DE20A8` and `dwAvailPageFile` at `0x02DE20AC`. `main`
(`0x004C85F0`) then checks them:

```
4C8794  cmp  dword [0x02DE20A8], 0x03C00000   ; 60 MB
4C879E  jge  skip_ram_warning                 ; 0F 8D, signed
...
4C8A11  cmp  dword [0x02DE20AC], 0x0C800000   ; 200 MB
4C8A1B  jge  skip_swap_warning                ; 0F 8D, signed
```

The message prints the value with `fild` (signed) × 2⁻²⁰ and `"%.1f"`.

`nocturne.exe` is not large-address-aware. On a machine with more than 4 GB,
Wine (in Windows 98 mode, at least) returns `dwTotalPhys = 0xFFFFFFFF` and
`dwAvailPageFile = 0x80000000` (measured with a small probe program in the
test bottle: 8 GB VM). Both are negative as signed 32-bit integers, so both
checks fail. −1 × 2⁻²⁰ prints as `0.0`, which gives "0.0MB". Any reported value of 2 GB or more fails the
same way, whatever the exact number.

The only other reader of these globals is a log line in `0x0049DA10`
(`"System RAM = %d"`), which is cosmetic.

## The fix

Both `jge` (`0F 8D`) become `jae` (`0F 83`), an unsigned comparison. Real
values below 60 MB / 200 MB still show the warnings. The file offsets are
`0xC7B9E` and `0xC7E1B`.

# 3. Resolution stuck at 640x480

## Symptom

A resolution picked in Options > Graphic Options snaps back to 640x480, and
editing `gamePIXX`/`gamePIXY` in `SYSTEM\nocturne.ini` has no effect: the game
still sets a 640x480 display mode.

## Root cause: the software renderer, which the first run forces on

The resolution is only honoured with **3D Hardware : On** (`useDirect3D=1`,
global `0x02DC9D60`). With it off, the software renderer is used, and the
engine caps that at 640x480:

* Graphic Options (`0x004D0080`) clamps any height above 480 to 640x480 every
  time the menu is drawn while `useDirect3D == 0`.
* The menu's resolution cycle above 640x480 also depends on the video memory
  the 3D driver reports (`0x00532CD0`): more than 12 MB for 800x600, more than
  24 MB for 1024x768 and 1280x1024. Without a loaded 3D driver it reports 0,
  and the cycle goes 640x480 → 320x240 → 512x384.

3D hardware ends up off on every install:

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
choice, and the game then runs at that mode with the Direct3D 6 renderer (tested
at 1024x768 in Volume 1).

### Mode must exist on the display

Separately, `CGame::setGameRes` (`0x0049D870`) falls back to 640x480 if setting
the chosen mode fails (`0x00552E00` tries the depth, then 24 bpp for 32). Wine
only offers modes that fit the current output, so in the 1280x800 test VM
1280x1024 failed (`SetDisplayMode: 1280x1024:32`, then `:24`, then
640x480). Pick a resolution no taller than your display. The game is 4:3
only; widescreen output is pillarboxed.

## The fix

The first-run block now turns 3D hardware on instead of off
(`src/first_run_3d.S`):

* Part 1 (20 bytes at `0x004C8D94`) keeps the 480 and 32 stores and replaces
  `mov [useDirect3D], esi` with a call to part 2.
* Part 2 (24 bytes at `0x00558AB4`, in the spare tail of the timer slot)
  does what the Graphic Options toggle does when 3D Hardware is switched on
  (`0x004D0AC1`): sets `useDirect3D = 1`, calls `0x005322B0` (unload any API
  DLL) and `0x00531780(0)` (load the configured DLL with the window handle
  saved at start-up). If the DLL cannot be loaded, `0x00531780` sets
  `useDirect3D` back to 0 itself, so the game falls back to software as
  before. It is wrapped in `pushad`/`popad`, since Watcom code may keep values
  in `ECX`/`EDX` across calls that its own convention preserves.

Relocations: the original `useDirect3D` operand at `0x004C8D9D` is gone, so
its entry in the `0x004C8000` block (file `0x1CD7F0`) becomes
`IMAGE_REL_BASED_ABSOLUTE`. Part 2's operand at `0x00558AB9` gets an entry in
the `0x00558000` block (see fix 1).

This only affects the first run. An existing install keeps its saved
`useDirect3D=0`; the patcher prints a note telling the player to turn on 3D
Hardware in Graphic Options. It does not edit `nocturne.ini` itself.

Tested with the installer's default `nocturne.ini` and the patched exe: no RAM
warning, first-run calibration, Graphic Options shows "3D Hardware : On" with
the GPU listed, the resolution cycles to 1024x768, and Volume 1 runs at
1024x768 (D7VK `SetDisplayMode: 1024x768:32`, back buffer 1024x768).

# Patched file

SHA1 `f7138b03ab4c1f7382c2138cd7d73b3b54a3dfbf` (all three fixes).
