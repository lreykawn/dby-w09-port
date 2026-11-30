#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# 跑所有探针。用法：
#   sudo ./probes/run-all.sh        全部
#   sudo ./probes/run-all.sh F1     只跑 F1 组
#
# 退出码：0 = 全部通过（允许 SKIP），1 = 有 FAIL。
set -uo pipefail

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
filter=${1:-}

pass=0; fail=0; skip=0
failed_list=()

for p in "$here"/F*.sh; do
	[ -f "$p" ] || continue
	name=$(basename "$p" .sh)
	case "$name" in
	F*) ;;
	*) continue ;;
	esac
	if [ -n "$filter" ]; then
		case "$name" in
		"$filter"*) ;;
		*) continue ;;
		esac
	fi

	out=$(bash "$p" 2>&1)
	rc=$?
	case $rc in
	0) printf 'PASS  %-32s %s\n' "$name" "${out%%$'\n'*}"; pass=$((pass+1)) ;;
	2) printf 'SKIP  %-32s %s\n' "$name" "${out%%$'\n'*}"; skip=$((skip+1)) ;;
	*) printf 'FAIL  %-32s %s\n' "$name" "${out%%$'\n'*}"; fail=$((fail+1)); failed_list+=("$name") ;;
	esac
done

echo
echo "通过 $pass ｜ 失败 $fail ｜ 跳过 $skip"
if [ "$fail" -gt 0 ]; then
	echo "失败的："
	printf '  - %s\n' "${failed_list[@]}"
	exit 1
fi
exit 0
