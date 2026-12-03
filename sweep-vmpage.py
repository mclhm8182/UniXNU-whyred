#!/usr/bin/env python3
"""扫描 vm_page_bootstrap 内部子调用。WDT自动复位，全程无人值守。"""
import re, subprocess, sys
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
    "--sentinel", "0", "--timeout", "90",
]
# 子调用返回后（探针埋在下一条指令）
SITES = [
    (0xFFFFFFF00797FFD0, "after_3x_lck_mtx"),          # 第1个PE_parse_boot_argn前
    (0xFFFFFFF00798009C, "after_5x_boot_argn"),
    (0xFFFFFFF0079801CC, "after_kernel_startup_init"),
    (0xFFFFFFF0079801E0, "after_pmap_free_pages"),
    (0xFFFFFFF0079802A4, "after_first_pmap_steal"),
    (0xFFFFFFF0079803F4, "after_pmap_startup"),
    (0xFFFFFFF0079804C8, "before_ml_get_boot_mem_size"),
    (0xFFFFFFF0079804F4, "after_ml_get_boot_mem_size"),
]


def run(va, label):
    tag = f"vp_{va:x}"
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
    for va, label in SITES:
        run(va, label)


if __name__ == "__main__":
    main()
