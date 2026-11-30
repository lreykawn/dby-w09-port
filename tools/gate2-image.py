#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""闸 2 · 出包期对账：镜像树 ↔ catalog 双向。

`sha256sum -c` 只能发现「少了 / 变了」，发现不了「多了」——
而多余的文件正是残留实现与打包失误的藏身处（F902/F905/F906 都是这么活下来的，
镜像根目录下那两份 `dby-extras.sh` / `dby-check-ice.sh` 也是这么被忽略的）。
本工具补的就是这个方向。

三类判据：

  A 登记了但镜像里没有   → 包没进去 / DROP 掉多了 / 首启层没覆盖成功
  B 镜像里有但账外       → 账外资产（在我们自有的目录里，catalog 查不到）
  C 废弃实现的路径还在   → DROP 没生效（这一条最危险）

用法：
  python3 tools/gate2-image.py --image dist/out/*.tar.zst
  python3 tools/gate2-image.py --listing /tmp/img-list.txt     # 复用已解出的清单
  python3 tools/gate2-image.py --image … --warn-only           # 只报告不失败

退出码：0 全过 ｜ 1 有问题 ｜ 2 无法判定（镜像或清单读不了）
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

# 我们**独占**的目录：这些位置里的每个文件都必须能在 catalog 里查到。
# 不列 etc/systemd/system、usr/bin 这类共享目录 —— 那里绝大多数是发行版自己的文件，
# 全量比对只会淹掉真正的异常。
OWNED_DIRS = (
    "usr/local/sbin/",
    "usr/local/bin/",
    "usr/local/libexec/",
    "usr/local/lib/matepad",
    "usr/local/share/matepad",
    "usr/lib/matepad/",
    "usr/share/matepad/",
    "etc/matepad/",
    "etc/modprobe.d/novatek",
    "etc/modprobe.d/dby-",
    "var/lib/matepad/",
)
# /opt 不列：镜像里整个 /opt 只有 Brave（发行版自带包），不是我们的东西。

# 根目录下允许存在的东西：名字 → 为什么允许。
# 只放「确实刻意放在 / 的」，别用它给打包失误开后门。
ROOT_ALLOW = {
    "dby-w09-kubuntu.itb": "F501 · FIT 镜像本体，首启由 dby-apply-kernel 装进 /boot（放在根目录是打包脚本的落点）",
    "dby-extras.sh": "F618 · 打包路径写错装到了 /，已登记待删（见 F618 pitfalls）",
}


def load_catalog() -> list[dict]:
    feats = []
    for f in sorted((ROOT / "catalog").glob("*.toml")):
        feats.extend(tomllib.loads(f.read_text(encoding="utf-8")).get("feature", []))
    return feats


def declared(feat: dict) -> set[str]:
    """一个 feature 声明的路径（去掉前缀与尾部斜杠），不猜它是文件还是目录。

    早先这里用「最后一段没有点 = 目录」来分类，结果把 `usr/local/sbin/dby-selfcheck`
    这种**没有扩展名的可执行文件**当成了目录 —— 于是它缺了也不报警（A 段形同虚设）。
    现在不猜：是不是目录，由镜像的 tar 清单说了算。
    """
    out: set[str] = set()
    for p in feat.get("paths", []):
        if not REAL.match(p) or not all(ord(c) < 128 for c in p) or " " in p:
            continue
        out.add(p.lstrip("/").rstrip("/"))
    return out


def read_listing(image: str | None, listing: str | None) -> tuple[set[str], set[str]]:
    """返回（文件集合, 目录集合），路径已去掉 `./` 前缀与尾部斜杠。"""
    if listing:
        text = Path(listing).read_text(encoding="utf-8", errors="replace")
    elif image:
        p = subprocess.run(
            ["bash", "-c", f"zstd -dc -- '{image}' | tar -t --ignore-zeros"],
            capture_output=True, text=True,
        )
        if p.returncode != 0:
            print(f"读镜像失败（rc={p.returncode}）：{p.stderr[:300]}", file=sys.stderr)
            raise SystemExit(2)
        text = p.stdout
    else:
        raise SystemExit(2)

    files: set[str] = set()
    dirs: set[str] = set()
    for line in text.splitlines():
        e = line[2:] if line.startswith("./") else line
        if not e:
            continue
        e = e.rstrip("/")
        if line.endswith("/"):
            dirs.add(e)
        else:
            files.add(e)
    return files, dirs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", help="镜像 .tar.zst")
    ap.add_argument("--listing", help="已经解好的 tar -t 清单（每行一个路径）")
    ap.add_argument("--warn-only", action="store_true")
    ap.add_argument("--all", action="store_true", help="不截断，打印全部（默认每组最多 40 条）")
    args = ap.parse_args()

    feats = load_catalog()
    img_files, img_dirs = read_listing(args.image, args.listing)

    # ---- A：登记了但镜像里没有 -------------------------------------------
    missing: list[tuple[str, str, str]] = []  # (id, status, path)
    for ft in feats:
        if ft["status"] in ("deprecated",):
            continue
        for p in sorted(declared(ft)):
            if p in img_files or p in img_dirs:
                continue
            missing.append((ft["id"], ft["status"], p))

    # ---- B：镜像里有但账外 -----------------------------------------------
    reg: set[str] = set()
    for ft in feats:
        reg |= declared(ft)

    def registered(path: str) -> bool:
        """路径本身被声明过，或它的某一级祖先被声明过（祖先=我们认领了这个目录）。"""
        parts = path.split("/")
        for i in range(1, len(parts) + 1):
            if "/".join(parts[:i]) in reg:
                return True
        return False

    stray: list[str] = []
    for p in img_files:
        if any(p.startswith(d) for d in OWNED_DIRS) and not registered(p):
            stray.append(p)
        # 根目录下我们自己的东西（已登记的不算账外，比如 F917 那批待清理的）
        if "/" not in p and p.startswith("dby") and p not in ROOT_ALLOW and not registered(p):
            stray.append(p)

    # ---- C：废弃实现的路径还在 -------------------------------------------
    residue: list[tuple[str, str]] = []
    for ft in feats:
        if ft["status"] != "deprecated":
            continue
        for p in sorted(declared(ft)):
            if p in img_files:
                residue.append((ft["id"], p))
            elif p in img_dirs:
                # 声明的是目录：把里面还剩的东西逐个点名，别只说「有残留」
                kids = sorted(f for f in img_files if f.startswith(p + "/"))
                for k in kids:
                    residue.append((ft["id"], k + "（目录残留）"))

    # ---- 报告 -------------------------------------------------------------
    lim = 10**9 if args.all else 40
    n_files = len(img_files)
    print(f"镜像 {n_files + len(img_dirs)} 条目（文件 {n_files} / 目录 {len(img_dirs)}）｜ catalog {len(feats)} 项")
    print()
    print(f"A 登记了但镜像里没有：{len(missing)}")
    for i, st, p in missing[:lim]:
        print(f"    {i} [{st}] {p}")
    if len(missing) > lim:
        print(f"    …还有 {len(missing) - lim} 条")
    print(f"B 镜像里有但账外：{len(stray)}")
    for p in stray[:lim]:
        why = ROOT_ALLOW.get(p)
        print(f"    {p}" + (f"  ← 已登记待删：{why}" if why else "  ← 不在任何 feature 的 paths 里"))
    if len(stray) > lim:
        print(f"    …还有 {len(stray) - lim} 条")
    print(f"C 废弃实现的路径还在：{len(residue)}")
    for i, p in residue[:lim]:
        print(f"    {i} {p}")
    if len(residue) > lim:
        print(f"    …还有 {len(residue) - lim} 条")

    bad = len(missing) + len(residue)
    # 根目录那两个已登记的待删文件不算失败，其余账外算失败
    stray_bad = [p for p in stray if p not in ROOT_ALLOW]
    bad += len(stray_bad)

    print()
    if bad == 0 and not stray:
        print("闸 2 通过：登记的都进了镜像，镜像里没有账外文件，废弃实现没残留。")
        return 0
    if bad == 0:
        print("闸 2 通过（账外项全部是已登记待删的）。")
        return 0
    print(f"闸 2 失败：{len(missing)} 条缺失 ｜ {len(stray_bad)} 条账外 ｜ {len(residue)} 条残留")
    return 0 if args.warn_only else 1


if __name__ == "__main__":
    sys.exit(main())
