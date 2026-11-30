# 手触快滑被吞：解锁后限速 9 倍 + 幽灵触点

2026-11-29 · DBY-W09 · 内核 `ffc25d2`（补丁 0122）· 设备 `.ko` `7781c920`

## 症状

> 「当我手触滑动速度很快的时候不会被识别为滑动」

关键在**速度**：慢慢划能动，一甩就没反应。此前同一块屏已经有「滑动卡顿」、
「点击被判成 hover」、「点完 A 再点 B，A 还亮着」等一串问题，都被逐个修掉了，
所以这次先不预设它属于哪一类。

## 结论（两个独立成因，都出在驱动）

1. **解锁之后仍按 40 px/帧 限速**，把快滑位移压成 1/9；
2. **一个像素都不动的幽灵触点**长期占着 primary touch slot，真手指落成第二指，
   mutter 不把第二指转成 pointer motion。

第 2 条会让人以为「滑动彻底坏了」，第 1 条才是「越快越不灵」的那一半。

---

## 一、快滑被压成 1/9

### 证据

`motion_max` 是驱动自己统计的跨帧位移上限：

```
motion_max     115      # 单位 1/16 节点 → 115/16 ≈ 7.2 节点 ≈ 370 px/帧
touch_step_max 20       # 解锁前上限
               40       # 解锁后上限（touch_step_max × 2）
```

一帧真实走 370 px，输出 40 px。120 Hz 下输出速度被钉在 4800 px/s，而真实是
44000 px/s —— 用户甩一下，屏幕上只滚了一小截。上层（GTK 的
`GtkScrolledWindow` / `GtkGestureDrag`）拿到的是一段「几乎没动」的轨迹，
自然判成点击而不是滑动。

### 三重叠加，让解锁几乎不可能发生

```c
/* 原始顺序 */
if (touch_step_max) {                    /* ① 先限速 */
        mx = unlocked ? 40 : 20;
        cur.x 夹到 prx ± mx;
}
if (!unlocked && abs(cur.x - ax) > 40)   /* ② 再判距离解锁 */
        unlocked = true;
if (!unlocked && (sx == fdirx && sy == fdiry))  /* ③ 速度解锁 */
        unlocked = true;
```

① 限速把 `cur.x` 压到 20 px 以内，紧跟其后的 ② `> 40` 判据就**永远不成立**；
③ 要求 x/y 两个轴的符号都一致，而近水平滑动时 dy 只有 ±1 的噪声、符号一直在抖，
也**永远不成立**。

三条路全断，于是每次滑动都在 40 px/帧 的笼子里走完，`smooth_div=4` 的平滑
也一直挂着（`smooth_frames` 里点击和滑动混在一起，分不清）。

### 修法

| 改动 | 理由 |
|---|---|
| 解锁后**一律直通**，`touch_step_max` 只作用于解锁前 | 解锁本身就是「确认在滑动」，再压一遍等于把快滑按 1/9 压缩 |
| 距离判据改用 `raw_x/raw_y` | 用限速后的坐标永远够不着门限 |
| 距离判据要求**连续两帧**（新增 `far` 字段） | 单帧 argmax 假跳变也能跳 370 px，但它下一帧就跳回来，计数立刻归零 |
| 速度判据只比**主轴**符号 | 近水平/近垂直滑动时副轴符号没有意义 |
| 解锁当帧直接对齐真实位置 | 把起手被压掉的一两帧位移一次补回来，否则甩动总距离永远短一截 |

删掉了 `touch_step_fast` 参数（解锁后已不限速，留着只会误导）。

### 实测（同一块屏、同样用法，改前/改后各 90 s）

| 指标 | 改前 | 改后 |
|---|---|---|
| `step_clamped`（90 s） | 389 | **10** |
| 快滑单帧最大位移 | 77 px | **214 px** |
| 一次滑动总位移 | 141 px | **773 px** |
| `unlock_speed_count` / `unlock_count` | 40 / 63 | 38 / 41 |

---

## 二、幽灵触点：每节点基线会把自己冻死

### 怎么发现的

拉 `/dev/shm/touch-trace` 时，最后 179 秒（16744 帧）全部是同一行：

```
40237.637314 1 0 33 1075 2124 0 0 0 0
40237.645628 1 0 35 1075 2124 0 0 0 0
40237.662111 1 0 32 1075 2124 0 0 0 0
```

- `n=1`：内核在上报一个触点
- `max_axis=0` → `ABS_MT_TOUCH_MAJOR = 0` → `strong_n = 0`（没有任何节点 delta ≥ `palm_ref`=600）
- `max_press=33` → `pressure = peak/16`，即峰值 ≈ **530**
- `x=1075 y=2124`：**179 秒一个像素都不动**

真实手指的电容耦合有噪声，质心不可能连续三分钟纹丝不动。这一条就足以判定它不是手指。

### 机制

```c
int freeze_at = min(threshold, 300);        /* = 300 */
d = raw - base[i];
if (d <= -300)          base[i] = raw;      /* 重锚 */
else if (d < freeze_at) base[i] += ±1;      /* 慢跟 */
/* else: 冻结 —— base 不动，d 永远不变 */
```

预热那 16 帧里只要有一次读数异常（SPI 抖动、面板刚上电未稳），该节点的
`base` 就被钉低。之后 `raw` 比 `base` 高 530：

```
d = 530 ≥ 300  →  冻结  →  base 不动  →  d 永远 530
```

**节点自己把自己锁死了。** 0119 修的是「一个坏点冻结全部 893 个节点」的全局
布尔，逐节点之后它确实挟持不了别人了，但没人管它自己。

于是这个 `d=530`：
- 超过 `threshold`(300) → 每帧都成为 blob 种子；
- 低于 `palm_ref`(600) → `strong_n=0`，`major=0`；
- 面积 < 8 → 记进 `hist_finger`；
- 位置在阵列内部（不是边缘）→ `noise_area` 的「外圈暂态」过滤不适用，直接放行。

每帧都变成一根「按住不动的手指」。

### 后果链

```
幽灵触点占着 slot 0（primary sequence）
        ↓
用户新手指按下 → 分配成第二条 sequence
        ↓
mutter 只把第一条 touch sequence 转成 pointer motion
        ↓
滑动没有任何反应（点击也可能被当多指手势吞掉）
```

### 修法：孤立弱峰自愈

```
d ∈ [freeze_at, palm_ref) 且 3×3 邻域内没有任何 >= palm_ref 的节点
        ↓ 连续 weak_isolated_frames（120 ≈ 1 s）帧
允许基线慢跟（±1/帧）
```

物理依据：真实触点无论多轻，**中心峰必然过 `palm_ref`，周围还有一圈衰减**。
同时满足「孤立」和「弱」的，只可能是偏置。再加 1 秒的时间门槛，短促轻触和
真正的长按都不会被误吃（长按会压强上升、delta 变大，自动退出这个判据）。

530 的偏置在约 1 秒后开始被跟，230 帧（≈1.9 s）后降到 `threshold` 以下，幽灵
触点消失，基线从此是正确的。

参数：`weak_isolated_follow`（默认 1）、`weak_isolated_frames`（默认 120）。

---

## 判据速查

| 现象 | 看哪 | 正常值 |
|---|---|---|
| 幽灵触点 | `hist_finger` 无人触摸时是否以 ≈120/s 增长 | 静置应为 0 |
| 幽灵触点 | 是否有一段 `x/y` 完全不变的长期触点 | 无 |
| 快滑被压 | `step_clamped` 增速 | 应远低于帧数 |
| 快滑被压 | `motion_max` 与实际单帧位移 | 应接近 |
| 不是判掌 | `drop_palm_area/shape/edge/multi`、`max_blob_area` | 全 0 / < palm_area |

## 回退

```
sudo cp -a /lib/modules/$(uname -r)/kernel/drivers/input/touchscreen/novatek-n9z.ko.bak-pre-unlock2 \
           /lib/modules/$(uname -r)/kernel/drivers/input/touchscreen/novatek-n9z.ko
sudo depmod -a && sudo modprobe -r novatek_n9z && sudo modprobe novatek_n9z
```

运行时单独关闭某一半改动：

```
echo 0 > /sys/module/novatek_n9z/parameters/weak_isolated_follow   # 关基线自愈
echo 0 > /sys/module/novatek_n9z/parameters/touch_step_max         # 关解锁前限速
```

## 相关

- 0119 逐节点 freeze（全局 → 逐节点，`941db04`）
- 0120 速度解锁连续两帧 + 丢帧外推
- 0121 抬笔清零 `pen_amp0/1`（手触全死、动笔即活）
- `docs/RESEARCH-TOUCH-BASELINE-FREEZE-2026-11-29.md`
- `docs/RESEARCH-TOUCH-DEATH-PEN-AMP-2026-11-29.md`
