#!/usr/bin/env python3
"""Time one key rebind in the Customize Keys editor.

Start on the "Press new key or button for ..." prompt; the script presses
<key> and measures the time until the key list (green highlight) is back.
usage: tools/rebind.py <label> <xdotool-key-name>
"""
import subprocess, time, sys
def green():
    raw=subprocess.run(["import","-window","root","-crop","400x700+430+60","-depth","8","rgb:-"],capture_output=True).stdout
    return sum(1 for i in range(0,len(raw)-2,9) if raw[i+1]>90 and raw[i]<40 and raw[i+2]<40)
t0=time.monotonic(); subprocess.run(["xdotool","key",sys.argv[2]])
while time.monotonic()-t0<90:
    if green()>200: print(sys.argv[1],"rebind_done",round(time.monotonic()-t0,2)); break
else: print(sys.argv[1],"rebind TIMEOUT")
