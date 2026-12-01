# 🎉 whyred 成功进入 UniXNU 菜单(真机验证)

**日期**: 2026-12-01
**设备**: Xiaomi Redmi Note 5 Pro (whyred), SDM636
**结果**: UEFI 固件完整启动,UniXNU v0.1.0 菜单在真机屏幕正常显示

---

## 结论

**whyred 首次在真机上成功启动 Mu-Silicium UEFI 并进入 UniXNU 菜单。**

这是本仓库从「硬件启动 0%,从未上机」到「真机进菜单」的突破。

## 真机现象

- Project Silicium(UEFI)启动画面正常显示
- UniXNU v0.1.0 菜单完整渲染: `Return to firmware` / `Restart` / `Power off`
- 按键提示、倒计时正常工作
- 红字 `no boot entry found`(预期,见下文)

## 根因:ABL 校验内核入口的标准序言

**whyred 的 ABL 会校验 kernel 镜像 0x800 处是否为标准 ARM64 内核函数开头。**
不匹配就不把控制权交给内核(表现为:收下镜像、显示小米 logo 后卡住,代码一个字节都不执行)。

之前所有失败的镜像,BootShim 开头是 `adr` / `movz`,被 ABL 拒绝。

**修复方法**:让 BootShim 的代码以标准内核序言开头:

```asm
_Start:
  stp   x29, x30, [sp, #-16]!
  mov   x29, sp
  sub   sp, sp, #0x40
  /* ... 之后的 BootShim 逻辑 ... */
```

同时:
- `code0` = `b +0x800`(ARM64 boot 协议要求的 branch)
- 实际代码放在镜像 `0x800` 偏移处(标准 stext 位置)
- 前 `0x40-0x7FF` 为零保留区

加上这个序言后,ABL 立即接受并跳转执行。

## 不需要刷 boot 分区

**`fastboot boot` 可直接进菜单,不需要 cold flash。**

```sh
fastboot boot unixnu-boot-OK-序言版.img
```

这符合本仓库 README 的安全边界(`fastboot boot` only, never flash boot):
- boot 分区保持原厂,Android 正常使用
- 需要 UniXNU 时 `fastboot boot`
- 重启即回 Android,数据无损

> 注:调试期间曾临时冷刷 boot 验证,已通过刷回 ROM 内的原厂 boot.img 完全恢复。

## 当前状态与已知限制

镜像内的 payload 是完整的:
```
WHYREDESP:/EFI/UniXNU/
  Payloads/kernel.macho      (18.4 MB, XNU 内核)
  Payloads/kernel.macho.adt  (14 KB, Apple 设备树)
  unixnu.toml                (342 B, 定义 xnu 启动项)
```

但菜单显示 `no boot entry found` / `drivers 0 loaded`,原因:
**`UniXNURamDiskDxe` 需要从 DTB 的 `/chosen` 节点读 `linux,initrd-start` / `linux,initrd-end` 来定位 ramdisk。**
ABL 不会自动往我们附加的 DTB 里写这两个属性,所以 ramdisk 未被发布,菜单找不到启动项。

**下一步**:在 DTB 的 `/chosen` 写入正确的 initrd 地址(指向 ABL 加载 ramdisk 的位置),
使 `UniXNURamDiskDxe` 能发布 payload 卷,菜单即可列出 `UniXNU` 启动项并进入 iOS。

## 复现方法

1. 修改 `uefi-whyred/BootShim/BootShim.S`,在 `_Start` 开头加标准序言(见上)
2. 用本仓库的 `board.toml` 配置构建镜像,或直接使用本 release 附带的 `.img`
3. `fastboot boot <image>.img`

## 产物

- `unixnu-boot-OK-序言版.img`(39 MB):可在 whyred 上 `fastboot boot` 直接进 UniXNU 菜单
- `BootShim4-成功版.S`:成功的 BootShim 源码(含标准序言 + DTB/x0 传递)

## 致谢

基于 `N1709/uefi-whyred`(Mu-Silicium 固件)与 UniXNU 项目。
