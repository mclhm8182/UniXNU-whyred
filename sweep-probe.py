#!/usr/bin/env python3
"""逐点扫描 arm_init 执行链：每个测点单独一轮，自动复位，无人值守。"""
import re
import subprocess
import sys
from pathlib import Path

WS = Path("/Users/tom/WorkBuddy/2026-11-14-16-47-55")
SRC = "/tmp/kernel-fix1.macho"
TARGET_SEC = 12
FALLBACK_SEC = 55

# arm_init 后半段：rtclock 之后的调用序列，直到 ret 前
SITES = [
    (0xFFFFFFF00798B574, "kernel_debug_string_early_ret"),
    (0xFFFFFFF00798B578, "kernel_startup_bootstrap_ret"),
    (0xFFFFFFF00798B57C, "timer_call_init_ret"),
    (0xFFFFFFF00798B580, "cpu_init_ret"),
    (0xFFFFFFF00798B584, "processor_bootstrap_ret"),
    (0xFFFFFFF00798B598, "PE_parse_boot_argn_1_ret"),
    (0xFFFFFFF00798B5E4, "PE_parse_boot_argn_2_ret"),
    (0xFFFFFFF00798B608, "kern_feature_override_1_ret"),
    (0xFFFFFFF00798B660, "nanoseconds_to_absolutetime_ret"),
]

COMMON = [
    "--nop", "0xFFFFFFF00798B4E0:0xFFFFFFF00798B4E4",
    "--patch", "0xFFFFFFF0073DCFF0:0x52800000",
    "--patch", "0xFFFFFFF0073DCFF4:0xD65F03C0",
    "--sentinel", "0",
    "--timeout", "100",
]


def run_site(va, label):
    tag = f"sw2_{va:x}"
    cmd = [sys.executable, str(WS / "probe-round.py"), "--src", SRC, "--tag", tag,
           "--at", f"{va:#x}:{TARGET_SEC}",
           "--at", f"{va + 4:#x}:{FALLBACK_SEC}"] + COMMON
    print(f"\n=== {label} @ {va:#x} ===", flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        print(f"  {label}: 探测超时", flush=True)
        return None
    out = p.stdout + p.stderr
    m = re.search(r"RESULT:\s*.*?\(\+([\d.]+)s from boot", out)
    if not m:
        print(f"  {label}: 无时间线 —— 可能卡在此点之前", flush=True)
        return None
    sec = float(m.group(1))
    verdict = "到达 ✅" if sec < 50 else ("跳过(未走) ⬜" if sec > 70 else "?")
    print(f"  {label}: {sec:.1f}s -> {verdict}", flush=True)
    return sec


def main():
    for va, label in SITES:
        sec = run_site(va, label)
        if sec is None:
            print("判为卡死/超时，停止扫描。", flush=True)
            break


if __name__ == "__main__":
    main()
