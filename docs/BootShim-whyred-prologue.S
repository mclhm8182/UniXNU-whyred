_Head:
  b     _Start
  nop

#if REQUIRES_KERNEL_HEADER == 1
_StackBase:
  .quad 0x80000
_StackSize:
  .quad IMAGE_SIZE
  .quad 0
  .quad 0
  .quad 0
  .quad 0
  .ascii "ARM\x64"
  .long 0
#endif

_Start:
  /* Mimic a standard ARM64 kernel prologue (stp x29,x30 / mov x29,sp /
     sub sp,sp,#N) so a bootloader that pattern-matches stext accepts it. */
  stp   x29, x30, [sp, #-16]!
  mov   x29, sp
  sub   sp, sp, #0x40

  /* EARLIEST marker: paint white at 0x9D400000 */
  ldr   x11, =0x9D400000
  mov   w12, #0xFFFF
  movk  w12, #0xFFFF, lsl #16
  mov   x13, #0x8000
1:
  str   w12, [x11], #4
  subs  x13, x13, #1
  b.ne  1b
  dsb   sy

  adr   x4, _Payload
  ldr   x5, =FD_BASE
  cmp   x4, x5
  beq   _Entry
  ldr   x6, =COPY_SIZE

_CopyLoop:
  ldp   x2, x3, [x4], #16
  stp   x2, x3, [x5], #16
  subs  x6, x6, #16
  b.ne  _CopyLoop
  ldr   x5, =FD_BASE

_Entry:
  dsb   sy
  mrs   x9, ctr_el0
  ubfx  x9, x9, #16, #4
  mov   x10, #4
  lsl   x9, x10, x9
  sub   x10, x9, #1
  bic   x8, x5, x10
  ldr   x7, =COPY_SIZE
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
  ldr   x0, =DTB_ADDR
  br    x5

_Dead:
  b     _Dead

.text
.ltorg
.align 4

_Payload:
