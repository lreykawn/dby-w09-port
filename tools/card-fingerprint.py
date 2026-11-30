#!/usr/bin/env python3
"""从设备启动的 .itb 里读出**真正在跑**的 kernel 与 dtb 指纹。

为什么需要这个：仓库里有三样东西都叫"内核状态"，但它们不是一回事 ——
  1. `linux-7.2.10` 的 HEAD（源码树）
  2. `dist/patches/` 的补丁集能重建出的 tree 对象
  3. **设备卡上 `/dby-w09-kubuntu.itb` 里那个 kernel + fdt**（U-Boot 唯一读的东西）

2026-11-27 就因为混用这三者，花了整轮去追一个"Image 对不上基线"的问题。
实测结论：设备跑的是 `2b25bebe`（11-24 01:38 从 `6e7f5ae` 编），而补丁集产出的是
`26dec8a`（`6e7f5ae` 的后代）。Image 不同是**应该的**，不是配方错。

用法：
    python3 tools/card-fingerprint.py /tmp/w09-card.itb
    python3 tools/card-fingerprint.py --from-device          # adb 拉卡上的 itb（需 root）

判据是 sha256，不是文件名、不是 mtime、不是 git log。
"""
from __future__ import annotations

import hashlib
import struct
import subprocess
import sys
import zlib
from pathlib import Path

# 已知基线的指纹。加新条目时写清"这份是从哪来的"，否则半年后没人知道它是什么。
KNOWN = {
    "2b25bebef57635c782c857ada20d43287cb7243baf8ce07de6da1940bddeccf8": (
        "kernel 7.2.10-dby-w09 build #101，2026-11-24 01:38:18 从 6e7f5ae 编出；"
        "2026-11-28 之前的设备状态，现在退居 A 槽（dby-w09-kubuntu-a.itb）"
    ),
    "1555d1844c4bc623f0646aa42ff9c6ba644e86bb79a260c775be280cc5c5e2f4": (
        "kernel 7.2.10-dby-w09（无 + 后缀），2026-11-27 23:34 从 26dec8a 树编出；"
        "**2026-11-28 00:12 已刷入设备并实测通过**（#4，内屏 1600x2560、"
        "触摸 0038 丢点生效、自检 87/0/3）"
    ),
    "5a9b55eb263dbcfa34b53c0b310bf26137b9293d967e38a99ff75c4a1e707870": (
        "dtb（134,315 B），含 displayport-dai-link / mm3-dai-link；由 26dec8a 树构建。"
        "**2026-11-28 起已在设备上**（此前从未上机，DP 音频因而是首次可用）"
    ),
    "1fd0d8194a102b7987dd16f6cec299c3e1ef9a7cf70f0f04d6c43cf0f82086cb": (
        "dtb（133,939 B），**缺** DP dai-link；设备卡上 itb 用的就是它"
    ),
}

CARD_ITB = "/data/local/tmp/w09root/dby-w09-kubuntu.itb"
SD_TMP = "/sdcard/w09-card.itb"


def pull_from_device(dst: Path) -> Path:
    """从设备把卡上的 itb 拉下来。设备必须在鸿蒙侧（adb 可见）且已 root。"""
    subprocess.run(
        ["adb", "shell", f'su -c "cp {CARD_ITB} {SD_TMP} && chmod 644 {SD_TMP}"'],
        check=True, capture_output=True,
    )
    subprocess.run(["adb", "pull", SD_TMP, str(dst)], check=True, capture_output=True)
    subprocess.run(["adb", "shell", f"rm -f {SD_TMP}"], capture_output=True)
    return dst


def find_kernel(d: bytes) -> tuple[int, bytes] | None:
    """找 FIT 里的 kernel：gzip 流解压后以 arm64 Image header 的 code0 开头。

    不能按 gzip 魔数第几个来猜 —— FIT 里 ramdisk 也是 gzip，顺序不保证。
    """
    magic = bytes.fromhex("4d5a40fa")  # `b` 指令，arm64 Image 的第一条
    i = d.find(b"\x1f\x8b\x08")
    while i >= 0:
        try:
            o = zlib.decompressobj(16 + zlib.MAX_WBITS)
            out = o.decompress(d[i:i + 20_000_000]) + o.flush()
            if out[:4] == magic:
                return i, out
        except Exception:
            pass
        i = d.find(b"\x1f\x8b\x08", i + 1)
    return None


def find_dtb(d: bytes) -> list[tuple[int, bytes]]:
    """找所有看起来像完整 dtb 的 FDT blob（按 totalsize 校验，排除误命中）。"""
    out = []
    i = 0
    while True:
        i = d.find(b"\xd0\x0d\xfe\xed", i)
        if i < 0:
            break
        total = struct.unpack(">I", d[i + 4:i + 8])[0]
        if 50_000 < total < 500_000 and i + total <= len(d):
            out.append((i, d[i:i + total]))
        i += 1
    return out


def describe(sha: str) -> str:
    return KNOWN.get(sha, "**未登记** —— 若这是新产物，请把来历补进本文件的 KNOWN")


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args[0] == "--from-device":
        dst = Path("/tmp/w09-card.itb")
        print(f"从设备拉取 {CARD_ITB} …")
        pull_from_device(dst)
    else:
        dst = Path(args[0])

    d = dst.read_bytes()
    print(f"文件   : {dst}  {len(d):,} B")
    print(f"sha256 : {hashlib.sha256(d).hexdigest()}")

    # FIT 描述与创建时间：dumpimage 有现成的解析，别自己重写
    try:
        listing = subprocess.run(
            ["dumpimage", "-l", str(dst)], capture_output=True, text=True, timeout=60
        ).stdout
        for line in listing.splitlines()[:3]:
            print(f"  {line.strip()}")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        print("  （无 dumpimage，跳过 FIT 描述）")

    print()
    k = find_kernel(d)
    if k:
        off, img = k
        sha = hashlib.sha256(img).hexdigest()
        ver = ""
        p = img.find(b"Linux version")
        if p >= 0:
            ver = img[p:p + 90].decode("ascii", "replace").split("(")[0].strip()
        print(f"kernel @0x{off:x}")
        print(f"  大小   : {len(img):,} B")
        print(f"  sha256 : {sha}")
        print(f"  版本串 : {ver}")
        print(f"  判读   : {describe(sha)}")
    else:
        print("kernel : 未找到（FIT 里没有以 arm64 header 开头的 gzip 流）")

    print()
    for off, blob in find_dtb(d):
        sha = hashlib.sha256(blob).hexdigest()
        print(f"fdt @0x{off:x}")
        print(f"  大小   : {len(blob):,} B")
        print(f"  sha256 : {sha}")
        print(f"  判读   : {describe(sha)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
