#!/usr/bin/env python3
"""统一标准补丁集的通用扫描器。用法: sweep-std.py <site_va:label> ...
每个测点单独一轮，探针12s(命中~34s)/WDT hang~73s。全自动。
"""
import os, re, subprocess, sys
from pathlib import Path

WS = Path("/Users/tom/WorkBuddy/2026-11-14-16-47-55")
SRC = "/tmp/kernel-fix1.macho"
COMMON = [
    "--shim", "/tmp/shim-wdt.bin",
    "--base", "/tmp/pub-noserial.img",
    "--nop", "0xFFFFFFF00798B4E0:0xFFFFFFF00798B4E4",
    "--patch", "0xFFFFFFF0073DCFF0:0x52800000",
    "--patch", "0xFFFFFFF0073DCFF4:0xD65F03C0",
    "--patch", "0xFFFFFFF0073CC418:0xD65F03C0",
    "--nop", "0xFFFFFFF00798B6CC:0xFFFFFFF00798B7DC",
    "--nop", "0xFFFFFFF007962418:0xFFFFFFF00796241C",  # kprintf修复
    "--patch", "0xFFFFFFF007962438:0x14007766",        # ret1 -> b 0x79801D0
    "--patch", "0xFFFFFFF00796256C:0x14007719",        # ret2 -> b 0x79801D0
    "--sentinel", "0", "--timeout", "90",
]
# 额外补丁从 EXTRA_PATCHES 环境变量读（空格分隔的 --nop/--patch 参数对）
EXTRA = os.environ.get("EXTRA_PATCHES", "").split()
COMMON += EXTRA


def run(va, label):
    tag = f"std_{va:x}"
    cmd = [sys.executable, str(WS / "probe-round.py"), "--src", SRC, "--tag", tag,
           "--at", f"{va:#x}:12"] + COMMON
    print(f"\n=== {label} @ {va:#x} ===", flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=170)
    except subprocess.TimeoutExpired:
        print(f"  {label}: 超时", flush=True); return None
    out = p.stdout + p.stderr
    m = re.search(r"RESULT:\s*.*?\(\+([\d.]+)s from boot", out)
    if not m:
        print(f"  {label}: 无时间线", flush=True); return None
    sec = float(m.group(1))
    verdict = "到达 ✅" if sec < 50 else ("HANG ❌" if sec > 60 else "?")
    print(f"  {label}: {sec:.1f}s -> {verdict}", flush=True)
    return sec


def main():
    sites = []
    for arg in sys.argv[1:]:
        va, label = arg.split(":", 1)
        sites.append((int(va, 0), label))
    for va, label in sites:
        run(va, label)


if __name__ == "__main__":
    main()
