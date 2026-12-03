# whyred × UniXNU 项目长期备忘

## 项目目标
红米 Note 5 Pro（whyred/SDM636/2GB）点亮 UniXNU（XNU/iOS）。2026-12-03 时 XNU 真机已到 `_machine_startup`，卡 `_machine_conf`。

## 不变的硬约束
- 安全红线：只 `fastboot boot`，绝不 flash 分区、不格式化 userdata。
- 本机编不了 XNU（缺 iig）；推进靠对 kernel.macho 二进制改写 + 延时探针（2-3 分钟/轮）。
- 镜像配方（pack-whyred.py，勿随意改）：kernel=gzip(shim+FD+DTB)+EvolutionX 15.4MB extra 尾巴（缺了 ABL 不跳转）；header_version=0（v1 出不了 ABL）；code0=b+0x800；0x800 处标准 ARM64 序言（ABL 校验点）；FAT 签名必须 EB3C904D。
- 补丁集与关键地址全在 `docs/patch-sets.md`（gVirtBase 洞穴是最关键修复）。

## 文件等价关系（SHA 证实）
- `pub-noserial.img` ≡ `whyred-stage2-20261202.img`（探针基底）。
- `firmware-image/evolutionx-boot.img` = 原厂 EvolutionX boot 备份（47fdaabd…，救砖用）。

## GitHub 布局（mclhm8182/UniXNU-whyred）
- main = 设备仓 fork + CI 历史（package.yml 可全量构建，需 secret UNIXNU_UNIQUE_CHIP_ID）。
- workspace-20261203 分支 = 工作区快照（文档+脚本）；Release 同名 tag 放大二进制。
- 大二进制一律走 Release 资产，不进 git（git 大传输曾 502）。

## 磁盘管理约定（用户明确要求）
- 文件多了或磁盘快满时：临时搬一部分重要文件到**手机下载文件夹**（adb 推送，whyred 868790bd）。
- 必须先在 /sdcard/Download/ 下**新建专有项目文件夹**（/sdcard/Download/UniXNU-whyred/）再放，不散放。
- 本机磁盘常年紧张（曾到 1.8GB）；大目录：.build-out 559M、uefi-whyred 720M、tools 151M。
- 手机锁屏 PIN **1994**（用户明确授权记忆，用于 adb 自解锁）。
  解锁方法：`adb shell input keyevent 82`（亮屏）→ `input swipe 540 1800 540 600`（上滑）→
  `input text 1994` → `input keyevent 66`（确认）。开机后 CE 存储锁定时必须解锁一次才能写 /sdcard。
- **救砖/探针基底不许搬走**：evolutionx-boot.img（救砖，手机坏时也要能用）、pub-noserial.img=stage2（探针基底）、kernel-fix1.macho（突破内核）。

## 2026-12-03 下午（侧线+交接）
- 稳定版 Release `auto-boot-20261203`：菜单10s自动进内核/Logo/音量下+电源；vol_up 挂起（=PM660L GPIO7，只读穷尽无信号，写入需 write_ee 属主预检——两次盲写翻车的教训）
- 倒计时曾被合成诊断按键打断（任意键停倒计时）；dsc 只编译、FDF 才打包；fat16 只能同尺寸原地改
- 交接入口：根目录 HANDOFF.md。
- 2026-12-03 晚：入队循环/插入尾段全通（47-56 轮），病灶=runq 槽位 TAILQ 头零初始化缺自环，第 57 轮条件初始化洞穴修复验证 ✅。当前刀口=0x7296250 互斥循环→processor_enqueue 返回；里程碑探针 0x72A0F5C（_sched_init_thread=调度交接铁证）。二分链见 docs/patch-sets.md。
