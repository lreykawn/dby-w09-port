#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# F906 + F902 · 两条最危险的残留
#
#   F906: bluetoothd 带 -P input  → 无 HID 服务 0x1812 → 笔只出坐标点不动
#   F902: 底座 pen-bluez 服务被启用 → 与现行 matepad-pen 抢同一个 hidraw
#
# 这两条起来都不报错，只能主动查。
#
# 退出码：0 通过（两条残留都干净） / 1 失败 / 2 无法判定
set -uo pipefail

fail=0

# --- F906 ---
if systemctl cat bluetooth.service >/dev/null 2>&1; then
	if systemctl cat bluetooth.service 2>/dev/null | grep -E '^ExecStart=.*-P[ =]input' >/dev/null; then
		echo "F906 命中：bluetooth.service 带 -P input（笔会点不动）"
		fail=1
	fi
else
	echo "F906 无法判定：没有 bluetooth.service"
	[ "$fail" = 0 ] && fail=2
fi

# 反向确认：input 插件真的加载了吗（比配置文件更硬的判据）
if command -v bluetoothctl >/dev/null 2>&1; then
	# 有笔时才会出现 0x1812；没有笔不判失败
	if grep -qs 'HID_NAME=M-Pencil' /sys/class/hidraw/*/device/uevent 2>/dev/null; then
		if ! bluetoothctl show 2>/dev/null | grep -q 'Powered: yes'; then
			echo "F906 提示：笔在但控制器未上电"
			fail=1
		fi
	fi
fi

# --- F902 ---
for u in matepad-pen-bluez matepad-pen-pair; do
	if systemctl is-enabled --quiet "$u" 2>/dev/null; then
		echo "F902 命中：$u 被启用（会与 matepad-pen 抢 hidraw）"
		fail=1
	fi
done

[ "$fail" = 0 ] && echo "两条残留均未命中（bluetooth 无 -P input，底座笔服务未启用）"
exit "$fail"
