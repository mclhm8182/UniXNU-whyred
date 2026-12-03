#!/usr/bin/env bash
# setup-whyred.sh — 在你自己的 Mac 上把 whyred 的 iOS boot.img 构建出来并临时引导
#
# 重要背景（2026-11-16 实测）：
#   - 设备仓 UniXNU-whyred 的离线校验 11 项全过（dtc/ADT/defconfig/status/tree/
#     13 驱动/存储/显示/触控/GPU host 测试/porting-record），设备仓本身是健康的。
#   - 真正的 boot.img 从未被成功构建过（项目 open work）。构建需要联网拉 9 个源码 +
#     6.17GB IPSW + 完整 Xcode 工具链，且历史上卡在 kpc_pc_capture 链接错误。
#   - 这一步必须在你自己的 Mac 原生终端跑：AI 沙箱里 git 协议被挡（fetch 返回 502）。
#
# 干什么：校验环境 →（按需）克隆/复用仓库 → 离线校验 → 联网 fetch + 构建打包 → 临时 boot
# 不干什么：【绝不】fastboot flash、绝不格式化 userdata。上机只用 `fastboot boot`。
#
# 用法：
#   bash setup-whyred.sh --verify   # 只校验环境 + 离线检查（不联网、不构建，最快）
#   bash setup-whyred.sh            # 完整：校验 + fetch + 构建 + 打包（数小时，数 GB）
#   bash setup-whyred.sh --boot     # 已有 boot.img 时，仅临时引导（需 USB + fastboot 模式）
set -euo pipefail

VERIFY=0
BOOT_ONLY=0
for a in "$@"; do
  case "$a" in
    --verify)  VERIFY=1 ;;
    --boot)    BOOT_ONLY=1 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "未知参数: $a" >&2; exit 2 ;;
  esac
done

WS=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
DEVICE="$WS/UniXNU-whyred"
UNIXNU="$WS/UniXNU"
UEFI="$WS/uefi-whyred"
TOOLS="$WS/tools"
export PATH="$TOOLS:$TOOLS/platform-tools:$PATH"

# 主仓 main 上的 deps 子模块会拉到上游已删除的 AppleKeyStoreState 修订，导致
# submodule update 失败；打包工作流固定用这个 pin。（重新 clone 时需要）
UNIXNU_PIN="b936519575e532872ad86456657bcb9cef9915df"
PROFILE="ios-16.7.16-20H392"
BOOTIMG_REL="out/whyred/$PROFILE/whyred/boot/boot.img"

step() { printf '\n\033[1;32m== %s ==\033[0m\n' "$1"; }
info() { printf '   %s\n' "$1"; }
warn() { printf '\033[1;33m!! %s\033[0m\n' "$1"; }
die()  { printf '\033[1;31mXX %s\033[0m\n' "$1" >&2; exit 1; }

# ==================== --boot：仅临时引导 ====================
if [ "$BOOT_ONLY" -eq 1 ]; then
  step "临时引导 boot.img（绝不 flash）"
  BOOTIMG="$DEVICE/$BOOTIMG_REL"
  [ -s "$BOOTIMG" ] || die "找不到 boot.img: $BOOTIMG（先跑完整构建）"
  command -v fastboot >/dev/null || die "缺 fastboot（在 $TOOLS/platform-tools）"
  echo "请确认手机已：解锁 bootloader + 备份数据 + 用数据线连接 + 处于 fastboot 模式"
  echo "（关机后按住 音量下+电源，或 adb reboot bootloader）"
  read -r -p "确认无误，输入 yes 继续: " ans
  [ "$ans" = "yes" ] || die "已取消"
  fastboot devices
  fastboot boot "$BOOTIMG"
  echo "已从镜像临时引导。重启手机即回到安卓。抓 UART2 日志(0x0c170000,115200 8n1)发回社区。"
  exit 0
fi

# ==================== 0. 环境检查 ====================
step "0. 环境检查"
command -v git >/dev/null      || die "需要 git"
command -v python3 >/dev/null  || die "需要 python3"
command -v clang >/dev/null    || die "需要 Xcode Command Line Tools: xcode-select --install"
xcode-select -p >/dev/null 2>&1 || warn "Xcode CLT 可能未安装"
[ -d "$DEVICE" ] || die "找不到设备仓 $DEVICE"
info "工作区: $WS"

# 工具：工作区已自带 dtc 和 platform-tools；缺失则提示
for t in dtc adb fastboot; do
  if command -v "$t" >/dev/null; then info "$t: $(command -v $t)"; else warn "缺 $t"; fi
done

# 磁盘预检：IPSW 6.17GB + XNU/edk2 源码 + 构建产物，建议 >= 40GB 可用
AVAIL=$(df -g "$WS" | awk 'NR==2 {print $4}')
info "可用磁盘: ${AVAIL} GB（建议 >= 40 GB：IPSW 6.2G + 源码 + 构建）"
if [ "${AVAIL:-0}" -lt 40 ]; then
  warn "磁盘可能不足，构建中途可能失败（尤其 IPSW 6.17GB 解压）"
fi

# ==================== 1. 仓库 ====================
step "1. 仓库状态"
for pair in "UniXNU:$UNIXNU" "设备仓:$DEVICE" "固件:$UEFI"; do
  name=${pair%%:*}; path=${pair#*:}
  if [ -d "$path/.git" ]; then info "$name: 已就位 (git)";
  elif [ -d "$path" ]; then info "$name: 已就位 (快照)";
  else
    if [ "$VERIFY" -eq 1 ]; then warn "$name 缺失（--verify 模式跳过克隆）"; continue; fi
    die "$name 缺失: $path"
  fi
done

# 如果主仓是 tarball 快照（无 .git），unixnu 工具仍需要 git 仓库来解析子模块
if [ -d "$UNIXNU" ] && [ ! -d "$UNIXNU/.git" ]; then
  step "1b. 主仓补 git 元数据（快照转 git，供 unixnu 使用）"
  ( cd "$UNIXNU" && git init -q && git config user.email local@whyred && git config user.name local \
      && git add -A >/dev/null 2>&1 && git commit -qm "local snapshot" ) || warn "补 git 失败"
fi
if [ -d "$DEVICE" ] && [ ! -d "$DEVICE/.git" ]; then
  ( cd "$DEVICE" && git init -q && git config user.email local@whyred && git config user.name local \
      && git add -A >/dev/null 2>&1 && git commit -qm "local snapshot" ) || true
fi

# 重新克隆的场合（仓库完全不存在时）
if [ ! -d "$UNIXNU" ] && [ "$VERIFY" -eq 0 ]; then
  step "克隆主仓（含 pin）"
  git clone --depth 1 https://github.com/UniXNU/UniXNU.git "$UNIXNU"
  git -C "$UNIXNU" fetch --depth 1 origin "$UNIXNU_PIN" && git -C "$UNIXNU" checkout "$UNIXNU_PIN" \
    || warn "pin checkout 失败，使用 main"
fi
if [ ! -d "$UEFI" ] && [ "$VERIFY" -eq 0 ]; then
  step "克隆固件仓"
  git clone --depth 1 https://github.com/N1709/uefi-whyred.git "$UEFI"
  git -C "$UEFI" submodule update --init --recursive 2>/dev/null || warn "固件子模块初始化失败"
fi

# ==================== 2. 离线校验 ====================
step "2. 离线校验 check-whyred.sh（已实测全绿）"
if [ -x "$DEVICE/scripts/check-whyred.sh" ]; then
  # 先清理 out 避免沙箱/工具的 mkdir 幂等问题（真机 Mac 上通常无需，但无害）
  rm -rf "$UNIXNU/out/whyred" 2>/dev/null || true
  ( cd "$DEVICE" && bash scripts/check-whyred.sh "$UNIXNU" ) \
    && info "离线校验通过" || die "离线校验失败（见上）"
else
  die "缺少 $DEVICE/scripts/check-whyred.sh"
fi

if [ "$VERIFY" -eq 1 ]; then
  step "校验完成（--verify 模式，未联网/未构建）"
  echo "设备仓健康。要构建镜像，在你 Mac 上跑: bash setup-whyred.sh"
  exit 0
fi

# ==================== 3. 构建 + 打包 ====================
step "3. 构建 boot.img（联网拉源码 + IPSW，数小时）"
echo "流程: deps(fetch 9 源码 + 6.17GB IPSW) → preflight → patches(58) → build(XNU) → pack → verify"
echo "已知风险: whyred 打包工作流历史上卡在 kpc_pc_capture 链接错误，可能失败。"
echo "         如失败，完整保留 package.log 发到 N1709/UniXNU-whyred 的 issue。"
echo "         不要把工作区里的 Mac 专用工具(dtc)当成问题——那是环境差异。"
cd "$DEVICE"
if scripts/package.sh --os "$PROFILE" --uefi "$UEFI"; then
  step "构建成功"
  BOOTIMG="$DEVICE/$BOOTIMG_REL"
  ls -lh "$BOOTIMG" 2>/dev/null || true
  echo "下一步（需 USB + fastboot 模式）：bash setup-whyred.sh --boot"
else
  die "构建失败。这是已知 open work，请把日志反馈社区，不要盲目改 board.toml。"
fi
