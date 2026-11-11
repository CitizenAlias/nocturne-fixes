#!/usr/bin/env bash
# Run a command with the Bottles soda runner against the Nocturne bottle,
# inside the Bottles flatpak sandbox (same runtime the real game uses).
# usage: tools/bwine.sh wine <args...>   |  tools/bwine.sh wineserver -k
BD="$HOME/.var/app/com.usebottles.bottles/data/bottles"
RUNNER="${RUNNER:-soda-11.0-10}"
exec flatpak run --command=env com.usebottles.bottles \
    WINEPREFIX="$BD/bottles/Nocturne" WINEDEBUG="${WINEDEBUG:--all}" \
    WINE_CPU_TOPOLOGY="${WINE_CPU_TOPOLOGY:-1:0}" \
    PATH="$BD/runners/$RUNNER/bin:/usr/bin:/bin" "$@"
