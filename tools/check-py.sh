#!/bin/sh
# 笔桥等设备侧 python 的静态闸。
#
# 为什么需要这道闸：2026-11-28 23:45 上线了一版 matepad-pen.py，`py_compile`
# 完全通过，但 `handle_panel()` 里引用了没定义的 `a`（那是别的方法里的
# `self.args` 别名）。语法检查抓不到 NameError，结果是：服务启动正常，
# 一收到 `BTN_TOOL_PEN=0` 就崩，systemd `Restart=always` 把它拉起来，
# 再崩 —— 12 次重启循环，笔完全不能用，而 `systemctl is-active` 在两次
# 崩溃之间仍然报 active，看着像好的。
#
# 所以：**能编译 ≠ 能运行**。pyflakes 的 F821（undefined name）必须过。
set -eu

PY=${PY:-python3}
# 自动找一个装了 pyflakes 的解释器：闸只在「有 pyflakes」时才真拦得住
# NameError，默认 python3 往往没装，等于静默退化。找得到就换掉。
if ! "$PY" -m pyflakes --version >/dev/null 2>&1; then
    for cand in "$HOME/.workbuddy/binaries/python/envs/default/bin/python" \
                python3.13 python3.12 python3; do
        if command -v "$cand" >/dev/null 2>&1 \
                && "$cand" -m pyflakes --version >/dev/null 2>&1; then
            PY=$cand
            break
        fi
    done
fi
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
# 设备侧脚本住在打包树里，不在登记册仓库（k72 与 dby-w09-port 是两棵树）。
SRC=${SRC:-${K72:-$HOME/src/k72}/dist/pkg/layer/usr/local/lib/matepad}

FILES=""
for f in matepad-pen.py matepad-settings.py pen-pair-ui.py matepad-sensord.py; do
    [ -f "$SRC/$f" ] && FILES="$FILES $SRC/$f"
done

[ -n "$FILES" ] || { echo "check-py: $SRC 下没找到待检脚本" >&2; exit 2; }

rc=0
for f in $FILES; do
    if ! "$PY" -m py_compile "$f"; then
        echo "语法错误: $f"
        rc=1
    fi
done

if "$PY" -m pyflakes --version >/dev/null 2>&1; then
    # shellcheck disable=SC2086
    lint=$("$PY" -m pyflakes $FILES 2>&1 || true)
    if [ -n "$lint" ]; then
        printf '%s\n' "$lint"
    fi
    # 只有 F821（undefined name）能直接炸运行时，必须硬失败；
    # 未使用导入/变量只是卫生问题，打印出来但不挡发布。
    if printf '%s\n' "$lint" | grep -q 'undefined name'; then
        echo "check-py: 有未定义名（F821）—— 这会在某个分支上 NameError 崩服务，必须修。"
        rc=1
    else
        echo "check-py: 语法 OK，无未定义名（其余为卫生类提示）"
    fi
else
    echo "check-py: 只做了语法检查 —— pyflakes 未安装（pip install pyflakes）"
    echo "           **这不够**：NameError 只有 pyflakes 能提前抓到。"
fi

exit $rc
