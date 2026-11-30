#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# F203 · UCM 音频路由
#
# 判据：
#   1. 声卡 model 是 DBY-W09（决定 ALSA 找哪份 UCM）
#   2. 命中的那份 UCM 里 回放=PCM1、采集=PCM0（反了零报错全哑）
#   3. 底座旧 UCM 不该被命中（存在但无害，仅提示）
#
# 退出码：0 通过 / 1 失败 / 2 无法判定
set -uo pipefail

bad() { echo "$1"; exit 1; }

[ -r /proc/asound/cards ] || { echo "/proc/asound 不可读"; exit 2; }

card=$(awk -F'[][ :]+' '/^ *[0-9]+ \[/{print $3; exit}' /proc/asound/cards 2>/dev/null)
[ -n "${card:-}" ] || bad "没有任何声卡"

if [ "$card" != "DBY-W09" ]; then
	bad "声卡名是 $card，不是 DBY-W09 —— ALSA 会去找别的 UCM，路由全错"
fi

ucm=/usr/share/alsa/ucm2/conf.d/sm8250/DBY-W09-HiFi.conf
[ -r "$ucm" ] || bad "缺 $ucm"
[ -r /usr/share/alsa/ucm2/conf.d/sm8250/DBY-W09.conf ] || bad "缺 DBY-W09.conf（verb 入口）"

pb=$(sed -n 's/.*PlaybackPCM *"hw:\${CardId},\([0-9]*\)".*/\1/p' "$ucm" | head -1)
cp=$(sed -n 's/.*CapturePCM *"hw:\${CardId},\([0-9]*\)".*/\1/p' "$ucm" | head -1)

[ -n "$pb" ] || bad "$ucm 里找不到 PlaybackPCM"
[ -n "$cp" ] || bad "$ucm 里找不到 CapturePCM"

[ "$pb" = "1" ] || bad "回放是 PCM $pb，应为 1（MultiMedia2）；反了会全哑且不报错"
[ "$cp" = "0" ] || bad "采集是 PCM $cp，应为 0（MultiMedia1）；反了会全哑且不报错"

echo "card=DBY-W09，回放 PCM$pb、采集 PCM$cp（正确）"
exit 0
