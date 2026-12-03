# 用 GitHub Actions 完成 whyred 的 iOS 镜像构建

> 结论:**可以,而且这是当前最优路径。** GitHub 的 `macos-26` runner 预装完整 Xcode,
> 正好补上本机缺的 `iig` 工具(DriverKit 头文件生成器)——那是我在本地卡住的唯一硬依赖。

## 为什么这条路能成

| 本地沙箱的障碍 | GitHub Actions |
| --- | --- |
| 缺完整 Xcode → 缺 `iig` → installhdrs 失败 | `macos-26` runner 自带完整 Xcode ✅ |
| brew 被沙箱挡,cmake/ninja/dtc 装不上 | workflow 里 `brew install dtc llvm lld cmake mtools unifdef tcsh ipsw` ✅ |
| git 大传输返回 502 | GitHub 内部网络,无代理问题 ✅ |
| 内置盘只剩 1.8 GB | runner 有充足磁盘 ✅ |

`UniXNU-whyred` 仓库自带的 `.github/workflows/package.yml` 就是为此设计的:
拉三个仓(设备仓 / UniXNU 主仓固定 pin / uefi-whyred 固件)→ 装工具 → 校验补丁 →
`package.sh` 完整构建 → 把 `Mu-whyred.img` 作为 artifact 上传(**保留 1 天**)。

## 已完成

- ✅ Fork 到你的账号:**https://github.com/mclhm8182/UniXNU-whyred**
- ✅ 确认 fork 里的 `package.yml` 完整(7252 字节)
- ✅ 确认你已登录 GitHub(`mclhm8182`,token 有 `repo` + `workflow` 权限)
- ✅ secrets 当前为空,待设置

## 待完成(需要你的真机 chip ID)

workflow 强制要求仓库 secret **`UNIXNU_UNIQUE_CHIP_ID`**(1–16 位非零十六进制),
它会被烧进镜像,决定该镜像属于哪台设备。workflow 注释明确:
"the run's artifacts belong to one device alone: download them, then delete the run."

### 1. 读取你的 whyred chip ID(在手机上二选一)

```sh
# 已 root / adb 可用:
adb shell "cat /sys/devices/soc0/serial_number"

# 或进 fastboot 模式,电脑上运行:
fastboot getvar serialno
```

### 2. 设置 secret(我会在你给出 ID 后执行)

```sh
gh secret set UNIXNU_UNIQUE_CHIP_ID --repo mclhm8182/UniXNU-whyred --body "<你的hex值>"
```

### 3. 触发构建

```sh
gh workflow run package --repo mclhm8182/UniXNU-whyred --ref main
# 或用 API(workflow 刚建好时 API 更可靠):
gh api -X POST repos/mclhm8182/UniXNU-whyred/actions/workflows/package.yml/dispatches \
  -f ref=main
```

### 4. 监控构建(约 30–60 分钟)

```sh
gh run list --repo mclhm8182/UniXNU-whyred --workflow package --limit 1
gh run watch <run-id> --repo mclhm8182/UniXNU-whyred
```

### 5. 下载镜像

```sh
gh run download <run-id> --repo mclhm8182/UniXNU-whyred -n Mu-whyred
# 得到 Mu-whyred.img(= boot.img:BootShim + UEFI FD + DTB + payload)
```

下载后**删除该 run**(workflow 注释要求,避免绑定其他设备):
```sh
gh api -X DELETE repos/mclhm8182/UniXNU-whyred/actions/runs/<run-id>
```

### 6. 上机(只 boot,不 flash)

```sh
fastboot boot Mu-whyred.img
```
抓 UART2 日志(`0x0c170000`, 115200 8n1),发回社区。

## 预期风险

- workflow 历史上**从未成功链接出内核**(卡过 `kpc_pc_capture`),但已在 porting.toml 里修过补丁;
  GitHub runner 的 Xcode 版本可能与本地不同,可能遇到新的编译/链接错误。
- 失败时 workflow 会上传 `build-logs` artifact(含 `package.log` 和内核日志)并做错误注解。
  **把日志发我**,我对照 clover 的 xnu-8796 可用补丁帮你定位。

## 安全

- 只在你自己的 fork 里操作,不动上游 `N1709/UniXNU-whyred`
- secret 是加密的,不会出现在日志里
- 镜像烧进你的真机 chip ID,专机专用
