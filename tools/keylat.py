#!/usr/bin/env python3
"""Measure how long the game takes to visibly react to a key press.

Sends a key with xdotool, then grabs the screen repeatedly until the central
region differs from the pre-press frame. MangoHud's overlay (top-left) is
excluded from the comparison.

usage: tools/keylat.py [key] [timeout_s]
"""
import hashlib, os, subprocess, sys, time

KEY = sys.argv[1] if len(sys.argv) > 1 else "space"
TIMEOUT = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
ENV = dict(os.environ, DISPLAY=os.environ.get("DISPLAY", ":0"))
# Sample region: skip the top 140px (MangoHud overlay).
GEOM = os.environ.get("KEYLAT_GEOM", "1280x660+0+140")

def frame():
    raw = subprocess.run(["import", "-window", "root", "-crop", GEOM, "-depth", "8", "gray:-"],
                         env=ENV, capture_output=True, check=True).stdout
    return hashlib.sha1(raw).hexdigest()

def main():
    before = frame()
    t0 = time.monotonic()
    subprocess.run(["xdotool", "key", KEY], env=ENV, check=True)
    n = 0
    while time.monotonic() - t0 < TIMEOUT:
        n += 1
        if frame() != before:
            print(f"{KEY}: screen changed after {time.monotonic() - t0:.2f}s ({n} samples)")
            return 0
    print(f"{KEY}: no change within {TIMEOUT:.0f}s")
    return 1

if __name__ == "__main__":
    sys.exit(main())
