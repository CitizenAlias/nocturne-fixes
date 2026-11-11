#!/usr/bin/env python3
"""Convert a single-track MODE1/2352 .bin image to a 2048-byte/sector .iso."""
import sys

def main(src, dst):
    with open(src, "rb") as f, open(dst, "wb") as o:
        while True:
            sec = f.read(2352)
            if not sec:
                break
            if len(sec) != 2352:
                raise SystemExit(f"truncated sector in {src}")
            o.write(sec[16:16 + 2048])

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: bin2iso.py input.bin output.iso")
    main(sys.argv[1], sys.argv[2])
