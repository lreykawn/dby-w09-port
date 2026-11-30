#!/usr/bin/env python3
"""lpunpack-lite —— 纯 stdlib 的 Android 动态分区(super)解析器。

为什么要自己写：MatePad 上既没有 `lpunpack` 也没有 `dmsetup`，只有 `losetup`。
而 `losetup -o/--sizelimit` 只能表达**一段连续**区间，逻辑分区却经常被切成多段
extent。所以这里走「按 extent 顺序把字节抠出来拼成平铺镜像」的路子，拼出来的
文件就是该分区逻辑上的完整内容，可以直接 `mount -t erofs -o ro`。

metadata 的起始偏移在 liblp 各版本里算得不一样（geometry 有 1 份还是 2 份），
所以不硬算，直接扫 HEADER_MAGIC 定位 —— 4 字节对齐扫 64 MiB 很快。

用法：
    lpunpack-lite.py /dev/sda37 --list
    lpunpack-lite.py /dev/sda37 --dump vendor -o /home/alice/hm/vendor.img

结构（android/system/core/fs_mgr/liblp）：
    LpMetadataGeometry  { u32 magic; u32 struct_size; u8 cksum[32];
                          u32 metadata_max_size; u32 metadata_slot_count;
                          u32 logical_block_size; }                    // 52 B
    LpMetadataHeader    { u32 magic; u16 major; u16 minor; u32 header_size;
                          u8 header_cksum[32]; u32 tables_size;
                          u8 tables_cksum[32];
                          4 × { u32 offset; u32 num_entries; u32 entry_size; } }
    LpMetadataPartition { char name[36]; u32 attrs; u32 first_extent;
                          u32 num_extents; u32 group; }               // 52 B packed
    LpMetadataExtent    { u64 num_sectors; u32 target_type;
                          u64 target_data; u32 target_source; }       // 24 B packed
"""

import argparse
import os
import struct
import sys

LP_RESERVED = 4096
GEOM_SIZE = 4096
GEOM_MAGIC = 0x616C4467          # "gDla"
HEADER_MAGIC = 0x414C5030        # "PLA0"
SCAN_LIMIT = 64 << 20

TYPE_NAMES = {0: "linear", 1: "zero"}


def pread_exact(fd, off, size):
    buf = os.pread(fd, size, off)
    if len(buf) != size:
        raise SystemExit("短读 off=%d want=%d got=%d" % (off, size, len(buf)))
    return buf


def find_geometry(fd, dev_size):
    for i in range(2):
        off = LP_RESERVED + i * GEOM_SIZE
        if off + 52 > dev_size:
            continue
        raw = pread_exact(fd, off, 52)
        magic, ssize, _c, max_size, slots, block = struct.unpack("<II32sIII", raw)
        if magic == GEOM_MAGIC and ssize == 52 and 0 < max_size <= (64 << 20) \
                and 1 <= slots <= 8 and block in (512, 4096):
            return {"idx": i, "max_size": max_size, "slots": slots,
                    "block": block}
    return None


def find_header(fd, dev_size):
    """扫 HEADER_MAGIC。header_size 必须是 128（v1.0 头部固定长度）。"""
    pos = LP_RESERVED
    step = 4096
    buf_off = pos
    buf = os.pread(fd, min(SCAN_LIMIT, dev_size - pos), pos)
    needle = struct.pack("<I", HEADER_MAGIC)
    while True:
        k = buf.find(needle)
        if k < 0:
            if len(buf) < SCAN_LIMIT or buf_off + len(buf) >= dev_size:
                return None
            buf_off += len(buf) - 3
            buf = os.pread(fd, min(SCAN_LIMIT, dev_size - buf_off), buf_off)
            continue
        off = buf_off + k
        if k % 4 == 0 and off + 128 <= dev_size:
            hsize = struct.unpack_from("<I", buf, k + 8)[0]
            p_es = struct.unpack_from("<I", buf, k + 80 + 8)[0]
            e_es = struct.unpack_from("<I", buf, k + 80 + 12 + 8)[0]
            if hsize == 128 and p_es == 52 and e_es == 24:
                return off
        buf = buf[k + 1:]
        buf_off = off + 1
    return None


def parse(fd, dev_size):
    geom = find_geometry(fd, dev_size)
    hoff = find_header(fd, dev_size)
    if hoff is None:
        raise SystemExit("找不到 LP metadata header，这不是 super 分区")
    hdr = pread_exact(fd, hoff, 128)
    magic, major, minor = struct.unpack_from("<IHH", hdr, 0)
    tsize = struct.unpack_from("<I", hdr, 44)[0]
    d = struct.unpack_from("<12I", hdr, 80)
    desc = {
        "partitions": (d[0], d[1], d[2]),
        "extents":    (d[3], d[4], d[5]),
        "groups":     (d[6], d[7], d[8]),
        "blocks":     (d[9], d[10], d[11]),
    }

    # 表偏移是相对**header 末尾**的（partitions 的 offset 就是 0），不是相对
    # header 起点 —— 按起点算会把 header 自身当成第一张表，分区名读成 "0PLA"。
    tbase = hoff + 128

    def read_table(key, fmt):
        off, num, esize = desc[key]
        if num == 0:
            return []
        raw = pread_exact(fd, tbase + off, num * esize)
        base = struct.calcsize(fmt)
        return [struct.unpack_from(fmt, raw, i * esize) for i in range(num)]

    parts = [{"name": n.rstrip(b"\0").decode("utf-8", "replace"),
              "first": fe, "num": ne}
             for (n, _a, fe, ne, _g) in read_table("partitions", "<36sIIII")]
    exts = [{"sectors": ns, "type": tt, "target": td}
            for (ns, tt, td, _ts) in read_table("extents", "<QIQI")]
    groups = [{"name": n.rstrip(b"\0").decode("utf-8", "replace")}
              for (n, _f, _m) in read_table("groups", "<36sIQ")]
    return geom, (major, minor), hoff, parts, exts, groups, tsize


def human(n):
    return "%.1f MiB" % (n / 1048576.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dump")
    ap.add_argument("--where", help="只打印偏移和字节数，供 losetup -o/--sizelimit 用")
    ap.add_argument("-o", "--out")
    args = ap.parse_args()

    fd = os.open(args.image, os.O_RDONLY)
    dev_size = os.lseek(fd, 0, os.SEEK_END)
    geom, ver, hoff, parts, exts, groups, tsize = parse(fd, dev_size)

    # --where 的输出会被 shell 直接 $() 取走，不能掺任何别的东西
    if not args.where:
        print("image    : %s  (%s)" % (args.image, human(dev_size)))
        print("geometry : 副本#%d  max_size=%d slots=%d block=%d"
              % (geom["idx"], geom["max_size"], geom["slots"], geom["block"]))
        print("metadata : v%d.%d  header@%d  tables=%d B  groups=%d"
              % (ver[0], ver[1], hoff, tsize, len(groups)))
        print("分区 %d 个 / extent %d 段" % (len(parts), len(exts)))
        tot = 0
        for p in parts:
            ex = exts[p["first"]:p["first"] + p["num"]]
            size = sum(e["sectors"] for e in ex) * 512
            tot += size
            kinds = ",".join(sorted({TYPE_NAMES.get(e["type"], "?") for e in ex}))
            print("  %-18s %12s  %2d ext  %s"
                  % (p["name"], human(size), len(ex), kinds))
        print("  合计 %s" % human(tot))

    if not args.dump and not args.where:
        os.close(fd)
        return

    if args.where:
        hit = [p for p in parts if p["name"] == args.where]
        if not hit:
            raise SystemExit("没有叫 %s 的分区" % args.where)
        ex = exts[hit[0]["first"]:hit[0]["first"] + hit[0]["num"]]
        if len(ex) != 1 or ex[0]["type"] != 0:
            raise SystemExit("%s 不是单段 linear（%d 段），只能用 --dump"
                             % (args.where, len(ex)))
        os.close(fd)
        print("%d %d" % (ex[0]["target"] * 512, ex[0]["sectors"] * 512))
        return

    hit = [p for p in parts if p["name"] == args.dump]
    if not hit:
        raise SystemExit("没有叫 %s 的分区（--list 看看）" % args.dump)
    p = hit[0]
    out = args.out or (args.dump + ".img")
    ex = exts[p["first"]:p["first"] + p["num"]]
    want = sum(e["sectors"] for e in ex) * 512
    done = 0
    with open(out, "wb") as w:
        for e in ex:
            n = e["sectors"] * 512
            if e["type"] == 1:
                w.write(b"\0" * n)
            else:
                off = e["target"] * 512
                left = n
                while left:
                    chunk = os.pread(fd, min(left, 8 << 20), off)
                    if not chunk:
                        raise SystemExit("extent 越界 off=%d" % off)
                    w.write(chunk)
                    off += len(chunk)
                    left -= len(chunk)
            done += n
            sys.stderr.write("\r  %s  %s / %s" % (args.dump, human(done), human(want)))
            sys.stderr.flush()
    sys.stderr.write("\n")
    os.close(fd)
    print("dump %s -> %s  %s" % (args.dump, out, human(done)))


if __name__ == "__main__":
    main()
