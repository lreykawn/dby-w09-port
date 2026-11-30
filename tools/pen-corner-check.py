#!/usr/bin/env python3
"""角落可达性检查：把 trace 里已有滤波结果过一遍 `_map_xy`，量两个上角。

为什么单独一个工具：`pen-replay.py` 比的是**滤波层**（`_denoise` 的输出），
而角落问题是**映射层**（`_edge_lift` + 旋转 + 缩放）。滤波输出到 pen-trace
的第 7、8 列是现成的，映射是纯函数、无状态，直接重算即可。

量三件事：
  ① 右上角（面板 px 大 + py 大）能到 stage_y 多少 —— 要 ≤32 才够得着 GNOME 顶栏
  ② 右下角（面板 px 小 + py 大）能到 stage_x 多少
  ③ 代价：有接触（p>0）的帧里，映射结果相对「线性理想」偏了多少，按区域分

用法：
  pen-corner-check.py trace.txt
  pen-corner-check.py trace.txt --b-corner-dead-x 120 --b-band 400
"""
import argparse
import importlib.util
import sys

DEFAULT_PEN = "/home/<user>/src/k72/dist/pkg/layer/usr/local/lib/matepad/matepad-pen.py"
P, Q = 1599, 2559          # 面板 absinfo（驱动定死）
STAGE_W, STAGE_H = 2560, 1600
ROT = 3                    # 横屏：lx=py, ly=xm-px


def load_pen(path):
    spec = importlib.util.spec_from_file_location("penmod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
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


def lift(v, maxv, dead, frac):
    return v  # 占位，实际用笔桥里的实现


def mapxy(mod, px, py, dead_x, cdead_x, dead_y, cdead_y, band, frac):
    """与 `Pen._map_xy` 同一套算术，只是参数从外面给。"""
    dx = mod.Pen._corner_dead(dead_x, cdead_x, py, Q, band)
    dy = mod.Pen._corner_dead(dead_y, cdead_y, px, P, band)
    px = mod.Pen._edge_lift(px, P, dx, frac)
    py = mod.Pen._edge_lift(py, Q, dy, frac)
    lx, ly = py, P - px                    # ROT==3
    # stage 尺寸按 mutter 的实测（abs*stage/(max+1)），笔桥里乘的是
    # (stage-1)/max，两边对消后就是线性，这里直接按 stage 算
    sx = lx * STAGE_W / (P + 1.0)
    sy = ly * STAGE_H / (Q + 1.0)
    return px, py, sx, sy


def run(mod, rows, cfg):
    dead_x, cdead_x, dead_y, cdead_y, band, frac = cfg
    out = []
    for r in rows:
        out.append(mapxy(mod, r[6], r[7], dead_x, cdead_x,
                         dead_y, cdead_y, band, frac))
    return out


def report(rows, out, tag):
    t0 = rows[0][0]
    # ① 右上角：filt_y 贴 Y 大端 + filt_x 贴 X 大端
    corner = [(r, o) for r, o in zip(rows, out) if r[7] >= 2400 and r[6] >= 1400]
    if corner:
        sy = sorted(o[3] for _, o in corner)
        leak = sum(1 for v in sy if v <= 32)
        print("  %s 右上角段 n=%d  stage_y: min=%.0f p10=%.0f p50=%.0f  能进顶栏(<=32) %d 帧 (%.1f%%)"
              % (tag, len(corner), sy[0], sy[len(sy) // 10], sy[len(sy) // 2],
                 leak, 100.0 * leak / len(corner)))
    # ② 右下角：filt_y 贴 Y 大端 + filt_x 贴 X 小端
    corner2 = [(r, o) for r, o in zip(rows, out) if r[7] >= 2400 and r[6] <= 200]
    if corner2:
        sx = sorted(o[2] for _, o in corner2)
        far = sum(1 for v in sx if v >= STAGE_W - 33)
        print("  %s 右下角段 n=%d  stage_x: max=%.0f p90=%.0f p50=%.0f  到最右(>=2527) %d 帧 (%.1f%%)"
              % (tag, len(corner2), sx[-1], sx[int(len(sx) * .9)], sx[len(sx) // 2],
                 far, 100.0 * far / len(corner2)))
    # ③ 代价：有接触帧里相对线性理想的偏移。
    #    注意坐标语义：ROT=3 下 stage_x = 面板 py，stage_y = 1599 − 面板 px，
    #    所以「屏幕上方」是 px 大端，「屏幕右方」是 py 大端。按屏幕方位分桶。
    print("  %s 接触帧（p>0）相对线性理想的偏移：" % tag)
    buckets = [
        ("屏心（四边都远）", lambda px, py: 200 <= px <= 1400 and 200 <= py <= 2359),
        ("屏上带 px>1400", lambda px, py: px > 1400 and 200 <= py <= 2359),
        ("屏右带 py>2359", lambda px, py: py > 2359 and 200 <= px <= 1400),
        ("左上角", lambda px, py: px > 1400 and py < 200),
        ("右上角", lambda px, py: px > 1400 and py > 2359),
        ("左下角", lambda px, py: px < 200 and py < 200),
        ("右下角", lambda px, py: px < 200 and py > 2359),
    ]
    for name, pred in buckets:
        dev = []
        for r, o in zip(rows, out):
            if r[1] <= 0 or not pred(r[6], r[7]):
                continue
            dev.append(max(abs(o[0] - r[6]), abs(o[1] - r[7])))
        if dev:
            dev.sort()
            print("    %-18s n=%5d  偏差 p50=%3.0f p95=%3.0f max=%3.0f px (≈%.1f mm)"
                  % (name, len(dev), dev[len(dev) // 2], dev[int(len(dev) * .95)],
                     dev[-1], dev[-1] / 10.0))
        else:
            print("    %-18s n=    0  —" % name)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("trace")
    ap.add_argument("--pen", default=DEFAULT_PEN)
    ap.add_argument("--a-dead-x", type=int, default=24)
    ap.add_argument("--a-dead-y", type=int, default=41)
    ap.add_argument("--a-corner-dead-x", type=int, default=24)
    ap.add_argument("--a-corner-dead-y", type=int, default=41)
    ap.add_argument("--a-band", type=int, default=0)
    ap.add_argument("--b-dead-x", type=int, default=24)
    ap.add_argument("--b-dead-y", type=int, default=41)
    ap.add_argument("--b-corner-dead-x", type=int, default=120)
    ap.add_argument("--b-corner-dead-y", type=int, default=56)
    ap.add_argument("--b-band", type=int, default=400)
    ap.add_argument("--assist", type=float, default=1.0)
    a = ap.parse_args()

    mod = load_pen(a.pen)
    rows = read_trace(a.trace)
    print("trace %s：%d 帧 / %.1f s，屏幕 %dx%d，ROT=%d\n"
          % (a.trace, len(rows), rows[-1][0] - rows[0][0], STAGE_W, STAGE_H, ROT))
    ca = (a.a_dead_x, a.a_corner_dead_x, a.a_dead_y, a.a_corner_dead_y, a.a_band, a.assist)
    cb = (a.b_dead_x, a.b_corner_dead_x, a.b_dead_y, a.b_corner_dead_y, a.b_band, a.assist)
    print("A dead=(%d,%d) corner=(%d,%d) band=%d" % (ca[0], ca[2], ca[1], ca[3], ca[4]))
    print("B dead=(%d,%d) corner=(%d,%d) band=%d\n" % (cb[0], cb[2], cb[1], cb[3], cb[4]))
    oa = run(mod, rows, ca)
    ob = run(mod, rows, cb)
    report(rows, oa, "A")
    print()
    report(rows, ob, "B")
    diff = sum(1 for x, y in zip(oa, ob) if x != y)
    print("\n映射结果不同的帧 %d / %d（%.2f%%）"
          % (diff, len(oa), 100.0 * diff / len(oa)))


if __name__ == "__main__":
    main()
