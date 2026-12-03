# whyred XNU bring-up: stage 3 — Apple logo lit, visible boot milestones

**This is NOT a bootable iOS yet.** It is a reproducible debug/preview build: the Apple boot logo now lights up on screen (a real visual milestone), with the loader-to-kernel handoff verified. The XNU kernel still stops in early memory bring-up (the physical page allocator / pmap mapping) before reaching the display driver or the iOS home screen.

## What's new since stage 2 / What's new in stage 3

- **Apple boot logo lights up** (visible milestone): the bootloader draws a clean white apple silhouette on the framebuffer before branching to the kernel — the same way iOS iBoot shows its boot logo. Verified on hardware.
- **Logo refined**: leaf vein / interior artifacts removed, size reduced (~14% of screen height) to better match the official boot logo.
- **Test color bars removed**: the kernel-entry probe stripes (blue = MMU-off entry, magenta = before MMU enable) were diagnostic markers for a step that has passed; they are now stripped so the boot screen is clean.
- **boot-args root fix (in progress)**: `DarwinBoot` now reports the real DRAM window (`PhysicalBase = 0x80000000`, `MemorySize = 4 GiB`) to the kernel instead of the kernel load address + a 2 GiB guess, so XNU's memory bookkeeping sees the true RAM layout.
- **Menu**: a fixed countdown is wired in (interactions still being validated; the menu is not the goal).

## How to use

```sh
fastboot boot whyred-stage3-20261202.img
```

- Do **not** flash the boot partition. Rebooting returns to stock Android; no data loss.
- Requires an unlocked bootloader and fastboot (power + volume-down).
- A hardware watchdog is armed: if XNU hangs, the board resets itself in ~32 s and returns to Android automatically — no need to hold the power button during testing.

## Current status (honest)

| Area | Status |
|------|--------|
| UEFI / Project Silicium boot | works |
| UniXNU menu | renders (interaction/countdown still being validated) |
| Apple boot logo on screen | **works (new)** |
| XNU early boot (CPU / timers) | reaches |
| XNU memory bring-up (page allocator / pmap) | **stuck here** |
| Display driver / Apple logo from kernel | not reached |
| iOS home screen | not reached |

The kernel's physical page allocator hands out pages, but `pmap_enter` rejects the mapping because a block of kernel globals (`physBase`, `page_shift`, the kernel `pmap` pointer, the RAM range) is still uninitialized — the boot-args / `pmap_bootstrap` propagation chain is broken at this level. This is a deep, multi-layer issue in porting XNU to unsupported hardware; each layer is being peeled back one probe at a time.

## Reproducibility

- `fastboot boot` only; no partition is modified.
- Deterministic: the watchdog guarantees a return to Android on any hang.

---

# whyred XNU 移植：阶段 3 —— 苹果图标点亮，可见启动里程碑

**这还不是可启动的 iOS。** 这是一个可复现的调试/预览版本：苹果开机动画（Logo）现在能在屏幕上点亮（真实可见里程碑），引导到内核的交接已验证。XNU 内核仍停在早期内存初始化（物理页分配器 / pmap 映射），还没到显示驱动或 iOS 桌面。

## 相比阶段 2 的新增内容

- **苹果开机动画点亮**（可见里程碑）：引导程序在跳转内核前往显存画出干净的白色苹果剪影——和 iOS iBoot 显示开机 Logo 的方式一致。真机已验证。
- **Logo 美化**：去掉叶脉/内部杂线、缩小到约 14% 屏高，更接近官方开机 Logo。
- **去除测试色条**：内核入口探针色带（蓝=MMU 关闭入口、品红=开 MMU 前）是某个已通过步骤的诊断标记，现已移除，启动画面干净。
- **boot-args 根治（进行中）**：`DarwinBoot` 现在向内核上报真实 DRAM 窗口（`PhysicalBase = 0x80000000`、`MemorySize = 4 GiB`），而不是内核加载地址 + 2 GiB 猜测，让 XNU 的内存记账看到真实内存布局。
- **菜单**：已接入固定倒计时（交互仍在验证；菜单不是目标）。

## 如何使用

```sh
fastboot boot whyred-stage3-20261202.img
```

- **不要**刷写 boot 分区。重启回到原厂安卓，不丢数据。
- 需要已解锁的 bootloader 和 fastboot（电源 + 音量下）。
- 已启用硬件看门狗：若 XNU 挂起，约 32 秒后自动复位回安卓——测试时无需长按电源键。

## 当前状态（诚实）

| 部分 | 状态 |
|------|------|
| UEFI / Project Silicium 启动 | 正常 |
| UniXNU 菜单 | 能显示（交互/倒计时仍在验证） |
| 屏幕苹果开机动画 | **正常（新增）** |
| XNU 早期启动（CPU / 定时器） | 能到达 |
| XNU 内存初始化（页分配 / pmap） | **卡在这里** |
| 显示驱动 / 内核画 Logo | 未到达 |
| iOS 桌面 | 未到达 |

内核的物理页分配器能发页，但 `pmap_enter` 拒绝映射——因为一片内核全局（`physBase`、`page_shift`、内核 `pmap` 指针、RAM 范围）仍未初始化：boot-args / `pmap_bootstrap` 的传播链在这一层断了。这是把 XNU 移植到不支持硬件的深层、多层问题；正在用探针逐层剥开。

## 可复现性

- 仅 `fastboot boot`，不修改任何分区。
- 确定性：看门狗保证任何挂起都会回到安卓。
