_Head:
  b     _Start
  nop

#if REQUIRES_KERNEL_HEADER == 1
_StackBase:
  .quad 0x80000
_StackSize:
  .quad FD_SIZE + (_Payload - _Head)
  .quad 0
  .quad 0
  .quad 0
  .quad 0
  .ascii "ARM\x64"
  .long 0
  .space 0x7C0, 0
#endif

_Start:
  stp   x29, x30, [sp, #-16]!
  mov   x29, sp
  sub   sp, sp, #0x40

  adr   x4, _Payload
  ldr   x5, =FD_BASE
  cmp   x4, x5
  beq   _CopyDtb
  ldr   x6, =FD_SIZE

_CopyLoop:
  ldp   x2, x3, [x4], #16
  stp   x2, x3, [x5], #16
  subs  x6, x6, #16
  b.ne  _CopyLoop

_CopyDtb:
  adr   x4, _Payload
  ldr   x10, =FD_SIZE
  add   x4, x4, x10
  ldr   x5, =FD_BASE + FD_SIZE
  mov   x6, #0x4000
_DtbLoop:
  ldp   x2, x3, [x4], #16
  stp   x2, x3, [x5], #16
  subs  x6, x6, #16
  b.ne  _DtbLoop
  dsb   sy

  //
  // Probe which DRAM addresses are readable at this stage by painting one
  // coloured stripe per candidate address. A fault stops the boot, so the
  // stripes that did appear tell us where the mapping stops.
  //
  mov   x17, #0                 // stripe index
  ldr   x11, =0x81000000        // candidate address
  ldr   x18, =0x88000000        // last candidate
_Probe:
  ldr   w2, [x11]
  cmp   w2, wzr
  beq   _ProbeOk
  mov   w2, #0x1
_ProbeOk:
  // stripe colour = index+1 (encoded as a repeating 0x00 pattern)
  ldr   x19, =0x9D402000
  add   x20, x19, x17
  mov   x21, #0x400
  mov   w22, #0x01010101
  add   w22, w22, w17
1:
  str   w22, [x20], #4
  subs  x21, x21, #1
  b.ne  1b
  movz  x23, #0x0000
  movk  x23, #0x0100, lsl #16
  add   x11, x11, x23
  add   x17, x17, #0x1000
  cmp   x11, x18
  b.lo  _Probe

  // survived every probe: halt with all stripes drawn
  mov   x17, #0x800
2:
  wfi
  b     2b

_GoUefi:
  ldr   x5, =FD_BASE
  mrs   x9, ctr_el0
  ubfx  x9, x9, #16, #4
  mov   x10, #4
  lsl   x9, x10, x9
  sub   x10, x9, #1
  bic   x8, x5, x10
  ldr   x7, =FD_SIZE
  add   x7, x5, x7

_CleanLoop:
  dc    cvac, x8
  add   x8, x8, x9
  cmp   x8, x7
  b.lo  _CleanLoop
  dsb   sy
  ic    iallu
  dsb   sy
  isb

  ldr   x0, =FD_BASE + FD_SIZE
  br    x5

_Dead:
  b     _Dead

.text
.ltorg
.align 4

_Payload:
