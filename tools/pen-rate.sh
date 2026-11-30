#!/bin/bash
# 在**平板本地**测触摸 IC 的实际帧率（不是在本机跑）。
#
# 原理：`nvt_irq()` 一次中断读一帧、没有任何节流，所以
#       /proc/interrupts 里 `nvt-n9z` 那一行的计数就是累计帧数。
#       配合 pen_sync_count 就能把「笔帧」和「手指帧」拆开。
#
#   用法（本机）：
#     scp tools/pen-rate.sh <user>@<device>:/tmp/ && \
#       ssh <user>@<device> 'sudo -n bash /tmp/pen-rate.sh 5'
#
# 判据（2026-11-28 实测）：
#   无笔            IRQ ≈ 120 Hz，pen 0 Hz     ← 手指模式 120 Hz
#   笔在屏上        IRQ ≈ pen ≈ 240 Hz         ← 笔模式 240 Hz（手指帧停发）
#   pen_status=2    pen ≈ 32 Hz                ← 吸附低功耗态
#
# 注意：IRQ 号每次开机会变，脚本按驱动名 `nvt-n9z` 反查，不要写死。

set -u
SECS=${1:-5}
P=/sys/module/novatek_n9z/parameters

IRQ=$(grep -w 'nvt-n9z' /proc/interrupts | head -1 | cut -d: -f1 | tr -d ' ')
[ -z "$IRQ" ] && { echo "找不到 nvt-n9z 中断，驱动没加载？" >&2; exit 1; }

count_irq() {
	awk -v k="$IRQ:" '$1==k {print $2}' /proc/interrupts
}

T0=$(cut -d' ' -f1 /proc/uptime)
I0=$(count_irq)
S0=$(cat "$P/pen_sync_count" 2>/dev/null || echo 0)
sleep "$SECS"
T1=$(cut -d' ' -f1 /proc/uptime)
I1=$(count_irq)
S1=$(cat "$P/pen_sync_count" 2>/dev/null || echo 0)

A0=$(cat "$P/pen_amp0" 2>/dev/null || echo '-')
ST=$(cat "$P/pen_status" 2>/dev/null || echo '-')
EN=$(cat "$P/pen_enable" 2>/dev/null || echo '-')

awk -v t0="$T0" -v t1="$T1" -v i0="$I0" -v i1="$I1" -v s0="$S0" -v s1="$S1" \
    -v a0="$A0" -v st="$ST" -v en="$EN" -v irq="$IRQ" 'BEGIN{
	dt = t1 - t0; di = i1 - i0; ds = s1 - s0;
	printf "dt=%.3f s   IRQ %s +%d = %.1f Hz\n", dt, irq, di, di / dt;
	printf "            pen +%d = %.1f Hz   手指 = %.1f Hz\n", ds, ds / dt, (di - ds) / dt;
	printf "            amp0=%s  pen_status=%s  pen_enable=%s\n", a0, st, en;
	if (ds / dt > 150)
		print "→ 笔模式 240 Hz，正常";
	else if (ds / dt > 10)
		print "→ 笔帧偏低：可能在吸附态（pen_status=2）或笔快离开范围";
	else
		print "→ 无笔帧，纯手指 120 Hz";
}'
