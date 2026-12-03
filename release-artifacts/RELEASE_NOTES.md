# whyred XNU bring-up: stage 2 — hardware watchdog + deepest boot yet

**This is NOT a bootable iOS.** It is a reproducible debugging baseline: the furthest XNU early-boot ever reached on this device, with a hardware watchdog that automatically resets the board on a hang — so no human has to hold the power button during testing.

## How to use

```sh
fastboot boot whyred-stage2-20261202.img
```

- Do **not** flash the boot partition. Rebooting returns to stock Android; no data loss.
- Requires an unlocked bootloader and fastboot (power + volume-down).
- If XNU hangs, the board resets itself in ~32 s and returns to Android automatically.

## What works on hardware

| Stage | Status |
|---|---|
| whyred ABL accepts the image and jumps to it | ✅ standard ARM64 kernel prologue at `0x800` |
| Mu-Silicium UEFI + SimpleFbDxe framebuffer | ✅ 1080x2160x32 |
| UniXNU menu, payload FAT volume mounted, XNU boot entry visible | ✅ |
| DarwinBoot loads XNU (kernel + ADT + boot args) | ✅ |
| `arm64` MMU enable, `arm_init` (full), `machine_startup`, `machine_conf` | ✅ |
| `kernel_bootstrap` → `vm_mem_bootstrap` → `kernel_startup_initialize_upto` (full, up to `ret`) | ✅ |
| Boot past `_kernel_startup_initialize_upto` return | ❌ currently hangs — under active investigation |

This is substantially deeper than the previous release, which stopped inside `arm_init`.

## New in this release

1. **Hardware watchdog in BootShim** — armed at `0x17817000` (APSS WDT, 32768 Hz, ~32 s bite) in the physical-address stage before the kernel takes over. A hung kernel now resets itself; hundreds of test boots ran unattended with zero manual power-button presses.
2. **Five early-boot hangs identified and patched**:
   - `ml_parse_cpu_topology` / `ml_get_boot_cpu_number` (CPU topology KVA issue) — bypassed.
   - `cpu_init` — hard hang, bypassed (later `processor_bootstrap` re-initializes CPUs).
   - `serial=3` boot argument — early `kprintf` / `drain_uart_sync` with no UART, removed from boot args.
   - Early console initialization block in `arm_init` — nop'd.
   - `_kprintf` inside `kernel_startup_initialize_upto` — nop'd.
3. **`serial=3` removed** from `unixnu.toml` boot arguments (identity-preserving, same-size replacement).
4. **Reproducible binary-patching toolchain**: `probe-round.py`, `install-wdt-shim.py`, `sweep-*.py` — all edits are binary patches to an already-built `kernel.macho`; no full XNU rebuild needed.

## Known issue / current frontier

`_kernel_startup_initialize_upto` (`0xFFFFFFF007962324`) executes through its `ret` (`0xFFFFFFF00796256C`, confirmed by probe), but the instruction immediately after the call site (`0xFFFFFFF0079801D0`) is never reached. Suspected corrupted link register (`x30`) / stack frame across the return. This is the active debugging target.

There is still a long path to a desktop: IOKit, drivers, `launchd`/userspace, SpringBoard. For reference, the closest community port (clover, same-generation SDM660) needed ~280 additional iterations from this point to approach the Apple logo; we can reuse its findings but the order of magnitude stands.

## Checksum

```
108f2e282479d425bb9a35cbb769b00bd86d704ce4ee2a3a105d8b21049d0f14  whyred-stage2-20261202.img
```

---

# whyred XNU 启动进度：阶段二 —— 硬件看门狗 + 史上最深启动位置

**这还不是可以启动的 iOS。** 这是一个可复现的调试基线：本机 XNU 早期启动迄今到达的最深位置，并且带硬件看门狗——一旦死机就自动复位，测试期间不需要人工按电源键。

## 用法

```sh
fastboot boot whyred-stage2-20261202.img
```

- **不要刷 boot 分区**。重启即回原厂 Android，数据无损。
- 需要解锁 BL 并进入 fastboot（电源 + 音量下）。
- 若 XNU 死机，板子会在约 32 秒后自行复位并回到 Android。

## 真机上已打通的环节

| 环节 | 状态 |
|---|---|
| whyred ABL 接受镜像并跳转（`0x800` 处标准 ARM64 序言） | ✅ |
| Mu-Silicium UEFI + SimpleFbDxe 出画面 | ✅ 1080x2160x32 |
| UniXNU 菜单、payload FAT 卷挂载、XNU 启动项可见 | ✅ |
| DarwinBoot 装载 XNU（内核 + ADT + boot-args） | ✅ |
| `arm64` MMU 开启、`arm_init` 全程、`machine_startup`、`machine_conf` | ✅ |
| `kernel_bootstrap` → `vm_mem_bootstrap` → `kernel_startup_initialize_upto` 全程到 `ret` | ✅ |
| 越过 `_kernel_startup_initialize_upto` 返回之后 | ❌ 当前卡点，正在定位 |

相比上一个版本（停在 `arm_init` 内部），这一版深入了一大截。

## 本版新增

1. **BootShim 里的硬件看门狗** —— 在内核接管前的物理地址阶段武装 `0x17817000`（APSS WDT，32768 Hz，约 32 秒 bite）。内核死机后自行复位；数百轮测试全程无人值守，零次人工按电源键。
2. **定位并修补了 5 处早期死机点**：
   - `ml_parse_cpu_topology` / `ml_get_boot_cpu_number`（CPU 拓扑 KVA 问题）—— 绕过。
   - `cpu_init` —— 硬死机，绕过（后续 `processor_bootstrap` 会重新初始化 CPU）。
   - `serial=3` 启动参数 —— 早期 `kprintf` / `drain_uart_sync` 但 UART 未就绪，已从 boot-args 移除。
   - `arm_init` 内的早期 console 初始化段 —— nop。
   - `kernel_startup_initialize_upto` 内的 `_kprintf` —— nop。
3. **从 `unixnu.toml` 移除 `serial=3`**（等长替换，结构不变）。
4. **可复现的二进制补丁工具链**：`probe-round.py`、`install-wdt-shim.py`、`sweep-*.py` —— 全部是对已编好 `kernel.macho` 的二进制改写，无需重新编译整个 XNU。

## 已知问题 / 当前前沿

`_kernel_startup_initialize_upto`（`0xFFFFFFF007962324`）已完整执行到 `ret`（`0xFFFFFFF00796256C`，探针确认），但调用点之后的下一条指令（`0xFFFFFFF0079801D0`）始终到不了。怀疑返回时链接寄存器 `x30` / 栈帧被破坏。这是当前正在攻克的靶点。

距离真正的桌面还有很长的路：IOKit、驱动、`launchd`/用户态、SpringBoard。参考最接近的社区移植（clover，同代 SDM660），从当前位置还需约 280 轮才能接近苹果图标；我们可以复用其成果，但数量级不变。

## 校验

```
108f2e282479d425bb9a35cbb769b00bd86d704ce4ee2a3a105d8b21049d0f14  whyred-stage2-20261202.img
```
