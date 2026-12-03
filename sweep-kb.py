#!/usr/bin/env python3
"""扫描 kernel_bootstrap 前部。双修复基线+nop console段。设备在线。"""
import re, subprocess, sys
from pathlib import Path

WS = Path("/Users/tom/WorkBuddy/2026-11-14-16-47-55")
SRC = "/tmp/kernel-fix1.macho"
COMMON = [
    "--base", "/tmp/pub-noserial.img",
    "--nop", "0xFFFFFFF00798B4E0:0xFFFFFFF00798B4E4",
    "--patch", "0xFFFFFFF0073DCFF0:0x52800000",
    "--patch", "0xFFFFFFF0073DCFF4:0xD65F03C0",
    "--patch", "0xFFFFFFF0073CC418:0xD65F03C0",
    "--nop", "0xFFFFFFF00798B6CC:0xFFFFFFF00798B7DC",
    "--sentinel", "0", "--timeout", "55",
]
SITES = [
    (0xFFFFFFF0072A89A4, "after_printf"),
    (0xFFFFFFF0072A89E4, "before_vm_mem_bootstrap"),
    (0xFFFFFFF0072A89EC, "after_vm_mem_bootstrap"),
    (0xFFFFFFF0072A8A30, "kernel_bootstrap_mid"),
]


def run(va, label):
    tag = f"kb_{va:x}"
    cmd = [sys.executable, str(WS / "probe-round.py"), "--src", SRC, "--tag", tag,
           "--at", f"{va:#x}:12", "--at", f"{va+4:#x}:55"] + COMMON
    print(f"\n=== {label} @ {va:#x} ===", flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=150)
    except subprocess.TimeoutExpired:
        print(f"  {label}: 探测超时", flush=True); return None
    out = p.stdout + p.stderr
    m = re.search(r"RESULT:\s*.*?\(\+([\d.]+)s from boot", out)
    if not m:
        print(f"  {label}: 无时间线 —— 卡在此点之前", flush=True); return None
    sec = float(m.group(1))
    v = "到达 ✅" if sec < 50 else ("跳过 ⬜" if sec > 70 else "?")
    print(f"  {label}: {sec:.1f}s -> {v}", flush=True)
    return sec


def main():
    for va, label in SITES:
        if run(va, label) is None:
            print("卡死/超时，停止。", flush=True); break


if __name__ == "__main__":
    main()
