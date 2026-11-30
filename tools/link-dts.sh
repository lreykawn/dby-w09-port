#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# 把构建树的 dts/ 变成指向本仓库的相对符号链接（幂等）。
#
# 用法：
#   tools/link-dts.sh [构建树根目录]
#   KERNEL_MAIN=/别的/内核补丁树 tools/link-dts.sh
#
# 2026-11-27 之前是「两份文件 + 逐字节比对」。同步的代价是：永远有人只改一边。
# 现在构建树的 dts/ 就是一个软链，物理上只有一份，漂移在结构上不可能发生。
#
# 为什么用相对软链：仓库与构建树是兄弟目录（../dby-w09-port、../dby-w09-kernel-main），
# 相对路径在两者整体搬移时仍然有效。绝对路径一搬就断。
#
# 断链的后果是明确的失败：build-board-dtb.py 读不到文件直接抛错，不会静默降级。
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "$0")/.." && pwd)
KMAIN=${1:-${KERNEL_MAIN:-/home/<user>/src/dby-w09-kernel-main}}
LINK="$KMAIN/dts"
WANT="../$(basename -- "$ROOT")/dts"

[ -d "$KMAIN" ] || { echo "构建树不存在：$KMAIN" >&2; exit 2; }
[ -d "$ROOT/dts" ] || { echo "仓库 dts/ 不存在：$ROOT/dts" >&2; exit 2; }

if [ -L "$LINK" ]; then
    have=$(readlink -- "$LINK")
    if [ "$have" = "$WANT" ]; then
        echo "已经是正确软链：$LINK -> $have"
        exit 0
    fi
    echo "软链指向不对（$have），改为 $WANT"
    rm -f -- "$LINK"
elif [ -e "$LINK" ]; then
    # 真实目录：不能直接删，里面可能还有没搬走的东西。
    echo "错误：$LINK 是真实目录，不是软链。" >&2
    echo "  先把它和 $ROOT/dts 逐字节比一遍，确认无遗漏后再手工删，本脚本不动真实目录。" >&2
    echo "  比对：diff -rq $LINK $ROOT/dts" >&2
    exit 1
fi

ln -s -- "$WANT" "$LINK"
echo "已建立：$LINK -> $WANT"
echo "校验："
"$ROOT/tools/check-dts.sh" "$KMAIN"
