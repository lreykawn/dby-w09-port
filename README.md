# dby-w09-port

```
Copyright (C) 2026 The dby-w09 Project
SPDX-License-Identifier: GPL-2.0-only
```

![catalog](https://img.shields.io/badge/catalog-TOML-8957e5?style=flat-square)
![gates](https://img.shields.io/badge/gates-3-d29922?style=flat-square)
![license](https://img.shields.io/badge/license-GPL--2.0--only-blue?style=flat-square)

华为 MatePad 11（`DBY-W09`，SM8250）运行 Linux 的移植登记册。内容包括每个功能的路径、归属、状态与验证方式，唯一一份板级 dts，以及三道可自动执行的校验。

本仓库不包含驱动，驱动在 `dby-w09-kernel`；也不包含 systemd 单元，单元在 `dby-w09-services`。仓库共 195 个文件，登记 108 项功能。这里维护的是每个落点的归属，以及新增功能时不影响既有功能的约束。

## 目录

- [路径归属](#路径归属)
- [三层校验](#三层校验)
- [feature 结构](#feature-结构)
- [状态与归属](#状态与归属)
- [快速开始](#快速开始)
- [板级 dts](#板级-dts)
- [参与贡献](#参与贡献)
- [安全模型](#安全模型)
- [许可](#许可)
- [归属与致谢](#归属与致谢)
- [相关项目](#相关项目)

## 路径归属

问题在于同一路径的写入权没有仲裁机制。

同一个 `/usr/local/sbin/foo` 被两个包写入、两个服务调用，最终生效者取决于安装顺序，修改 A 处后读到的是 B 处。镜像中还可能存在三个月前已被取代的旧实现，`sha256sum -c` 不会报告错误，因为该校验只能发现缺失与变更，无法发现多余文件。

机制为每个落点只允许一个 owner，不一致时构建失败。

分层与冲突规则为先命中先胜：

| 层 | 内容 | 允许写入 |
|:--:|:--|:--|
| L0 | 官方 rootfs（Ubuntu 24.04） | 不写入 |
| L1 | 发行版适配包 | 仅保证基础系统可安装、可启动 |
| L2 | `dby-w09-extra` | 移植功能主体 |
| L3 | `layer/` 静态落点 | 包不便于携带的文件：UCM、polkit、desktop、图标（落点在构建侧，本仓库只登记） |
| L4 | 首启层 | 只执行一次，必须是 L2 的子集 |
| L5 | 用户态运行时 | 仅写 `/run`、`/var/lib`、用户目录 |

其中代价最高的是以下两条规则：

- 修改他人提供的文件时，只允许使用 drop-in 或 wrapper，不直接编辑文件。systemd 通过 `.d/xxx.conf` 覆盖 `ExecStart=`，第三方二进制使用 `PATH` 前置 wrapper，udev 规则追加更大编号。这样发行版包升级时不会冲突，`dpkg -V` 保持干净。
- 构建输入必须在版本控制内。指构建实际读取的那一份，而不是他人维护的源码仓库。

## 三层校验

```
gate 1 · 构建期（秒级）  make check
  ├ id / 字段 / 枚举完整性
  ├ 同一真实路径被两个 feature 声明 → 报错
  ├ 每个 feature 有 verify；deprecated / conditional 必须有 replaced_by
  └ debug 类数量不超阈值

gate 2 · 出包期（分钟级）  make gate2
  ├ 镜像树 ↔ catalog 双向核对：登记了但镜像没有 → FAIL；镜像有但未登记 → FAIL
  ├ 废弃实现的路径仍存在 → FAIL
  ├ 构建树的 dts/ 不是指向本仓库的软链 → FAIL
  └ 待部署 dtb 非当前源构建：build-info.json 的 board_sha256 ≠ 当前 dts → FAIL

gate 3 · 真机期（probes/）
  └ 每个功能一个探针，输出 PASS / FAIL / SKIP，汇总为一张表
```

gate 2 的核心判据是多余文件同样视为失败。`sha256sum -c` 只能发现缺失与变更，而多余的旧实现是长期难以察觉的一类问题。首次实跑于 2026-11-27，扫描 116,562 条目，耗时 30 秒，查出三类问题：

| 段 | 判据 | 结果 |
|:--:|:--|:--|
| A | 已登记但镜像中不存在 | 5 条，登记的路径本身不存在，此前无任何检查覆盖 |
| B | 镜像中存在但未登记 | 32 条，位于自有目录，任何 feature 均未声明，其中 7 条为无用文件 |
| C | 废弃实现的路径仍存在 | 27 条 |

B 段的 32 个文件均不在 deb 包内，因此 DROP 表无法覆盖它们，这也是「包层已处理、镜像中仍存在」反复出现的原因。解决方式不是增加手工清单，而是将清单改为生成物：`make residue` 从 catalog 导出。

## feature 结构

`catalog/*.toml` 中每个功能一个 `[[feature]]` 块。

```toml
[[feature]]
id = "F101"
name = "显示面板与三档刷新率"
group = "F1"
owner = "B"
status = "active"
layer = ["kernel", "dts"]
paths = [
  "kernel: drivers/gpu/drm/panel/panel-novatek-nt36523.c",
  "kernel: panel-novatek-nt36523.c 内联四套 DDIC 变体表，按 project id 识别",
  "dts: mdss_dsi0 / mdss_dsi0_phy / mdss_dsi0_out（compatible = huawei,dby-w09-nt36523）",
]
units = []
mechanism = "panel 驱动按 DSI0 时序点亮；四块变体屏的命令表内联在驱动里，probe 时按 project id 识别；三档刷新率由 DRM 枚举为三个 mode，切换走一次 KMS commit，不改时钟树。"
usage = "系统设置 → 显示 → 刷新率；或 kscreen-doctor -o 查看当前 mode。识别猜错导致黑屏时用内核命令行 dby_panel=<变体名> 强制指定。"
verify = "modetest -M msm_drm -c 应列出 3 个 mode；cat /sys/class/drm/card0-DSI-1/modes。"
pitfalls = [
  "四块变体（110_20d / 110_a09 / 190_20d / 290_20d）命令表互不通用，发错一套是黑屏。两轮识别都失败时退到 290_20d。",
  "dsi0 / dsi1 / phy 任一时序错误会导致黑屏但系统仍运行，串口仍有日志。",
]
evidence = "commit 3cefc60（0001–0015 的 panel 部分，+681 行）；变体识别见 dby-w09-kernel 的补丁 0131；dts 面板节点 reg=<0> reset-gpios=<&tlmm 38 ACTIVE_LOW>"
```

`verify` 是硬性要求：必须在故障环境中返回失败。恒为真的检查不具备验证作用。因此 `verify` 不得写成「检查服务是否 active」。2026-11 出现过一次 86 项自检全部通过、手写笔无响应的问题，原因是 `bluetoothd -P input` 使 HID 服务不存在，而服务本身状态为 active。

## 状态与归属

`docs/INDEX.md` 当前共 108 项：生效中 86，被条件阻止 1，已被取代待清理 18，实验 2，调试工具 1。

| status | 含义 | 判据 |
|:--|:--|:--|
| `active` | 生效中 | 服务运行 / 设备存在 / 接口可用 |
| `conditional` | 已安装，被条件阻止 | `ConditionPathExists=` 不满足，`inactive (dead)` 属正常状态 |
| `deprecated` | 已被取代，未启用 | 文件仍在包内或 DROP 表内，服务 disabled |
| `experimental` | 实验特性 | 需显式开启 |
| `debug` | 调试工具，不应进入发行镜像 | `make check` 统计数量，超阈值告警 |

归属分四档，判据是可修改性：

| 档 | 含义 | 可修改性 |
|:--:|:--|:--|
| A | 本项目编写，有源码 | 可修改、可重建 |
| B | 参考他人思路或接口，代码重写 | 可修改，须保留出处注释 |
| C | 第三方源码 | 不修改，注意许可 |
| D | 第三方二进制，仅有 deb 无源码 | 不可修改，只能覆盖 |

D 档是「修改无效」的主要原因：基础包内的文件只有进入 `postinst` 覆盖表才会被替换，在 `dby-w09-services` 的 `dist/units/` 放置同名脚本不起作用。

## 快速开始

仅依赖 Python 3.11+（`gen.py` 只使用标准库 `tomllib`）与 `make`。

```bash
make check        # 校验 catalog，秒级，CI 执行此命令
make gen          # 校验并重新生成 docs/ 下的索引页
make preflight    # 出包前：check + check-py + gate2-report + check-dts + check-changelog
make gate2        # gate 2：出包镜像与 catalog 双向核对（IMAGE=… 或 LISTING=…）
make residue      # 输出已被取代、不应进入镜像的路径，供打包链使用
```

真机运行探针，需要 root：

```bash
sudo ./probes/run-all.sh        # 全部
sudo ./probes/run-all.sh F1     # 仅 F1 组
```

退出码 `0` 表示全部通过（允许 SKIP），`1` 表示存在 FAIL。CI（`.github/workflows/check.yml`）在每次 push 执行 `gen.py --check`，并检查生成物与 catalog 是否一致、仓库中是否混入二进制或密钥。

以下文件由 `tools/gen.py` 从 catalog 生成，不手动修改：`docs/INDEX.md`、`docs/BY-PATH.md`、`docs/ADJUDICATIONS.md`、`docs/features/*.md`。

排障时若只掌握一个路径，先查 [`docs/BY-PATH.md`](docs/BY-PATH.md)（路径到编号），再查 [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md)（现象到判据）。

## 板级 dts

`dts/sm8250-huawei-dby-w09.dts` 与 `dts/dby-w09-dp.dtsi` 是构建输入，不是文档也不是生成物。构建树中的 `dts/` 是指向本仓库的相对软链，`make check-dts` 校验该软链是否存在，不比较内容。

这项检查于 2026-11-27 加入，起因是一次已经发生的事故：构建读取的板级 dts 不在任何仓库中，git 管理的是构建输出目录里被手工修改的副本，两份相差 69 行，差异正好是 DP 部分。重新构建后，USB-C 出图与 DP 音频消失，`dtc` 不报错，既有检查均未触发。

补入该检查的同一天还查出下游一层同类问题：源修正后产物仍为旧版本。待部署的 `dby-w09.dtb` 生成于 11-20，1,074 个节点，不含 DP；当前源码构建为 1,094 个节点。原有的 md5 只能证明字节能从主机传输到卡上，不能证明传输的是当前版本。

每一段「内容从 A 到 B」的传输若由手工完成，就可能停留在旧版本。源、构建、产物、部署四段中有三段属于手工操作，因此三段都需要指纹。

修改 dts 后须执行 `make sums-dts` 重算 `dts/SHA256SUMS`，再重新构建 dtb 与 FIT，否则设备运行的仍是旧树。

`dts/provenance.md` 记录每个节点的来源，`dts/upstream-sha256.json` 固定 32 个主线 include 的哈希。`dby-w09-dp-links.dtsi` 被 include 时会关闭内屏，因此有意不收录。

## 参与贡献

约定必须能自动检查，否则不写入文档，而是在 `make check` 中实现为检查项。

新增功能需要四步，缺一不可：登记（catalog 添加块）、落源（A/B 档写源码，D 档写 wrapper）、探针（先在故障环境中确认会返回 FAIL）、卸载路径（填写 `removal`）。

提交信息使用 Conventional Commits，scope 使用功能编号，一个提交只做一件事：

```
feat(F103): 触摸边缘质心偏置补偿
fix(F906): 删掉 bluetoothd -P input 覆盖
chore(catalog): F902 标 deprecated
```

如此 `git log --grep F906` 可查到某一功能的完整历史。完整约定见 [`CONTRIBUTING.md`](CONTRIBUTING.md)，版本变更见 [`CHANGELOG.md`](CHANGELOG.md)。

编号在组内不复用。删除的功能保留编号，状态改为 `deprecated`。排查时优先查阅 `deprecated` 条目。

## 安全模型

单用户自有设备，物理可控，默认不对外提供服务。目标是避免自身误操作导致设备不可用，不针对有动机的攻击者。

已知且有意保留的配置，不计为漏洞：`serial-getty@ttyGS0` 启用 autologin（USB 救援需要进入系统）、默认用户免密 sudo、SSH 允许密码登录、MTP 暴露 `/home`。设备离开本人控制前应关闭上述各项。此处不做自动化，因为自动关闭会同时使救援路径失效。

需要处理的问题：镜像中出现密钥类文件、22 端口之外的默认对外监听、非预期的提权路径、构建链从网络拉取未校验内容。上报方式与出包前的手工基线核对见 [`SECURITY.md`](SECURITY.md)。

## 许可

本仓库（文档、catalog、生成器、探针）按 GPL-2.0-only 发布，见 [`LICENSE`](LICENSE)。第三方归属见 [`NOTICE.md`](NOTICE.md)。

板级 dts 为 `GPL-2.0-only AND BSD-3-Clause`。来自 Linux 主线 SM8250 / PM8150 include 图的部分保留 Linux Foundation 与 Linaro 的 BSD 声明，文本见 [`LICENSES/BSD-3-Clause.txt`](LICENSES/BSD-3-Clause.txt)。

## 归属与致谢

| 内容 | 来源 | 处理方式 |
|:--|:--|:--|
| 补丁基线（0001–0015） | [youzjuzi/dby-w09-kernel](https://github.com/youzjuzi/dby-w09-kernel) | 作为登记对象，不复制代码 |
| 平板模式接口、ppd qcom 驱动 | [CoWave-Fall/linux-on-arm-matepad11](https://github.com/CoWave-Fall/linux-on-arm-matepad11) | 参考接口定义，代码独立编写 |
| DP / typec dtsi、背光方案 | svesnav/linux-dby-w09 | 参考结论，dtsi 按本机重写 |

未整仓合并任何第三方代码。

`legacy/linux-7.0/` 归档 10 个仅存在于旧源码树的移植文件，约 136 KB。保留原因记录在 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)：判断一棵源码树能否删除，依据是与官方包的差异条目，而非是否纳入过 git 或与主线是否相似。

本项目与华为、HarmonyOS、MatePad、Qualcomm 无隶属关系。

## 相关项目

| 仓库 | 关系 |
|:--|:--|
| `dby-w09-kernel` | 42 个内核补丁，本仓库登记其落点 |
| `dby-w09-services` | rootfs 侧单元与脚本，本仓库登记其路径与状态 |
| `snowpath` | HarmonyOS 侧安装器，产出这张卡 |
