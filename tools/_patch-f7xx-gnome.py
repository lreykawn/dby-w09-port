#!/usr/bin/python3
"""把 F7xx 桌面集成从 Plasma 5.27 对齐到 GNOME 46。

换底片之后（2026-11-28）这批条目里有一半在 GNOME 下不成立，登记册还在写
Plasma 的实现方式。本脚本只动 catalog，跑完再用 tools/gen.py 重新生成 docs/。

  F701 自动旋转       → 改写成 GNOME orientation-lock（原 KScreen 那套已废）
  F702 loa-tabletd    → deprecated（靠 kscreen-doctor，GNOME 下没有）
  F703 屏幕键盘自动弹  → deprecated（KWin VirtualKeyboard 专用）
  F705 唤醒后托盘重排  → deprecated（PlasmaShell 脚本接口）
  F706 plasmashell守护 → deprecated（已停用）
  F707 KWin 配置落地   → deprecated（kwinrc 不存在）
  新增 F720 MatePad 设置（统一入口）+ KDE 残留清理
"""
import sys

PATH = "catalog/F7xx-desktop.toml"
src = open(PATH, encoding="utf-8").read()


def sub(old, new, label):
    global src
    n = src.count(old)
    if n != 1:
        print("[error] %s 匹配 %d 处" % (label, n), file=sys.stderr)
        sys.exit(1)
    src = src.replace(old, new, 1)
    print("[ok] %s" % label)


sub("# F7xx · 桌面集成（Plasma 5.27）",
    "# F7xx · 桌面集成（GNOME 46）\n"
    "#\n"
    "# 2026-11-28 底片从 Kubuntu 换成 Ubuntu GNOME 之后，凡是靠 KWin /\n"
    "# kscreen-doctor / PlasmaShell / KDE KCM 的条目都不成立了，已逐条标成\n"
    "# deprecated 并写明被谁取代。仍然生效的是与桌面环境无关的那些\n"
    "# （手电筒、EDID 恢复、硬件键盘检测、护眼）。",
    "文件头")

sub('''mechanism = "读传感器方向（F407），按重力方向调 KWin 输出旋转；dock 状态变化时做一次修正，避免吸键盘后方向卡住。"
usage = "自动；可在系统设置里关。"
verify = "转平板屏幕跟着转；吸上键盘后方向不再乱跳。"
pitfalls = [
  "Plasma 5.27 的 kscreen-doctor 没有 autoRotatePolicy，必须自己算方向，换 Plasma 6 要重做。",
  "与 KWin 内建旋转同时开启会互相抢，只能留一个。",
]''',
    '''mechanism = "GNOME 原生：mutter 自己消费 iio-sensor-proxy（F407，由 matepad-sensord 提供）的方向，再按 gsettings 的 org.gnome.settings-daemon.peripherals.touchscreen orientation-lock 决定跟不跟。matepad-autorotate 只是这个键的命令行开关，跟快速设置里那个旋转锁是同一个键。"
usage = "快速设置里的旋转锁；或 matepad-autorotate on|off|status；MatePad 设置（F720）里也有开关。"
verify = "转平板屏幕跟着转；matepad-autorotate status 返回 true/false。"
pitfalls = [
  "**原来是 KScreen/KWin 那套**：Plasma 5.27 靠 kscreen-doctor 改输出旋转，而它没有 autoRotatePolicy，所以当年是自己算方向。换 GNOME 后 kded5 不在，matepad-autorotate 点一下只会打印 KScreen daemon not running —— 2026-11-28 已改写成 gsettings 版。",
  "orientation-lock 的语义是反的：true = 锁定当前方向，false = 自动旋转，写反就是「怎么转都不动」。",
  "matepad-fix-docked-rotation（吸键盘后修正方向）读写的是 ~/.local/share/kscreen/control，GNOME 下没有这个目录，已从自启动里停用。",
]''',
    "F701 自动旋转")

sub('''id = "F702"
name = "平板模式后端（loa-tabletd）"
group = "F7"
owner = "B"
status = "active"''',
    '''id = "F702"
name = "平板模式后端（loa-tabletd）"
group = "F7"
owner = "B"
status = "deprecated"''',
    "F702 状态")

sub('''evidence = "CoWave Plasma 6 版接口 + 我们重写实现"''',
    '''replaced_by = "F720（MatePad 设置）"
evidence = "CoWave Plasma 6 版接口 + 我们重写实现"''',
    "F702 replaced_by")

sub('''  "**必须在设置面板里勾选才激活** —— 自启链已按用户要求 DROP（F909），不要加回。",
]''',
    '''  "**必须在设置面板里勾选才激活** —— 自启链已按用户要求 DROP（F909），不要加回。",
  "**GNOME 下整体不成立**：它调 kscreen-doctor 改屏幕方向，而 GNOME 没有 kscreen-doctor，mutter 自己消费传感器方向；自动亮度那部分也只是 org.matepad.AutoBright 的代理。旋转与自动亮度已改由 F720 直接调 gsettings 和 AutoBright，这个后端不再启用。",
]''',
    "F702 坑")

sub('''id = "F703"
name = "屏幕键盘自动弹"
group = "F7"
owner = "D"
status = "active"''',
    '''id = "F703"
name = "屏幕键盘自动弹"
group = "F7"
owner = "D"
status = "deprecated"''',
    "F703 状态")

sub('''pitfalls = [
  "不能靠「读 input 设备」直接判断 —— 会话进程没有权限；所以才拆成 typing-watch + osk-auto 两个。",
  "D 档无源码，只能覆盖不能改。",
]
evidence = "svesnav 二进制（snapshots/2026-11-24-preflash/tree）"''',
    '''replaced_by = "F720（改用 GNOME 原生 OSK）"
pitfalls = [
  "不能靠「读 input 设备」直接判断 —— 会话进程没有权限；所以才拆成 typing-watch + osk-auto 两个。",
  "D 档无源码，只能覆盖不能改。",
  "**它设的是 org.kde.kwin.VirtualKeyboard**，GNOME 下没有这个接口。GNOME 46 用 org.gnome.desktop.a11y.applications screen-keyboard-enabled（maliit 由 gnome-shell 自己拉起，接硬件键盘时自动收起），该键已置 true；自启动已停用（2026-11-28）。",
]
evidence = "svesnav 二进制（snapshots/2026-11-24-preflash/tree）"''',
    "F703 坑")

sub('''id = "F705"
name = "唤醒后托盘重排"
group = "F7"
owner = "D"
status = "active"''',
    '''id = "F705"
name = "唤醒后托盘重排"
group = "F7"
owner = "D"
status = "deprecated"''',
    "F705 状态")

sub('''pitfalls = ["它是 oneshot，dby-repair 刻意不 start 它，否则每次 repair 都白重排一次面板。"]
evidence = "svesnav 二进制（D 档）"''',
    '''replaced_by = "F720（GNOME 没有这个问题）"
pitfalls = [
  "它是 oneshot，dby-repair 刻意不 start 它，否则每次 repair 都白重排一次面板。",
  "走的是 qdbus org.kde.plasmashell /PlasmaShell 脚本接口，GNOME 下 plasmashell 不存在，整条链路失效；GNOME 的顶栏也没有「唤醒后图标叠在一起」这个问题。",
]
evidence = "svesnav 二进制（D 档）"''',
    "F705 坑")

sub('''id = "F706"
name = "plasmashell 守护"
group = "F7"
owner = "D"
status = "active"''',
    '''id = "F706"
name = "plasmashell 守护"
group = "F7"
owner = "D"
status = "deprecated"''',
    "F706 状态")

sub('''pitfalls = ["与 F606 看门狗功能重叠，两者同时启用会重复拉起（D4）。"]
evidence = "svesnav 二进制（D 档）"''',
    '''replaced_by = "F720（GNOME Shell 由 systemd 管，不需要这个守卫）"
pitfalls = [
  "与 F606 看门狗功能重叠，两者同时启用会重复拉起（D4）。",
  "它靠 pgrep ksmserver 判断会话还没结束，GNOME 下没有 ksmserver，每次登录都会立刻 exit 0 —— 纯粹白跑一个进程，自启动已停用（2026-11-28）。",
]
evidence = "svesnav 二进制（D 档）"''',
    "F706 坑")

sub('''id = "F707"
name = "KWin 配置落地"
group = "F7"
owner = "A"
status = "active"''',
    '''id = "F707"
name = "KWin 配置落地"
group = "F7"
owner = "A"
status = "deprecated"''',
    "F707 状态")

sub('''pitfalls = ["只能在值缺失时写，不能每次开机都覆盖，否则用户设置会被重置。"]
evidence = "自研"''',
    '''replaced_by = "F720（GNOME 的设置走 gsettings/dconf）"
pitfalls = [
  "只能在值缺失时写，不能每次开机都覆盖，否则用户设置会被重置。",
  "kwinrc / kdeglobals 在 GNOME 下没人读；等价的窗口贴边与触摸手势由 mutter 的 gsettings 管（org.gnome.mutter.*、org.gnome.desktop.wm.*），要改就写 dconf 默认值，不要再走 kwinrc。",
]
evidence = "自研"''',
    "F707 坑")

MECH = ("gnome-control-center 46 的面板是编译进单文件的，**没有第三方插件机制**"
        "（external panel 在 44 就被移除了，X-GNOME-Settings-Panel 现在只是应用菜单的分类），"
        "所以第三方没法往系统设置里加一页。Kubuntu 时代这件事由两个 KDE KCM"
        "（kcm_matepad_autobright.so、kcm_matepad_tablet.so）加 loa-tabletd 后端做，换 GNOME 后宿主全没了，"
        "自检却还在检查那两个 .so —— 每台机器稳定报两条假警告。"
        "于是用一个 libadwaita 应用补上，界面跟系统设置一致，只放系统设置里没有的几项："
        "自动旋转（gsettings orientation-lock）、自动亮度与环境光读数（org.matepad.AutoBright）、"
        "配对新笔（笔不广播可发现标志也不报名字，系统蓝牙面板列不出来）、"
        "充电上限（/sys/module/dby_chg 的 limit_pct）。"
        "刻意不重复造轮子的：性能模式（电源面板自带 power-profiles 三档）、"
        "亮度滑块（电源面板自带）、Wi-Fi/蓝牙/显示器（原生面板更好用）。")

F720 = '''

[[feature]]
id = "F720"
name = "MatePad 设置（统一设置入口）"
group = "F7"
owner = "A"
status = "active"
layer = ["userspace", "desktop"]
paths = [
  "usr/local/lib/matepad/matepad-settings.py",
  "usr/share/applications/matepad-settings.desktop",
  "usr/share/applications/dby-pen-pair.desktop",
]
units = []
mechanism = "%s"
usage = "抽屉里的「MatePad 设置」；或直接跑 /usr/local/lib/matepad/matepad-settings.py。"
verify = "三个页面都能读到当前值（旋转状态、环境光 lux、笔的电量、电池百分比）；改动立刻生效且重启不丢。"
pitfalls = [
  "**别指望把它塞进系统设置**：46 没有插件机制，硬写 desktop 的 X-GNOME-Settings-Panel 只会出现在应用菜单里。要做真面板得改 gnome-control-center 源码重编。",
  "**笔配对不能改用系统蓝牙面板**：笔广播时不带「可被发现」标志、也不报名字，列表永远是空的（dby-pen-pair 的注释里有实测）。所以配对入口必须留着自己的扫描。",
  "改 gsettings 必须带 HOME=/home/alice：sudo setpriv --reuid=1000 只换 uid 不换 HOME，会写进 /root/.config/dconf，看着「改了没反应」。",
  "写充电上限会弹 polkit 授权（改的是内核模块参数），这是有意的 —— 不给普通用户静默改电池策略的权限。",
  "同一批清理里删掉了 KDE 的东西：systemsettings / kde-config-fcitx5 / kde-cli-tools 三个包（连带 4 个设置条目），以及 kcm_trash / kbd-layout-viewer5 / gnome-system-monitor-kde 三个 desktop。kdialog 和 qml-module-org-kde-qqc2desktopstyle 不能删 —— 底座 matepad-dby-w09 的 Depends 里有它们。",
]
evidence = "自研；取代 F702 的 KDE KCM 前端（2026-11-28）"
''' % MECH

src = src.rstrip("\n") + "\n" + F720
open(PATH, "w", encoding="utf-8").write(src)
print("[ok] 已写入 %s（含新增 F720）" % PATH)
