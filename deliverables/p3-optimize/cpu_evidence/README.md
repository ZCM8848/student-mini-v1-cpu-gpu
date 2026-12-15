# CPU 终版验收证据（`deliverables/p3-optimize/cpu_evidence/`）

本目录汇聚 CPU 终版候选 **`signoff_v5_1r1w`**（与未改动基线 `baseline` 同台对比）的 4 象限千题回归、52 会话 Nano 端到端评估、100 MHz 物理签核提取以及 0-mismatch 30-SAIF 实测功耗证据，对应自动评分结果 **`RUBRIC_AUTO_CPU = 10 / 10`**。

---

## 目录结构

```text
cpu_evidence/
├── README.md                                  # 本文件：CPU 证据导航与复现/校验命令
├── CPU_FINAL_REPORT.md                        # CPU 终版完整验收报告（含边界披露与 Annex 索引）
├── CPU_EVIDENCE_MANIFEST.sha256               # 79 项 CPU 终版核心证据 SHA-256 清单
├── harness/                                   # 仿真、全量重建、结构 LVS、功耗分析与聚合脚本
│   ├── run_cpu_full_rebuild.py                # 一键从 source/ 重建 DRAM、4 ROM、Verilator 4 象限与 v5 签核
│   ├── verify_structural_lvs_cpu.py           # DEF <-> post-route Verilog 67,302/67,302 结构 LVS 审计
│   ├── build_cpu_summary.py                   # 从 4 象限明细重构 summary/candidates/toolchain/physical JSON
│   ├── power_libs/                            # 清洗掉损坏 internal_power 组的 OpenRAM TT Liberty（12 KB）
│   ├── run_v5_power.tcl                       # Candidate v5 无向量 + 30-SAIF 门级功耗脚本
│   ├── run_pincmp_v4_vectorless.tcl           # 归档 signoff_v4 无向量对比功耗脚本（152.32 mW）
│   ├── run_base_vectorless_power.tcl          # Baseline 无向量功耗脚本（支持自动解压 source 压缩网表）
│   └── ...
└── results/
    ├── summary.json                           # 4 象限性能、功耗、鲁棒性与 Rubric 总表
    ├── candidates.json                        # A0(baseline) / A1(signoff_v4淘汰) / signoff_v5_1r1w 晋级对比
    ├── toolchain.json                         # 工具链版本与 PDK / OpenRAM Liberty 路径清单
    ├── baseline/{rtl,gate}/                   # 基线 RTL 与门级（cpu.json / cpu_nano.json / 明细 jsonl）
    └── candidate/
        ├── rtl/                               # 优化态 RTL 4 象限明细（cpu.json / cpu_nano.json）
        ├── gate/                              # 优化态门级 4 象限明细（cpu.json / cpu_nano.json）
        ├── physical/cpu.json                  # signoff_v5_1r1w 物理与 STA 汇总
        └── power/                             # 0-mismatch SAIF 门级回放（gatesim_v5.json）与功耗（cpu_power.json）
```

---

## 核心验收结论（来自 `results/summary.json`）

- **物理签核（`signoff_v5_1r1w`）**：Setup WNS **+0.3122 ns**、Hold WNS **+0.3219 ns**、TNS **0.0**、DRC **0**、Antenna **0**、PDN VDD/VSS **PASS**、0 条 `set_false_path`、设计面积 **9,019,202 um^2 (38%)**（OpenRCX 69,301 nets）。
- **4 象限 1,000 题算子回归**：4 象限全部 **1,000 / 1,000 PASS**；`candidate/gate` 相对 `baseline/gate` 几何平均加速 **1.8515x**（`p3_ok` **6.9737x**），8 分片公平对齐下无任何算子 >5% 回退（`reg_gt_5pct_count = 0`，最大周期比 `1.0095x`）。
- **52 会话 Nano 端到端闭环**：4 象限全部 **13 / 13 PASS**（100% 比特一致）；`candidate/gate` E2E 几何平均加速 **1.2398x**（总周期加速 **1.2319x**，MoE-FFN **7.4195x**），`"根号五等于几"` 响应时间 **100.54 ms**（5 次门级 wall-clock 中位数 `390.04 s`）。
- **0-mismatch 门级 SAIF 实测功耗**：`gatesim_rom` 对 30 窗口完整 **541,444 / 541,444** 周期零失配校验（`mismatched = 0, races = 0`）；30-SAIF 平均功耗 **195.93 mW**（翻转率覆盖 `233,741 / 237,686 = 98.34%`），`sqrt5` 会话能耗 **19.70 mJ**；无向量功耗 Baseline `163.00 mW` vs Candidate `188.92 mW`（报告保留位记为 `189.00 mW`）。

---

## 校验与摘要重算命令

```bash
# 1. 校验 CPU 终版 79 项 SHA-256 清单
(cd deliverables/p3-optimize/cpu_evidence && sha256sum -c CPU_EVIDENCE_MANIFEST.sha256)

# 2. 基于明细 jsonl/json 原地重算汇总并输出 RUBRIC_AUTO_CPU（应得 10/10）
python3 -B deliverables/p3-optimize/cpu_evidence/harness/build_cpu_summary.py

# 3. 从零编译 4 组 ROM 与 RTL 仿真器做冒烟重建，或重跑全量 4 象限（--stage 4quad / signoff）
python3 -B deliverables/p3-optimize/cpu_evidence/harness/run_cpu_full_rebuild.py --stage smoke

# 4. 校验 signoff_v5_1r1w 物理签核 17 项清单
(cd deliverables/p3-optimize/synth/pincmp/build_v5_1r1w && sha256sum -c SIGNOFF_MANIFEST.sha256)
```
