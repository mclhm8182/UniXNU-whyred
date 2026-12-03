#!/usr/bin/env python3
"""扫描 arm_init 尾部 + 后续启动链。永久绕过 cpu_init，避免再卡机。

每个测点单独一轮：target探针12s(命中~34s)、下一条指令兜底55s(越过~77s)。
基线补丁：ml_parse_cpu_topology nop + boot_cpu 返回0 + cpu_init 改 ret。
"""
import re
import subprocess
import sys
from pathlib import Path

WS = Path("/Users/tom/WorkBuddy/2026-11-14-16-47-55")
SRC = "/tmp/kernel-fix1.macho"
TARGET_SEC, FALLBACK_SEC = 12, 55

# arm_init 尾部调用序列 (0x798B588 起)
SITES = [
    (0xFFFFFFF00798B598, "PE_parse_boot_argn_1"),
    (0xFFFFFFF00798B5E4, "PE_parse_boot_argn_2"),
    (0xFFFFFFF00798B608, "kern_feature_override_0x40"),
    (0xFFFFFFF00798B638, "kern_feature_override_0x10000"),
    (0xFFFFFFF00798B660, "nanoseconds_to_absolutetime"),
    (0xFFFFFFF00798B6C0, "arm_init_tail_mid"),
    (0xFFFFFFF00798B740, "arm_init_tail_late"),
    (0xFFFFFFF00798B8F0, "arm_init_before_ret"),
]

COMMON = [
    "--nop", "0xFFFFFFF00798B4E0:0xFFFFFFF00798B4E4",
    "--patch", "0xFFFFFFF0073DCFF0:0x52800000",
    "--patch", "0xFFFFFFF0073DCFF4:0xD65F03C0",
    "--patch", "0xFFFFFFF0073CC418:0xD65F03C0",   # cpu_init -> ret
    "--sentinel", "0",
    "--timeout", "100",
]


def run_site(va, label):
    tag = f"tail_{va:x}"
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
