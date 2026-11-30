#!/usr/bin/env python3
"""解析 `nvt-pen-frame:` hexdump，把整帧 1585 个 16 位节点还原出来，
重点看驱动从没读过的那段（节点 0..892）。

驱动布局（novatek-n9z.h）：
  NVT_PEN_NODE_OFFSET = 12     节点 i 的字节偏移 = 12 + 2i（小端）
  NVT_PEN_X_OFF       = 893    X 通道 32 条线，步长 1
  NVT_PEN_Y_BASE0     = 989    Y 通道 0，50 槽，步长 4，4 个相位
  NVT_PEN_Y_BASE1     = 1385   Y 通道 1，同上
  NVT_PEN_NODE_MAX    = 1584

用法：
  pen-raw.py FILE                概览（每帧 X/Y 峰、未读段统计）
  pen-raw.py FILE --dump 0 200   打印节点区间
  pen-raw.py FILE --diff         未读段逐帧差值（找随状态变化的字段）
"""
import re
import sys
import argparse

NODE_OFF = 12
X_OFF, X_LINES = 893, 32
Y0, Y1 = 989, 1385
Y_SLOTS, Y_STRIDE, Y_PHASES = 50, 4, 4
NODE_MAX = 1584

RE = re.compile(r"nvt-pen-frame:\s+([0-9a-f]{8}):\s+((?:[0-9a-f]{2} ?)+)")


def parse(path):
    """返回 [(t, bytearray)]，按 offset 回退切帧；残缺帧保留但标记。"""
    frames, cur, last = [], bytearray(4096), None
    t_first = None
    for line in open(path, errors="replace"):
        m = RE.search(line)
        if not m:
            continue
        off = int(m.group(1), 16)
        data = bytes(int(b, 16) for b in m.group(2).split())
        tm = re.search(r"\[\s*([0-9]+\.[0-9]+)\]", line)
        t = float(tm.group(1)) if tm else 0.0
        if off <= (last if last is not None else -1):
            if last is not None:
                frames.append((t_first, cur, first_off))
            cur = bytearray(4096)
            t_first = t
            first_off = off
        elif last is None:
            t_first, first_off = t, off
        cur[off:off + len(data)] = data
        last = off
    if last is not None:
        frames.append((t_first, cur, first_off))
    return frames


def nodes(buf):
    """整帧还原成节点值列表；越界返回 0。"""
    out = []
    for i in range(NODE_MAX + 1):
        o = NODE_OFF + 2 * i
        out.append(buf[o] | (buf[o + 1] << 8) if o + 1 < len(buf) else 0)
    return out


def ychannel(v, base):
    return [v[base + s * Y_STRIDE + p] for s in range(Y_SLOTS) for p in range(Y_PHASES)]


def peak(arr):
    m = max(arr)
    return arr.index(m), m


def cmd_overview(frames):
    print(f"帧数 {len(frames)}")
    for n, (t, buf, foff) in enumerate(frames):
        v = nodes(buf)
        xi, xm = peak(v[X_OFF:X_OFF + X_LINES])
        y0 = ychannel(v, Y0)
        y1 = ychannel(v, Y1)
        y0i, y0m = peak(y0)
        y1i, y1m = peak(y1)
        head = v[0:24]
        print(f"\n#{n} t={t:.6f} 起始偏移 {foff:#x}"
              f"{'  ⚠ 残缺（前面 %d 字节丢了）' % foff if foff else ''}")
        print(f"  X  峰 @线 {xi:2d} = {xm:5d}   (32 线: {v[X_OFF:X_OFF + X_LINES]})")
        print(f"  Y0 峰 @槽 {y0i:3d}/相位{y0i % Y_PHASES} = {y0m:5d}")
        print(f"  Y1 峰 @槽 {y1i:3d}/相位{y1i % Y_PHASES} = {y1m:5d}")
        print(f"  头 24 节点: {head}")
        unr = v[:X_OFF]
        nz = [(i, x) for i, x in enumerate(unr) if x]
        print(f"  未读段 0..892: 非零 {len(nz)} 个，最大 {max(unr) if unr else 0}")
        print(f"    前 40: {unr[:40]}")


def cmd_dump(frames, a, b):
    for n, (t, buf, _) in enumerate(frames):
        v = nodes(buf)
        print(f"\n== 帧 #{n} t={t:.6f}  节点 {a}..{b}")
        for i in range(a, min(b, NODE_MAX) + 1):
            print(f"  [{i:4d}] {v[i]:5d}", end="")
            if (i - a) % 6 == 5:
                print()
        print()


def cmd_diff(frames):
    """未读段（0..892）逐帧对比：找出只在部分帧里变化的字段。"""
    vs = [nodes(buf) for _, buf, _ in frames]
    n = len(vs)
    changed = []
    for i in range(X_OFF):
        col = [v[i] for v in vs]
        if max(col) != min(col):
            changed.append((i, col))
    print(f"未读段 0..892 里「跨帧变化」的节点：{len(changed)} 个 / {X_OFF}")
    for i, col in changed:
        print(f"  [{i:4d}] " + " ".join(f"{x:5d}" for x in col))
    print(f"\n恒定非零（可能是常量/校准）：")
    fixed = [(i, vs[0][i]) for i in range(X_OFF) if vs[0][i] and
             all(v[i] == vs[0][i] for v in vs)]
    for i, x in fixed[:60]:
        print(f"  [{i:4d}] = {x}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--dump", nargs=2, type=int)
    ap.add_argument("--diff", action="store_true")
    a = ap.parse_args()
    frames = parse(a.log)
    if not frames:
        print("没解析出帧", file=sys.stderr)
        return 1
    if a.dump:
        cmd_dump(frames, *a.dump)
    elif a.diff:
        cmd_diff(frames)
    else:
        cmd_overview(frames)
    return 0


if __name__ == "__main__":
    sys.exit(main())
