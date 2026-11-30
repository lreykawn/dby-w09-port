---
name: 功能失效
about: 某个功能以前能用，现在不能用 / 时好时坏
title: '[失效] F___ 简述'
labels: bug
---

## 是哪个功能

编号（见 `docs/INDEX.md`）：

## 现象

<!-- 具体到"按什么、看到什么、期望什么"，不要写"不工作" -->

## 先跑这三条

```bash
# 1. 它归谁、什么状态
grep -n "F___" docs/BY-PATH.md || true

# 2. 对应探针
sudo ./probes/run-all.sh F_

# 3. 相关单元
systemctl status <unit> --no-pager
journalctl -b -u <unit> --no-pager | tail -30
```

把输出贴在这里：

```

```

## 环境

| 项 | 值 |
|:--|:--|
| 镜像 / 包版本 | |
| 内核 commit（`cat /etc/dby-build-info` 或 uname -a） | |
| rootfs | |
| 是否改过 dts / 换过内核 | |

## 你怀疑的方向（可选）

<!-- 如果已经查过 docs/TROUBLESHOOTING.md，写清哪一条对上了、哪一条没对上 -->
