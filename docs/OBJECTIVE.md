# Nocturne Slow Menu Fix

## Overview

This project is for developing a simple patch to fix the ["slow and unresponsive menus"](https://www.pcgamingwiki.com/wiki/Nocturne#Slow_and_unresponsive_menus) issue for [Nocturne](https://www.mobygames.com/game/990/nocturne/) when running on Linux under Proton/Wine via Bottles. While there is an ongoing effort to [decompile and port](https://github.com/NearlyTRex/NocturneDecomp) the game (which is the "correct" solution for addressing all the other problems), that is likely going to take longer and I just want a quick and dirty fix so I can play the game now.

## Description of "Slow and Unresponsive Menus" Issue

When Nocturne loads, there is a "System RAM and swap disk space warning" screen (this is a separate issue but appears to be, in practice, harmless based on both user reports and my personal experience testing). To move past this screen, any key must be pressed. However, it can take upwards of 10 to 30 seconds for the key press to register and the game to move on. Following the warning screen, there is a brightness/contrast monitor calibration guide that requires the user to press any key to continue through. Again it can take upwards of 10 to 30 seconds for the menu to respond and continue.

Once in the main menu, the navigation is fine for "Options >  Graphics options", "Options >  Sound options", and "Options >  Controls options". However, navigating to entering the "Customize Keys" menu under "Options >  Controls options" is slow to respond/load and within it, is slow to respond/load when changing keys.

Clicking "Start" on the main menu can also take a few seconds to load the Volume selection dialog.

I have not played far into the game (just about 5 minutes into Volume 1), but opening the pause menu is also slow/unresponsive (10 to 30 seconds) to load. Entering Options in the pause menu is also slow (10 to 30 seconds). Within Options, same behavior as the main menu's options, fine until "Customize Keys".
