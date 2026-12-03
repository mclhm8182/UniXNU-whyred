#!/usr/bin/env python3
"""把本地构建出的 SILICIUM_UEFI.fd 重新组装成 whyred 可 fastboot boot 的镜像。

配方（真机验证过的结构，不要随意改动）：
  kernel 段 = gzip( shim + FD + DTB )  +  EvolutionX boot.img 的 15.4MB extra 尾巴
  ramdisk   = payload FAT（本脚本沿用基线镜像里的那份）
  header    = v1，code0 = b +0x800，text_offset = 0x80000

用法: pack-whyred.py --base /tmp/pub.img --fd <SILICIUM_UEFI.fd> --out /tmp/noscan.img
"""
import argparse
import gzip
import struct
import zlib

PAGE = 4096


def kernel_blob(img: bytes):
    ks = struct.unpack("<I", img[8:12])[0]
    return img[PAGE:PAGE + ks]


def split(img: bytes):
    """返回 (header, shim, fd, dtb, extra, ramdisk)"""
    header = img[:PAGE]
    ks, _, rs, _ = struct.unpack("<4I", img[8:24])
    k = img[PAGE:PAGE + ks]
    dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
    body = dec.decompress(k)
    extra = dec.unused_data
    fd_start = body.find(b"_FVH") - 0x28
    dtb_start = body.find(b"\xd0\x0d\xfe\xed")
    ram_off = PAGE + (ks + PAGE - 1) // PAGE * PAGE
    ramdisk = img[ram_off:ram_off + rs]
    return header, body[:fd_start], body[fd_start:dtb_start], body[dtb_start:], extra, ramdisk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--fd", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ramdisk", help="replace the payload FAT with this file")
    ap.add_argument("--shim", help="replace the BootShim (e.g. WDT-armed /tmp/shim-wdt.bin)")
    args = ap.parse_args()

    base = open(args.base, "rb").read()
    header, shim, old_fd, dtb, extra, ramdisk = split(base)
    old_shim = shim
    if args.shim:
        shim = open(args.shim, "rb").read()
        assert len(shim) == len(old_shim), f"shim size changed: {len(shim)} != {len(old_shim)}"
    fd = open(args.fd, "rb").read()

    assert fd[0x28:0x2C] == b"_FVH", "not a firmware volume"
    assert dtb[:4] == b"\xd0\x0d\xfe\xed", "no device tree in base image"
    assert len(shim) % 16 == 0, "shim not 16-byte aligned"
    assert len(fd) == len(old_fd), f"FD size changed: {len(fd)} != {len(old_fd)}"

    body = shim + fd + dtb
    kernel = gzip.compress(body, 9, mtime=0) + extra

    hdr = bytearray(header)
    struct.pack_into("<I", hdr, 8, len(kernel))

    if args.ramdisk:
        new_ramdisk = open(args.ramdisk, "rb").read()
        struct.pack_into("<I", hdr, 16, len(new_ramdisk))
        ramdisk = new_ramdisk

    out = bytes(hdr) + kernel
    out += b"\0" * ((-len(out)) % PAGE)
    out += ramdisk
    open(args.out, "wb").write(out)

    print(f"shim {len(shim)}  fd {len(fd)}  dtb {len(dtb)}  extra {len(extra)}")
    print(f"kernel {len(kernel)}  ramdisk {len(ramdisk)}  image {len(out)}  -> {args.out}")


if __name__ == "__main__":
    main()
