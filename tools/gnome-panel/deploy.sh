#!/bin/sh
# deploy.sh —— 把改过的 gnome-control-center 装到本机
#
# 在设备上跑：
#   sh ~/gcc-src/gnome-control-center-46.7/deploy.sh
# 或指定源码树：
#   SRC=/path/to/gnome-control-center-46.7 sh deploy.sh
#
# 现在只改一个面板（power 里加「充电上限」），全部改动都在 C/UI 文件里，
# 没有 gresource，也没有额外的 desktop 入口 —— 所以只需要换二进制。
set -eu

SRC=${SRC:-$HOME/gcc-src/gnome-control-center-46.7}
BIN="$SRC/build/shell/gnome-control-center"
BACKUP=/root/gnome-control-center.stock
DEB=/root/gnome-control-center_46.7-0ubuntu0.24.04.6_arm64.deb
# 1:46.7-0ubuntu0.24.04.6 arm64 的 /usr/bin/gnome-control-center 原始 md5。
STOCK_MD5=00154d422a6430dd9099960683404a20

[ -x "$BIN" ] || { echo "没编出来：$BIN" >&2; exit 1; }

# 备份只认「真的是原版」的那一份。曾经因为这里只判文件存在，把上一版编出来的
# 二进制当成原版存了起来 —— 回滚脚本于是把人送回另一个改过的版本。
if [ ! -f "$BACKUP" ]; then
	echo "缺 $BACKUP（原版二进制备份）。先解包原版 deb："
	echo "  dpkg-deb -x $DEB /tmp/stock && sudo cp /tmp/stock/usr/bin/gnome-control-center $BACKUP"
	exit 1
fi
if [ "$(md5sum "$BACKUP" | cut -d' ' -f1)" != "$STOCK_MD5" ]; then
	echo "警告：$BACKUP 不是原版（md5 与 $STOCK_MD5 不符），拒绝安装。" >&2
	echo "  重做：dpkg-deb -x $DEB /tmp/stock && sudo cp /tmp/stock/usr/bin/gnome-control-center $BACKUP" >&2
	exit 1
fi

sudo install -m 0755 "$BIN" /usr/bin/gnome-control-center
sudo rm -f /usr/share/applications/gnome-matepad-panel.desktop

# 防止 apt 升级把我们的二进制换掉
sudo apt-mark hold gnome-control-center >/dev/null 2>&1 || true

echo "--- 装好的 md5 ---"
md5sum /usr/bin/gnome-control-center
echo "--- 面板列表里不应再有 matepad ---"
XDG_CURRENT_DESKTOP=GNOME /usr/bin/gnome-control-center --list 2>/dev/null | grep -i matepad \
	&& echo "警告：matepad 面板还在" || echo "ok：没有独立面板"
echo "装好了。回滚：sh rollback.sh"
