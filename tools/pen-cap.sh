#!/bin/bash
# pen-cap.sh —— 被动采集原始笔帧，不需要人在设备上做任何动作。
#
# 用 core 里现成的 dump_pen_count / dump_pen_stride 打开内核原始帧导出，
# 等笔自然出现在面板上，抓若干短突发，抓完自己收尾退出。
#
# 为什么是「短突发」：单帧位移（抖动）必须看**连续帧**，所以 stride 只能
# 是 1；而 stride=1 时一帧 hexdump 有 204 行约 16 KB，130 Hz 就是 2 MB/s，
# 只能成批抓。40 帧一批 = 0.3 秒，够算单帧位移分布。
#
# 用法（root）：
#   pen-cap.sh [输出文件] [突发数] [每批帧数] [等待笔的分钟数]
set -u

OUT=${1:-/var/tmp/pen-frames.txt}
BURSTS=${2:-12}
BURST=${3:-40}
WAIT_MIN=${4:-30}

MOD=/sys/module/novatek_n9z/parameters
[ -d "$MOD" ] || { echo "没有 $MOD —— 驱动没加载？" >&2; exit 1; }

: > "$OUT"
timeout $((BURSTS * 60 + 60)) dmesg -w > "$OUT" 2>/dev/null &
DMESG=$!
trap 'echo 0 > "$MOD/dump_pen_count" 2>/dev/null; kill $DMESG 2>/dev/null' EXIT

# 先等笔进近场。pen_amp0 >= 260 与驱动内部的 pen_amp_min 同一个判据，
# 所以这个门限以下驱动本来就不出坐标，抓了也没用。
echo "等笔出现（最多 ${WAIT_MIN} 分钟）…"
i=0
while [ "$i" -lt $((WAIT_MIN * 30)) ]; do
	amp=$(cat "$MOD/pen_amp0" 2>/dev/null || echo 0)
	[ "${amp:-0}" -ge 260 ] && break
	i=$((i + 1))
	sleep 2
done
if [ "$i" -ge $((WAIT_MIN * 30)) ]; then
	echo "没等到笔，退出（没抓到数据）"
	exit 1
fi
echo "笔出现了（amp0=$amp），开始抓 $BURSTS 批 × $BURST 帧"

for b in $(seq 1 "$BURSTS"); do
	echo 0 > "$MOD/dump_pen_count"
	echo 1 > "$MOD/dump_pen_stride"
	echo "$BURST" > "$MOD/dump_pen_count"
	for t in $(seq 1 30); do
		[ "$(cat "$MOD/dump_pen_count")" = "0" ] && break
		sleep 1
	done
	sleep 4
done

echo 0 > "$MOD/dump_pen_count"
sleep 1
kill $DMESG 2>/dev/null
wait $DMESG 2>/dev/null
trap - EXIT

echo "完成：$(grep -c 'nvt-pen-frame: ' "$OUT" 2>/dev/null || echo 0) 行 -> $OUT"
