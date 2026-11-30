# 按现象查

> 用法：找到现象 → 跑「先看这条」→ 对号入座。
> 每条都给了对应编号，细节回 [features/](features/) 查。

---

## 1. 黑屏，但系统活着（串口有日志 / 能 SSH）

**先看这条**

```bash
journalctl -k -b | grep -iE 'aux_bridge|deferred probe pending'
cat /sys/kernel/debug/devices_deferred 2>/dev/null
```

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| `aux_bridge` 永久 deferred | DP 的 redriver/FSA4480 等 drm_bridge → regulator late-cleanup 把内屏 `panel-iovcc/vsp/vsn` 回收 | [F307](features/F307.md) |
| `usb_1_qmpphy_usb_ss_in` 还挂着 remote-endpoint | 7.2 把 DP 做成 DRM bridge，这条连线成环 | [F307](features/F307.md) |
| 什么都没 deferred，但 DSI 没起来 | 面板命令表错 / 时序错 | [F101](features/F101.md) |

> 这一片改完**必须**查 journal，不能只看 `dtc` 干净 —— 2026-11-23 就是 dtc 全绿但黑屏。

---

## 2. 声音全哑，`aplay -l` 却一切正常

**先看这条**

```bash
grep -E 'PlaybackPCM|CapturePCM' /usr/share/alsa/ucm2/conf.d/sm8250/DBY-W09-HiFi.conf
cat /proc/asound/cards
```

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 回放不是 `hw:CARD,1`、采集不是 `hw:CARD,0` | PCM 编号反了 —— **反了零报错全哑** | [F202](features/F202.md) [F203](features/F203.md) |
| card name 不是 `DBY-W09` | UCM 找错文件（命中的是底座旧 UCM） | [F903](features/F903.md) |
| UCM 对但没声 | 功放没供电 / 四颗 slot 错位 | [F201](features/F201.md) |
| 只有一半声道 | TDM slot 映射错 | [F201](features/F201.md) |

---

## 3. 笔只出坐标，点不动（或完全没有压力）

**先看这条**

```bash
grep -H HID_NAME /sys/class/hidraw/*/device/uevent 2>/dev/null
systemctl cat bluetooth | grep ExecStart
```

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 没有 `HID_NAME=M-Pencil` | HID 服务不存在 → 大概率 `bluetoothd -P input` 被加回来了 | [F906](features/F906.md) [F104](features/F104.md) |
| 有 hidraw 但 pen 服务没跑 | matepad-pen 没起来 | [F104](features/F104.md) |
| 有 hidraw，pen 也在跑，仍无压力 | 报文偏移取错 / 笔是另一型号 | [F104](features/F104.md) |

### 笔的蓝牙里**根本不出现**（不是 "连不上"，是对象都不存在）

```bash
bluetoothctl devices | grep -i pencil        # 有没有这一行
systemctl is-active matepad-pen-pair          # 旧版会是 inactive + condition failed
bluetoothctl info XX:XX:XX:XX:XX:XX | head -8
```

按顺序排查，三条各踩过一次：

1. **服务被 systemd 静默跳过**：旧 unit 有 `ConditionPathExists=/etc/matepad/pen-mac`，
   而那个文件只有装机显式传 `--pen-mac` 才写。`systemctl status` 只给一行
   `skipped because of an unmet condition check`，看起来像"没报错"。现在已删该条件。
2. **BlueZ 不替 HID 外设自动回连**（`plugins/policy.c` 只认 `ReconnectUUIDs`），
   所以必须有个常驻的东西主动 `Connect`。鸿蒙能自己连是靠控制器白名单，别拿它反推 Linux。
3. **配对记录不在 BlueZ 这边**：两个系统共用同一颗控制器（MAC 一样），笔是绑在
   *控制器* 上的，但密钥分别存在鸿蒙 `/data/misc/bluedroid/bt_config.conf` 和
   BlueZ `/var/lib/bluetooth/<adapter>/<mac>/info`。Linux 这份空的，就会去配对，
   而笔认为自己已经绑好了 → BlueZ 收到"unknown key"→ 配对失败。
   把鸿蒙那份搬过来即可：

   ```bash
   python3 tools/pen-bond.py --pull --out /tmp/info     # 主机侧，需 adb 且处于鸿蒙
   install -D -m 600 /tmp/info /var/lib/bluetooth/<adapter>/XX:XX:XX:XX:XX:XX/info
   systemctl restart bluetooth
   ```

   `matepad-bt-import` 只搬 BR/EDR 的 LinkKey，LE-only 的笔会被它跳过，别指望它。
   **注意 LTK 每次重配都会换**（实测 `MetricsId 55→57` 时 `LE_KEY_PENC` 由
   `56866a5d…` 变 `50008286…`），在鸿蒙里"忘记设备"再配一次，Linux 这份就作废，得重搬。

---

## 4. 笔的光标乱飞、压力跳变、偶尔点两下

**先看这条**

```bash
systemctl is-enabled matepad-pen-bluez matepad-pen
libinput list-devices | grep -A3 -i pencil
```

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| `matepad-pen-bluez` 是 enabled | 底座旧实现与现行实现**抢同一个 hidraw** | [F902](features/F902.md) |
| libinput 里出现 Mouse/Keyboard（而不是单一 M-Pencil） | 笔被当成两种设备注册 | [F104](features/F104.md) |

---

## 5. 触摸整屏没反应

**先看这条**

```bash
lsmod | grep -E 'novatek|nt36523'
ls /lib/firmware/novatek/
systemctl status linux70-touch --no-pager
```

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 模块没加载 | `novatek_n9z` 未编进内核 / dts 节点没起 | [F103](features/F103.md) |
| 缺 `novatek/NT36523_THP1300.bin` | 固件缺失 —— 全静默失效，看着像硬件坏 | [F103](features/F103.md) |
| `linux70-touch` 在跑 | 两条触摸路径同时存在（旧桥被误启用） | [F901](features/F901.md) |

> `linux70-touch` 显示 `inactive (dead)` 且原因是 condition failed 是**正常**的。

---

## 6. 蓝牙起不来（`bluetoothctl show` 没有 Controller）

**先看这条**

```bash
ls /lib/firmware/qca/
dmesg | grep -iE 'hci|qca|tty'
```

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 缺 `htbtfw20.tlv` / `htnv20.bin` | 固件缺失 —— hci0 一旦 DOWN 就起不来，像硬件坏 | [F302](features/F302.md) |
| 固件在但没绑上 tty | 需要重绑 | [F302](features/F302.md)（`dby-bt-rebind`） |
| 扫不到笔 | 笔贴磁吸时在充电、不广播；睡着的笔拿起来晃一下即可唤醒 —— **笔身没有按键**，别找键按（物理原因，不是软件） | [F104](features/F104.md) |
| 笔能连上但马上掉、反复 1 秒一轮 | 陈旧 LTK（在鸿蒙上用过笔）。守护进程连续 3 次「连上但 GATT 枚举失败」会自己清 bond 重配 | [F109](features/F109.md) |

---

## 7. 磁吸键盘连上了，打字没反应

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| HOG 读 CCC 失败 | bluez 缺 `hog-ccc-read-error.patch` | [F303](features/F303.md) |
| 键盘在但输入法不弹 | `/etc/environment` 里有 `QT_IM_MODULE=fcitx` | [F611](features/F611.md) |
| 键盘被当成"虚拟键盘"处理 | 装过 F905 那套旧三件套 | [F905](features/F905.md) |

---

## 8. 点「重启到 HarmonyOS」，重启后还是 Linux

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 用的是底座原版脚本 | 它**不清 BCB**，而 ABL 先看 BCB 再看 boot | [F806](features/F806.md) |
| 原版提前退出 | 它把「boot/ramdisk/dtbo 与原厂一致」当成功条件，走 SD 卡的安装永远命中 | [F806](features/F806.md) |

---

## 9. 屏幕键盘永远不弹

**先看这条**

```bash
grep -r QT_IM_MODULE /etc/environment
cat /run/matepad-typing 2>/dev/null
```

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| `/etc/environment` 有 `QT_IM_MODULE=fcitx` | 会让键盘永不弹 | [F611](features/F611.md) |
| `/run/matepad-typing` 显示刚打过字 | 有硬件键盘 → osk-auto 主动关掉虚拟键盘（**正确行为**） | [F703](features/F703.md) |

---

## 10. SSH 连不上，但自检全绿

**先看这条**

```bash
ss -lnt | grep ':22 '
systemctl status ssh.socket ssh.service --no-pager | head -20
```

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 22 没在听 | `dby-hostkeys.service` 的 `Before=` 带上了 `ssh.socket` → 成环 → 服务永远不起 | [F602](features/F602.md) |
| 自检说"已启动" | 自检查的是服务状态，不是监听端口 | [F605](features/F605.md) |

---

## 11. 开机停在某处，连菜单都没有

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 完全没有菜单 | U-Boot 没刷进去 / bootcmd 被改 | [F802](features/F802.md) [F805](features/F805.md) |
| 有菜单，选 Linux 后停住 | FIT 读不出 / bootm 失败（会自动退槽 A） | [F803](features/F803.md) |
| 内核起来了但挂住 | 看串口最后一行；这是槽位救不了的那类 | [F801](features/F801.md) |
| 想强刷 | 音量下 + 插 USB + 短按电源 → fastboot | [F804](features/F804.md) |

---

## 12. 相机没有视频节点

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| `media-ctl -p` 空 | 链路没配 | [F206](features/F206.md)（cam-setup） |
| 有拓扑没节点 | sensor 掉线，需要重绑 | [F206](features/F206.md)（cam-rebind） |
| 后摄不出图但对焦有反应 | MCLK 频率被驱动拒绝 | [F206](features/F206.md) |

---

## 13. 插 USB-C 屏不出图

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| `/sys/class/drm` 没多出口 | DP Alt Mode 没进 | [F307](features/F307.md) |
| 口 connected 但无 EDID | 等 30 s 让 dp-recover 重试 | [F710](features/F710.md) |
| 一插就黑屏（内屏也黑） | 见第 1 条 | [F307](features/F307.md) |

---

## 14. 待机掉电快

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| `cat /sys/power/mem_sleep` 没选 deep | s2ram 没生效 | [F404](features/F404.md) |
| 是 deep 但功耗仍高 | 缺上游的 DDR/互连带宽投票（我们还没有） | [F404](features/F404.md) |
| 待机时功放仍供电 | pcm0p 时代的旧 drop-in 回来了 | [F908](features/F908.md) |

---

## 15. 自动亮度一会儿管用一会儿不管用

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 两个进程都在写 backlight | `matepad_autobright` 与 `matepad-brightness` 双写者，谁后写谁赢 | [F405](features/F405.md) |
| 数据源空 | 传感器守护没起来（但服务显示 active） | [F407](features/F407.md) |

---

## 16. 改了文件 / 换了脚本，一点效果都没有

**这是最通用的一条，先按这个顺序走：**

1. 用路径反查它归谁：[BY-PATH.md](BY-PATH.md)
2. 看它的状态：`active` 才是生效的；`deprecated` / `conditional` 改了也没用
3. 若是 **D 档**（第三方二进制）：在 `dist/units/` 放同名脚本**无效**，
   必须进 postinst 的 `dst|src|mode` 覆盖表
4. 若在 `layer/` 和 deb 里各有一份：以 deb 为准，L3 被 L2 覆盖
5. 若改了首启层：它只在第一次开机跑，改完要么删标记重跑，要么确认它引用的是 L2 的内容

---

## 17. Linux 里执行 `reboot` 黑屏死住

已知行为。**只能用 `poweroff`**，然后按电源键开机。
原因见 [F411](features/F411.md)（关机时间记录依赖正常关机路径）。

---

## 18. 桌面出现重复图标 / 托盘图标叠在一起

| 若 | 最可能原因 | 去看 |
|:--|:--|:--|
| 唤醒后叠在一起 | 需要托盘重排（oneshot） | [F705](features/F705.md) |
| 多了"键盘"图标 | 装了 F905 那套旧三件套 | [F905](features/F905.md) |
| 平板模式没勾选却自启了 | 自启链被加回来了 | [F909](features/F909.md) |
