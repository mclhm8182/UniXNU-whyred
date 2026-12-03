# whyred XNU bring-up: milestone 2026-12-03 — volume detection restored, menu + logo working

**This is NOT a bootable iOS yet.** This is a debug/preview build with the boot volume detection fully restored (the UniXNU menu correctly finds the FAT payload, lists the XNU boot entry, and loads the kernel). The Apple boot logo lights up on screen. The XNU kernel still stops in early memory bring-up (the `_pmap_enter` mapping step) before reaching the display driver or the iOS home screen.

## What's new / fixed since the previous release

- **Boot volume detection fully restored**: `blk 1 disk 1 vol 1 ldr 1 sig EB3C904D st 0` — the FAT payload volume is mounted, the config file `unixnu.toml` is read, and the `UniXNU / xnu` boot entry is listed and selectable. This was broken by a wrong baseline file (FAT boot sector signature `EB58904D` instead of `EB3C904D`); the root cause was a file-version mix-up during cleanup, now corrected.
- **Apple boot logo on screen** (visible milestone): clean white apple silhouette drawn by the bootloader before branching to the kernel — the same way iOS iBoot shows its boot logo.
- **Logo refined**: leaf vein removed, size reduced to better match the official boot logo.
- **Test color bars removed**: the kernel-entry probe stripes (blue = MMU-off entry, magenta = before MMU enable) that were corrupting kernel globals have been cleanly removed (the kernel entry and MMU-enable instructions are restored to their originals, making the probe caves unreachable).
- **Menu**: UniXNU menu renders correctly with boot entries, key hints, and config display.

## How to use

```sh
fastboot boot whyred-milestone-20261203.img
```

- Do **not** flash the boot partition. Rebooting returns to stock Android; no data loss.
- Requires an unlocked bootloader and fastboot (power + volume-down).
- A hardware watchdog is armed: if XNU hangs, the board resets itself in ~32 s and returns to Android automatically.

## Current status (honest)

| Area | Status |
|------|--------|
| UEFI / Project Silicium boot | works |
| UniXNU menu (config + boot entry) | **works (restored)** |
| Boot volume detection (FAT mount) | **works (restored)** |
| Apple boot logo on screen | **works** |
| XNU early boot (CPU / timers) | reaches |
| XNU memory bring-up (page allocator) | allocator gives pages |
| XNU memory mapping (`_pmap_enter`) | **stuck here** |
| Display driver / kernel logo | not reached |
| iOS home screen | not reached |

The kernel's physical page allocator hands out pages, but `_pmap_enter` (the virtual-to-physical mapping step) returns an error, causing the mapping loop to fail. This is being investigated as the next milestone.

## Reproducibility

- `fastboot boot` only; no partition is modified.
- Deterministic: the watchdog guarantees a return to Android on any hang.

---

# whyred XNU 移植：里程碑 2026-12-03 —— 卷检测恢复，菜单+Logo 正常

**这还不是可启动的 iOS。** 这是一个调试/预览版本：启动卷检测已完全恢复（UniXNU 菜单正确找到 FAT payload、列出 XNU 启动项、加载内核）。苹果开机动画在屏幕上点亮。XNU 内核仍停在早期内存初始化（`_pmap_enter` 映射步骤），还没到显示驱动或 iOS 桌面。

## 相比上一版的新增/修复

- **启动卷检测完全恢复**：`blk 1 disk 1 vol 1 ldr 1 sig EB3C904D st 0`——FAT payload 卷挂载成功、配置文件 `unixnu.toml` 读取正常、`UniXNU / xnu` 启动项列出并可选。之前因基线文件版本错误（FAT 引导扇区签名 `EB58904D` 而非 `EB3C904D`）导致卷扫描失败，根因已修正。
- **屏幕苹果开机动画**（可见里程碑）：引导程序在跳转内核前画出干净的白色苹果剪影——和 iOS iBoot 显示开机 Logo 的方式一致。
- **Logo 美化**：去掉叶脉、缩小尺寸，更接近官方开机 Logo。
- **去除测试色条**：内核入口探针色带（蓝=MMU 关闭入口、品红=开 MMU 前）会污染内核全局，已干净移除（内核入口和 MMU 开启指令还原为原始指令，探针 cave 不可达）。
- **菜单**：UniXNU 菜单正确显示启动项、按键提示、配置信息。

## 如何使用

```sh
fastboot boot whyred-milestone-20261203.img
```

- **不要**刷写 boot 分区。重启回到原厂安卓，不丢数据。
- 需要已解锁的 bootloader 和 fastboot（电源 + 音量下）。
- 已启用硬件看门狗：若 XNU 挂起，约 32 秒后自动复位回安卓——测试时无需长按电源键。

## 当前状态（诚实）

| 部分 | 状态 |
|------|------|
| UEFI / Project Silicium 启动 | 正常 |
| UniXNU 菜单（配置+启动项） | **正常（已恢复）** |
| 启动卷检测（FAT 挂载） | **正常（已恢复）** |
| 屏幕苹果开机动画 | **正常** |
| XNU 早期启动（CPU/定时器） | 能到达 |
| XNU 内存初始化（页分配器） | 分配器能发页 |
| XNU 内存映射（`_pmap_enter`） | **卡在这里** |
| 显示驱动 / 内核 Logo | 未到达 |
| iOS 桌面 | 未到达 |

内核的物理页分配器能发页，但 `_pmap_enter`（虚实映射步骤）返回错误，导致映射循环失败。这是下一个里程碑的攻关目标。

## 可复现性

- 仅 `fastboot boot`，不修改任何分区。
- 确定性：看门狗保证任何挂起都会回到安卓。
