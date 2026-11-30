#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""对账：把真实包里的每个文件，对到 catalog 的登记上。

用法：
  python3 tools/coverage.py <deb> [<deb> ...]
  python3 tools/coverage.py --image-sha <镜像内 tar 列表文件>

为什么要这个工具：
  `make check` 只能检查 catalog 内部自洽（id 唯一、字段齐全、路径不重复），
  它不知道「包里到底有多少文件」和「有多少没登记」。
  而**账外资产**正是排查时最浪费时间的东西 —— 你手上拿着一个路径，反查表里查不到。

判据：
  - 文件被某条 catalog 的 paths 精确命中 → 已登记
  - 文件位于某条已登记的**目录**路径之下 → 已登记
  - 否则 → 账外

退出码：0 全部有归属 / 1 存在账外资产（可用 --warn-only 降级为 0）
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL = re.compile(r"^(usr/|etc/|opt/|var/|/)")


def registered() -> tuple[set[str], set[str]]:
    files: set[str] = set()
    dirs: set[str] = set()
    for f in (ROOT / "catalog").glob("*.toml"):
        for ft in tomllib.loads(f.read_text(encoding="utf-8")).get("feature", []):
            for p in ft.get("paths", []):
                if not REAL.match(p) or not all(ord(c) < 128 for c in p):
                    continue
                p = p.lstrip("/")
                if p.endswith("/") or "." not in p.rsplit("/", 1)[-1]:
                    dirs.add(p.rstrip("/"))
                else:
                    files.add(p)
    return files, dirs


def deb_files(path: str) -> list[str]:
    out = subprocess.run(["dpkg-deb", "-c", path], capture_output=True, text=True, check=True).stdout
    res = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 6:
            continue
        name = parts[5].lstrip(".")
        if name.endswith("/"):
            continue
        res.append(name.lstrip("/"))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("debs", nargs="+")
    ap.add_argument("--warn-only", action="store_true")
    ap.add_argument("--list", action="store_true", help="打印全部账外文件")
    args = ap.parse_args()

    files, dirs = registered()
    all_files: set[str] = set()
    for d in args.debs:
        all_files.update(deb_files(d))
    all_files = {f for f in all_files if not f.endswith("/")}

    missing = []
    for f in sorted(all_files):
        if f in files:
            continue
        if any(f == d or f.startswith(d + "/") for d in dirs):
            continue
        missing.append(f)

    total = len(all_files)
    ok = total - len(missing)
    print(f"包内文件 {total} ｜ 已登记 {ok} ｜ 账外 {len(missing)} ｜ 覆盖率 {100*ok/total:.1f}%")

    if missing:
        if args.list or not args.warn_only:
            print("\n账外文件：")
            for m in missing:
                print("  ", m)
        if args.warn_only:
            print("\n（--warn-only：不视为失败）")
            return 0
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
