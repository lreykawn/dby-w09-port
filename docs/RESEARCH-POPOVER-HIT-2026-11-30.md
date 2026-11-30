# 下拉弹窗「滚完再点就错行」：尺寸协商死循环 + 单击激活不发 select-item

2026-11-30 · DBY-W09 · 库 `libgtk-4.so.1.1400.5` md5 `129a6581` · g-c-c 46.7

## 症状

> 「还是有小概率触发。」（第一轮）
> 「点 1 分钟 → 滑到最底 → 点从不 → 滑到顶 → 点 1 分钟 …… 一直重复」（第二轮，8 次操作）

设置 ▸ 电源 ▸ **息屏**这个下拉（`AdwComboRow`），只要**滚动过**再点，落点就不是手指
指的那一项；不滚动时基本是准的。因为「不滚动时准」，一开始被当成随机抖动/小概率。

用户 8 次操作的实测结果（`gsettings monitor` + 驱动 trace 按时间戳对齐，抬指到写入
36~101 ms，是直接因果）：

| 你的动作 | 期望 | 实际 |
|---|---|---|
| 滑到底 → 点「从不」 | 0 | 300 / 480 / 600 / 480 |
| 滑到顶 → 点「1 分钟」 | 60 | 240 / 240 / 300 |

偏差**双向对称**：点最上一项落到第 4 项（+3 行），点最下一项落到第 6~7 项（−3 行）。
这形状说明不是随机，是「判定的基准位置」和「视觉滚动位置」不是同一个数。

## 结论

两个独立的 bug，只有一个能解释「滚完点错行」：

1. **`GtkPopover` 的尺寸协商会死循环**：`present_popup()` 每次都按 **natural** 尺寸请求，
   mutter 按工作区裁小 → GTK 重排 → 又按 natural 请求。循环中 surface 按大尺寸绘制、
   window geometry 声明的却是小尺寸，最底下几行「看得见、点不着」。**这条是真的，但不是
   错行的原因**（它只影响被裁掉的那条窄带）。
2. **`AdwComboRow` 提交值时不看被点的是哪一行，读的是弹窗里 `GtkSingleSelection` 的
   当前索引；而 GTK 4.14 的 `single_click_activate` 分支只发 `list.activate-item`、
   跳过 `list.select-item`** —— 索引永远停在上一次的位置，点哪行都只是把陈旧索引再写一遍。

第 2 条才是「滚得越远偏得越多」的来源：拖动滚动时 `hover_cb` 一路在改那个索引，
而单击释放时它不会被更新成被点的行。

---

## 一、三次被推翻的假设（记下来，别再走）

| 假设 | 怎么否掉的 |
|---|---|
| 「GTK 没按 configure 重排」 | 加打印证明 `in=widget=surf` 三者恒等，布局没问题 |
| 「mutter 裁切导致坐标错位」 | 只裁剪（无 SLIDE_Y、强制 392）时点「从不」也能得 0 |
| 「是 hover 补丁的残留」 | 换回原厂库 `c194deda` 在真机上照样复现 |

第三条很关键：**原厂库也复现**，直接把「我们自己补丁引入」这条线排除了，问题在上游。

## 二、尺寸协商死循环

证据（g-c-c 带 `WAYLAND_DEBUG=client`，2 秒窗口）：**43 次 `xdg_popup` PRESENT、
69 次 LAYOUT**，`damage_buffer` 反复刷新；`PRESENT nat=168x460` 与 `configure 392`
长期不一致。循环里 surface 按 438 画、geometry 声明 392，多出的 46 px 看得见点不着。

`gtkpopover.c` 原文（问题所在）：

```c
layout = create_popup_layout (popover);
gtk_widget_get_preferred_size (GTK_WIDGET (popover), NULL, &nat);   /* 永远 natural */
gdk_popup_present (GDK_POPUP (priv->surface), nat.width, nat.height, layout);
```

修法（`userspace/gtk-touch-hover/gtk-4.14-popover-converge.patch`）：私有结构存
`last_layout_width/height`，`present_popup()` 里 `nat = MIN(nat, last_layout)`，
`gtk_popover_native_layout()` 记录、`gtk_popover_popup()` 重置 0 —— **协商一次就收敛**。
被裁时视觉与命中一致。

## 三、SLIDE_Y 不是根因，已撤

中间一版给 `GTK_POS_TOP/BOTTOM` 补了 `GDK_ANCHOR_SLIDE_Y`，让 mutter 优先「整体上移」
而不是裁高。它确实让裁切不发生，但代价是弹窗盖住触发它的按钮，用户明确要求回退。

回退后的决定性 A/B（同一最大化窗口、滚到底、点同一渲染坐标）：

```
f285659d（原版）: set_constraint_adjustment(57) → configure(952, 232, 122, 414)
a93b9e18（修复）: set_constraint_adjustment(57) → configure(952, 232, 122, 414)  逐字节一致
```

结论：**「完整展开」还是「需要滑动」，100% 由锚点几何决定，与库版本无关。**
锚点 y≈681 时 FLIP 成功全展开；锚点底边落在 354~446（popup 高 414、工作区 768、顶栏 32）
时 FLIP 必然失败，退化成「变矮 + 滚动」。裁切窄带只在那个区间出现。

`SLIDE_Y` 已于 `240b8864` 之后撤掉，现在两个方向分支回到 `GDK_ANCHOR_FLIP_Y | GDK_ANCHOR_SLIDE_X`。

## 四、真根因：单击激活不发 `list.select-item`

`AdwComboRow` 的行激活回调（libadwaita 1.5 `adw-combo-row.c`）**根本不看 `position`**：

```c
adw_combo_row_set_selected (self,
    gtk_single_selection_get_selected (GTK_SINGLE_SELECTION (priv->popup_selection)));
```

而 GTK 4.14 在 `single_click_activate` 分支（`gtklistfactorywidget.c`）里只发
`list.activate-item`，**不发 `list.select-item`**。于是：

- 不滚动：弹窗刚开时 GTK 已经把选中项滚到中间，索引刚好等于你要点的那行 → 看起来全对；
- 滚到顶/底：索引还停在打开时那个位置 → 点哪行都写回旧值，偏差 = 滚动量与初始居中量之差；
- 拖动滚动过程 `hover_cb` 还会一路改索引，所以偏差随滚动量变化，不是固定几行。

这也解释了「小概率」：**不是随机，是看被点的那行是否恰好等于当前索引**。用户每次都点两端，
所以 8 次全错。

修法（`gtk-4.14-list-singleclick-select.patch`）：单击激活时先按被点的 position 发
`list.select-item "(ubb)" position FALSE FALSE`，再发 `activate-item`。

## 五、验证（真面板注入，不是自造测试程序）

**A/B（同一刚启动进程、同一弹窗位置，只换库）**

| 库 | 滚到底点「从不」 | 滚到顶点「1 分钟」 |
|---|---|---|
| `a93b9e18` 只有尺寸钳制 | 480 纹丝不动 ✗ | 180（3 分钟）✗ |
| `129a6581` 钳制 + 本补丁 | **0** ✓ | **60** ✓ |

「同一刚启动进程」很重要：重启后桌面是开机直接加载库，否则会把「重启的功劳」算到补丁头上。

**逐行矩阵**（滚到底可见 4/8/10/12 分钟 = 240/480/600/720；滚到顶可见 2/3/5/8 分钟 =
120/180/300/480）**8/8 全对**；只滑不点值不变；两端往返 5 轮 **10/10**。

## 六、附带踩到的坑

- **重启后输入设备号会漂**：`event6` 从 `Novatek N9Z Touchscreen` 变成了 `gpio-vibrator`，
  头两轮「点击没反应」其实全在按振动马达。`tools/touch6*.py` 已改成按设备名解析，
  `TOUCH_DEV` 可覆盖，不再写死 `eventN`。
- **别自造 poptest 去复现**：g-c-c 里这个下拉是 `AdwComboRow`（libadwaita 建弹窗），
  拿 `GtkDropDown`/`GtkListBox` 搭的复现程序行为不一致，会把人带到错误结论上。
  要复现就从 gresource 抽出真实 UI。
- **别用 `WAYLAND_DEBUG` 直接跑 g-c-c**：每条协议消息都格式化打 stderr，1.2 MB 里真正的
  popup 事件只有 32 条，帧率和点击响应都不再是你平时那个程序。
- **注入必须写真实面板事件节点**（竖装旋转）：`dev_x = 1600 − 屏幕 y`、`dev_y = 屏幕 x`，
  传反不报错、只点镜像位。

## 七、库 md5 谱系（判断「设备上到底哪一版」唯一依据）

```
c194deda  原厂
f285659d  hover 补丁 + popover 放行（两份同名 emulate_touch_crossing 只放行 GDK_TYPE_POPUP）
240b8864  + SLIDE_Y（已废弃，观感问题）
e6d99d8e  + 尺寸协商收敛
a93b9e18  撤 SLIDE_Y，只留收敛（错行仍在）
129a6581  + 单击激活补发 select-item   ← 当前
```

保留：`/home/alice/gtk4-129a6581.so.fix`、`/home/alice/gtk4-a93b9e18.so.bak`（A/B 用）。

## 八、教训

- **「原厂也这样」要实测再认**：手边有 `apt-get download` 就能拿到原厂包，A/B 比推理便宜。
- **A/B 必须控制「进程是不是刚起的」**：动态换库和开机加载是两种语义，混在一起会得出
  「重启修好了」这种假结论。
- **上游 bug 也要看调用方**：`activate-item` 语义没错，错在 `AdwComboRow` 用 selection
  索引当结果。两侧都看一眼，比只盯 GTK 快。
- **别拿「小概率」当随机**：8 次里 8 次错，说明是条件必然，先把条件找出来。
