# 关键补丁集与地址备忘

> 2026-12-03 记录。这些补丁集是在真机上逐步调通的，**务必完整保留**。

## 测试基底文件

| 文件 | 说明 |
|------|------|
| `/tmp/kernel-fix1.macho` | 已修补的内核 Mach-O |
| `/tmp/shim-wdt.bin` | WDT shim（自动复位） |
| `/tmp/pub-noserial.img` | 基础镜像（无 serial） |
| `probe-round.py` | 单次真机探针工具 |
| `sweep-std.py` | 批量扫描工具（COMMON 补丁集内置） |

## 核心补丁集

### 1. gVirtBase 提前设置洞穴（最关键修复）

**问题**：`_pmap_virtual_region` 在 `_pmap_startup` 中读 `gVirtBase`(0x7164110) 作 VA 基址，
但 `_arm_vm_init`（唯一写 gVirtBase 的函数）在 `_pmap_startup` 之后才运行。
`_const_boot_args` 被 NOP 掉的 memcpy 填充，导致 gVirtBase 永远是 0，pmap_enter 返回 1。

**修复**：恢复 memcpy + 洞穴在 memcpy 返回后立即设置全局变量。

```bash
# memcpy 恢复（原被 NOP）+ 洞穴跳转
--patch 0xFFFFFFF00798B428:0x94017BC2    # bl memcpy
--patch 0xFFFFFFF00798B42C:0x17E92391    # b → cave @ 0x73D4270

# 洞穴 @ 0x73D4270：x20 = _const_boot_args (0x7163850)
# 读 _const_boot_args->VirtualBase/PhysicalBase，写入 gVirtBase/gPhysBase/PAGE_SHIFT_CONST
# 然后恢复原 adrp x8, 0x7163000，返回 0x798B430
--patch 0xFFFFFFF0073D4270:0xf9400689    # ldr x9, [x20, #0x8]    ; VirtualBase
--patch 0xFFFFFFF0073D4274:0xd288220a    # movz x10, #0x4110
--patch 0xFFFFFFF0073D4278:0xf2a0e2ca    # movk x10, #0x0716, lsl 16
--patch 0xFFFFFFF0073D427C:0xf2dffe0a    # movk x10, #0xFFF0, lsl 32
--patch 0xFFFFFFF0073D4280:0xf2ffffea    # movk x10, #0xFFFF, lsl 48  ; x10 = &gVirtBase
--patch 0xFFFFFFF0073D4284:0xf9000149    # str x9, [x10]
--patch 0xFFFFFFF0073D4288:0xf9400a89    # ldr x9, [x20, #0x10]   ; PhysicalBase
--patch 0xFFFFFFF0073D428C:0xd288200a    # movz x10, #0x4100
--patch 0xFFFFFFF0073D4290:0xf2a0e2ca    # movk x10, #0x0716, lsl 16
--patch 0xFFFFFFF0073D4294:0xf2dffe0a    # movk x10, #0xFFF0, lsl 32
--patch 0xFFFFFFF0073D4298:0xf2ffffea    # movk x10, #0xFFFF, lsl 48  ; x10 = &gPhysBase
--patch 0xFFFFFFF0073D429C:0xf9000149    # str x9, [x10]
--patch 0xFFFFFFF0073D42A0:0xd288230a    # movz x10, #0x4118
--patch 0xFFFFFFF0073D42A4:0xf2a0e2ca    # movk x10, #0x0716, lsl 16
--patch 0xFFFFFFF0073D42A8:0xf2dffe0a    # movk x10, #0xFFF0, lsl 32
--patch 0xFFFFFFF0073D42AC:0xf2ffffea    # movk x10, #0xFFFF, lsl 48  ; x10 = &PAGE_SHIFT
--patch 0xFFFFFFF0073D42B0:0xd2800189    # mov x9, #12 (4K)
--patch 0xFFFFFFF0073D42B4:0xb9000149    # str w9, [x10]
--patch 0xFFFFFFF0073D42B8:0xd2860008    # movz x8, #0x3000
--patch 0xFFFFFFF0073D42BC:0xf2a0e2c8    # movk x8, #0x0716, lsl 16
--patch 0xFFFFFFF0073D42C0:0xf2dffe08    # movk x8, #0xFFF0, lsl 32
--patch 0xFFFFFFF0073D42C4:0xf2ffffe8    # movk x8, #0xFFFF, lsl 48  ; x8 = 0x7163000
--patch 0xFFFFFFF0073D42C8:0x1416dc5a    # b 0x798B430
```

### 2. ret→b 覆盖为 ret

**问题**：`_kernel_startup_initialize_upto` 有两个调用场景，ret→b 只修了一个破坏另一个。
- `_kernel_startup_bootstrap` 尾调用 → 应返回 0x798B57C (arm_init)
- `_vm_page_bootstrap` 的 `bl` → 应返回 0x79801D0

```bash
--patch 0xFFFFFFF007962438:0xD65F03C0    # ret1 → ret (原 b 0x79801D0)
--patch 0xFFFFFFF00796256C:0xD65F03C0    # ret2 → ret (原 b 0x79801D0)
```

### 3. native-4k-bootstrap-capacity (_initialize_ram_ranges)

```bash
--patch 0xFFFFFFF0073B6464:0xd0ffed68
--patch 0xFFFFFFF0073B6468:0x52800189
--patch 0xFFFFFFF0073B646C:0xB9011909
--patch 0xFFFFFFF0073B6470:0xf0ffede8
--patch 0xFFFFFFF0073B6474:0xD2B00009
--patch 0xFFFFFFF0073B6478:0xF9009909
--patch 0xFFFFFFF0073B647C:0xD2B0000A
--patch 0xFFFFFFF0073B6480:0xF2C0002A
--patch 0xFFFFFFF0073B6484:0xF900010A
--patch 0xFFFFFFF0073B6488:0xd00039e8
--patch 0xFFFFFFF0073B648C:0x52A00209
--patch 0xFFFFFFF0073B6490:0xB900C509
--patch 0xFFFFFFF0073B6494:0x52800029
--patch 0xFFFFFFF0073B6498:0x39030109
--patch 0xFFFFFFF0073B649C:0x14000011
```

### 4. 基础补丁（sweep-std.py COMMON 内置）

```bash
--shim /tmp/shim-wdt.bin
--base /tmp/pub-noserial.img
--nop 0xFFFFFFF00798B4E0:0xFFFFFFF00798B4E4    # NOP _ml_get_boot_cpu_number
--patch 0xFFFFFFF0073DCFF0:0x52800000          # mov w0, #0
--patch 0xFFFFFFF0073DCFF4:0xD65F03C0          # ret
--patch 0xFFFFFFF0073CC418:0xD65F03C0          # ret
--nop 0xFFFFFFF00798B6CC:0xFFFFFFF00798B7DC    # NOP 硬件初始化块(0x110字节)
--nop 0xFFFFFFF007962418:0xFFFFFFF00796241C    # NOP kprintf
--sentinel 0
--timeout 90
```

注意：sweep-std.py 的 COMMON 里还有 ret→b (`--patch 0x7962438:0x14007766` / `--patch 0x796256C:0x14007719`)，
**需要在 EXTRA_PATCHES 中覆盖为 ret**，否则 `_machine_startup` 不可达。

### 5. cpu_data 单 CPU 旁路（2026-12-03 13:34 修复验证）

```bash
--patch 0xFFFFFFF00798AC20:0xD503201F    # NOP b.ne → 强制走 cpu_count==1 旁路
```

**问题**：`cpu_data_startup_init`（initialize_upto(5) 唯一卡点）里
`cpu_count = [0x71753C4]`（拓扑结构 +0x4）异常（疑 0）→ `size = x22 × (count-1)` 溢出成天文数字
→ `bzero(stolen_ptr, 巨大size)` 永远走不完（WDT 73-74s）。`_pmap_steal_memory` 本身正常返回。
**修法**：NOP 0x798AC20 的 `b.ne`，强制走 cpu_count==1 分支（跳过 steal+bzero，存 -0x400000001 哨兵）。
单 CPU 旁路足够推进 bring-up；根治方案是补全 ml_parse_cpu_topology 填好 0x71753C4。
**验证**：全量 4 个 level-5 条目下 initialize_upto(5) 正常返回（探针 33.91s）。

## 关键地址

| 符号 | 地址 | 说明 |
|------|------|------|
| `_arm_init` | 0xFFFFFFF00798AE9C | 内核主初始化入口 |
| `_kernel_startup_bootstrap` | 0xFFFFFFF007962268 | 尾调 `_kernel_startup_initialize_upto(3)` |
| `_kernel_startup_initialize_upto` | 0xFFFFFFF007962324 | 初始化调度循环 |
| `_vm_page_bootstrap` | 0xFFFFFFF00797FA70 | 内存子系统 |
| `_pmap_steal_memory_internal` | 0xFFFFFFF0073790C0 | 页表建立循环 |
| `_pmap_enter` | 0xFFFFFFF0073B4DF0 | 单页映射 |
| `_pmap_startup` | 0xFFFFFFF0073788F0 | pmap 初始化 |
| `_arm_vm_init` | 0xFFFFFFF0073D0968 | 设 gVirtBase/gPhysBase |
| `gVirtBase` | 0xFFFFFFF007164110 | VA 基址 |
| `gPhysBase` | 0xFFFFFFF007164100 | PA 基址 |
| `PAGE_SHIFT_CONST` | 0xFFFFFFF007164118 | 4K=12 |
| `_const_boot_args` | 0xFFFFFFF007163850 | boot_args 副本 |
| `_memcpy` | 0xFFFFFFF0079EA330 | |
| `_machine_startup` | 0xFFFFFFF0073DC12C | 调 `_machine_conf` + 尾调 `_kernel_bootstrap` |
| `_machine_conf` | 0xFFFFFFF0073DBEC0 | CPU 拓扑配置（疑似 crash） |
| `_kernel_bootstrap` | 0xFFFFFFF0072A897C | 内核引导主函数 |

## boot_args 结构

| 偏移 | 字段 |
|------|------|
| +0x00 | Revision |
| +0x08 | VirtualBase |
| +0x10 | PhysicalBase |
| +0x18 | MemorySize |
| +0x2D0 | (被 _start_first_cpu 读取) |

## 已验证到达的里程碑

| 地址 | 标签 | 时间 |
|------|------|------|
| 0x7379280 | loop_exit (pmap_enter 返回 0) | 33.2s |
| 0x798B57C | after_startup_bootstrap | 34.0s |
| 0x798B68C | after_arm_vm_init | 34.5s |
| 0x798B6B4 | after_init_upto4 | 33.5s |
| 0x798B7E4 | after_idle_init | 34.6s |
| 0x798B814 | after_cpu_timebase | 33.9s |
| 0x798B8A0 | after_early_random | 34.3s |
| 0x798B8BC | machine_startup_call | 34.6s |
| 0x73DC12C | machine_startup_entry | 34.4s |

## 当前问题

~~`_machine_conf` (0x73DBEC0) 疑似 crash~~ **已排除（2026-12-03 13:00 实测）**：
- `_ml_get_topology_info` (0x73DC244) 只有 `adrp+add+ret` 三条指令，返回静态指针 0xFFFFFFF0071753C0，不可能崩
- 探针 0x73DBEE8（`bl _ml_get_topology_info` 返回后）命中 +33.46s
- 探针 0x72A897C（`_kernel_bootstrap` 入口）命中 +34.92s —— **`_machine_conf` 完整走完**

**新卡点：`_vm_page_bootstrap` (0x797FA70) 前半段或 `_kernel_startup_initialize_upto(5)`。**（13:00-13:16 二分）

**→ 13:44 更新：以上卡点全部攻破！** cpu_data 单 CPU 旁路（补丁 #5）后连锁全通：
initialize_upto(5) ✅ → vm_page_bootstrap 整段 ✅ → vm_mem_bootstrap 全链（含 init_upto 6/7）✅
→ init_upto(12) ✅ → sched_init/task_init/thread_init ✅ → kernel_bootstrap 尾段全通到
`load_context` ✅ → **首线程 `_kernel_bootstrap_thread` (0x79625B0) 已实际执行**（34.54s）。
当前在 `_kernel_bootstrap_thread` 体内推进（idle_thread_create → sched_startup → device_service_create → …），
目标 BSD init / rootfs 挂载（payload 卷暂无 rootfs，需补）。

已排除（同一 ret 配置、kernel-fix1 基底）：
- `_machine_conf` 全函数 ✅（含 `_ml_get_topology_info` = 3 指令静态指针函数）
- `_kernel_bootstrap` 入口 ✅（34.92s）、`printf`+`scale_setup` ✅（33.87s）
- ❌ 0x72A89EC（vm_mem_bootstrap 返回后）WDT 72.81s
- ❌ 0x7973140（vm_page_bootstrap 返回后）WDT 72.90s
- ❌ 0x79801D4（vm_page_bootstrap 内 initialize_upto(5) 返回后）WDT 73.36s

崩溃窗口 = `vm_page_bootstrap` 0x797FA70 ～ 0x79801D4：
`lck_mtx_init×3` → 内联段（~0x4E4，疑内存块迭代）→ `PE_parse_boot_argn×5` → `initialize_upto(5)`。
`vm_page_bootstrap` 调用序列（全）：lck_mtx_init×3 → PE_parse_boot_argn×5 → init_upto(5)@0x79801CC →
pmap_free_pages 循环 → printf → pmap_steal_memory_internal×2 → lck_spin_init → pmap_startup → … → ret。

⚠️ 今早"loop_exit (pmap_enter 返回 0) 0x7379280"里程碑可能是 ret→b 错误配置的越轨执行流
（ret→b 强制 initialize_upto 返回到 0x79801D0 = vm_page_bootstrap 中部），
**不能**当作 ret 配置下 vm_page_bootstrap 内部可达的证据。

探针方法：`probe-round.py --at VA:12` + sweep-std COMMON + EXTRA_PATCHES 覆盖 ret→b 为 ret。
命中 ≈ 33-35s；WDT hang ≈ 73s；`--sentinel 0`。

## 2026-12-03 下午战报（13:00-14:30，42 轮）

**里程碑 img**：`release-artifacts/whyred-milestone-thread-20261203.img`（SHA f3367b12…）
= kernel-fix1 + 补丁 #5 + 当前 FD。状态：kernel_bootstrap 全通到 load_context、首线程
`_kernel_bootstrap_thread` 已实际执行（34.54s 探针命中）。

**病根链（实锤）**：DT /cpus 解析坏 → 拓扑结构 `[0x71753C4]=cpu_count` 静态为 0 →
cpu_data 尺寸溢出（补丁 #5 旁路）→ 调度器 `choose_starting_pset`/runq 循环拿不到有效 pset。
今天 7 个卡点全是这一根的连锁。

**根治实验记录**：`--patch 0x71753C4:0x8`（cpu_count=8）+ 撤旁路 → 连 init_upto(5) 都过不去
（73.47s）——cpu_data 真实分配段（steal/bzero）还有雷（疑 steal 池不足返回 NULL）。
备用方向：count=8+保留旁路（只修调度器视角）/ 缩小分配尺寸 / 修 ADT 让 ml_parse_cpu_topology 真填值。

**唤醒链剥点记录**（全部在补丁 #5 配置下验证）：
sched_startup 不返回 → kernel_thread_start_priority 不返回 → thread_start/clear_wait ✅ →
thread_go ✅ → thread_unblock 全过 ✅（尾部 0x7298D14 有个原始内核自带的 NOP，疑 UniXNU 移植补丁）
→ thread_setrun 入口/钩子/sfi ✅ → 卡在公共入队尾段（choose_starting_pset + lck_ticket_lock 循环）。

**⚠️ 用户实测校正（14:26）**：当前版本屏幕只有 XNU 菜单，**Apple Logo 没有出现、按键无响应**。
历史：12-03 凌晨 stage3 适配过 logo（按键一直没适配），后来清理时文件版本搞混把菜单搞坏、
修复菜单后 logo 表现需重新核实（RELEASE_NOTES4 声称有 logo，以真机为准）。下一步：恢复 logo + 适配按键，
**严禁破坏现有菜单**（先备份 FD 再动）。logo 代码在 BootGraphicsLib / AppleLogo.h；
按键参考 Platforms/Samsung/*/KeypadDeviceLib 模式做 whyred 版。

## 2026-12-03 15:05 · logo 恢复 + 按键适配（用户校正后的专项修复）

**根因（用户指正后核实）**：
1. Apple Logo 消失 = `UniXNU/drivers/DarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c:1174`
   `// DrawAppleLogo ();  // 临时禁用测卷检测` —— 修卷检测时临时注释，忘了恢复（位图/绘制函数一直都在）。
2. 按键无响应 = `whyred.dsc` 里 KeypadDxe/KeypadDeviceDxe 被"暂停用(误报按键打断倒计时,待修)"注释掉；
   误报根源 = GPIO7 无上拉（浮空）+ 无去抖；且电源/音量下走 SPMI PON 从未实现（代码里硬编码 FALSE）。

**修复**（全部不碰菜单逻辑，菜单字符串/结构零改动）：
- DarwinBoot.c 恢复 `DrawAppleLogo()` 调用（一行）。
- KeypadDeviceLib.c 重写：40ms 时间去抖（消误报）+ GPIO7 读-改-写设输入上拉 +
  SPMI PON 有界只读（事务序列照抄 WhyredPower/native/PowerArb.h，sheng 真机验证过的
  "命令字→有界轮询 STATUS→读 RDATA0"；PPID=(sid<<8)|0x08，PM660 PON_RT_STS=0x810，
  bit0=电源 bit1=音量下，低有效；解析失败/读失败一律视为未按下，绝不写 PMIC）。
- whyred.dsc 启用 KeypadDxe + KeypadDeviceDxe；whyred.fdf 把两驱动加进 FDF 打包清单
  （教训：dsc [Components] 只编译，FDF 才决定进不进 FD——15:02 构建 FV 增大 20KB 证实打入）。

**FD 四项验证**：logo 位图 ✅ / 菜单字符串 ✅ / KeypadDxe ✅ / KeypadDeviceDxe ✅。
**测试镜像**：`release-artifacts/whyred-logo-keys-20261203.img`（SHA aee88bee…）= 新 FD + 首线程内核。
按键映射：音量上=↑ 音量下=↓ 电源=Enter(确认)；有输入设备时倒计时停用（等按键）。

## 2026-12-03 16:06 · 按键 vol_up 攻坚记录 + 一次翻车教训

**战果**：音量下/电源已修好（SPMI PON + 四重防幽灵：干净边沿/熔断器/极性自锁/取消连发），
真机验证可用；菜单一闪而过 = unixnu.toml `timeout = 0`，改 10-15 秒即好（纯配置）。

**vol_up 悬案**（截至 16:06 未决）：原厂 dtsi 权威定义 `gpios = <&pm660l_gpios 7 0x1>`（PM660L 的
PMIC GPIO7，不是 TLMM GPIO7——早期代码注释注错了，这是历史"音量上失灵+误报"的总根源）。
已试且无效：PMIC GPIO7 状态读（0xC608 bit0）、PON RT_STS bit2-7、TLMM GPIO7、极性自适应、
引脚复用修复。剩余理论：boot 留下的 APID 映射表无 0xC6 条目（读无门）/ PMIC GPIO 输入缓冲未使能
（需写 EN_CTL 类寄存器，dtsi: input-enable, bias-pull-up）。

**⚠️ 翻车教训（实验纪律）**：v7 尝试盲写 SPMI 仲裁器 APID 映射表（只填空闲槽）以登记 0xC6，
结果 FD 早期启动直接失败（菜单不出现、落回安卓）。原因疑为映射字格式猜错/触发仲裁器异常。
**新规：任何含寄存器写入的实验，先在离线模型/静态推演里验证格式，不得直接上真机。**
回滚：keys-v3（菜单+两键版）已恢复；映射盲写代码已注释撤除。

## 2026-12-03 16:55 · vol_up 挂起收官（10 轮后封存）

**最终状态**：菜单(10s) ✅ / Logo ✅ / 音量下+电源 ✅ / **音量上 ⏸ 挂起**。回滚 v8 为当前按键版。

**已穷尽的读路径（全无信号）**：TLMM GPIO7、PMIC GPIO7(0xC608)、PON RT_STS bit2-7、
0xC0-0xCF 全家只读扫射（含 0xC600/0xC700 编号之争）、极性自适应、四重防幽灵。
**写路径两次翻车**：v7 盲写 APID 映射表、v9 全家配置写 → 均导致 FD 早期启动失败（落回安卓）。
16:06 的"禁止盲写"教训升级为"**写入实验需所有权预检**"：内核驱动写前查 write_ee（APID 写属主），
不属本 EE 直接拒写；我们缺这一步，未授权写命令疑把仲裁器卡死。这是未来重启 vol_up 的正确姿势
（SpmiWrite8 公式已存 Release keys-v8 的源码快照）。

**诊断设计教训**：合成按键暗号的计时应从"菜单显示"起算而非驱动加载，否则观察窗口对不上。

**下一步**：回内核主线（调度入队最后一环 → 进 iOS）。
