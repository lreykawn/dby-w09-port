#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""从 catalog 里导出「已被取代、不该出现在镜像里」的路径清单。

用途：给打包链一个**机器可读**的清理表，而不是让人凭记忆往 mk-extra 的 DROP
里加名字 —— 那份 DROP 只作用于 extra 包，底包来的残留永远清不掉（F902/F903），
从快照树打出来的影像更是清不掉（F917）。

  python3 tools/residue.py            # 一行一个路径，相对 rootfs 根
  python3 tools/residue.py --json     # 带 id 与原因

清单来源只有一处：catalog 里 status = "deprecated" 的 feature 的 paths。
所以「登记了就是待清理，清理完就删条目」，两边不会各自漂。

注意：`dts` / `kernel` / `uboot` / `script:` 这类不是镜像内路径，会被过滤掉。
"""
from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL = re.compile(r"^(usr/|etc/|opt/|var/|/)")


def load() -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    for f in sorted((ROOT / "catalog").glob("*.toml")):
        for ft in tomllib.loads(f.read_text(encoding="utf-8")).get("feature", []):
            if ft.get("status") != "deprecated":
                continue
            for p in ft.get("paths", []):
                if not REAL.match(p) or not all(ord(c) < 128 for c in p) or " " in p:
                    continue
                if "*" in p or "?" in p:  # 通配留给调用方自己判断，这里只要确定路径
                    continue
                out.append((ft["id"], ft["name"], p.lstrip("/")))
    return out


def main() -> int:
    items = load()
    if "--json" in sys.argv:
        print(json.dumps([{"id": i, "name": n, "path": p} for i, n, p in items],
                         ensure_ascii=False, indent=2))
        return 0
    seen = set()
    for _i, _n, p in items:
        if p in seen:
            continue
        seen.add(p)
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
