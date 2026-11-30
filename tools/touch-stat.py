#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""touch-stat —— 读 /dev/shm/touch-trace，判断「手触不好」是哪一层造成的。

为什么需要它：笔的 pen-trace 只在 BLE 压力包到达时写，笔没连的时候
一个字节都不留，而用户抱怨「手触」恰恰多在那种时候。所以笔桥另开了
一路 touch-trace（`--touch-trace`，服务默认 /dev/shm/touch-trace）。

列：
  t n max_axis max_press x y sup pen touch hover_sup
  # t d_penframes d_area d_edge d_shape d_multi d_lock

判读规则（本工具直接给结论，不用再翻代码）：
  · n>0 且 sup=1        → 手指被**笔桥**压掉（pen.touch / holdoff）
  · n=0 且 d_penframes>0 → 面板处在**笔模式**，固件本身就不发手指帧
  · d_lock>0            → 被驱动的**判掌时间窗**整块清零
  · d_area/d_edge/d_shape>0 → 对应判据在丢区域（区域级，不是整块）
  · 触点掉到 0 又很快回来  → **卡顿**（手指没离开），不是抬手

用法：
  ./touch-stat.py /path/to/touch-trace [--since 秒]
在设备上就地跑：  ssh <device> 'sudo /usr/local/bin/touch-stat'
"""
import sys

MIN_SESSION_GAP = 0.30   # 两段接触之间歇这么久算「抬手」
DROP_GAP = 0.30          # 掉到 0 后这么久内又回来 → 判为卡顿


def parse(path):
    frames, stats = [], []
    for line in open(path, errors="replace"):
        f = line.split()
        if len(f) < 8:
            continue
        try:
            if f[0] == "#":
                if len(f) >= 8:          # 头行没有数字，跳过
                    stats.append((float(f[1]), [int(x) for x in f[2:]]))
            elif len(f) >= 9:
                frames.append((float(f[0]),) + tuple(int(x) for x in f[1:]))
        except ValueError:
            continue
    return frames, stats


def pct(v, p):
    if not v:
        return 0
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    since = None
    for a in sys.argv[1:]:
        if a.startswith("--since="):
            since = float(a.split("=", 1)[1])
    frames, stats = parse(args[0])
    if since and frames:
        t0 = frames[-1][0] - since
        frames = [f for f in frames if f[0] >= t0]
        stats = [s for s in stats if s[0] >= t0]
    if not frames:
        print("trace 里没有记录 —— 这段时间没有手指按下去过。")
        return 0

    dur = frames[-1][0] - frames[0][0]
    touched = [f for f in frames if f[1] > 0]
    print("时段 %.1f s，记录 %d 行，其中手指在屏上 %d 行" %
          (dur, len(frames), len(touched)))

    # 1) 笔桥压制
    sup = [f for f in frames if f[6] and f[1] > 0]
    print("\n[笔桥压制] sup=1 且 n>0：%d 行" % len(sup))
    if sup:
        print("   → 手指被 pen.touch / holdoff 压掉了，问题在笔桥，不在驱动")

    # 2) 驱动判掌计数器
    if stats:
        names = ["笔帧", "面积判掌", "边缘判掌", "形状判掌", "触点过多", "判掌锁帧"]
        tot = [0] * len(names)
        for _, d in stats:
            for i in range(min(len(names), len(d))):
                tot[i] += max(d[i], 0)
        print("\n[驱动判据累计]")
        for n, v in zip(names, tot):
            if v:
                print("   %-6s %d" % (n, v))
        if not any(tot):
            print("   全 0 —— 驱动没丢过任何区域/帧")
        if tot[0]:
            per = tot[0] / max(dur, 1e-9)
            print("   笔帧速率 %.0f Hz（>10 说明面板大部分时间在笔模式，"
                  "手指帧被固件停掉是必然）" % per)
        if tot[5]:
            print("   → 判掌时间窗把整块面板清零了 %d 帧（≈%.0f ms 累计）"
                  % (tot[5], tot[5] * 8.3))

    # 3) 卡顿：掉到 0 又在 300 ms 内回来
    gaps = []
    down_since = None
    zero_since = None
    for t, n, *_ in frames:
        if n > 0:
            if zero_since is not None:
                gaps.append(t - zero_since)
                zero_since = None
            if down_since is None:
                down_since = t
        else:
            if down_since is not None:
                zero_since = t
                down_since = None
    if gaps:
        short = [g for g in gaps if g < DROP_GAP]
        print("\n[卡顿] 触点中断 %d 次，其中 %.0f ms 以内回来的 %d 次"
              % (len(gaps), DROP_GAP * 1000, len(short)))
        if short:
            print("   → 手指没离开却整块消失，p50 %.0f ms / max %.0f ms"
                  % (pct(short, .5) * 1000, max(short) * 1000))

    # 4) 信号强度
    pr = [f[3] for f in touched if f[3] > 0]
    ax = [f[2] for f in touched if f[2] > 0]
    if pr:
        print("\n[信号] 压力(=峰值/16) p10=%d p50=%d p90=%d；"
              "面积(=major/8) p50=%d p90=%d"
              % (pct(pr, .1), pct(pr, .5), pct(pr, .9),
                 pct(ax, .5) / 8, pct(ax, .9) / 8))
    return 0


if __name__ == "__main__":
    sys.exit(main())
