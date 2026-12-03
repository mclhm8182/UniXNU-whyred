#!/data/data/com.termux/files/usr/bin/bash
# 在 whyred 的 Termux 里运行,读取各种可能的芯片/设备 ID。
# 全部是只读操作:只 cat / getprop,不修改任何东西。
# 用法: bash termux-chipid.sh   (把完整输出贴回给我)

echo "===== whyred chip ID 探测 (只读) ====="
echo

echo "--- 1. 设备身份(getprop) ---"
for p in ro.product.device ro.product.model ro.product.brand ro.soc.model \
         ro.board.platform ro.boot.serialno ro.serialno \
         ro.boot.bootloader ro.build.version.release; do
  v=$(getprop "$p" 2>/dev/null)
  [ -n "$v" ] && echo "$p = $v"
done

echo
echo "--- 2. /sys/devices/soc0 (高通 SoC 标准路径) ---"
for f in /sys/devices/soc0/serial_number /sys/devices/soc0/soc_id \
         /sys/devices/soc0/family /sys/devices/soc0/chip_name \
         /sys/devices/soc0/machine /sys/devices/soc0/revision; do
  if [ -r "$f" ]; then echo "$f = $(cat "$f" 2>/dev/null)"; else echo "$f = (不存在)"; fi
done

echo
echo "--- 3. eMMC CID / 序列号 (存储身份) ---"
for f in /sys/class/mmc_host/mmc0/mmc0:*/cid \
         /sys/class/mmc_host/mmc0/mmc0:*/serial \
         /sys/block/mmcblk0/device/cid \
         /sys/block/mmcblk0/device/serial; do
  [ -r "$f" ] && echo "$f = $(cat "$f" 2>/dev/null)"
done

echo
echo "--- 4. Android ID / IMEI 备选 ---"
echo "android_id = $(settings get secure android_id 2>/dev/null)"
if command -v service >/dev/null 2>&1; then
  imei=$(service call iphonesubinfo 1 2>/dev/null | grep -oE '[0-9]{15}' | head -1)
  [ -n "$imei" ] && echo "imei = $imei"
fi

echo
echo "--- 5. 原始 soc0 目录列表(若上面都空) ---"
ls -la /sys/devices/soc0/ 2>/dev/null | head -20 || echo "无 soc0 目录"

echo
echo "===== 结束:请把以上全部输出贴回给我 ====="
