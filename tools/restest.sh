#!/usr/bin/env bash
# Start a game at a given resolution and report the display modes it sets.
# Writes gamePIXX/gamePIXY (and useDirect3D, default 1) into SYSTEM/nocturne.ini,
# launches the exe with D7VK debug logging, goes through the boot screens,
# starts Volume 1 and prints the SetDisplayMode calls and D3D back buffer size.
# usage: tools/restest.sh <exe-name> <width> <height> [useDirect3D] [logfile]
# Needs DISPLAY=:0, xdotool and the bottle from docs/DEVELOPMENT.md.
set -u
EXE=$1 W=$2 H=$3 D3D=${4:-1}
LOG=${5:-${TMPDIR:-/tmp}/restest-$EXE-${W}x$H.log}
HERE="$(cd "$(dirname "$0")" && pwd)"
G="$HOME/.var/app/com.usebottles.bottles/data/bottles/bottles/Nocturne/drive_c/Program Files/Terminal Reality/Nocturne"
INI="$G/SYSTEM/nocturne.ini"
export DISPLAY="${DISPLAY:-:0}"

"$HERE/bwine.sh" wineserver -k 2>/dev/null
timeout 30 bash -c 'while pgrep -f wineserver >/dev/null; do sleep 1; done'
sed -i "s/^gamePIXX=.*/gamePIXX=$W/; s/^gamePIXY=.*/gamePIXY=$H/; s/^useDirect3D=.*/useDirect3D=$D3D/; s/^firstTimeFlag=.*/firstTimeFlag=0/" "$INI"

# Right after wineserver -k the first launch sometimes exits at once; retry.
for try in 1 2 3; do
  NOC_ENV='D7VK_LOG_LEVEL=debug DXVK_LOG_PATH=none' "$HERE/brun.sh" "$EXE" >"$LOG" 2>&1 &
  timeout 60 bash -c "until grep -q 'SetDisplayMode\|UNLOADING' '$LOG'; do sleep 1; done"
  pgrep -f "$EXE" >/dev/null && grep -q SetDisplayMode "$LOG" && break
  timeout 30 bash -c 'while pgrep -f wineserver >/dev/null; do sleep 1; done'; sleep 2
done
sleep 8
# RAM warning (original exe only) + 4 calibration screens; extra presses are
# harmless on the main menu.
for i in 1 2 3 4 5 6; do xdotool key space; sleep 2.5; done
xdotool key Return; sleep 4      # Start -> volume select
xdotool key Return; sleep 45     # Volume 1
echo "== $EXE ini ${W}x$H useDirect3D=$D3D"
grep -E 'SetDisplayMode: [0-9]|Back buffer size' "$LOG" | sed 's/^/   /'
grep -E '^(gamePIXX|gamePIXY|useDirect3D)=' "$INI" | tr '\n' ' '; echo
