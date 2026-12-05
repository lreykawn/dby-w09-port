# 按路径反查

> 排障时手上通常是一个路径（`/usr/local/sbin/xxx`、`etc/systemd/...`）。
> 先在这张表里查它属于哪个功能、什么状态。
> **由 `tools/gen.py` 生成，不要手改。**

## 用户态路径

| 路径 | 归属功能 |
|:--|:--|
| `/dby-check-ice.sh` | [`F917`](features/F917.md) 打包残留（不该进镜像的东西）（deprecated） |
| `/dby-extras.sh` | [`F618`](features/F618.md) 预检回执与依赖补装（active） |
| `/dby-w09-kubuntu.itb` | [`F505`](features/F505.md) A/B 槽位与回滚（active） |
| `etc/apt/preferences.d/matepad` | [`F615`](features/F615.md) 软件源与信任链（active） |
| `etc/apt/sources.list.d/matepad.sources` | [`F615`](features/F615.md) 软件源与信任链（active） |
| `etc/bluetooth/main.conf` | [`F109`](features/F109.md) 笔常驻回连（matepad-pen-pair，2026-11-28 覆盖底座）（active） |
| `etc/dbus-1/system.d/net.hadess.SensorProxy.conf` | [`F407`](features/F407.md) 传感器守护（加速度 / 光 / 色温）（active） |
| `etc/dconf/profile/user` | [`F405`](features/F405.md) 自动亮度（自研，已停用）（deprecated） |
| `etc/matepad/autobright.conf` | [`F405`](features/F405.md) 自动亮度（自研，已停用）（deprecated） |
| `etc/matepad/charge.conf` | [`F401`](features/F401.md) 充电、电量与 MT5727 检测（active） |
| `etc/modprobe.d/novatek-n9z.conf` | [`F103`](features/F103.md) 触摸 Novatek N9Z（active） |
| `etc/modprobe.d/nt36523-thp.conf` | [`F904`](features/F904.md) nt36523-thp 的 modprobe 残留（deprecated） |
| `etc/modules-load.d/dby-modules.conf` | [`F618`](features/F618.md) 预检回执与依赖补装（active） |
| `etc/pipewire/filter-chain.conf.d/60-matepad-speaker-eq.conf` | [`F210`](features/F210.md) 音频后处理与时钟（active） |
| `etc/pipewire/pipewire.conf.d/62-matepad-clock.conf` | [`F210`](features/F210.md) 音频后处理与时钟（active） |
| `etc/polkit-1/rules.d/50-matepad-sleep.rules` | [`F412`](features/F412.md) 电源键行为（active） |
| `etc/sddm.conf.d/matepad.conf` | [`F711`](features/F711.md) 桌面会话注入（active） |
| `etc/security/limits.d/26-matepad-realtime.conf` | [`F616`](features/F616.md) 实时调度权限（active） |
| `etc/skel/.config/powermanagementprofilesrc` | [`F707`](features/F707.md) KWin 配置落地（deprecated） |
| `etc/skel/.local/share/kscreen/control/outputs/b5350822fc24a835e633b5bf90f2b56d` | [`F714`](features/F714.md) 显示与亮度控制工具（active） |
| `etc/skel/Desktop/matepad-boot-harmonyos.desktop` | [`F806`](features/F806.md) 回 HarmonyOS（清 BCB）（active） |
| `etc/systemd/logind.conf.d/50-matepad-power-key.conf` | [`F412`](features/F412.md) 电源键行为（active） |
| `etc/systemd/system/bluetooth.service.d/override.conf` | [`F906`](features/F906.md) bluetoothd -P input 覆盖（deprecated） |
| `etc/systemd/system/bluetooth.target.wants/matepad-pen-pair.service` | [`F109`](features/F109.md) 笔常驻回连（matepad-pen-pair，2026-11-28 覆盖底座）（active） |
| `etc/systemd/system/dby-adsp.service` | [`F203`](features/F203.md) UCM 音频路由（现行）（active） |
| `etc/systemd/system/dby-boot-marker.service` | [`F609`](features/F609.md) 启动打点（active） |
| `etc/systemd/system/dby-console.service` | [`F610`](features/F610.md) 串口 / 外接控制台（active） |
| `etc/systemd/system/dby-device-setup.service` | [`F612`](features/F612.md) 设备参数落盘（active） |
| `etc/systemd/system/dby-finish-setup.service` | [`F611`](features/F611.md) 首次设置收尾（active） |
| `etc/systemd/system/dby-firstboot.service` | [`F601`](features/F601.md) 首启编排（active） |
| `etc/systemd/system/dby-growroot.service` | [`F506`](features/F506.md) 首启扩根（active） |
| `etc/systemd/system/dby-harmony-mount.service` | [`F502`](features/F502.md) 鸿蒙数据只读挂载（active） |
| `etc/systemd/system/dby-harmony-mount.service.d/50-soft-fail.conf` | [`F502`](features/F502.md) 鸿蒙数据只读挂载（active） |
| `etc/systemd/system/dby-hostkeys.service` | [`F602`](features/F602.md) SSH 主机密钥再生成（active） |
| `etc/systemd/system/dby-late-bringup.service` | [`F613`](features/F613.md) 关键单元顺序编排（active） |
| `etc/systemd/system/dby-late-bringup.service.d/10-critical-order.conf` | [`F613`](features/F613.md) 关键单元顺序编排（active） |
| `etc/systemd/system/dby-mtp.service` | [`F304`](features/F304.md) USB 复合设备（MTP + 串口）（active） |
| `etc/systemd/system/dby-pen-watch.service` | [`F905`](features/F905.md) 键盘三件套（dby-keyboard / vkbd-autoshow / pen-watch）（deprecated） |
| `etc/systemd/system/dby-repair.service` | [`F604`](features/F604.md) 定时自修复（active） |
| `etc/systemd/system/dby-repair.timer` | [`F604`](features/F604.md) 定时自修复（active） |
| `etc/systemd/system/dby-selfcheck.service` | [`F605`](features/F605.md) 自检（active） |
| `etc/systemd/system/dby-selfcheck.timer` | [`F605`](features/F605.md) 自检（active） |
| `etc/systemd/system/dby-slide-boost.service` | [`F410`](features/F410.md) 滑动提频（active） |
| `etc/systemd/system/dby-slide-boost.service.d/10-require-n9z.conf` | [`F410`](features/F410.md) 滑动提频（active） |
| `etc/systemd/system/dby-swapfile.service` | [`F603`](features/F603.md) swap 文件（active） |
| `etc/systemd/system/dby-ucm-entry.service` | [`F203`](features/F203.md) UCM 音频路由（现行）（active） |
| `etc/systemd/system/dby-usb-gadget.service` | [`F304`](features/F304.md) USB 复合设备（MTP + 串口）（active） |
| `etc/systemd/system/dby-usb-rescue.service` | [`F608`](features/F608.md) USB 救援模式（active） |
| `etc/systemd/system/dby-user-fix.service` | [`F622`](features/F622.md) 账号改名收尾（GDM 自动登录 / 默认语言 / 用户目录）（active） |
| `etc/systemd/system/dby-watchdog.service` | [`F606`](features/F606.md) 看门狗（active） |
| `etc/systemd/system/dby-watchdog.timer` | [`F606`](features/F606.md) 看门狗（active） |
| `etc/systemd/system/hexagonrpcd-sdsp.service` | [`F407`](features/F407.md) 传感器守护（加速度 / 光 / 色温）（active） |
| `etc/systemd/system/linux70-touch.service` | [`F901`](features/F901.md) 安卓触摸桥（linux70-touch / binderfs）（conditional） |
| `etc/systemd/system/linux70-touch.service.d/99-disabled-by-dby.conf` | [`F901`](features/F901.md) 安卓触摸桥（linux70-touch / binderfs）（conditional） |
| `etc/systemd/system/matepad-autobright.service` | [`F405`](features/F405.md) 自动亮度（自研，已停用）（deprecated） |
| `etc/systemd/system/matepad-cam-rebind.service` | [`F206`](features/F206.md) 摄像头链路（OV13B10 + Hi846 + DW9714）（active） |
| `etc/systemd/system/matepad-cam-setup.service` | [`F206`](features/F206.md) 摄像头链路（OV13B10 + Hi846 + DW9714）（active） |
| `etc/systemd/system/matepad-cctd.service` | [`F406`](features/F406.md) 环境色温跟随（active） |
| `etc/systemd/system/matepad-charge-limit.service` | [`F402`](features/F402.md) 充电上限（limit_pct）（active） |
| `etc/systemd/system/matepad-charged.service` | [`F401`](features/F401.md) 充电、电量与 MT5727 检测（active） |
| `etc/systemd/system/matepad-chargeled-linux70.service` | [`F403`](features/F403.md) 充电指示灯（active） |
| `etc/systemd/system/matepad-chargeled-linux70.service.d/50-log-to-file.conf` | [`F403`](features/F403.md) 充电指示灯（active） |
| `etc/systemd/system/matepad-device-setup.service` | [`F612`](features/F612.md) 设备参数落盘（active） |
| `etc/systemd/system/matepad-dp-recover.service` | [`F710`](features/F710.md) 外接屏 EDID 丢失恢复（active） |
| `etc/systemd/system/matepad-hwclock.service` | [`F411`](features/F411.md) RTC 闹钟与关机时间记录（active） |
| `etc/systemd/system/matepad-pen-bluez.service` | [`F902`](features/F902.md) 底座笔服务 matepad-pen-bluez（已停用）（deprecated） |
| `etc/systemd/system/matepad-pen-pair.service` | [`F109`](features/F109.md) 笔常驻回连（matepad-pen-pair，2026-11-28 覆盖底座）（active） |
| `etc/systemd/system/matepad-pen.service` | [`F104`](features/F104.md) 手写笔（坐标 + 压力）（active） |
| `etc/systemd/system/matepad-sensord.service` | [`F407`](features/F407.md) 传感器守护（加速度 / 光 / 色温）（active） |
| `etc/systemd/system/matepad-tablet-mode.service` | [`F722`](features/F722.md) 屏幕键盘跟随磁吸键盘（uinput 补 SW_TABLET_MODE）（active） |
| `etc/systemd/system/matepad-tfa9874.service` | [`F201`](features/F201.md) 四路扬声器功放 TFA9874（active） |
| `etc/systemd/system/matepad-tfa9874.service.d/50-dby-speaker-pcm.conf` | [`F908`](features/F908.md) 功放 pcm0p 时代 drop-in（deprecated） |
| `etc/systemd/system/matepad-tray-relayout.service` | [`F705`](features/F705.md) 唤醒后托盘重排（deprecated） |
| `etc/systemd/system/matepad-typing-watch.service` | [`F704`](features/F704.md) 硬件键盘活动检测（active） |
| `etc/systemd/system/matepad-volkeys.service` | [`F107`](features/F107.md) 旋转感知音量键（active） |
| `etc/systemd/system/matepad-volkeys.service.d/linux70.conf` | [`F107`](features/F107.md) 旋转感知音量键（active） |
| `etc/systemd/system/multi-user.target.wants/dby-user-fix.service` | [`F622`](features/F622.md) 账号改名收尾（GDM 自动登录 / 默认语言 / 用户目录）（active） |
| `etc/systemd/system/oem-config.service.d/matepad.conf` | [`F711`](features/F711.md) 桌面会话注入（active） |
| `etc/systemd/system/power-profiles-daemon.service.d/override.conf` | [`F409`](features/F409.md) 电源模式（power-profiles-daemon）（active） |
| `etc/systemd/system/serial-getty@ttyGS0.service.d/10-after-gadget.conf` | [`F610`](features/F610.md) 串口 / 外接控制台（active） |
| `etc/systemd/system/serial-getty@ttyGS0.service.d/autologin.conf` | [`F610`](features/F610.md) 串口 / 外接控制台（active） |
| `etc/systemd/system/suspend.target.wants/matepad-tray-relayout.service` | [`F705`](features/F705.md) 唤醒后托盘重排（deprecated） |
| `etc/systemd/system/systemd-suspend.service.d/matepad.conf` | [`F404`](features/F404.md) 深度休眠（s2ram）（active） |
| `etc/systemd/system/timers.target.wants/dby-selfcheck.timer` | [`F605`](features/F605.md) 自检（active） |
| `etc/systemd/system/user@.service.d/matepad-realtime.conf` | [`F616`](features/F616.md) 实时调度权限（active） |
| `etc/systemd/user.conf.d/matepad-realtime.conf` | [`F616`](features/F616.md) 实时调度权限（active） |
| `etc/systemd/user/dby-vkbd-autoshow.service` | [`F905`](features/F905.md) 键盘三件套（dby-keyboard / vkbd-autoshow / pen-watch）（deprecated） |
| `etc/systemd/user/dby-volume-beep.service` | [`F108`](features/F108.md) 音量键提示音（active） |
| `etc/systemd/user/default.target.wants/dby-volume-beep.service` | [`F108`](features/F108.md) 音量键提示音（active） |
| `etc/systemd/user/filter-chain.service.d/matepad-wait-sink.conf` | [`F210`](features/F210.md) 音频后处理与时钟（active） |
| `etc/systemd/user/graphical-session.target.wants/loa-tabletd.service` | [`F909`](features/F909.md) loa-tabletd 自启链（deprecated） |
| `etc/systemd/user/loa-tabletd.service` | [`F702`](features/F702.md) 平板模式后端（loa-tabletd）（deprecated） |
| `etc/systemd/user/matepad-hdmi-audio.service` | [`F204`](features/F204.md) USB-C DisplayPort 音频（active） |
| `etc/systemd/user/plasma-plasmashell.service.d/10-matepad-session.conf` | [`F711`](features/F711.md) 桌面会话注入（active） |
| `etc/udev/rules.d/60-matepad-ddc.rules` | [`F712`](features/F712.md) 外接屏亮度（DDC/CI）（active） |
| `etc/udev/rules.d/61-matepad-flashlight.rules` | [`F709`](features/F709.md) 手电筒（active） |
| `etc/udev/rules.d/61-matepad-pen-hidraw.rules` | [`F104`](features/F104.md) 手写笔（坐标 + 压力）（active） |
| `etc/udev/rules.d/70-matepad-camera.rules` | [`F206`](features/F206.md) 摄像头链路（OV13B10 + Hi846 + DW9714）（active） |
| `etc/udev/rules.d/70-mt5727-bt-link.rules` | [`F303`](features/F303.md) 磁吸键盘（MT5727 检测 + BLE HID）（active） |
| `etc/udev/rules.d/79-matepad-pen-hog.rules` | [`F104`](features/F104.md) 手写笔（坐标 + 压力）（active） |
| `etc/udev/rules.d/90-dby-hide-internal-ufs.rules` | [`F501`](features/F501.md) UFS 启用与内部存储保护（active） |
| `etc/wireplumber/main.lua.d/51-dby-s16.lua` | [`F907`](features/F907.md) 旧扬声器 lua（51-dby-s16.lua）（deprecated） |
| `etc/wireplumber/main.lua.d/51-matepad-speakers.lua` | [`F210`](features/F210.md) 音频后处理与时钟（active） |
| `etc/wireplumber/main.lua.d/52-matepad-speakers-raw.lua` | [`F210`](features/F210.md) 音频后处理与时钟（active） |
| `etc/wireplumber/main.lua.d/59-dby-s16-speakers.lua` | [`F210`](features/F210.md) 音频后处理与时钟（active） |
| `etc/xdg/autostart/matepad-fix-docked-rotation.desktop` | [`F701`](features/F701.md) 自动旋转（active） |
| `etc/xdg/autostart/matepad-osk-auto.desktop` | [`F703`](features/F703.md) 屏幕键盘自动弹（deprecated） |
| `etc/xdg/autostart/matepad-plasmashell-guard.desktop` | [`F706`](features/F706.md) plasmashell 守护（deprecated） |
| `etc/xdg/kdeglobals` | [`F707`](features/F707.md) KWin 配置落地（deprecated） |
| `etc/xdg/kwinrc` | [`F707`](features/F707.md) KWin 配置落地（deprecated） |
| `etc/xdg/mimeapps.list` | [`F711`](features/F711.md) 桌面会话注入（active） |
| `usr/lib/matepad/battery-applet-main.qml.ubuntu` | [`F917`](features/F917.md) 打包残留（不该进镜像的东西）（deprecated） |
| `usr/lib/matepad/com.github.maliit.keyboard.desktop.ubuntu` | [`F917`](features/F917.md) 打包残留（不该进镜像的东西）（deprecated） |
| `usr/lib/matepad/linux-boot/Image.gz` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/lib/matepad/linux-boot/SHA256SUMS` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/lib/matepad/linux-boot/cmdline.txt` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/lib/matepad/linux-boot/dtbo.img` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/lib/matepad/linux-boot/ramdisk-payload.img` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/lib/matepad/linux-boot/release.txt` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/lib/matepad/linux-boot/sm8250-huawei-dby-w09.dtb` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/local/bin/__pycache__/matepad-cameracpython-312.pyc` | [`F917`](features/F917.md) 打包残留（不该进镜像的东西）（deprecated） |
| `usr/local/bin/cam` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-addkey` | [`F503`](features/F503.md) FBE 密钥取证工具集（active） |
| `usr/local/bin/dby-eyecare` | [`F708`](features/F708.md) 护眼模式（active） |
| `usr/local/bin/dby-fscrypt-info` | [`F503`](features/F503.md) FBE 密钥取证工具集（active） |
| `usr/local/bin/dby-keyboard` | [`F905`](features/F905.md) 键盘三件套（dby-keyboard / vkbd-autoshow / pen-watch）（deprecated） |
| `usr/local/bin/dby-lin53` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-lin59` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-lin61` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-lin62` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-lin63` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-lin64` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-lin74` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-mnt` | [`F502`](features/F502.md) 鸿蒙数据只读挂载（active） |
| `usr/local/bin/dby-newkeyring` | [`F503`](features/F503.md) FBE 密钥取证工具集（active） |
| `usr/local/bin/dby-nonce` | [`F503`](features/F503.md) FBE 密钥取证工具集（active） |
| `usr/local/bin/dby-p12` | [`F503`](features/F503.md) FBE 密钥取证工具集（active） |
| `usr/local/bin/dby-pen-cursor` | [`F106`](features/F106.md) 笔悬浮光标（active） |
| `usr/local/bin/dby-pen-pair` | [`F105`](features/F105.md) 笔配对 UI（active） |
| `usr/local/bin/dby-praw` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/dby-vibra` | [`F408`](features/F408.md) 震动马达（active） |
| `usr/local/bin/hexagonrpcd` | [`F407`](features/F407.md) 传感器守护（加速度 / 光 / 色温）（active） |
| `usr/local/bin/kwin_wayland` | [`F711`](features/F711.md) 桌面会话注入（active） |
| `usr/local/bin/libcamera-bug-report` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/local/bin/libcamerify` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/local/bin/linux70-diag.sh` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/bin/loa-tabletctl` | [`F702`](features/F702.md) 平板模式后端（loa-tabletd）（deprecated） |
| `usr/local/bin/matepad-autorotate` | [`F701`](features/F701.md) 自动旋转（active） |
| `usr/local/bin/matepad-boot-harmonyos-gui` | [`F806`](features/F806.md) 回 HarmonyOS（清 BCB）（active） |
| `usr/local/bin/matepad-cam-setup` | [`F206`](features/F206.md) 摄像头链路（OV13B10 + Hi846 + DW9714）（active） |
| `usr/local/bin/matepad-camera` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/local/bin/matepad-camera.orig` | [`F917`](features/F917.md) 打包残留（不该进镜像的东西）（deprecated） |
| `usr/local/bin/matepad-display` | [`F714`](features/F714.md) 显示与亮度控制工具（active） |
| `usr/local/bin/matepad-fix-docked-rotation` | [`F701`](features/F701.md) 自动旋转（active） |
| `usr/local/bin/matepad-flashlight` | [`F709`](features/F709.md) 手电筒（active） |
| `usr/local/bin/matepad-focus` | [`F208`](features/F208.md) 对焦与前摄翻转（active） |
| `usr/local/bin/matepad-hdmi-audio-linux70` | [`F204`](features/F204.md) USB-C DisplayPort 音频（active） |
| `usr/local/bin/matepad-osk-auto` | [`F703`](features/F703.md) 屏幕键盘自动弹（deprecated） |
| `usr/local/bin/matepad-plasmashell-guard` | [`F706`](features/F706.md) plasmashell 守护（deprecated） |
| `usr/local/bin/matepad-rear-cam-flip` | [`F208`](features/F208.md) 对焦与前摄翻转（active） |
| `usr/local/bin/matepad-tfa9874` | [`F201`](features/F201.md) 四路扬声器功放 TFA9874（active） |
| `usr/local/bin/matepad-tray-relayout` | [`F705`](features/F705.md) 唤醒后托盘重排（deprecated） |
| `usr/local/lib/matepad-pen/__pycache__/pen.cpython-312.pyc` | [`F917`](features/F917.md) 打包残留（不该进镜像的东西）（deprecated） |
| `usr/local/lib/matepad-pen/matepad-pen-bluez.py` | [`F902`](features/F902.md) 底座笔服务 matepad-pen-bluez（已停用）（deprecated） |
| `usr/local/lib/matepad-pen/matepad-pen-pair.py` | [`F109`](features/F109.md) 笔常驻回连（matepad-pen-pair，2026-11-28 覆盖底座）（active） |
| `usr/local/lib/matepad/__pycache__/matepad-pen.cpython-312.pyc` | [`F917`](features/F917.md) 打包残留（不该进镜像的东西）（deprecated） |
| `usr/local/lib/matepad/matepad-pen.py` | [`F104`](features/F104.md) 手写笔（坐标 + 压力）（active） |
| `usr/local/lib/matepad/pen-buttons-probe.py` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/lib/matepad/pen-pair-ui.py` | [`F105`](features/F105.md) 笔配对 UI（active） |
| `usr/local/lib/matepad/pen-rawanalyze.py` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/lib/matepad/pen-rawcap.py` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/libexec/dby-pen-watch` | [`F905`](features/F905.md) 键盘三件套（dby-keyboard / vkbd-autoshow / pen-watch）（deprecated） |
| `usr/local/libexec/dby-suspend-probe` | [`F404`](features/F404.md) 深度休眠（s2ram）（active） |
| `usr/local/libexec/dby-vkbd-autoshow` | [`F905`](features/F905.md) 键盘三件套（dby-keyboard / vkbd-autoshow / pen-watch）（deprecated） |
| `usr/local/libexec/dby-volume-beep` | [`F108`](features/F108.md) 音量键提示音（active） |
| `usr/local/libexec/hexagonrpc/chrecd` | [`F407`](features/F407.md) 传感器守护（加速度 / 光 / 色温）（active） |
| `usr/local/libexec/libcamera/soft_ipa_proxy` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/local/libexec/libcamera/v4l2-compat.so` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/local/libexec/loa-tabletd` | [`F702`](features/F702.md) 平板模式后端（loa-tabletd）（deprecated） |
| `usr/local/libexec/loa/power-profiles-daemon` | [`F409`](features/F409.md) 电源模式（power-profiles-daemon）（active） |
| `usr/local/libexec/matepad-apply-kwinrc` | [`F707`](features/F707.md) KWin 配置落地（deprecated） |
| `usr/local/libexec/matepad-cctd` | [`F406`](features/F406.md) 环境色温跟随（active） |
| `usr/local/libexec/matepad-osd-mute` | [`F205`](features/F205.md) 音量 OSD 静音提示（active） |
| `usr/local/libexec/matepad-wait-activity-manager` | [`F611`](features/F611.md) 首次设置收尾（active） |
| `usr/local/libexec/mt5727-bt-link.sh` | [`F303`](features/F303.md) 磁吸键盘（MT5727 检测 + BLE HID）（active） |
| `usr/local/sbin/dby-apply-kernel` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/local/sbin/dby-asuser` | [`F618`](features/F618.md) 预检回执与依赖补装（active） |
| `usr/local/sbin/dby-audio-route` | [`F203`](features/F203.md) UCM 音频路由（现行）（active） |
| `usr/local/sbin/dby-backup` | [`F504`](features/F504.md) 整盘备份与还原（active） |
| `usr/local/sbin/dby-boot-marker` | [`F609`](features/F609.md) 启动打点（active） |
| `usr/local/sbin/dby-bt-rebind` | [`F302`](features/F302.md) 蓝牙（QCA6391 经 UART6）（active） |
| `usr/local/sbin/dby-console` | [`F610`](features/F610.md) 串口 / 外接控制台（active） |
| `usr/local/sbin/dby-data` | [`F618`](features/F618.md) 预检回执与依赖补装（active） |
| `usr/local/sbin/dby-depersonalize` | [`F614`](features/F614.md) 单元修补与去个人化（active） |
| `usr/local/sbin/dby-device-setup` | [`F612`](features/F612.md) 设备参数落盘（active） |
| `usr/local/sbin/dby-extras.sh` | [`F618`](features/F618.md) 预检回执与依赖补装（active） |
| `usr/local/sbin/dby-finish-setup.sh` | [`F611`](features/F611.md) 首次设置收尾（active） |
| `usr/local/sbin/dby-firmware` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/local/sbin/dby-firmware.sh` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/local/sbin/dby-firstboot` | [`F601`](features/F601.md) 首启编排（active） |
| `usr/local/sbin/dby-fix-units` | [`F614`](features/F614.md) 单元修补与去个人化（active） |
| `usr/local/sbin/dby-growroot` | [`F506`](features/F506.md) 首启扩根（active） |
| `usr/local/sbin/dby-hm-mount.sh` | [`F502`](features/F502.md) 鸿蒙数据只读挂载（active） |
| `usr/local/sbin/dby-hostkeys` | [`F602`](features/F602.md) SSH 主机密钥再生成（active） |
| `usr/local/sbin/dby-ice-exp1` | [`F910`](features/F910.md) ICE 内联加密实验入口（experimental） |
| `usr/local/sbin/dby-keys` | [`F503`](features/F503.md) FBE 密钥取证工具集（active） |
| `usr/local/sbin/dby-mtp` | [`F304`](features/F304.md) USB 复合设备（MTP + 串口）（active） |
| `usr/local/sbin/dby-once` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/sbin/dby-once-run1` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/sbin/dby-pci-rebind` | [`F301`](features/F301.md) WiFi（ath11k QCA6390）（active） |
| `usr/local/sbin/dby-preflight` | [`F618`](features/F618.md) 预检回执与依赖补装（active） |
| `usr/local/sbin/dby-provision.sh` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/sbin/dby-recovery` | [`F805`](features/F805.md) recovery 刷写与留底 / 校验（active） |
| `usr/local/sbin/dby-repair` | [`F604`](features/F604.md) 定时自修复（active） |
| `usr/local/sbin/dby-repo` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/sbin/dby-restore` | [`F504`](features/F504.md) 整盘备份与还原（active） |
| `usr/local/sbin/dby-rollback` | [`F505`](features/F505.md) A/B 槽位与回滚（active） |
| `usr/local/sbin/dby-rproc-start` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/local/sbin/dby-safe-mode` | [`F607`](features/F607.md) 安全模式（active） |
| `usr/local/sbin/dby-scan` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/sbin/dby-scan-one` | [`F911`](features/F911.md) 调试入口组（debug） |
| `usr/local/sbin/dby-selfcheck` | [`F605`](features/F605.md) 自检（active） |
| `usr/local/sbin/dby-selfcheck-boot` | [`F617`](features/F617.md) 固件导出与内核应用（active） |
| `usr/local/sbin/dby-selfcheck.sh` | [`F605`](features/F605.md) 自检（active） |
| `usr/local/sbin/dby-slide-boost` | [`F410`](features/F410.md) 滑动提频（active） |
| `usr/local/sbin/dby-slot` | [`F505`](features/F505.md) A/B 槽位与回滚（active） |
| `usr/local/sbin/dby-swapfile` | [`F603`](features/F603.md) swap 文件（active） |
| `usr/local/sbin/dby-theme-orchis` | [`F719`](features/F719.md) 外观换皮（Orchis + Papirus，可选）（active） |
| `usr/local/sbin/dby-ucm-entry` | [`F203`](features/F203.md) UCM 音频路由（现行）（active） |
| `usr/local/sbin/dby-usb-gadget` | [`F304`](features/F304.md) USB 复合设备（MTP + 串口）（active） |
| `usr/local/sbin/dby-usb-rescue` | [`F608`](features/F608.md) USB 救援模式（active） |
| `usr/local/sbin/dby-user-fix` | [`F622`](features/F622.md) 账号改名收尾（GDM 自动登录 / 默认语言 / 用户目录）（active） |
| `usr/local/sbin/dby-watchdog` | [`F606`](features/F606.md) 看门狗（active） |
| `usr/local/sbin/matepad-autobright` | [`F405`](features/F405.md) 自动亮度（自研，已停用）（deprecated） |
| `usr/local/sbin/matepad-boot-harmonyos` | [`F806`](features/F806.md) 回 HarmonyOS（清 BCB）（active） |
| `usr/local/sbin/matepad-brightness` | [`F405`](features/F405.md) 自动亮度（自研，已停用）（deprecated） |
| `usr/local/sbin/matepad-bt-import` | [`F306`](features/F306.md) 蓝牙配对记录导入（active） |
| `usr/local/sbin/matepad-cam-rebind` | [`F206`](features/F206.md) 摄像头链路（OV13B10 + Hi846 + DW9714）（active） |
| `usr/local/sbin/matepad-cam-setup` | [`F206`](features/F206.md) 摄像头链路（OV13B10 + Hi846 + DW9714）（active） |
| `usr/local/sbin/matepad-camera` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/local/sbin/matepad-charge-limit` | [`F402`](features/F402.md) 充电上限（limit_pct）（active） |
| `usr/local/sbin/matepad-charged` | [`F401`](features/F401.md) 充电、电量与 MT5727 检测（active） |
| `usr/local/sbin/matepad-chargeled-linux70` | [`F403`](features/F403.md) 充电指示灯（active） |
| `usr/local/sbin/matepad-device-setup` | [`F612`](features/F612.md) 设备参数落盘（active） |
| `usr/local/sbin/matepad-dp-recover` | [`F710`](features/F710.md) 外接屏 EDID 丢失恢复（active） |
| `usr/local/sbin/matepad-hwclock` | [`F411`](features/F411.md) RTC 闹钟与关机时间记录（active） |
| `usr/local/sbin/matepad-modem-firmware` | [`F305`](features/F305.md) 基带固件补齐（active） |
| `usr/local/sbin/matepad-sensord` | [`F407`](features/F407.md) 传感器守护（加速度 / 光 / 色温）（active） |
| `usr/local/sbin/matepad-suspend` | [`F404`](features/F404.md) 深度休眠（s2ram）（active） |
| `usr/local/sbin/matepad-tablet-mode` | [`F722`](features/F722.md) 屏幕键盘跟随磁吸键盘（uinput 补 SW_TABLET_MODE）（active） |
| `usr/local/sbin/matepad-tfa9874` | [`F201`](features/F201.md) 四路扬声器功放 TFA9874（active） |
| `usr/local/sbin/matepad-typing-watch` | [`F704`](features/F704.md) 硬件键盘活动检测（active） |
| `usr/local/sbin/matepad-volkeys` | [`F107`](features/F107.md) 旋转感知音量键（active） |
| `usr/local/sbin/umtprd` | [`F304`](features/F304.md) USB 复合设备（MTP + 串口）（active） |
| `usr/local/share/libcamera/ipa/simple/hi846.yaml` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/local/share/libcamera/ipa/simple/ov13b10.yaml` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/local/share/matepad-sound/directions.wav` | [`F108`](features/F108.md) 音量键提示音（active） |
| `usr/local/share/matepad-sound/smartpa/awinic` | [`F914`](features/F914.md) 未使用芯片的功放配置（deprecated） |
| `usr/local/share/matepad-sound/smartpa/cs` | [`F914`](features/F914.md) 未使用芯片的功放配置（deprecated） |
| `usr/local/share/matepad-sound/smartpa/nxp` | [`F201`](features/F201.md) 四路扬声器功放 TFA9874（active） |
| `usr/local/share/matepad/boot-linux.sh` | [`F505`](features/F505.md) A/B 槽位与回滚（active） |
| `usr/share/alsa/ucm2/conf.d/sm8250/DBY-W09-HiFi.conf` | [`F203`](features/F203.md) UCM 音频路由（现行）（active） |
| `usr/share/alsa/ucm2/conf.d/sm8250/DBY-W09.conf` | [`F203`](features/F203.md) UCM 音频路由（现行）（active） |
| `usr/share/alsa/ucm2/conf.d/sm8250/Huawei-MatePad-11-DBY-W09-HiFi.conf` | [`F903`](features/F903.md) 底座旧 UCM（Huawei-MatePad-11-DBY-W09）（deprecated） |
| `usr/share/alsa/ucm2/conf.d/sm8250/Huawei-MatePad-11-DBY-W09.conf` | [`F903`](features/F903.md) 底座旧 UCM（Huawei-MatePad-11-DBY-W09）（deprecated） |
| `usr/share/applications/com.github.maliit.keyboard.desktop` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/applications/dby-keyboard.desktop` | [`F905`](features/F905.md) 键盘三件套（dby-keyboard / vkbd-autoshow / pen-watch）（deprecated） |
| `usr/share/applications/dby-pen-pair.desktop` | [`F105`](features/F105.md) 笔配对 UI（active） |
| `usr/share/applications/matepad-autorotate.desktop` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/applications/matepad-boot-harmonyos.desktop` | [`F806`](features/F806.md) 回 HarmonyOS（清 BCB）（active） |
| `usr/share/applications/matepad-camera.desktop` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/applications/matepad-flashlight.desktop` | [`F709`](features/F709.md) 手电筒（active） |
| `usr/share/applications/matepad-maliit-keyboard.desktop` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/dbus-1/system.d/org.matepad.AutoBright.conf` | [`F405`](features/F405.md) 自动亮度（自研，已停用）（deprecated） |
| `usr/share/dbus-1/system.d/org.matepad.ChargeLimit.conf` | [`F402`](features/F402.md) 充电上限（limit_pct）（active） |
| `usr/share/dby-w09-extra/layer.md5` | [`F619`](features/F619.md) 包内簿记（layer.md5 与 overrides）（active） |
| `usr/share/dby-w09-extra/overrides` | [`F619`](features/F619.md) 包内簿记（layer.md5 与 overrides）（active） |
| `usr/share/dby-w09-extra/overrides/etc/systemd/system/systemd-suspend.service.d/matepad.conf` | [`F404`](features/F404.md) 深度休眠（s2ram）（active） |
| `usr/share/dby-w09-extra/overrides/usr/local/bin/matepad-camera` | [`F207`](features/F207.md) 相机前端与 V4L2 兼容层（active） |
| `usr/share/dby-w09-extra/overrides/usr/local/sbin/matepad-boot-harmonyos` | [`F806`](features/F806.md) 回 HarmonyOS（清 BCB）（active） |
| `usr/share/dby-w09-extra/overrides/usr/local/sbin/matepad-chargeled-linux70` | [`F403`](features/F403.md) 充电指示灯（active） |
| `usr/share/dby-w09-extra/overrides/usr/local/sbin/matepad-sensord` | [`F407`](features/F407.md) 传感器守护（加速度 / 光 / 色温）（active） |
| `usr/share/dby-w09-extra/overrides/usr/local/sbin/matepad-suspend` | [`F404`](features/F404.md) 深度休眠（s2ram）（active） |
| `usr/share/gnome-shell/extensions/dby-osk@dby.w09/extension.js` | [`F723`](features/F723.md) 屏幕键盘跟随磁吸键盘（GNOME 扩展内判定）（active） |
| `usr/share/icons/hicolor` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/icons/hicolor/scalable/apps/com.github.maliit.keyboard.svg` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/icons/hicolor/scalable/apps/maliit-keyboard.svg` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/icons/hicolor/scalable/apps/w09-linux.svg` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/icons/hicolor/scalable/devices/input-keyboard-virtual.svg` | [`F713`](features/F713.md) 品牌与图标（active） |
| `usr/share/keyrings/matepad-archive-keyring.asc` | [`F615`](features/F615.md) 软件源与信任链（active） |
| `usr/share/matepad/device-files/firmware.txt` | [`F615`](features/F615.md) 软件源与信任链（active） |
| `usr/share/matepad/device-files/manifest.txt` | [`F615`](features/F615.md) 软件源与信任链（active） |
| `usr/share/matepad/version` | [`F615`](features/F615.md) 软件源与信任链（active） |
| `usr/share/plasma/plasmoids/org.kde.plasma.battery/contents/ui/main.qml` | [`F401`](features/F401.md) 充电、电量与 MT5727 检测（active） |
| `usr/share/polkit-1/actions/org.matepad.boot-harmonyos.policy` | [`F806`](features/F806.md) 回 HarmonyOS（清 BCB）（active） |
| `usr/share/polkit-1/actions/org.matepad.pen-pair.policy` | [`F105`](features/F105.md) 笔配对 UI（active） |

## 内核 / 设备树 / 引导层落点

> 这些不是文件系统路径，是源码位置与设备树节点，按编号排。

| 编号 | 落点 |
|:--|:--|
| [`F101`](features/F101.md) | dts: mdss_dsi0 / mdss_dsi0_phy / mdss_dsi0_out（compatible = huawei,dby-w09-nt36523） |
| [`F101`](features/F101.md) | kernel: drivers/gpu/drm/panel/panel-novatek-nt36523.c |
| [`F101`](features/F101.md) | kernel: panel-novatek-nt36523.c 内联四套 DDIC 变体表，按 project id 识别 |
| [`F102`](features/F102.md) | dts: &i2c11 下 richtek,rt8555 节点（GPIO 10 门控） |
| [`F102`](features/F102.md) | kernel: drivers/video/backlight/rt8555_bl.c（159 行） |
| [`F103`](features/F103.md) | dts: &spi14 touchscreen@0（8 MHz，IRQ tlmm 39，reset tlmm 98 ACTIVE_HIGH） |
| [`F103`](features/F103.md) | kernel: drivers/input/touchscreen/novatek-n9z-afe.c（含后续 5 个修正提交） |
| [`F103`](features/F103.md) | kernel: drivers/input/touchscreen/novatek-n9z-core.c（1045 行） |
| [`F103`](features/F103.md) | kernel: drivers/input/touchscreen/novatek-n9z-fw.c（301 行） |
| [`F103`](features/F103.md) | 参考实现（鸿蒙侧 adb 被动采集）：tools/hm-pen-cap.sh（设备侧 getevent，arm/stop/status/pull）+ tools/hm-pen-analyze.py（贴边统计 / 悬停-接触分段 / 5 帧拟合残差，口径同 pen-frames.py），见同文档 §11 |
| [`F103`](features/F103.md) | 参考实现（鸿蒙侧只读挂载）：tools/lpunpack-lite.py 从 super 里定位 vendor/odm → losetup -o/--sizelimit → mount -t erofs ro；栈是 aptouch_daemon + libthp*/libtsa*/libtsaprmt_v1（按项目号索引的参数库），见 RESEARCH-PEN-OFFSET-2026-11-28.md §10 |
| [`F103`](features/F103.md) | 帧率实测：tools/pen-rate.sh（在平板本地跑；/proc/interrupts 里 nvt-n9z 计数即帧数，配 pen_sync_count 读两次取差），见同文档 §12.3 |
| [`F104`](features/F104.md) | tools/pen-raw.py（解 nvt-pen-frame hexdump：帧头/节点/帧尾三段，--diff 找跨帧变化）· tools/pen-rate.sh（IRQ 计数测帧率）· tools/pen-frames.py（坐标估计器对比）· tools/pen-replay.py（笔桥参数离线 A/B）· tools/touch-stat.py（读 /dev/shm/touch-trace，直接判「手指被驱动丢的、被笔桥压的、还是面板在笔模式」） |
| [`F107`](features/F107.md) | usr/local/bin/dby-screen-shot（同一实现的别名） |
| [`F107`](features/F107.md) | usr/local/bin/dby-screenshot（截图助手；默认走 mutter ScreenCast，不需要任何权限） |
| [`F107`](features/F107.md) | usr/local/lib/matepad/screenshot-perm.db（portal 截图权限预置表，供别的程序走 portal 时用） |
| [`F107`](features/F107.md) | var/lib/loa/powerkey.conf（电源键+音量键组合动作，默认 combo_volume_down = dby-screenshot） |
| [`F110`](features/F110.md) | kernel: /dev/thp（misc 10,262）取帧与配置；/dev/input_mt_wrapper（misc 10,263）用户态回推触点 |
| [`F110`](features/F110.md) | kernel: drivers/misc/dby_thp/（7.2 树内新增，42 个文件 16,254 行；见 dby-w09-kernel 补丁 0132） |
| [`F110`](features/F110.md) | private: hm-sysroot/system/bin/aptouch_daemon 与 libthp*/libtsa*/libafehal<project>（第三方二进制，不随仓库分发） |
| [`F110`](features/F110.md) | rootfs: /lib/firmware/novatek/NT36523_THP1300.bin（原装总成）与 NT36523_Z1300.bin（换屏总成） |
| [`F110`](features/F110.md) | rootfs: /opt/dby-thp/candidates（工程号与固件的候选表），/opt/dby-thp/bin/dby-thp-{super,up,project,session}.sh |
| [`F110`](features/F110.md) | services: dby-w09-services/thp/（20 个文件：3 个 preload 库、5 个工具、9 个脚本、1 个 Python、Makefile 与 README） |
| [`F110`](features/F110.md) | tools: dist/pkg/extract-nvt-fw.py（按 NVT 结尾从 libafehal<project>.so 反推固件） |
| [`F111`](features/F111.md) | patch: clutter/clutter/clutter-main.c（clutter_stage_handle_event 的 CLUTTER_PROXIMITY_OUT 分支） |
| [`F111`](features/F111.md) | patch: clutter/clutter/clutter-stage.c（clutter_stage_update_device_for_event、clutter_stage_clear_device_for_event） |
| [`F111`](features/F111.md) | patch: src/wayland/meta-wayland-tablet-tool.c（meta_wayland_tablet_tool_update 的 CLUTTER_PROXIMITY_OUT 分支） |
| [`F111`](features/F111.md) | private: mutter 46.2-1ubuntu0.24.04.18+dby14（libmutter-14-0、libmutter-clutter-14、gir1.2-mutter-14、mutter、mutter-common 五个包） |
| [`F201`](features/F201.md) | dts: speaker-amps 桩 + PRIMARY TDM slot0..3 |
| [`F202`](features/F202.md) | dts: &txmacro / &vamacro / &q6afedai dai@78（TX_CODEC_DMA_TX_3） |
| [`F202`](features/F202.md) | kernel: sound/soc/codecs/lpass-tx-macro.c（+111 行） |
| [`F202`](features/F202.md) | kernel: sound/soc/qcom/qdsp6/{q6afe,q6afe-dai,q6asm-dai,q6routing}.c |
| [`F204`](features/F204.md) | dts: mm3-dai-link + displayport-dai-link + &q6asmdai dai@2 |
| [`F204`](features/F204.md) | kernel: sound/soc/qcom/qdsp6/q6afe.c（DISPLAY_PORT_RX 后端） |
| [`F206`](features/F206.md) | dts: &camss / &csiphy0 / &csiphy2 / &cci0_i2c0 / &cci1_i2c0 + 4 路 regulator |
| [`F206`](features/F206.md) | kernel: drivers/media/i2c/hi846.c（+19/-6） |
| [`F206`](features/F206.md) | kernel: drivers/media/i2c/ov13b10.c（+49/-7） |
| [`F209`](features/F209.md) | firmware: qcom/dby-w09/venus.{mdt,b00..b19}（13 个文件，968 KB） |
| [`F209`](features/F209.md) | kernel: drivers/media/platform/qcom/venus/{hfi_msgs,vdec}.c（+4 行） |
| [`F301`](features/F301.md) | dts: &pcie0 / &pcie0_phy / &pcieport0 |
| [`F301`](features/F301.md) | firmware: ath11k/QCA6390/hw2.0/{amss,board-2,m3}.bin（4 MB） |
| [`F301`](features/F301.md) | kernel: drivers/net/wireless/ath/ath11k/qmi.c（上游 0001-0015 内） |
| [`F302`](features/F302.md) | dts: &uart6 bluetooth 节点（local-bd-address 由 private 构建输入注入） |
| [`F302`](features/F302.md) | firmware: qca/htbtfw20.tlv.zst + qca/htnv20.bin.zst |
| [`F303`](features/F303.md) | dts: mt5727@2b 六个状态节点（i2c3） |
| [`F303`](features/F303.md) | kernel: drivers/power/supply/mt5727.c（1360 行） |
| [`F307`](features/F307.md) | dts: &usb_1_dwc3 port@1(SS) / port@2(SBU)、&usb_1_qmpphy、redriver NB7VPQ904M、AUX 开关 FSA4480 |
| [`F307`](features/F307.md) | dts: dby-w09-dp.dtsi（仓库 dts/ 内，规范副本） |
| [`F401`](features/F401.md) | dts: &spmi_bus 下 chg/fg 节点、&pm8150_gpios、&pon |
| [`F401`](features/F401.md) | kernel: drivers/power/supply/dby-chg.c（980 行）+ dby-chg-core.h |
| [`F401`](features/F401.md) | kernel: drivers/power/supply/dby-fg-readonly.c + dby-fg-core.h |
| [`F402`](features/F402.md) | kernel: dby-chg.c 的 module_param_cb limit_pct（50–100，0644） |
| [`F402`](features/F402.md) | usr/share/polkit-1/actions/org.matepad.charge-limit.policy（allow_active=yes + exec.path） |
| [`F403`](features/F403.md) | dts: led-group-multicolor（红/绿双形态并存） |
| [`F403`](features/F403.md) | kernel: dby-chg 的 LED trigger |
| [`F404`](features/F404.md) | dts: arm,psci-s2ram-param = <0x4100c244> |
| [`F404`](features/F404.md) | kernel: drivers/firmware/psci/psci.c（+56/-3，SYSTEM_SUSPEND 报成 deep） |
| [`F405`](features/F405.md) | etc/dconf/db/local.d/00-matepad-ambient（现在只留默认值：ambient-enabled=true、idle-dim=false） |
| [`F405`](features/F405.md) | etc/dconf/db/local.d/locks/00-matepad-ambient（2026-11-29 已删，见坑） |
| [`F407`](features/F407.md) | dts: &slpi / smp2p-slpi |
| [`F408`](features/F408.md) | dts: vibrator（gpio-vibrator，TLMM GPIO 72，active-high） |
| [`F409`](features/F409.md) | dist/powerprofiles/ppd-driver-qcom.c（编译进 extra） |
| [`F411`](features/F411.md) | dts: rtc-offset@bc / nvram@b100 |
| [`F501`](features/F501.md) | dts: &ice / &ufs_mem_hc / &ufs_mem_phy / ufs_l6a / ufs_l17a |
| [`F618`](features/F618.md) | dby-extras.sh |
| [`F620`](features/F620.md) | pkg/check-clean-rootfs.sh |
| [`F620`](features/F620.md) | pkg/dby-sanitize |
| [`F620`](features/F620.md) | pkg/mk-wash-rootfs.sh |
| [`F621`](features/F621.md) | pkg/check-clean-rootfs.sh |
| [`F621`](features/F621.md) | pkg/mk-cardimg.sh |
| [`F715`](features/F715.md) | dts: NOTICE / provenance.md（上游版权声明汇编与来源比对记录） |
| [`F715`](features/F715.md) | dts: dby-w09-dp.dtsi（DP 那半边，见 F307） |
| [`F715`](features/F715.md) | dts: legacy/dby-w09-usbdp.dtsi（已废弃旧 DP 方案，只作留存，见 F912） |
| [`F715`](features/F715.md) | dts: sm8250-huawei-dby-w09.dts（69,448 B · sha256 f48f3ffb1fa3 · 2,005 行 · 展开后 1,094 节点） |
| [`F715`](features/F715.md) | dts: upstream-sha256.json（32 个上游 include 的 sha256，构建期逐个校验） |
| [`F715`](features/F715.md) | dts: 构建链 tools/build-board-dtb.py → cpp → dtc → dby-w09.dtb |
| [`F716`](features/F716.md) | artifact: private/dtb-current/dby-w09.dtb + build-info.json（待部署产物与源指纹） |
| [`F716`](features/F716.md) | script: k72/dist/deploy.sh（加 --force-stale-dtb 覆盖口，默认拒绝） |
| [`F716`](features/F716.md) | script: k72/dist/pkg/check-dtb-current.sh（产物闸，deploy.sh 前置调用） |
| [`F717`](features/F717.md) | kernel: dby-w09-kernel-main/patches/0001-0041（39 个补丁） |
| [`F717`](features/F717.md) | kernel: dby-w09-kernel-main/patches/README.md（分区、来源、为什么空两号） |
| [`F717`](features/F717.md) | kernel: dby-w09-kernel-main/patches/superseded/（旧 0016/0017，只作历史，不要打） |
| [`F717`](features/F717.md) | script: k72/dist/patches/verify-repro.sh（15 秒验证：pristine + 39 补丁 == 5136c7e 的 tree） |
| [`F717`](features/F717.md) | script: k72/rebuild.sh（在 worktree 里打补丁、编 Image、出 dtb） |
| [`F717`](features/F717.md) | script: tools/card-fingerprint.py（从设备卡上的 itb 拆 kernel/fdt 报 sha：问「设备到底在跑什么」时唯一可信的判据） |
| [`F718`](features/F718.md) | script: Makefile 的 gate2 / gate2-report / residue / preflight |
| [`F718`](features/F718.md) | script: k72/dist/pkg/purge-residue.sh（按清单清 rootfs，带 --dry-run 与清后自证） |
| [`F718`](features/F718.md) | script: tools/gate2-image.py（三类判据：登记了但镜像没有 / 镜像有但账外 / 废弃残留还在） |
| [`F718`](features/F718.md) | script: tools/residue.py（从 status=deprecated 生成待清理清单，给打包链用） |
| [`F720`](features/F720.md) | usr/local/lib/matepad/matepad-settings.py（2026-11-29 已删） |
| [`F720`](features/F720.md) | usr/share/applications/matepad-settings.desktop（2026-11-29 已删） |
| [`F721`](features/F721.md) | tools/gnome-panel/patch-power.py + deploy.sh + rollback.sh + README（打补丁与重建流程；源码在设备 ~/gcc-src/gnome-control-center-46.7） |
| [`F721`](features/F721.md) | usr/share/dby-w09-extra/overrides/usr/bin/gnome-control-center（包里那份，postinst 盖到 /usr/bin；md5 fab0fa2e） |
| [`F722`](features/F722.md) | etc/dconf/db/local.d/00-dby-input-sources（screen-keyboard-enabled 置 false） |
| [`F724`](features/F724.md) | usr/local/share/gnome-shell/extensions/tiling-assistant@ubuntu.com/src/extension/moveHandler.js（覆盖版；源在构建区 dist/pkg/aux/gnome-extensions/tiling-assistant@ubuntu.com/） |
| [`F801`](features/F801.md) | uboot: board/dby-w09.env 的 bootargs |
| [`F801`](features/F801.md) | 设备上 /proc/cmdline |
| [`F802`](features/F802.md) | uboot: board/dby-w09.env 的 bootmenu_style / bootmenu_0..5 |
| [`F802`](features/F802.md) | uboot: cmd/bootmenu.c 的 focus_render() 与 focus_fit() |
| [`F802`](features/F802.md) | uboot: patches/0008-bootmenu-focus.patch |
| [`F803`](features/F803.md) | uboot: boot_main / boot_a / boot_b / boot_linux=run boot_main || run boot_a |
| [`F804`](features/F804.md) | fastboot=fastboot -l $fastboot_addr_r usb 0 |
| [`F804`](features/F804.md) | uboot: button_cmd_0 = run fastboot（Volume Down） |
| [`F805`](features/F805.md) | uboot commit 8118d81（自动留底）、b87f476（verify 子命令） |
| [`F805`](features/F805.md) | uboot: dby-recovery.sh |
| [`F806`](features/F806.md) | uboot: boot_harmonyos=bcb load scsi 0 misc && bcb clear command && bcb store && reset |
| [`F807`](features/F807.md) | uboot: drivers/video/simplefb.c（逻辑画布） |
| [`F807`](features/F807.md) | uboot: drivers/video/video-uclass.c 的 video_flush_copy() / video_flush_dcache() |
| [`F807`](features/F807.md) | uboot: dts 里 framebuffer 节点的 rot-out = <90> |
| [`F807`](features/F807.md) | uboot: include/video.h 的 video_uc_plat.copy_rot |
| [`F807`](features/F807.md) | uboot: patches/0009-video-rot90-landscape-menu.patch |
| [`F808`](features/F808.md) | kernel: drivers/video/backlight/rt8555_bl.c（probe 时不写亮度） |
| [`F808`](features/F808.md) | uboot: arch/arm/mach-snapdragon/dby-rt8555.c |
| [`F808`](features/F808.md) | uboot: dts 的 &i2c11 |
| [`F808`](features/F808.md) | uboot: patches/0010-backlight-rt8555-full-scale.patch |
| [`F912`](features/F912.md) | dts/dby-w09-usbdp.dtsi（3,230 B，11-18） |
| [`F913`](features/F913.md) | private: dby-w09-dp-links.dtsi（2,049 B，11-24） |
