#!/usr/bin/env python3
"""扫描 kernel_startup_initialize_upto 内部。WDT自动复位。"""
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
SITES = [
    (0xFFFFFFF007962324, "startup_init_entry"),
    (0xFFFFFFF0079623CC, "after_kprintf_1"),
    (0xFFFFFFF0079623EC, "after_startup_log_1"),
    (0xFFFFFFF007962418, "after_startup_log_2"),
    (0xFFFFFFF007962450, "after_kprintf_2"),
    (0xFFFFFFF007962478, "after_Assert"),
    (0xFFFFFFF0079624A4, "after_SecureDTLookup_1"),
    (0xFFFFFFF0079624C0, "after_SecureDTLookup_2"),
]


def run(va, label):
    tag = f"su_{va:x}"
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
