PY ?= python3

# 对账用的包（按需改路径）
DEBS ?=

# 出包镜像（闸 2 用它跑双向对账）
IMAGE ?= /home/<user>/src/k72/dist/out/ubuntu-24.04-gnome-dby-clean-v6.tar.zst

# 已经解好的 tar -t 清单（省一次 30 秒的解压）
LISTING ?=

# 内核补丁树根目录（build-board-dtb.py 所在那棵树；它的 dts/ 是指向本仓库的软链）
KERNEL_MAIN ?= /home/<user>/src/dby-w09-kernel-main

.PHONY: all gen check coverage probes clean help preflight check-dts link-dts sums-dts \
        gate2 gate2-report residue check-changelog

all: check gen

help:
	@echo "make check        只校验 catalog（CI 用，秒级）"
	@echo "make gen          校验并重新生成 docs/ 下的索引页"
	@echo "make coverage     把真实包里的每个文件对到 catalog（DEBS=\"a.deb b.deb\"）"
	@echo "make gate2        闸 2：出包镜像 ↔ catalog 双向对账（IMAGE=… 或 LISTING=…）"
	@echo "make gate2-report 同上，但只报告不失败（已知残留期用）"
	@echo "make residue      打印「已被取代、不该进镜像」的路径清单（给打包链用）"
	@echo "make check-dts    核对板级 dts 单份且干净（构建树软链、SHA256SUMS、dp-links、私货）"
	@echo "make check-changelog 每个 git tag 都要有 CHANGELOG 小节"
	@echo "make link-dts     把构建树 dts/ 建成指向本仓库的相对软链（幂等）"
	@echo "make sums-dts     有意改了 dts 之后重算 dts/SHA256SUMS"
	@echo "make preflight    出包前跑：check + check-dts"
	@echo "make probes       在真机上跑探针（需 root）"
	@echo "make clean        删除生成物"

check:
	$(PY) tools/gen.py --check

gen:
	$(PY) tools/gen.py

coverage:
	@test -n "$(DEBS)" || { echo "用法：make coverage DEBS=\"a.deb b.deb\""; exit 2; }
	$(PY) tools/coverage.py $(DEBS)

# 闸 2：registry ↔ 镜像。A 少了 / B 多了 / C 废弃残留，任一不过就失败。
# 「多了也报错」是这一闸的核心：sha256sum -c 发现不了多余文件，而多余文件
# 正是残留实现的藏身处（F902/F903/F907/F917 全是这么活下来的）。
gate2:
	@if [ -n "$(LISTING)" ]; then \
		$(PY) tools/gate2-image.py --listing "$(LISTING)"; \
	else \
		$(PY) tools/gate2-image.py --image "$(IMAGE)"; \
	fi

gate2-report:
	@if [ -n "$(LISTING)" ]; then \
		$(PY) tools/gate2-image.py --listing "$(LISTING)" --warn-only; \
	else \
		$(PY) tools/gate2-image.py --image "$(IMAGE)" --warn-only; \
	fi

residue:
	@$(PY) tools/residue.py

check-dts:
	./tools/check-dts.sh "$(KERNEL_MAIN)"

check-changelog:
	./tools/check-changelog.sh

# 设备侧 python 的静态闸：py_compile 只查语法，抓不到 NameError。
# 2026-11-28 就是因为 `handle_panel()` 里一个未定义的 `a` 让服务崩了 12 次，
# 而 `systemctl is-active` 在两次崩溃之间照样报 active。必须让 F821 硬失败。
# 需要 pyflakes（pip install pyflakes），没有它只做语法检查并明确警告。
check-py:
	./tools/check-py.sh

link-dts:
	./tools/link-dts.sh "$(KERNEL_MAIN)"

sums-dts:
	@cd dts && sha256sum sm8250-huawei-dby-w09.dts dby-w09-dp.dtsi > SHA256SUMS
	@echo "已重写 dts/SHA256SUMS" && cat dts/SHA256SUMS

preflight: check check-py gate2-report check-dts check-changelog
	@echo "闸 1（catalog 自洽）+ 闸 2（镜像双向）+ dts 单份 + CHANGELOG↔tag 跑完。"
	@echo "注意：preflight 用 gate2-report，只报告不失败 —— 当前镜像还有已登记的残留"
	@echo "      （F902/F903/F904/F907/F914/F917）。要出包就先跑 make gate2 看到 0 条。"

probes:
	@test "$$(id -u)" = 0 || { echo "探针需要 root"; exit 1; }
	./probes/run-all.sh $(GROUP)

clean:
	rm -rf docs/features docs/INDEX.md docs/BY-PATH.md docs/ADJUDICATIONS.md
