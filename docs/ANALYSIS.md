# Analysis

This covers the two problems the patcher fixes:

1. [Slow and unresponsive menus](#1-slow-and-unresponsive-menus)
2. [Bogus "0.0MB of system RAM" warning](#2-bogus-00mb-of-system-ram-warning)

Resolution and frame rate findings, which are settings rather than bugs, are
in [NOTES.md](NOTES.md).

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
uses 130, the rest is NOP padding)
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
old routine's absolute operands. The patch replaces them with 7 entries for
the absolute operands in the new routine, compacts the block, and pads the end with
`IMAGE_REL_BASED_ABSOLUTE` (no-op) entries. The block size and all other
entries are unchanged. The exe isn't marked `DYNAMIC_BASE` and normally loads
at its preferred base, but the patch stays correct if it is ever relocated.

Earlier versions of the patcher produced other files: the first release had
only this fix (patched SHA1 `76ec98ca43baa98bc4db42504d1c761f9cc6d419`), and
a later one also changed the first-run defaults to turn 3D hardware on
(`f7138b03ab4c1f7382c2138cd7d73b3b54a3dfbf`, see
[NOTES.md](NOTES.md#the-dropped-first-run-change)). The current patcher
recognises both and rebuilds from `nocturne.exe.bak`.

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

With the other fixes also applied, the pause menu still opens and closes in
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

# Patched file

SHA1 `92a130cc3fbd206fc4ef17e13e92addc4b20c04b` (both fixes).
