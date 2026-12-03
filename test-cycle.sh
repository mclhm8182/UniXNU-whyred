#!/bin/bash
# 一次完整的真机测试：把设备送进 fastboot、boot 镜像、按时间戳记录 USB 状态变化。
# 用法: ./test-cycle.sh /tmp/xxx.img [超时秒数=240]
# 输出: /private/tmp/test-<镜像名>.log，并在结尾打印时间线。
set -u
WS=/Users/tom/WorkBuddy/2026-11-14-16-47-55
FB="$WS/tools/platform-tools/fastboot"
AB="$WS/tools/platform-tools/adb"
IMG="${1:?需要镜像路径}"
LIMIT="${2:-240}"
SERIAL=868790bd
LOG="/private/tmp/test-$(basename "$IMG" .img).log"

state() {
  if $FB devices 2>/dev/null | grep -q "$SERIAL"; then echo fastboot
  elif $AB devices 2>/dev/null | grep -q "$SERIAL"; then echo android
  else echo gone
  fi
}

: > "$LOG"
say() { printf '%s %s\n' "$(date +%H:%M:%S.%N | cut -c1-12)" "$*" | tee -a "$LOG"; }

# 1. 让设备进入 fastboot
say "start $(basename "$IMG")"
for i in $(seq 1 60); do
  s=$(state)
  [ "$s" = fastboot ] && break
  if [ "$s" = android ]; then
    $AB -s "$SERIAL" reboot bootloader >/dev/null 2>&1
    sleep 3
  else
    sleep 1
  fi
done
[ "$(state)" = fastboot ] || { say "ABORT: 设备没进 fastboot"; exit 1; }

# 2. 记录 boot 前后每一次状态变化
say "fastboot ok, booting"
$FB boot "$IMG" >/dev/null 2>&1 || { say "ABORT: fastboot boot 失败"; exit 1; }
T0=$(date +%s.%N)
say "boot issued"

prev=$(state); last=$T0
deadline=$(( $(date +%s) + LIMIT ))
while [ "$(date +%s)" -lt "$deadline" ]; do
  s=$(state)
  if [ "$s" != "$prev" ]; then
    now=$(date +%s.%N)
    say "state $prev -> $s  (+$(echo "$now - $T0" | bc | cut -c1-5)s from boot, +$(echo "$now - $last" | bc | cut -c1-5)s in previous)"
    prev=$s; last=$now
    [ "$s" = android ] && break
  fi
  sleep 0.4
done

say "done; 时间线见 $LOG"
echo "----"
cat "$LOG"
