#!/usr/bin/env python3
"""Developer check: the bytes embedded in src/patch_nocturne.py must equal
what src/timer_fix.S and src/first_run_3d.S assemble to, every relocation the
patcher writes must land on a 32-bit absolute operand (value inside the image
range), and the first-run block must call the helper.
Requires i686-w64-mingw32-as / objcopy. With a path to the original
nocturne.exe, also checks the original bytes and the final SHA1."""
import os, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, "src"))
import patch_nocturne as P


def assemble(src, section=".text"):
    with tempfile.TemporaryDirectory() as d:
        obj, binf = os.path.join(d, "t.o"), os.path.join(d, "t.bin")
        subprocess.run(["i686-w64-mingw32-as", "--32", "-o", obj, os.path.join(root, src)], check=True)
        subprocess.run(["i686-w64-mingw32-objcopy", "-O", "binary", "-j", section, obj, binf], check=True)
        return open(binf, "rb").read()


ok = True
asm = assemble("src/timer_fix.S").rstrip(b"\x90")  # drop section alignment NOPs
if P.TIMER_CODE != asm or len(asm) > P.FIRST_RUN_PART2_OFFSET:
    print("MISMATCH: embedded TIMER_CODE differs from assembled src/timer_fix.S"); ok = False
if assemble("src/first_run_3d.S", ".part1") != P.FIRST_RUN_PART1:
    print("MISMATCH: first-run part 1 differs from src/first_run_3d.S"); ok = False
if assemble("src/first_run_3d.S", ".part2") != P.FIRST_RUN_PART2:
    print("MISMATCH: first-run part 2 differs from src/first_run_3d.S"); ok = False
if len(P.CODE) != P.CODE_LEN:
    print("MISMATCH: code slot is not 176 bytes"); ok = False
for va in P.NEW_RELOC_VAS:
    off = va - P.CODE_VA
    val = int.from_bytes(P.CODE[off:off + 4], "little")
    inside = 0x400000 <= val < 0x400000 + 0x2A00000
    print(f"reloc {va:#x} -> operand {val:#010x} {'ok' if inside else 'NOT AN IMAGE ADDRESS'}")
    ok &= inside
# Part 1 must no longer contain the useDirect3D operand whose relocation the
# patcher drops, and its call must reach the helper.
p1 = P.FIRST_RUN_PART1
call_target = 0x4C8D94 + p1.index(b"\xe8") + 5 + int.from_bytes(p1[p1.index(b"\xe8") + 1:][:4], "little", signed=True)
good = (0x02DC9D60).to_bytes(4, "little") not in p1 and call_target == P.CODE_VA + P.FIRST_RUN_PART2_OFFSET
print(f"first-run part 1 calls {call_target:#x} {'ok' if good else 'WRONG'}"); ok &= good
for desc, va, off, old, new in P.BYTE_PATCHES:
    if len(old) != len(new):
        print(f"length mismatch: {desc}"); ok = False

if len(sys.argv) > 1:
    orig = open(sys.argv[1], "rb").read()
    if P.sha1(orig) != P.ORIGINAL_SHA1:
        print("given file is not the original nocturne.exe"); ok = False
    else:
        for desc, va, off, old, new in P.BYTE_PATCHES:
            good = orig[off:off + len(old)] == old
            print(f"{desc}: original bytes {'ok' if good else 'DIFFER'}"); ok &= good
        h = P.sha1(P.patched_image(orig))
        print(f"patched sha1 {h} {'ok' if h == P.PATCHED_SHA1 else 'DIFFERS from PATCHED_SHA1'}")
        ok &= h == P.PATCHED_SHA1
print("OK" if ok else "FAILED"); sys.exit(0 if ok else 1)
