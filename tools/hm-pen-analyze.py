#!/usr/bin/env python3
"""hm-pen-analyze.py —— 分析鸿蒙侧 getevent 被动采集，量化「鸿蒙怎么给坐标」。

数据从哪来（鸿蒙侧，只读探针，不需要人按点采样）：

    adb push tools/hm-pen-cap.sh /data/local/tmp/
    adb shell su -c 'sh /data/local/tmp/hm-pen-cap.sh arm'
    # ……正常使用设备（笔记、点角标，随便）……
    adb shell su -c 'sh /data/local/tmp/hm-pen-cap.sh pull'
    adb pull /sdcard/hmcap/ .

    tools/hm-pen-analyze.py hm-pen.log --kind pen
    tools/hm-pen-analyze.py hm-fing.log --kind finger

为什么要这个：我们自己的笔链只能看到驱动解出来的坐标，**没有真值**，
所以只能比平滑性。鸿蒙是一个独立实现，而且它的原始轴是 1/8 px
（ABS_X 0..12800 = 面板 X 1600 × 8，ABS_Y 0..20480 = 面板 Y 2560 × 8），
拿它当参照能回答两个我们一直只能猜的问题：

  1. **边缘到底能不能到。** 我们驱动在 X 1575/1599、Y 2518/2559 饱和，
     也就是最边上 24 / 41 px 是死的；鸿蒙如果能把坐标报到 12800/20480
     （= 1600/2560 px），说明它确实在做边缘外推，我们的 `_edge_lift`
     方向对、只是幅度可能不够。
  2. **悬停/落笔的抖动有多大。** 用同一套「5 帧局部线性拟合残差」算，
     数字可以和我们 pen-frames.py 的表直接比（那边接触段取峰 p50 1.80 px）。

指标口径和 pen-frames.py 保持一致：按时间戳切批（间隔 > 0.15 s 切开），
跨批不算位移——否则会得到上千像素的假跳变。

用法：
    tools/hm-pen-analyze.py hm-pen.log --kind pen
    tools/hm-pen-analyze.py hm-pen.log --kind pen --csv /tmp/hm.csv
"""

import argparse
import re
import statistics
import sys

# 鸿蒙侧原始轴 → 面板 px。ABS_X/Y 都是 1/8 px（InputReader 的
# XScale=YScale=0.125 就是这么来的），所以统一 /8。
RAW_DIV = 8

# 我们自己驱动的饱和点（2026-11-28 实测：x_max 1575/1599、y_max 2518/2559），
# 用来和鸿蒙的可达边界对比。
LINUX_X_MAX, LINUX_X_SAT = 1600, 1575
LINUX_Y_MAX, LINUX_Y_SAT = 2560, 2518

# getevent -pl 实测：ABS_PRESSURE min 0 max 16384（14 位）。
PRESS_MAX = 16384

# 值有三种写法：EV_ABS/EV_SYN 是 8 位十六进制，EV_KEY 是 DOWN/UP 文本。
RE_EV = re.compile(
    r"^\[\s*([0-9]+\.[0-9]+)\]\s+(\S+)\s+(\S+)\s+(\S+)\s*$")

# getevent -l 的名字 → 内部键。
#
# MT 轴单独放在 mx/my，不和 legacy ABS_X/Y 混：手指设备是多点，
# 同一帧里 slot 0 和 slot 1 都发 ABS_MT_POSITION_*，混着取「最后一个」
# 会把两个手指的坐标接成一条乱跳的轨迹。这两个设备的 legacy 轴
# （ABS_X/ABS_Y）本来就有，优先用它们；只有 legacy 完全没有时才退回 MT。
AXES = {
    "ABS_X": "x", "ABS_MT_POSITION_X": "mx",
    "ABS_Y": "y", "ABS_MT_POSITION_Y": "my",
    "ABS_PRESSURE": "p", "ABS_MT_PRESSURE": "mp",
    "ABS_TILT_X": "tx", "ABS_TILT_Y": "ty",
    "ABS_MT_ORIENTATION": "orient",
    "ABS_MT_TRACKING_ID": "tid",
    "ABS_MT_SLOT": "slot",
    "ABS_MT_TOUCH_MAJOR": "major",
}
KEYS = {
    "BTN_TOUCH": "touch",
    "BTN_TOOL_PEN": "toolpen", "BTN_DIGI": "toolpen",
    "BTN_STYLUS": "stylus",
}


def parse(path):
    """返回 [(时间戳, {键: 值})]，一帧一条（SYN_REPORT 收尾）。"""
    frames, cur, ts0 = [], {}, None
    with open(path, "rb") as f:
        for raw in f:
            line = raw.decode("ascii", "replace").rstrip()
            m = RE_EV.match(line)
            if not m:
                continue
            t, typ, name, raw_val = m.group(1), m.group(2), m.group(3), m.group(4)
            if raw_val == "DOWN":
                val = 1
            elif raw_val == "UP":
                val = 0
            else:
                try:
                    val = int(raw_val, 16)
                except ValueError:
                    continue
                # ABS_TILT_X/Y 的 range 是 ±90，负数在 getevent 里打成 8 位补码
                # （fffffff2 = -14）。不转符号会把倾斜全读成 4e9。
                if val >= 0x80000000:
                    val -= 0x100000000
            if ts0 is None:
                ts0 = float(t)
            if typ == "EV_SYN":
                if cur:
                    frames.append((float(t), cur))
                    cur = {}
                continue
            if typ == "EV_ABS" and name in AXES:
                cur[AXES[name]] = val
            elif typ == "EV_KEY" and name in KEYS:
                cur[KEYS[name]] = val
    if cur:
        frames.append((float(t), cur))
    return frames


def dedup(frames):
    """把逐帧增量补成全量状态（getevent 只打变化的轴）。

    优先 legacy ABS_X/Y；整份日志都没有 legacy 轴时才退回 MT 的 slot 0。
    """
    out, st = [], {}
    for t, d in frames:
        # 鸿蒙在 BTN_DIGI UP 那一帧把 X/Y/TILT **原子归零**再报抬笔
        # （36/36 实测一一对应）。这不是「笔跑到左上角」，是「坐标失效」：
        # 整帧丢掉，且不许回写状态——否则后面每帧都带着 (0,0)。
        if d.get("toolpen") == 0:
            st.update({k: v for k, v in d.items()
                       if k not in ("x", "y", "tx", "ty")})
            continue
        st.update(d)
        if "x" in st and "y" in st:
            out.append((t, dict(st)))
    if out:
        return out
    st = {}
    for t, d in frames:
        st.update(d)
        if st.get("slot", 0) != 0:
            continue
        if "mx" in st and "my" in st:
            st["x"], st["y"] = st["mx"], st["my"]
            # 手指设备只有 ABS_MT_PRESSURE（落在 mp），这里逐帧同步到 p。
            # 用 setdefault 会把第一帧的值冻住——实测整段都报 431。
            if "p" not in d and "mp" in st:
                st["p"] = st["mp"]
            out.append((t, dict(st)))
    return out


def bursts(samples, gap=0.15):
    """按时间切批。跨批的「相邻帧」是不同时刻的不同位置，不能算位移。"""
    out = []
    for s in samples:
        if out and s[0] - out[-1][-1][0] <= gap:
            out[-1].append(s)
        else:
            out.append([s])
    return out


def fit_residuals(seq, half=2):
    """5 帧局部线性拟合残差——口径同 pen-frames.py，可直接和那边的表比。"""
    out = []
    for i in range(half, len(seq) - half):
        ys = seq[i - half:i + half + 1]
        xs = list(range(len(ys)))
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        k = sxy / sxx if sxx else 0.0
        b = my - k * mx
        out.append(abs(ys[half] - (k * half + b)))
    return out


def stats(vals, name, unit="px"):
    if not vals:
        return f"  {name}: 无数据"
    vals = sorted(vals)
    n = len(vals)
    p = lambda q: vals[min(n - 1, int(q * n))]
    return (f"  {name}: p50 {p(.5):7.2f}{unit}  p95 {p(.95):7.2f}{unit}  "
            f"max {vals[-1]:7.2f}{unit}  (n={n})")


def robust_max(vals, k=5):
    """第 k 大的值——单个野点不算「可达」。"""
    if not vals:
        return None
    s = sorted(vals, reverse=True)
    return s[min(k, len(s)) - 1]


def report_pen(samples, kind="pen", csv_path=None):
    xs = [s[1]["x"] / RAW_DIV for s in samples]
    ys = [s[1]["y"] / RAW_DIV for s in samples]
    t = [s[0] for s in samples]
    dur = t[-1] - t[0] if len(t) > 1 else 0.0

    print(f"== 概览")
    print(f"  帧数 {len(samples)}  时长 {dur:.2f} s  速率 "
          f"{(len(samples) / dur if dur else 0):.0f} Hz")
    has_p = sum(1 for s in samples if "p" in s[1])
    has_t = sum(1 for s in samples if "tx" in s[1] or "ty" in s[1])
    print(f"  带压力 {has_p} 帧   带倾斜 {has_t} 帧")

    # 越界检查：原始轴就是「面板 px × 8」，超出说明定标假设不对，
    # 那后面所有 px 数字都得打问号。
    oob = sum(1 for v in xs if v > LINUX_X_MAX + 0.5) + \
        sum(1 for v in ys if v > LINUX_Y_MAX + 0.5)
    if oob:
        print(f"  ⚠ 越界样本 {oob} 帧（原始轴 > 1600×8 / 2560×8），"
              f"定标假设可能不成立，下面的 px 只作参考")

    def edge(vals, lo, hi, lo_name, hi_name):
        """贴边统计：看这套坐标能不能真的贴到物理边。"""
        print(f"  {lo_name:<9} {min(vals):9.2f}   "
              f"{sum(1 for v in vals if v - lo <= 1):5d}"
              f"{sum(1 for v in vals if v - lo <= 2):7d}"
              f"{sum(1 for v in vals if v - lo <= 4):7d}"
              f"{sum(1 for v in vals if v - lo <= 8):7d}")
        print(f"  {hi_name:<9} {max(vals):9.2f}   "
              f"{sum(1 for v in vals if hi - v <= 1):5d}"
              f"{sum(1 for v in vals if hi - v <= 2):7d}"
              f"{sum(1 for v in vals if hi - v <= 4):7d}"
              f"{sum(1 for v in vals if hi - v <= 8):7d}")

    print(f"\n== 贴边统计（面板 px = 原始轴 /{RAW_DIV}；计数=落在该距离内的样本数）")
    print(f"  {'边':<9} {'最贴边值':>9}   {'1px':>5}{'2px':>7}{'4px':>7}{'8px':>7}")
    edge(xs, 0, LINUX_X_MAX, "X 小边", "X 大边")
    edge(ys, 0, LINUX_Y_MAX, "Y 小边", "Y 大边")

    print(f"\n== 对照我们驱动（笔）：X 饱和 {LINUX_X_SAT}（死区 "
          f"{LINUX_X_MAX - 1 - LINUX_X_SAT} px）、Y 饱和 {LINUX_Y_SAT}（死区 "
          f"{LINUX_Y_MAX - 1 - LINUX_Y_SAT} px）")
    print(f"  鸿蒙本次最靠外：X {max(xs):.2f} / {max(0.0, min(xs)):.2f}，"
          f"Y {max(ys):.2f} / {max(0.0, min(ys)):.2f}")

    # 悬停 / 接触分段（悬停只有笔有；手指没有悬停，只有「两次点击之间」）
    hover = [s for s in samples if not s[1].get("touch")]
    touch = [s for s in samples if s[1].get("touch")]
    segs = [(touch, "接触")]
    if kind == "pen":
        segs.insert(0, (hover, "悬停"))
    for seg, name in segs:
        if len(seg) < 6:
            print(f"\n== {name}: 帧数不足（{len(seg)}）")
            continue
        bs = bursts(seg)
        d, rx_, ry_ = [], [], []
        for b in bs:
            for i in range(1, len(b)):
                dx = (b[i][1]["x"] - b[i - 1][1]["x"]) / RAW_DIV
                dy = (b[i][1]["y"] - b[i - 1][1]["y"]) / RAW_DIV
                d.append((dx * dx + dy * dy) ** 0.5)
            rx_ += fit_residuals([s[1]["x"] / RAW_DIV for s in b])
            ry_ += fit_residuals([s[1]["y"] / RAW_DIV for s in b])
        print(f"\n== {name}（{len(seg)} 帧，{len(bs)} 批）")
        print(stats(d, "单帧位移"))
        print(stats(rx_, "5帧拟合残差 X"))
        print(stats(ry_, "5帧拟合残差 Y"))
        if "p" in seg[0][1]:
            pv = [s[1]["p"] for s in seg]
            print(f"  压力: min {min(pv)}  p50 {statistics.median(pv):.0f}  max {max(pv)}"
                  f"  （满量程 {PRESS_MAX}，峰值占 {max(pv) / PRESS_MAX * 100:.0f}%）")

    # ---- 报点率：这是「体感流不流畅」的头号变量，笔任何滤波都换不回来 ----
    print("\n== 报点率（同批内相邻帧间隔；跨批是不同时刻，不算）")
    for seg, name in segs:
        if len(seg) < 6:
            continue
        gaps_ms = []
        for b in bursts(seg):
            for i in range(1, len(b)):
                gaps_ms.append((b[i][0] - b[i - 1][0]) * 1000)
        if not gaps_ms:
            continue
        gaps_ms.sort()
        p50 = gaps_ms[len(gaps_ms) // 2]
        p95 = gaps_ms[int(0.95 * len(gaps_ms))]
        print(f"  {name}: p50 {p50:6.2f} ms  p95 {p95:6.2f} ms  "
              f"→ {1000 / p50:5.0f} Hz（n={len(gaps_ms)}）")

    # ---- 点按爬升：一次点按只有几十毫秒，帧率低了根本采不到压力包 ----
    if kind == "pen":
        rises = []
        for i in range(1, len(samples)):
            if not (samples[i][1].get("touch")
                    and not samples[i - 1][1].get("touch")):
                continue
            seq, j = [], i
            while j < len(samples) and samples[j][1].get("touch") \
                    and len(seq) < 24:
                seq.append(samples[j][1].get("p", 0))
                j += 1
            if len(seq) >= 3:
                rises.append(seq)
        if rises:
            print(f"\n== 点按压力爬升（{len(rises)} 次，按帧序号对齐）")
            depth = min(max(len(r) for r in rises), 12)
            for k in range(depth):
                col = [r[k] for r in rises if len(r) > k]
                if not col:
                    break
                mx = max(col)
                print(f"  +{k:2d} 帧  p50 {statistics.median(col):6.0f}  "
                      f"max {mx:6d}  (n={len(col)})")

    if csv_path:
        with open(csv_path, "w") as f:
            f.write("t,x_px,y_px,pressure,touch\n")
            for s in samples:
                d = s[1]
                f.write(f"{s[0]:.6f},{d['x'] / RAW_DIV:.3f},{d['y'] / RAW_DIV:.3f},"
                        f"{d.get('p', '')},{1 if d.get('touch') else 0}\n")
        print(f"\nCSV → {csv_path}")

    if kind != "pen":
        return
    # 落笔瞬间：最后一帧悬停 vs 第一帧接触（我们那 58 px 往回缩就是这个量）
    shifts = []
    prev_hover = None
    for i, s in enumerate(samples):
        if not s[1].get("touch"):
            prev_hover = s
        elif prev_hover and (i == 0 or not samples[i - 1][1].get("touch")):
            shifts.append(((s[1]["x"] - prev_hover[1]["x"]) / RAW_DIV,
                           (s[1]["y"] - prev_hover[1]["y"]) / RAW_DIV))
    if shifts:
        mag = [(a * a + b * b) ** 0.5 for a, b in shifts]
        print(f"\n== 落笔瞬间位移（悬停末帧 → 接触首帧，{len(shifts)} 次）")
        for i, ((a, b), m) in enumerate(zip(shifts, mag)):
            if i < 12:
                print(f"  dx {a:+8.2f}  dy {b:+8.2f}  |d| {m:8.2f} px")
        print(stats(mag, "位移"))
    # 倾斜
    tilts = [(s[1]["tx"], s[1]["ty"]) for s in samples if "tx" in s[1] and "ty" in s[1]]
    if tilts:
        print(f"\n== 倾斜（±90）: tx {min(t[0] for t in tilts)}..{max(t[0] for t in tilts)}"
              f"  ty {min(t[1] for t in tilts)}..{max(t[1] for t in tilts)}")

    if csv_path:
        with open(csv_path, "w") as f:
            f.write("t,x_px,y_px,pressure,touch\n")
            for s in samples:
                d = s[1]
                f.write(f"{s[0]:.6f},{d['x'] / RAW_DIV:.3f},{d['y'] / RAW_DIV:.3f},"
                        f"{d.get('p', '')},{1 if d.get('touch') else 0}\n")
        print(f"\nCSV → {csv_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--kind", choices=("pen", "finger"), default="pen")
    ap.add_argument("--csv")
    a = ap.parse_args()

    frames = dedup(parse(a.log))
    if not frames:
        print("没有解析出任何坐标帧——采集期间设备没被碰过？", file=sys.stderr)
        return 1
    report_pen(frames, a.kind, a.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
