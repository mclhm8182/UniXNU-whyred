#!/usr/bin/env python3
"""在基线 BootShim.bin 的物理地址阶段插入 WDT 初始化，实现 hang 后自动复位。

- WDT 代码写到 header 零区 0x700（1920B 空闲，ABL 不执行）
- _Start(0x800) 第一条 stp x29,x30 改成 bl 0x700；WDT 代码开头补回该 stp 再 ret
- shim 总长度不变 (0x8b0)，不破坏 boot.img 结构
"""
import struct
import sys
from pathlib import Path

BASE = Path("/tmp/base-shim.bin")
OUT = Path("/tmp/shim-wdt.bin")
CODE = Path("/tmp/wdt-shim.bin").read_bytes()

CAVE = 0x700          # header 零区的代码位置
START = 0x800         # _Start
d = bytearray(BASE.read_bytes())
assert len(d) == 0x8B0, f"unexpected shim size {len(d):#x}"
assert set(d[CAVE:CAVE + len(CODE)]) == {0}, "cave not empty"

# 1. 写 WDT 代码
d[CAVE:CAVE + len(CODE)] = CODE
print(f"WDT code ({len(CODE)}B) at shim+{CAVE:#x}")

# 2. _Start -> bl 0x700 (offset from 0x800 = (0x700-0x800)/4 = -0x40)
bl = 0x94000000 | (((CAVE - START) // 4) & 0x03FFFFFF)
old = struct.unpack_from("<I", d, START)[0]
assert old == 0xA9BF7BFD, f"unexpected _Start insn {old:08x}"
struct.pack_into("<I", d, START, bl)
print(f"shim+{START:#x}: {old:08x} -> {bl:08x}")

OUT.write_bytes(d)
print(f"written {OUT} ({len(d)} bytes)")
