#!/usr/bin/env python3
"""把 WDT 看门狗钩子装进内核：arm_init+4 处 bl 到 cave，cave 里初始化高通 WDT 30s bite。

效果：内核任何 hang（>30s）→ 硬件 WDT 复位 → 设备自动回 Android，无需人工按键。
探针的 12s PSCI 复位不受影响（12s < 30s）。
"""
import struct
import sys
from pathlib import Path

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/kernel-fix1.macho")
DST = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/kernel-wdt.macho")

CAVE_VA = 0xFFFFFFF0073D41D0
HOOK_SITE = 0xFFFFFFF00798AEA0      # arm_init+4, 原指令 stp x28,x27,[sp,#0x70]
HOOK = Path("/tmp/wdt-hook.bin").read_bytes()

d = bytearray(SRC.read_bytes())
segs = []
n = struct.unpack_from("<I", d, 16)[0]
off = 32
for _ in range(n):
    cmd, sz = struct.unpack_from("<2I", d, off)
    if cmd == 0x19:
        vm, vs, fo, fs = struct.unpack_from("<4Q", d, off + 24)
        segs.append((vm, vs, fo, fs))
    off += sz


def foff(va):
    for vm, vs, fo, fs in segs:
        if vm <= va < vm + fs:
            return fo + (va - vm)
    raise SystemExit(f"{va:#x} not file-backed")


# 1. 写 WDT 钩子到 cave
co = foff(CAVE_VA)
assert set(d[co:co + len(HOOK)]) == {0}, "cave not empty"
d[co:co + len(HOOK)] = HOOK
print(f"WDT hook ({len(HOOK)}B) at {CAVE_VA:#x}")

# 2. arm_init+4 -> bl cave
delta = (CAVE_VA - HOOK_SITE) // 4
assert -0x2000000 <= delta < 0x2000000, "branch out of range"
bl = 0x94000000 | (delta & 0x03FFFFFF)
so = foff(HOOK_SITE)
old = struct.unpack_from("<I", d, so)[0]
print(f"hook site {HOOK_SITE:#x}: {old:08x} -> {bl:08x}")
struct.pack_into("<I", d, so, bl)

DST.write_bytes(d)
print(f"written {DST} ({len(d)} bytes)")
