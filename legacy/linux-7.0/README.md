# 7.0 时代的移植驱动（存档，不是构建输入）

**这些文件不参与当前构建。** 当前内核是 7.2.10（`k72/linux-7.2.10` + `k72/dist/patches/` 38 个补丁）。
这个目录存在的唯一理由：这些文件在 7.0 时代的 `~/src/matepad-linux-7.0` 树里是**唯一副本**，
而该目录看起来像"上游解包"，随时可能被当成垃圾清掉。

## 为什么这棵树特殊

`~/src/matepad-linux-7.0` 与官方 `linux-7.0.14.tar.xz` 逐项比对：

| | 条目数 |
|:--|--:|
| 官方 tar | 93,030 |
| 磁盘上的树 | 93,039 |

差的正好是本目录这 10 个文件（+9，其中 `panel-huawei-dby-w09.c` 与 `-cmds.h` 算两条）。
**其余 93,030 条逐字节等同上游**，也就是说这棵树 = 干净上游 + 10 个本地文件，
没有任何"手改上游文件"的痕迹。正因为干净，删掉它不会有任何报错、也不会有人发现丢了东西。

## 每个文件后来去哪了

| 7.0（本目录） | 7.2.10 现状 | 说明 |
|:--|:--|:--|
| `drivers/input/touchscreen/huawei-thp-lite.c` | `drivers/input/touchscreen/novatek-n9z-{core,afe,fw}.c` + `novatek-n9z.h` | 重写：拆出 AFE 与固件加载，笔的坐标/悬浮从这条链路出 |
| `drivers/gpu/drm/panel/panel-huawei-dby-w09.c` + `-cmds.h` | `panel-novatek-nt36523.c` + `dby-w09-panel-data.h` | 改用上游 NT36523 驱动 + 板级数据头，不再自带面板驱动 |
| `drivers/power/supply/matepad-fg.c` | `dby-fg-readonly.c` + `dby-fg-core.h` | 重写，且**只读**：不再配置 gauge，只读已在跑的 PM8150B GEN4 |
| `drivers/video/backlight/rt8555_bl.c` | `drivers/video/backlight/rt8555_bl.c` | **逐字节相同**，从 7.0 一直用到 7.2.10 |
| `arch/arm64/boot/dts/qcom/sm8250-huawei-dby-w09.dts`（64,456 B） | 同名文件 69,448 B | 7.2.10 版多 5 KB：DP、ICE 等节点是后来加的 |
| `dby-w09-{camera,power,typec,usbdp}.dtsi` | 仍在 7.2.10 使用（`usbdp`/`typec` 已并入板级 dts） | 见 `dts/` |

> 板级 dts 的**规范副本**是 `dby-w09-port/dts/`，不是本目录，也不是构建树。
> 本目录的 `.dts` 只作 7.0 时代的历史对照。

## 会不会漏掉了什么

2026-11-27 查过：7.2.10 树里没有 `huawei-thp-lite.c` / `panel-huawei-dby-w09.c` /
`matepad-fg.c` 的同名文件，**不是功能掉了**，是重写换了名字，对应关系如上表。
判断依据是 `ls drivers/*/ | grep -iE 'huawei|novatek|dby'` 逐个对上的。

## 许可

全部 `SPDX-License-Identifier: GPL-2.0-only`，版权头随文件保留。与本仓库的 GPL-2.0-only 一致。
