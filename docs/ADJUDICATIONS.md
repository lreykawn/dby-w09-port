# 重复实现判定表

同一个功能历史上做过不止一次。这张表回答**哪一个才是真的在跑**，
以及另一个为什么还在包里。判据一律是「文件/条件/服务状态」，不是印象。

| 残留编号 | 残留实现 | 状态 | 现行实现 | 判据 |
|:--|:--|:--|:--|:--|
| [`F405`](features/F405.md) | 自动亮度（自研，已停用） | 已被取代（待清理） | GNOME 设置 ▸ 电源 ▸ 自动屏幕亮度（`org.gnome.settings-daemon.plugins.power ambient-enabled`，gsd-power 直接调 panel0-backlight） | 遮住感光孔亮度下降；cat /sys/class/backlight/*/brightness 随之变。busctl --system get-property org.matepad.AutoBright /org/matepad/AutoBright org.matepad.AutoBright AmbientLight 能读到照度。 |
| [`F702`](features/F702.md) | 平板模式后端（loa-tabletd） | 已被取代（待清理） | GNOME 原生（mutter 自动旋转 + 电源面板自动亮度）；MatePad 设置（F720）已不再承担这两项 | qdbus org.loa.Tablet1 有对象；切换模式后 UI 变化。 |
| [`F703`](features/F703.md) | 屏幕键盘自动弹 | 已被取代（待清理） | F720（改用 GNOME 原生 OSK） | 吸键盘后点输入框不弹键盘；拔掉后弹。 |
| [`F705`](features/F705.md) | 唤醒后托盘重排 | 已被取代（待清理） | F720（GNOME 没有这个问题） | 唤醒后托盘图标不重叠。 |
| [`F706`](features/F706.md) | plasmashell 守护 | 已被取代（待清理） | F720（GNOME Shell 由 systemd 管，不需要这个守卫） | kill plasmashell 后几秒内自动回来。 |
| [`F707`](features/F707.md) | KWin 配置落地 | 已被取代（待清理） | F720（GNOME 的设置走 gsettings/dconf） | kreadconfig5 --file kwinrc 与仓库里的值一致。 |
| [`F720`](features/F720.md) | MatePad 设置（统一设置入口） | 已被取代（待清理） | F721（充电上限进电源面板）+ F109（配对全自动，不需要界面） | 设备上 `ls /usr/local/lib/matepad/matepad-settings.py` 应为 No such file；抽屉里没有「MatePad 设置」；自检的「平板设置」段只报补丁二进制与 hold 两条 OK。 |
| [`F901`](features/F901.md) | 安卓触摸桥（linux70-touch / binderfs） | 装了但被条件挡住 | F103 | systemctl status linux70-touch 应为 inactive (dead)，且原因是 condition failed —— 这是**正常**状态。 |
| [`F902`](features/F902.md) | 底座笔服务 matepad-pen-bluez（已停用） | 已被取代（待清理） | F104 | `systemctl is-enabled matepad-pen-bluez` 应为 disabled，且 /etc/systemd/system/multi-user.target.wants/ 下没有它。 |
| [`F903`](features/F903.md) | 底座旧 UCM（Huawei-MatePad-11-DBY-W09） | 已被取代（待清理） | F203 | cat /proc/asound/cards 的 name 是 DBY-W09；alsaucm -c hw:0 list 用的是 DBY-W09.conf。 |
| [`F904`](features/F904.md) | nt36523-thp 的 modprobe 残留 | 已被取代（待清理） | F103 | modinfo nt36523_thp 应报找不到；lsmod | grep nt36523 为空。 |
| [`F905`](features/F905.md) | 键盘三件套（dby-keyboard / vkbd-autoshow / pen-watch） | 已被取代（待清理） | F703 / F704 / F104 | command -v dby-keyboard 应失败。 |
| [`F906`](features/F906.md) | bluetoothd -P input 覆盖 | 已被取代（待清理） | F302 / F104 | systemctl cat bluetooth | grep ExecStart 不应含 -P input。 |
| [`F907`](features/F907.md) | 旧扬声器 lua（51-dby-s16.lua） | 已被取代（待清理） | F201 | ls /etc/wireplumber/main.lua.d/ 只有 59-dby-s16-speakers.lua（及底座的 51/52）。 |
| [`F908`](features/F908.md) | 功放 pcm0p 时代 drop-in | 已被取代（待清理） | F201 | systemctl cat matepad-tfa9874 不应出现 50-dby-speaker-pcm。 |
| [`F909`](features/F909.md) | loa-tabletd 自启链 | 已被取代（待清理） | F702 | systemctl --user is-enabled loa-tabletd 应为 disabled（除非用户手动勾选）。 |
| [`F912`](features/F912.md) | 旧 DP 方案 dby-w09-usbdp.dtsi | 已被取代（待清理） | F307 | grep include dby-w09-usbdp board.dts 应无命中。 |
| [`F914`](features/F914.md) | 未使用芯片的功放配置 | 已被取代（待清理） | F201 | i2cdetect -y 3 上只有 TFA9874 的地址；awinic/cs 的 XML 没有被任何服务打开（lsof 无）。 |
| [`F917`](features/F917.md) | 打包残留（不该进镜像的东西） | 已被取代（待清理） | F619 / F701（打包流程本身） | `python3 tools/gate2-image.py --image <镜像>` 的 C 段应为 0。 |

## 两条最危险的

- **F902**（底座两套笔实现）：与现行 F104 争同一个 hidraw，起来不报错，现象是光标乱飞。
- **F906**（bluetoothd `-P input`）：加回去笔就点不动，而 pen 服务仍显示 active。
