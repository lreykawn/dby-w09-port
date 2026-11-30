# 手触全死、动一下笔就活 —— 根因与修复（2026-11-29）

用户报告：**「手触会死，但是我动一下手写笔笔触，手触就会活过来」**。
现象是间歇的，无法按需复现，但「必须动笔才能恢复」这一点把范围锁得很死：
触摸屏处在某个只有笔事件能解开的状态里。

## 结论

两个独立机制，都出在「笔的状态被冻结后仍然被当成事实」：

1. **驱动侧（主因）**：`pen_amp0/pen_amp1` 只在处理笔帧时写入，抬笔后永不更新。
   用户态在 BLE 压力报文静默 >5 s 时会退回「面板振幅判接触」，读到的是抬笔
   前那一帧的残值（书写中 1500+），于是 `amp_contact` 恒真 → `touch` 恒真 →
   笔桥每帧 `_release_all()`，被 `EVIOCGRAB` 独占的触摸屏被无限期压制。
2. **用户态侧**：主循环里两处 `continue`（压力源建不出来 / 笔输入节点不在）
   会**整轮跳过触摸转发**。触摸屏是桥独占的，跳过一轮手触就死一轮，而且要等
   笔回来才恢复。

两者都以「笔」为唯一的解除条件，所以表现为「动一下笔就活」。

## 证据链

### 触摸屏能力（排除硬件 hover）

```
Novatek N9Z Touchscreen  PROP=2 (INPUT_PROP_DIRECT)
                         EV=b   (无 EV_REL)
                         KEY=400（只有 BTN_TOUCH）
                         ABS 位里无 ABS_DISTANCE / ABS_MT_DISTANCE
```

手指只有按下/移动/抬起三态。任何手指 hover 都是软件合成的（GTK 那层已砍，
见 `RESEARCH` 里的 GDK 补丁）。

### 现场记录（33 分钟，6555 个采样）

`/dev/shm/touch-trace` 每帧记 `touch_n / touch_max / sup / pen / touch`：

| 统计 | 结果 |
|---|---|
| `sup=1` 且有触点 | 20 个采样，**全部** `major < 16`（残尾，不是手指） |
| `sup=1` 且 `major >= 16` | **0** |
| `drop_palm_area / edge / shape / multi / lock_frames` 增量 | **全 0** |

→ 笔桥在压制时**没有**误杀真实手指，判掌锁定一次都没触发。
→ 死亡期间不是「桥压着手指」，而是**根本没有手指事件被转发**。

### 冻结值实证

```
pen_amp0=71  pen_amp1=136   (静置，笔不在面板上)
pen_sync_count=3604 → 3 s 后 3604   (无新笔帧)
```

`pen_amp0` 是笔帧的残值，没有笔帧就一直停着。抬笔那一帧在书写中时它停在
1500+，而 `--amp-fallback` 的门限是 800。

### 代码路径

```
驱动 nvt_process_pen_frame()   WRITE_ONCE(pen_amp0, amp0)     ← 唯一写入点
      nvt_release_pen()        只清 pen_active/pen_jumps/pen_weak，不清 amp

桥   run()                     quiet = now - last_hid
      rescue = quiet > 5.0     ← 笔休眠 5 s 就成立
      if rescue and not ble_live:  touch = self.amp_contact
      amp_contact ← amp0 >= 800（每轮 125 Hz 重算）
      end_frame()              sup = pen.touch or holdoff
                               → 每帧 _release_all()
```

`_watch_pen()` 本来会清 `pen/touch/amp_contact`，但**同一轮循环**后半段的 amp
状态机又用冻结值把它重新置真——清与置在同一个迭代里对冲，只靠 amp 掉下来
或 BLE 恢复才停。

## 修复

| 位置 | 改动 |
|---|---|
| 驱动 `nvt_release_pen()` | 抬笔即 `pen_amp0 = pen_amp1 = 0`，没有笔帧就是 0 |
| 桥 `AmpProbe.frames()` | 读 `pen_sync_count` 当笔帧计数器 |
| 桥 amp 状态机 | 只有 300 ms 内见过新笔帧（`amp_fresh`）才允许 `amp>=800` 判接触 |
| 桥接触判定 | 蓝牙报文与面板笔帧**同时**失效时一律 `touch = False` |
| 桥主循环 | 去掉两处 `continue`；`fds` 过滤 None；笔节点缺席时清空笔状态 |
| 桥 `flush()` | `ui` 未就绪时静默返回，不让一次 emit 打挂桥 |

## 验证

- `./dist/touch/reload.sh build` 出现 `LD [M] novatek-n9z.ko`，`.ko` = `24551e2f`。
- 重载后 `pen_amp0=0`（此前冻在残值上）；`threshold=300`、`touch_unlock_speed=12`
  等参数未丢（modprobe.conf 已是唯一来源）。
- 桥前台 `-v` 跑 13 s：`[loop] 118.0 Hz`，无 Traceback，`NRestarts=0`。
- 笔桥 md5 `0799b750`，主循环 118 Hz。

## 判据（下次复发怎么一眼看出来）

```sh
cat /sys/module/novatek_n9z/parameters/pen_amp0   # 静置应为 0；冻在 1500+ 就是它
python3 /tmp/keystate.py /dev/input/event10       # BTN_TOOL_PEN=1 说明桥认为笔在场
stat -c %y /dev/shm/touch-trace                   # 时间戳不动 = 主循环没在转发
```

三者分别对应：amp 残值、`pen` 未抬起、主循环被 `continue` 跳过。

## 教训

**「信号量级」不是「物理接触」。** amp 是笔帧的副产品，没有笔帧它就不是观测，
而是上一条观测的残留。任何把 sysfs 标量当实时状态的判定，都必须先回答
「这个值多久没更新了」。
