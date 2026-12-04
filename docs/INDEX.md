# 功能索引

> 本页由 `tools/gen.py` 从 `catalog/*.toml` 生成，**不要手改**。

共 **115** 项。状态分布：生效中 93 ｜ 装了但被条件挡住 1 ｜ 已被取代（待清理） 18 ｜ 实验 2 ｜ 调试工具（不该出包） 1

归属分布：A 自研 86 ｜ B 参考改写 14 ｜ C 第三方源码 2 ｜ D 第三方二进制（无源） 13

## F1 · 显示与输入

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F101`](features/F101.md) | 显示面板与三档刷新率 | B | 生效中 | — |
| [`F102`](features/F102.md) | 背光 RT8555 | B | 生效中 | — |
| [`F103`](features/F103.md) | 触摸 Novatek N9Z | A | 生效中 | — |
| [`F104`](features/F104.md) | 手写笔（坐标 + 压力） | A | 生效中 | matepad-pen.service |
| [`F105`](features/F105.md) | 笔配对 UI | A | 生效中 | — |
| [`F106`](features/F106.md) | 笔悬浮光标 | A | 生效中 | — |
| [`F107`](features/F107.md) | 旋转感知音量键 | A | 生效中 | matepad-volkeys.service |
| [`F108`](features/F108.md) | 音量键提示音 | A | 生效中 | dby-volume-beep.service |
| [`F109`](features/F109.md) | 笔常驻回连（matepad-pen-pair，2026-11-28 覆盖底座） | A | 生效中 | matepad-pen-pair.service |
| [`F110`](features/F110.md) | 原厂 THP 触摸栈（内核取帧 + 用户态解算） | C | 生效中 | matepad-thp.service |
| [`F111`](features/F111.md) | mutter 笔拾取修正（proximity 与 tablet tool 焦点） | B | 生效中 | — |

## F2 · 音频与影像

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F201`](features/F201.md) | 四路扬声器功放 TFA9874 | B | 生效中 | matepad-tfa9874.service |
| [`F202`](features/F202.md) | 四路模拟麦克风采集 | A | 生效中 | — |
| [`F203`](features/F203.md) | UCM 音频路由（现行） | A | 生效中 | dby-ucm-entry.service |
| [`F204`](features/F204.md) | USB-C DisplayPort 音频 | B | 生效中 | matepad-hdmi-audio.service |
| [`F205`](features/F205.md) | 音量 OSD 静音提示 | A | 生效中 | — |
| [`F206`](features/F206.md) | 摄像头链路（OV13B10 + Hi846 + DW9714） | A | 生效中 | matepad-cam-setup.service, matepad-cam-rebind.service |
| [`F207`](features/F207.md) | 相机前端与 V4L2 兼容层 | A | 生效中 | — |
| [`F208`](features/F208.md) | 对焦与前摄翻转 | A | 生效中 | — |
| [`F209`](features/F209.md) | 视频硬解 Venus | B | 生效中 | — |
| [`F210`](features/F210.md) | 音频后处理与时钟 | A | 生效中 | filter-chain.service |

## F3 · 连接与外设

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F301`](features/F301.md) | WiFi（ath11k QCA6390） | B | 生效中 | — |
| [`F302`](features/F302.md) | 蓝牙（QCA6391 经 UART6） | A | 生效中 | — |
| [`F303`](features/F303.md) | 磁吸键盘（MT5727 检测 + BLE HID） | B | 生效中 | — |
| [`F304`](features/F304.md) | USB 复合设备（MTP + 串口） | A | 生效中 | dby-usb-gadget.service, dby-mtp.service |
| [`F305`](features/F305.md) | 基带固件补齐 | D | 生效中 | — |
| [`F306`](features/F306.md) | 蓝牙配对记录导入 | A | 生效中 | — |
| [`F307`](features/F307.md) | USB-C DisplayPort Alt Mode（出图） | B | 生效中 | matepad-dp-recover.service |

## F4 · 电源、充电与传感器

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F401`](features/F401.md) | 充电、电量与 MT5727 检测 | A | 生效中 | matepad-charged.service |
| [`F402`](features/F402.md) | 充电上限（limit_pct） | A | 生效中 | matepad-charge-limit.service |
| [`F403`](features/F403.md) | 充电指示灯 | B | 生效中 | matepad-chargeled-linux70.service |
| [`F404`](features/F404.md) | 深度休眠（s2ram） | B | 生效中 | systemd-suspend.service |
| [`F405`](features/F405.md) | 自动亮度（自研，已停用） | A | 已被取代（待清理） | matepad-autobright.service |
| [`F406`](features/F406.md) | 环境色温跟随 | A | 生效中 | matepad-cctd.service |
| [`F407`](features/F407.md) | 传感器守护（加速度 / 光 / 色温） | A | 生效中 | matepad-sensord.service, hexagonrpcd-sdsp.service |
| [`F408`](features/F408.md) | 震动马达 | A | 生效中 | — |
| [`F409`](features/F409.md) | 电源模式（power-profiles-daemon） | C | 生效中 | power-profiles-daemon.service |
| [`F410`](features/F410.md) | 滑动提频 | A | 生效中 | dby-slide-boost.service |
| [`F411`](features/F411.md) | RTC 闹钟与关机时间记录 | B | 生效中 | matepad-hwclock.service |
| [`F412`](features/F412.md) | 电源键行为 | A | 生效中 | — |

## F5 · 存储与数据

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F501`](features/F501.md) | UFS 启用与内部存储保护 | A | 生效中 | — |
| [`F502`](features/F502.md) | 鸿蒙数据只读挂载 | A | 生效中 | dby-harmony-mount.service |
| [`F503`](features/F503.md) | FBE 密钥取证工具集 | A | 生效中 | — |
| [`F504`](features/F504.md) | 整盘备份与还原 | A | 生效中 | — |
| [`F505`](features/F505.md) | A/B 槽位与回滚 | A | 生效中 | — |
| [`F506`](features/F506.md) | 首启扩根 | A | 生效中 | dby-growroot.service |

## F6 · 系统可靠性

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F601`](features/F601.md) | 首启编排 | A | 生效中 | dby-firstboot.service |
| [`F602`](features/F602.md) | SSH 主机密钥再生成 | A | 生效中 | dby-hostkeys.service |
| [`F603`](features/F603.md) | swap 文件 | A | 生效中 | dby-swapfile.service |
| [`F604`](features/F604.md) | 定时自修复 | A | 生效中 | dby-repair.service, dby-repair.timer |
| [`F605`](features/F605.md) | 自检 | A | 生效中 | dby-selfcheck.service, dby-selfcheck.timer |
| [`F606`](features/F606.md) | 看门狗 | A | 生效中 | dby-watchdog.service, dby-watchdog.timer |
| [`F607`](features/F607.md) | 安全模式 | A | 生效中 | — |
| [`F608`](features/F608.md) | USB 救援模式 | A | 生效中 | dby-usb-rescue.service |
| [`F609`](features/F609.md) | 启动打点 | A | 生效中 | dby-boot-marker.service |
| [`F610`](features/F610.md) | 串口 / 外接控制台 | A | 生效中 | dby-console.service |
| [`F611`](features/F611.md) | 首次设置收尾 | A | 生效中 | dby-finish-setup.service |
| [`F612`](features/F612.md) | 设备参数落盘 | A | 生效中 | dby-device-setup.service, matepad-device-setup.service |
| [`F613`](features/F613.md) | 关键单元顺序编排 | A | 生效中 | dby-late-bringup.service |
| [`F614`](features/F614.md) | 单元修补与去个人化 | A | 生效中 | — |
| [`F615`](features/F615.md) | 软件源与信任链 | A | 生效中 | — |
| [`F616`](features/F616.md) | 实时调度权限 | A | 生效中 | — |
| [`F617`](features/F617.md) | 固件导出与内核应用 | A | 生效中 | — |
| [`F618`](features/F618.md) | 预检回执与依赖补装 | A | 生效中 | — |
| [`F619`](features/F619.md) | 包内簿记（layer.md5 与 overrides） | A | 生效中 | — |
| [`F620`](features/F620.md) | 脱敏的幂等性（重跑不许改坏发行版文件） | A | 生效中 | — |
| [`F621`](features/F621.md) | 镜像 .sha256 的有效期（挂载即失效） | A | 生效中 | — |
| [`F622`](features/F622.md) | 账号改名收尾（GDM 自动登录 / 默认语言 / 用户目录） | A | 生效中 | dby-user-fix.service |

## F7 · 桌面集成

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F701`](features/F701.md) | 自动旋转 | A | 生效中 | — |
| [`F702`](features/F702.md) | 平板模式后端（loa-tabletd） | B | 已被取代（待清理） | loa-tabletd.service |
| [`F703`](features/F703.md) | 屏幕键盘自动弹 | D | 已被取代（待清理） | — |
| [`F704`](features/F704.md) | 硬件键盘活动检测 | D | 生效中 | matepad-typing-watch.service |
| [`F705`](features/F705.md) | 唤醒后托盘重排 | D | 已被取代（待清理） | — |
| [`F706`](features/F706.md) | plasmashell 守护 | D | 已被取代（待清理） | — |
| [`F707`](features/F707.md) | KWin 配置落地 | A | 已被取代（待清理） | — |
| [`F708`](features/F708.md) | 护眼模式 | A | 生效中 | — |
| [`F709`](features/F709.md) | 手电筒 | D | 生效中 | — |
| [`F710`](features/F710.md) | 外接屏 EDID 丢失恢复 | D | 生效中 | matepad-dp-recover.service |
| [`F711`](features/F711.md) | 桌面会话注入 | A | 生效中 | — |
| [`F712`](features/F712.md) | 外接屏亮度（DDC/CI） | D | 生效中 | — |
| [`F713`](features/F713.md) | 品牌与图标 | A | 生效中 | — |
| [`F714`](features/F714.md) | 显示与亮度控制工具 | A | 生效中 | — |
| [`F715`](features/F715.md) | 板级设备树（构建输入本体） | B | 生效中 | — |
| [`F716`](features/F716.md) | dtb 产物溯源与部署闸 | A | 生效中 | — |
| [`F717`](features/F717.md) | 内核补丁集（38 个，可从 pristine 重建） | A | 生效中 | — |
| [`F718`](features/F718.md) | 闸 2 · 镜像 ↔ 登记册双向对账 | A | 生效中 | — |
| [`F719`](features/F719.md) | 外观换皮（Orchis + Papirus，可选） | D | 生效中 | — |
| [`F720`](features/F720.md) | MatePad 设置（统一设置入口） | A | 已被取代（待清理） | — |
| [`F721`](features/F721.md) | GNOME 电源面板里的「电池保养 / 充电上限」 | A | 生效中 | — |
| [`F722`](features/F722.md) | 屏幕键盘跟随磁吸键盘（uinput 补 SW_TABLET_MODE） | A | 生效中 | matepad-tablet-mode.service |
| [`F723`](features/F723.md) | 屏幕键盘跟随磁吸键盘（GNOME 扩展内判定） | A | 生效中 | — |
| [`F724`](features/F724.md) | 触摸与笔拖动窗口的边缘吸附 | A | 生效中 | — |

## F8 · 引导层（U-Boot）

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F801`](features/F801.md) | 内核命令行（bootargs） | A | 生效中 | — |
| [`F802`](features/F802.md) | 启动菜单（bootmenu） | A | 生效中 | — |
| [`F803`](features/F803.md) | A/B 槽启动与兜底 | A | 生效中 | — |
| [`F804`](features/F804.md) | fastboot 救砖入口 | A | 生效中 | — |
| [`F805`](features/F805.md) | recovery 刷写与留底 / 校验 | A | 生效中 | — |
| [`F806`](features/F806.md) | 回 HarmonyOS（清 BCB） | A | 生效中 | — |
| [`F807`](features/F807.md) | 显示输出 90° 旋转（菜单横屏） | A | 生效中 | — |
| [`F808`](features/F808.md) | 开机背光满量程（RT8555） | A | 生效中 | — |

## F9 · 残留、实验与调试

| 编号 | 名称 | 归属 | 状态 | 单元 |
|:--|:--|:--:|:--|:--|
| [`F901`](features/F901.md) | 安卓触摸桥（linux70-touch / binderfs） | D | 装了但被条件挡住 | linux70-touch.service |
| [`F902`](features/F902.md) | 底座笔服务 matepad-pen-bluez（已停用） | D | 已被取代（待清理） | matepad-pen-bluez.service |
| [`F903`](features/F903.md) | 底座旧 UCM（Huawei-MatePad-11-DBY-W09） | D | 已被取代（待清理） | — |
| [`F904`](features/F904.md) | nt36523-thp 的 modprobe 残留 | A | 已被取代（待清理） | — |
| [`F905`](features/F905.md) | 键盘三件套（dby-keyboard / vkbd-autoshow / pen-watch） | A | 已被取代（待清理） | dby-vkbd-autoshow.service, dby-pen-watch.service |
| [`F906`](features/F906.md) | bluetoothd -P input 覆盖 | A | 已被取代（待清理） | — |
| [`F907`](features/F907.md) | 旧扬声器 lua（51-dby-s16.lua） | A | 已被取代（待清理） | — |
| [`F908`](features/F908.md) | 功放 pcm0p 时代 drop-in | A | 已被取代（待清理） | — |
| [`F909`](features/F909.md) | loa-tabletd 自启链 | A | 已被取代（待清理） | — |
| [`F910`](features/F910.md) | ICE 内联加密实验入口 | A | 实验 | — |
| [`F911`](features/F911.md) | 调试入口组 | A | 调试工具（不该出包） | — |
| [`F912`](features/F912.md) | 旧 DP 方案 dby-w09-usbdp.dtsi | A | 已被取代（待清理） | — |
| [`F913`](features/F913.md) | 可选的 DP 连线加强（dby-w09-dp-links.dtsi） | A | 实验 | — |
| [`F914`](features/F914.md) | 未使用芯片的功放配置 | D | 已被取代（待清理） | — |
| [`F917`](features/F917.md) | 打包残留（不该进镜像的东西） | A | 已被取代（待清理） | — |

---

状态含义见 [ARCHITECTURE.md](ARCHITECTURE.md#状态枚举)。
