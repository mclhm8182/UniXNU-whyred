#!/usr/bin/env python3
"""生成「值编码 cave」：读 [ADDR]，等待 (val>>24) 秒后 PSCI 复位。
时间线读数 = (val>>24) + 22 秒（Android 启动），据此反推 val ≈ (读数-22)<<24。
复用 cave2.bin 已验证的计时器读(d53be021)与复位尾(52800120/72b08000/aa1f03e*/d4000003)。
用法: mkvaluecave.py <ADDR_HEX> <OUT_BIN>
"""
import struct
import sys

# cave2.bin 已验证常量
MRS_CNTVCT_X1 = 0xD53BE021   # mrs x1, cntvct_el0
RESET_TAIL = [
    0x52800120,  # movz w0, #0x9
    0x72B08000,  # movk w0, #0x8000, lsl#16  -> w0=0x80000009 (PSCI SYSTEM_RESET)
    0xAA1F03E1,  # mov x1, xzr
    0xAA1F03E2,  # mov x2, xzr
    0xAA1F03E3,  # mov x3, xzr
    0xD4000003,  # smc #0
    0xD503205F,  # dsb sy
    0x17FFFFFF,  # b .   (self)
]


def movz(rd, imm16, hw=0):
    return 0xD2800000 | (hw << 21) | ((imm16 & 0xFFFF) << 5) | rd


def movk(rd, imm16, hw=0):
    return 0xF2800000 | (hw << 21) | ((imm16 & 0xFFFF) << 5) | rd


def main():
    addr = int(sys.argv[1], 0)   # 必须是完整 64 位内核 VA，如 0xFFFFFFF007175130
    out = sys.argv[2]
    shift = int(sys.argv[3]) if len(sys.argv) > 3 else 24   # 右移位数（决定等待秒数=val>>shift）
    c0 = addr & 0xFFFF
    c1 = (addr >> 16) & 0xFFFF
    c2 = (addr >> 32) & 0xFFFF
    c3 = (addr >> 48) & 0xFFFF
    lsr = 0xD3400000 | ((shift & 0x3F) << 16) | 0xFC00   # lsr x0, x0, #shift (ubfm immr=shift, imms=63)
    insns = [
        movz(0, c0),              # 0x00 movz x0, #bits[15:0]
        movk(0, c1, hw=1),        # 0x04 movk x0, #bits[31:16], lsl#16
        movk(0, c2, hw=2),        # 0x08 movk x0, #bits[47:32], lsl#32
        movk(0, c3, hw=3),        # 0x0c movk x0, #bits[63:48], lsl#48  -> x0=完整VA
        0xF9400000,               # 0x10 ldr x0, [x0]     x0=[VA]
        lsr,                      # 0x14 lsr x0, x0, #shift  x0=val>>shift (seconds)
        movz(2, 0xF800),          # 0x18 movz x2, #0xF800
        movk(2, 0x0124, hw=1),    # 0x1c movk x2, #0x0124, lsl#16 -> x2=19200000
        0x9B027C02,               # 0x20 mul x2, x0, x2   x2=sec*FREQ (ticks)
        MRS_CNTVCT_X1,            # 0x24 mrs x1, cntvct_el0
        0x8B020022,               # 0x28 add x2, x1, x2   deadline
        MRS_CNTVCT_X1,            # 0x2c mrs x1, cntvct_el0  (loop)
        0xEB02003F,               # 0x30 cmp x1, x2
        0x54FFFFA3,               # 0x34 b.lo 0x2c        (offset -8, 复用cave2字节)
    ] + RESET_TAIL
    blob = b"".join(struct.pack("<I", w) for w in insns)
    with open(out, "wb") as f:
        f.write(blob)
    print(f"addr={addr:#018x} chunks=[{c0:#06x},{c1:#06x},{c2:#06x},{c3:#06x}]  {len(insns)} insns, {len(blob)} bytes")
    for i in range(0, len(blob), 4):
        w = struct.unpack("<I", blob[i:i + 4])[0]
        print(f"  {i:02x}: {w:08x}")


if __name__ == "__main__":
    main()
