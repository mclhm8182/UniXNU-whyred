#!/bin/bash
# 自动把设备送进 fastboot 并刷入指定镜像
# 设备重启进 Android 后，用 adb reboot bootloader 自动回到 fastboot
WS=/Users/tom/WorkBuddy/2026-11-14-16-47-55
FB="$WS/tools/platform-tools/fastboot"
AB="$WS/tools/platform-tools/adb"
IMG="${1:-/tmp/pb.img}"
SERIAL=868790bd

echo "[bootfb] 目标镜像: $IMG"
# 1. 等 adb 出现（Android 已启动）
for i in $(seq 1 120); do
  if $AB devices 2>/dev/null | grep -q "$SERIAL"; then
    echo "[bootfb] Android 已就绪，reboot bootloader"
    $AB -s $SERIAL reboot bootloader >/dev/null 2>&1
    break
  fi
  # 也可能设备直接在 fastboot
  if $FB devices 2>/dev/null | grep -q "$SERIAL"; then break; fi
  sleep 2
done
# 2. 等 fastboot
for i in $(seq 1 60); do
  if $FB devices 2>/dev/null | grep -q "$SERIAL"; then
    echo "[bootfb] fastboot 就绪，刷入"
    $FB boot "$IMG" 2>&1 | tail -1
    exit 0
  fi
  sleep 2
done
echo "[bootfb] 超时：设备未进入 fastboot（需要手动长按电源）"
