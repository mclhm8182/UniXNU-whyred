# whyred × UniXNU 项目交接文档（2026-12-03 17:10）

> 给接手 agent 的零上下文入口。项目：红米 Note 5 Pro（whyred/SDM636）点亮 UniXNU（XNU/iOS），
> 终极目标进 iOS 桌面。看完本文 + `docs/patch-sets.md` 即可续战。

## 一、铁律（用户明确要求，违反即翻车）
1. **只用 `fastboot boot` 临时引导，绝不 flash 分区**。镜像不落盘，重启即回安卓，无砖风险。
2. **不破坏现有可用功能**（用户原话："不要捡芝麻丢西瓜"）。每次构建后验证菜单/logo/按键仍在。
3. **任何 SPMI/寄存器写入实验禁止盲写**：必须先离线验证格式 + 查 APID 写属主（write_ee）。
   今天两次盲写（v7 映射表、v9 全家配置写）都导致 FD 早期启动失败（菜单消失落回安卓）。
4. 探针轮发车前**确认手机在 adb/fastboot**（停在 UEFI 菜单时够不着，轮次会 ABORT）。

## 二、当前已验证可用状态（镜像：Release `auto-boot-20261203`）
| 项 | 状态 |
|---|---|
| xnu 菜单 10 秒倒计时**自动选默认项进内核**（按键可打断） | ✅ 用户已验证 |
| Apple Logo（白苹果居中，真机照片验证 15:16） | ✅ |
| 音量下=↓、电源=Enter（四重防幽灵：干净边沿/熔断器/极性自锁/无连发） | ✅ |
| 音量上 | ⏸ 挂起（见第五节） |
| 内核进度 | ✅ 哈希+探针双重复验无损（见第三节） |

## 三、内核战线（主线接续点，最重要）
**战果链**（全部真机探针验证）：
```
machine_conf → kernel_bootstrap 全通 → load_context → 首线程 _kernel_bootstrap_thread 已执行
→ 唤醒链全通（clear_wait/thread_go/thread_unblock）→ thread_setrun 入队循环（当前刀口）
```
**病根链**：DT /cpus 解析坏 → `[0x71753C4] cpu_count=0` → cpu_data 尺寸溢出 + 调度器 pset 选择异常。
**当前配置**：`release-artifacts/kernel-fix1-20261203/kernel-fix1.macho`（SHA `351197bb…`，权威副本）+ 补丁 #5（`0x798AC20`→NOP 单 CPU 旁路）+
通用补丁集（见 probe-round.py 的默认参数）。

**当前刀口**：`thread_setrun` 的入队循环（0x7299024 起 4 迭代：blr x24 → choose_starting_pset →
lck_ticket_lock → blr x22）。已通：入口检查/调度钩子/sfi/choose_starting_pset/票据锁/blr x24 ✅；
到达 `0x7299060`（blr x22 入队调用点）✅ 34.36s。

**待判定（第 47 轮，已排未跑成）**：
```bash
cd ~/WorkBuddy/2026-11-14-16-47-55 && python3 probe-round.py --src release-artifacts/kernel-fix1-20261203/kernel-fix1.macho --tag enq_after_call \
  --at 0xFFFFFFF007299064:12 \
  --patch 0xFFFFFFF00798AC20:0xD503201F \
  --shim release-artifacts/kernel-fix1-20261203/shim-wdt.bin --base firmware-image/pub-noserial.img \
  --nop 0xFFFFFFF00798B4E0:0xFFFFFFF00798B4E4 \
  --patch 0xFFFFFFF0073DCFF0:0x52800000 --patch 0xFFFFFFF0073DCFF4:0xD65F03C0 \
  --patch 0xFFFFFFF0073CC418:0xD65F03C0 \
  --nop 0xFFFFFFF00798B6CC:0xFFFFFFF00798B7DC \
  --nop 0xFFFFFFF007962418:0xFFFFFFF00796241C \
  --patch 0xFFFFFFF007962438:0xD65F03C0 --patch 0xFFFFFFF00796256C:0xD65F03C0 \
  --sentinel 0 --timeout 90
```
- 命中（≈34s）→ 入队调用也过，继续二分循环后段
- WDT（≈73s）→ 挂在入队函数本体，拆 `blr x22` 的目标函数继续二分

**探针语义**：`--at ADDR:12` 在 ADDR 放探针（12 秒后复位）；命中≈34s / WDT≈73s；每轮约 2.5 分钟。
读产物 `RESULT` 行。`--patch VA:WORD` 打补丁、`--nop A:B` 区间 NOP。

**之后的路**：调度交接走通 → 首个调度周期 → 补 rootfs（payload 卷只有 kernel+ADT，
需 launchd/dyld 等，从 iOS 16.7.16 包解）→ launchd → 显示驱动 → 桌面。预计节点见
路线图（docs 里或会话中）：rootfs/launchd 1-2 天，显示驱动数天-周。

**未完成的根治实验**：`--patch 0x71753C4:0x8`（cpu_count=8）+ 撤旁路 → init_upto(5) 即挂
（73.47s，真实分配段有雷）。备用方向：count=8+保留旁路 / 缩小分配 / 修 ADT。见 patch-sets.md。

## 四、文件与资产清单
- **内核**：`/tmp/kernel-fix1.macho`（+ `release-artifacts/kernel-fix1-20261203/` 备份，SHA 一致）
- **活文档**：`docs/patch-sets.md`（全部补丁/战报/教训）、`docs/成果梳理-20261203.md`
- **FD 源码**：`uefi-whyred/`（`./build-fd.sh RELEASE` 一键构建，35 秒）——
  - Logo：`UniXNU/drivers/DarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c`（DrawAppleLogo 调用 1174 行）
  - 按键：`uefi-whyred/Platforms/Xiaomi/whyredPkg/Library/KeypadDeviceLib/KeypadDeviceLib.c`
  - 打包：`whyred.dsc`（编译）+ `whyred.fdf`（进 FD！两处都要）+ `Include/DXE.inc`
- **工具**：`probe-round.py`（探针轮）、`pack-whyred.py`（打镜像）、`fat16.py`（payload 改写，
  **只能原地同尺寸改写**）
- **GitHub Releases**（mclhm8182/UniXNU-whyred）：
  `auto-boot-20261203`（当前稳定版 img+源码）、`keys-v8-20261203`（SPMI 写通道源码快照）、
  `milestone-thread-20261203`（首线程里程碑+kernel-fix1）、`workspace-20261203`（文档+历史 img）
- **基础资源**：`firmware-image/`（pub-noserial.img 引导底座、pub_rd_noserial.img payload 底座、unixnu.toml、BootShim4-成功版.S、evolutionx-boot.img 救砖）
- **节点 img**（release-artifacts/）：auto-boot（最新稳定）、milestone-thread（内核首线程）、menu-logo（Logo）、keys-v8（按键）、keys-v3（回滚安全网）、stage2（历史）
- **手机**：whyred `868790bd`，锁屏 PIN `1994`（adb 解锁序列见 MEMORY.md）；项目备份曾放
  `/sdcard/Download/UniXNU-whyred/`（12-03 15:00 发现已消失，GitHub 是可靠备份）
- **unixnu.toml**（payload 内 `EFI/UniXNU/unixnu.toml`，359B）：`timeout = 10` 控制菜单倒计时

## 五、vol_up 挂起档案（将来重启读这段）
- 硬件真身：**PM660L GPIO7**（原厂 dtsi：`gpios = <&pm660l_gpios 7 0x1>`，外设地址 0xC600），
  **不是 TLMM GPIO7**（早期注释写错，是一切历史悬案的根源）
- 只读穷尽无信号：0xC6/0xC7/0xC0-0xCF 全扫、PON RT_STS bit2-7、TLMM GPIO7、极性自适应
- 写路径两次翻车（详见第三节铁律 3）
- **重启钥匙**：SpmiWrite8 写通道公式（v2v3: chnls+0x8000×apid；v5: chnls+0x10000×apid）已存
  `keys-v8` Release 源码快照；写前必查 APID 写属主（cnfg 表）；引脚配置序列（U-Boot qcom_pmic_gpio
  权威）：EN=0 → MODE=0x00 → PULL=0x00(上拉) → VIN=0 → EN=0x80，外设身份核验 TYPE@0x04==0x10
- SPMI 权威资料：`UniXNU-whyred/drivers/WhyredPower/native/{PowerArb.h,PowerRegs.h}`（sheng 真机
  验证的事务形状）、内核 spmi-pmic-arb.c 各版本通道公式（已抄录 patch-sets.md）

## 六、今日教训浓缩（新 agent 必读）
1. 写 SPMI 前必查 write_ee 属主；盲写 = 挂启动（两次实证）
2. 合成按键会**打断菜单倒计时**（菜单规则：任意按键停倒计时）——诊断码勿常驻
3. fat16.py 只能原地同尺寸改写（toml 改完要对齐字节数）
4. dsc 只管编译，**FDF 才决定进不进 FD**（首次按键驱动没生效就是这个坑）
5. 用户校正优先于文档记载（RELEASE_NOTES 说有 logo ≠ 真机有；以用户/真机为准）
6. 内核进度复验法：SHA 对 `351197bb…` + 探针 `0x7298FD0` 应命中 34s 左右

## 七、建议接续顺序
1. 跑第三节的第 47 轮命令（先 `adb devices` 确认在安卓）
2. 按判定结果二分入队函数 → 走通调度交接（预计 2-5 轮）
3. 补 rootfs 进 payload 卷 → 追 launchd
4. 有余力再：cpu_count=8 根治、vol_up 重启、内核调试色带清理（蓝/品红条在 __start，无害）

## 八、存储整理记录（17:20）
/tmp 项目临时文件已清理（13GB→627MB）；资源全部归位到工作目录（firmware-image/ 与
release-artifacts/）。注意：probe-round.py 产物仍写 /private/tmp/<tag>.img（用完可删）；
将来打包/探针一律引用工作目录路径（见第三节命令，已更新）。
