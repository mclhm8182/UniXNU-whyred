#!/bin/bash
# 恢复原厂 boot 分区(EvolutionX 12.4)
# 用法:手机进 fastboot 后,双击或终端执行 sh 恢复原厂boot.sh

set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
FB="$DIR/tools/platform-tools/fastboot"
IMG="$DIR/firmware-image/evolutionx-boot.img"

echo "=== 检查设备 ==="
if ! "$FB" devices | grep -q .; then
    echo "❌ 没检测到 fastboot 设备。"
    echo "   请:长按电源键 10-15 秒强制关机 → 按住 音量下+电源 → 出现 FASTBOOT → 插 USB"
    exit 1
fi
"$FB" devices

echo ""
echo "=== 校验恢复镜像 ==="
ls -lh "$IMG"
echo "SHA256(应为 47fdaabd...): $(shasum -a 256 "$IMG" | awk '{print $1}')"

echo ""
echo "=== 写入 boot 分区 ==="
"$FB" flash boot "$IMG"

echo ""
echo "=== 重启 ==="
"$FB" reboot
echo "✅ 已恢复原厂 boot,手机将正常启动 EvolutionX。"
