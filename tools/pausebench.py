#!/usr/bin/env python3
"""Time the in-game pause menu (open/close x3) and pause -> Options.

Start from gameplay with no menu open. Assumes DISPLAY=:0 at 1280x800 and
Wine X11 Managed=N (see docs/DEVELOPMENT.md).
usage: tools/pausebench.py <label> [screenshot.png]
"""
import subprocess, time, os, sys, hashlib
label=sys.argv[1]
def grab(crop,fmt="rgb"):
    return subprocess.run(["import","-window","root","-crop",crop,"-depth","8",fmt+":-"],capture_output=True).stdout
def green(crop="120x24+590+336"):
    raw=grab(crop); return sum(1 for i in range(0,len(raw)-2,6) if raw[i+1]>90 and raw[i]<40 and raw[i+2]<40)
def wait(pred,to=60):
    t0=time.monotonic()
    while time.monotonic()-t0<to:
        if pred(): return round(time.monotonic()-t0,2)
    return None
key=lambda k: subprocess.run(["xdotool","key",k])
for t in range(3):
    key("Escape"); print(label,"pause_open",wait(lambda: green()>100),flush=True); time.sleep(1)
    key("Escape"); print(label,"pause_close",wait(lambda: green()<3),flush=True); time.sleep(1.5)
# pause -> Options: wait until the pause box content changes
key("Escape"); wait(lambda: green()>100); time.sleep(1)
key("Down"); time.sleep(0.8)
before=hashlib.sha1(grab("400x300+440+250","gray")).hexdigest()
key("Return"); print(label,"pause_options_open",wait(lambda: hashlib.sha1(grab("400x300+440+250","gray")).hexdigest()!=before),flush=True)
time.sleep(2)
if len(sys.argv) > 2: subprocess.run(["import","-window","root",sys.argv[2]])
