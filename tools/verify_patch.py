#!/usr/bin/env python3
"""Developer check: the bytes embedded in src/patch_nocturne.py must equal
what src/timer_fix.S assembles to, and every relocation the patcher writes
must land on a 32-bit absolute operand (value inside the image range).
Requires i686-w64-mingw32-as / objcopy."""
import os, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, "src"))
import patch_nocturne as P

with tempfile.TemporaryDirectory() as d:
    obj, binf = os.path.join(d, "t.o"), os.path.join(d, "t.bin")
    subprocess.run(["i686-w64-mingw32-as", "--32", "-o", obj, os.path.join(root, "src/timer_fix.S")], check=True)
    subprocess.run(["i686-w64-mingw32-objcopy", "-O", "binary", "-j", ".text", obj, binf], check=True)
    asm = open(binf, "rb").read()
ok = True
if len(asm) > P.CODE_LEN or P.CODE != asm.ljust(P.CODE_LEN, b"\x90"):
    print("MISMATCH: embedded CODE differs from assembled src/timer_fix.S"); ok = False
for va in P.NEW_RELOC_VAS:
    off = va - 0x558A30
    val = int.from_bytes(P.CODE[off:off + 4], "little")
    inside = 0x400000 <= val < 0x400000 + 0x2A00000
    print(f"reloc {va:#x} -> operand {val:#010x} {'ok' if inside else 'NOT AN IMAGE ADDRESS'}")
    ok &= inside
print("OK" if ok else "FAILED"); sys.exit(0 if ok else 1)
