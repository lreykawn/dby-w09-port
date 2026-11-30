#!/usr/bin/env python3
"""拿真实 /dev/shm/pen-trace 回放笔桥的去抖，A/B 两套参数。

为什么要有这个：笔桥的默认值（--edge-min / --edge-band / --denoise-*）
全是靠「用户正常使用留下的 trace」标定的，改一次就得证明「书写没变差、
抖动没有变多」。而设备上的笔桥是要跑起来的服务，没法拿它做实验；
人工试笔又要占用用户。这个脚本把笔桥模块本身 import 进来，只喂
`Pen._denoise()`，不动任何设备，几秒钟就能给出数字。

关掉某项新逻辑的办法是把它调到「永不触发」的值（例如 --a-edge-min
1000000000），这样两组 A/B 跑的是**同一份代码**，差异只来自这一条判据。

用法：

    # 比较「贴边例外 开 vs 关」在同一份 trace 上的差别
    tools/pen-replay.py ~/pen-trace \\
        --a-edge-min 140 --b-edge-min 1000000000

    # 看角落那段逐帧的新旧输出
    tools/pen-replay.py ~/pen-trace --from 76.4 --to 77.0 --verbose

判读要点：
  · 「书写总位移」必须基本不变 —— 变了说明动了书写路径，那是回归；
  · 「输入静止时输出仍移动」是抖动的一阶指标，只能变小不能变大；
  · 「边缘带悬停位移」涨一点是正常的（那是跟着真实落点走，不是噪声）。

trace 格式（10 列，笔桥 --trace 写出）：
    t 压力 amp0 amp1 面板原始x 原始y 去抖后x 去抖后y 映射x 映射y
注意它写在 HID 压力分支里（≈71 Hz），**相邻行完全相同不代表坐标被冻结**，
只代表这段时间没有新的面板帧 —— 驱动只在坐标变化时才 input_sync()。
"""

import argparse
import copy
import importlib.util
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PEN = os.path.join(
    HERE, "..", "..", "k72", "dist", "pkg", "layer",
    "usr", "local", "lib", "matepad", "matepad-pen.py")


class VClock:
    """把笔桥看到的时间换成 trace 里的时间。

    笔桥有一堆按时间窗生效的逻辑（抬笔冻结 300 ms、按下后贴边不许往回收
    150 ms、看门狗 400 ms），真实回放要跑 1151 s 才能覆盖一遍。这里把
    `mod.time` 换掉，`time.monotonic()` 返回 trace 的 t —— 时间窗就按 trace
    的真实节拍走，一次回放几秒钟跑完。
    """

    def __init__(self):
        self.t = 0.0

    def monotonic(self):
        return self.t

    def __getattr__(self, k):
        return getattr(time, k)


def load_pen(path):
    spec = importlib.util.spec_from_file_location("penmod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # main() 会 Pen(args) 然后 pen.run()；换成桩把实例留住，不真的跑循环。
    mod.Pen.run = lambda self: setattr(mod.Pen, "_INST", self)
    mod.Pen.note = lambda self, *a: None
    argv = sys.argv
    sys.argv = ["matepad-pen.py"]
    try:
        mod.main()
    finally:
        sys.argv = argv
    return mod


def read_trace(path):
    rows = []
    with open(path) as f:
        for ln in f:
            p = ln.split()
            # 10 列 = 旧格式；13 列 = 末尾多了 pen/touch/压力输出（2026-11-28）。
            # 两种都要能读，只取前 10 列。
            if len(p) < 10:
                continue
            try:
                rows.append([float(p[0])] + [int(x) for x in p[1:10]])
            except ValueError:
                continue
    if not rows:
        sys.exit("trace 里没有可用行（至少要 10 列）")
    return rows


def replay(pen, rows, overrides, clock):
    p = copy.copy(pen)
    p.args = copy.copy(pen.args)
    for k, v in overrides.items():
        setattr(p.args, k, v)
    p.fx = p.fy = None
    p.amp_prev = -1
    p.last_rx = p.last_ry = None
    p.last_touch_end = 0.0
    p.touch = False
    p.pressure = 0
    p.tip_down = False
    p.edge_hold_until = 0.0
    p.oe_t = 0.0
    p.oe_vx = 0.0
    p.oe_vy = 0.0
    p.oe_px = None
    p.oe_py = None
    p.gm_buf = []
    out = []
    prev_t = None
    t0 = rows[0][0]
    for r in rows:
        clock.t = r[0] - t0          # 虚拟时钟跟着 trace 走
        p.dt = (r[0] - prev_t) if prev_t is not None else 0.004
        prev_t = r[0]
        p.amp_now = r[2]
        p.pressure = r[1]
        p._track_tip()               # 与主循环同一份逻辑（含按下沿的贴边窗口）
        out.append(p._denoise(r[4], r[5]))
    return out


def libinput_tablet_smooth(out, rows, n=4):
    """模拟 libinput 1.25 的 `tablet_smoothen_axes()`。

    我们的虚拟笔报了 BTN_TOOL_PEN + INPUT_PROP_DIRECT，libinput 会把它当
    tablet 处理，于是除了桥层的滤波之外，**下游还有一层 4 帧滑动平均**。
    群延迟 (n-1)/2 = 1.5 帧，@71 Hz ≈ 21 ms。

    libinput 在 ENTERING_CONTACT / LEAVING_CONTACT 时 `tablet_history_reset()`，
    这里用「压力从 0 变非 0 或反之」当作接触边界，用同一规则清历史。
    不模拟这一层的话，A/B 出来的数字只反映桥层，量不出用户真正看到的轨迹。
    """
    hist = []
    res = []
    prev_contact = None
    for i, (x, y) in enumerate(out):
        contact = rows[i][1] > 0
        if prev_contact is not None and contact != prev_contact:
            hist = []                      # 接触状态变了 → libinput 清历史
        prev_contact = contact
        hist.append((x, y))
        if len(hist) > n:
            hist.pop(0)
        res.append((int(round(sum(p[0] for p in hist) / len(hist))),
                    int(round(sum(p[1] for p in hist) / len(hist)))))
    return res


def stats(rows, out, pen, band):
    steps = [max(abs(out[i][0] - out[i - 1][0]), abs(out[i][1] - out[i - 1][1]))
             for i in range(1, len(out))]
    q = sorted(steps)

    def d(i):
        return abs(out[i][0] - out[i - 1][0]) + abs(out[i][1] - out[i - 1][1])

    crawl = sum(d(i) for i in range(1, len(out))
                if rows[i][4] == rows[i - 1][4] and rows[i][5] == rows[i - 1][5])
    hover = sum(d(i) for i in range(1, len(out)) if rows[i][1] == 0)
    ink = sum(d(i) for i in range(1, len(out))
              if rows[i][1] > pen.args.tip)
    eh = sum(d(i) for i in range(1, len(out))
             if rows[i][1] == 0 and (
                 rows[i][4] <= band or rows[i][4] >= pen.x_max - band
                 or rows[i][5] <= band or rows[i][5] >= pen.y_max - band))
    # 「会被人眼注意到的跳变」：悬停段单帧 >20 px / >50 px 的帧数。
    # 总位移这个指标把「人手真实微动」也算进去了，只能做参考；
    # 这两个才是用户说的「晃」和「大范围漂移」。
    hv20 = sum(1 for i in range(1, len(out))
               if rows[i][1] == 0 and steps[i - 1] > 20)
    hv50 = sum(1 for i in range(1, len(out))
               if rows[i][1] == 0 and steps[i - 1] > 50)
    ink50 = sum(1 for i in range(1, len(out))
                if rows[i][1] > pen.args.tip and steps[i - 1] > 50)
    hv = sum(1 for i in range(1, len(out)) if rows[i][1] == 0)
    return {
        "单帧位移 中位": q[len(q) // 2],
        "单帧位移 p95": q[int(len(q) * .95)],
        "单帧位移 p99": q[int(len(q) * .99)],
        "单帧位移 最大": max(steps),
        "输入静止时输出仍移动": crawl,
        "悬停段总位移": hover,
        "书写段总位移": ink,
        "边缘带悬停位移": eh,
        "悬停帧数": hv,
        "悬停 >20px 帧": hv20,
        "悬停 >50px 帧": hv50,
        "书写 >50px 帧": ink50,
    }


def main():
    ap = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=__doc__.split("\n")[0])
    ap.add_argument("trace")
    ap.add_argument("--pen", default=DEFAULT_PEN, help="笔桥脚本路径")
    ap.add_argument("--band", type=int, default=60,
                    help="统计「边缘带」用的宽度（与 --edge-band 同一口径）")
    ap.add_argument("--from", dest="t0", type=float, default=None,
                    help="只看这段时间（秒，相对 trace 首行）")
    ap.add_argument("--to", dest="t1", type=float, default=None)
    ap.add_argument("--verbose", action="store_true",
                    help="逐帧打印 A/B 输出不同的帧（只看 --from/--to 窗口）")
    ap.add_argument("--screen", action="store_true",
                    help="统计前叠加 libinput 的 4 帧均值（用户真正看到的轨迹）")
    # A/B 两套 overrides，键名就是 args 的属性名
    ap.add_argument("--a-edge-min", type=int)
    ap.add_argument("--b-edge-min", type=int)
    ap.add_argument("--a-edge-band", type=int)
    ap.add_argument("--b-edge-band", type=int)
    ap.add_argument("--a-edge-hold-ms", type=int)
    ap.add_argument("--b-edge-hold-ms", type=int)
    ap.add_argument("--a-denoise-alpha", type=float)
    ap.add_argument("--b-denoise-alpha", type=float)
    ap.add_argument("--a-denoise-slop", type=int)
    ap.add_argument("--b-denoise-slop", type=int)
    ap.add_argument("--a-denoise-snap", type=int)
    ap.add_argument("--b-denoise-snap", type=int)
    ap.add_argument("--a-hover-jump-mode", type=int, choices=(0, 1),
                    help="0=与输出比(旧) 1=与上帧原始坐标比")
    ap.add_argument("--b-hover-jump-mode", type=int, choices=(0, 1))
    ap.add_argument("--a-hover-jump", type=int, help="离群帧门限，0=关闭")
    ap.add_argument("--b-hover-jump", type=int)
    ap.add_argument("--a-hover-jump-ok", type=int)
    ap.add_argument("--b-hover-jump-ok", type=int)
    ap.add_argument("--a-hover-jump-confirm", type=int)
    ap.add_argument("--b-hover-jump-confirm", type=int)
    ap.add_argument("--a-hover-filter", type=int, choices=(0, 1, 2),
                    help="0=EMA(旧) 1=一欧元 2=几何中值")
    ap.add_argument("--b-hover-filter", type=int, choices=(0, 1, 2))
    ap.add_argument("--a-hover-geo-window", type=int)
    ap.add_argument("--b-hover-geo-window", type=int)
    ap.add_argument("--a-hover-min-cutoff", type=float)
    ap.add_argument("--b-hover-min-cutoff", type=float)
    ap.add_argument("--a-hover-beta", type=float)
    ap.add_argument("--b-hover-beta", type=float)
    ap.add_argument("--a-hover-d-cutoff", type=float)
    ap.add_argument("--b-hover-d-cutoff", type=float)
    a = ap.parse_args()

    mod = load_pen(a.pen)
    pen = mod.Pen._INST
    clock = VClock()
    mod.time = clock              # 笔桥里的 time.monotonic() 从此跟着 trace 走
    pen.t_start = 0.0
    pen.x_max, pen.y_max = 1599, 2559      # 面板 absinfo（驱动定死）
    rows = read_trace(a.trace)
    t0 = rows[0][0]

    A, B = {}, {}
    for k in ("edge_min", "edge_band", "edge_hold_ms",
              "denoise_alpha", "denoise_slop", "denoise_snap",
              "hover_filter", "hover_min_cutoff", "hover_beta",
              "hover_d_cutoff", "hover_geo_window",
              "hover_jump", "hover_jump_ok", "hover_jump_confirm",
              "hover_jump_mode"):
        va = getattr(a, "a_" + k)
        vb = getattr(a, "b_" + k)
        if k == "hover_jump_mode":
            va = {0: "out", 1: "raw"}.get(va) if va is not None else None
            vb = {0: "out", 1: "raw"}.get(vb) if vb is not None else None
        if k == "hover_filter":
            # CLI 上用 0/1，笔桥的 argparse 是 ema/oneeuro，这里转一次
            m = {0: "ema", 1: "oneeuro", 2: "geomedian"}
            va = m.get(va) if va is not None else None
            vb = m.get(vb) if vb is not None else None
        if va is not None:
            A[k] = va
        if vb is not None:
            B[k] = vb
    out_a = replay(pen, rows, A, clock)
    out_b = replay(pen, rows, B, clock)

    print("trace %s：%d 行 / %.1f s" % (a.trace, len(rows), rows[-1][0] - t0))
    print("A %s（边缘带 %d）" % (A or "{}（默认）", A.get("edge_band", a.band)))
    print("B %s（边缘带 %d）\n" % (B or "{}（默认）", B.get("edge_band", a.band)))

    oa, ob = out_a, out_b
    if a.screen:
        oa = libinput_tablet_smooth(out_a, rows)
        ob = libinput_tablet_smooth(out_b, rows)
        print("（已叠加 libinput 的 4 帧均值，这一栏才是用户真正看到的轨迹）\n")
    sa = stats(rows, oa, pen, a.band)
    sb = stats(rows, ob, pen, a.band)
    print("%-22s %12s %12s %10s" % ("指标", "A", "B", "变化"))
    for k in sa:
        va, vb = sa[k], sb[k]
        if isinstance(va, float):
            print("%-22s %12.3f %12.3f" % (k, va, vb))
        else:
            pct = ("%+8.2f%%" % (100.0 * (vb - va) / va)) if va else "—"
            print("%-22s %12d %12d %10s" % (k, va, vb, pct))

    diff = [i for i in range(len(oa)) if oa[i] != ob[i]]
    print("\n输出不同的帧 %d / %d（%.2f%%）"
          % (len(diff), len(out_a), 100.0 * len(diff) / len(out_a)))

    if a.verbose:
        print("\n t(s)    压  amp0  面板原始      A 输出       B 输出")
        for i in diff:
            t = rows[i][0] - t0
            if a.t0 is not None and t < a.t0:
                continue
            if a.t1 is not None and t > a.t1:
                continue
            print("%8.3f %5d %5d  (%4d,%4d)  (%4d,%4d)  (%4d,%4d)" % (
                t, rows[i][1], rows[i][2], rows[i][4], rows[i][5],
                oa[i][0], oa[i][1], ob[i][0], ob[i][1]))


if __name__ == "__main__":
    main()
