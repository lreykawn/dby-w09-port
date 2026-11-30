# 架构：移植层怎么嵌进 rootfs

> 这份文档回答的是「279 个文件怎么有序生效、加新功能为什么不打断旧的」，
> 不讨论具体某个驱动怎么写。

## 0. 一句话

**病根不是文件多，是「这个路径归谁」没有任何地方仲裁。**
所以整套机制只做一件事：让每个落点只有一个 owner，让"不一致"在构建期就失败。

## 1. 分层与冲突规则

| 层 | 内容 | 允许写什么 | 谁维护 |
|:--:|:--|:--|:--|
| L0 | 官方 rootfs（Ubuntu 24.04） | 不碰 | 上游 |
| L1 | 发行版适配包（`linux-image-dby-w09`、`matepad-dby-w09`） | 只做「让底片能装、能起」 | 我们（含 svesnav 二进制） |
| L2 | `dby-w09-extra` | 移植功能主体 | 我们 |
| L3 | `layer/` 静态落点 | 只放包不方便带的：UCM、polkit、desktop、图标 | 我们 |
| L4 | 首启层（`dist/pkg/boot/`） | 只跑一次；**必须是 L2 的子集** | 我们 |
| L5 | 用户态运行时 | 不写系统路径（只写 `/run`、`/var/lib`、用户目录） | 我们 |

**冲突规则（按顺序判，先命中先赢）：**

1. 同一路径只能有一个层声明。两个层都要写 → 必须先在 catalog 里合成一条，再决定归属层。
2. L3 不许声明 L2 已经声明过的路径。
3. L4 不许自己存一份内容，只能引用 L2 的同一条目（历史上首启层用旧版盖掉包内修复，
   导致 `ssh.socket` ordering cycle 复发）。
4. L5 不许写 `/usr`、`/etc` 下的任何东西。

`tools/gen.py` 会检查第 1 条：同一路径出现在两个 feature 里 → 输出警告并要求判定。

## 2. catalog 字段表

每个功能一个 `catalog/*.toml` 里的 `[[feature]]` 块。

| 字段 | 必填 | 语义 |
|:--|:--:|:--|
| `id` | ✅ | `F<组><两位>`，组内不复用 |
| `name` | ✅ | 人读的名字，和实际硬件/服务对得上 |
| `group` | ✅ | `F1`..`F9`，必须与 `id` 前缀一致 |
| `owner` | ✅ | `A` 自研 / `B` 参考改写 / `C` 第三方源码 / `D` 第三方二进制（无源） |
| `status` | ✅ | 见下节枚举 |
| `layer` | ✅ | `kernel` / `dts` / `userspace` / `unit` / `udev` / `layer` / `boot-loader` / `firmware` / `ucm` / `config` / … |
| `paths` | ✅ | 落点。真实路径直接写（`usr/local/...`）；描述性引用加前缀（`kernel:` `dts:` `private:` `uboot:` `firmware:`） |
| `units` | ✅ | 相关 systemd 单元（没有就空数组） |
| `mechanism` | ✅ | **怎么生效**，一句话到三句，说清"从哪个接口到哪个接口" |
| `usage` | ✅ | **怎么用**，面向使用者（不是开发者） |
| `verify` | ✅ | **怎么验**，必须是一条能返回成功/失败的命令或判据 |
| `pitfalls` | ✅ | 坑，至少一条；没有也要写"无" |
| `evidence` | ✅ | 证据：commit、文件行数、md5、实测日期 |
| `replaced_by` | 条件 | `status` 为 `deprecated` / `conditional` 时必填 |
| `removal` | 可选 | 清理时要做哪些动作（删文件 / 删 drop-in / 删包） |

`verify` 字段是硬要求：**它必须能在"坏掉"的环境里返回失败**。
一个永远为真的检查是装饰，不是验证（现存 86 项自检里就有这种）。

## 3. 状态枚举与归属四档

| status | 含义 | 判据 |
|:--|:--|:--|
| `active` | 生效中 | 服务在跑 / 设备在 / 接口可用 |
| `conditional` | 装了，但被条件挡住 | `ConditionPathExists=` 不满足，`inactive (dead)` 是**正常**状态 |
| `deprecated` | 已被取代，未启用 | 文件还在包里（或在 DROP 表里），服务 disabled |
| `experimental` | 实验特性，默认不启用 | 需要显式开关 |
| `debug` | 调试工具，不该出现在发行镜像 | `make check` 统计数量，超标告警 |

归属四档：

| 档 | 含义 | 能不能改 |
|:--:|:--|:--|
| **A** | 我们写的，有源码 | 可改可重建 |
| **B** | 别人的思路/接口，代码我们重写 | 可改，必须保留出处注释 |
| **C** | 第三方源码（uMTP、libcamera、bluez patch） | 不改，注意许可 |
| **D** | 第三方**二进制**（svesnav 的 apt deb），无源码 | **不能改，只能覆盖** |

D 档是「改了白改」的真正来源：底座包里的文件只有进入 postinst 的 `dst|src|mode`
覆盖表才会被替换；在 `dist/units/` 里放个同名脚本是无效的。

## 4. 五律

**律一：一条路径只有一个 owner 层。**
违反的后果：改 A 处读 B 处，改了没反应；或者两处版本不同，谁最后铺谁赢。

**律二：改别人的东西只许 drop-in / wrapper，不许改文件。**
- systemd：`.d/xxx.conf` 覆盖 `ExecStart=`，不改原 unit
- D 档脚本：`PATH` 前置 wrapper，不改二进制
- udev：追加编号更大的规则，不改原规则

好处：上游包升级不打架，`dpkg -V` 永远干净。

**律三：不许静默 `exit 0`。**
每个单元要么 `ConditionPathExists=` 明确跳过，要么失败就非零退出并留下日志。
「服务 active 但功能是哑的」几乎全部来自静默成功。

**律四：新功能必须带卸载路径。**
`removal` 字段写清它加了什么。没有卸载路径的东西，三个月后没人敢动。

**律五：构建输入必须在版本控制里。**
不是"源码在 git 里就行"，是**构建真正读的那一份**在 git 里。
2026-11-27 查实：`build-board-dtb.py` 读的板级 dts 不在任何仓库，
git 收的是构建输出目录里被手改过的副本 —— 两份差 69 行，正好是 DP。
重跑一次构建，USB-C 出图与 DP 音频静默消失，`dtc` 不报错。
现行做法（2026-11-27 第二代）：**只有一份物理文件**。构建树的 `dts/` 是一个
指向本仓库 `dts/` 的相对软链，`make check-dts` 查的是「它是不是那个软链」，
而不只是「内容像不像」。比对能查出漂移，软链让漂移不可能发生 —— 后者更省事。
同类风险清单见 [VERIFICATION.md](VERIFICATION.md)。

**律五的第二个案子（2026-11-27，清理磁盘时差点误删）。**
`~/src/matepad-linux-7.0` 占 1.7 GB，无 git、顶层文件全是解包时的原始 mtime、
没有被 `rebuild.sh` 引用 —— 完美符合"上游解包，可删"的画像。
实际与官方 `linux-7.0.14.tar.xz` 逐项比：tar 93,030 条、磁盘 93,039 条，
**差的正好是 10 个本地移植文件**（板级 dts + 4 个 dtsi + 面板/触摸/电量计驱动），
其余 93,030 条逐字节等同上游。也就是说这棵树 = 干净上游 + 10 个文件，
而那 10 个文件在别处没有副本。
已归档到 [`legacy/linux-7.0/`](../legacy/linux-7.0/README.md)（156 KB），原地目录保留。
**教训**：判断一棵源码树能否删，不能看"有没有 git""像不像上游"，
只能看"与官方包差哪几条"。干净恰恰是危险信号 —— 干净意味着删掉不会有任何报错。

## 5. 三道闸

```
闸 1 构建期（秒级，make check）
  ├ id / 字段 / 枚举完整性
  ├ 路径唯一（同路径两个 owner → 报错）
  ├ 每个 feature 有 verify，且 deprecated 有 replaced_by
  └ debug 类数量不超阈值

闸 2 出包期（分钟级）
  ├ 镜像树 ↔ catalog 双向对账：catalog 有镜像没有 = FAIL；镜像有但没登记 = FAIL
  ├ 板级 dts 漂移：构建读的那份必须逐字节等于仓库 dts/（make check-dts）
  ├ dpkg -V / dpkg --audit
  └ layer.md5 逐条

闸 3 真机期（probes/）
  └ 每个 feature 一个探针，输出 PASS/FAIL，汇总成一张表
```

闸 2 的「多了一个文件也算失败」是最重要的一条：
`sha256sum -c` 只能发现"少了/变了"，发现不了"多了"。多余文件正是残留实现的藏身处。

实现状态：闸 1 已在本仓库（`tools/gen.py --check`）；
闸 2 的 dts 那半已接线（`make check-dts`），包内对账走 `make coverage`；
闸 3 见 [VERIFICATION.md](VERIFICATION.md)。出包前一条命令：`make preflight`。

## 6. 换一个新 rootfs 怎么接

catalog 里写占位符，构建时按发行版 profile 展开：

```toml
# 目标形态（尚未实现，是本仓库的下一阶段）
[paths]
ucm    = "/usr/share/alsa/ucm2/conf.d/sm8250"
wp     = "lua"          # WirePlumber 0.4 用 main.lua.d；0.5 用 conf.d
plasma = "5.27"
qt     = "qt5"
polkit = "0.105"
```

换发行版只做三件事：

1. 复制一份 profile 改差异面（UCM 目录 / WP 版本 / Plasma / Qt / polkit）
2. 跑闸 1：列出「新发行版里不存在的落点」= 必须重写的 N 条
3. 挑 5 个 feature 真机验，通过再全量

现在这些差异散在 `dby-extras.sh` 的 `if ubuntu/debian` 里 ——
那是把发行版判断硬编码进了功能实现，是下一阶段要拆掉的。

## 7. 加一个功能（四步，缺一不过）

```
1. catalog/Fxxx.toml   声明：id / 归属 / 落点 / 单元 / 怎么生效 / 怎么用 / 怎么验 / 坑
2. 源码放对应层（A/B 档）；D 档放 wrapper
3. probes/Fxxx.sh      探针，必须先在坏环境里验证它会 FAIL
4. removal 段          卸载要删什么
```

第 3 步最容易被跳过，也最关键。

## 8. 已知的结构性欠账（诚实清单）

| # | 欠账 | 影响 |
|:--:|:--|:--|
| 1 | catalog 的 `distro profile` 还是纸面设计 | 换 rootfs 仍要手工对差异 |
| 2 | 闸 2 的**镜像**对账已接线（`make gate2`），但 27 条已登记残留还在 11-27 的镜像里 | 出包前 `make gate2` 会红；`purge-residue.sh` 还没挂进 mk-clean-rootfs |
| 2b | **影像的基座不是「官方 rootfs + 包安装」，而是快照树** | 32 个文件在镜像里却不在任何 deb 里，包层 DROP 永远清不掉；这与 DESIGN-APP 的定案（只从官方 rootfs 打）冲突 |
| 2c | 内核 `config/dby-w09.config` 此前不是出货镜像里那份（差 645 行） | 照旧配置重建出的 Image 比出货内核小约 10 MB（43.5 vs 53.2 MiB）—— 配方能复现源码树，但复现不了产物 |
| 3 | 10 个 D 档无源脚本只能覆盖 | 想改行为只能重写（等同新功能） |
| 4 | `probes/` 目前只有 3 个真实探针 | 99 项里覆盖率还很低 |
| 5 | 归属 A/B 的判定有边界模糊（"照着思路重写"算 B） | 少数条目可能被判错，需逐条复核 |
| 6 | `probes/` 的失败路径没在坏环境里逐个验过 | 探针可能"永远 PASS"，等于没有 |
| 7 | `upstream-sha256.json` 的 `sm8250.dtsi` 条目含我们对 dtsi 的必要增量（ICE 节点），不是"上游原状" | 读清单的人会误以为 32 个文件全未改动 |

> **2026-11-27 关闭四条**（原表 9 条 → 现 7 条）：
> 1. 板级 dts 漂移 → 单份软链 + `make check-dts`（见律五、F715）。
> 2. U-Boot `dby-recovery.sh` 43 行未提交 → commit `b87f476`（F805）。
> 3. 内核自研约 6,200 行不在 `patches/` → 38 个补丁，`verify-repro.sh` 用 tree 对象验证
>    与设备状态相等（F717）。
> 4. 内核补丁编号与上游撞车 → 0016/0017 留空不复用，自研占 0018–0027，上游 0016–0021
>    原样占 0028–0033，后续修正 0034–0039，ICE 0040。
>
> 另加一条同源教训：`rebuild.sh` 原第 1 步 `rm -rf` 会删掉 21 个提交的历史 —— 已改为
> 在 `git worktree` 里重建。**构建配方再完整，也不该以毁掉现场为代价。**
