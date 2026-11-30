# 贡献指南

> 这个仓库只有一个人维护，所以规则要短、要能机械执行。
> 凡是「靠自觉」的规则都不写在这里，写成 `make check`。

## 加一个功能：四步，缺一不过

1. **登记** —— 在 `catalog/F<组>xx-*.toml` 加一个 `[[feature]]` 块。
   字段含义见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#2-catalog-字段表)。
2. **落源** —— A/B 档把源码放对应层；C 档只登记路径；D 档写 wrapper，不改二进制。
3. **探针** —— 在 `probes/` 加一个脚本。**先在坏环境里验证它会 FAIL**，否则不算数。
4. **卸载路径** —— 填 `removal` 字段，写清卸载要删什么。

然后：

```bash
make check && make gen
```

## 只改这两类文件

| 可以手改 | 不许手改（生成物） |
|:--|:--|
| `catalog/*.toml` | `docs/INDEX.md` |
| `docs/ARCHITECTURE.md`、`VERIFICATION.md`、`TROUBLESHOOTING.md` | `docs/BY-PATH.md` |
| `probes/*.sh` | `docs/ADJUDICATIONS.md` |
| `tools/gen.py` | `docs/features/*.md` |
| `dts/*.dts`、`dts/*.dtsi`（**改完必须 `make sums-dts`**） | `dts/SHA256SUMS`（由 `make sums-dts` 重写） |
| `README.md`、本文件 | |

手改生成物会在下一次 `make gen` 被覆盖，而且不会有人发现你改过。

`dts/` 是唯一的例外类：它既不是生成物也不是纯文档，是**构建输入**。
构建树里的 `dts/` 是指向这里的软链，所以**改这里就是改构建输入**，不存在「同步」
这一步 —— 改完只需 `make sums-dts`（重算校验和）+ 重新构建 dtb、重做 FIT，
否则设备上跑的仍是旧树。忘了这一步的后果见 [dts/README.md](dts/README.md)。

## 编号规则

- 组内序号**不复用**。删掉的功能留号，状态改 `deprecated`，不把号让给别人。
- 发现两个功能其实是同一个 → 保留先登记的号，另一个标 `deprecated` 并写 `replaced_by`。
- 一个功能拆成两个 → 新增号，旧号标 `deprecated` 指向两个新号。

## 状态怎么判（不是自己说了算）

| 想标 | 必须先拿出 | 
|:--|:--|
| `active` | 一条 `verify` 命令，在真机上跑通 |
| `conditional` | 挡住它的那个条件（`ConditionPathExists=` 的路径） |
| `deprecated` | 现行实现在哪个编号 + 它为什么还在包里 |
| `experimental` | 怎么开、默认关的证据 |
| `debug` | 为什么它不能留在发行镜像里 |

## 归属怎么判

| 档 | 判据 | 常见误判 |
|:--:|:--|:--|
| **A** 自研 | 我们写的，有源码 | 把"照着别人的架构自己写"当参考 —— 这是 A |
| **B** 参考改写 | 别人的接口/思路，代码我们重写 | 把"逐字搬运"当 B —— 那是照抄，要在 evidence 里写明 |
| **C** 第三方源码 | 上游项目原样引入 | — |
| **D** 第三方二进制 | 只有 `.deb`，没有源码 | 把"我们有覆盖版"当 A —— 覆盖版是 A，底座原文件仍是 D |

判不准就写进 `evidence` 里说明，不要硬判。

## 提交信息

Conventional Commits，scope 用编号：

```
feat(F103): 触摸边缘质心偏置补偿
fix(F906): 删掉 bluetoothd -P input 覆盖
docs(F202): 补 PCM 编号反了的判据
chore(catalog): F902 标 deprecated
```

一个提交只做一件事。**跨编号的改动拆开提交**，这样 `git log --grep F906` 能查到全部历史。

## PR 检查清单

- [ ] `make check` 通过
- [ ] `make gen` 已跑，生成物与 catalog 同步
- [ ] 动了 `dts/` 的话：`make check-dts` 通过，且真的重新构建过 dtb
- [ ] 新增/修改的功能有 `verify`，且验证过它在坏环境里会 FAIL
- [ ] `deprecated` / `conditional` 都写了 `replaced_by`
- [ ] 没有引入新的"同一路径两个 owner"
- [ ] 没有提交任何密钥、固件二进制、`.img`、`dby-memory-private.dtsi`

## 绝对不要做

- 不要手改生成物。
- 不要为了"看起来整齐"把 `deprecated` 条目删掉 —— 它们是排查时最有用的部分。
- 不要在 catalog 里写"应该能用""理论上"这类词。写不出来的就标 `experimental` 并写清怎么开。
- 不要把 `verify` 写成"看服务是不是 active" —— 那是存在性检查，不是功能检查。
- **不要在任何别处放第二份 dts**。2026-11-27 那次事故就是这么来的：改在构建输出目录的
  副本上，重跑一次构建全丢，而且没人会知道。现在构建树的 `dts/` 是软链，真目录一出现
  `make check-dts` 就 FAIL。要改就改 `dts/` 再 `make sums-dts`。
- 不要把 `dby-w09-dp-links.dtsi` 拷进 `dts/`。它一被 include 就关内屏，故意的。
