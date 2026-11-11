#!/usr/bin/env bash
# Drive Nocturne's menus with xdotool. Prints a monotonic timestamp before each step.
# usage: tools/nav.sh <route>
#   boot       : warning + 4 calibration screens -> main menu
#   ckeys      : main menu -> Options -> Control options -> Customize Keys
#   back       : Escape
export DISPLAY="${DISPLAY:-:0}"
step() { printf '%s %s\n' "$(date +%s.%N)" "$*"; xdotool key "$@"; }
case "$1" in
  boot)  for i in 1 2 3 4 5; do step space; sleep "${NAV_WAIT:-3}"; done ;;
  ckeys) step Down; sleep 0.6; step Return; sleep 1.5
         step Down; sleep 0.4; step Down; sleep 0.4; step Return; sleep 1.5
         step Down; sleep 0.4; step Return ;;
  back)  step Escape ;;
  *) echo "unknown route"; exit 1 ;;
esac
