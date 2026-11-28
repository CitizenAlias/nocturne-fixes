# Nocturne fixes

A small binary patch for [Nocturne](https://www.mobygames.com/game/990/nocturne/)
(1999, Terminal Reality) that fixes problems the game has on modern systems:

* **Slow and unresponsive menus**
  ([PCGamingWiki](https://www.pcgamingwiki.com/wiki/Nocturne#Slow_and_unresponsive_menus)):
  "press any key" screens, Customize Keys and the pause menu taking seconds
  or tens of seconds to respond.
* **Bogus "Windows is reporting 0.0MB of system RAM" warning** (and the
  matching swap space warning) at every start.

It was developed for Linux (Wine/Proton via Bottles). The bugs are in the
game itself, so the fixes should help on modern Windows too, but they have
only been tested under Wine.

**Supported:** USA release, v1.00.52, `nocturne.exe` SHA1
`c07307239723bd6db62acecde9d92f0597190d89`. The patcher refuses to touch
anything else.

## Usage

Requires Python 3 (standard library only).

```
python3 src/patch_nocturne.py "/path/to/Terminal Reality/Nocturne"
```

For a default Bottles (flatpak) bottle named `Nocturne`:

```
python3 src/patch_nocturne.py \
  "$HOME/.var/app/com.usebottles.bottles/data/bottles/bottles/Nocturne/drive_c/Program Files/Terminal Reality/Nocturne"
```

The original is saved as `nocturne.exe.bak` next to the game. An exe patched
by an earlier version of the patcher is upgraded in place from that backup.
Other commands:

```
python3 src/patch_nocturne.py --check  <game dir>   # original / patched / older patch / unknown
python3 src/patch_nocturne.py --revert <game dir>   # restore nocturne.exe.bak
```

## What it does

* **Menus.** The game's timer adds up `QueryPerformanceCounter` deltas and
  rounds each one down. With the 10 MHz counter of modern systems, polling it
  in a tight loop adds almost nothing, so menu code that busy-waits for "one
  tick" (1/18 s) can spin for seconds. The patch replaces that 176-byte
  routine with one that computes the time from a fixed origin, using the same
  units. Typical menu response goes from 0.5–6 s (and much longer on some
  systems) to under 0.2 s.
* **RAM warning.** The RAM and swap checks compare the `GlobalMemoryStatus`
  results as signed numbers, so 2 GB or more reads as negative. Two jumps are
  made unsigned.

Details, addresses and measurements: [docs/ANALYSIS.md](docs/ANALYSIS.md).

## Repository layout

* `src/patch_nocturne.py` – the patcher
* `src/timer_fix.S` – source of the replacement timer routine
* `docs/ANALYSIS.md` – root causes, addresses, measurements
* `docs/NOTES.md` – other findings from testing that are settings, not bugs
* `docs/DEVELOPMENT.md` – how the test bottle and tools are set up
* `tools/` – development and measurement helpers

No game files are included. `bottle/` and `images/` are git-ignored.
