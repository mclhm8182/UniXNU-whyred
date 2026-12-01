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

  /* whyred's ABL only hands control to the kernel when stext sits at the
     standard 0x800 offset and starts with an ordinary AArch64 function
     prologue. Pad the header out so _Start lands on 0x800. */
  .space 0x7C0, 0
#endif

_Start:
  /* Standard ARM64 kernel prologue: the bootloader pattern-matches this. */
  stp   x29, x30, [sp, #-16]!
  mov   x29, sp
  sub   sp, sp, #0x40

  adr   x4, _Payload
  ldr   x5, =FD_BASE
  cmp   x4, x5
  beq   _Entry
  ldr   x6, =FD_SIZE

_CopyLoop:
  ldp   x2, x3, [x4], #16
  stp   x2, x3, [x5], #16
  subs  x6, x6, #16
  b.ne  _CopyLoop
  ldr   x5, =FD_BASE

_Entry:
  /* Publish the copied instructions before executing them. */
  dsb   sy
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
  /* x0 = device tree address (FD_BASE + FD_SIZE) */
  ldr   x0, =FD_BASE + FD_SIZE
  br    x5

_Dead:
  b     _Dead

.text
.ltorg
.align 4

_Payload:
