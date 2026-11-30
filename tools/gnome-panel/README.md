# GNOME 电源面板里的「电池保养 ▸ 充电上限」

对应登记项 [`F721`](../../docs/features/F721.md)。`pkg/` 里那份补丁版
`/usr/bin/gnome-control-center`（md5 `fab0fa2e`）就是从这里打出来的。

## 为什么是改源码，不是插件

`gnome-control-center` 46 没有第三方面板机制：`X-GNOME-Settings-Panel` 从 44 起
只是应用菜单分类，external panel 的加载代码已经删了。要真出现在「设置」里，只能
把面板编进单文件里。曾试过新增一个「MatePad」独立栏把配对和充电上限放在一起，
现已放弃该方案。现在是**改现有的电源面板**，在电池分组下加一个下拉，不新增任何栏。

## 重建步骤（在设备上做，arm64 原生编译）

```sh
# 1. 源码源（一次性；只加 deb-src，不动现有源）
cat | sudo tee /etc/apt/sources.list.d/ubuntu-ports-src.sources <<'EOF'
Types: deb-src
URIs: http://mirrors.huaweicloud.com/ubuntu-ports
Suites: noble noble-updates noble-security
Components: main universe
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF
sudo apt-get update
sudo apt-get build-dep -y gnome-control-center

# 2. 取源码
mkdir -p ~/gcc-src && cd ~/gcc-src && apt-get source gnome-control-center

# 3. 打补丁（幂等，可重跑）
cd ~/gcc-src/gnome-control-center-46.7
cp panels/power/cc-power-panel.c /tmp/cc-power-panel.c.orig
cp panels/power/cc-power-panel.ui /tmp/cc-power-panel.ui.orig
python3 <本仓库>/tools/gnome-panel/patch-power.py

# 4. 配置 + 编译
#    ⚠ -Dc_args 里的引号会被 meson 的 shell 解析吃掉，SSHD_SERVICE 那两个宏
#      必须写进顶层 meson.build 的 add_project_arguments（见下）
meson setup build --prefix=/usr --buildtype=release \
  -Dlocation-services=enabled -Dprivileged_group=sudo -Dwhoopsie=true \
  -Ddocumentation=false -Dtests=false -Dmalcontent=true \
  -Ddistributor_logo=/usr/share/pixmaps/ubuntu-logo-text.png \
  -Ddark_mode_distributor_logo=/usr/share/pixmaps/ubuntu-logo-text-dark.png
ninja -C build -j6

# 5. 装（会校验 /root/gnome-control-center.stock 是不是真原版 00154d42）
sh <本仓库>/tools/gnome-panel/deploy.sh
```

顶层 `meson.build` 里要补（Ubuntu 的 remote-login 面板要这两个宏）：

```meson
add_project_arguments(
  '-DSSHD_SERVICE="ssh.service"',
  '-DSSHD_SOCKET="ssh.socket"',
  language: 'c',
)
```

## 两个坑

- **头文件**：面板代码里写 `#include <shell/cc-panel.h>`，相对路径编不过。
- **备份必须是原版**：`deploy.sh` / `rollback.sh` 都比对原版 md5 `00154d42`，
  不符就拒跑。曾经因为只判「备份文件存在」，把上一版编出来的二进制当原版存下来，
  回滚等于从一个改过的版本换到另一个改过的版本 —— 看着成功，其实没回滚。
  原版 deb 在设备的 `/root/gnome-control-center_46.7-0ubuntu0.24.04.6_arm64.deb`。

## 进包

编好的二进制存在 `dist/matepad-panel/gnome-control-center`，由 `pkg/mk-extra.sh`
的 `OVR_EXTRA` 一行放进 `/usr/share/dby-w09-extra/overrides/usr/bin/` 并登记进
postinst 的 `apply_overrides()`；`DEBIAN/triggers` 里另有
`interest-noawait /usr/bin/gnome-control-center`，apt 升级 g-c-c 后触发器会把它盖回来。
**不要**直接塞进 deb 的 `usr/bin` —— dpkg 会判文件冲突。
