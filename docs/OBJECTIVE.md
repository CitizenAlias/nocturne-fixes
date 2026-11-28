# Nocturne Slow Menu Fix

## Overview

This project is for developing a simple patch to fix the ["slow and unresponsive menus"](https://www.pcgamingwiki.com/wiki/Nocturne#Slow_and_unresponsive_menus) issue for [Nocturne](https://www.mobygames.com/game/990/nocturne/) when running on Linux under Proton/Wine via Bottles. While there is an ongoing effort to [decompile and port](https://github.com/NearlyTRex/NocturneDecomp) the game (which is the "correct" solution for addressing all the other problems), that is likely going to take longer and I just want a quick and dirty fix so I can play the game now.

## Description of "Slow and Unresponsive Menus" Issue

When Nocturne loads, there is a "System RAM and swap disk space warning" screen (this is a separate issue but appears to be, in practice, harmless based on both user reports and my personal experience testing). To move past this screen, any key must be pressed. However, it can take upwards of 10 to 30 seconds for the key press to register and the game to move on. Following the warning screen, there is a brightness/contrast monitor calibration guide that requires the user to press any key to continue through. Again it can take upwards of 10 to 30 seconds for the menu to respond and continue.

Once in the main menu, the navigation is fine for "Options >  Graphics options", "Options >  Sound options", and "Options >  Controls options". However, navigating to entering the "Customize Keys" menu under "Options >  Controls options" is slow to respond/load and within it, is slow to respond/load when changing keys.

Clicking "Start" on the main menu can also take a few seconds to load the Volume selection dialog.

I have not played far into the game (just about 5 minutes into Volume 1), but opening the pause menu is also slow/unresponsive (10 to 30 seconds) to load. Entering Options in the pause menu is also slow (10 to 30 seconds). Within Options, same behavior as the main menu's options, fine until "Customize Keys".

## Scope

**Update (2026-11-11):** scope widened to general fixes for the game on modern
systems. Besides the menus, the patch now also fixes the bogus "0.0MB of
system RAM" warning (see `docs/ANALYSIS.md`). Resolution and frame rate
findings, which turned out to be settings rather than bugs, are in
`docs/NOTES.md`. The original scope notes follow.
The final deliverable should be a binary patch applied to the original `nocturne.exe`. The script/program should make a backup of the original executable called `nocturne.exe.bak` so the user can revert if they want.

This project's scope is limited to address JUST the "slow and unresponsive menus" as everything with the games seems to be running OK otherwise within [Bottles](https://usebottles.com/) (Bottle configuration below).

```yml
Arch: win32
CompatData: ''
Creation_Date: '2026-11-08 16:06:55.023596'
Custom_Path: false
D7VK: d7vk-v2.3
DLL_Overrides: {}
DXVK: dxvk-3.1.1
Environment: Custom
Environment_Variables:
    WINE_CPU_TOPOLOGY: '1:0'
External_Programs:
    b3471e2e-6a46-4dab-81e6-63f8617af19c:
        arguments: null
        arguments_enabled: true
        automatic_backup: null
        autostart: false
        d7vk: null
        discrete_gpu: null
        dxvk: null
        dxvk_nvapi: null
        eagle_scan:
            clean: true
            mtime: 941573502
            size: 1948160
        environment: null
        executable: nocturne.exe
        file_extensions: []
        folder: /var/home/user/.var/app/com.usebottles.bottles/data/bottles/bottles/Nocturne/drive_c/Program
            Files/Terminal Reality/Nocturne
        fsr: null
        gamemode: null
        gamescope: null
        hide_console: null
        icon: com.usebottles.bottles-program
        id: b3471e2e-6a46-4dab-81e6-63f8617af19c
        latencyflex: null
        name: Nocturne
        path: /var/home/user/.var/app/com.usebottles.bottles/data/bottles/bottles/Nocturne/drive_c/Program
            Files/Terminal Reality/Nocturne/nocturne.exe
        post_script: null
        post_script_args: null
        pre_script: null
        pre_script_args: null
        pulseaudio_latency: null
        removed: null
        sync: null
        virtual_desktop: null
        vkd3d: null
        winebridge: null
Inherited_Environment_Variables:
- DBUS_SESSION_BUS_ADDRESS
- DISPLAY
- HOME
- LANG
- LC_ALL
- LC_CTYPE
- LC_MESSAGES
- MANGOHUD_CONFIG
- PATH
- PULSE_SERVER
- TERM
- TZ
- USER
- WAYLAND_DISPLAY
- XAUTHORITY
- XDG_CONFIG_HOME
- XDG_RUNTIME_DIR
- XMODIFIERS
- XCURSOR_SIZE
Installed_Dependencies: []
Language: sys
LatencyFleX: latencyflex-v0.1.1
Limit_System_Environment: true
NVAPI: dxvk-nvapi-v0.9.2
Name: Nocturne
Notes: ''
Parameters:
    adaptive_launch: false
    custom_dpi: 96
    d7vk: true
    decorated: true
    discrete_gpu: true
    dpi_scaling: default
    dxvk: true
    dxvk_nvapi: false
    eagle_tracing: false
    fixme_logs: false
    frame_rate_limit: 0
    fsr: false
    fsr_sharpening_strength: 8
    fullscreen_capture: false
    gamemode: false
    gamescope: true
    gamescope_borderless: false
    gamescope_custom_options: ''
    gamescope_fps: 60.0
    gamescope_fps_no_focus: 60.0
    gamescope_fullscreen: true
    gamescope_game_height: 0.0
    gamescope_game_width: 0.0
    gamescope_scaling: false
    gamescope_window_height: 0.0
    gamescope_window_width: 0.0
    hdr: false
    hidraw_devices: []
    latencyflex: false
    lsfg_vk: false
    lsfg_vk_flow_scale: 1.0
    lsfg_vk_multiplier: 2
    lsfg_vk_performance_mode: false
    mangohud: true
    mangohud_display_on_game_start: true
    mouse_warp: true
    obsvkc: false
    pulseaudio_latency: false
    renderer: gl
    sandbox: false
    sync: ntsync
    take_focus: false
    use_be_runtime: true
    use_eac_runtime: true
    use_runtime: false
    use_steam_runtime: false
    versioning_automatic: false
    versioning_compression: false
    versioning_exclusion_patterns: false
    virtual_desktop: false
    virtual_desktop_res: 1280x720
    vkbasalt: false
    vkd3d: true
    vmtouch: false
    vmtouch_cache_cwd: false
    wayland: false
    winebridge: false
Path: Nocturne
Registry_Rules: []
Runner: soda-11.0-10
RunnerPath: ''
Sandbox:
    share_input: false
    share_net: false
    share_sound: false
    share_usb: false
State: 0
Uninstallers: {}
Update_Date: '2026-11-08 19:00:10.044315'
VKD3D: vkd3d-proton-3.1
Versioning: false
Versioning_Exclusion_Patterns: []
Windows: win98
Winebridge: false
WorkingDir: ''
data: {}
run_in_terminal: false
session_arguments: ''
```

In addition, the project is only targeting the USA release of Nocturne based on disc images with the following SHA1 hashes.

```
d949eb41bef179613b628dedc51b519dbb80d28d *Nocturne (USA) (En,Ja,Fr,De,Es,It) (Disc 1).bin
4b00d9738f2821d808b28431e38b459deea9a3e8 *Nocturne (USA) (En,Ja,Fr,De,Es,It) (Disc 1).cue
3b925abb14df4508539fffe7947d48073915d563 *Nocturne (USA) (En,Ja,Fr,De,Es,It) (Disc 2).bin
fb9b2027be9b571a5bb72937526e7f5311019495 *Nocturne (USA) (En,Ja,Fr,De,Es,It) (Disc 2).cue
```

The USA release's `nocturne.exe` is already version 1.00.52 (the latest) so no official patches are required.

## Organization

This project should be roughly organized as below, but can be adjusted as you see fit.

- `bottle/`: directory for installing a Bottle for testing (ignored by `.gitignore` to prevent distributing copyrighted materials)
- `docs/`: documentation on both the project's source code and tools as well as the game's behavior needed to achieve the fix
- `images/`: disc images in bin/cue format (again, ignored by `.gitignore` to prevent distributing copyrighted materials)
- `src/`: source code for the actual patch
- `tools/`: tools to help with development

## Environment

This project is setup in a dedicated Fedora 45 VM which you have free reign over.

## Committing

This project is yours otherwise. Create branches, commits, etc. as you see fit. You have an SSH key to push changes up to GitHub as well.

## Copyright Limits

We want to keep this as legal as possible, so no game files or large chunks of decompiled code in the repo. Disassembly notes, addresses and small byte patterns can go in `docs/` and on GitHub.

## References
- [Nocturne | PCGamingWiki](https://www.pcgamingwiki.com/wiki/Nocturne)
- [NearlyTRex/NocturneDecomp: Nocturne Engine Decompilation - Covering Nocturne and its sibling Blair Witch games](https://github.com/NearlyTRex/NocturneDecomp)
- [Installer nocturne-cd](https://lutris.net/games/install/31359/view)
