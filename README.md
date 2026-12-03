# whyred × UniXNU 工作区

在红米 Note 5 (whyred / SDM636) 上点亮 iOS（UniXNU 项目）的工作区。

> **📖 最新总览（成果 / 流程 / 参数 / 镜像清单）：[`成果梳理-20261203.md`](成果梳理-20261203.md)**（2026-12-03）

## 目录

| 路径 | 说明 |
| --- | --- |
| [`点亮就绪评估.md`](点亮就绪评估.md) | **先看这个**：2026-11-30 的 READY 判定 + clover 比对结论 + 上机清单 |
| [`点亮指南.md`](点亮指南.md) | 从零到点亮的分步实操指南 |
| [`setup-whyred.sh`](setup-whyred.sh) | 一键脚本：`--verify` 校验 / 默认构建 / `--boot` 临时引导 |
| [`UniXNU-whyred/`](UniXNU-whyred) | whyred 设备仓（完整快照，来自 `N1709/UniXNU-whyred`） |
| `UniXNU/` · `uefi-whyred/` | 主构建系统 + whyred 固件（已拉到工作区） |
| `tools/` | 自带 dtc + adb/fastboot（brew 被沙箱挡时编译/下载） |
| `UniXNU-clover-ref/` | clover 最新仓快照，**仅供参考、不参与构建** |
| `UniXNU-whyred/firmware/` | 固件提取工具（`extract-files.sh` + 清单） |
| `UniXNU-whyred/docs/` | 社区现状、硬件规格→组件映射 |

## 真实状态（重要）— 更新至 2026-12-03

**重大突破：XNU 内核已在 whyred 真机上跑到 `_machine_startup`，内存子系统完全打通！**

从最初的"boot.img 从未成功构建"到今天，已实现：
- ✅ ABL → BootShim → UniXNU UEFI → DarwinBoot 全引导链路
- ✅ 内核入口 `_start_first_cpu`（引导页表 + 开 MMU）
- ✅ `arm_init` 硬件初始化
- ✅ `vm_page_bootstrap` → `_pmap_startup` → `_pmap_steal_memory` → `_pmap_enter` **返回 0**
- ✅ `_arm_vm_init`（gVirtBase/gPhysBase 正确设置）
- ✅ `_machine_startup` 到达
- 🔄 `_machine_conf` / `_kernel_bootstrap`（疑似 crash，排查中）
- ❌ 内核调度器 / 任务系统
- ❌ iOS userspace (launchd)

参考机 小米平板6S Pro(SM8550) 与演示级 红米K90 Pro Max(SM8550) 为项目仅有的点亮先例。

## 当前判定（2026-12-03）

**内存子系统已打通，内核启动走到 `_machine_startup`。** 核心突破是 gVirtBase 提前设置
洞穴（memcpy 后立即写入 gVirtBase/gPhysBase/PAGE_SHIFT_CONST），解决了 `_pmap_startup`
需要 gVirtBase 但 `_arm_vm_init` 运行太晚的时序问题。详见 `docs/patch-sets.md`。

下一步：定位 `_machine_conf` / `_kernel_bootstrap` crash，推进内核调度器初始化。

## 安全红线

- 只用 `fastboot boot` 临时引导，**绝不 flash 任何分区，绝不格式化 userdata**。
- 解锁 bootloader 前务必备份数据。
