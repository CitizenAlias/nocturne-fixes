#!/usr/bin/env bash
# One-time: import and auto-analyse nocturne.exe into the Ghidra project bottle/ghidra
# (bottle/ is git-ignored). Afterwards use tools/ghidra/run.sh.
# usage: tools/ghidra/import.sh [path/to/nocturne.exe]
P="$(cd "$(dirname "$0")/../.." && pwd)"
GH="${GHIDRA_HOME:-$HOME/opt/ghidra_12.2_PUBLIC}"
EXE="${1:-$P/bottle/extract/Program_Executable_Files/nocturne.exe}"
mkdir -p "$P/bottle/ghidra"
"$GH/support/analyzeHeadless" "$P/bottle/ghidra" nocturne -import "$EXE" -overwrite > "$P/bottle/ghidra/analyze.log" 2>&1
echo "exit $? (log: bottle/ghidra/analyze.log)"
