#!/usr/bin/env python3
"""pen-frames.py —— 从内核原始笔帧 hexdump 还原线阵列，对比两种坐标估计器。

数据从哪来（设备侧，被动采集，不需要人工按点采样）：

    echo 400 | sudo tee /sys/module/novatek_n9z/parameters/dump_pen_count
    echo 2   | sudo tee /sys/module/novatek_n9z/parameters/dump_pen_stride
    sudo dmesg -w | grep --line-buffered 'nvt-pen-frame: ' > pen-frames.txt

`dump_pen_count` 是 core 里现成的开关，只导出识别为笔扫描的帧，所以
只要笔在面板上就有数据，笔一走就没有 —— 不用让人配合做任何动作。

两种估计器：

  legacy  驱动原来的 argmax + 单侧线性插值（novatek-n9z-afe.c 的
          nvt_pen_q16，只用到峰和左右各一点，最多偏半条线）
  ctd     鸿蒙 libtsa.so CTD_BasicCalculation 的等价实现：减基线后的
          整窗加权质心，单位 Q14 线号（nvt_pen_ctd）

指标为什么用「5 帧局部线性拟合残差」：没有真值（不知道笔尖的物理位置），
所以只能比较**平滑性**。真值在 5 帧内近似线性，拟合残差就是估计噪声；
量化跳变（legacy 的整条线台阶）会表现为大残差，而真实运动不会。
两种估计器吃的是同一批帧，残差小的那个更接近真实轨迹。

用法：
    tools/pen-frames.py pen-frames.txt
    tools/pen-frames.py pen-frames.txt --win 3 --min 40 --verbose
    tools/pen-frames.py pen-frames.txt --csv /tmp/frames.csv
"""

import argparse
import re
import sys

# 与 novatek-n9z.h 保持一致，改那边这里必须一起改
NVT_FRAME_NODE_OFFSET = 6      # PREAMBLE 2 + STATUS 4
NVT_PEN_SYNC_LEN = 4
NVT_PEN_NODE_OFFSET = NVT_FRAME_NODE_OFFSET + NVT_PEN_SYNC_LEN + 2   # 12
NVT_PEN_X_OFF = 893
NVT_PEN_X_LINES = 32
NVT_PEN_Y_BASE0 = 989
NVT_PEN_Y_BASE1 = 1385
NVT_PEN_Y_PHASES = 4
NVT_PEN_Y_SLOTS = 50
NVT_PEN_Y_STRIDE = 4
NVT_COLS = 32
NVT_ROWS = 50
X_MAX = 1600
Y_MAX = 2560

PEN_SYNC = b"\xa5\x5a\x5a\xa5"

# dmesg 行首的 [ 3603.195340] 时间戳。print_hex_dump 一行一次 printk，
# 同一帧的 204 行时间戳只差几微秒，所以取第一行的就够。
TS_RE = re.compile(r"^\[\s*([0-9]+\.[0-9]+)\]")
LINE_RE = re.compile(r"nvt-pen-frame: ([0-9a-fA-F]{8}): ((?:[0-9a-fA-F]{2} ?)+)")


def parse_dump(path):
    """把 hexdump 按 offset 归并成帧，返回 [(时间戳, 帧字节)]。

    每帧都从 offset 0 重新开始；中间缺行（journal 丢消息）就整帧作废，
    避免拿半帧去算坐标。
    """
    frames, cur, expect, ts0, ts = [], bytearray(), 0, None, None
    with open(path, "rb") as f:
        for raw in f:
            line = raw.decode("ascii", "replace")
            m = LINE_RE.search(line)
            if not m:
                continue
            t = TS_RE.match(line)
            now = float(t.group(1)) if t else (ts or 0.0)
            off = int(m.group(1), 16)
            data = bytes(int(b, 16) for b in m.group(2).split())
            if off == 0:
                if cur and expect > 0:
                    frames.append((ts0, bytes(cur)))
                cur, expect, ts0 = bytearray(), 0, now
            if off != expect:
                cur, expect = bytearray(), -1      # 丢行，作废
                continue
            cur += data
            expect = off + len(data)
            ts = now
    if cur and expect > 0:
        frames.append((ts0, bytes(cur)))
    return frames


def group_bursts(frames, gap=0.1):
    """采集是分批的（每批 40 帧连抓），批与批之间隔好几秒。

    必须切开：跨批的「相邻帧」其实是不同时刻的两个位置，直接算位移会
    得到上千像素的假跳变（上一版就栽在这，p95 算出 1115 px）。
    """
    out = []
    for item in frames:
        if out and item[0] - out[-1][-1][0] <= gap:
            out[-1].append(item)
        else:
            out.append([item])
    return out


def node(buf, idx):
    o = NVT_PEN_NODE_OFFSET + idx * 2
    return buf[o] | (buf[o + 1] << 8)


def x_lines(buf):
    return [node(buf, NVT_PEN_X_OFF + i) for i in range(NVT_PEN_X_LINES)]


def y_track(buf, base):
    """复刻 nvt_pen_y_track：4 个相位里挑峰值最大的，取出 50 个槽。"""
    best_phase, best_amp = 0, 0
    for ph in range(NVT_PEN_Y_PHASES):
        peak = 0
        for i in range(NVT_PEN_Y_SLOTS):
            v = node(buf, base + ph + i * NVT_PEN_Y_STRIDE)
            if v > peak:
                peak = v
        if peak > best_amp:
            best_amp, best_phase = peak, ph
    vals = [node(buf, base + best_phase + i * NVT_PEN_Y_STRIDE)
            for i in range(NVT_PEN_Y_SLOTS)]
    return vals, best_amp


def q16_legacy(vals):
    n = len(vals)
    best = 0
    for i in range(1, n):
        if vals[i] > vals[best]:
            best = i
    q = ((best * 1024 + 512) << 4)
    if 0 < best < n - 1:
        peak, left, right = vals[best], vals[best - 1], vals[best + 1]
        lo = min(left, right)
        den = peak - lo
        if den:
            step = ((max(left, right) - lo) << 14) // den
            q += step // 2 if right >= left else -step // 2
    return q


def q16_ctd(vals, win, ctd_min):
    n = len(vals)
    best = max(range(n), key=lambda i: vals[i])
    if win:
        lo_i = max(best - win, 0)
        hi_i = min(best + win, n - 1)
    else:
        lo_i, hi_i = 0, n - 1
    base = min(vals[lo_i:hi_i + 1])
    if vals[best] - base < ctd_min:
        return q16_legacy(vals)          # 与驱动一致：退回取峰
    sum_w = sum_iw = 0
    for i in range(lo_i, hi_i + 1):
        w = vals[i] - base if vals[i] > base else 0
        sum_w += w
        sum_iw += i * w
    if not sum_w:
        return q16_legacy(vals)
    # 驱动是 div_s64(sum_iw << 14, sum_w)，s64 向零截断
    num = sum_iw << 14
    q = abs(num) // sum_w
    q = q if num >= 0 else -q
    # 补半个节距：质心以线号 i 为坐标，旧路径把线 i 的槽中心定在
    # i+0.5；不补会有 0.5 条线的系统平移（X 25 px）。
    return q + 8192


def to_px(q16, mx, nodes):
    px = q16 * mx // (nodes * 16384)      # 驱动：div_s64(q16*max, nodes*16384)
    return max(0, min(px, mx - 1))


def fit_residuals(seq, half=2):
    """滑动窗口（默认 2*half+1 = 5 帧）做一次最小二乘直线拟合，返回残差。

    端点不足窗口的帧跳过，所以返回列表长度比输入短。
    """
    out = []
    n = len(seq)
    for i in range(half, n - half):
        ys = seq[i - half:i + half + 1]
        xs = list(range(len(ys)))
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        k = sxy / sxx if sxx else 0.0
        b = my - k * mx
        res = [abs(y - (k * x + b)) for x, y in zip(xs, ys)]
        out.append(res[half])
    return out


def pct(v, p):
    if not v:
        return 0.0
    s = sorted(v)
    return s[min(int(len(s) * p / 100.0), len(s) - 1)]


def summarize(name, xs, ys):
    """xs/ys 是逐帧像素坐标。残差按轴分别算再取两者较大值。"""
    rx = fit_residuals(xs)
    ry = fit_residuals(ys)
    r = [max(a, b) for a, b in zip(rx, ry)]
    print("  %-8s 残差 px:  p50 %5.2f  p95 %6.2f  p99 %6.2f  max %7.2f"
          % (name, pct(r, 50), pct(r, 95), pct(r, 99), max(r) if r else 0))
    dx = [abs(xs[i] - xs[i - 1]) for i in range(1, len(xs))]
    dy = [abs(ys[i] - ys[i - 1]) for i in range(1, len(ys))]
    d = [max(a, b) for a, b in zip(dx, dy)]
    print("  %-8s 单帧位移: p50 %5.1f  p95 %6.1f  p99 %6.1f  max %7.1f"
          % ("", pct(d, 50), pct(d, 95), pct(d, 99), max(d) if d else 0))
    return r, d


def merge_q(q0, q1, a0, a1):
    return (q0 * a0 + q1 * a1) // (a0 + a1) if a0 + a1 else q0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dump")
    ap.add_argument("--win", type=int, default=3, help="质心窗口半宽(线)")
    ap.add_argument("--min", dest="ctd_min", type=int, default=40,
                    help="质心要求的最小峰减基线")
    ap.add_argument("--contact-amp", type=int, default=1200,
                    help="amp0 超过此值算「接触」，否则算「悬停」")
    ap.add_argument("--gap", type=float, default=0.1,
                    help="相邻帧时间差超过此值就切开（秒）")
    ap.add_argument("--min-amp", type=int, default=260,
                    help="丢弃 amp0 低于此值的帧：导出发生在幅度判定之前，"
                         "驱动本身也是在这个门限以下不出坐标")
    ap.add_argument("--csv")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    raw = parse_dump(args.dump)
    sync = b"\xa5\x5a\x5a\xa5"
    good = [(t, f) for t, f in raw
            if f[NVT_FRAME_NODE_OFFSET:NVT_FRAME_NODE_OFFSET + 4] == sync]
    if args.min_amp > 0:
        before = len(good)
        good = [(t, f) for t, f in good
                if y_track(f, NVT_PEN_Y_BASE0)[1] >= args.min_amp]
        dropped = before - len(good)
    if not good:
        sys.exit("没解析到笔帧 —— 检查 dump 里有没有 'nvt-pen-frame: '")
    bursts = group_bursts(good, args.gap)
    print("帧 %d 个（同步字正确 %d，丢 amp0<%d 的 %d 个），无间隙切成 %d 批，"
          "各批帧数 %s"
          % (len(raw), len(good) + (dropped if args.min_amp > 0 else 0),
             args.min_amp, dropped if args.min_amp > 0 else 0, len(bursts),
             ",".join(str(len(b)) for b in bursts)))

    FUSION = {
        "amp加权": lambda a0, a1, q0, q1:
            (q0 * a0 + q1 * a1) // (a0 + a1) if a0 + a1 else q0,
        "取大的": lambda a0, a1, q0, q1: q0 if a0 >= a1 else q1,
        "仅通道0": lambda a0, a1, q0, q1: q0,
    }

    rows = []
    for b in bursts:
        brow = []
        for _ts, buf in b:
            xv = x_lines(buf)
            y0, amp0 = y_track(buf, NVT_PEN_Y_BASE0)
            y1, amp1 = y_track(buf, NVT_PEN_Y_BASE1)
            ql_x, ql_y0, ql_y1 = (q16_legacy(xv), q16_legacy(y0),
                                  q16_legacy(y1))
            qc_x, qc_y0, qc_y1 = (q16_ctd(xv, args.win, args.ctd_min),
                                  q16_ctd(y0, args.win, args.ctd_min),
                                  q16_ctd(y1, args.win, args.ctd_min))
            r = {"amp0": amp0, "amp1": amp1}
            for est, qy0, qy1, qx in (("l", ql_y0, ql_y1, ql_x),
                                      ("c", qc_y0, qc_y1, qc_x)):
                r["x" + est] = to_px(qx, X_MAX, NVT_COLS)
                for fname, f in FUSION.items():
                    r["%s|%s" % (est, fname)] = to_px(
                        f(amp0, amp1, qy0, qy1), Y_MAX, NVT_ROWS)
            brow.append(r)
        rows.append(brow)

    def metrics(group, xkey, ykey):
        xs = [r[xkey] for r in group]
        ys = [r[ykey] for r in group]
        if len(group) < 5:
            return [], []
        res = [max(a, b) for a, b in zip(fit_residuals(xs), fit_residuals(ys))]
        d = [max(abs(xs[i] - xs[i - 1]), abs(ys[i] - ys[i - 1]))
             for i in range(1, len(xs))]
        return res, d

    combos = [("legacy", "xl", "l|%s" % f) for f in FUSION] + \
             [("ctd", "xc", "c|%s" % f) for f in FUSION]

    for label, want in (("悬停", False), ("接触", True), ("全部", None)):
        segs = []
        for brow in rows:
            cur = []
            for r in brow:
                hit = r["amp0"] >= args.contact_amp
                if want is None or hit == want:
                    cur.append(r)
                elif cur:
                    segs.append(cur)
                    cur = []
            if cur:
                segs.append(cur)
        segs = [s for s in segs if len(s) >= 5]
        if not segs:
            print("\n[%s] 段太少，跳过" % label)
            continue
        n = sum(len(s) for s in segs)
        print("\n[%s] %d 帧 / %d 段" % (label, n, len(segs)))
        print("  %-8s %-8s %24s %22s" % ("估计器", "Y融合", "拟合残差 px",
                                         "单帧位移 px"))
        print("  %-8s %-8s %6s %7s %9s %6s %7s"
              % ("", "", "p50", "p95", "max", "p50", "p95"))
        for est, xk, yk in combos:
            res, dis = [], []
            for sgm in segs:
                a, b = metrics(sgm, xk, yk)
                res += a
                dis += b
            if not res:
                continue
            print("  %-8s %-8s %6.2f %7.2f %9.2f %6.1f %7.1f"
                  % (est, yk.split("|")[1], pct(res, 50), pct(res, 95),
                     max(res), pct(dis, 50), pct(dis, 95)))

    if args.verbose or args.csv:
        flat = [r for brow in rows for r in brow]
    if args.verbose:
        print("\n   idx  amp0  amp1   legacy(x,y)     ctd(x,y)     dx   dy")
        for i, r in enumerate(flat):
            print("  %4d %5d %5d   %4d,%4d      %4d,%4d   %4d %4d"
                  % (i, r["amp0"], r["amp1"], r["xl"], r["l|amp加权"],
                     r["xc"], r["c|amp加权"], r["xc"] - r["xl"],
                     r["c|amp加权"] - r["l|amp加权"]))
    if args.csv:
        with open(args.csv, "w") as f:
            f.write("i,burst,amp0,amp1,x_legacy,y_legacy,x_ctd,y_ctd,"
                    "y_l_max,y_l_c0,y_c_max,y_c_c0\n")
            i = 0
            for bi, brow in enumerate(rows):
                for r in brow:
                    f.write("%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n"
                            % (i, bi, r["amp0"], r["amp1"], r["xl"],
                               r["l|amp加权"], r["xc"], r["c|amp加权"],
                               r["l|取大的"], r["l|仅通道0"],
                               r["c|取大的"], r["c|仅通道0"]))
                    i += 1
        print("\n逐帧明细 -> %s" % args.csv)


if __name__ == "__main__":
    main()
