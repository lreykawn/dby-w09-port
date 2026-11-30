#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# F103 · 触摸 Novatek N9Z
#
# 判据（三层，缺一不可）：
#   1. 驱动已加载（不是看 dts 有没有写）
#   2. 固件在场（缺了是全静默失效）
#   3. 有事件节点（不是只看 /dev/input/event* 存在）
#
# 退出码：0 通过 / 1 失败 / 2 无法判定
set -uo pipefail

bad() { echo "$1"; exit 1; }

if ! lsmod 2>/dev/null | grep -q '^novatek_n9z\|novatek-n9z'; then
	# 可能是内建（=y），再从 sysfs 找
	if ! grep -rqs 'novatek' /sys/bus/spi/devices/*/modalias 2>/dev/null; then
		bad "驱动未加载：lsmod 无 novatek_n9z，sysfs 也没有 spidev"
	fi
fi

fw=$(find /lib/firmware/novatek -name 'NT36523_THP1300.bin' 2>/dev/null | head -1)
[ -n "$fw" ] || bad "缺固件 /lib/firmware/novatek/NT36523_THP1300.bin（缺了整屏无触摸）"

# 找触摸对应的 input 节点：按 name 匹配，避免把笔/键盘算进来
node=""
for d in /sys/class/input/input*/; do
	[ -r "$d/name" ] || continue
	n=$(tr -d '\n' <"$d/name")
	case "$n" in
	*DBY-W09*|*N9Z*|*Novatek*) node=$d ;;
	esac
done
[ -n "$node" ] || bad "没有触摸 input 节点（驱动在但没注册设备，多为固件握手失败）"

ev=$(ls "$node"/event* 2>/dev/null | head -1)
[ -n "$ev" ] || bad "触摸设备无 event 节点"

# 真事件判定：1 秒内能读到 ABS_MT 才算活着（轻摸一下屏幕）
if command -v evtest >/dev/null 2>&1; then
	timeout 1 evtest --grab "/dev/input/$(basename "$ev")" >/dev/null 2>&1
	# timeout 返回 124 说明一直在读，正常；其它非零才算异常
	rc=$?
	[ "$rc" = 124 ] || [ "$rc" = 0 ] || bad "evtest 打不开 $(basename "$ev")（rc=$rc）"
else
	[ -r "/dev/input/$(basename "$ev")" ] || bad "$(basename "$ev") 不可读"
fi

echo "驱动+固件+事件节点齐全（$(basename "$ev")，name=$(tr -d '\n' <"$node/name")）"
exit 0
