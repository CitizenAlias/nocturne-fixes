#!/usr/bin/env bash
# usage: tools/ghidra/run.sh dec:<addr> | callers:<addr> | syms:<regex> ...   (GHIDRA_RW=" " to allow creating functions)
# Run Dump.java against the analysed project in bottle/ghidra; prints only script output.
P="$(cd "$(dirname "$0")/../.." && pwd)"
GH="${GHIDRA_HOME:-$HOME/opt/ghidra_12.2_PUBLIC}"
"$GH/support/analyzeHeadless" "$P/bottle/ghidra" nocturne -process nocturne.exe -noanalysis ${GHIDRA_RW:--readOnly} \
  -scriptPath "$P/tools/ghidra" -postScript Dump.java "$@" 2>&1 \
  | awk '/^INFO  Dump.java> /{on=1; sub(/^INFO  Dump.java> /,""); sub(/ \(GhidraScript\)  $/,""); print; next}
         /^(INFO|WARN|DEBUG)  /{on=0} /^ERROR/{print; next} on{sub(/ \(GhidraScript\)  $/,""); print}'
