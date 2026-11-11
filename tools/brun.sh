#!/usr/bin/env bash
# Launch Nocturne with the exact environment of a Bottles launch (from the
# bottle's generated `standalone` script), inside the Bottles flatpak.
# Extra env can be passed via NOC_ENV, e.g. NOC_ENV='WINEDEBUG=+ddraw'.
# usage: tools/brun.sh [exe-name]   (default nocturne.exe)
BD="$HOME/.var/app/com.usebottles.bottles/data/bottles/bottles/Nocturne"
GAME="$BD/drive_c/Program Files/Terminal Reality/Nocturne"
EXE="${1:-nocturne.exe}"
WINEBIN="$HOME/.var/app/com.usebottles.bottles/data/bottles/runners/${RUNNER:-soda-11.0-10}/bin/wine"
exec flatpak run --command=bash com.usebottles.bottles -c '
  source <(sed "\$d" "$0/standalone")
  for kv in $NOC_ENV; do export "$kv"; done
  cd "$1" && exec ${NOC_WRAP-mangohud} "$3" "$2"
' "$BD" "$GAME" "$EXE" "$WINEBIN"
