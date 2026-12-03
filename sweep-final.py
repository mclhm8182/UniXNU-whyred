#!/usr/bin/env python3
"""一次性扫完 arm_init 剩余全程。双修复基线(去serial + 跳过cpu_init) + nop console段。
每个测点单独一轮，target12s(命中~34s)/兜底55s。中途卡死则停止并报告。
"""
import re
import subprocess
import sys
from pathlib import Path

WS = Path("/Users/tom/WorkBuddy/2026-11-14-16-47-55")
SRC = "/tmp/kernel-fix1.macho"
BASE = "/tmp/pub-noserial.img"
TARGET_SEC, FALLBACK_SEC = 12, 55

# 双修复 + nop console 初始化段
COMMON = [
    "--base", BASE,
    "--nop", "0xFFFFFFF00798B4E0:0xFFFFFFF00798B4E4",       # ml_parse_cpu_topology
    "--patch", "0xFFFFFFF0073DCFF0:0x52800000",             # ml_get_boot_cpu_number -> 0
    "--patch", "0xFFFFFFF0073DCFF4:0xD65F03C0",
    "--patch", "0xFFFFFFF0073CC418:0xD65F03C0",             # cpu_init -> ret
    "--nop", "0xFFFFFFF00798B6CC:0xFFFFFFF00798B7DC",       # 整段 serial/console 初始化
    "--sentinel", "0",
    "--timeout", "100",
]

# arm_init 尾部剩余调用点
SITES = [
    (0xFFFFFFF00798B7E0, "cpu_machine_idle_init前"),
    (0xFFFFFFF00798B7F0, "PE_init_platform_2前"),
    (0xFFFFFFF00798B814, "PE_init_cpu前"),
    (0xFFFFFFF00798B8A0, "early_random前"),
    (0xFFFFFFF00798B8BC, "machine_startup前"),
    (0xFFFFFFF00798B8F0, "arm_init_ret前"),
]


def run_site(va, label):
    tag = f"fin_{va:x}"
    cmd = [sys.executable, str(WS / "probe-round.py"), "--src", SRC, "--tag", tag,
           "--at", f"{va:#x}:{TARGET_SEC}",
           "--at", f"{va + 4:#x}:{FALLBACK_SEC}"] + COMMON
    print(f"\n=== {label} @ {va:#x} ===", flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=160)
    except subprocess.TimeoutExpired:
        print(f"  {label}: 探测超时", flush=True)
        return None
    out = p.stdout + p.stderr
    m = re.search(r"RESULT:\s*.*?\(\+([\d.]+)s from boot", out)
    if not m:
        print(f"  {label}: 无时间线 —— 卡在此点之前", flush=True)
        return None
    sec = float(m.group(1))
    verdict = "到达 ✅" if sec < 50 else ("跳过 ⬜" if sec > 70 else "?")
    print(f"  {label}: {sec:.1f}s -> {verdict}", flush=True)
    return sec


def main():
    for va, label in SITES:
        sec = run_site(va, label)
        if sec is None:
            print("卡死/超时，停止扫描。", flush=True)
            break


if __name__ == "__main__":
    main()
