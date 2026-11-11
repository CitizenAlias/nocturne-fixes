#!/usr/bin/env python3
"""Nocturne (USA, v1.00.52) slow/unresponsive menu fix.

Patches nocturne.exe in place after saving the original as nocturne.exe.bak.

    python3 patch_nocturne.py [path/to/nocturne.exe]          # apply
    python3 patch_nocturne.py --revert [path/to/nocturne.exe] # restore backup
    python3 patch_nocturne.py --check [path/to/nocturne.exe]  # report state

What it changes: the game's timer routine (VA 0x00558A30) loses the
fractional part of every QueryPerformanceCounter delta, so on systems with a
10 MHz performance counter (modern Windows, Wine/Proton) the game clock barely
advances while menus busy-wait on it. The replacement routine computes the
timer from a fixed origin instead. See docs/ for the full analysis; the
replacement's source is src/timer_fix.S.

Only the Python standard library is required.
"""
import argparse
import hashlib
import os
import shutil
import sys

ORIGINAL_SHA1 = "c07307239723bd6db62acecde9d92f0597190d89"
ORIGINAL_SIZE = 1948160
PATCHED_SHA1 = "76ec98ca43baa98bc4db42504d1c761f9cc6d419"

# Replacement for the 176-byte timer routine at VA 0x00558A30 (file 0x157E30).
# Assembled from src/timer_fix.S, padded with NOPs.
CODE_OFFSET = 0x157E30
CODE_LEN = 0xB0
CODE = bytes.fromhex(
    "83ec0c833df407de02007566"
    "68d807de02ff1570555700"
    "bad007de028b020b4204750b8b420889028b420c894204"
    "8b42082b028904248b420c1b420489442404"
    "d97c2408"
    "66c744240a7f03d96c240a"
    "df2c24dc7218dc0d397f5900dc0d417f5900df3c24d96c2408"
    "8b0424894220"
    "83c40cc3"
    "ff15ec53570069c09c040000"
    "83c40cc3"
).ljust(CODE_LEN, b"\x90")

# Base relocations: the 0x158000 block (file 0x1D5294, 174 entries) holds 16
# HIGHLOW entries (slots 67-82) that pointed into the old routine. They are
# replaced by entries for the 7 absolute operands of the new routine; the block
# is compacted and the freed slots become IMAGE_REL_BASED_ABSOLUTE (no-op)
# padding at its end. The block size is unchanged.
RELOC_BLOCK_VA = 0x558000
RELOC_ENTRIES_OFFSET = 0x1D529C
RELOC_ENTRY_COUNT = 174
OLD_RELOC_FIRST, OLD_RELOC_COUNT = 67, 16
NEW_RELOC_VAS = [
    0x558A35,  # cmp [0x02DE07F4]
    0x558A3D,  # push 0x02DE07D8
    0x558A43,  # call [QueryPerformanceCounter]
    0x558A48,  # mov edx, 0x02DE07D0
    0x558A87,  # fmul [65536.0]
    0x558A8D,  # fmul [18.0]
    0x558AA4,  # call [timeGetTime]
]


def reloc_entries(data):
    raw = data[RELOC_ENTRIES_OFFSET:RELOC_ENTRIES_OFFSET + 2 * RELOC_ENTRY_COUNT]
    return [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]


def patched_relocs(original):
    ents = reloc_entries(original)
    new = [(3 << 12) | (va - RELOC_BLOCK_VA) for va in NEW_RELOC_VAS]
    ents[OLD_RELOC_FIRST:OLD_RELOC_FIRST + OLD_RELOC_COUNT] = new
    ents += [0] * (RELOC_ENTRY_COUNT - len(ents))
    return b"".join(e.to_bytes(2, "little") for e in ents)


def patched_image(original):
    data = bytearray(original)
    data[CODE_OFFSET:CODE_OFFSET + CODE_LEN] = CODE
    data[RELOC_ENTRIES_OFFSET:RELOC_ENTRIES_OFFSET + 2 * RELOC_ENTRY_COUNT] = patched_relocs(original)
    return bytes(data)


def sha1(data):
    return hashlib.sha1(data).hexdigest()


def state(data):
    if len(data) == ORIGINAL_SIZE and sha1(data) == ORIGINAL_SHA1:
        return "original"
    if len(data) == ORIGINAL_SIZE and sha1(data) == PATCHED_SHA1:
        return "patched"
    return "unknown"


def find_exe(arg):
    path = arg or "nocturne.exe"
    if os.path.isdir(path):
        path = os.path.join(path, "nocturne.exe")
    if not os.path.isfile(path):
        sys.exit(f"error: {path} not found (pass the path to nocturne.exe)")
    return path


def apply(path):
    data = open(path, "rb").read()
    st = state(data)
    if st == "patched":
        print(f"{path} is already patched; nothing to do.")
        return
    if st != "original":
        sys.exit(f"error: {path} is not the expected USA v1.00.52 nocturne.exe "
                 f"(sha1 {sha1(data)}); refusing to patch.")
    bak = path + ".bak"
    if os.path.exists(bak):
        if sha1(open(bak, "rb").read()) != ORIGINAL_SHA1:
            sys.exit(f"error: {bak} exists and is not the original executable; "
                     "move it out of the way first.")
    else:
        shutil.copy2(path, bak)
        print(f"Backed up original to {bak}")
    new = patched_image(data)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(new)
    shutil.copymode(path, tmp)
    os.replace(tmp, path)
    print(f"Patched {path} (sha1 {sha1(new)})")


def revert(path):
    bak = path + ".bak"
    if not os.path.isfile(bak):
        sys.exit(f"error: no backup at {bak}")
    if sha1(open(bak, "rb").read()) != ORIGINAL_SHA1:
        sys.exit(f"error: {bak} is not the original executable; not restoring.")
    shutil.copy2(bak, path)
    print(f"Restored {path} from {bak}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("exe", nargs="?", help="path to nocturne.exe or its folder (default: ./nocturne.exe)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--revert", action="store_true", help="restore nocturne.exe from nocturne.exe.bak")
    g.add_argument("--check", action="store_true", help="only report whether the file is original/patched")
    args = ap.parse_args()
    path = find_exe(args.exe)
    if args.check:
        print(f"{path}: {state(open(path, 'rb').read())}")
    elif args.revert:
        revert(path)
    else:
        apply(path)


if __name__ == "__main__":
    main()
