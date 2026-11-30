#!/bin/sh
# rollback.sh —— 换回系统原来的 gnome-control-center
#
# 注意：备份必须是原版（md5 00154d42…）。这个脚本会先校验，不符就拒绝执行：
# 曾经因为 deploy.sh 把「上一版编出来的二进制」当成原版存下来，回滚等于
# 换到另一个改过的版本，看起来像回滚成功其实没有。
set -eu

BACKUP=/root/gnome-control-center.stock
DEB=/root/gnome-control-center_46.7-0ubuntu0.24.04.6_arm64.deb
STOCK_MD5=00154d422a6430dd9099960683404a20

[ -f "$BACKUP" ] || { echo "没有备份，退不了" >&2; exit 1; }
if [ "$(md5sum "$BACKUP" | cut -d' ' -f1)" != "$STOCK_MD5" ]; then
	echo "备份不是原版（md5 $(md5sum "$BACKUP" | cut -c1-8) ≠ $STOCK_MD5）" >&2
	echo "从原版 deb 里重取：dpkg-deb -x $DEB /tmp/stock" >&2
	exit 1
fi

sudo cp -a "$BACKUP" /usr/bin/gnome-control-center
sudo rm -f /usr/share/applications/gnome-matepad-panel.desktop
sudo apt-mark unhold gnome-control-center >/dev/null 2>&1 || true

echo "已回到系统原版（$(md5sum /usr/bin/gnome-control-center | cut -c1-8)）"
