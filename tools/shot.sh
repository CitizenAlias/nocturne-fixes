#!/usr/bin/env bash
# Capture the X display to a PNG (default: scratch/shot.png).
out="${1:-${SHOT_DIR:-/tmp}/shot.png}"
DISPLAY="${DISPLAY:-:0}" import -window root "$out" && echo "$out"
