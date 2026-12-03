#!/usr/bin/env python3
"""生成「寄存器值编码 cave」：入口时 x0=待测值，等待 (x0 & 0xFF) 秒后 PSCI 复位。
时间线读数 ≈ (val & 0xFF) + 22 秒（Android 启动）。用于直接读出寄存器返回值。
用法: mkregcave.py <OUT_BIN> [mask_hex]   mask 默认 0xFF
"""
import struct
import sys

MRS_CNTVCT_X1 = 0xD53BE021   # mrs x1, cntvct_el0
RESET_TAIL = [
    0x52800120,  # movz w0, #0x9
    0x72B08000,  # movk w0, #0x8000, lsl#16 -> 0x80000009 (PSCI SYSTEM_RESET)
    0xAA1F03E1,  # mov x1, xzr
    0xAA1F03E2,  # mov x2, xzr
    0xAA1F03E3,  # mov x3, xzr
    0xD4000003,  # smc #0
    0xD503205F,  # dsb sy
    0x17FFFFFF,  # b .  (self)
]


def movz(rd, imm16, hw=0):
    return 0xD2800000 | (hw << 21) | ((imm16 & 0xFFFF) << 5) | rd


def movk(rd, imm16, hw=0):
    return 0xF2800000 | (hw << 21) | ((imm16 & 0xFFFF) << 5) | rd


def main():
    out = sys.argv[1]
    mask = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0xFF
    # AArch64 逻辑立即数编码（简化：只支持 0xFF / 0xFFFF / 0x3 / 0xF 等常见掩码）
    if mask == 0xFF:
        and_insn = 0x53001C00   # uxtb w0, w0  (等价 and w0,w0,#0xFF 且清高位)
    elif mask == 0x1F:
        and_insn = 0x53001C00   # uxtb 足够，调用方用 shift 控制
    else:
        # 通用：ubfx x0, x0, #0, #n  n=bitlen(mask)
        bits = mask.bit_length()
        # UBFM Xd,Xn,#0,#(bits-1) = 0xD3400000 | ((bits-1)<<16) | 0x3E0 | Rd
        and_insn = 0xD3400000 | ((bits - 1) << 16) | (0 << 16) | 0x3E0
        # 修正: ubfm immr=0 imms=bits-1 -> (immr<<16)|(imms<<10)
        and_insn = 0xD3400000 | (0 << 16) | ((bits - 1) << 10) | 0x3E0

    insns = [
        and_insn,                 # 0x00  x0 = x0 & mask
        movz(2, 0xF800),          # 0x04  x2 = 19200000
        movk(2, 0x0124, hw=1),    # 0x08
        0x9B027C02,               # 0x0c  mul x2, x0, x2   ticks
        MRS_CNTVCT_X1,            # 0x10  mrs x1, cntvct_el0
        0x8B020022,               # 0x14  add x2, x1, x2   deadline
        0xD5033FDF,               # 0x18  isb sy  (loop target, 同 cave2 结构)
        MRS_CNTVCT_X1,            # 0x1c  mrs x1
        0xEB02003F,               # 0x20  cmp x1, x2
        0x54FFFFA3,               # 0x24  b.lo 0x18  (imm19=-3, 与 cave2 已验证编码一致)
    ] + RESET_TAIL
    blob = b"".join(struct.pack("<I", w) for w in insns)
    with open(out, "wb") as f:
        f.write(blob)
    print(f"regcave -> {out}  mask={mask:#x}  {len(insns)} insns, {len(blob)} bytes")
    for i in range(0, len(blob), 4):
        w = struct.unpack("<I", blob[i:i + 4])[0]
        print(f"  {i:02x}: {w:08x}")


if __name__ == "__main__":
    main()
