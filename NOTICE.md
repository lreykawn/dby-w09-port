# NOTICE — 第三方组件与许可归属

本仓库本身（文档、catalog、生成器、探针）按 **GPL-2.0-only** 发布，见 [LICENSE](LICENSE)。
它描述的是一块板子的移植登记册；下面只列归属，解释各类内容从哪来。

## 许可归属

| 内容 | 许可 | 来源 |
|:--|:--|:--|
| 本仓库文档 / catalog / 工具 | GPL-2.0-only | 本项目 |
| Linux 内核 7.2.10 | GPL-2.0-only | kernel.org |
| 板级 dts（两份） | GPL-2.0-only AND BSD-3-Clause | 上游 SM8250/PM8150 include + 本项目板级部分 |
| 上游补丁 0001–0015 | 见各文件 SPDX | [youzjuzi/dby-w09-kernel](https://github.com/youzjuzi/dby-w09-kernel) |
| uMTP-Responder | GPL-3.0 | 上游 |
| `ppd-driver-qcom.c` | GPL-3.0-or-later | [CoWave-Fall](https://github.com/CoWave-Fall/linux-on-arm-matepad11) |
| 厂商固件 / 触摸固件 | 无再分发许可，不收录 | 从用户自己的设备提取 |

板级 dts 的 BSD 部分来自上游 SM8250/PM8150 设备树，文本见
[LICENSES/BSD-3-Clause.txt](LICENSES/BSD-3-Clause.txt)。

## 不在本仓库的东西

厂商签名固件、触摸固件、鸿蒙 `/data` 主密钥、SSH 主机密钥、账号密码、
内存布局私有输入（`dby-memory-private.dtsi`）——这些要么无再分发许可，
要么按设备现场生成，仓库只登记路径和校验值，不存实体。
板级 `dby-w09-dp-links.dtsi` 因会关掉内屏而故意不收录，见
[dts/README.md](dts/README.md)。

## 致谢

功能和结论参考了这些项目，仅作参考或独立改写，未整仓合并：

- [youzjuzi/dby-w09-kernel](https://github.com/youzjuzi/dby-w09-kernel) /
  [dby-w09-linux](https://github.com/youzjuzi/dby-w09-linux) /
  [dby-w09-uboot](https://github.com/youzjuzi/dby-w09-uboot) —— 内核补丁基线、用户态、U-Boot
- CoWave-Fall —— 平板模式接口、ppd qcom 驱动
- svesnav —— DP/typec dtsi、背光思路
