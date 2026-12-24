# student-mini-v1 CPU & GPU SoC 完整验收仓库

本仓库为 `student-mini-v1-cpu-gpu`（NanoChat MoE 异构 SoC，SKY130HD 100 MHz）完整验收与物理签核交付工程：

- **只读原则**：`source/` 目录全程保持只读未改动（课程基线及自动评分基准）。
- **CPU 主线（`deliverables/p3-optimize/`）**：围绕 VexRiscv RV32IM 的 NanoChat P3 专家算子与全芯片微架构优化，完成 **`signoff_v5_1r1w`**（Native 1R1W SRAM + `student_mini_native_dma_bridge` 硬件总线故障保护）全芯片无违例 100 MHz 物理签核、4 象限 4,000 次算子回归、52 会话 Nano 端到端闭环验证与 0-mismatch 30-SAIF 实测功耗分析。
- **GPU 主线（`deliverables/gpu-signoff/` + `deliverables/gpu-p3-optimize/`）**：在严格保持未修改原版 `vortex_physical_top`（2,062/2,062 寄存器阵列全同，0 处硬件修改，无需重签核）前提下，完成 4 种全尺寸 OpenRAM 硬宏生成、100 MHz **`signoff_v3 + inc4`** 全芯片物理签核；并进一步完成 **GPU P3 纯软件优化（`G_A4_p3_sw_opt`）**与全 1,000 题 RTL/门级 0 失配联合回放（geomean **`1.2358x`**，`p3_ok` **`2.3900x`**）、90 题 `MINI-31/32/33` 引脚级协议恢复、9 组消融、13 会话 Nano 门级验证（E2E geomean **`1.3228x`**，`sqrt5` `144.02 ms` / `188.03 mJ`）与 30-SAIF 实测功耗。

---

## 核心验收指标总览

| 维度 | CPU 终版优化态（`signoff_v5_1r1w`） | GPU 终版（`signoff_v3 + inc4` 物理复用 + `G_A4_p3_sw_opt` 软件优化） |
|---|---|---|
| **工艺与目标频率** | SKY130HD，100 MHz（10.0 ns，0 条 `set_false_path`） | SKY130HD，100 MHz（10.0 ns，0 条 `set_false_path`，0 硬件改动） |
| **时序签核（OpenRCX SPEF）** | Setup WNS **+0.3122 ns** / Hold WNS **+0.3219 ns** / TNS **0.0**（PT **+0.385 / +0.279 ns**） | Setup WNS **+0.0459 ns** / Hold WNS **+0.0623 ns** / TNS **0.0**（PT 跨工具 `-0.102 / -0.177 ns`） |
| **物理规则与供电** | DRC **0** / Antenna **0** / 结构 LVS **PASS (67,302/67,302, DEF↔Verilog；未跑晶体管级 LVS)** / PDN VDD & VSS **PASS** / 面积 9,019,202 um^2 (38%) | DRC **0** / Antenna **0** / 结构 LVS **PASS (426,928/426,928, DEF↔Verilog；未跑晶体管级 LVS)** / Recovery & Removal **0 违例** / KLayout GDS 合并完成 |
| **1,000 题算子回归** | **4,000 / 4,000 PASS**（4 象限）；门级总加速 geomean **1.8515x**（`p3_ok` **6.9737x**，无 >5% 回退） | **基线** RTL 1,000 PASS（算子周期和 `175.12M` 拍）/ 门级 1,000 PASS（含复位回放 `178.53M` 拍）；**优化** RTL 1,000 PASS（算子周期和 `121.05M` 拍）/ 门级 **1,000 / 1,000 PASS**（含复位回放 `124.46M` 拍 0 失配），geomean **1.2358x**（`p3_ok` **2.3900x**，最大退化 +2.00%）+ **90/90** 协议恢复 |
| **Nano 端到端闭环** | **52 / 52 PASS**（比特一致）；门级 E2E geomean **1.2398x**（总量 **1.2319x**，MoE-FFN **7.4195x**）；`sqrt5` **100.54 ms** | **13 / 13** 优前+优后 RTL/门级全比特一致；优后 E2E geomean **1.3228x**（`TTFT -31.4%`），`sqrt5` **144.02 ms**（门级 `14.41M` 拍 0 失配） |
| **实测功耗与能耗** | 30-SAIF 均值 **195.93 mW**（覆盖率 98.34%，0 失配），`sqrt5` **19.70 mJ**；无向量 **188.92 mW**（3 位简表 189.0 mW，基线 163.00 mW） | 基线 30-SAIF **1,304.98 mW** (`242.59 mJ`)；优后 30-SAIF **1,305.52 mW**（100% 覆盖 0 失配），`sqrt5` **188.03 mJ (-22.49%)**；无向量 **1,381.48 mW** (PT **1,645 mW**) |
| **自动化评分 / 清单状态** | `RUBRIC_AUTO_CPU = 10 / 10`；全清单 0 异常 | `RUBRIC_AUTO_GPU = 10 / 10`；全清单 0 异常 |

---

## 目录导航

```text
SOC/
├── README.md                                  # 本文件：项目总览与验收复现入口
├── reproduce_all.sh                           # 一键环境检测、自动 LFS/解压、全量校验与完整重跑入口（--check-env / --verify-only / --smoke / --full / --full-signoff）
├── source/                                    # [只读] 原始课程包、黄金向量、自动校验器与物理基线
├── visualizations/                            # 论文/答辩级实验与可视化套件（37 图 SVG+PNG、19 项实验、21 张对比表与 gallery.html）
├── demo/                                      # 单文件交互式技术演示（demo/index.html，实时打包 exp1–exp18、3D 版图与 fig35/36/37）
└── deliverables/
    ├── README.md                              # 交付目录总索引
    ├── ask-1plus1-cpu-gpu/                    # 第一阶段：NanoChat 功能/RTL/1,000 题基线对齐（1+1 & 根号五）
    ├── p3-optimize/                           # CPU 主线优化、signoff_v5_1r1w 物理签核与 4 象限证据
    │   ├── README.md                          # P3 优化总览与阶段演进（含 Phase-1 / 签核对比）
    │   ├── cpu_evidence/                      # CPU 终版报告、4 象限明细、0-mismatch 功耗与脚本
    │   │   ├── README.md                      # CPU 最终验收证据指南
    │   │   └── CPU_FINAL_REPORT.md            # CPU 终版完整验收报告
    │   └── synth/pincmp/build_v5_1r1w/        # signoff_v5_1r1w 100 MHz 签核产物与自包含脚本
    ├── gpu-signoff/                           # GPU 未修改架构全芯片物理签核与门级证据
    │   ├── README.md                          # GPU 签核目录说明与复现命令
    │   ├── SIGNOFF_REPORT.md                  # GPU 全芯片物理签核报告
    │   ├── build/                             # GPU 签核终版 DEF/GDS/SPEF/SDC/V 与 post_signoff_final.odb.gz
    │   ├── openram/staged/                    # 4 种全尺寸 OpenRAM 硬宏（v/lef/lib/gds，CPU/GPU 共用）
    │   └── gpu_evidence/                      # GPU 1,000 题门级回放、13 会话 Nano 与 30-SAIF 功耗证据
    ├── gpu-p3-optimize/                       # GPU P3 纯软件优化（复用 signoff_v3+inc4，1,000+90 协议+13 Nano+9 消融+30 SAIF）
    └── commercial-crossval/                   # 商业 EDA 独立交叉验证（PrimeTime + Formality + Conformal + VCS）
```

---

## 环境安装与依赖（从零复现）

> 请始终使用 `python3 -B` 运行 Python 脚本，避免向只读 `source/` 写入 `__pycache__`。

1. **系统与基础仿真/可视化依赖（Ubuntu 24.04 参考）**

```bash
sudo apt-get update && sudo apt-get install -y \
  git git-lfs build-essential gzip verilator yosys iverilog klayout \
  gcc-riscv64-unknown-elf python3-numpy python3-pil python3-cairo \
  python3-gi gir1.2-rsvg-2.0 fonts-noto-cjk
```

2. **实测锁定的关键工具与 PDK 版本**（详见 [`cpu_evidence/results/toolchain.json`](deliverables/p3-optimize/cpu_evidence/results/toolchain.json)）：
   - **OpenROAD / ORFS / OpenSTA**：ORFS commit `aabf2a39`（OpenROAD `26Q3-2130-g90e29809c3`、OpenSTA `3.1.0`），SKY130HD PDK commit `c6d73a35`
   - **综合与 RTL/SDF 仿真**：Yosys `0.69+117`、Verilator `5.020`（主机/CPU）与 `5.050`（GPU 目录）、RISC-V GCC `13.2.0`、Python `3.13.13`
   - **Vortex GPGPU 工具链**：`Vortex` (`b8c5a243`) + chipStar/OpenCL 运行时（`VORTEX_TOOLDIR` 与 `OCL_ICD_VENDORS`）
   - **可选商业 EDA（独立交叉复核）**：Synopsys PrimeTime `S-2021.06-SP3`、Formality `S-2021.06-SP3`、VCS `2020.12` 及 Cadence Conformal LEC `20.20`（`--verify-only` 不依赖商业工具，所有商业原始日志已归档校验）

3. **常用可覆盖环境变量**（全部脚本均支持相对路径或环境变量动态定位 `SOC_ROOT` 及外部工具链）：
   - `SOC_ROOT`：仓库根目录（默认自动定位）
   - `PYTHON_BIN` / `VIZ_PYTHON_BIN`：校验 Python（默认 `python3`）与绘图/打包 Python（需含 `numpy`/`PIL`/`cairo`/`gi`，默认 `/usr/bin/python3`）
   - `OPENROAD_BIN` / `ORFS_FLOW` / `SKY130_LIB` / `VORTEX_TOOLDIR` / `OCL_ICD_VENDORS`：按需指向本地 OpenROAD、ORFS/Liberty 与 Vortex 安装路径

---

## 新环境拉取与一键一致性校验

### 1. 拉取 Git LFS 大文件并还原 GPU 签核 ODB

因 `deliverables/gpu-signoff/build/post_signoff_final.odb` 原始体积为 2.54 GiB（超过 GitHub LFS 单文件 2 GB 限制），仓库内以 470 MB 的 `post_signoff_final.odb.gz` 存放在 LFS 中，全新克隆后请先还原（若使用已打包的 `.tar.gz` 独立工作包，包内已包含真实 LFS 文件，无需执行 `git lfs pull`，`reproduce_all.sh --verify-only` 和 `deliverables/gpu-p3-optimize/reproduce.sh --verify-only` 都会自动解压 `post_signoff_final.odb.gz`）：

```bash
git lfs pull
gzip -dk deliverables/gpu-signoff/build/post_signoff_final.odb.gz
```

### 2. 一键环境检测、全量校验与完整重跑

> `--verify-only` 同时兼容完整包（含 `demo/`、`report/`）与纯工作包（不含 `demo/`、`report/`）；当 `demo/` 不存在时会自动跳过 `demo/index.html` 校验并提示。

```bash
# 1) 检查全套必需/可选工具与 Python 绘图库
bash reproduce_all.sh --check-env

# 2) 一键核验 source/、全部 SHA-256 清单、CPU 复现幂等性、GPU 纯软优化与可视化/demo 产物（缺失 GPU ODB 时自动 git lfs pull + gzip -dk）
bash reproduce_all.sh --verify-only

# 3) 从零重编 CPU 4 组 ROM + Verilator RTL 并做抽样比特一致性冒烟（~26 s）
bash reproduce_all.sh --smoke

# 4) 从零完整重跑 CPU 4 象限 + 90+90 协议 + GPU P3 全重建 + exp1-exp19 37 图 21 表 + demo/index.html
bash reproduce_all.sh --full
# 若需连同 CPU Yosys/OpenROAD v5 全芯片物理签核一起重跑：bash reproduce_all.sh --full-signoff
```

### 3. 分包手动校验全部 SHA-256 清单

```bash
# 1) CPU v5 物理签核 17 项核心产物
(cd deliverables/p3-optimize/synth/pincmp/build_v5_1r1w && sha256sum -c SIGNOFF_MANIFEST.sha256)

# 2) CPU 终版 79 项验收证据（含结构 LVS、signoff_v4 功耗日志与一键重建脚本）
(cd deliverables/p3-optimize/cpu_evidence && sha256sum -c CPU_EVIDENCE_MANIFEST.sha256)

# 3) p3-optimize 交付包 124 项清单 + 76 项索引（自动兼容 Windows CRLF 换行回退；加 --strict 要求原始字节严格一致）
python3 -B deliverables/p3-optimize/verify_release.py --strict

# 4) GPU 物理签核 20 项产物（需先完成上一步 gzip -dk）
(cd deliverables/gpu-signoff && sha256sum -c build/SIGNOFF_MANIFEST.sha256)

# 5) GPU 32 项门级/功耗证据
(cd deliverables/gpu-signoff/gpu_evidence && sha256sum -c EVIDENCE_MANIFEST.sha256)

# 6) 只读 source/ 课程包核验（应输出 problem_count: 0）
python3 -B source/student-mini-v1-cpu-gpu/verify_release.py

# 7) 商业 EDA 独立交叉验证 59 项原始日志、报表与说明
(cd deliverables/commercial-crossval && sha256sum -c COMMERCIAL_MANIFEST.sha256)

# 8) GPU P3 纯软件优化 116 项交付证据与数值/报告一致性校验
bash deliverables/gpu-p3-optimize/reproduce.sh --verify-only
```

### 3. Windows / WSL 跨平台换行符（CRLF/LF）注意事项

- 仓库根目录 [`.gitattributes`](.gitattributes) 已统一配置：对可移植交付文本与可视化产物强制 `eol=lf`，同时对只读课程包 `source/**`（含原包自带的原始 CRLF 文件）及 2 份未改动 GPU RTL 原件标记 `-text` 原字节保留。因此无论在 Linux、WSL 还是开启 `core.autocrlf=true` 的 Windows Git 环境下全新克隆，SHA-256 校验均可直接通过。
- 若您此前在旧提交或默认 `core.autocrlf=true` 的 Windows 目录（含 WSL 访问 `/mnt/c/...`）下检出过工作区，建议先归一化换行符后再校验：
  ```bash
  git config core.autocrlf false
  git rm --cached -r .
  git reset --hard HEAD
  ```
- 此外，`deliverables/p3-optimize/verify_release.py` 在检测到 CRLF 文本文件时会自动执行安全的 LF 归一化回退校验并给出提示；如需关闭回退、强制原始字节逐位比对，请追加 `--strict`。

---

## 许可证（License）

本仓库原创内容（`deliverables/`、`report/`、`demo/`、`visualizations/`、脚本与文档）采用 [**MIT + NO CLAUDE License (MITNC-1.0)**](LICENSE)（`SPDX-License-Identifier: LicenseRef-MITNC-1.0`）。只读课程基线 `source/` 及其中包含的第三方上游项目（如 VexRiscv、Vortex、OpenRAM、LiteX、SKY130 PDK 等）继续保留其各自原始许可证。
