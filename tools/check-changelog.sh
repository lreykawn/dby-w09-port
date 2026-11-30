#!/usr/bin/env bash
# 每个 git tag 都必须在 CHANGELOG.md 里有对应小节。
# 起因：v1.4.3 / v1.4.4 打了标签却没写正文 —— 事后只能翻 git log 考古。
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2

[ -f CHANGELOG.md ] || { echo "找不到 CHANGELOG.md"; exit 2; }
git rev-parse --git-dir >/dev/null 2>&1 || { echo "不是 git 仓库，跳过"; exit 0; }

grep -o '^## \[[0-9][0-9.]*\]' CHANGELOG.md | sed 's/^## \[//; s/\]$//' | LC_ALL=C sort > /tmp/.chk-cl.$$
# tag 允许带语义后缀（v1.4.8-pen-stable / v1.4.14-pen-ok），比较时去掉后缀，
# 否则带后缀的 tag 永远匹配不上 CHANGELOG 的纯数字小节。
git tag --sort=v:refname | sed 's/^v//; s/-[A-Za-z0-9._-]*$//' | LC_ALL=C sort -u > /tmp/.chk-tg.$$

missing=$(comm -13 /tmp/.chk-cl.$$ /tmp/.chk-tg.$$)
extra=$(comm -23 /tmp/.chk-cl.$$ /tmp/.chk-tg.$$)
rm -f /tmp/.chk-cl.$$ /tmp/.chk-tg.$$

rc=0
if [ -n "$missing" ]; then
    echo "缺 CHANGELOG 小节的 tag："
    echo "$missing" | sed 's/^/  - v/'
    rc=1
fi
# 只提示不失败：未打 tag 的进行中版本是正常的
if [ -n "$extra" ]; then
    echo "有 CHANGELOG 小节但没打 tag（可能是进行中版本）："
    echo "$extra" | sed 's/^/  - /'
fi

if [ $rc -ne 0 ]; then
    exit 1
fi
if [ -n "$extra" ]; then
    echo "所有 tag 都有正文（$(git tag | wc -l) 个版本），另有进行中版本待打 tag。"
else
    echo "CHANGELOG 与 tag 完全对齐（$(git tag | wc -l) 个版本）"
fi
exit 0
