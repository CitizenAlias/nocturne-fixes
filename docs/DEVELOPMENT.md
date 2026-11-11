# Development setup and tools

Everything game-derived (disc images, extracted files, the Ghidra project,
the bottle) lives in the git-ignored `images/` and `bottle/` directories.

## Host packages (Fedora 45)

```
sudo dnf install wine-core wine-core.i686 mingw32-gcc mingw32-binutils \
    python3-pefile unshield p7zip-plugins java-25-openjdk-devel \
    xdotool ImageMagick perf xfwm4   # or any WM; see "Window management" below
flatpak install --user flathub com.usebottles.bottles \
    org.freedesktop.Platform.VulkanLayer.MangoHud//25.08 \
    org.freedesktop.Platform.VulkanLayer.gamescope//25.08
```

Ghidra 12.2 unpacked to `~/opt/ghidra_12.2_PUBLIC` (or set `GHIDRA_HOME`).
The gamescope and MangoHud layer branch must match the Bottles runtime
(`org.gnome.Platform//50` → freedesktop `25.08`).

## Getting the game files

```
tools/bin2iso.py "images/Nocturne (USA) (En,Ja,Fr,De,Es,It) (Disc 1).bin" bottle/iso/disc1.iso
tools/bin2iso.py "images/Nocturne (USA) (En,Ja,Fr,De,Es,It) (Disc 2).bin" bottle/iso/disc2.iso
7z x -obottle/disc1 bottle/iso/disc1.iso
unshield -d bottle/extract x bottle/disc1/DATA1.CAB   # nocturne.exe for static analysis
```

## The bottle

Components (downloaded from the URLs in the Bottles component catalog and
unpacked into `~/.var/app/com.usebottles.bottles/data/bottles/{runners,dxvk,vkd3d,d7vk}`):
soda-11.0-10, dxvk-3.1.1, vkd3d-proton-3.1, d7vk-v2.3.

```
B="flatpak run --command=bottles-cli com.usebottles.bottles"
$B new --bottle-name Nocturne --environment gaming --arch win32 --runner soda-11.0-10 \
       --d7vk d7vk-v2.3 --dxvk dxvk-3.1.1 --vkd3d vkd3d-proton-3.1
$B edit -b Nocturne --env-var WINE_CPU_TOPOLOGY=1:0
$B edit -b Nocturne --params mangohud:true
tools/bwine.sh wine winecfg -v win98
```

The game is installed by running `D:\SETUP.EXE` (Typical) with the ISO
loop-mounted at `bottle/cd` and mapped as Wine drive `D:` (`dosdevices/d:` →
mount point, `d::` → loop device, `HKLM\Software\Wine\Drives` `d:`=`cdrom`).
The installer asks for disc 2 partway through. Afterwards
`$B add -b Nocturne -n Nocturne -p ".../nocturne.exe"` and
`$B standalone -b Nocturne` (the latter is what `tools/brun.sh` sources).

### VM caveats

* **gamescope** aborts inside the Venus Vulkan driver (`libvulkan_virtio`)
  in this VM, so testing ran without it (`gamescope: false`).
* **Window management:** with any window manager tried here (openbox,
  xfwm4) or none, soda's winex11 sat waiting for a `_NET_WM_STATE`
  acknowledgement and never resized the game's top-level X window, leaving the
  640×480 child clipped to 1×1. Setting
  `HKCU\Software\Wine\X11 Driver` `Managed`=`N` fixes it. This only affects
  window management, not the rendering or input path.
* `ntsync` must be loaded (`/etc/modules-load.d/ntsync.conf`).

## Tools

| Tool | Purpose |
|---|---|
| `tools/bin2iso.py` | MODE1/2352 `.bin` → `.iso` |
| `tools/bwine.sh` | run `wine`/`wineserver`/`winedbg`/`reg` from the soda runner against the bottle, inside the Bottles flatpak |
| `tools/brun.sh` | launch the game with the exact Bottles environment (from the bottle's `standalone` script); `NOC_ENV='WINEDEBUG=+...'` adds variables |
| `tools/shot.sh` | screenshot the X display |
| `tools/nav.sh` | drive menus with xdotool (`boot`, `ckeys`, `back`) |
| `tools/keylat.py` | time from a key press to a visible change on a static screen |
| `tools/bench.py` | A/B benchmark: boot screens + Customize Keys open/close |
| `tools/pausebench.py` | in-game pause menu open/close and pause → Options |
| `tools/rebind.py` | time one key rebind in Customize Keys |
| `tools/restest.sh` | set a resolution in `nocturne.ini`, start Volume 1 and print the display modes D7VK was asked for and the back buffer size |
| `tools/menures.sh` | pick a resolution in Graphic Options like a player (N presses of Resolution), start Volume 1 and report the saved INI and the modes set |
| `tools/verify_patch.py` | check the patcher's embedded bytes against `src/*.S`, its relocations, and (given the original exe) the original bytes and final SHA1 |
| `tools/ghidra/import.sh` | one-time Ghidra import + auto-analysis into `bottle/ghidra` |
| `tools/ghidra/run.sh` | headless queries: `dec:<addr>`, `callers:<addr>`, `syms:<regex>` |

Profiling a stall: `sudo perf record -F 999 -p $(pgrep -x nocturne.exe) -- sleep 20`,
then `perf report -f --sort pid,comm,dso,sym`. Samples in game code show up
as `[JIT] tid N` at their virtual address.

## Building the patch

The patch code is in `src/timer_fix.S` (timer routine) and
`src/first_run_3d.S` (sections `.part1` and `.part2`). After editing either,
reassemble and update the hex in `src/patch_nocturne.py` (`TIMER_CODE`,
`FIRST_RUN_PART1`, `FIRST_RUN_PART2`, and `NEW_RELOC_VAS` if absolute operands
move), then run `tools/verify_patch.py` with the original exe. It checks the
embedded bytes against the sources, the relocations, the original bytes of
every byte patch, and prints the patched SHA1 to put in `PATCHED_SHA1`:

```
i686-w64-mingw32-as --32 -o /tmp/t.o src/timer_fix.S
i686-w64-mingw32-objcopy -O binary -j .text /tmp/t.o /tmp/t.bin && xxd -p /tmp/t.bin
i686-w64-mingw32-as --32 -o /tmp/f.o src/first_run_3d.S
i686-w64-mingw32-objcopy -O binary -j .part2 /tmp/f.o /tmp/f.bin && xxd -p /tmp/f.bin
tools/verify_patch.py bottle/extract/Program_Executable_Files/nocturne.exe
```

When `PATCHED_SHA1` changes, add the previous released hash to
`OLDER_PATCHED_SHA1` so existing installs get upgraded.

## Testing notes

* The installer's default `nocturne.ini` (with `firstTimeFlag=1`) is in
  `_USER1.CAB`: `unshield -d <dir> x bottle/disc1/_USER1.CAB`. Copying it to
  `SYSTEM\nocturne.ini` reproduces a fresh install. Without any
  `nocturne.ini` the game stops with "Please copy Nocturne to your hard
  drive".
* `NOC_ENV='D7VK_LOG_LEVEL=debug DXVK_LOG_PATH=none' tools/brun.sh` logs every
  `SetDisplayMode` call and the D3D back buffer size to stdout.
* Right after `tools/bwine.sh wineserver -k`, the next launch sometimes exits
  immediately (D7VK loads and unloads, no window). Launching again works.
