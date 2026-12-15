# P3 算子极限优化与全芯片物理签核（CPU / VexRiscv RV32IM · `signoff_v5_1r1w`）

本目录对运行在 **CPU（VexRiscv RV32IM，4 KiB I/D cache，SKY130HD 100 MHz）** 上的 **P3 算子**
（NanoChat MoE 专家算子 `mini_native_scalar_expert` = gate/up/SiLU/down 的 W8A8 INT8 链）
及全芯片 SoC（`cpu_student_mini_physical_top_asic`）进行软硬件协同微架构优化、100 MHz 全芯片物理签核与闭环门级验收。

`source/` 全程只读，未做任何修改；所有产物只写入本目录。

---

## 目录

```text
p3-optimize/
├── README.md                          # 本文件：CPU 优化路线与终版签核总览
├── release.json                       # 发布状态（COMPLETE，10/10 门 PASS）
├── report.html                        # CPU 交付汇总 HTML 视图
├── reproduce.sh                       # 干净克隆可复现验证脚本（默认 --verify-only）
├── verify_release.py                  # MANIFEST.sha256 与 evidence-index.json 校验器
├── analysis/                          # 早期 P3 热点与可优化点分析
├── firmware/                          # 早期 P3 固件演进（algo / circuit / optimized）
├── vectors/                           # 真实 P3 I/O 测试向量（64 vectors）
├── tools/                             # 早期向量提取与 standalone 评估脚本
├── rtl/                               # 独立 VexRiscv RTL 核心与 Verilator testbench
├── synth/
│   ├── p3_dot4.v                      # 16-MAC dot16 Wishbone 加速器 RTL
│   ├── VexRiscv_macro.v               # m2sPipe 气泡旁路优化版 VexRiscv RTL
│   └── pincmp/build_v5_1r1w/          # 终版 signoff_v5_1r1w 全芯片 100 MHz 物理签核产物
├── evidence/                          # 早期 Phase-1 / standalone / 局部 dot4 溯源日志
└── cpu_evidence/                      # 终版 4 象限、协议恢复、功耗与 rubric 完整证据
    ├── CPU_FINAL_REPORT.md            # CPU 终版完整验收报告
    ├── harness/                       # 闭环 RTL/Gate/Protocol/SAIF 仿真与聚合脚本
    └── results/                       # 4 象限原始 JSONL、汇总 JSON、功耗与自评
```

---

## 终版核心验收结论（`signoff_v5_1r1w`）

详见 [`cpu_evidence/CPU_FINAL_REPORT.md`](cpu_evidence/CPU_FINAL_REPORT.md) 与 [`cpu_evidence/results/summary.json`](cpu_evidence/results/summary.json)。

- **微架构与硬件优化（[`synth/pincmp/build_v5_1r1w/soc_macro_v5.v`](synth/pincmp/build_v5_1r1w/soc_macro_v5.v)）**：
  - `VexRiscv_macro.v`：旁路 `m2sPipe` 存储响应寄存器级，消除单拍取指/访存气泡；
  - `p3_dot4.v`（`dot16`，13,892 门 / 79,516 µm²；早期 Phase-1 `dot4` 局部块为 4,982 cells）：Wishbone MMIO（`0xF0001000`）单周期 16 路平行 8×8 INT8 MAC 加速器；
  - 恢复 12 颗原生 **1R1W** `vortex_sp_32x1024_w4` OpenRAM SRAM（与 `gpu-signoff/openram/staged/` 共用）+ 25 颗 ROM bank + `student_mini_native_dma_bridge` 硬件 `BUS_ERROR` 与 `dma_bytes` CSR；
  - 固件 [`student_mini_p3_opt.c`](cpu_evidence/harness/student_mini_p3_opt.c)（S1–S7）：常量外提、`q5.11` 移位特化、预计算 `Q22` 与 SiLU LUT、`dot16` 4 通道 16-MAC 调度。
- **全芯片 100 MHz 物理签核（[`SIGNOFF_REPORT.md`](synth/pincmp/build_v5_1r1w/SIGNOFF_REPORT.md)）**：
  - SKY130HD 100 MHz（`10.0 ns`，**0 条 `set_false_path`**），OpenRCX 真实 SPEF 签核：Setup WNS **`+0.3122 ns`**、Hold WNS **`+0.3219 ns`**、TNS **`0.0`**、DRC **`0`**、Antenna **`0`**、PDN VDD&VSS **PASS**；
  - 321 信号引脚 + 2 电源引脚与基线 `6_final.sdc` 坐标偏差 `< 0.003 µm`，设计实例面积 `9,019,202 µm²`（+1.17%，利用率 38%）。
- **4 象限 1,000 题算子回归（4,000 / 4,000 PASS）**：
  - `baseline/rtl`、`candidate/rtl`、`baseline/gate`、`candidate/gate` 全部 **1,000/1,000 PASS**；
  - 门级总周期 `44,655,332 → 13,944,257`（总比 **`3.2024×`**，全集几何平均 **`1.8515×`**，`p3_ok` **`6.9737×`**），`0` 题回退 > 5%（最差 `1.0095×`）。
- **MINI-31 / MINI-32 / MINI-33 硬件协议恢复（90 + 90 PASS）**：
  - 在 `signoff_v5_1r1w` RTL（`Vcand_soc_rtl_proto`）和门级网表（`Vcand_soc_gate_proto`）上完成全部 90 题 UART `serial_source` 握手反压（`stalled_cycles = 8,234`）、17 周期/字节响应保持（`stalled_cycles = 141,440`）和中途 `asic_reset_i` 硬复位重发（`completions_before_reset = 0`）：**RTL 90/90 PASS**、**Gate 90/90 PASS**、**`stability_violations = 0`**。
- **52 轮 Nano 端到端闭环（52 / 52 比特一致）**：
  - 12 道冻结会话 + `根号5等于几？`（`[67,69,84,97,90,56,71,51,82,8,4]` → `"我无法获知实时天气。"`）在 4 个象限均 **`token_mismatches = 0`**；
  - 门级 E2E 几何平均提速 **`1.2398×`**（总比 `1.2319×`，`MoE-FFN` `7.4195×`），`sqrt5` 门级耗时 **`100.54 ms`**（5 次门级仿真墙钟中位数 `390.04 s`）。
- **0 失配 30-SAIF 实测功耗（[`cpu_power.json`](cpu_evidence/results/candidate/power/cpu_power.json)）**：
  - 清洗损坏的 OpenRAM `internal_power` 组后：矢量无关功耗 Baseline `163.00 mW` → Candidate `188.92 mW`（3 位简表 `189.0 mW`）；
  - 30 窗口 0 失配门级 SAIF（`541,444` 周期 `0 mismatch`、覆盖率 `98.34%`）均值 **`195.93 mW`**，`sqrt5` 单轮会话能耗 **`19.70 mJ`**。
- **自动评分小计**：`RUBRIC_AUTO_CPU = 10 / 10`（算子 3 + 晋升 2 + 消融因果 2 + Nano 2 + 副作用 1）；`signoff_v5_1r1w` 16/16 晋升门控全部 PASS。

---

## 阶段演进与复现校验

早期 Phase-1（standalone VexRiscv RTL 64 向量 `48,745 → 5,898` cyc 与局部 `p3_dot4` 物理块）结果保留在 [`evidence/`](evidence/SUMMARY.md) 供溯源对照；完整全芯片复现与清单核验请运行：

```bash
# 干净克隆一键核验全部清单并从受跟踪 JSONL 重建 4 象限/功耗/rubric 汇总
bash deliverables/p3-optimize/reproduce.sh --verify-only

# 如需在本机额外重建并重跑 90+90 MINI-31/32/33 RTL+Gate 协议测试
bash deliverables/p3-optimize/reproduce.sh --protocol
```
