#!/usr/bin/env python3
"""Pull the payload (ramdisk section) out of a whyred boot image and describe it.

The Cloud build produces Mu-whyred.img with the same layout pack-whyred.py
writes: v1 header, kernel section = gzip(shim+FD+DTB)+extra, then the payload
FAT.  Extracting it lets a kernel built in CI ride on a locally built firmware.

用法: extract-payload.py Mu-whyred.img out.img
"""
import struct
import sys

PAGE = 4096


def main():
    src, dst = sys.argv[1], sys.argv[2]
    d = open(src, "rb").read()
    ks, ka, rs, ra = struct.unpack("<4I", d[8:24])
    page = struct.unpack("<I", d[36:40])[0] or PAGE
    off = page + (ks + page - 1) // page * page
    ram = d[off:off + rs]
    open(dst, "wb").write(ram)

    bps = struct.unpack("<H", ram[11:13])[0]
    spc = ram[13]
    resv = struct.unpack("<H", ram[14:16])[0]
    nfat = ram[16]
    rootent = struct.unpack("<H", ram[17:19])[0]
    tot16 = struct.unpack("<H", ram[19:21])[0]
    fatsz16 = struct.unpack("<H", ram[22:24])[0]
    tot32, fatsz32 = struct.unpack("<II", ram[32:40])
    total = tot16 or tot32
    fat = fatsz16 or fatsz32
    clusters = (total - fat * nfat - resv - rootent * 32 // bps) // spc if total else 0
    kind = "FAT12" if clusters < 4085 else ("FAT16" if clusters < 65525 else "FAT32")
    print(f"kernel {ks}  ramdisk {rs}  payload -> {dst}")
    print(f"  {kind}: {bps} B/sector, {spc} sector/cluster, {clusters} clusters, OEM {ram[3:11]!r}")
    print(f"  boot sig {ram[510]:02x}{ram[511]:02x}")
    print("  (a FAT32 volume under 65524 clusters is rejected by EnhancedFatDxe)")


if __name__ == "__main__":
    main()
