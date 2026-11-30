#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""从 catalog/*.toml 生成文档，并做一致性检查。

用法：
  python3 tools/gen.py            # 校验 + 生成 docs/
  python3 tools/gen.py --check    # 只校验，不写文件（CI 用）

只依赖标准库（Python 3.11+ 的 tomllib）。
"""
from __future__ import annotations

import argparse
import re
import sys
import tomllib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
DOCS = ROOT / "docs"

OWNERS = {
    "A": "A 自研",
    "B": "B 参考改写",
    "C": "C 第三方源码",
    "D": "D 第三方二进制（无源）",
}
STATUSES = {
    "active": "生效中",
    "conditional": "装了但被条件挡住",
    "deprecated": "已被取代（待清理）",
    "experimental": "实验",
    "debug": "调试工具（不该出包）",
}
GROUPS = {
    "F1": "显示与输入",
    "F2": "音频与影像",
    "F3": "连接与外设",
    "F4": "电源、充电与传感器",
    "F5": "存储与数据",
    "F6": "系统可靠性",
    "F7": "桌面集成",
    "F8": "引导层（U-Boot）",
    "F9": "残留、实验与调试",
}
REQUIRED = [
    "id", "name", "group", "owner", "status", "layer",
    "mechanism", "usage", "verify", "pitfalls", "evidence",
]
ID_RE = re.compile(r"^F\d{3}$")
# 真实落点路径：以 usr/ etc/ opt/ var/ 开头，或以 / 开头。
# dts: / kernel: / private: / uboot: 前缀是描述性引用，不参与路径唯一性检查。
REAL_PATH_RE = re.compile(r"^(usr/|etc/|opt/|var/|/)")
# 真实路径还必须"长得像路径"：纯 ASCII、无空格。带中文括号的是描述，不是落点。
def is_real_path(p: str) -> bool:
    return bool(REAL_PATH_RE.match(p)) and all(ord(c) < 128 for c in p) and " " not in p

errors: list[str] = []
warnings: list[str] = []


def load() -> list[dict]:
    features: list[dict] = []
    files = sorted(CATALOG.glob("*.toml"))
    if not files:
        errors.append("catalog/ 下没有 .toml")
        return features
    for f in files:
        try:
            data = tomllib.loads(f.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"{f.name}: TOML 解析失败 — {exc}")
            continue
        for item in data.get("feature", []):
            item["_file"] = f.name
            features.append(item)
    return features


def validate(features: list[dict]) -> None:
    seen: dict[str, str] = {}
    for ft in features:
        fid = ft.get("id", "<无 id>")
        where = f"{ft['_file']}:{fid}"
        for key in REQUIRED:
            if key not in ft:
                errors.append(f"{where}: 缺少字段 {key}")
        if not ID_RE.match(str(fid)):
            errors.append(f"{where}: id 必须是 Fddd 形式")
        if str(fid) in seen:
            errors.append(f"{where}: id 重复（另见 {seen[str(fid)]}）")
        seen[str(fid)] = where
        if ft.get("owner") not in OWNERS:
            errors.append(f"{where}: owner={ft.get('owner')!r} 不在 A/B/C/D 内")
        if ft.get("status") not in STATUSES:
            errors.append(f"{where}: status={ft.get('status')!r} 不在枚举内")
        if ft.get("group") not in GROUPS:
            errors.append(f"{where}: group={ft.get('group')!r} 不在 F1..F9 内")
        elif not str(fid).startswith(str(ft.get("group"))[:2]):
            errors.append(f"{where}: id 前缀与 group={ft['group']} 不一致")
        if ft.get("status") in ("deprecated", "conditional") and not ft.get("replaced_by"):
            errors.append(f"{where}: {ft['status']} 必须写 replaced_by")
        if not isinstance(ft.get("pitfalls"), list) or not ft.get("pitfalls"):
            errors.append(f"{where}: pitfalls 至少要一条（没有坑也要写「无」）")
        for p in ft.get("paths", []):
            if not isinstance(p, str):
                errors.append(f"{where}: paths 元素必须是字符串")

    # 路径唯一性：同一条真实落点被两个 feature 声明 = 归属不明，必须修
    owners_of: dict[str, list[str]] = defaultdict(list)
    for ft in features:
        for p in ft.get("paths", []):
            if is_real_path(p):
                owners_of[p].append(f"{ft['id']}({ft['status']})")
    for path, ids in sorted(owners_of.items()):
        if len(ids) > 1:
            warnings.append(f"路径被多个 feature 声明：{path} ← {', '.join(ids)}")


def tail(items: list[str]) -> str:
    return "\n".join(f"- {x}" for x in items) if items else "- 无"


def feature_page(ft: dict) -> str:
    out = [
        f"# {ft['id']} · {ft['name']}",
        "",
        f"| 项 | 值 |",
        f"|:--|:--|",
        f"| 编号 | `{ft['id']}` |",
        f"| 分组 | {ft['group']} · {GROUPS[ft['group']]} |",
        f"| 归属 | {OWNERS[ft['owner']]} |",
        f"| 状态 | **{STATUSES[ft['status']]}**（`{ft['status']}`） |",
        f"| 所在层 | {', '.join(ft['layer'])} |",
        f"| 单元 | {', '.join(f'`{u}`' for u in ft.get('units', [])) or '—'} |",
    ]
    if ft.get("replaced_by"):
        out.append(f"| 被谁取代 / 取代谁 | {ft['replaced_by']} |")
    out += ["", "## 怎么生效", "", ft["mechanism"], "", "## 怎么用", "", ft["usage"], ""]
    out += ["## 怎么验", "", ft["verify"], ""]
    out += ["## 坑", "", tail(ft["pitfalls"]), ""]
    out += ["## 落点", "", tail(ft["paths"]), ""]
    out += ["## 证据", "", ft["evidence"], ""]
    out += ["---", "", "[← 返回索引](../INDEX.md) · [按路径反查](../BY-PATH.md)", ""]
    return "\n".join(out)


def index(features: list[dict]) -> str:
    by_group: dict[str, list[dict]] = defaultdict(list)
    for ft in features:
        by_group[ft["group"]].append(ft)

    cnt = Counter(ft["status"] for ft in features)
    own = Counter(ft["owner"] for ft in features)

    out = [
        "# 功能索引",
        "",
        "> 本页由 `tools/gen.py` 从 `catalog/*.toml` 生成，**不要手改**。",
        "",
        f"共 **{len(features)}** 项。状态分布：" +
        " ｜ ".join(f"{STATUSES[k]} {cnt[k]}" for k in STATUSES if cnt[k]),
        "",
        "归属分布：" + " ｜ ".join(f"{OWNERS[k]} {own[k]}" for k in OWNERS if own[k]),
        "",
    ]
    for g in sorted(by_group):
        out += [f"## {g} · {GROUPS[g]}", "", "| 编号 | 名称 | 归属 | 状态 | 单元 |", "|:--|:--|:--:|:--|:--|"]
        for ft in sorted(by_group[g], key=lambda x: x["id"]):
            units = ", ".join(ft.get("units", [])) or "—"
            out.append(
                f"| [`{ft['id']}`](features/{ft['id']}.md) | {ft['name']} | "
                f"{ft['owner']} | {STATUSES[ft['status']]} | {units} |"
            )
        out.append("")
    out += ["---", "", "状态含义见 [ARCHITECTURE.md](ARCHITECTURE.md#状态枚举)。", ""]
    return "\n".join(out)


def by_path(features: list[dict]) -> str:
    rows: list[tuple[str, str]] = []
    kernel: list[tuple[str, str, str]] = []
    for ft in features:
        for p in ft.get("paths", []):
            who = f"[`{ft['id']}`](features/{ft['id']}.md) {ft['name']}（{ft['status']}）"
            if is_real_path(p):
                rows.append((p, who))
            else:
                kernel.append((ft["id"], p, who))
    rows.sort(key=lambda r: r[0])

    out = [
        "# 按路径反查",
        "",
        "> 排障时手上通常是一个路径（`/usr/local/sbin/xxx`、`etc/systemd/...`）。",
        "> 先在这张表里查它属于哪个功能、什么状态。",
        "> **由 `tools/gen.py` 生成，不要手改。**",
        "",
        "## 用户态路径",
        "",
        "| 路径 | 归属功能 |",
        "|:--|:--|",
    ]
    for p, who in rows:
        out.append(f"| `{p}` | {who} |")

    out += [
        "",
        "## 内核 / 设备树 / 引导层落点",
        "",
        "> 这些不是文件系统路径，是源码位置与设备树节点，按编号排。",
        "",
        "| 编号 | 落点 |",
        "|:--|:--|",
    ]
    for fid, p, who in sorted(kernel, key=lambda r: (r[0], r[1])):
        out.append(f"| [`{fid}`](features/{fid}.md) | {p} |")
    out.append("")
    return "\n".join(out)


def adjudications(features: list[dict]) -> str:
    """把 F9 的「谁取代谁」整理成一张判定表，这是排查时最费时的部分。"""
    dead = [ft for ft in features if ft["status"] in ("deprecated", "conditional")]
    out = [
        "# 重复实现判定表",
        "",
        "同一个功能历史上做过不止一次。这张表回答**哪一个才是真的在跑**，",
        "以及另一个为什么还在包里。判据一律是「文件/条件/服务状态」，不是印象。",
        "",
        "| 残留编号 | 残留实现 | 状态 | 现行实现 | 判据 |",
        "|:--|:--|:--|:--|:--|",
    ]
    for ft in sorted(dead, key=lambda x: x["id"]):
        out.append(
            f"| [`{ft['id']}`](features/{ft['id']}.md) | {ft['name']} | {STATUSES[ft['status']]} | "
            f"{ft['replaced_by']} | {ft['verify']} |"
        )
    out += [
        "",
        "## 两条最危险的",
        "",
        "- **F902**（底座两套笔实现）：与现行 F104 争同一个 hidraw，起来不报错，现象是光标乱飞。",
        "- **F906**（bluetoothd `-P input`）：加回去笔就点不动，而 pen 服务仍显示 active。",
        "",
    ]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    args = ap.parse_args()

    features = load()
    validate(features)

    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    if errors:
        print(f"\n校验失败：{len(errors)} 个错误。", file=sys.stderr)
        return 1

    if args.check:
        print(f"校验通过：{len(features)} 项，{len(warnings)} 条警告。")
        return 0

    (DOCS / "features").mkdir(parents=True, exist_ok=True)
    for ft in features:
        (DOCS / "features" / f"{ft['id']}.md").write_text(feature_page(ft), encoding="utf-8")
    (DOCS / "INDEX.md").write_text(index(features), encoding="utf-8")
    (DOCS / "BY-PATH.md").write_text(by_path(features), encoding="utf-8")
    (DOCS / "ADJUDICATIONS.md").write_text(adjudications(features), encoding="utf-8")

    print(f"生成完成：{len(features)} 项 → docs/features/、INDEX.md、BY-PATH.md、ADJUDICATIONS.md")
    if warnings:
        print(f"另有 {len(warnings)} 条路径重复警告，建议逐条判定归属。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
