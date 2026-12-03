#!/bin/bash
# 自动刷机循环：设备一进 fastboot 就刷入指定镜像
# 用法: ./autorun.sh <image> [每轮等待秒数]
WS=/Users/tom/WorkBuddy/2026-11-14-16-47-55
FB="$WS/tools/platform-tools/fastboot"
IMG="${1:-/tmp/scan3.img}"
WAIT="${2:-75}"
SERIAL=868790bd

echo "[autorun] 镜像: $IMG   每轮等待: ${WAIT}s"
while true; do
  # 等设备出现（fastboot 优先，其次 adb）
  while ! $FB devices 2>/dev/null | grep -q "$SERIAL"; do
    sleep 3
  done
  echo "[autorun] $(date +%H:%M:%S) 检测到设备，刷入"
  $FB boot "$IMG" 2>&1 | tail -1
  sleep "$WAIT"
  echo "[autorun] $(date +%H:%M:%S) 等待结束，检查设备位置"
done
