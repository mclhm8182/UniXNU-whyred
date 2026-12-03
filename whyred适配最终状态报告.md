# whyred(Redmi Note 5 Pro)UniXNU 适配 —— 最终状态报告

日期:2026-11-30

---

## 一句话结论

**从"设备仓从未构建成功"推进到了"镜像构建成功、真机 fastboot 接受并执行、但内核在 SEC/PEI 极早期(亚 0.3 秒)崩溃重启"。** 硬件验证这一级还差最后一步:需要 UART 串口日志定位崩溃点。这是当前唯一的技术瓶颈。

---

## 1. 已取得的成果(确定的)

### 1.1 构建链路:从 0 到完全跑通

fork:`mclhm8182/UniXNU-whyred`(main 分支)

修复了 6 个导致 whyred 从未成功构建的真实配置错误:

| # | 提交 | 问题 → 修复 |
|---|---|---|
| 1 | `e3c72d30` / `935b0436` | 缺 `CONFIG_XNU_BUILD_ARCHIVES=y` 和 archives 列表(corecrypto×2、ArmDT、ArmCpu、AES、pthread)→ 内核链接缺符号。补上后内核成功链接。 |
| 2 | `317db3a1` | mockfs 在无存储驱动时多余且导致链接未定义符号 → 关闭(console-only 点亮不需要)。 |
| 3 | `573933e7` | profile 里 kernel 路径写 `.noctf`,但 xnu-8796 只产出 `.unstripped` → 改正。 |
| 4 | `68e60e0d` | iOS16 kernelcache 私有符号 `_vfs_getvfs_with_vfsops` 导致 prelink 失败 → 首个点亮用 `--skip-prelink`(native-only kernel,符合"先点亮再进系统"的渐进路线)。 |
| 5 | `183b40cd` / `c7b51a89` | 固件 DEBUG 目标在真机 DXE 资源耗尽 → 改 `--target RELEASE`;配套修 RELEASE 下 Sec.c 的 DebugLib 链接。 |
| 6 | `064f8904` / `24913694` | boot.img 头几何对齐成功设备:tags_offset=0x100、base=0x80000000、kernel_offset=0x80000(kernel_addr=**0x80080000**,与 whyred NOTES.md 真机实测一致)。 |

最终成功构建:**run `46373405260`,`conclusion: success`**。
镜像:`Mu-whyred.img`,25,669,632 字节(24.5 MB),SHA256 `13920eef36b6a87f4f632592da4245f9baba8ed1fa362f4b9f7543da5c809abd`。
Release:`mu-whyred-46373405260`。

### 1.2 真机链路:确认镜像被执行

手机:Xiaomi Redmi Note 5 Pro(whyred),序列号 `868790bd`,USB 直连,adb/fastboot 均可访问,bootloader 已解锁。

**关键证据(高频监控捕捉)**:`fastboot boot` 后,`fastboot devices` 里的设备**短暂消失了一瞬(<0.3 秒)又回来**。这证明镜像不是"没跑",而是:

```
bootloader 接受镜像 → 跳转执行 BootShim/UEFI → 在 SEC/PEI 极早期崩溃 → 瞬间重启回 fastboot
```

在此之前用 3 秒间隔轮询一直误判为"镜像没执行",这是方法论错误,不是结论错误。

### 1.3 基础设施:下载通道打通

新建 `dump-image.yml` workflow:把 Release 镜像切成 900KB 块,base64 后提交到 `image-dump` 分支的 `image-chunks/`。本地用 git blob API 逐块读取(`.content` 需**双重 base64 解码**)重组,已验证 SHA 完全匹配。以后每次构建都能自动取镜像,不需要用户介入下载。

### 1.4 真机信息(已读取)

- Android ID:`d5904ea4354f8508`
- serialno:`868790bd`,soc_id:`345`(SDM636)
- 当前镜像用的是样例 seed `0636`;**这不影响引导**(ADT 身份与 trust cache 用同一 seed 自洽生成,不参与刷写校验),只影响"镜像显示为哪台设备",不是当前瓶颈。

---

## 2. 已排除的假设(都验证过,症状不变)

| 假设 | 依据 | 验证结果 |
|---|---|---|
| 内核 archive 缺失 / mockfs 链接错误 | 前几轮日志 | ❌ 已修复,内核成功链接(18.4 MB `.unstripped`) |
| kernel 路径 `.noctf` vs `.unstripped` | xnu-8796 不产 `.noctf` | ❌ 已修复,prelink 路径正确 |
| prelink 符号缺失 | `_vfs_getvfs_with_vfsops` | ❌ 用 `--skip-prelink` 绕过,首阶段不需要 |
| 固件 DEBUG 导致 DXE 资源耗尽 | enchilada/apollo 真机记录 | ❌ 改 RELEASE 后症状不变 |
| ramdisk 192 MiB 过大 | enchilada 实测 192→20 MiB | ❌ 改 24 MiB 后症状不变 |
| tags_offset 默认值让 ABL 走错 | apollo 原话"tags at 0x1e00000 makes ABL boot Android" | ❌ 改 0x100 后症状不变 |
| kernel 加载地址错误 | whyred NOTES.md 实测 0x80080000 | ❌ 改对后症状不变 |
| BootShim ARM64 header 结构错误 | 需符合标准 Image header | ❌ 验证正确(magic@0x38,text_offset=0x9fc00000,image_size=0x3000c0) |
| panic screen 没注入 | board.toml `panic_screen=true` | ❌ 日志确认 `patch-xnu-entry-probe.py --panic-screen` 已执行 |
| 镜像下载/解压损坏 | SHA 与构建日志比对 | ❌ 逐字节一致,镜像完好 |

**规律**:改任何上层配置,症状完全不变(瞬间重启回 fastboot)。这说明瓶颈在**硬件初始化最底层**,不是配置问题。

---

## 3. 为什么到了技术边界

崩溃发生在 **SEC/PEI 最早期**,证据:

1. 崩溃时间 <0.3 秒(高频监控)
2. 屏幕完全无输出(panic screen 需要 XNU 启动后才画,轮不到)
3. bootloader `getvar` 无 reset reason
4. 所有镜像配置变量都排除

这个阶段的失败(汇编入口、cache/MMU 初始化、DRAM 训练、FD 搬运)必须看 UART 日志才能定位停在哪条指令。nuwa 设备有几乎相同的症状("header v1 never left the bootloader"),它靠 header v4 + vendor_boot 分区解决——但 v4 需要独立的 `vendor_boot.img` 且去掉加载地址字段,与 whyred 的 BootShim 架构冲突,不能照搬。

**继续盲改没有意义**:没有日志,任何修改都无法验证是否命中,每轮还要 13 分钟构建。

---

## 4. 下一步(唯一有效路径)

### 需要:一根 USB-TTL 串口线(¥10-20,CH340/CP2102)

### 接线

| USB-TTL | whyred 主板 |
|---|---|
| RX | UART2 TX(测试点,社区拆机图可查,基址 `0x0c170000`) |
| TX | 不接(只抓输出) |
| GND | GND(共地) |

### 抓日志

Mac 上:

```sh
cu -l /dev/tty.usbserial-* -s 115200
# 或
screen /dev/tty.usbserial-* 115200
```

然后我执行 `fastboot boot`,把 UART 输出发我。有了第一行日志,我能定位 SEC 崩溃点并针对性修复。

### 参考

- `点亮指南.md` 第 7 节:UART2 抓日志的完整说明
- 项目 README:UART2 `0x0c170000`,115200 8n1
- clover 成功经验:全程靠屏幕 panic screen + UART 日志推进,同为高通平台

---

## 5. 文件与状态

- **工作区**:`/Users/tom/WorkBuddy/2026-11-14-16-47-55/`
- **fork**:`mclhm8182/UniXNU-whyred`
- **最新成功镜像**:`firmware-image/v4.img`(SHA `13920eef...`)
- **用户下载目录**:`~/Downloads/Mu-whyred*.img`、`Mu-whyred.zip`
- **完整调试记录**:`.workbuddy/memory/2026-11-14.md`

---

## 6. 给未来的自己/接手者

1. 手机连接:`868790bd` USB 直连,adb/fastboot 都能用,`fastboot boot` 前先 `fastboot reboot bootloader` 清状态(不清会 `0x50` 认证失败)。
2. 自动下载镜像:触发 `dump-image` workflow → 从 `image-dump` 分支读 `image-chunks/` → blob API 内容**双重 base64 解码** → 校验 MANIFEST 的 SHA。
3. 检测镜像是否执行:用 **0.3 秒间隔**轮询 `fastboot devices`,3 秒会错过瞬间重启窗口。
4. 判断"进菜单"标准:boot 后 `fastboot devices` 持续为 0(设备不再回 fastboot)。
5. 所有配置改动都基于真机实测/成功设备对照,不要因为"症状没变"就回退——它们修的是真实存在的问题,只是不是当前瓶颈。
6. 下一个真正的突破口必须是 UART 日志,不要再盲改配置。
