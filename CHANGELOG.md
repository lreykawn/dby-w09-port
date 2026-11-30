## [1.4.50] - 2026-11-30

### 首启把时区丢在半路；两处 Plasma 假设只认旧桌面

用户第一次用 App 写卡、真机首启这台纯净包（账号 `snow`）。逐项核对时，
**界面承诺的和系统里实际的不是一回事**，而且两处脚本还在按 Kubuntu 时代的前提干活。

**一、载荷里的 `timezone` / `locale` / `fullname` 三项被整段丢掉。**
App 的确认页写着「时区 Asia/Shanghai」，装出来的系统是 `Etc/UTC`——差 8 小时，
而没人会想到去核对时区，他只会半个月后发现日历提醒全乱。`dby-card-inject.sh`
（直接 dd 镜像那条路）早就处理了这三项，只有首启这条路径从来没解析过。
补 `settz` / `setlocale` / `setfullname`：时区先试 `timedatectl`，dbus 没起来
就回落到软链 + `/etc/timezone`；语言要先把条目在 `/etc/locale.gen` 里放开
再 `locale-gen`；全名走 `chfn -f`，AccountsService 文件在的话一并改 `RealName`。

> 坑：`locale.gen` 里写的是 `zh_CN.UTF-8`，`locale -a` 打印的是 `zh_CN.utf8`。
> 拿后者去 sed 前者永远匹配不上，会走「追加一行」的兜底，然后 `locale-gen`
> 报无效条目——静默地什么都没生成。

**二、`dby-repair` 和 `dby-selfcheck` 都硬认 Plasma。**
纯净包是 GNOME，底包里没有 `plasmashell`，但 repair 每跑一次就往
`/etc/systemd/user/plasma-plasmashell.service.d/` 种一份 drop-in，它指向的
`matepad-wait-activity-manager` 根本不存在——等于每次开机留一个死单元目录；
selfcheck 则长期红字「缺 drop-in，去重跑 install.sh」。两处都改成按
`plasmashell` 二进制是否存在判桌面。

**三、`dby-repair` 的 layer 副本落后 `units/` 一版**：11-29 那条「停用自研
自动亮度、交给 gsd-power」从来没进过包，老镜像里 `matepad-autobright` 和
GNOME 抢同一个背光节点。已从 `units/` 同步。

**四、底包（第三方 `matepad-dby-w09`）的 dpkg 清单有 28 条指向已删文件。**
前几轮删掉 KDE 东西时只删了文件，没动清单，于是 `dpkg -V matepad-dby-w09`
报二十几条「缺文件」——比留着残渣更难看：做完整性检查的人会以为系统坏了。
这次连同 `/usr/share/plasma`（40K 电池 plasmoid）和 `/etc/xdg/kdeglobals`
一起清掉，再把清单里对不上的条目剔掉（`.list` 122 条、`.md5sums` 85→70）。
删的东西备份在 `dist/backup/kde-residue-2026-11-30.tar.zst`，要回滚直接拷回去。

> 坑：`.list` 每行是 `/etc/xxx`，`.md5sums` 每行是 `md5  etc/xxx`——**不带**
> 前导斜杠。第一版拼接时少补一个斜杠，`test -e` 全假，85 条校验记录被静默清空，
> 而 `dpkg -V` 从此不再校验这个包。现在拼错会直接判红不出包。

产物：deb `dby-261130o`、镜像 `w09-...-2026-11-30j.img`（141 919 inode）、
tar `v11`。设备自检 90 通过 / 0 失败 / 2 警告（剩两条是「还没有休眠/关机记录」）。

## [1.4.49] - 2026-11-30

### 纯净包去杂质：KDE 残留清干净，关锁屏第一次真正生效

用户把「纯净包」的定义说清楚了：**官方一样的系统，除了做好移植功能没有别的杂质。**
按这条把整张镜像逐项审了一遍，查出四类，其中两类是真 bug，不只是脏。

**一、`/etc/skel` 里躺着一整套 KDE Plasma 配置。** 这不是「放着不用」——`useradd -m`
每次建号都会原样继承：

| 文件 | 是什么 |
|:--|:--|
| `.config/kwinrc` | KDE 窗口管理器配置 |
| `.config/kscreenlockerrc` | KDE 锁屏 |
| `.config/powermanagementprofilesrc` | KDE 电源管理 |
| `.local/share/kscreen/control/outputs/b5350822…` | **别人机器的屏幕配置，文件名就是哈希** |
| `.config/dconf/user` | 9680 字节，含 `battery_dby_fg` 调参残留 |

纯净包是 GNOME + GDM，这些既没用、又让用户一进桌面就看出「这机器被人动过」。

**二、`postinst` 每次装 deb 都往 uid 1000 家目录写 `kscreenlockerrc`。**
那段是 KDE 时代的「关自动锁屏」（`Autolock=false`），而 **GNOME 根本不读这个文件**
—— 也就是说这个需求在 GNOME 底片上从来没有生效过，平板一锁屏就弹不出屏幕键盘、等于砖。
真 bug 藏在假实现里。改成 dconf 系统默认值 `/etc/dconf/db/local.d/00-matepad-nolock`
（`lock-enabled=false`）：新用户首登即继承，且不落在任何人的家目录里。只关锁屏不动
`idle-delay`，息屏照旧省电。

**三、底包继承的 KDE 死文件**：`matepad-apply-kwinrc`、`plasma-plasmashell` 的 drop-in。
加进 `DROP`，以后每次出包自动删。

**四、`dby-firstboot` 兜底分支不删占位账号。** 不走 App 写卡、直接 `dd` 镜像的那条路径，
首启后卡上会同时存在 `dby`（随机密码）和 `alice`（构建期密码、字典可猜）两个 sudo 账号；
更糟的是 `settle_user` 按「第一个 uid≥1000」选中的正是 alice，用户目录/语言/截图权限全落错家。
抽出 `drop_placeholder()` 两处共用，删不掉时退回锁定而不是静默失败。

镜像侧另清：`/etc/sddm.conf.d`（sddm 根本没装）、`/etc/xdg/kwinrc`、三个 KDE 时代脚本
（`kwin_wayland`/`plasmashell-guard`/`tray-relayout`）与它们的 unit、`/var/lib/matepad/provision-done`
（内含打包机临时路径与占位账号名）、`/var/lib/gdm3` 构建期会话残留、构建期日志；`alice` 口令先锁上。
`/etc/apparmor.d/plasmashell` 属于 apparmor 包本身，保留。

**产物**
- deb `dby-261130m`（`dby-firstboot` = `49561a53`，含 `drop_placeholder`）
- 镜像 `w09-ubuntu-gnome-clean-2026-11-30i.img`（`a075d9d575b600d4…`，`e2fsck` 干净，141 926 inode）
- tar `ubuntu-24.04-gnome-dby-clean-v10.tar.zst`

**附带记一条坑**：`mk-extra.sh` 的 `DROP` 是用 `for` 遍历的字符串，注释里写斜杠开头的
路径（比如提一句 `/usr/local/libexec`）会被当成文件名去 `rm`，遇到同名目录 `rm` 报错、
`set -e` 让整个打包脚本以 1 退出。注释只能写不带前导斜杠的词。

## [1.4.48] - 2026-11-30

### 换用户名就复发：自动登录指向已删除的占位账号

用户每次拿纯净包测试都用不同用户名（App 写卡时填），于是这条链路每次都走一遍：

1. 镜像底片里有个构建期占位账号 `alice`（`mk-cardimg --user` 给的）；
2. App 把新用户名写进 misc，首启 `dby-firstboot` 建好新账号；
3. 首启删掉占位账号（`userdel -r`，避免一台上两个 uid 1000 的账号）；
4. **但 `/etc/gdm3/custom.conf` 里的 `AutomaticLogin` 还指着 alice。**

第 4 步之后自动登录必然失败，落到登录界面让人手输密码 —— 用户会以为系统坏了。

#### 根因一：`fixautologin` 只认 sddm

```sh
for f in /etc/sddm.conf /etc/sddm.conf.d/*.conf; do
```

纯净包是 Ubuntu GNOME + GDM，这两个路径在设备上根本不存在。所以这个函数
从写完那天起在纯净包上就是空转 —— 它只在 Kubuntu 时代有用。

补 gdm3 分支，三种形状都要覆盖（都已在 `/tmp` 样例上验过）：

| 现状 | 动作 |
|---|---|
| 有 `AutomaticLogin=alice` | 替换成新用户名 |
| 有 `[daemon]` 但没这个键 | 在段内插入 `AutomaticLogin` + `AutomaticLoginEnable` |
| 连 `[daemon]` 段都没有 | 追加段头再插入 |

#### 根因二：`dby-user-fix` 跑在 firstboot 之前

`dby-user-fix.service` 写着 `Before=gdm.service`、`WantedBy=multi-user.target`，
每次开机都跑，看着没问题。问题在**它比 firstboot 早**：那时占位账号还在，
脚本按「第一个 uid≥1000 的普通用户」取到的正是 alice，判定 `cur == U`，
什么都不改；等 firstboot 把账号换成新的，它已经跑完了（`RemainAfterExit=yes`），
当天不会再跑。

后果不止自动登录：用户目录没中文化（八条 `XDG_*_DIR="$HOME/"`）、
AccountsService 没 `Language`、截图权限表落在已经不存在的家目录。

修法是在 firstboot 收尾补跑一次 `dby-user-fix`，**补跑点必须在删掉占位账号
之后**（两个分支各一处），否则它又会选中占位账号。

#### 产物

- deb `dby-261130k`（新增 `dby-tone`，`dby-firstboot` = `ceffcfcb`）
- 镜像 `w09-ubuntu-gnome-clean-2026-11-30h.img`（在 g 上补 k，`e2fsck` 干净，141 995 文件，sha256 `2f5bd46e9221f127…`）
- tar `ubuntu-24.04-gnome-dby-clean-v9.tar.zst`（从 h 的只读挂载树重打，142 002 条目，sha256 `6d0a267d4f4d484d…`）

**判据**：刷完换任何用户名，首启后应直接进桌面（不出现登录界面），
家目录八个中文目录齐全，`ls ~/.local/share/flatpak/db/screenshot` 存在。

## [1.4.47] - 2026-11-30

### 新增 `dby-tone`：测试音硬顶 5%，默认不发声

做麦克风串扰实验时直接 `pw-play` 满幅 1 kHz，设备就在用户手边，把他吓了一跳。
他给的规矩是「音量不要超过 5%」，于是把这条规矩做成脚本，而不是靠记性。

`dby-tone` 三重约束，任一条单独都足以防止再响大声：

1. **默认 dry-run** —— 不加 `-y` 只打印将播什么；
2. `-v` 无论传多少都夹到 `[1,5]`，超了先告警再压；
3. 波形做 20 ms 淡入淡出，避免起播爆音。

**5% 是绝对电平，不是流音量参数。** PipeWire 允许把 sink 拉到 100% 以上
（`wpctl set-volume` 能到 1.5/2.0），这时只压流音量，输出会跟着放大。
脚本读 `wpctl get-volume @DEFAULT_SINK@` 再折算一次，只往下压不往上抬；
sink 静音或读不到时退回原值，避免除零。实测 sink 30%/100% → 5%，
150% → 3%，200% → 2%，0 → 5%。

`mk-extra.sh` 的 `NEW` 名单同步加一行 —— layer 新文件必须先点名，
否则 `mk-extra` 只刷「两边都有」的路径，永远带不进去。

## [1.4.46] - 2026-11-30

### 后摄修复进纯净包：镜像 g / tar v8

1.4.45 只改了设备和仓库，镜像里那份相机还是「只翻竖直」的旧二进制 ——
干净刷卡出来的机器照样左右镜像。这一版把修复做进产物。

相机应用在 deb 里躺着**两份**，少刷任何一份都会得到分裂的机器：

- `/usr/local/bin/matepad-camera` 属底座 `matepad-dby-w09`，只能走
  `dby-w09-extra` 的 `overrides/` + postinst 覆盖表；
- `/usr/local/sbin/matepad-camera` 属 extra 自己，走 layer 刷新（§2）。

`mk-extra` 是在上一版 deb 上**增量叠**的，不显式刷新就永远带旧内容
（volkeys 踩过同一个坑）。两处都已指向 `dist/apps/matepad-camera` 这份
唯一真源，打出来两份 md5 都是 `33bf91a8`。

产物：
- `w09-ubuntu-gnome-clean-2026-11-30g.img`（在 f 上原地补 `261130j`，
  `e2fsck -f` 干净，141 994 文件）
- `ubuntu-24.04-gnome-dby-clean-v8.tar.zst`（从同一棵树重打）

## [1.4.45] - 2026-11-30

### 后摄预览左右镜像：翻一个轴不够，要翻两个

用户实测：后摄预览左右颠倒，上下是对的。

根子在几何模型。上一版假设「sensor 倒着贴，所以翻一次竖直就行」。
实际上 sensor 出来的原始帧相对真实世界是**转 180°**，纠正它必须横竖各翻一次；
只翻竖直，画面就成了「上下正、左右镜像」。

反过来推也一样：老代码显示 `vflip(S)`，用户看到的是 `hflip(W)`，于是
`S = rot180(W)` —— 再补一次 hflip 恰好得到 `W`。

竖直那一路仍旧按 `sensor_vflip_on()` 动态判断（硬件翻了软件就不翻），
水平这一路是确定要翻的；两种竖直分支下总量都正好是 180°。

离屏自检（`QT_QPA_PLATFORM=offscreen`，8 项全过）：四个 flag 组合各自把
图像原点送到哪个角，以及「拍照」那条路的线性部分与取景器一致。

顺手修掉切相机时的 `KeyError`：上一台相机的在途 request 带着旧 `FrameBuffer`
回来，`self.maps` 里已经没有它，11-30 05:37 崩过一次。

## [1.4.44] - 2026-11-30

### 截图不再申请权限：组合键第一次按也不会弹框了

上一版把「组合键截图」接到了 mtime 走 portal 的 `dby-screenshot`，结果是
**第一次按必弹** `Allow Applications to Take Screenshots?`，正文还是英文（那句
Ubuntu 24.04 的 zh_CN 语言包没翻）。上一版 CHANGELOG 里写的「`interactive=false`
调用不弹授权框」**是错的**，这版改正：`interactive=false` 照样弹，只是弹的时候
调用方一直挂着等，ssh 里看到的是 Response `code=2`（用户取消），很容易被误读成
「portal 坏了」。

根子在于**走 portal 就得过权限门**。所以改成走 mutter 私有的
`org.gnome.Mutter.ScreenCast`（portal 自己的底座）：`CreateSession` →
`RecordMonitor('DSI-1', {})` → `Start()`，画面挂成 pipewire 视频节点，
`pipewiresrc` 抓一帧。mutter 直接实现，**不经过任何权限对话**。

实测（把权限表删掉、permission store 回到 `NotFound` 的干净状态）：

```
$ dby-screenshot /tmp/t.png
/tmp/t.png          real 0.988s     ← 出图
$ ls ~/.local/share/flatpak/db/screenshot
没有那个文件或目录                    ← 权限表一个字没被写，证明确实没碰 portal
```

portal 保留为 `--portal` 强制 / 自动兜底。三个落地细节：

- **`RecordMonitor` 签名是 `(sa{sv})`**，第一个参数是连接器名不是 cursor_mode。
- 这版 mutter **取不到 `PipeWireNodeId` 属性**（`GetAll` 只有 `Parameters`），
  只能从 `pw-cli ls Node` 按 `node.name="gnome-shell"` + `Video` 找。
- live source 不会自己 EOS，必须给 `num-buffers` 并在文件出现后 terminate。

默认落点同时改成 `xdg-user-dir PICTURES`（原来写死 `~/Pictures`，中文环境下
那个目录根本不存在）。

### 仍然预置 portal 的权限表 —— 但那是给别的程序用的

组合键这条路已经不碰 portal 了，可是浏览器、截图工具之类还是会走 portal。
`dby-user-fix` 新增第 ⑤ 段：把 `/usr/local/lib/matepad/screenshot-perm.db`
（gvdb，`screenshot` 表 → app_id `''` → `['yes']`）铺到
`~/.local/share/flatpak/db/screenshot`。`xdg-permission-store` 在会话启动时读文件，
本服务排在 gdm 之前，写进去即生效，不重启任何东西。实测铺完重启 permission store，
`Lookup` 立刻返回 `({'': ['yes']}, 0x00)`。

### 顺手拆掉一个长期潜伏的死链源头

`/etc/skel/.config/gtk-3.0/bookmarks` 和 `/home/alice/.config/...` 里都躺着五条
`file:///home/__DBY_USER__/Documents`。写卡 app 会把 `__DBY_USER__` 换成真实
用户名，替换出来必然是英文 `Documents/Music/Pictures/Videos/Downloads` —— 而
XDG 用户目录早就是中文名，这整组在 Nautilus 侧栏里点不进去。这就是用户报的
「文件夹打不开」的同一类观感。

上一版是靠 `dby-user-fix` 每次开机清洗兜住，这版直接从底片里删掉这两份模板：
侧栏的「文档/音乐/图片」本来就来自 XDG 配置，不依赖 bookmarks 文件。

### 打包侧

- `mk-extra.sh` 的 NEW 清单补 `dby-screen-shot`、`screenshot-perm.db`（layer
  独有文件不点名就进不了包）。
- 纯净镜像升 **11-30f**：`b234980b`（e）→ 新 sha 见 `.sha256`。两次 `e2fsck -f`
  干净（141 994 文件，比 e 少的那 2 个正是上面删掉的死链模板）。
- tar 出 **v7**，从同一棵镜像树重打，1.53 GiB。

## [1.4.43] - 2026-11-30

### 「为什么有中文又有英文」：两种完全不同的问题，只有一种能修

用户截了张图问这句话。截屏本身先卡了半小时 —— 这块板子上三条常规路全堵
（`org.gnome.Shell.Screenshot` 对普通进程 AccessDenied、
`org.freedesktop.portal.Screenshot` 返回 code=2 还弹权限框、
`/dev/fb0` 是死图整屏恒为 `0x00010101`，因为 msmdrmfb 的 fbdev 模拟层根本
不跟 GBM/EGL 的直接渲染）。最后走 mutter 私有的
`org.gnome.Mutter.ScreenCast`：`Start()` 之后画面挂成一个 pipewire 视频节点，
`pipewiresrc` 抓一帧。工具落在 `pub/tools/dby-screen-shot.py`。

#### ① 侧栏那五个英文条目 —— 死链书签，能修

```
最近 / 收藏 / 主文件夹 / 视频 / 图片 / 文档 / 下载 / 音乐 / 回收站   ← 中文，XDG 用户目录
Documents / Music / Pictures / Videos / Downloads                    ← 英文，全是死链
```

`~/.config/gtk-3.0/bookmarks` 里躺着五条 `file:///home/hanhan/Documents`
这样的路径，而真实目录早就是中文名了。Nautilus 侧栏照列不误，点进去空空
如也 —— 和上一条 CHANGELOG 里「文件夹打不开」是**同一个用户感知、不同的
两个 bug**：那次坏的是 `user-dirs.dirs`（目录根本没建出来），这次目录是好的，
坏的是指向它们的书签。

`/etc/skel` 里那份也带着 `file:///home/hanhan/...` 的绝对路径 —— 写卡 app
把 `/home/alice` 全局替换成 `/home/hanhan` 的副作用，模板里本不该有绝对路径。
不清则每开一个新用户就继承一串死链。

修法进 `dby-user-fix`（第 ④ 段）：书签里若 basename 属于 XDG 英文默认名
（Desktop/Documents/Downloads/Music/Pictures/Public/Templates/Videos）
且该路径不存在，丢弃；指向真实路径的和用户自己加的书签不动。skel 模板
只要含 `^file:///home/` 就整份清空。

#### ② 弹窗正文的英文 —— 上游翻译缺失，修不了

截图里那个 `Allow Applications to Take Screenshots?` /
`An application wants to be able to take screenshots at any time.` 是
**portal 的权限对话框**，而最后一句「您可随时在隐私设置中修改该权限。」
却是中文 —— 同一个框里中英各占一半，这就排除了「locale 没设对」。

把 `/usr/share/locale-langpack/zh_CN/LC_MESSAGES/` 里 413 个 .mo 全搜了一遍，
这两条 msgid **一条都不存在**；`strings /usr/libexec/xdg-desktop-portal`
能搜到（说明字符串在 portal 主程序里）。也就是 Ubuntu 24.04 的 zh_CN 语言包
没有覆盖这两句，属于上游翻译缺口，改配置、装语言包都无效。

想强行修只能自己补 po 编 .mo 塞进 langpack 目录，`apt upgrade` 会覆盖回去 ——
不值得，记录在案。

#### ③ 顶栏那个 `en` 不是 bug

`gsettings get org.gnome.desktop.input-sources sources` 是
`[('xkb','us'), ('ibus','libpinyin')]` —— 中英两个输入源，当前在英文键盘上，
指示器就显示 `en`。`Super+Space` 切到拼音会变中文标记。想默认中文就把
libpinyin 调到第一位。

#### 顺带

`dby-screen-shot` 也装进了设备 `/usr/local/bin`，以后要截图不用再折腾。
`dby-screenshot`（电源+音量减组合键那个）仍走 portal，会弹权限框 —— 要么
让用户点一次「允许」，要么以后把它的实现换成 ScreenCast 这条路。

## [1.4.42] - 2026-11-30

### 刷完纯净镜像后的三个现场问题：幽灵按键复发、改名后用户目录坏、默认英文

用户刷 11-30c/v4 后逐条反馈。三件事各有独立的根因，但都有一条共性：
**它们都不报错** —— 只有把原始数据摆出来才看得见。

#### ① 幽灵按键复发：它卡在「第一根免检」这条缝里

`mt-raw` 里一次点击的完整流水：

```
34.108558 in  slot=1 kid=10            幽灵冒出（真手指 kid=9 还按着）
34.116565 in  slot=1 kid=-1            自己消失
34.133398 in  slot=0 kid=-1            真手指抬起 x=257 y=868
34.141556 in  slot=1 kid=11            幽灵换新 id 重生 x=256 y=883
34.141682 out slot=1 kid=10 maj=0 prs=34    ← 被放行
```

桥里前三道门（强帧、连续强帧、距离）都建立在 `session_hosted`（这一轮已经放过
手指）这个前提上；手一全抬，整段跳过 —— 幽灵正好落在这个缝隙里，被当成「新一次
点击的第一根」，虚拟键盘上就是抬手瞬间多点一个键。

修法：**第四道门「抬起回声」**，只对「自身很弱（maj≤12 且 prs≤80）+ 距最近一次
抬起 <24 px」生效，窗口沿用 `recent_released` 的 12 帧（≈100 ms）。真人不可能
抬起后 8 ms 又按下去，所以这条连第一根也挡；真实轻点即使头一帧面积为 0，下一帧
长起来就不弱了，照样放行（代价 1~2 帧）。参数 `--echo-gate`，0 = 关。

抓这组数据花了 15 分钟，关键是**别猜**：trace 的 `# multi` 行只记录「同时有两个
以上被放行的触点」，这种「先抬起再重生」的单触点情况根本不会出现在里面 ——
必须看 `mt-raw` 的 in/out 配对。

#### ② 换用户名之后：用户目录八条全是 `"$HOME/"`

写卡 app 的改名 = `usermod -l` + `mv /home/老名`，另外三处它不管：

| 位置 | 坏掉的样子 | 症状 |
|:--|:--|:--|
| `/etc/gdm3/custom.conf` | `AutomaticLogin=alice`，账号已叫 `hanhan` | 自动登录失效，退回登录界面 |
| `/etc/default/locale` | 只有一行注释，没有 `LANG` | 会话跑 `C.UTF-8`，桌面全英文 |
| `~/.config/user-dirs.dirs` | 八条都是 `XDG_xxx_DIR="$HOME/"` | 文件管理器里音乐/下载/图片点不进去 |

第三条的成因值得单独记：`xdg-user-dirs-update` 在 **C 语言环境**下拿不到译文，
就把目录名写成空字符串，八条全指向家目录本身；而它「保留已有值」的规则意味着
这个坏状态**不会自己好** —— 必须先删掉坏文件或 `--force` 重跑。

新增 `dby-user-fix`（oneshot，`Before=gdm.service`，几毫秒）：每次开机按「当前
真正的那个普通用户」摆正这三处。语言只在 `/etc/default/locale` 没有 `LANG` 时
补中文 —— 用户后来在设置里改成英文的话不会被动。

自检加三条**语义**判据（不看 md5）：自动登录名 == 当前普通用户、
`/etc/default/locale` 有没有 `LANG`、会话用户的 `user-dirs` 是否指向真实目录。

#### ③ 纯净镜像默认没中文环境

镜像里 `locale.gen` 是空的、`locale-archive` 只有 `zh_CN.utf8` / `zh_SG.utf8`
（连 `en_US.UTF-8` 都没生成），`/etc/default/locale` 没 `LANG` → 会话 =
`C.UTF-8`。现在：镜像写死 `LANG=zh_CN.UTF-8` + `LANGUAGE=zh_CN:zh`，
`locale.gen` 补 `zh_CN.UTF-8` / `en_US.UTF-8` 并跑 `locale-gen`。

另外 `/etc/default/locale` 在底片里是**指向 `../locale.conf` 的软链**（11-27 就有）。
所以写它等于写 `/etc/locale.conf` —— 这反而是好事：systemd 正是从 `locale.conf`
给所有服务和用户管理器设 `LANG`（原来 `systemctl --user show-environment` 是
`LANG=C.UTF-8`，现在 `zh_CN.UTF-8`）。

### 产物

| 文件 | 说明 |
|:--|:--|
| `w09-ubuntu-gnome-clean-2026-11-30e.img` | 6.0 GB，`b234980b4043…`，`verify-image` 36 OK/0 FAIL/2 WARN，功能基线 0 WARN，`e2fsck` 干净 |
| `ubuntu-24.04-gnome-dby-clean-v6.tar.zst` | 1.53 GiB，142 001 条目，`699fd8339f46…` |
| `dby-w09-extra_...-dby-261130h_arm64.deb` | 6.1 MB，设备已装（`dpkg -V` 只剩 matepad-cctd.service 历史模板差异） |

镜像里 `dby-w09-extra` 的 dpkg 记录已对齐（chroot 里装的 h 版），刷完不再有
「包内文件与 deb 记录不一致」的 WARN。

### 待验

- 「抬起回声」门只有实测能确认：连打两遍 26 字母，看 `mt-raw` 里
  `out` 的弱触点（maj≤12）是否归零。
- 中文桌面要重新登录/重启才生效（已有会话是 `C.UTF-8`）。

## [1.4.41] - 2026-11-30

### 关机卡在代码界面 87 秒：umtprd 收 SIGTERM 后必然挂死

用户点重启后屏幕停在文本控制台很久。`journalctl -b -1` 的时间线上
`02:56:07 → 02:57:34` 完全空白，紧跟着一行
`dby-mtp.service: State 'final-sigterm' timed out. Killing.` 加 SIGKILL umtprd(836)。
对照 11-29 晚三次关机（`Deactivating swap` → `Shutting down` 只隔 0.1 s），
这是当天新出现、且**唯一**的卡点 —— 87 秒全耗在等 systemd 默认的 90 s 超时。

根因：umtprd 主线程阻塞在 ep0 的 `select()`（`wchan=do_select`）。SIGTERM 确实被捕获
（`SigCgt` 含 bit14），但处理器只置一个标志位 —— 没有 USB 事件来唤醒那个 select，
进程永远不返回。旧 `--stop` 发一次 TERM + `sleep 0.3` 就往下走，进程一直活着，
systemd 在 ExecStop 之后等 cgroup 清空，只能等满 90 s 再 SIGKILL。
（附带：停机那步 `umount /dev/ffs-mtp` 本来就必然失败 —— umtprd 还开着 ep0~ep3，
错误被 `|| log` 吃掉了。）

- `dby-mtp --stop`：TERM → 轮询 2 s → SIGKILL → 等它消失 → umount（`-l` 兜底）；
  顺手删掉 `$c` 从未赋值的死代码
- `dby-mtp.service`：`TimeoutStopSec=10` + `KillMode=control-group` 作系统级兜底
- `dby-selfcheck`：加语义判据（`TimeoutStopUSec` 必须 = 10s），**不看 md5** ——
  任何把旧 unit 回灌回来的路径都会在自检里露头

设备实测 `systemctl stop dby-mtp` **2.78 s**（原 87 s）；重起后 UDC 重新 bound、
`config: configured`、umtprd running。自检 91 通过 / 0 失败 / 1 警告。
用户随后自己关/开了一次，反馈「现在好了」。

### 产物刷新（2026-11-30c）

| 文件 | 大小 | sha256 前 12 |
|:--|--:|:--|
| `out/w09-ubuntu-gnome-clean-2026-11-30c.img` | 6.0 GB | `eb0610ff8c43` |
| `out/ubuntu-24.04-gnome-dby-clean-v4.tar.zst` | 1.57 GiB / 141 153 条目 | `a27c3d4bfc97` |
| `snapshots/2026-11-30-ubuntu-full-c/rootfs.tar.zst` | 2.16 GiB / 182 547 条目 | `81ece6f226a9` |

镜像**不是重洗树**，是在 b 版上原地补三个文件（dby-mtp / unit / 自检），
`e2fsck -fn` 干净、`verify-image --user alice` 36 OK / 0 FAIL / 2 WARN
（confext/sysext 的非常规 ExecStart，与上次相同）。

v4 tar 直接从改好的镜像树重新 `tar | zstd -12`，口径与 `mk-clean-rootfs.sh` 的
`TAR_OPTS` 一致（`--numeric-owner --one-file-system --xattrs --acls`），
所以 tar 与镜像逐字节对应；包内三个关键文件 md5 已抽查，与设备一致。
条目数与 v3 相同（141 153）—— 换的是内容不是结构。

`dby-w09-extra` 重打到 `dby-261130d`，设备 `dpkg -V` 只剩
`matepad-cctd.service`（历史模板差异，运行时被改写，非本次引入）。
被替代的 `v3.tar.zst` 已删；`2026-11-30b.img` 在打补丁时直接改名为 c。

### 新坑：捕获了信号 ≠ 会退出

判断一个守护能不能被优雅停止，看 `wchan`：阻塞在 `select`/`epoll_wait`/`read`
且**没有 timeout** 的，信号处理器只能置标志，没人叫醒它。这类服务的
`TimeoutStopSec` 必须显式收紧。

默认的 90 s 是**沉默**的：日志里只有 `State 'final-sigterm' timed out` 一行，
而且它出现在等待**结束之后** —— 查「关机慢」的正确姿势是先量出时间线上的空白段，
再看空白后面紧跟哪条超时，不是去翻 shutdown 的最后几行。

## [1.4.40] - 2026-11-30

### 全量包重做：上一份把「正在写的自己」打进了归档

`snapshots/2026-11-30-ubuntu-full/rootfs.tar.zst` **2.05 GiB**
（`73e57e78…`，179 938 条目，解压 6.41 GB）。旧的那份 3.68 GiB 比它大 1.6 GB，
原因不是系统变瘦 —— 归档里真有 `./root/snap/rootfs.tar.zst` 这一条：输出目录没排除，
tar 边写边读自己。压缩流不可再压，白胖 1.7 GB。
`mk-snap.sh` 现在排除 `./root/snap*` 与 `./swapfile`（3.8 GB 稀疏文件）。

**打包会把 WiFi 打掉线**：根在 microSD（`mmcblk0p1`），WiFi 走同一条 SDIO 总线，
读全盘把 ssh 挤到 `Timeout, server not responding`，170 秒后才恢复。
tar 进程状态 `D` 但没死（输出重定向到文件，不吃 SIGHUP）。脚本加
`ionice -c2 -n7` + `nice -n19` 让步。

拉回来时 `/root` 是 700，`rsync` 报 `change_dir ... Permission denied`，
用 `--rsync-path="sudo -n rsync"`，不要 `chmod 755 /root`。

### 纯净包交付（未瘦身）

| 产物 | 大小 | sha256 前 12 |
|:--|--:|:--|
| `out/w09-ubuntu-gnome-clean-2026-11-30.img` | 6.0 GB（实占 4.5） | `55f9d5c2e5df` |
| `out/ubuntu-24.04-gnome-dby-clean-v2.tar.zst` | 1.56 GB / 140 587 条目 | `a07650e4a329` |

压缩后 1.56 GB 已在 2 GB 以内，瘦身不做。`slim-rootfs.sh` 记账下来能再砍
约 1.2 GB 解压（静态库 484 MB、Noto Serif CJK 175 MB、文档正文 46 MB、
多语言翻译 66 MB、多余图标主题 48 MB…），需要时一条命令。

**镜像 sha256 变了**：可写挂载哪怕一个字节不写，卸载时 ext4 也回写超级块
（挂载时间 / mount count），`53517978…` → `55f9d5c2…`。内容没差别
（`e2fsck -fn` 仍是 140 580 文件 / 0.1% 不连续）。以后只做 `-o ro` 挂载。

### 清掉的旧产物

`out/` 删 `kubuntu-24.04-dby-w09-slim.tar.zst`（11-27 的 kubuntu 路线）、
`ubuntu-24.04-gnome-dby-clean-v1.tar.zst`、`w09-ubuntu-gnome.img`（11-28 底片）；
`snapshots/` 删 `2026-11-29-ubuntu-full/`，设备上删 `/root/snap/rootfs.tar.zst`。
11-29 的 img 保留作回退。

### 检查挂载树里的符号链接别用 test -f

镜像里 `multi-user.target.wants/dby-firstboot.service -> /etc/systemd/system/...`
是绝对路径，在挂载树里 `test -f` 会解析到**宿主**的 `/etc` → 假报「首启四件套全缺」。
要看 `readlink` 或 `test -L`。

## [1.4.39] - 2026-11-30

### 幽灵触点第三轮：坏点会成簇，任何「看邻域」的判据都会被互相作证绕开

静置时 `touch_n` 恒为 3、坐标死钉在 (946,435)、`hist_finger` 每秒 +416 —— 症状和
0125 一模一样，但 `nvt_weak_isolated()` 认不出来：坏点是**一列三个**节点
（`r=6..8, c=20`，delta 675/656/661），彼此互为 3×3 邻居，每个都被对方「作证」成
非孤立，`weak_run` 永远攒不满 120 帧，基线永久冻结、每帧吐一个假触点占死 primary slot。

- **0126**：孤立判据要求邻域**至少 3 个**像样节点（坏点簇每个最多 2 个同族邻居，
  真实触点中心 4~8）；扫描否决放宽到 `area<=4` 并改看连通域外环 `nvt_blob_ring_max()`。
- **0127**：外环的成员关系必须用 `visited` 位图。0126 初版拿 `delta > grow` 判成员，
  双重失效 —— 生长门限 200 已经把带肩吃进连通域（自我实现），`grow_radius=2` 截断后
  更高 delta 的邻居没被标记却被跳过，于是 `ring` 恒小于 `need`，**面积 ≤4 的真实轻触
  被误丢**（「轻轻点没有反应」）。改 `test_bit()` 后静置 6 分钟全 0。
- 推论：坏点被冻结 = 那片基线被抬高约 660，手指按上去信号被白扣 ——
  **局部「按了没反应」也是这个 bug**，不只是假触点。

残余未治：偶发 AFE 瞬态 burst（面积 8~32、压力 60~70、每 0.56~0.72 s 一批，
沿屏幕上部一条带漂移）。

### 「笔触激活就完全点不了手触」：两个独立缺陷

- 笔桥的 `pen.touch` 原本是**无条件**压制手触，`--no-hover-suppress` 只关了 hover
  那一条。改成与 hover 同规：只有近 3 s 内真的动过笔才压（`tip_ok`）。
- 合成器会**跟丢 uinput 触摸屏**：桥每次重启都是新 inode，mutter 继续握着已销毁的
  设备，于是界面零反应而面板、驱动、bridge、libinput 逐层全正常。新增
  `matepad-pen-rescan`（按设备名找节点、比对 inode、必要时重放 `udevadm trigger`），
  挂进 `matepad-pen.service` 的 `ExecStartPost`。
- 判据（可远程做）：`gnome-shell` 打开的该节点 fd 用 `stat -L` 得到的 inode，
  必须等于 `stat -c %i /dev/input/eventN`。

### 自检：两条「坏了也不报错」的覆盖

- 笔桥的 udev 重放钩子是否还在（`systemctl show matepad-pen -p ExecStartPost`）——
  钩子被旧 unit 盖回去时，「重启过笔桥之后整屏没反应」不会有任何日志。
- 截屏工具链：`dby-screenshot` 在位 × `python3 -c 'import gi'` × volkeys 二进制里
  有 `dby-screenshot`，三者缺一，电源+音量减按下去就是毫无反应。
- 设备实测 **86 通过 / 0 失败 / 2 警告**（两条都是「deb 比设备旧」，属正常）。

### 纯净包刷新（不重洗，按现役版本换件）

`out/w09-ubuntu-gnome-clean-2026-11-30.img`（6.0 GB，sha256 `53517978cf66…`）
+ `out/ubuntu-24.04-gnome-dby-clean-v2.tar.zst`（1.56 GB，`a07650e4a329…`）。
换了 13 个文件：`novatek-n9z.ko` → 0127、`libgtk-4` → `129a6581`（钳制 + 单击补发
`select-item`）、笔桥 `153afb04`、`matepad-pen.service`、`matepad-pen-rescan`、
`dby-screenshot`、`matepad-volkeys` 及其 service、`dby-selfcheck`、`dby-touch-era`、
`powerkey.conf`，首启四件套里的 `dby-firstboot`/`dby-hostkeys.service` 对齐 `pkg/boot/`。
验收：`verify-image.sh` 36 OK / 0 FAIL；`check-clean-rootfs` 0 FAIL；
`e2fsck -fn` 干净。**未真机刷卡验过。**
`mk-extra.sh` 的 `NEW` 清单补上 `matepad-pen-rescan` 与 `dby-screenshot`
（layer 新加的文件不在 `NEW` 里点名，重打 deb 永远不会进包）。

## [1.4.38] - 2026-11-29

### 手触「不跟手」的根因：触点整帧闪断（不是判据误杀）

补上观测之后拿到 35.6 秒 / 792 帧真实手触记录，结论和原先的猜测都不一样：

- **66 次「整帧 0 触点」**，其中 20 次在 300 ms 内又回来（p50 9 ms，max 283 ms）——
  手指还按在屏上，宿主却收到「抬起 + 重新按下」，一次滑动被切成好几段。
- 与内核「孤立节点丢弃」在时间上重合的只有 **2 / 66**，判掌计数器全 0 ——
  **不是哪条判据丢的**。
- 真因是信号本身：指腹峰值只有 800~1450（压力 p10=50 / p50=66 / p90=87），
  而 `threshold=600` 只低 25%，滑动时接触面积一变就整帧没有过门限的节点。

修法 `touch_hold_frames=2`（≈17 ms）：整帧 0 触点时沿用上一帧位置，
连续 3 帧才真释放；**主动丢弃（判掌、触点过多）走 `rejected` 分支不享受保持**，
否则掌压上去会被「保持」回来。

顺带核实：`threshold` 从 600 降到 500 试过一轮，它不是第一手段（余量只从
25% 到 39%，且 noise_area 的 1.25× 门限跟着降会开始吃单节点真触点），已回 600。

## [1.4.37] - 2026-11-29

### 手触变差调查：把「哪条判据在丢触点」变成可测量的量

用户报「现在的手触体感很不好」。这一轮没有直接改判掌行为，先把观测补齐，
因为**笔的 trace 在笔没连时一个字都不写**，而抱怨手触时往往正是没在用笔。

- 驱动新增只读计数器：`drop_palm_area` / `drop_palm_edge` / `drop_palm_shape` /
  `drop_multi` / `lock_frames` / `max_blob_area` + 面积直方图 `hist_finger…hist_big`，
  写 0 清零；`palm_lock_ms` 把「判掌后整块面板停摆 300 ms」做成可关参数。
- 笔桥新增 `--touch-trace`（服务默认 `/dev/shm/touch-trace`）：每帧触点数量/面积/
  压力/落点，每秒追加一行驱动计数器增量。判读工具 `tools/touch-stat.py`。
- **查出自己留的雷**：`contact_diag=2`（为校准形状门限开的）一直没关，触摸时以
  7.7 行/秒往内核日志刷 `dev_info`；而启动参数是 `console=tty0 … ignore_loglevel`、
  fbcon 绑着，每条都真的画到 framebuffer 并触发 DRM damage —— 正好压在触摸最密集
  的时刻。已归零。
- **形状判掌在真机上是 0 命中的死代码**：实测指腹面积只有 1~7 节点（当初按 12 节点
  推算），`palm_shape_min=12` 永远进不去。要不要留这段，取决于下一轮按直方图重标。
- 已核：`noise_area=1` 丢弃的 299 个尖峰峰值全在 601~747（门限 750），是真噪声；
  一次正常的轻点实测 13 帧 / 108 ms / 面积 2→7→2 / 压力 79~94，链路本身干净。

## [1.4.36] - 2026-11-29

### 进包：补丁版 gnome-control-center 走 overrides 通道，MatePad 设置删除

用户确认「可以用，进包吧」，并要求把 `matepad-settings` 删掉、仓库同步。

**第一次尝试直接踩了 dpkg 的红线**：把二进制放进 deb 的 `usr/bin/` 会被判
`trying to overwrite ... which is also in package gnome-control-center`，装都装不进去。
底座早就留了正规通道 —— `/usr/share/dby-w09-extra/overrides/` + postinst 的
`apply_overrides()`，而且它挂在 dpkg 触发器上。于是：

- 源文件放 `dist/matepad-panel/gnome-control-center`（编好产物，md5 `fab0fa2e`）；
- `mk-extra.sh` 的 `OVR_EXTRA` 加一行 `目标:源:权限`，自动进 overrides/ 并登记 postinst 表；
- 再往 `DEBIAN/triggers` 加 `interest-noawait /usr/bin/gnome-control-center` —— apt
  升级 g-c-c 之后触发器会把我们这份盖回去（hold 是第一道，这是第二道）。

### 删：matepad-settings 整个退役（F720 → deprecated）

- `layer/` 里的 `matepad-settings.py` 与 `.desktop` 删除，设备上同步删；
- `dby-selfcheck` 里两处查它的逻辑改掉：自动亮度那段整块作废（已经归 gsd-power），
  「平板设置」段改成查**补丁二进制在不在**（`grep -aq 电池保养`）和 **apt hold 在不在**；
- `dby-pen-pair.desktop` 的注释也改了（它原来写着「入口统一在 MatePad 设置里」）。

### 挖出两处真问题（都不是这次改出来的，是上一轮没收尾）

1. **那把 dconf 锁一直躺在包里**：`etc/dconf/db/local.d/locks/00-matepad-ambient`
   只从设备上删了，layer 和 mk-extra 的 NEW 名单里都还在。于是**每一张新卡都会把
   `ambient-enabled` 重新锁成 false**，用户在「设置 ▸ 电源 ▸ 自动屏幕亮度」点开关毫无
   反应 —— 跟当时「清掉锁、实测可用」的结论正好相反。已删文件、删 NEW 路径，并把它
   加进 **DROP**（它在上一版 deb 里，不加 DROP 会顺着底包一代代传下去）。现在包里只留
   `00-matepad-ambient` 一份默认值：`ambient-enabled=true`、`idle-dim=false`。
   设备上核对：`dconf dump /` 只剩这两个键、无锁；alice 的 `ambient-enabled` 已置 true。
2. **自检被自己打断**：`matepad-autobright` 段里 `$en` 只在 busctl 分支赋值，服务停用后
   `set -u` 直接 `en: parameter not set`（exit 2），后半段全不跑，`[ OK ]` 只剩 35 条。
   改成查 `gsd-power` 进程 + 锁文件是否存在。现在 80 OK / 0 FAIL / 3 WARN（笔 HOG、
   暗光色温 0、还没休眠过），三条都是环境态。

### 包与设备

`dby-w09-extra` 打到 `7.2.10-dby-w09-64`：`dpkg -i` 干净安装、`覆盖底座文件 19 个`、
无冲突报错；`/usr/bin/gnome-control-center` = `fab0fa2e`；锁文件目录已随包消失。
闸门：105 项 0 警告。

## [1.4.35] - 2026-11-29

### 纠错：这支笔身上没有按键 —— 撤掉蓝牙页的「配对新笔」按钮

用户一句「笔身没有按键，你好好回顾一下我们的仓库」戳穿了一条从 11-28 起就在
仓库里生根的错误文案：`dby-pen-pair` 开头写着「按住笔身键 3 秒唤醒」，这句话
一路抄进了 `pen-pair-ui.py` 的提示、`matepad-settings` 的两行副标题，以及我上一
轮加在 GNOME 蓝牙页的那个配对按钮弹窗。

- 事实核对：M-Pencil（DBY-W09 配的这支）**没有任何实体按键**。唤醒靠从磁吸上
  取下这个动作（笔内加速度计）；笔身平面那侧的「双击」是切换工具的笔势 —— 鸿蒙
  `hwPartStylusGestureOpt.jar` 里叫 `DoubleKnock`，报成 `BTN_STYLUS`，只在笔已经
  工作时才发，叫不醒一支睡着的笔。取证时设备上笔正连着（`bluetoothctl info` 为
  Paired/Connected yes），全程没有任何按键参与。
- 五处文案全改（dby-pen-pair 注释与两处日志、pen-pair-ui 三处、matepad-settings
  两行、面板弹窗），统一成「从磁吸上取下来，搁在屏边一两厘米」。

### 撤：蓝牙页那个按钮，本来就不该存在

用户的第二问更狠：「不是吸附磁吸以后自动连接吗，干嘛还搞这个配对按钮选项」。
翻代码确认日常路径全在守护进程 `matepad-pen-pair` 里：发现笔 → 未绑定就 `Pair()`
→ `Trusted` → `Connect`；断开回扫；陈旧 LTK 连 3 次「连上但 GATT 枚举失败」就
`RemoveDevice()` 重配。

但那个按钮当时确实还干着两件守护进程**没做**的收尾，所以先补再撤：

- `force_le_only()`：把新 bond 的 `SupportedTechnologies` 改写成 `LE;`。不改的话
  BlueZ 会把笔记成 `BR/EDR;LE;`，下一次 Connect 去走经典链路，直接
  `br-connection-not-supported`。
- 回写 `/etc/matepad/pen-mac`。

这两步原来只在手动工具里，于是**自愈路径重配出来的 bond 是半残的** ——「手动配过
的笔好使、自愈过的笔不好使」，退避 5 分钟后又是一轮。现在守护进程在 `paired()`
里统一做，按钮随之撤掉，`panels/bluetooth/` 还原成上游原样，`patch-bluetooth.py`
删除。

### 修：备份被自己覆盖 —— 回滚脚本其实一直在换到另一个改过的版本

`deploy.sh` 早期只判「备份文件存在不存在」，于是 11-28 17:13 那次把当时装着的
（已经改过的）二进制存成了 `/root/gnome-control-center.stock`。`rollback.sh`
照它恢复，等于「从一个改过的版本换到另一个改过的版本」，看起来成功其实没有。

从官方包重取原版并验证能跑（`46.7`，md5 `00154d42…`）；两个脚本现在都先比对
这个 md5，不符直接拒跑；原版 deb 留在 `/root/`，路径写进提示。

### 记：F721 = 电源面板里的充电上限

新增登记项，并写清三条坑：`-Dc_args` 的引号会被 meson 吃掉（`SSHD_SERVICE`
得写进顶层 meson.build）；面板头文件要用 `<shell/cc-panel.h>`；**这个二进制还
没进包**（layer 和 mk-extra 的 NEW 名单里都没有），换底片后会凭空消失。

闸门：105 项 0 警告，`make preflight` 通过。设备上 `power` / `bluetooth` 各跑
5 s 无 stderr，笔重启守护后仍 Connected。

## [1.4.34] - 2026-11-29

### 收：形状判掌进补丁集 0041 —— 并修好「补丁集能重建」这条链

用户实测「体感上来了」，问是否已同步到本地仓库。核对归位时发现重建链断了：

- 0041 是在 `ice-exp` 分支的 `6bd49da`（ICE CRYPTOCFG 实验，给 `ice.c` 加了 50 行，
  negative result）**之上**提交的，而补丁集 0040 对应的是 `26dec8a`，不含那次实验。
  于是「pristine + 全部补丁 == 2acce5d」**不成立** —— 差那 50 行实验代码。
- 文档统一写「38 个补丁 == 26dec8a」，加了 0041 之后没更新。

改法：把形状判掌单独重放到 `26dec8a` 之上，得到纯净提交 `5136c7e`（tag
`touch-palmshape`），不带 ICE 实验。`verify-repro.sh` 的默认 REF 由 `26dec8a`
改为 `5136c7e`。

实测（默认参数直接跑）：39 个补丁、失败 0、tree `f2f66b9e…` == `5136c7e` 的 tree。
F717 的 paths / mechanism / verify / usage 同步为 0001-0041（39 个），下一个可用编号 0042。

`2acce5d` 仍留在 `ice-exp` 上（那是 ICE 实验链，不要拿来当重建基准）。

## [1.4.33] - 2026-11-29

### 补：改内核 —— 驱动自己算连通域长轴与轴比，判掌不再只看面积

用户：「补，改内核」。

上一版把判掌交回驱动后，剩下的缺口是**驱动只有面积**：`major` 被写成
`min(area*8, 255)`，等于面积，没有鸿蒙 `StylusAFT` 用的 `maxAxisMajor`
与 `ellipseRate`。掌侧压在屏上被固件截断后只剩 12~23 节点的长条，与重按
的手指（实测 7~9，重按可到 12）在面积上重叠，纯面积判据要么漏掌、要么
把重按的手指一起丢掉。

改法（`linux-7.2.10/drivers/input/touchscreen/novatek-n9z-afe.c`，commit
`2acce5d`，补丁集 `0041`）：`nvt_scan_contacts` 的 BFS 里顺带累加二阶矩，
连通域的协方差矩阵特征值直接给出形状 ——

```
λ1 ≥ λ2
长轴 = 4·√λ1    （1/16 节点；均匀填充的椭圆有 λ = r²/4）
轴比 = √(λ1/λ2)×16    （16 即圆形）
```

新增四个可运行时改写的参数：

| 参数 | 默认 | 含义 |
|---|---|---|
| `palm_major` | 80 | 长轴 ≥ 5 节点（≈250 px）判掌 |
| `palm_ratio` | 64 | 轴比 ≥ 4.0 判掌 |
| `palm_shape_min` | 12 | 面积不到此值不启用形状判据 |
| `contact_diag` | 0 | 0 关 / 1 只记被弃 / 2 兼记放行，用于校准 |

离线核对（32×50 节点、50 px 间距）：手指 3×4（面积 12）长轴 68 < 80，
放行；掌侧 2×6（面积同为 12）长轴 108，拦下；3×4 重按的轴比只有 1.25，
离 4.0 很远。

两个刻意的保守选择：

- `palm_shape_min=12` —— 指腹实测上限 9 节点，面积不到 12 的一律放行，
  防单节点噪声和双指靠拢连成的窄条被误杀（误杀的体感是「点了完全没反应」）
- 短轴退化为 0（单行/单列）时轴比记 **0 而不是满值**，否则任何面积过线的
  窄触点都会被 ratio 门限打死

`ABS_MT_TOUCH_MAJOR` 仍报 `min(area*8, 255)`，没动 —— 改它会连带改变
libinput 的 palm size 判定，变量要一个一个来。

部署：`novatek_n9z.ko` md5 `d877058f`，参数写进
`/etc/modprobe.d/novatek-n9z.conf`；`rmmod` + `modprobe` 热重载，
AFE 4 次轮询后 ready，触摸与笔的 input 设备都回来了，笔桥重启后
`NRestarts=0`。回退：`.ko.bak-pre-palmshape`（`d694109d`），或把三个
门限参数写 0（等于回到纯面积判定，不用换模块）。

## [1.4.32] - 2026-11-29

### 修：手触还是不舒服 —— 笔桥那层「全压」把驱动已经过滤好的手指又掐了

用户：「鸿蒙侧怎么协调手触和笔触的，现在还是很不舒服」。

去 `/mnt/hmv` 挖鸿蒙的实现（它在设备上是挂着的 erofs，不需要任何提取）：

- 协调逻辑全在 `libtsa_v1.so` 的 `TSA_StylusAftProcess`（StylusAFT），
  由 `thp_project_id_match_rules.xml` 的 `bit 0 EFEATURE_AFT`（防误触）控制
- 它**逐触点**算 `area` / `maxAxisMajor` / `ellipseRate` / `PalmLevel` / `age`，
  按 9 个 Judge 分级抑制（EarlyPalm / Palm / EdgePalm1~3 / CurrentDomain1~3 grip /
  FanArea / PostDomain）+ `3debounce` 三帧去抖；`Age out of range` 还会
  `Unsuppressed`（按久了反而放行）
- **手指始终保留**，只有被判成手掌的那个触点被压掉

我们这边是两层且上层一刀切：驱动 `palm_area=24` / `palm_edge_area=20` 已经在
逐触点丢掌，笔桥 `TouchFilter` 又用 `pen.pen → _release_all()` 把所有手指全掐。
参数怎么调都不会好。

改：服务加 `--no-hover-suppress` —— 笔悬停不再压制，**只在 `pen.touch`（笔尖接触）
时压制 + holdoff**，判掌完全交给驱动。

同时 trace 扩到 14 列（加 `touch_n` / `touch_max`）：驱动这一帧放进来几个触点、
最大面积多少，用来验证「掌漏没漏」。

md5 `54a2ffa9`，回退 `/usr/local/lib/matepad/.bak-pre-nohoversup` 与
`/root/matepad-pen.service.bak-nohoversup`。

## [1.4.31] - 2026-11-29

### 修：手触体感崩了 —— 悬停压制没有时间上限，笔搁着就把手指全压死

用户：「怎么手触体感差了那么多」。设备实测：`/dev/shm/pen-state` 里
`pen=1 touch=0 tip=0 amp0=205 amp1=218 quiet=36337` —— 坐标已经 36 秒没动，
`pen` 还是 True。

机制：`TouchFilter.end_frame()` 的压制条件是 `pen.pen or pen.touch or holdoff`，
**只要 `pen` 为 True 就压制整块触摸屏**。而 v1.4.8 的看门狗清 `pen` 需要
`amp0 < 140`；笔搁在屏上/屏边时 amp0 实测在 188~418（悬停平台 ≈196），
永远过不了这条，于是手指被永久压死，只有笔能用。

改动只有一处 —— **悬停压制加 3 秒时间上限**（`--hover-suppress-ms`）：

- 笔在 3 s 内动过 → 照旧压制（防落笔第一下走触摸链路粗坐标）
- 笔静止超过 3 s → 不再拦手指，手触立刻恢复
- 笔尖接触（`pen.touch`）→ **无条件压制**，书写完全不受影响
- 笔一有位移（`last_move_t` 更新）→ 压制立刻回来

不动 `pen` 生命周期、不动坐标映射、不动看门狗 —— 只改「拦不拦手指」。
真实 trace（37.9 s / 3055 帧）离线核对：其中 6.2 s 会从「压制」变成「放行」。

同时把 trace 从 10 列扩到 **12 列**（末尾 `pen` / `hand_sup`）：上一次整份回退
把 `pen-state` 一起丢了，导致取证时读到一份 15:58 的旧快照 —— `pen` 是不是
卡在 True 全靠猜。现在每帧都能看到「笔工具在不在」「手指有没有被拦」。
`pen-replay.py` 只取前 10 列，向后兼容。

回退点：设备 `.bak-pre-hoversup`（md5 `9729a12c`），`--hover-suppress-ms 0` 即回到旧行为。

## [1.4.30] - 2026-11-29

### 重构：设置项交还 GNOME —— 自动亮度改用 gsd-power，不再另开应用

用户：「ubuntu 里面有一个自动亮度了，但是不生效，而你另开了 matepadsettings
里面也有一个自动亮度，这不应该，尽可能把所有设置都融合进 ubuntu 系统设置」。

根因：GNOME 电源面板的 `als_row`（Automatic Screen Brightness）写的是
`org.gnome.settings-daemon.plugins.power ambient-enabled`，而我们在
`/etc/dconf/db/local.d/` 里把它锁成 false、又把自研 `matepad-autobright`
设成 enabled —— 系统那个开关点不动，只有自己的按钮有用。

实测 gsd-power 本来就能用：清锁 + `ambient-enabled=true` + 停自研服务后，
它自己读 SensorProxy（78→87 lux）把背光从 634 推到 739/1023。

- F405 自动亮度 → deprecated，replaced_by GNOME 电源面板
- F720 只剩两项 GNOME 真没有的：配对新笔、充电上限
- loa-tabletd 的 replaced_by 改为 GNOME 原生（全是 kscreen-doctor/qdbus 死代码）
- dby-setup 不再 enable autobright；dby-repair 主动 disable 老镜像里的它

## [1.4.29] - 2026-11-28

### 回退：整个笔桥退回 `v1.4.8`（用户要求「完全回退」）

用户：「完全回退回去吧，现在体感太差了」。

不再解释、不再加补丁，直接换文件：

- 设备 `/usr/local/lib/matepad/matepad-pen.py` ← `.bak-precorner`
  （即 `v1.4.8-pen-stable`，md5 `9729a12c756e192597cfc35e3334d5b3`，
  pyflakes / py_compile 均干净）
- 本地源码树 `~/src/k72/dist/pkg/layer/.../matepad-pen.py` 同步为同一份，
  确认已无 `_corner_dead` / `jump_repeat` / `_amp_gone_now` / `_amp_left`
  等后期补丁
- 坐标回退 drop-in 上一版已删，无残留
- 服务 `NRestarts=0`，journal 无 Traceback

### 回退掉的（这些能力随之消失）

| 版本 | 能力 | 回退后 |
|---|---|---|
| 1.4.10 | 角落死区放大（右上/右下可达率 8%→92%） | **失去**，角落又点不到 |
| 1.4.11 | 幽灵按压 amp 前提 | **失去** |
| 1.4.12 | `_pen_near` 时间豁免 + 跳变补发帧 | **失去**，libinput 4 帧平均重新生效 |
| 1.4.13 | 靠近状态自愈（顶栏可点） | **失去** |
| 1.4.27/1.4.28 | NameError 修复、双路幅度判据 | 不涉及（v1.4.8 没有那段代码） |

保留：`tools/check-py.sh`（静态闸）、`_edge_lift` 单轴边缘外推、
`--hover-jump` 悬停离群确认（v1.4.8 本体）。

回退点：设备 `.bak-v1.4.28`（`8d99b858…`）、`.bak-crash-1.4.13`（`347c025f…`）、
`dist/pen/rollback/` 下各版副本。

## [1.4.28] - 2026-11-28

### 修：跟随卡住 —— 看门狗拿 SYN 算静默，而驱动「坐标不变也发 SYN」

用户回「还是点不到，而且鼠标跟随有问题，有小概率触发」。没猜，先拉 trace：

```
2095 帧 / 26.9 s
pen=1 帧 1986（95%），其中 393 帧两路幅度都在噪声地板
pen=1 时 raw 不变最长 159 帧 / 1.40 s（raw 完全相同的行连续几百行）
pen=0 时 max(amp0, amp1) 恒为 78
amp0 p5/p50/p95 = 73 / 621 / 2821
```

两个认知被数据推翻：

1. **「驱动只在坐标变化时才 `input_sync()`」是错的。** 代码注释里一直这么写，
   trace 里却是 159 帧 / 1.4 s 完全相同的 raw 连着来 —— 驱动每帧都发 SYN_REPORT。
   于是 `_watch_pen` 的 `quiet_ms = now - last_panel` **永远是 0**，看门狗
   从来没醒过。抬笔之后 `pen` 一直 True，光标挂在最后那个坐标上。journal 里
   `面板静默 4988 ms` 就是它拖到 5 秒才收（靠 `_pen_near` 过期兜底）。
2. **amp0 单路分不开「贴边悬停」和「笔走了」。** 但**两路取大就分得开**：
   真离开时 `max(amp0, amp1)` 恒 78（pen=0 的 109 帧全部如此，p95 也是 78），
   笔在屏上时 amp1 中位数 401。

### 改

- `_watch_pen` 的静默改用 **`last_move_t`（坐标不再变化）**，SYN 静默只作为日志参考
- 新增 `_amp_gone_now()`：`max(amp_now, amp_now1) < pen_gone_amp(140)` 才算看不见，
  任一路读失败退回另一路
- 新增 `_at_edge()` + `_amp_left()`：**时间豁免只给边缘**。屏幕中央幅度进地板
  就只可能是笔走了（400 ms 即可收），边缘才需要「5 s 内有过强信号」兜底。
  这条把「任何位置抬笔都等 5 秒」削掉了
- 自愈入口、`_amp_ok_n` 累加、`panel_sees` 全部改用双路取大
- 撤销 1.4.27 的坐标回退 drop-in：那三个参数（corner-dead / edge-hold / jump-repeat）
  **不导致崩溃**，去掉等于「角落又点不到」，恢复默认

回归：同一批 trace 离线重放，幽灵在场帧 393 → 308，收笔次数 0 → 4（原逻辑
整段只收 1 次），中央抬笔从 5 s 缩到 400 ms。

笔桥 md5 `8d99b858e696f579457060254f71c751`，服务 `NRestarts=0`。
设备备份 `.bak-pre-ampfix`（`7ba2d122…`）。

## [1.4.27] - 2026-11-28

### 修：`v1.4.13` 会把服务崩成重启循环 —— 我上一版留了个 NameError

用户回「现在被你弄坏了，笔触」。查 journal 一眼就看到了：

```
File matepad-pen.py, line 945, in handle_panel
    if (0 <= self.amp_now < a.pen_gone_amp
NameError: name 'a' is not defined
matepad-pen.service: Scheduled restart job, restart counter is at 12
```

`a` 是别的方法里的 `self.args` 别名（`_track_tip`/`_watch_pen` 里都有），
我上一轮往 `handle_panel()` 里插 release 判断时直接抄了过来，那个作用域没有它。

**为什么会漏到线上**：只跑了 `py_compile`。语法成立，运行时才炸；而且这条
分支只在收到 `BTN_TOOL_PEN=0`（笔离开感应区）时才走 —— 启动时测不出来，
一收笔就崩，`Restart=always` 把它拉起来再崩。更坑的是
`systemctl is-active` 在两次崩溃之间**照样报 active**，看着完全正常，
所以我 23:42 还跟你说「封存稳定点」。这句话是错的，收回。

### 改

- `handle_panel()` 首行 `a = self.args`（另两处 `_pen_near(a)` 同源，一并解决）
- 新增 `tools/check-py.sh` + `make check-py`，挂进 `preflight`：
  `py_compile` 之后跑 **pyflakes**，**F821（未定义名）硬失败**，
  未使用导入只打印不挡发布。已反向验证：插一个 `zzz_undefined_thing`
  能被拦住。
- 顺手清 `pen-pair-ui.py` 的未使用导入 `Qt`

### 坐标回退（用户要求「特别是坐标」）

`/etc/systemd/system/matepad-pen.service.d/90-coord-rollback.conf`：

| 参数 | 原值 | 回退后 | 作用 |
|---|---|---|---|
| `--edge-corner-dead-x/y` | 120 / 56 | **24 / 41** | 关角落死区放大（`extra<=base` 时 `_corner_dead` 直接返回 base） |
| `--edge-hold-ms` | 150 | **0** | 关按下沿「不许往回收」窗口 |
| `--jump-repeat` | 6 | **1** | 关跳变补发帧（libinput 4 帧平均的补偿） |

映射行为退回单轴边缘外推；`_edge_lift` / `--edge-dead-x 24 / --edge-dead-y 41`
这套是 11-28 早先调好、你认可的，保留。proximity 修复**保留**
（它只决定「笔算不算在场」，不改坐标数值；去掉顶栏又会点不到）。

- 笔桥 md5 `7ba2d122372f75e39f34697a30e163a1`，服务 `NRestarts=0`
- 回退点（崩溃版整份）：设备 `.bak-crash-1.4.13`（`347c025f…`）
- **tag `v1.4.14-pen-ok` 已删除** —— 它指向崩溃版，不能当稳定点用

### 教训

**「能编译」不等于「能运行」，也「说得出口」。** 设备侧改一行就得跑
`make check-py`；`is-active` 绿灯不等于服务健康，要看 `NRestarts` 和
journal 里有没有 Traceback。

## [1.4.26] - 2026-11-28

### 收：顶栏实测通过 —— v1.4.13 冻结点

> **⚠️ 已作废（见 1.4.27）**：这一版 `handle_panel()` 里有个 NameError，
> 一收笔就崩、重启循环。顶栏之所以「点了」是因为那 4 分钟里进程刚好活着。
> tag `v1.4.14-pen-ok` 已删除。下面是当时的记录，只保留诊断价值。

用户回「点了」。顶栏系统菜单（蓝牙 / 声音等图标）**可以正常点中**，
说明 1.4.25 的 proximity 修复是真因、且修对了。

这条结论的意义大于它本身：**「点不到」和「点了没反应」是两种病，不能混着查**。

- **坐标错**：光标会先移动到目标再出事（能看到光标乱跑 / 冻在别处），
  查映射（`_map_xy` / `_edge_lift` / `_corner_dead` / `--edge-dead-*`）。
- **靠近状态丢**：**光标一动不动**，点击落在上一次 pointer 停留的位置，
  查 `/dev/shm/pen-state` 的 `pen=` 而不是坐标。

以后遇到「点了没反应」，第一件事是 `cat /dev/shm/pen-state`，
`pen=0` 而手就在屏幕上 ⇒ 直接判 proximity，不用再走映射那条链。

冻结点：

- 笔桥 md5 `347c025f8b9b4734add8f94d99a17586`
- tag `v1.4.14-pen-ok`；设备备份 `/usr/local/lib/matepad/.bak-pen-ok`
- 已知未修：驱动 `pen_amp_min`(260) 硬门限 → 边缘/角落需要低压力才能触发
  （桥层补偿只是绕过，根治要位置相关门限、重编模块）

## [1.4.25] - 2026-11-28

### 修：「还是不行」的真因 —— 靠近状态（BTN_TOOL_PEN）丢了，光标冻住，点击落在旧位置

用户回「还是不行，没变化」。这一轮不猜了，先加可观测性再动手：

- trace 从 10 列扩到 **13 列**（末尾补 `pen/touch/p_out`），旧解析改成读前 10 列；
- 新增 `/dev/shm/pen-state`，每 8 轮覆盖一次实时状态
  （`pen/touch/tip/amp0/amp1/raw/out/p/quiet`）—— 悬停时 trace 是空的
  （只在 BLE 报文到达时写），前三轮的判断全是瞎猜。

**实锤**：`journalctl` 里有一条
`面板静默 3468 ms、amp0=166、BLE静默，笔工具抬起（手触恢复）`。
那一刻桥层把 `BTN_TOOL_PEN` 收掉了，而 mutter 对**不在 proximity 里的笔
丢弃所有 ABS**，tablet 的按钮事件又是按 **pointer 当前位置**合成的 ——
所以光标停在原地不动，你点哪儿都落在那个旧位置上。用户原话
「点击落在上次鼠标停留的位置」和它一字不差。

三条丢法都踩了：

1. `_watch_pen` 判据里有 `or not ble_alive` —— 可是**悬停和按压时蓝牙本来
   就静默**（笔不接触玻璃不发报文）。「笔静置一会儿就判自己走了」。
2. 驱动的 release 是 `amp0 < pen_amp_min(260)` 连续 3 帧，而悬停平台 amp0
   实测只有 ~196、贴边 98 —— **「笔好端端悬停」这个最常见状态，驱动就会发
   `BTN_TOOL_PEN=0`**，桥层照抄就等于随时把光标冻住。
3. 服务重启时笔已在感应区，驱动只会发一次 `BTN_TOOL_PEN=1`，重启后永远等
   不到（`pen` 一直是 False）。

### 改

- **驱动说走了不一定要走**：`handle_panel` 收到 `BTN_TOOL_PEN=0`，只有
  `amp0` 回到噪声地板（57~139）**且** `--pen-near-ms`(5 s) 内没有过强信号
  才真的 release；否则保持（真离开时 `_watch_pen` 会在 quiet>400 ms +
  amp_gone 收尾，不会永久卡住）。
- `_watch_pen`：删掉 `or not ble_alive` 那一支；`self.touch` 且压力报文新鲜
  时直接免收（手就在玻璃上的最强证据）。
- **自愈三入口**（任一成立就把 `BTN_TOOL_PEN` 重新立起来）：面板坐标真的变了 /
  `amp0 >= 300` / `amp0` 连续 16 轮（≈130 ms）>=140。三个位置都做：
  `handle_panel` 的 SYN、主循环（笔静置不动时驱动一帧都不发，只在 SYN 里做
  会漏掉）、`_track_tip` 的按下沿。
- `_track_tip` 的 `panel_sees` 用「2 s 内坐标动过」而不是「`pen` 为真」——
  否则幽灵按压会借着 `self.pen` 混进来（上一轮刚修完的问题）。
- `--pen-near-ms` 15000 → **5000**，把「笔离开后手触被压制」的上限压到 5 s。

回归：`pen-replay` 同一批 13901 帧输出不同的帧 **0**，书写手感逐字节未变。

笔桥 md5 `347c025f8b9b4734add8f94d99a17586`，已部署重启。
回退点：tag `v1.4.12`，设备 `.bak-prehold` / `.bak-preampn`。

## [1.4.24] - 2026-11-28

### 修：顶栏点不到 —— 上一轮的防幽灵门限把真实边缘点击一起拦了

用户回「点的是顶栏系统菜单，还是点了没反应，点了之后鼠标停留在上次鼠标
所在位置，但貌似识别到了点击」。

拉实录（2259 帧 / 132 s）确认：**坐标其实已经送到顶边了**（`map_y=0`），
但笔压到屏幕最上沿时 `amp0` 从 **2311 掉到 98** —— 面板只有最外一条电极
受力，与噪声地板（57~139）完全重叠。于是：

1. 上一轮加的「防幽灵按压」前提 `amp_now >= 140` 把**真实点击**拦掉 →
   `BTN_TOUCH` 根本不发 → 「点了没反应」。
2. 看门狗的 `amp_gone` 同时成立 → `BTN_TOOL_PEN=0` → mutter 丢弃后续
   tablet motion → 光标冻在原地 → 「点击落在上一次鼠标的位置」。

修法全在**时间维度**（数值上分不开，时间上分得开）：

- `amp0 >= --strong-amp(300)` 时记 `last_strong`；
- `_pen_near()`：`--pen-near-ms`(15 s) 内有过强信号，就把「amp 掉进噪声区」
  解释成**边缘截断**而不是笔不在 → `tip_down` 与 `amp_gone` 都放行；
- 豁免只在 `tip_down` 的**上升沿**续期，不能每轮续（否则幽灵按压自我维持）。
- 幽灵按压实测特征：140 秒里 amp0 最大只有 81，所以 15 s 窗口足够。

### 修：libinput 的 4 帧滑动平均把大跳变稀释

我们报了 `BTN_TOOL_PEN` + `INPUT_PROP_DIRECT`，libinput 认成内置笔，走
`tablet_smoothen_axes()`（history 4 帧算术平均）。而 `flush()` 只在状态变化
时出帧 —— 笔从中部一下跳到顶栏只发 1 帧，libinput 输出「旧位置×3/4 + 新
位置×1/4」，之后没有新帧就永远停在那儿。修法：坐标单轴变化 >
`--jump-repeat-dist`(60) 时同帧连发 `--jump-repeat`(6) 次，history 被同值
填满即收敛。连续书写每帧位移远小于 60，不受影响。

回放验证（trace-topbus-2320）：顶栏那次按下 t=131.85（p=83、amp0=98）
修后 `tip_down=True`；幽灵段（trace-after2 的 140 秒）仍被拦。

笔桥 md5 `9325a810bf49f0f478edfbee7ba5b9c6`，已部署重启。
回退点：tag `v1.4.11`，设备 `.bak-pretop`（`dfb44621…`）。

**根因仍在驱动**：`pen_amp_min=260` 是硬门限，边缘 amp0=98 就不发坐标。
降到 90 会把噪声放进来（地板最高 139），要根治得改成位置相关门限、重编模块。

## [1.4.23] - 2026-11-28

### 修：「点不到」的真因是幽灵按压 —— BLE 压力被当成「笔尖碰到玻璃」

用户报「还是点不到」。拉部署后的实录（2257 帧 / 153 s）发现：t=11.1~152.4
（**140 秒**）面板 `amp0` 恒 71（噪声地板 57~139）、raw 从 t=11.08 起冻在
`(801,1182)` 一个字节都没变，**但 BLE 压力一直在 366→465→536→1115→400 地跳**。

也就是说：笔压根不在面板上（屏幕外被按着 / 顶在桌上），桥层却一直认为
「笔按在 (1235,870)」并持续发 `BTN_TOUCH` 按下。用户真实点击全被这个幽灵
按压吞掉，看到的就是「怎么点都没反应」。

根因：压力来自笔尖应变片，跟面板无关；鸿蒙是「压力 + `IN_RANGE`」联合判
定，我们只看了压力。

两处修：

1. `_track_tip()` 的 tip_down 加前提 `amp_now >= pen_gone_amp(140)`
   （`amp_now < 0` 表示 sysfs 读失败，必须放行，否则 amp 一失联笔就按不下去）。
2. `_watch_pen()` 的 `ble_press` 加 `not amp_gone` —— 否则幽灵按压让看门狗
   永远不动，`BTN_TOUCH` 恒按下、触摸屏被永久压制，这是「手触全死」的另一条
   路径。

不会误伤，两头差距够大：真按下 amp0 实测 1451~1956，最恶心的边缘按下
188~236，都在 140 之上；笔不在时恒 71。

回放验证（trace-after2，2257 帧）：

| 指标 | 修前 | 修后 |
|---|---|---|
| 幽灵按压帧（tip_down 且 amp0<140） | 98 | **0** |
| 真实按压帧 | 312 | 312 |
| 正常书写段（t<10s）tip 状态变化 | — | **0 帧** |

笔桥 md5 `f44b90b8a6f9b0e813480811c4c84dc0`，设备已部署并重启。
回退点：tag `v1.4.10`，设备 `.bak-precorner`（`9729a12c…`）。

## [1.4.22] - 2026-11-28

### 修：右上/右下角点不到 —— 角落交叉截断，单轴 dead 完全覆盖不到

用户报「右上角还是点不到」。用他自己在平板上正常操作留下的 24267 帧 /
880 s 实录对账，**不是点歪，是光标压根到不了**：他在右上角磨了 4615 帧
（占全时段 19%）、按下 275 次，每一次都落在 stage_y = 109~127，而顶栏只有
0~32 px。

根因：面板两轴同时贴边时，另一条边的高斯也被截断，读数比单轴饱和点再掉
一截。实测 `py≈2515`（距上边 44 px）时 px 只报 **1479**，而单轴饱和点是
1575、`--edge-dead-x 24` 的外推阈值是 **1551** —— 公式在跑，但读数根本
没进阈值区，补偿一行都没执行。

修法：`_corner_dead()` —— 另一轴进入 `--edge-corner-band`（400 面板 px）
以内时，本轴死区从单轴值线性放大到角落值（x 24→120、y 41→56）；离边 400
以外完全恒等。

回放实测（`tools/pen-corner-check.py`，新增）：

| 指标 | 修前 | 修后 |
|---|---|---|
| 右上角能进顶栏（stage_y≤32） | 8.1% | **92.0%** |
| 屏心 1740 个接触帧的映射偏差 | 0 px | **0 px** |
| 屏右带偏差 | 41 px | 42 px |
| 右上角（275 帧）外推量 | 41 px | 102 px |

代价只有右上角那 275 帧被推 11 mm —— 那块在 GNOME 里是顶栏和窗口关闭
按钮，本来就不写字。

顺手确认：本机源在 `--edge-corner-dead-x 24`（等于关闭）时，24267 帧的
映射结果与设备现网输出**逐帧一致**（0 处不同），证明这轮没夹带别的改动。

笔桥 md5 `f361057e3d12bd3eb52e971c4f6f7616`，设备已部署并重启（日志：
`显示变换=3 stage=2560x1600`、压力订阅 `char003a` 正常）。
回退点：tag `v1.4.9`，设备上 `matepad-pen.py.bak-precorner`（`81b5bc4f…`）。

# 变更记录

格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.4.21] - 2026-11-28

### 查：手触/笔触体感还能不能再上一层 —— 全网调研 + 本机逐条实测

结论写在 `~/src/k72/dist/RESEARCH-INPUT-FEEL-2026-11-28.md`。要点：

- **桥层已到这套信号的上限。** 1€ 滤波、几何中值（hawku/OTD NoiseReduction）、
  Hampel、窗口中值/平均、原始差分离群判据、速度门 —— 在 297 s / 13901 帧真实 trace
  上逐条 A/B，**没有一条能同时改善「悬停抖动」和「书写不拖尾」**，多数明显更差。
  根本原因：面板给的是**分段常量**，不是连续噪声；对常量段任何滤波器都不起作用，
  对阶跃只有收敛型一阶 IIR 能停住（窗口统计型会因窗口滚动而持续输出新值）。
- **挖出真问题：libinput 1.25 会对我们的虚拟笔再叠一次 4 帧算术平均**（我们报了
  `BTN_TOOL_PEN` + `INPUT_PROP_DIRECT`，它认成 tablet）。实测这层让人看到的
  悬停 >50 px 位移 104 → 187 帧、书写 >50 px 88 → 154 帧，还白吃 21 ms。要给
  libinput 打掉 `tablet_smoothen_axes()`（版本须对齐 1.25.0-1ubuntu3.7）。
- 下一步两个方向：① 驱动侧 peak tracking（唯一根治）；② 手指侧（笔在场时手指
  事件经笔桥转发，多一跳，未量化）。

### 改：笔桥新增实验分支（全部默认关闭，现网行为逐字节不变）

`--hover-filter {ema,oneeuro,geomedian}`（默认 `ema`）、`--hover-min-cutoff` /
`--hover-beta` / `--hover-d-cutoff`、`--hover-geo-window`、`--hover-jump-mode {out,raw}`。
`tools/pen-replay.py` 新增 `--screen`（模拟 libinput 4 帧均值）与对应 A/B 参数、
三个跳变帧数指标。

回退点：tag `v1.4.8-pen-stable`，笔桥快照
`~/src/k72/dist/pen/rollback/matepad-pen.py.v1.4.8-hoverjump`（md5 `9729a12c…`）。

## [1.4.20] - 2026-11-28

### 修：悬停时鼠标光标晃动、偶发大范围漂移

用户现象：点完一下，笔在屏上方近距离悬停，光标跟着漂、还抖，隔着 20 秒就有一次
大幅漂移，看着不舒服（点击判定本身没错）。

**根因在驱动逐帧 argmax，桥层的 EMA 把「两帧垃圾」演进成了可见的滑行。**
trace 实录：amp0=570（悬停过渡带）时原始坐标从 `(90,68)` **一帧**跳到 `(1241,64)`，
43 ms 后下一帧又回 `(75,68)`；α=0.25 的低通把它当真，输出 70 → 366 → 580 → 又滑回来。

**修法：离群帧确认（`--hover-jump` 系列）**

- 单帧位移 > 200 px 时先不跟，进「待确认」；
- 连续 6 帧（≈24 ms）都落在新位置 120 px 内 → 笔真的过去了，一步到位（不拖尾）；
- 下一帧回到原处 → 整段丢弃，输出一动不动；
- 待确认状态 300 ms 过期（被 `amp < denoise_min` 挡掉的帧不会清它，不过期会误判）。

`pen-replay.py` 在 297 s / 13901 帧实录上 A/B（悬停帧 11051）：

| 指标 | 关 | 开 |
|---|---|---|
| 悬停单帧位移 p95 | 17 px | **5 px** |
| 悬停单帧位移 p99 | 117 px | **28 px** |
| 悬停 >50 px 位移帧数 | 335 | **14**（-96%） |
| 悬停段总位移 | 94265 | 55109（-42%） |
| 边缘带悬停位移 | 19912 | 6836（-66%） |
| 书写段总位移 | 37881 | 36735（-3%，只是 0<p≤70 的过渡帧） |

书写路径不受影响：`amp >= denoise_strong(900)` 与 `tip_down` 都在门限之前直通。

**顺带否掉一个方案**：`--denoise-snap 100` 会让单帧位移 p99 从 194 涨到 414、
悬停总位移翻倍到 195176 —— 它不是过滤噪声，只是把「滑行」换成「闪跳」。已写进
pitfall，别再试。

**回答「鸿蒙有没有悬停判触屏的设置」**：没有。鸿蒙同样用 `BTN_DIGI` 表 proximity、
`BTN_TOUCH` 表接触，悬停时 `BTN_TOUCH=0`/压力 0；`libtsa` 里的 hover 门限是给算法
判感应区用的。看不见抖动是因为 Android 不画跟随光标（实测它悬停 p95 也有 433 px）。
GNOME 的光标跟随是 mutter 把 tablet proximity motion 转成 pointer motion，关不掉。

## [1.4.19] - 2026-11-28

### 修：笔一直连断、蓝牙图标闪、点击没压感（真根因：陈旧 LTK）

用户现象：蓝牙图标隔三差五闪；笔点屏幕不准，因为断连后笔桥退回了「面板振幅兜底」判定。

**根因是配对密钥（LTK）对不上，不是 hog 插件、不是笔省电、不是信号差。**

- `btmon` 抓到每一轮的形状完全固定，间隔 1.1 秒：
  连上 → `ATT: Exchange MTU Request`（笔不回）→ `LE Start Encryption`
  （Random 0 / EDIV 0）→ `Encryption Change: Status = Connection Timeout (0x08)`
  → `Disconnect Complete: Reason 0x08`。
- 笔对验算不通过的 `LL_ENC_REQ` **不回 `LL_REJECT_IND`**，是直接静默丢弃 ——
  所以收场只能是 420 ms supervision timeout（Linux 内核默认值，不是笔设的）。
  也正因为如此，日志里永远看不到 `PIN or Key Missing`，容易误判成「链路质量差」。
- 对账：鸿蒙 bond 里 `LE_KEY_PENC = 8198087f…`，Linux bond 里 `C0C5F58A…`。
  用户切到鸿蒙用笔那一次，鸿蒙跟笔重配过，笔手里的密钥换了，Linux 还抱着旧的。
- **`DisablePlugins` 这个键在 bluez 5.72 不被接受**（journal 明写
  `Unknown key DisablePlugins for group General`）→ 1.4.18 里那条修法一直是空操作，
  hog 的 `report_reference_cb` / `info_read_cb` 报错只是加密失败的次生现象，
  加密成功后归零，**不需要禁 hog**。该行已从 `/etc/bluetooth/main.conf`
  和 `layer/etc/bluetooth/main.conf` 删除。
- 手改 bond 文件里的 LTK 也不行：换成鸿蒙那份后 bluez 判数据不一致，
  自己发了 `MGMT Command: Unpair Device` 把设备清了。**只能重新配对。**

### 加：陈旧密钥自愈

`matepad-pen-pair` 现在会自己识别并修复这个状态：

- 记 `conn_at` / `resolved`；掉线时若 `ServicesResolved` 从未为 true 且存活 < 3 s
  就计一次，连续 3 次 → `Adapter1.RemoveDevice()` 清 bond → 重扫 → Just Works 重配
  （笔会生成全新 LTK，本次实测 `07F71DF0…`）。5 分钟内只自愈一次。
- 判据**不能**用 `PIN or Key Missing`（华为笔不回）；也**不能**用「笔尖在动」
  当扫描闸门（笔磁吸时面板跑手指扫描、看不到笔，闸门一关笔直接从设备列表消失，
  实测踩过）。
- 启动时先查 `Connected`，笔已连着就不再空扫；健康检查周期 120 s → 10 s。

### 验证

- 重配后 `Connected/Paired/Bonded/Trusted/ServicesResolved` 全 true，
  静置 60 秒 **0 次连接、0 次断开**（此前 100 次/15 分钟）。
- 笔桥日志出现 `笔压力通知已订阅（char003a）`，`pen-trace` 正常增长。

## [1.4.18] - 2026-11-28

### 修：GNOME 蓝牙图标「隔三差五闪」

> ⚠️ **本节对「笔反复连断」的归因已被 1.4.19 推翻**：元凶是陈旧 LTK，
> 不是 hog 插件；`DisablePlugins = hog` 在 bluez 5.72 是无效键，从未生效。
> 下面「扫描把系统总线扫爆」那条仍然成立。

用户现象：任务栏里的蓝牙图标反复闪退闪现。查下来是两个独立毛病叠在一起，
**都不是 gnome-shell 的 bug**。

- ~~**笔在反复连断**：元凶是 bluez 的 **hog 插件**~~（见上方更正）。
  当时的观察是真的（成对 `pen connected` / `pen dropped`、`hog-lib.c` 报错刷屏），
  但那是**加密失败的下游症状**，禁 hog 并不能治。
- **扫描把系统总线扫爆**：配对守护只给了 `{"Transport": "le"}`，bluez 于是把周围
  **每一台** BLE 设备都建成 `Device1` 对象。实测 20 秒 19 个 `InterfacesAdded`、
  947 条 `PropertiesChanged`（47 条/秒，全是 RSSI 与 ManufacturerData），
  每秒还有一个临时对象过期被删。加 `"RSSI": dbus.Int16(-85)` 后同样 20 秒降到
  **131 条 / Added 4**（-80 能到 93/3，但怕远处的笔扫不到，留了余量）。
- 顺手停掉 `brltty`（盲文支持，无设备，每 5 秒 `unsupported generic resource identifier:
  bluetooth:` 刷 journal，并周期性 `GetManagedObjects`）。
- 排查手法备忘：`busctl monitor org.bluez` 抓全量，按 `Member=` / `Path=` / 属性名分组统计；
  再用 `busctl status :1.xx` 把 D-Bus 唯一名翻成 PID（抓到 `StartDiscovery` 的
  sender 是 `:1.24` → PID 946 → `matepad-pen-pair.py`）。
- ~~代价：`DisablePlugins = hog` 会让 BLE 键盘/鼠标这类真 HOG 设备失去 HID 支持。~~
  该行已在 1.4.19 删除 —— 它从来没生效过，也就从来没有这个代价。

## [1.4.17] - 2026-11-28

### 回退：amp 预置按下（1.4.16 的 `--tip-amp-priming`）用户实测体感更差

用户上手复测：**「体感更差了」**，当晚回退。

- 回退目标：`matepad-pen.py` md5 **`b4dae267`**（即第八轮 / 包 -61 版本），
  设备侧源 `/usr/local/lib/matepad/matepad-pen.py.bak-9th`；
  被否版本留档 `matepad-pen.py.bak-amp-priming`（md5 `8950b730`），源码目录已同步回退。
- 服务重启后 `matepad-pen` active，`pen-trace` 正常重建。
- **归因未定，别照原方案重试**：结构上最可疑的是 `tip_amp_until` 窗口会被
  **反复重置** —— 用 `amp_contact` 上升沿置位，而 amp 在书写/悬停之间抖
  （1618~2759 ↔ 260~641）时每跨一次门限就是一个新上升沿，窗口被续上，
  于是「悬停近场」被当成「一直按着在拖」；180 ms 也比方案里自己批判的
  `--contact-hold`（33 ms）长 5 倍。
- 教训：**「笔尖是否真碰到玻璃」是物理判据，不能用「信号量级到了」代替**。
  以后再用幅值，必须同时要求压力非零且 `_ble_fresh()` 通过。
- 回退后代码里**已无** `--tip-amp-priming` / `--tip-amp-hold-ms` 两个参数
  （整套逻辑随文件一起回退，不是关开关）。沿用中的手调参数仍是
  `--denoise-alpha 0.25 / --edge-hold-ms 150 / --lift-freeze-ms 300`。

## [1.4.16] - 2026-11-28

把「压力到底在哪」这条彻底查完，并对症改了笔桥的按下判定。

### 结论：AFE 帧里没有压力字段

`tools/pen-raw.py` 解了 7 个完整帧（3257 B/帧），全帧三段都扫了：

- **帧头 0..11**：恒定 `ff ff / 40 00 / 06 fa / a5 5a 5a a5` + 1..4 循环序号。
- **节点 12..3181**（1585 个）：X 32 线 @893、Y0/Y1 各 50 槽×4 相位 @989/@1385，
  **其余 0..892 那 893 个驱动从没读过的值是纯噪声** —— 恒在 `32768±400`
  随机游走，无空间相关、无跨帧结构，是带偏置的空通道。
- **帧尾 3182..3256**（37 个）：恒定 `663/1250/12100/194(C2)/139(8B)/18`
  （`C2 8B` = `NVT_FW_CMD_STYLUS_STATUS`）、递增帧计数器 60531→60537、
  两档切换的 `3261/432+143,95,141,143 ↔ 3131/748+145,90,137,114`。

**没有一格随接触强度连续变化。** 所以鸿蒙那 240 Hz/14 位压力只能来自
蓝牙 HPP3.0 私有报文。顺带也否掉「压力=amp」（amp 是二值跳变，与压力的
连续爬升形状对不上，笔桥实测 r=0.097）。

### 改：按下改用面板振幅预置（`--tip-amp-priming`，默认开）

- amp 是 **240 Hz / 4 ms**；BLE 压力中位 14.8 ms、成簇到达，**最坏 25~30 ms**。
- `_track_tip()`：amp 上升沿直接置 `tip_down`，并开 180 ms 窗口
  （`--tip-amp-hold-ms`）防止被在途的旧低压力清掉。
- **抬起仍走 BLE `tip_release`**，不引入 `--contact-hold` 的 8 帧（33 ms）
  振幅迟滞 —— 否则收笔会长尾巴。
- 边缘（最外一条电极 amp0 66~236）到不了门限 800，自动退回纯 BLE，零损失。
- amp 噪声上限 199 « 门限 800，不会凭空接触。
- 回退：`--no-tip-amp-priming`。

### 修正

- 「BLE 压力 33~40 Hz」→ **实际是中位 14.8 ms（约 68 Hz），簇间 25~30 ms**。
  上一版把「簇间隔」当成了频率。
- 布局常量：节点起始偏移 **12**，不是按 `frame_len - NODE_MAX*2` 反推的 87
  （87 会解出整片四万量级的假峰；判据是 X 峰 3054/左邻 1069/右邻 212
  这个极不对称单线尖峰，只有 12 能复现）。

### 工具

- 新增 `tools/pen-raw.py`（全帧解析 + `--diff` 找跨帧变化）、
  `tools/pen-rate.sh`（`/proc/interrupts` 计数测帧率，不用抓帧）。

## [1.4.15] - 2026-11-28

**推翻上一版的核心结论：笔帧率没有差距。** 上一版写「鸿蒙 240 Hz、我们 ~130 Hz、
差 1.85 倍」，是从笔桥注释里的「面板 130 Hz」推的，一次实测都没有。这版在
Linux 侧直接测了。

### 结论

- **测帧率根本不用抓帧**：`nvt_irq()` 一次中断读一帧且没有节流，所以
  `/proc/interrupts` 里 `nvt-n9z` 那一行的计数**就是累计帧数**，配
  `pen_sync_count` 读两次取差就能把笔帧和手指帧拆开。IRQ 号每次开机变，
  按驱动名反查。新工具 `tools/pen-rate.sh`（在平板本地跑）。
- **实测**（笔在屏上时）：笔帧 **p50 235.7 / p95 246.4 / 峰值 251.9 Hz**，
  鸿蒙 240 Hz —— **不是差 1.85 倍，是同一个数，我们甚至略高**。
- **手指 120 Hz、笔 240 Hz 是两个模式，不是同一个节拍**：无笔时手指
  p50 118.5 Hz，鸿蒙手指 120.5 Hz（p50 8.30 ms），两边完全一致。笔一进场
  IC 翻倍到 240 Hz 并**停发手指帧**。
- **鸿蒙笔在场时也停手指帧**：`hm-fing.log` 尾 26307.1 s、`hm-pen.log` 头
  26307.6 s，咬死、零交错。驱动里 `if (ts->pen_active) return IRQ_HANDLED;`
  的行为与鸿蒙一致，不是 bug。
- **`pen_status=2`（吸附）笔帧掉到 32 Hz**（IRQ 136 Hz）。但查过：`pen_status`
  只有 modprobe 一个写入点、笔桥从不写，运行时恒为 1，所以实际不会发生 ——
  副作用是 **IC 根本不知道笔磁吸了**，一直按「已连接」跑。

### 修正

- 上一版把「笔帧/手指帧交替、我们只处理一半」当成 1.85 倍的来源，**作废**。
- 上一版把 `pen_status` 写入时机列为待办，**不适用**（笔桥不写这个参数）。

### 现状（手感问题的剩余部分）

帧率排除、边缘证实是物理极限（X 极限 1575.25 = 驱动饱和 1575）、悬停抖动
鸿蒙也不治 —— **只剩「压力走蓝牙不走面板」这一条结构性差距**：鸿蒙压力来自
AFE 帧 240 Hz/14 位，我们的来自 BLE 0x55 成簇 25~30 ms（33~40 Hz），点击判定
差 6~7 倍。出口仍是笔帧里 `0..892` 那 893 个从没读过的 16 位值。

## [1.4.14] - 2026-11-28

拿到**真笔数据**了（用户写了 29 笔，974 帧）。这一版把「手感差」拆成了两个
可量化的差距，并纠正了上一版里两个推断错误。

### 结论（按价值排序）

- **鸿蒙笔帧 240 Hz**（接触段帧间隔 p50 4.16 ms / p95 4.83 ms，稳定不是平均），
  我们 ~130 Hz（笔桥三处注释一致，驱动 `NVT_PEN_JUMP_LIMIT` 也按此设）。
  SPI 16 MHz、一帧 3203 B 只要 1.6 ms，理论上限 625 Hz → **带宽不是瓶颈**；
  最可能是「笔帧与手指帧交替、我们只处理笔帧」（总 260 Hz 的一半正好 130）。
  待实测。
- **点击慢的根因是压力来源**：鸿蒙的压力来自 AFE 帧、240 Hz、满量程 16384；
  我们的 `self.pressure` 来自 BLE 0x55 报文，**成簇 25~30 ms（33~40 Hz）**。
  按下判定最坏等 25~30 ms vs 鸿蒙 4.16 ms。出口在笔帧里 **0..892 那 893 个
  从没读过的 16 位值**（一帧 1601 个值我们只用 432 个）。
- **悬停抖动鸿蒙也没治**：它的悬停 p95 位移 433 px，所有大跳都跟在 66~138 ms
  的长帧间隔之后；鸿蒙上「看不见」只是因为 Android 不画跟随光标。
  → 笔桥的 EMA/冻结方向正确，不该再往驱动里追。
- **抬笔时原子归零**：鸿蒙把 X/Y/TILT 一起写 0 再报 `BTN_DIGI UP`，还补发
  `ABS_PRESSURE=0`。我们只发 `BTN_TOOL_PEN=0`、坐标和 amp 全留着 ——
  这正是「手触偶发全死」的成因。笔桥可直接照抄这套清状态。

### 修正（上一版说错的）

- **「最短点按 28 ms ≈ 2 包 → 71 Hz」作废**：28 ms 里 2 包更可能是桥侧合并，
  不是帧率证据。真实值以笔桥注释的 125~136 Hz 为准，且仍需实测。
- **落笔那 17.81 px 不是坐标错**：4.58 ms 走 17.81 px = 3900 px/s，是用户
  落笔同时已在拖的正常书写速度。我们把 58 px 全算成坐标误差是错的。

### 新增

- `libafehalW2599Z1300.so` 反汇编：一整套扫描/笔频率 API 我们一条都没下发，
  其中 `thp_afe_set_hpp3_0_detect_freq_immediately(a,b)` =
  `sendLongCMDWithHandshake(0xCA, 0, a, b)`，**subcmd 0 正是
  `NVT_STYLUS_PARAM_FREQ`**（头文件定义了从没发过），函数里还有 `cmp #0xF2`（242）。

### 工具

- `tools/hm-pen-analyze.py`：修两处 bug —— ① 抬笔归零帧被当成真实坐标
  （36 个 `(0,0)` 曾被算进贴边统计，报出「笔贴在 0.00 px 边缘」的假结论）；
  ② `ABS_TILT_X/Y` 有符号解析（`fffffff2` 曾被读成 4e9）。新增「报点率」
  和「点按压力爬升（按帧序号对齐）」两节。

### 边缘：最后一个悬念答了，是否定答案

十分钟后又追加了 478 帧（合计 **1452 帧 / 47 次点按**），这次写到角上了：

```
X 最大 1575.25（原始 12602，连续 3 帧，touch=1，压力 5259~5665）
Y 最大 2498.00（原始 19984，连续 7 帧，x=1563.50 ← 面板 (X大,Y大) 角，即屏幕右上角）
```

| | 鸿蒙实测 | 我们驱动饱和 | 差 |
|---|---|---|---|
| X | **1575.25** | **1575** | **+0.25 px** |
| Y | 2498.00 | 2518 | −20 px（我们更靠外） |

**X 差 0.25 px 不可能是巧合** —— IC/固件在笔扫描上的饱和点就是 1575，鸿蒙跟
我们拿到的是同一份数据。结论：

- **「靠改算法拿到更多边缘坐标」彻底关闭**。24 px 的 X 死区是硬件给的，鸿蒙也没有；
  `_edge_lift` 外推是唯一出路。
- `--edge-dead-x 24` 得到独立验证（1575.25 → 1599.75 差 24.5）。
- **Y 存疑**：鸿蒙只到 2498（距边 61），我们驱动能到 2518（距边 41）——
  要么用户没压到 Y 极限，要么我们 Y 解算在边缘更乐观。下次纵向点不到先怀疑 `dead_y`。

既然坐标够得着，「右上角点不到」就只剩映射/命中区，而 `_edge_lift` +
`--edge-hold-ms 150` 已经在做了 —— **数学上已经到顶，剩下的只能靠手感判定**。

## [1.4.13] - 2026-11-28

回到鸿蒙侧用 adb 直接抓。**设备上仍然零改动**（只读探针 + 两个可回退的命令）。
这一版回答了两件事：鸿蒙侧能拿到什么、拿不到什么；以及**面板边缘到底是不是死区**。

### 新增

- `tools/hm-pen-cap.sh`：鸿蒙侧被动采集，`arm / stop / status / pull` 四个动作。
  底层是 `getevent -lt -c 400000 /dev/input/event3`（笔）+ `event2`（手指），
  采够自己退，不撑存储；不需要人在设备上做任何指定动作。
- `tools/hm-pen-analyze.py`：解 `getevent -lt`，给「四边 × 1/2/4/8 px 贴边计数、
  悬停/接触分段、5 帧局部线性拟合残差、落笔瞬间位移（悬停末帧 → 接触首帧）、
  倾斜、CSV」。残差口径与 `pen-frames.py` 完全一致，两边数字可以直接对表。

### 结论

- **鸿蒙吐坐标的精度是 1/8 px**：`/dev/input/event3`（`huawei,ts_pen`）ABS_X
  0..12800、ABS_Y 0..20480，`dumpsys input` 里 `XScale=YScale=0.125`，
  RawSurface 1600×2560。也就是原始轴 = 面板坐标 × 8。等于白送一个独立参照。
- **面板边缘不是死区**（这条最重要）：实测手指滑动能报到 X **0.00** 到
  **1599.75**，离两边 1 px 内各有 3 个样本。所以坐标空间两端是能到的，
  我们笔路径上那 24 / 41 px 的死区是**笔这条扫描特有的**（边缘 `amp0` 只剩
  66~236，驱动 `pen_amp_min=260` 直接不出坐标）。→ 边缘问题只能在笔驱动或
  笔桥里解，换固件 / 改面板参数彻底排除。
- **项目号是 `W2599Z2700`**（`cat /sys/touchscreen/touch_chip_info`），不是
  Z1300。`/odm/etc/firmware/ts/` 那份 56 KB 的 `libtsaprmt_v1.so` 只是存根，
  真参数在 `/vendor/lib64/libtsaprmt_v1.so`（5.7 MB，四个项目名都在里面）；
  `*_caplimit_default.csv` 只有 1100/1300/AX1100，且只是工厂 caplimit、没有 pen 段。

### 已知问题

- **鸿蒙侧拿不到 IC 原始帧，这条路是封死的**：`/dev/thp`（misc 10:13）被
  `aptouch_daemon` 独占（第二个 open 直接 `EBUSY`）；`tpd "enable thplog"` 要求
  先 `setenforce 0`，而本机内核拒绝切换（`Invalid argument`，
  `CONFIG_SECURITY_SELINUX_DEVELOP` 没开）；debugfs 里没有 `tracing`。
  全帧只能从我们自己的驱动取（`dump_pen_count` / `dump_pen_stride`）。
- **笔的贴边数据还没拿到**：本轮采集期间没人用笔，`hm-pen.log` 是 0 字节
  （手指事件一直在流）。它能回答「鸿蒙笔在边缘到底做没做外推」——这是决定
  `_edge_lift` 幅度该不该放大的唯一判据。

## [1.4.12] - 2026-11-28

把鸿蒙侧的触点栈整个刨了出来并做了真实帧实测。**设备上没有任何改动**，
这一版只有工具、驱动里一个默认关闭的开关，以及几条被推翻的结论。

### 新增

- `tools/lpunpack-lite.py`：纯 stdlib 的 Android super 分区解析器。设备上既没有
  `lpunpack` 也没有 `dmsetup`，但逻辑分区都是单段 linear extent，所以
  `--where vendor` 吐出 `偏移 字节数` 交给 `losetup -r -o/--sizelimit` 就能原地
  只读挂载，不用把 1.5 GB 拷出来。metadata 起始偏移在 liblp 各版本算得不一样，
  工具里直接扫 `HEADER_MAGIC` 定位。
- `tools/pen-cap.sh`：被动采集原始笔帧。等 `pen_amp0 >= 260` 才动手，成批抓
  `40 帧 × N 批`（stride 固定 1，因为单帧位移必须看连续帧），抓完自退。
  用 `systemd-run --unit=pen-cap --collect` 跑，不需要人在设备上做任何动作。
- `tools/pen-frames.py`：从内核 `nvt-pen-frame:` hexdump 还原 X 的 32 条线与
  Y 两组各 50 个槽，按「估计器 × Y 融合」组合出指标表。
- 驱动新增 `pen_ctd` / `pen_ctd_win` / `pen_ctd_min`（**默认 0，行为与之前完全
  一致**），`nvt_pen_ctd()` 是鸿蒙 `libtsa.so` 里 `CTD_BasicCalculation` 的等价
  实现（减基线后的整窗加权质心）。**模块没有装到设备上**，理由见下。

### 结论（推翻了上一版的判断）

- **「笔抖动的根在驱动、要加连续性约束」测下来不成立**。273 帧真实原始帧上，
  照搬鸿蒙的加权质心最好只能打平：接触段 116 帧，取峰残差 p50 1.80 px、
  单帧位移 p50 3.0 px；质心 win=1 是 2.20 / 3.0，win=3 是 2.40 / 6.0，
  win=5 是 8.00 / 17.0。原因是真实笔信号只有 **1~2 条线宽且极不对称**
  （实测峰 2826、左邻 1373、右邻 254），取峰已经把信息用尽。
- **噪声地板 ≈17~22 px**：用两组 Y 通道（同一 Y 范围、两套扫描）对同一坐标
  做两次独立估计，差值 p50 0.34~0.44 条线，且与幅度无关。三种通道融合
  （幅度加权 / 取大的 / 仅通道0）在 249 帧上全部打平——小样本时「仅通道0」
  看着赢一倍，补全后消失，是假象。
- **合成数据不能用来选估计器**：σ=1.3 条线的高斯仿真上质心赢 5 倍，
  真实数据上打平。差点据此改了驱动。
- `TZ_StylusXYCorrection` 这个名字是骗人的：它是扫频相位补偿
  （`幅度 - 14·sin(2π·phase/255)`），跟边缘 XY 无关。

### 已知问题

- 笔的余量只在「拿到更多原始信号」：一帧 1584 个节点驱动只用了 432 个，
  鸿蒙是 THP 模式（IC 只出原始帧，主机跑完整算法栈）。这条没动。
- `$(objtree)/scripts/module.lds` 缺失会让 `LD [M] *.ko` 静默跳过（`.o` 全刷、
  `.ko` 还是旧的），这才是「`make M=` 编不出模块」的真根因，不是 safe-delete 钩子。

## [1.4.11] - 2026-11-28

笔桥两处逻辑漏洞：一处会让触摸屏永久失效，一处让屏幕最上/最右的角落点不到。

### 修复

- **「偶发手触全死、只剩笔能用」**：`TouchFilter.end_frame()` 只要 `pen.pen` 为真
  就每帧 `_release_all()`，宿主看到手指全部抬起；而 `pen.pen` 只在「面板发
  `BTN_TOOL_PEN=0` 且压力 <= `tip_release`」时才清。漏在两处：驱动 release 的
  唯一来源是 `amp0 < 260` 连续 3 帧，笔压在最外一条电极上时 amp0 本来就只有
  **188~236**，所以「边缘按下→抬起」驱动发的就是 `BTN_TOOL_PEN=0`；桥为了照抄
  鸿蒙的 `EDGE SIGNAL TOO LOW, BL PRESS NOT ZERO!!!`，收到 release 时若
  `pressure > tip_release` 就 `pass` 不收笔，而 `pressure` 是**最后一个报文的值**，
  断连后永远冻住（实测 72 / 148 / 636）。修法三件：`_ble_fresh()` 给压力加时效、
  主循环加 **BTN_TOOL_PEN 看门狗**、`TouchFilter.alive()` 每轮 stat 节点并在消失后
  重建接管。
- **笔点不到右上角任务栏**：横屏下 `screen_y ← xm - 面板x`，角落要的是面板
  `(1575, 2483)`——两个轴都在最后一条电极上，amp0 只有 143~236。这一帧先被
  `amp < denoise_min` 挡，紧接着又掉进「幅度骤降 60%」那一支被挡，输出停在
  `(1497,2511)` → 屏幕 **y=163 px**，而顶栏只有 0~32 px。修法：把「贴边例外」
  提成链首的 `edge_ok`（`--edge-min 140` / `--edge-band 120` / `--edge-jump 200`），
  命中时**往外一步到位、往回收挡 3/4**。
- **按下瞬间坐标往回缩 58 px**：同一个位置悬停报 `(1575,2483)`、笔尖一压下去报
  `(1517,2487)`（amp 反而更高）——58 px 面板位移 = 屏幕 131 px，用户看着光标在
  角上、一按点击就落到顶栏下面的窗口里。接触时峰更窄、被阵列边缘截断得更狠，
  所以「接触坐标更可信」在边缘不成立。加 `--edge-hold-ms 150`：`_track_tip()`
  在 `tip_down` 上升沿记窗口，窗口内不许往回收（往外照收）。真机 trace 回放：
  角落输出 y **163 → 0**，按下去仍是 0；书写段总位移 142167 → 139072（-2.2%），
  输入静止时输出仍移动 0 px（不变）。

### 变更

- 新增 `tools/pen-replay.py`：把笔桥 import 进来、喂真实 `/dev/shm/pen-trace`
  做 A/B，时间也按 trace 虚拟化（否则抬笔冻结 300 ms / 按住 150 ms 这些窗口
  要跑 1151 s 才覆盖一遍）。改笔桥任何默认值都先用它证明「书写没变差」。

### 已知问题

- 边缘**绝对**位置仍有系统误差（`_edge_lift` 的 dead_x=24 / dead_y=41 是从饱和点
  推的），要标定得真人按指定点采样，本轮不动。
- `NT36523_THP1300.bin` 与华为签名固件包里的**是同一份**（md5 `0ab358e6…`），
  所以「换固件拿固件级边缘补偿」这条路走不通，差异只可能在 host 侧。

## [1.4.10] - 2026-11-28

桌面集成分组从 Plasma 5.27 对齐到 GNOME 46；设置入口收敛成一个应用。

### 新增

- **F720 · MatePad 设置**（`matepad-settings.py`，libadwaita）：自动旋转、自动亮度与
  环境光读数、配对新笔、充电上限。gnome-control-center 46 没有第三方插件机制
  （external panel 44 起移除），所以只能做成独立应用；刻意不重复电源面板已有的
  性能模式与亮度滑块。抽屉里原来单列的「配对蓝牙笔」「Auto-Rotate Screen」收进这里，
  desktop 条目设 `NoDisplay=true`。

### 修复

- **自动亮度被 GNOME 抢背光（「太暗、变化不对」的真因）**：sensord 通过
  `net.hadess.SensorProxy` 暴露 `HasAmbientLight=true`，gsd-power 于是自己也按
  环境光调一遍亮度。实测服务日志每分钟十几条
  `backlight changed outside (14 -> 460)`，每次让位 60 s，亮度来回跳。更糟的是
  `absorb_manual()` 把 gsd-power 写的低值当「用户偏好」折算进 scale，从 1.5
  一路压到下限 0.5 —— 90 lux 时背光只有 **101/1023（1.1% 的光）**，正常应该是
  539（52.7%）。修法：`ambient-enabled=false` + `/etc/dconf/db/local.d/` 锁死
  （控制中心也改不回去），postinst 跑 `dconf update`；scale 重置为 1.0。
  关掉之后 90 s 内日志零条外部写入。
- **笔去抖读到上一轮的 amp0**：`amps()` 原来在循环末尾读，`_denoise()` 用的是
  上一轮的值。实测 t=194.468：amp 已掉到 210（无笔噪声区），去抖拿到的还是 280，
  于是把 raw 从 1225 跳 120（Δ=1105 px）的垃圾坐标按 α=0.25 吸收成 949 —— 光标
  落在离真实位置 276 px 处。这就是「点击不准」。改成在 `handle_panel()` 之前读。
- **`amp_contact` 不该当直通理由**：它是八帧迟滞标志，抬笔后还维持 ~64 ms。
  t=196.538 实测 amp 从 2753 掉到 386，垃圾坐标 1222 被原样写出去。
- **抬笔后冻结 300 ms**（`--lift-freeze-ms`）：驱动在 amp 掉到 260 之前每帧还在
  报坐标，但那是谐振衰减尾巴（2753→2633→1845→1474→1040→778→532→386，X 从 76
  跳到 1222）。加这道闸之后，实录里「悬停/抬笔期间输出自行位移」从 **8378 px
  降到 167 px（2%）**，书写段 380 帧逐帧零改动。
- **判「驱动发没发坐标」改用原始坐标变没变**，不再看 amp：amp 是另一条 sysfs
  通道，和坐标帧不保证同步。
- **笔悬停去抖：默认行为不变，把 `--denoise-min` 从 150 抬到 250**：13582 帧
  实录（部署后用户实际使用留下）显示悬停平台 amp0 ≈ **196**、书写 1618~2759，
  而驱动自己的 `pen_amp_min=260` 之下根本不发坐标。150 这个阈值落在悬停平台的
  噪声带里，会让同一段悬停时而丢帧时而不丢；250 与驱动对齐。低通带内逐帧等价
  （2 万步随机游走 A/B 零差异），所以手感不变。
- **新增 `--denoise-snap`（默认 0 = 关）**：打开后「单帧位移 > 阈值」一步到位、
  不做低通。量过它的代价与收益（爬行帧 714/15430 px → 272/1570 px，但大步变回
  瞬时闪跳），**默认不开**——「悬停时大幅抖动」正是最初的抱怨，不拿未验证的
  方案覆盖用户已经用过的那一版。
- **`matepad-autorotate` 从 KScreen 改写到 gsettings**：原来走
  `busctl org.kde.kded5 /modules/kscreen`，GNOME 下 kded5 不在，点了只会打印
  "KScreen daemon not running"。现在读写 `orientation-lock`（false = 自动旋转）。
- **打开 GNOME 屏幕键盘**：`screen-keyboard-enabled` 原来是 false，平板上没有硬件键盘
  时完全没法输入。maliit 接硬件键盘会自动收起，不需要再手工切。
- **自检里的 KDE 检查换成 GTK 前端**：`kcm_matepad_autobright.so` /
  `kcm_matepad_tablet.so` 两个 KCM 已随 systemsettings 一起不存在，自检却还在查，
  每台机器稳定报两条假警告。loa-tabletd 那段也改成说明（它靠 kscreen-doctor，GNOME 下不成立）。
- **补 `/var/lib/loa/powerkey.conf`**：原默认值是 `spectacle -b -f`（KDE 截图工具），
  GNOME 下没有；改成留空并写清怎么恢复。

### 移除

- 包：`systemsettings`、`kde-config-fcitx5`、`kde-cli-tools`（连带 4 个设置条目）。
  **`kdialog` 与 `qml-module-org-kde-qqc2desktopstyle` 必须留** —— 底座 `matepad-dby-w09`
  的 Depends 里有，删了会连带卸载底座、maliit 键盘和 python3-pyqt6（模拟过）。
- desktop：`kcm_trash`、`kbd-layout-viewer5`、`gnome-system-monitor-kde`、`matepad-autorotate`
- 自启动：`matepad-plasmashell-guard`、`matepad-osk-auto`、`matepad-fix-docked-rotation`
  （三个都是 KDE 专用：ksmserver / KWin VirtualKeyboard / kscreen 配置目录）

### 结论

- 自检从 79 通过 / 0 失败 / 9 警告 → **83 通过 / 0 失败 / 1 警告**。
- 剩余 1 条：还没有休眠记录（装好探针后合盖一次就消失，属真实状态）。
- 顺手清掉的三条假警告：亮度「记忆 0%」（自动模式下 last_pct 本来就不读）、
  两个 KDE KCM 缺失、OSD 静音补丁（GNOME 下没有 Plasma 的「色温预览」弹窗）。
  后两条的根因是自检不分环境地查 Plasma 组件——**自检脚本本身要跟着桌面环境一起改**，
  否则每台机器稳定报假红，真问题会被淹掉。
- 摸清的面板清单见 F720 正文：27 个原生面板里，平板上有意义的是 Wi-Fi/蓝牙/显示器/
  电源/声音/键盘/辅助功能/用户/日期时间/关于/外观，Wacom（我们没有 libwacom 条目）、
  打印机、移动网络（这台是 WiFi 版）实质为空。

## [1.4.9] - 2026-11-28

悬停抖动与右下/右上点不动，两条独立的链，都在笔桥解。

### 修复

- **悬停抖动**：面板在弱信号（amp0 300~600）下逐帧 argmax 会跳电极，实录帧间
  单轴位移最大 290 px、二阶差分 p90 = 108 px。加 `--denoise-alpha 0.25` 的 EMA
  （二阶差分 p90 → 16），**只在 amp0 < 900 且未接触时生效**，书写直通不加延迟。
  试过"每帧限步"，会把随机噪声变成匀速摆动、反而更差，别回头用它。
- **右上/右下点不动**：`_edge_lift` 原来按理论半节距（Y = 25.6 px）设阈值，而
  实测死区是 X 24 / **Y 41** px，抬高从未触发 → 横屏下 `stage_x`（= 面板 Y）
  最大只到 2517，屏幕最右 43 px 够不着，正好盖住最大化窗口的关闭按钮。
  改为按实测死区 `--edge-dead-x 24 --edge-dead-y 41`，从离边 2×dead 处按 2 倍
  斜率外推到满量程（X 只在最后 48 px、Y 只在最后 82 px 生效，屏中央恒等）。

### 变更

- `pen-trace` 9 列：`t 压力 amp0 面板原始x 原始y 去抖后x 去抖后y 映射x 映射y`。

### 结论（实测）

- 压力 70~249 的 122 个包孤立率 0%（全是真点击的边沿），所以 `--tip 70` 不产生
  幽灵接触 —— "点不动"不是门限问题，是坐标到不了。
- 悬停抖动的观感指标用**二阶差分**，不要用帧间位移：限步会优化后者、恶化前者。

## [1.4.8] - 2026-11-28

「坐标准了，但点不动」——把 F902 停干净的代价查清了。

### 修复

- **笔的 GATT 订阅改由笔桥自己持有**。`matepad-pen-bluez.py`（F902）除了抢设备，
  还顺手对 HPP 接收特征 `0000fe42-…` 调 `StartNotify`；它一停，笔就一条 0x55
  压力报文都不推。而 HEAD 驱动的笔设备只给 `ABS_X/ABS_Y/BTN_TOOL_PEN`、**没有
  `BTN_TOUCH`**，接触判定全靠这些报文 → 指针能动、点击全哑，且不报错。
  现在 `matepad-pen.py` 新增 `BleNotify`（dbus-python + GLib 主循环，4 s 巡检、
  笔重连自动重订），并在 BLE 静默 >5 s 时退回面板振幅兜底。
- `_probe_monitor` 的 `runuser` 换成 `setpriv`，不再每 3 s 往 journal 灌两行 `pam_unix`。

### 结论（实测，2026-11-28）

- 判据别猜：`hciconfig hci0` 的 `RX bytes/acl` 不涨 + `/dev/shm/pen-trace` 为 0
  = 笔没在推；坐标链路和接触链路是两条独立的路。
- 一次性 `gdbus call StartNotify` 没用：客户端一退，BlueZ 立刻把 CCC 复位，
  订阅必须由长驻进程持有。
- `btmon` 在这台机器上 `*** buffer overflow detected ***` 崩，别再用它验；自建
  HCI 监听（`SOCK_RAW` + `AF_BLUETOOTH`，`bind` 走 libc）能同时看到 TX/RX 的 ATT。

### 手感（同日实录 15 次点击后调）

- `--tip 250 → 70`、`--tip-release 120 → 40`：实录**首包压力只有 54~266**，旧门限
  让轻点要等 1~3 包（14~45 ms）才判按下，28 ms 的点按直接丢。非接触时压力恒 0
  （1720 样本零例外），压到 70 不会造出幽灵接触。
- 新增 **最短保持 40 ms**：最短点按只有 28 ms ≈ 2 包，按下/抬起可能落在同一帧
  两侧被合成器吞掉；只延长已判定的按下，不新增点击。
- 新增 **边缘抬高 `--edge-assist`（默认 1.0）**：笔压在边界电极上质心被截断，
  坐标停在电极中心（X 25 px / Y 25.6 px），最外 2~3 mm 成死区。手指有驱动的
  `edge_fix` 表、笔这条路径没有；桥里在离边半个节点内按 2 倍斜率外推，中央恒等。
- `pen-trace` 扩到 7 列（含面板/映射坐标），边缘死区可以从正常使用里读出来。

## [1.4.7] - 2026-11-28

回应「Ubuntu GNOME 好看但 3.3 GB，Kubuntu 808 MB 但不好看」——先把体积账算清，
再证明「好看」和「小」不是二选一。

### 新增

- **`F719` 外观换皮**：`k72/dist/pkg/aux/dby-theme-orchis` → `/usr/local/sbin/`。
  Orchis（Adwaita 风）+ Papirus 图标 + 顶部面板 + Orchis 壁纸，幂等、无网不动手。
  `--no-icons` 可省 232 MB。已进 `mk-extra.sh` 的 `OVR_EXTRA`，**不自动执行**。

### 结论（实测，2026-11-28）

- **「GNOME 大」是误判**。按 arm64 noble 索引算依赖闭包：
  `gnome-shell + 会话 + 设置 + 文件 + 终端 + gdm3` 最小集 **1058 MiB / 644 包**，
  比 Kubuntu 那份（`Installed-Size` 合计 2085 MiB / 1146 包）**还小一半**。
- GNOME 那份 4009 MiB 的构成：`linux-*` 773（raspi 内核 + intel/nvidia/mellanox/
  marvell 一堆服务器固件）、`libreoffice*` 377、`snapd` 122、`ibus-data` 130、
  `mesa-vulkan` 108、`yaru-theme-icon` 106……**真正的 GNOME 本体只有 63 MiB**。
- 换皮成本：Orchis 全家 7.4 MB，Papirus 232 MB。体积全在图标上，不在主题上。

## [1.4.6] - 2026-11-28

补上 1.4.3 / 1.4.4 漏写的正文，并加一道闸防止再犯。

### 新增

- **`tools/check-changelog.sh` + `make check-changelog`**：每个 git tag 必须在
  `CHANGELOG.md` 里有对应 `## [x.y.z]` 小节，缺则退出 1。已挂进 `make preflight`。
  反向只提示不失败（未打 tag 的进行中版本是正常的）。

### 修复

- **补写 1.4.3 / 1.4.4 两节**：打了 tag 但 CHANGELOG 直接从 1.4.5 跳到 1.4.2，
  事后只能翻 `git log` 考古。这两条都属于「版本有、正文无」。

## [1.4.5] - 2026-11-28

「笔的蓝牙里根本不出现」查到底了：不是笔的问题，也不是配对流程的问题，是三件事叠在一起。

### 新增

- **`tools/pen-bond.py`**：把鸿蒙 `/data/misc/bluedroid/bt_config.conf` 里笔的
  `LE_KEY_PENC` 转成 BlueZ 的 `/var/lib/bluetooth/<adapter>/<mac>/info`。
  两个系统共用同一颗控制器（同一个 MAC），笔是绑在**控制器**上的，但密钥两边各存各的：
  鸿蒙有、BlueZ 空的。BlueZ 就会去配对，而笔认为自己早绑好了 → `unknown key` → 配对失败，
  现象就是"连不上"。搬过来之后首次开机直接 `Paired: yes / Connected: yes`，不经过 SMP。
  `--pull` 走 adb 自己把 conf 拉下来（鸿蒙侧 root，经 /sdcard 中转）。
  字节序**不翻转**：BlueZ 的 `store_ltk_group` 写 `key[0]` 在前，bluedroid 的
  `LE_KEY_PENC` 也是原始 HCI 顺序（`src/adapter.c` 实测）。

### 修复

- **F109 换成常驻版**：底座那份是 oneshot「扫一次、配完就退」，而 BlueZ 根本不替
  HID 外设自动回连（`plugins/policy.c` 的 reconnect 只认 `main.conf` 的
  `ReconnectUUIDs`，默认填 A2DP/HFP）。新版常驻扫描、断开即回到扫描、
  已配对只 `Connect` 不再 `Pair`。
- **删掉 `ConditionPathExists=/etc/matepad/pen-mac`**：那个文件只有 `dby-provision`
  显式收到 `--pen-mac` 才写，出货镜像里没有，于是服务被 systemd 静默跳过
  （journal 只有一行 `skipped because of an unmet condition check`）——这是"笔永远
  不出现"的**真因**。现在脚本按设备名 `M-Pencil` 兜底，不依赖装机参数。
- **已配对的笔绝不再 `Pair()`**：每重配一次就换一把 LTK（实测 `MetricsId 55→57` 时
  `LE_KEY_PENC` 由 `56866a5d…` 变 `50008286…`），换完鸿蒙那份记录一起作废。
- 判断"是否已配对"不能只看 `Device1.Paired`：刚 discover 到设备时该属性还没填（异步），
  会把已配对的笔误判成未配对。补 `os.path.exists(.../info)`。

### 真机实测（2026-11-28 01:04，内核 `7.2.10-dby-w09 #4`）

- 刷完直接 `bluetoothctl info`：`Paired: yes / Bonded: yes / Trusted: yes / Connected: yes`。
- `/dev/shm/pen-trace` 抓到压力包，第 2 列出现 351 / 435 / 492 / 509 / 570 ——
  BLE HID report 0x55 的整条链路（连接加密 → 通知 → 解码）是通的。
- 输入设备：`DBY-W09 M-Pencil`（内核笔节点）+ `M-Pencil Mouse` / `M-Pencil Keyboard`
  （笔的 HID 描述符里 report 0x01/0x02 那两个，按设计存在）。

## [1.4.4] - 2026-11-28

2026-11-28 00:12 把 `785bf080`（新内核 + 带 DP dai-link 的 dtb）铺到卡上并实测通过。
顺带发现 U-Boot 的兜底槽一直是空的。

### 变更

- **`card-fingerprint.py`**：`1555d184` / `5a9b55eb` 的判读由「本地产物、从未上机」改为
  「2026-11-28 起已在设备上」；`2b25bebe` 改注「退居 A 槽」。
- **F717 evidence 补刷入实测**：uname `7.2.10-dby-w09 #4`（无 `+` 后缀）、
  内屏 `card1-DSI-1` 1600x2560 enabled、触摸 0038「drop isolated single node」实时生效、
  内核 errors/failed 为 0、`dby-selfcheck --full` **87 通过 / 0 失败 / 3 警告**、
  四路麦 / 后摄 / 闪光灯回环全 OK。DP 无硬件，仍未验。

### 修复

- **A 槽兜底从来没生效过**（F8xx 加 pitfall）：U-Boot env 里写着
  `run boot_main || run boot_a`，但卡上只有 `dby-w09-kubuntu.itb`，
  `dby-w09-kubuntu-a.itb` 不存在 —— 那句兜底永远不可能成功，菜单里的「slot A」
  也是死选项。刷内核时必须同时把旧 itb 复制成 `-a.itb`（这次已补，另留 `.bak-1124`）。
  **env 里写了的路径，卡上必须真有那个文件；判据是 `ls` 卡根目录，不是读 env。**

## [1.4.3] - 2026-11-27

### 变更

- **`tools/card-fingerprint.py` 登记新产物指纹**：`1555d184`（kernel，53,324,288 B，
  版本串 `7.2.10-dby-w09` 无 `+`，2026-11-27 23:34 从 `26dec8a` 树编出），
  以及把 `5a9b55eb` 的说明从「从未刷进设备」修正为「设备卡上那份 itb 里没有它」
  —— 避免把「本地产物」和「设备状态」混为一谈。

## [1.4.2] - 2026-11-27

同一轮工作收尾：把"设备到底在跑什么"变成一条命令，并把两个反复吃人的构建坑堵掉。

### 新增

- **`tools/card-fingerprint.py`**：从设备卡上的 `.itb` 里拆出 kernel 与 fdt，报 sha +
  已知基线判读。仓库里有三样东西都叫"内核状态"——源码 HEAD、补丁集的 tree 对象、
  **设备卡上 itb 里的 kernel+fdt**。只有第三个是真的。用法：
  `python3 tools/card-fingerprint.py --from-device` 或传 itb 路径。
- **VERIFICATION.md 新增「复现性的边界」**：哪些产物能逐字节对上（配置 / tree 对象 /
  dtb），哪些不能（Image / rootfs 镜像），以及 Image 为什么"有条件"。

### 修复

- **`rebuild.sh` 的并行度不再取 `nproc`**：编 `fs/f2fs/data.c`、`drivers/dma/pl330.c`
  这种大文件时单个 cc1 吃 1.5–2 GB，14 GB / 16 核的机器 `-j16` 在峰值会把 gcc 压死，
  症状是 `internal compiler error: Segmentation fault`，看着像代码有问题。改成按
  「每 job 约 2 GB」估、受核数封顶，可用 `JOBS=N` 覆盖。

### 真机实测结论（写进 F717）

- 设备卡上 `dby-w09-kubuntu.itb`（`788b5c46…`，11-24 01:38:59）里的 kernel 解压后是
  **`2b25bebe…` / 53,250,560 B，与基线逐字节相同** —— 推断闭环，不是推测。
- 但那份 itb 的 fdt 是 `1fd0d819…`，**缺** `displayport-dai-link` / `mm3-dai-link`。
  带这两个节点的 `5a9b55eb…` 出自 01:53:22 那份重打包产物，**从未刷进设备**。
  ⇒ DP 音频的 dai-link 到现在也没上过设备。

## [1.4.1] - 2026-11-27

一句话：「Image 应该等于 `2b25bebe`」这个期望是错的，而且错得很隐蔽 —— 它花掉了一整轮
排查。同时清磁盘时差点把 7.0 时代的移植驱动唯一副本当成上游解包删掉。

### 修正

- **F717 的复现判据去掉 Image 一项。** 基线 `2b25bebe` 是 2026-11-24 01:38 从 `6e7f5ae`
  编的（版本串里 `#101` 与 `Tue Nov 24 01:38:18 CST 2026` 为证），而 `26dec8a` 是
  `6e7f5ae` 的**后代**，中间隔着 3 个触摸提交与 ICE/FBE/f2fs vendor 那 1341 行。
  两者相差 73,728 字节，分布正好卡在零填充边界上：`.text` +4 KiB、`.rodata` +64 KiB。
  **配置不是差异来源** —— 两个 Image 抽出的 IKCONFIG 各 12,192 行、零差异。
  可复现的只有三件：配置、补丁集（git tree 对象）、板级 dtb。

### 修复

- **版本串末尾那个 `+`**。`scripts/setlocalversion` 见脏树就加，而打完 38 个补丁的树
  必然是脏的。它会让内核去 `/lib/firmware/7.2.10-dby-w09+/` 搜固件。
  正解是 **`export LOCALVERSION=`（空值）** —— 变量"已设置"就跳过算 scm 版本那条分支，
  而 `-dby-w09` 来自 `auto.conf` 的 `CONFIG_LOCALVERSION`、不受影响。
  （先试过 `.scmversion` 空文件——内核文档常提的覆盖点，但在这条路径上读不到，
  加了照样带 `+`，为验它白编一轮 25 分钟。已记录在 F717。）
- **`26dec8a` 把 `auto.conf` 的生成规则改成了 `$(Q)true`，于是「make 空转」与
  「改配置不生效」是同一个洞**。只要 `.config` 比 `auto.conf` 新，那条规则就反复触发
  却永不产出文件：make 占 12% CPU 空转、没有 cc1/ld 子进程、`.o` 数量一动不动。
  `rebuild.sh` 现在 olddefconfig 之后做实质比较（`auto.conf` 的值不带引号），
  一致就 touch，不一致直接非零退出要求清空 `build/` 重编。**这才是「换配置必须全量编」
  那句老规矩的真正原因。**

### 新增

- **`legacy/linux-7.0/`（156 KB）**：7.0 时代 10 个移植文件的存档 —— 板级 dts + 4 个
  dtsi、面板驱动、触摸驱动、电量计、背光。这些在 `~/src/matepad-linux-7.0` 里是唯一副本，
  而那棵树**没有任何本地修改的痕迹**（与官方 tar 的 93,030 条逐字节相同，只多这 10 个），
  所以看起来就像"解包后忘了删"，随时可能被清理掉。附 README 说明每个文件后来被 7.2.10
  的哪个实现取代（`huawei-thp-lite.c` → `novatek-n9z-*.c`、`panel-huawei-dby-w09.c` →
  `panel-novatek-nt36523.c`、`matepad-fg.c` → `dby-fg-readonly.c`、`rt8555_bl.c` 逐字节未变）。

### 教训（写进 ARCHITECTURE 律五）

判断一棵源码树能不能删，不能看「有没有 git」「像不像上游」，只能看「与官方包差哪几条」。
**干净恰恰是危险信号** —— 干净意味着删掉不会有任何报错，也没人会立刻发现丢了东西。

## [1.4.0] - 2026-11-27

把闸 2（出包期对账）真正接上，然后让它自己去审 11-27 这个镜像。第一次跑就捞出
A 5 条 / B 32 条 / C 27 条 —— 全部是此前没有任何检查会发现的东西。

### 新增

- **F718 · 闸 2 镜像对账**（`tools/gate2-image.py`）。只读 `tar -t` 清单，不解包，
  30 秒跑完 116,561 条目，三类判据：
  - **A 登记了但镜像里没有** —— 包没进去，或 DROP 掉多了；
  - **B 镜像里有但账外** —— 我们自有目录下、catalog 查不到的文件；
  - **C 废弃实现的路径还在** —— DROP 没生效。
- `tools/residue.py`：从 `status = "deprecated"` 的条目导出待清理路径，
  让清单变成**生成物**而不是又一份手写表。
- `dist/pkg/purge-residue.sh`：按清单清 rootfs，带 `--dry-run`，**清完再扫一遍自证**
  （还有剩就非零退出）。在假 rootfs 上验过：命中 3 条、canary 文件原样保留。
- `make gate2` / `gate2-report` / `residue`；`preflight` 改为 `check + gate2-report + check-dts`。

### 修复（都是闸 2 查出来的）

- **8 条路径记错了**（5 条根本不存在 + 3 条记错目录）：
  F205 的 `dby-osd-mute.service`、F501 的 `81-matepad-system-card.rules`、F618 的
  `modules-load.d/matepad.conf`、F705 的 `xdg/autostart/*.desktop`、F901 的
  `linux70-touch.sh` 都不存在；F502 的 `dby-mnt` 在 `bin` 不在 `sbin`、F503 的
  `dby-keys` 反过来、F714 把 `matepad-brightness` 记在 `bin`（它属于 F405 的 `sbin`）。
  登记册记的不是实机，此前没有任何东西核过。
- **顺带修掉判据自己的 bug**：第一版按「最后一段没有点 = 目录」分类，把无扩展名的
  可执行文件当成目录，A 段因此对它们永不报警。改成「存在性由 tar 清单说了算」后，
  上面那 3 条目录错误才浮出来。
- **F902 拆错的那条**：`matepad-pen-pair` 一直被标成「废弃」，但镜像实测它**是 enabled
  的**（`bluetooth.target.wants` 有真实软链），笔能自动回连靠的就是它。拆成
  F902（`pen-bluez`，确实 disabled）+ **F109**（`pen-pair`，conditional，被
  `/etc/matepad/pen-mac` 挡住）。
- **F917 新增**：7 个纯垃圾（根目录的 `dby-check-ice.sh`、`matepad-camera.orig`、
  两个 `.ubuntu` 备份、三个 `__pycache__/*.pyc`，其中一个名字都是坏的
  `matepad-cameracpython-312.pyc`）。
- **32 个账外文件全部登记**（F617 的 linux-boot 载荷 7 个、F207 的 libcamera 二进制 2 个、
  F407 的 hexagonrpcd、F401/F405 的 `etc/matepad/*.conf`、F605 的兼容软链、
  F911 的 11 个调试入口、F917 的 7 个垃圾）。**它们一个都不在 deb 里** ——
  `dpkg-deb -c` 逐个核过，所以 `mk-extra` 的 DROP 永远清不掉：镜像是从快照树打的。

### 已知

- 当前镜像 A=0、B=0、**C=27**（F902/F903/F904/F907/F914/F917）。`make gate2` 会红，
  `preflight` 用 `gate2-report` 只报告 —— 红着不隐藏，但要出包必须看到 0。

## [1.3.0] - 2026-11-27

把内核那 6,200 行自研从 `.git` 里导出来，做成能从 pristine 精确重建的 38 个补丁，
并第一次给出「源码 → 产物」两段都可复现的证据。

### 新增

- **F717 · 内核补丁集（38 个）**：此前完全没登记。`patches/` 里只有 0001–0017，其中
  0016/0017 还是 MT5727 与 DP 音频的**三分之一**（缺 dby-chg 980 行、lpass-tx-macro、
  q6asm-dai、q6routing）。现在：
  - 0018–0027 十个自研功能提交（触摸 2,653 行、充电 3,117 行、背光、psci、
    CMDLINE_EXTEND、四路麦+DP 音频、摄像头、venus、PCIe、glink）；
  - 0028–0033 上游 0016–0021 的六个**原始**补丁（不是压成一个提交）；
  - 0034–0039 设备上跑出来之后的六个触摸/充电修正；
  - 0040 ICE（UFS 内联加密，22 文件 +1,341/−58）；
  - 0016/0017 留空不复用，旧文件移入 `patches/superseded/`。
- `dist/patches/verify-repro.sh`：建 pristine worktree → 打 38 个补丁 → 用
  `git write-tree` 比对 `26dec8a^{tree}`。15 秒，判据是 tree 对象相等。

### 修复

- **`rebuild.sh` 重写**。旧版三个问题：
  1. 第 1 步 `rm -rf linux-7.2.10` 会删掉 21 个提交的 git 历史（那是补丁集该长什么样的
     唯一证据）；现在用 `git worktree add` 到 `.rebuild-tree`，原树不动。
  2. 第 4 步把 rt8555 背光当树外文件硬装、第 5.5 步再打 `dist/patches/` 四个补丁 +
     `apply-72.py` —— 这些改动现在完整存在于 0020/0021/0024/0025/0027，再打一遍会
     `Reversed (or previously applied) patch detected`，`set -eu` 下脚本直接死。
     两段已删除。
  3. 熔断理由从「补丁不全」改为「别删历史」，并且熔断本身不再需要（不再删树）。
- **`upstream-sha256.json` 差点被我改错**：一度按 git blob 重算，得出
  `linux-event-codes.h` 不符 —— 那个文件在上游本来就是**符号链接**
  （`-> ../../uapi/linux/input-event-codes.h`），`build-board-dtb.py` 用 `read_bytes()`
  读，跟随软链取的是目标内容。按 git blob 算等于把链接文本当内容，会把 31 个正确条目
  全部弄错。已回滚，只在 README 记下这个读法差异。

### 已知（新发现，未修）

- `sm8250.dtsi` 的上游清单值 `7079e8fc` 含 `26dec8a` 加的 `ice` 节点，所以它记录的
  不是「上游原状」而是「上游 + 我们对 dtsi 的必要增量」。这是**有意**的（板级 dts 里
  `&ice { status="okay" }` 是启用的），但读清单的人容易误以为 32 个文件全是原样。
  已在 `dts/README.md` 与 F717 的坑里写明。
- `verify/pkg/kernel/dby-w09.itb`（11-25）里的 fdt 是无 DP 的 1,087 节点版本，
  与设备上跑的那份（`5a9b55eb`）不同代。那是 verify 工作区，不参与部署，暂不处理。

### 校验

- pristine + 38 补丁 → tree `087620d5…` == `26dec8a^{tree}`；
- 该树构建的 `dby-w09.dtb` = `5a9b55eb…`，与 11-24 `dby-w09-dp-audio` itb 里拆出的
  fdt **逐字节相同**（1,094 节点、DP 在、`crypto@1d90000 status=okay`）；
- 0001–0015 单独验证能还原 `3cefc60`（11 文件逐字节，15 个补丁 0 失败）；
- 0028–0033 单独验证等于 `6fdab1d`（10 文件逐字节，6 个补丁 0 失败）；
- `SKIP_BUILD=1 rebuild.sh` 全流程通过（含 olddefconfig 与 dtb 构建）；
- `make preflight` → 99 项 0 警告。

### 事故记录

- 我重写 `rebuild.sh` 时自己加了 `rm -rf "$KBUILD"`（原脚本没有），把 `k72/build/`
  连同 `arch/arm64/boot/Image` 一起清空。Image 已从 11-24 `dby-w09-dp-audio` itb 里
  拆回（sha `2b25bebe`，就是设备上跑的那份），`.o` 等编译产物需重编恢复
  （`bash rebuild.sh`，约 30 分钟）。脚本里那句已删，并写明原因。

## [1.2.0] - 2026-11-27

把板级 dts 从「两份 + 比对」改成「单份 + 软链」，并顺这条线往下游多堵了一层
「产物比源旧」。

### 变更

- **板级设备树合并为单份。** 构建树的 `dts/` 现在是指向本仓库 `dts/` 的相对
  软链（`../dby-w09-port/dts`），物理上只有一个文件（`stat` inode 相同）。
  `build-board-dtb.py` **一行未改** —— 它校验的是叶子文件是不是符号链接，
  目录级软链不影响那个判断。
  上一版是「仓库一份 + 构建树一份 + `make check-dts` 逐字节比对」。比对能查出
  漂移，软链让漂移不可能发生；代价只是断链时构建会硬失败（明确，不静默）。
- `tools/sync-dts.sh` → `tools/link-dts.sh`（幂等建链；对「真实目录」拒绝动手，
  要求先 `diff -rq` 确认没有没搬走的东西）。
- `make sync-dts` → `make link-dts`；新增 `make sums-dts`。
- `check-dts.sh` 从「逐字节比对两份」改为查五件事：构建树是软链且解析到本仓库 /
  `SHA256SUMS` 自校验 / 未 include `dp-links` / 无私有内存布局混入 / 待部署产物
  来自当前源。
- 构建树的 `upstream-sha256.json`、`NOTICE`、`provenance.md` 一并收进仓库
  `dts/`（前两个是**构建输入**，按律五必须在版本控制里）；废弃的
  `dby-w09-usbdp.dtsi` 移入 `dts/legacy/` 并在 README 注明不许 include。
- `dts/README.md` 合并为一个文件：前半是单份机制与四道闸，后半附录保留原
  构建树 README（内存布局准备、离线构建流程、私有输入说明）。

### 新增

- **F716 · dtb 产物溯源与部署闸**：`dist/pkg/check-dtb-current.sh`，`deploy.sh`
  部署前强制调用。三查（产物有 `build-info.json` / dtb 文件 sha 与其记录的
  `dtb_sha256` 相符 / 记录的 `board_sha256` 等于当前 dts 的 sha）+ 一条结构抽查
  （源含 DP 时产物必须有 `displayport-dai-link`）。要硬上必须显式
  `--force-stale-dtb`。

### 修复

- **`private/dtb-current/dby-w09.dtb` 是 11-20 的产物，完全没有 DP。**
  1,074 节点，`redriver`/`fsa4480`/`mm3-dai-link`/`mdss_dp` 全为 0；而当前源码
  构建是 1,094 节点、DP 齐全。`deploy.sh` 默认就取这个文件，它的 md5 校验只证明
  「字节能从主机搬到卡上」，证明不了「搬的是新的」。已换成当前构建产物
  （`dtb_sha256 5a9b55eb…`）并附 `build-info.json`，旧件留作
  `dby-w09.dtb.bak-nodp-1120`。
- 同一条线上还看到：`verify/pkg/kernel/dby-w09.itb`（11-25）里的 fdt 是无 DP 的
  1,087 节点版本，而 11-24 01:53 的 `dby-w09-dp-audio` itb 里的 fdt
  （sha `5a9b55eb`）与当天构建**逐字节相同**。工作区同时躺着两代 itb，靠文件名
  分辨。暂未处理（那是 verify 工作区，不参与部署），已记入 F716 的坑。

### 校验

- `make preflight` → 98 项 0 警告 + dts 五项全 OK。
- 合并后空目录重跑构建 → `dtb_sha256 5a9b55eb…`，与合并前**逐字节相同**；
  `cpp.stderr` 空、`dtc` 0 error / 36 条既有风格警告、1,094 节点。
- `make coverage` → 279 文件 / 已登记 279 / 账外 0 / 100.0%。
- 坏状态逐个验过均 FAIL 退出 1：构建树是真实目录 / 软链指向别处 / 缺目录 /
  `SHA256SUMS` 不符 / include `dp-links` / 旧 dtb 配新 info / 源改了没重做 dtb /
  缺 `build-info`。

## [1.1.1] - 2026-11-27

关闭 N2，并给「装层用的 payload 目录」补一道对账闸。

### 修复

- **N2 · U-Boot `dby-recovery.sh` 的 43 行未提交**：`verify` 子命令（三层判据：
  分区 sha256 / 重启看菜单 / `/proc/device-tree/chosen/u-boot,bootconf`）从 11-26
  起只活在工作区，clone 一次就没了。已提交为 `b87f476`，`sh -n` 语法检查通过。
  F805 的「坑」与「证据」同步改写，不再是「未提交」状态。
- **`dist/pkg/payload/debs` 落后 22 个版本（静默装旧层）**：里面是
  `dby-w09-extra **-31**`，而 `out/` 与 11-27 那个镜像里是 **-53**。payload 是
  「App 给全新卡装移植层」时 `dpkg -i` 的源，装上去一切正常，只是笔不对 ——
  **-34 及更早的 extra 会把 `pen.py` 覆盖成开发层版本**。
  已刷新为 -53，并新增 `dist/pkg/check-payload.sh`（`--fix` 一键同步），
  **已实测**：故意放旧版会 FAIL 退出 1，`--fix` 后 PASS。

### 变更

- 欠账表去掉「U-Boot 未提交」，并在表下记明本轮关闭的两条。

## [1.1.0] - 2026-11-27

修掉第一代里唯一一条「下次构建就丢功能」的活口，并给它加了闸。

### 修复

- **板级 dts 双份漂移（严重，静默）**：
  `build-board-dtb.py` 写死读 `dby-w09-kernel-main/dts/sm8250-huawei-dby-w09.dts`，
  而那个目录**没有 git**；git 收的是 `private/dtbbuild-ice10/board.dts` ——
  构建输出目录里被手改过的副本。两份差 69 行，差的正好是 DP：
  `#include "dby-w09-dp.dtsi"`、USB-C 的 `port@1`(SS)/`port@2`(SBU)、
  `mm3-dai-link`、`displayport-dai-link`、`&q6asmdai dai@2`。
  ⇒ 那时重跑一次构建，USB-C 出图与 DP 音频**静默消失**，`dtc` 不报错，
  `upstream-sha256.json` 也不校验 dts 自己。
  已把 DP 合回真正的构建源（逐字节等于 11-24 那份手改副本），并把两份源码收进本仓库 `dts/`。
- **构建脚本不拷私有 include**：`build-board-dtb.py` 原先只往输出目录拷 `board.dts`
  与 `dby-memory-private.dtsi`，不拷 `dby-w09-dp.dtsi` ⇒ 换干净输出目录时
  `cpp` 直接报找不到 include。已改为**显式白名单**复制（不用 glob，
  防止把会关内屏的 `dby-w09-dp-links.dtsi` 带进来），并把私有 include 的 sha256
  记进 `build-info.json`。

### 新增

- **`dts/`**：板级设备树规范副本（`sm8250-huawei-dby-w09.dts` 69,448 B、
  `dby-w09-dp.dtsi` 2,807 B），加 `dts/README.md` 说明为什么它俩必须在 git 里、
  以及为什么 `dby-w09-dp-links.dtsi` 故意不收。
- **`tools/sync-dts.sh`**：仓库 → 构建树单向同步，顺带重写 `dts/SHA256SUMS`。
- **`tools/check-dts.sh`**：逐字节比对，漂移退出 1，并额外拦「主文件 include 了
  `dby-w09-dp-links.dtsi`」这一条致命残留。已实测：故意改一个字节能抓到，
  `sync-dts` 能修回。
- **`make preflight`**（check + check-dts）、`make sync-dts`、`make check-dts`。
- **F715 · 板级设备树（构建输入本体）**：此前 92 个自研节点、66 KB 的**单一最重要源码
  完全没被登记过**，所有审计都只登记它"生出来"的功能，没登记它自己。
- **`LICENSES/BSD-3-Clause.txt`**：板级 dts 头部是 `GPL-2.0-only AND BSD-3-Clause`。

### 变更

- `docs/ARCHITECTURE.md`：四律 → **五律**，新增「律五：构建输入必须在版本控制里」；
  三道闸的闸 2 加「板级 dts 漂移」；欠账表从 5 条补到 9 条（补上内核自研 6,200 行
  不在 `patches/`、补丁编号与上游撞车、U-Boot `dby-recovery.sh` 43 行未提交、
  探针失败路径未验）。
- F307 的落点与证据改为指向仓库 `dts/dby-w09-dp.dtsi`，并补一条「别与
  `dby-w09-dp-links.dtsi` 混淆」的坑。

### 校验

- `make check`：97 项，0 警告。
- `make coverage`：包内文件 279 ｜ 已登记 279 ｜ 账外 0 ｜ 100.0%。
- 空目录重跑板级 dts 构建：`cpp.stderr` 为空、`dtc` **0 error** / 36 条既有风格警告、
  1,094 个节点；与 11-23 那份 DP dtb 逐节点比对，唯一实质差异是后者多了一条
  `phy → mdss_dp` 反向边（即后来被拆出去的 `dp-links`，会关内屏）。

## [1.0.0] - 2026-11-27

第一代。把此前散在 `dist/` 六份报告、`PARITY.md`、`PORT-MATRIX`、`PORT-AUDIT` v1/v2
里的移植功能，收敛成一份带编号、可检索、可校验的登记册。

### 新增

- **96 个功能编号**（`F101`–`F914`），九组划分：显示与输入、音频与影像、连接与外设、
  电源与传感器、存储与数据、系统可靠性、桌面集成、引导层、残留与调试。
- **每条记录统一四段**：怎么生效 / 怎么用 / 怎么验 / 坑。缺一段则 `make check` 失败。
- **归属四档**：A 自研（71）、B 参考改写（12）、C 第三方源码（1）、
  D 第三方二进制无源（12）。D 档是新增的一档，此前一直被误归入"第三方"。
- **包内 279 个文件 100% 有归属**：`tools/coverage.py` 做双向对账，账外 0。
- **`docs/BY-PATH.md`**：路径 → 编号反查表。排障时手上通常只有一个路径，这张表是第一入口。
- **`docs/ADJUDICATIONS.md`**：重复实现判定表，逐条给出"哪个在跑、另一个为什么还在包里"。
- **`docs/TROUBLESHOOTING.md`**：18 类真实现象，每类给「先看这条」命令 + 对号入座。
- **`tools/gen.py`**：标准库实现，做一致性校验并生成全部索引页。

### 首次登记进账的历史欠账

这些不是新功能，是此前从未被写下来的东西：

- **U-Boot 整层（F801–F806）**：bootargs 是内核命令行唯一来源、A/B 槽、bootmenu、
  fastboot 救砖、recovery 留底与 verify、回鸿蒙清 BCB。此前的所有审计都漏了这一层。
- **系统可靠性（F601–F619）**：首启、自修复、自检、看门狗、安全模式、USB 救援、
  启动打点、顺序编排、单元修补。此前只当"基础设施"，从不登记。
- **桌面集成（F701–F714）**：自动旋转、平板模式、屏键盘、键盘检测、托盘重排、
  KDE 配置、护眼、手电筒、DP 恢复。
- **平台与发行机制（F615–F619）**：软件源与信任链、实时调度权限、固件导出与内核应用、
  预检回执、包内簿记。这些不登记就永远说不清"为什么装了却没生效"。
- **残留（F901–F914）**：安卓触摸桥、底座两套笔实现、旧 UCM、nt36523-thp 残留、
  键盘三件套、`-P input` 覆盖、旧扬声器 lua、pcm0p drop-in、loa-tabletd 自启链。

### 已判定（重复实现）

| 残留 | 现行 | 判据 |
|:--|:--|:--|
| F901 安卓触摸桥 | F103 N9Z 驱动 | 被 `ConditionPathExists=/dev/thp` 挡住（内核无 /dev/thp） |
| F902 底座两套笔实现 | F104 matepad-pen | 争同一个 hidraw，且不在 dby-repair 期望清单内 |
| F903 底座旧 UCM | F203 DBY-W09 UCM | dts `model = "DBY-W09"`，旧 UCM 永不命中 |
| F904 nt36523-thp modprobe | F103 | 模块已不存在 |
| F905 键盘三件套 | F703/F704/F104 | 在 `mk-extra.sh` 的 DROP 表内 |
| F906 `-P input` 覆盖 | F302/F104 | 在 DROP 表内；加回则笔点不动 |
| F907 旧扬声器 lua | F201 | 在 DROP 表内 |
| F908 pcm0p drop-in | F201 | 回放已改为 PCM1 |
| F909 loa-tabletd 自启链 | F702 | 用户要求改为设置面板勾选 |
| F912 旧 DP dtsi | F307 | board.dts 注释明确 "still NOT included" |
| F913 DP 连线加强 | — | 文件头自述 "NOT INCLUDED" |

### 已知问题

- `F409` 的 `ppd-driver-qcom.c` 来自 CoWave，许可见 [NOTICE.md](NOTICE.md)。
- 闸 2（出包期双向对账）、闸 3（探针）尚未接入构建脚本；`probes/` 目前只有少数几个真实探针。
- `distro profile` 还是纸面设计，换发行版仍需手工对差异。
- 归属 A/B 在少数条目上边界模糊，需逐条复核。
