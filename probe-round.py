#!/usr/bin/env python3
"""一轮完整的真机探针实验：改内核 → 塞回 payload → 组装镜像 → boot → 读时间线。

用法:
  ./probe-round.py --src /tmp/kernel-fix1.macho --tag cpu1 \
      --at 0xFFFFFFF007921CB8:30 --at 0xFFFFFFF007921CD8:60 --at 0xFFFFFFF007921D10:90 \
      [--nop 0xSTART:0xEND] [--patch VA:HEXWORD]

每个 --at 在指定指令处埋一个「等 N 秒后 PSCI 复位」探针；同一次启动可埋多个，
读数 = N + 22 秒（Android 启动），所以 30/60/90 会得到 52/82/112 秒，一眼看出最早命中哪个。
"""
import argparse
import os
import struct
import subprocess
import sys
from pathlib import Path

WS = Path("/Users/tom/WorkBuddy/2026-11-14-16-47-55")
CAVE_BASE = 0xFFFFFFF0073D41D0        # __TEXT_EXEC 内的零填充区
CAVE_STRIDE = 0x50
NOP = 0xD503201F
FREQ = 19200000


def segments(d):
    ncmds = struct.unpack("<I", d[16:20])[0]
    off, out = 32, []
    for _ in range(ncmds):
        cmd, size = struct.unpack("<2I", d[off:off + 8])
        if cmd == 0x19:
            name = d[off + 8:off + 24].rstrip(b"\0").decode()
            vm, vs, fo, fs = struct.unpack("<4Q", d[off + 24:off + 56])
            out.append((name, vm, vs, fo, fs))
        off += size
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--at", action="append", default=[], help="VA:seconds")
    ap.add_argument("--nop", action="append", default=[], help="START:END")
    ap.add_argument("--patch", action="append", default=[], help="VA:WORD")
    ap.add_argument("--timeout", type=int, default=320)
    ap.add_argument("--base", default="/private/tmp/pub.img",
                    help="基线 boot.img (含 unixnu.toml boot-args)；用 pub-noserial.img 去掉 serial=3")
    ap.add_argument("--cave-base", type=lambda x: int(x, 0), default=CAVE_BASE,
                    help="探针洞穴起始VA；装了WDT钩子时设为 CAVE_BASE+0x50 错开")
    ap.add_argument("--shim", help="替换 BootShim（如 WDT-armed /tmp/shim-wdt.bin）")
    ap.add_argument("--cave-file", help="用自定义 cave 二进制（值编码探针），跳过 0x40 字面量写入")
    ap.add_argument("--sentinel", type=int, default=240,
                    help="兜底探针（秒）：埋在 arm_init 入口，万一内核在别的探针之前死掉，"
                         "设备也会自己复位回 Android，不需要手动长按电源")
    args = ap.parse_args()

    d = bytearray(open(args.src, "rb").read())
    segs = segments(d)

    def foff(va):
        for _, vm, vs, fo, fs in segs:
            if vm <= va < vm + fs:
                return fo + (va - vm)
        raise SystemExit(f"{va:#x} not file-backed")

    for region in args.nop:
        a, b = (int(x, 16) for x in region.split(":"))
        for va in range(a, b, 4):
            struct.pack_into("<I", d, foff(va), NOP)
        print(f"nop {a:#x}..{b:#x} ({(b-a)//4} insns)")

    for p in args.patch:
        va, w = p.split(":")
        struct.pack_into("<I", d, foff(int(va, 16)), int(w, 16))
        print(f"patch {va} = {w}")

    code = Path(args.cave_file).read_bytes() if args.cave_file else Path("/private/tmp/cave2.bin").read_bytes()
    sites = list(args.at)
    if args.sentinel:
        sites.append(f"0xFFFFFFF00798AE9C:{args.sentinel}")   # _arm_init 入口
    for i, at in enumerate(sites):
        va, sec = at.split(":")
        va, sec = int(va, 16), int(sec)
        cave = args.cave_base + i * CAVE_STRIDE
        blob = bytearray(code)
        if not args.cave_file:
            struct.pack_into("<Q", blob, 0x40, sec * FREQ)
        o = foff(cave)
        assert set(d[o:o + len(blob)]) == {0}, f"cave {cave:#x} not empty"
        d[o:o + len(blob)] = blob
        struct.pack_into("<I", d, foff(va), 0x14000000 | (((cave - va) // 4) & 0x03FFFFFF))
        print(f"probe {sec}s at {va:#x}")

    kernel = Path(f"/private/tmp/{args.tag}.macho")
    kernel.write_bytes(d)

    payload = Path(f"/private/tmp/payload-{args.tag}.img")
    # 基线镜像的 payload 卷：如果 base 是 pub-noserial，用同样去掉 serial 的 ramdisk
    rd_src = Path("/private/tmp/pub_rd_noserial.img")
    if not rd_src.is_file():
        rd = Path("/private/tmp/pub_rd.img").read_bytes()
        old = b'-v serial=3 debug=0x14e'
        new = b'-v debug=0x14e         '
        if old in rd and len(old) == len(new):
            rd_src.write_bytes(rd.replace(old, new))
    payload.write_bytes((rd_src if rd_src.is_file() else Path("/private/tmp/pub_rd.img")).read_bytes())
    subprocess.run([sys.executable, str(WS / "fat16.py"), "put", str(payload),
                    "EFI/UniXNU/Payloads/kernel.macho", str(kernel)], check=True,
                   stdout=subprocess.DEVNULL)
    image = Path(f"/private/tmp/{args.tag}.img")
    pack_cmd = [sys.executable, str(WS / "pack-whyred.py"), "--base", args.base,
                "--fd", str(WS / "uefi-whyred/Build/whyredPkg/RELEASE_CLANGPDB/FV/SILICIUM_UEFI.fd"),
                "--ramdisk", str(payload), "--out", str(image)]
    if getattr(args, "shim", None):
        pack_cmd += ["--shim", args.shim]
    subprocess.run(pack_cmd, check=True, stdout=subprocess.DEVNULL)
    if not image.is_file():
        raise SystemExit("image not built")

    print(f"image {image}")
    subprocess.run([str(WS / "test-cycle.sh"), str(image), str(args.timeout)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log = Path(f"/private/tmp/test-{args.tag}.log")
    lines = [l for l in log.read_text().splitlines() if "->" in l or "ABORT" in l]
    print("RESULT:", lines[-1] if lines else "no transition")
    for l in lines:
        print("  " + l)


if __name__ == "__main__":
    main()
