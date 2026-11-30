# 板级设备树（唯一源）

> 这个目录是**整机能不能亮、USB-C 能不能出图**的唯一源码。
> 它不是参考资料 —— 构建真正读取的字节就是这里的字节，物理上只有一份。

## 单份机制

同一份内容曾经在磁盘上存在两个物理副本（仓库一份、构建树一份），靠 `make check-dts`
逐字节比对防漂移。2026-11-27 合并为单份：

```
/home/<user>/src/dby-w09-kernel-main/dts  ──symlink──▶  ../dby-w09-port/dts
                                                          （本目录，git 管着）
```

构建树里的 `dts/` 现在是一个**相对符号链接**，指向本目录。`build-board-dtb.py`
一行都没改，因为它校验的是**叶子文件**是不是符号链接（防输入被替换），目录级软链
不影响这个判断。

断链的后果是明确的：`cpp`/`FileNotFoundError` 直接失败，不会静默降级。重建软链：

```sh
make link-dts        # 在仓库里跑；幂等
```

为什么不是反过来「让脚本读仓库绝对路径」：那样构建就绑死在仓库检出位置，
仓库一挪构建就断，而且断在脚本参数里不显眼。软链把这份耦合留在文件系统层，
一眼能看见，也修得回来。

## 文件清单

| 文件 | 大小 | sha256（前 12） | 作用 |
|:--|--:|:--|:--|
| `sm8250-huawei-dby-w09.dts` | 69,448 B | `f48f3ffb1fa3` | 板级主文件；展开后 1,094 节点 |
| `dby-w09-dp.dtsi` | 2,807 B | `1be112ba84e7` | USB-C DP Alt Mode：redriver + AUX 开关 + `mdss_dp` |
| `upstream-sha256.json` | 3,646 B | — | 32 个上游 include 的 sha256；构建期逐个校验 |
| `NOTICE` | 6,344 B | — | 上游 SM8250/PM8150 include 的版权声明汇编 |
| `provenance.md` | 7,683 B | — | 板级源码来源与离线比对记录 |
| `SHA256SUMS` | — | — | 上面两个源文件的校验和（`make check-dts` 用） |
| `legacy/dby-w09-usbdp.dtsi` | 3,230 B | — | **已废弃**的旧 DP 方案（F912）。只作历史留存，不许 include |

`upstream-sha256.json` 也是构建输入（脚本第 65 行读它），所以它同样必须在 git 里 ——
这是律五的一部分，不只是「源码」，是**构建读的每一个文件**。

两处读清单时必须知道的细节（2026-11-27 各踩过一次）：

1. **`linux-event-codes.h` 在上游就是个符号链接**（`-> ../../uapi/linux/input-event-codes.h`，
   36 字节）。`build-board-dtb.py` 用 `read_bytes()` 读，跟随软链取的是**目标内容**的 sha。
   拿 `git cat-file` 的 blob（链接文本）去算会得出完全不同的值 —— 那不代表文件被改。
2. **`sm8250.dtsi` 的条目不是「上游原状」**。它含 `26dec8a`（内核补丁 0040）加的
   `ice: crypto@1d90000` 节点，因为板级 dts 里 `&ice { status = "okay" }` 是启用的。
   也就是说这 32 个文件里，31 个是纯上游、1 个带我们的必要增量。清单的作用是
   「构建时不许再变」，不是「全都是原样」。

## 为什么它必须在 git 里

2026-11-27 查实的一件事：`build-board-dtb.py` 写死读
`dby-w09-kernel-main/dts/sm8250-huawei-dby-w09.dts`，而那个目录**没有 git**；
当时被 git 收进去的是 `private/dtbbuild-ice10/board.dts` —— 那是**构建输出目录里
被手改过的副本**，不是源。

两份差 69 行，差的正好是 DP：`#include "dby-w09-dp.dtsi"`、USB-C 的
`port@1`(SS)/`port@2`(SBU)、`mm3-dai-link`、`displayport-dai-link`、`&q6asmdai dai@2`。

后果：**那时重跑一次构建，USB-C 出图与 DP 音频会静默消失**，`dtc` 不报错，
`upstream-sha256.json` 也不校验 dts 自己。第二层坑是那个脚本只往输出目录拷
`board.dts` 和 `dby-memory-private.dtsi`，**不拷 `dby-w09-dp.dtsi`**，
所以就算把源换成带 DP 的版本，`cpp` 会直接报找不到 include。

两处都已在 2026-11-27 修掉：源已回写为带 DP 的版本，脚本改为按白名单复制私有 include，
本目录成为唯一源。**这件事不能再发生一次。**

## 闸

```sh
make check-dts     # 闸 2 的一部分：出包前跑，不一致不许出包
make link-dts      # 建立/修复构建树软链（幂等）
```

`check-dts` 现在查四件事：

1. 构建树 `dts/` 是不是软链、解析后是否**就是**本目录（不是「内容相同」，是同一个 inode 空间）；
2. `SHA256SUMS` 自校验（仓库内部一致性）；
3. 主文件没 include `dby-w09-dp-links.dtsi`（会关内屏）；
4. `dby-memory-private.dtsi` 没有被误提交进来（私有输入）。

## 构建

```sh
python3 /home/<user>/src/dby-w09-kernel-main/tools/build-board-dtb.py \
  --kernel /home/<user>/src/k72/linux-7.2.10 \
  --memory <自己的 dby-memory-private.dtsi> \
  --output <一个不存在的空目录>
```

`dby-memory-private.dtsi` **不在这里**，也不该在这里 —— 内存布局是按每台机器从
原厂运行时 FDT 生成的所有者私有输入。

2026-11-27 用空目录重跑过一次：`cpp.stderr` 空、`dtc` 0 error / 36 个既有的
`unit_address_vs_reg` 之类风格警告、节点数 1,094，与 11-23 那份 DP dtb 结构一致
（唯一实质差异是后者多了一条 `phy → mdss_dp` 反向边，见下）。

## 为什么 `dby-w09-dp-links.dtsi` 不在这个目录

它存在（`private/dtbbuild-ice10/dby-w09-dp-links.dtsi`，2,049 B），但**故意不收**。

它加的两条属性是从 supplier 指回自己 consumer 的反向边：

```
usb_1_qmpphy_dp_in  -> mdss_dp_out
mdss_dp_out         -> usb_1_qmpphy_dp_in
```

正反两向一凑，`fw_devlink` 就在 `mdss_dp` 周围看到环、打印
`Fixed dependency cycle(s)` 并丢掉环内的顺序边。`mdss_dp` 是 msm component
且 `suppress_bind_attrs = true`，没有任何东西能把它从 deferred 队列里再捅出来
⇒ DRM master 不 bind ⇒ 内屏黑、系统还活着。**2026-11-23 实测踩过。**

构建脚本的私有 include 用的是显式白名单而不是 glob，就是为了防止哪天有人把它
拷进 `dts/` 然后被顺手带进构建。要试它，改脚本白名单，不要改这里。

## 许可

`sm8250-huawei-dby-w09.dts` 与 `dby-w09-dp.dtsi` 头部均为
`SPDX-License-Identifier: GPL-2.0-only AND BSD-3-Clause`。
BSD-3-Clause 部分来自上游 SM8250/PM8150 设备树，文本见
[`../LICENSES/BSD-3-Clause.txt`](../LICENSES/BSD-3-Clause.txt)。
上游声明汇编见 [NOTICE](NOTICE)，来源与离线比对见 [provenance.md](provenance.md)。
