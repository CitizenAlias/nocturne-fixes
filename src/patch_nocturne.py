#!/usr/bin/env python3
"""Nocturne (USA, v1.00.52) fixes for modern Windows and Wine/Proton.

Patches nocturne.exe in place after saving the original as nocturne.exe.bak.

    python3 patch_nocturne.py [path/to/nocturne.exe]          # apply
    python3 patch_nocturne.py --revert [path/to/nocturne.exe] # restore backup
    python3 patch_nocturne.py --check [path/to/nocturne.exe]  # report state

What it changes (see docs/ANALYSIS.md for details):

1. Slow and unresponsive menus. The game's timer routine (VA 0x00558A30)
   loses the fractional part of every QueryPerformanceCounter delta, so with
   a 10 MHz performance counter the game clock barely advances while menus
   busy-wait on it. The replacement (src/timer_fix.S) computes the timer from
   a fixed origin instead.
2. Bogus "0.0MB of system RAM" / swap space warning at startup. The RAM and
   swap checks compare GlobalMemoryStatus values as signed integers, so
   anything of 2 GB or more (Wine reports 0xFFFFFFFF on large machines) reads
   as negative and fails. The two jumps are made unsigned.
3. Stuck at 640x480. On first run the game turns 3D hardware off, and the
   software renderer is capped at 640x480. The first-run block now turns 3D
   hardware on and loads the 3D renderer, as the Graphic Options toggle does
   (src/first_run_3d.S). Existing installs keep their saved setting; turn on
   "3D Hardware" in Graphic Options (the patcher points this out).

Only the Python standard library is required.
"""
import argparse
import hashlib
import os
import re
import shutil
import sys

ORIGINAL_SHA1 = "c07307239723bd6db62acecde9d92f0597190d89"
ORIGINAL_SIZE = 1948160
PATCHED_SHA1 = "f7138b03ab4c1f7382c2138cd7d73b3b54a3dfbf"
# Executables produced by earlier versions of this patcher. They are upgraded
# by re-patching the original from nocturne.exe.bak.
OLDER_PATCHED_SHA1 = {
    "76ec98ca43baa98bc4db42504d1c761f9cc6d419": "timer fix only (first release)",
}

# --- 1. Timer routine -------------------------------------------------------
# Replacement for the 176-byte timer routine at VA 0x00558A30 (file 0x157E30).
# Assembled from src/timer_fix.S.
CODE_OFFSET = 0x157E30
CODE_VA = 0x558A30
CODE_LEN = 0xB0
TIMER_CODE = bytes.fromhex(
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
)

# --- 3. First-run 3D hardware (src/first_run_3d.S) ---------------------------
# Part 1 replaces 20 bytes of main's first-run block; part 2 is a helper placed
# in the unused tail of the timer slot (VA 0x00558AB4).
FIRST_RUN_PART1 = bytes.fromhex("c74004e0010000c7400820000000e80dfd080090")
FIRST_RUN_PART2_OFFSET = 0x84
FIRST_RUN_PART2 = bytes.fromhex("606a018f05609ddc02e8ee97fdff6a00e8b78cfdff5961c3")

# The whole 176-byte slot: timer routine, NOP padding, first-run helper, NOPs.
CODE = (TIMER_CODE.ljust(FIRST_RUN_PART2_OFFSET, b"\x90")
        + FIRST_RUN_PART2).ljust(CODE_LEN, b"\x90")

# Base relocations: the 0x158000 block (file 0x1D5294, 174 entries) holds 16
# HIGHLOW entries (slots 67-82) that pointed into the old routine. They are
# replaced by entries for the 8 absolute operands in the new slot; the block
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
    0x558AB9,  # first-run helper: pop [0x02DC9D60]
]

# --- In-place byte patches ----------------------------------------------------
# (description, VA or None, file offset, original bytes, new bytes)
BYTE_PATCHES = [
    # 2. main: cmp dword [0x02DE20A8 TotalPhys], 60MB ; jge -> jae
    ("RAM check: signed jge -> unsigned jae",
     0x4C879E, 0xC7B9E, bytes.fromhex("0f8d"), bytes.fromhex("0f83")),
    # 2. main: cmp dword [0x02DE20AC AvailPageFile], 200MB ; jge -> jae
    ("swap check: signed jge -> unsigned jae",
     0x4C8A1B, 0xC7E1B, bytes.fromhex("0f8d"), bytes.fromhex("0f83")),
    # 3. main, first-run block: useDirect3D=0 -> call the first-run helper
    ("first run: turn 3D hardware on",
     0x4C8D94, 0xC8194,
     bytes.fromhex("c74004e00100008935609ddc02c7400820000000"), FIRST_RUN_PART1),
    # 3. 0x4C8000 reloc block: the entry for 0x4C8D9D (the removed
    #    useDirect3D operand) becomes IMAGE_REL_BASED_ABSOLUTE (no-op)
    ("first run: drop relocation for 0x4C8D9D",
     None, 0x1CD7F0, bytes.fromhex("9d3d"), bytes.fromhex("0000")),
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
    for desc, _va, off, old, new in BYTE_PATCHES:
        if data[off:off + len(old)] != old:
            raise AssertionError(f"unexpected bytes for {desc}")
        data[off:off + len(new)] = new
    return bytes(data)


def sha1(data):
    return hashlib.sha1(data).hexdigest()


def state(data):
    if len(data) != ORIGINAL_SIZE:
        return "unknown"
    h = sha1(data)
    if h == ORIGINAL_SHA1:
        return "original"
    if h == PATCHED_SHA1:
        return "patched"
    if h in OLDER_PATCHED_SHA1:
        return "older patch"
    return "unknown"


def find_exe(arg):
    path = arg or "nocturne.exe"
    if os.path.isdir(path):
        path = os.path.join(path, "nocturne.exe")
    if not os.path.isfile(path):
        sys.exit(f"error: {path} not found (pass the path to nocturne.exe)")
    return path


def read_backup(bak):
    if not os.path.isfile(bak):
        return None
    data = open(bak, "rb").read()
    return data if sha1(data) == ORIGINAL_SHA1 else False


def ini_hint(path):
    """Point out the saved 3D Hardware setting if it pins the game to 640x480."""
    ini = os.path.join(os.path.dirname(os.path.abspath(path)), "SYSTEM", "nocturne.ini")
    try:
        text = open(ini, encoding="latin-1").read()
    except OSError:
        return
    vals = dict(re.findall(r"(?im)^\s*(useDirect3D|firstTimeFlag)\s*=\s*(-?\d+)", text))
    if vals.get("useDirect3D") == "0" and vals.get("firstTimeFlag") != "1":
        print("\nNote: 3D hardware is turned off in SYSTEM\\nocturne.ini. The software\n"
              "renderer only supports up to 640x480, so higher resolutions will not\n"
              "stick. In the game, open Options > Graphic Options, set\n"
              "\"3D Hardware : On\", then pick a resolution.")


def apply(path):
    data = open(path, "rb").read()
    st = state(data)
    bak = path + ".bak"
    if st == "patched":
        print(f"{path} is already patched; nothing to do.")
        ini_hint(path)
        return
    if st == "older patch":
        source = read_backup(bak)
        if not source:
            sys.exit(f"error: {path} has an older version of this patch, but {bak} is "
                     "missing or not the original; cannot upgrade.")
        print(f"Upgrading {path} ({OLDER_PATCHED_SHA1[sha1(data)]}) from {bak}")
    elif st == "original":
        source = data
        backup = read_backup(bak)
        if backup is False:
            sys.exit(f"error: {bak} exists and is not the original executable; "
                     "move it out of the way first.")
        if backup is None:
            shutil.copy2(path, bak)
            print(f"Backed up original to {bak}")
    else:
        sys.exit(f"error: {path} is not the expected USA v1.00.52 nocturne.exe "
                 f"(sha1 {sha1(data)}); refusing to patch.")
    new = patched_image(source)
    assert sha1(new) == PATCHED_SHA1, "internal error: patched image hash mismatch"
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(new)
    shutil.copymode(path, tmp)
    os.replace(tmp, path)
    print(f"Patched {path} (sha1 {sha1(new)})")
    ini_hint(path)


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
