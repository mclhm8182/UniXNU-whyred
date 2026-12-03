#!/usr/bin/env python3
"""无人值守扫描 vm_mem_bootstrap 内部子调用。WDT-shim 保证 hang 自动复位。
探针12s(命中~34s)；hang(WDT)~73s可区分。不需要人工按键。
"""
import re, subprocess, sys
from pathlib import Path

WS = Path("/Users/tom/WorkBuddy/2026-11-14-16-47-55")
SRC = "/tmp/kernel-fix1.macho"
SHIM = "/tmp/shim-wdt.bin"
COMMON = [
    "--shim", SHIM,
    "--base", "/tmp/pub-noserial.img",
    "--nop", "0xFFFFFFF00798B4E0:0xFFFFFFF00798B4E4",
    "--patch", "0xFFFFFFF0073DCFF0:0x52800000",
    "--patch", "0xFFFFFFF0073DCFF4:0xD65F03C0",
    "--patch", "0xFFFFFFF0073CC418:0xD65F03C0",
    "--nop", "0xFFFFFFF00798B6CC:0xFFFFFFF00798B7DC",
    "--sentinel", "0", "--timeout", "90",
]
# vm_mem_bootstrap 子调用返回后
SITES = [
    (0xFFFFFFF007973140, "after_vm_page_bootstrap"),
    (0xFFFFFFF007973150, "after_zone_bootstrap"),
    (0xFFFFFFF007973160, "after_vm_object_bootstrap"),
    (0xFFFFFFF007973174, "after_vm_map_init"),
    (0xFFFFFFF007973188, "after_kmem_init"),
]


def run(va, label):
    tag = f"vm_{va:x}"
    cmd = [sys.executable, str(WS / "probe-round.py"), "--src", SRC, "--tag", tag,
           "--at", f"{va:#x}:12"] + COMMON
    print(f"\n=== {label} @ {va:#x} ===", flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=170)
    except subprocess.TimeoutExpired:
        print(f"  {label}: 探测超时", flush=True); return None
    out = p.stdout + p.stderr
    m = re.search(r"RESULT:\s*.*?\(\+([\d.]+)s from boot", out)
    if not m:
        print(f"  {label}: 无时间线", flush=True); return None
    sec = float(m.group(1))
    # 34s=探针命中(到达), 73s=WDT复位(死在此点之前)
    verdict = "到达 ✅" if sec < 50 else ("HANG-死在此之前 ❌" if sec > 60 else "?")
    print(f"  {label}: {sec:.1f}s -> {verdict}", flush=True)
    return sec


def main():
    for va, label in SITES:
        run(va, label)  # 不中断，全部测完（WDT自动复位，无需按键）


if __name__ == "__main__":
    main()
