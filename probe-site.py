#!/usr/bin/env python3
"""Point an existing stage-3 probe cave at any instruction of the kernel.

The kernel in the payload already carries the cave at __start+0x138 that waits
CAVE_TICKS and then issues PSCI SYSTEM_RESET. Replacing one instruction with a
branch into it turns any site into a "did execution get here" probe: a reboot
about TICKS later means yes, anything else means no.

用法: probe-site.py <kernel.macho> <out.macho> <site-VA-hex> [seconds]
"""
import struct
import sys

CAVE_VA = 0xFFFFFFF0073D85C0
TICKS_VA = 0xFFFFFFF0073D8600
FREQ = 19200000


def segments(d):
    ncmds = struct.unpack("<I", d[16:20])[0]
    off = 32
    out = []
    for _ in range(ncmds):
        cmd, size = struct.unpack("<2I", d[off:off + 8])
        if cmd == 0x19:
            name = d[off + 8:off + 24].rstrip(b"\0").decode()
            vm, vs, fo, fs = struct.unpack("<4Q", d[off + 24:off + 56])
            out.append((name, vm, vs, fo, fs))
        off += size
    return out


def foff(segs, va):
    for _, vm, vs, fo, fs in segs:
        if vm <= va < vm + fs:
            return fo + (va - vm)
    raise SystemExit(f"{va:#x} is not in a file-backed segment")


def main():
    src, dst, site = sys.argv[1], sys.argv[2], int(sys.argv[3], 16)
    seconds = int(sys.argv[4]) if len(sys.argv) > 4 else 120
    d = bytearray(open(src, "rb").read())
    segs = segments(d)
    struct.pack_into("<I", d, foff(segs, CAVE_VA + 0x40), seconds * FREQ)
    delta = (CAVE_VA - site) // 4
    if not -0x2000000 <= delta < 0x2000000:
        raise SystemExit("site out of branch range")
    old = struct.unpack_from("<I", d, foff(segs, site))[0]
    struct.pack_into("<I", d, foff(segs, site), 0x14000000 | (delta & 0x03FFFFFF))
    open(dst, "wb").write(d)
    print(f"site {site:#x}: {old:08x} -> b {CAVE_VA:#x}, {seconds}s")


if __name__ == "__main__":
    main()
