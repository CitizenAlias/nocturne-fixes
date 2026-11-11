#!/usr/bin/env bash
# Pick a resolution the way a player does: Options > Graphic Options, press
# Return on "Resolution" N times, back out to the main menu, start Volume 1,
# and report what was saved and which display modes were set.
# Starts from 640x480 with useDirect3D=1 in SYSTEM/nocturne.ini.
# usage: tools/menures.sh <exe-name> <presses> [outdir]
#   presses from 640x480 with 3D on: 1 = 800x600, 2 = 1024x768, 3 = 1280x1024
set -u
EXE=$1 N=$2 OUT=${3:-${TMPDIR:-/tmp}}
HERE="$(cd "$(dirname "$0")" && pwd)"
G="$HOME/.var/app/com.usebottles.bottles/data/bottles/bottles/Nocturne/drive_c/Program Files/Terminal Reality/Nocturne"
INI="$G/SYSTEM/nocturne.ini"
LOG="$OUT/menures-$EXE-$N.log"
export DISPLAY="${DISPLAY:-:0}"
ini() { grep -E '^(gamePIXX|gamePIXY|useDirect3D)=' "$INI" | tr '\n' ' '; echo; }
shot() { "$HERE/shot.sh" "$OUT/menures-$EXE-$N-$1.png" >/dev/null; }

"$HERE/bwine.sh" wineserver -k 2>/dev/null
timeout 30 bash -c 'while pgrep -f wineserver >/dev/null; do sleep 1; done'
sed -i "s/^gamePIXX=.*/gamePIXX=640/; s/^gamePIXY=.*/gamePIXY=480/; s/^useDirect3D=.*/useDirect3D=1/; s/^firstTimeFlag=.*/firstTimeFlag=0/" "$INI"
for try in 1 2 3; do
  NOC_ENV='D7VK_LOG_LEVEL=debug DXVK_LOG_PATH=none' "$HERE/brun.sh" "$EXE" >"$LOG" 2>&1 &
  timeout 60 bash -c "until grep -q 'SetDisplayMode\|UNLOADING' '$LOG'; do sleep 1; done"
  pgrep -f "$EXE" >/dev/null && grep -q SetDisplayMode "$LOG" && break
  timeout 30 bash -c 'while pgrep -f wineserver >/dev/null; do sleep 1; done'; sleep 2
done
sleep 8
for i in 1 2 3 4 5 6; do xdotool key space; sleep 2.5; done
xdotool key Down; sleep 1; xdotool key Return; sleep 2      # Options
xdotool key Return; sleep 3                                 # Graphic Options
for i in $(seq "$N"); do xdotool key Return; sleep 2; done  # cycle Resolution
shot menu
xdotool key Escape; sleep 2
echo "== $EXE, $N presses"
echo "   after leaving Graphic Options: $(ini)"
xdotool key Escape; sleep 2
echo "   after leaving Options:         $(ini)"
xdotool key Up; sleep 1; shot main
xdotool key Return; sleep 4; xdotool key Return; sleep 45
shot game
echo "   in game:                       $(ini)"
grep -E 'SetDisplayMode: [0-9]|Back buffer size' "$LOG" | sed 's/^/   /'
