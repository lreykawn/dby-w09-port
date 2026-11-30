#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# 闸 2 的一部分：核对板级设备树这条链路上没有任何「第二份」或致命残留。
#
# 用法：
#   tools/check-dts.sh [构建树根目录]
#   KERNEL_MAIN=/别的/内核补丁树 tools/check-dts.sh
#
# 退出码：0 = 通过（或这台机器上没构建树，跳过）；1 = 有问题的。
#
# 2026-11-27 之前构建读的 dts 不在版本控制里：有人把 DP 那 69 行手改在构建
# 输出目录的副本上，重跑一次构建就全丢，且 dtc 不报错。那不是「可能发生」，
# 是已经发生过。所以这一闸查的不是「内容相同」，是「只存在一份」。
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "$0")/.." && pwd)
SRC="$ROOT/dts"
KMAIN=${1:-${KERNEL_MAIN:-/home/<user>/src/dby-w09-kernel-main}}
LINK="$KMAIN/dts"
WANT="../$(basename -- "$ROOT")/dts"

fail=0
ok()  { printf 'OK    %s\n' "$1"; }
bad() { printf 'FAIL  %s\n' "$1"; fail=$((fail + 1)); }

# 1. 仓库内部一致性：SHA256SUMS 必须自校验通过
if [ -f "$SRC/SHA256SUMS" ]; then
    if ( cd "$SRC" && sha256sum -c --quiet SHA256SUMS ); then
        ok "SHA256SUMS 自校验（$(wc -l < "$SRC/SHA256SUMS") 条）"
    else
        bad "SHA256SUMS 不符 —— 有人改了 dts 却没重算；若是有意改动，跑 make sums-dts"
    fi
else
    bad "缺 dts/SHA256SUMS"
fi

# 2. 构建树必须是软链，且解析到本仓库
if [ ! -e "$KMAIN" ]; then
    echo "跳过：构建树不存在（$KMAIN）。这台机器上没有可比对的对象。"
elif [ -L "$LINK" ]; then
    have=$(readlink -- "$LINK")
    real=$(realpath -- "$LINK" 2>/dev/null || echo "")
    if [ "$have" = "$WANT" ] && [ "$real" = "$(realpath -- "$SRC")" ]; then
        ok "构建树 dts/ -> $have（同一份，无第二副本）"
    else
        bad "构建树 dts/ 软链指向 $have，应为 $WANT；跑 make link-dts"
    fi
elif [ -e "$LINK" ]; then
    bad "构建树 dts/ 是真实目录 —— 又出现第二份了。先 diff -rq 确认，再删掉跑 make link-dts"
else
    bad "构建树缺 dts/（既不是软链也不是目录）；跑 make link-dts"
fi

# 3. 致命残留：可选的反向边一旦被 include，内屏开机约 20 秒后黑掉而系统还活着
if grep -q 'dby-w09-dp-links' "$SRC/sm8250-huawei-dby-w09.dts" 2>/dev/null; then
    bad "主文件 include 了 dby-w09-dp-links.dtsi（会关内屏，见 dts/README.md）"
else
    ok "主文件未 include dp-links"
fi

# 4. 私有输入不许混进来（内存布局按机器生成，且不该公开）
if [ -e "$SRC/dby-memory-private.dtsi" ]; then
    bad "dts/ 里出现了 dby-memory-private.dtsi —— 按机器生成的私有输入，别提交"
else
    ok "无私有内存布局文件混入"
fi

# 5. 软链可读（断链时构建会失败，早发现比晚发现好）
if [ -L "$LINK" ] && [ ! -r "$LINK/sm8250-huawei-dby-w09.dts" ]; then
    bad "软链存在但读不到主文件（断链）"
fi

# 6. 产物闸：`private/dtb-current/` 里待部署的 dtb 必须是从**当前**这份源构建的。
#    源对了不等于产物对了 —— 2026-11-27 实测那份是 11-20 的、无 DP，而部署脚本默认取它。
DTB_CUR=${DTB_CURRENT:-/home/<user>/src/private/dtb-current}
if [ -f "$DTB_CUR/dby-w09.dtb" ]; then
    gate=/home/<user>/src/k72/dist/pkg/check-dtb-current.sh
    if [ -x "$gate" ] || [ -f "$gate" ]; then
        if bash "$gate" >/tmp/check-dtb.log 2>&1; then
            ok "待部署产物来自当前源（dtb-current）"
        else
            bad "待部署产物比源旧或有疑：$(grep -m1 'FAIL' /tmp/check-dtb.log | sed 's/^FAIL  //')"
        fi
    else
        echo "跳过：找不到产物闸脚本（$gate）"
    fi
fi

if [ "$fail" -ne 0 ]; then
    echo
    echo "核对失败：$fail 处问题。不许出包。"
    exit 1
fi
echo "板级设备树单份且干净。"
