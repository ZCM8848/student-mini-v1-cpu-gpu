# Candidate (optimized, pincmp signoff_v5) — task-2304 & task-2336 补齐产物清单

本清单汇总基于全芯片 pincmp **signoff_v5** (`synth/pincmp/build_v5_1r1w/`,
`cpu_soc_pincmp_v5_final.v`, 61,662 逻辑实例, 37 硬宏, dot16 + m2sPipe bypass, DRC 0 /
antenna 0 / setup +0.312 ns / hold +0.322 ns) 补齐的四类最终签核与汇总产物。

**不覆盖原则**：以下产物全部写入 `candidate/gate/`、`candidate/power/`、`candidate/physical/` 及汇总 `results/*.json`，并同步刷新 `release.json`（保留 `evidence/phys/power.json` dot4 增量块与全部 baseline/GPU 产物未改动）。

---

## task-2304 — 13 路 Nano 会话 + 5 次 sqrt5 门级时延基准  ✅

**对象**：candidate 全芯片门级网表（`cpu_soc_pincmp_v5_final.v`），闭环 Verilator
gatesim `Vcand_soc_gate` + 25 ROM + 12 OpenRAM + DFI SDRAM 模型，13 会话 = 12 组
`sessions.json` + `根号5等于几？`。

| 产物 | 路径 | 内容 |
|---|---|---|
| 聚合结果 | `candidate/gate/cpu_nano.json` | 13 会话，bit_identical=true，TTFT/TPOT/ITL/op_cycles/speedup |
| 1000 题回归 | `candidate/gate/cpu_ops.json` | 1000/1000 PASS，含回归门（>5% 慢 = 0） |
| 5× sqrt5 墙钟 | `candidate/gate/cand_gate_sqrt5_walls.log` | 5 次：387.36–399.50 s，median 390.04 s |
| 原始 13 会话 | `candidate/gate/cand_gate_nano_all.jsonl` | 逐会话 cycles/tokens/step_cycles/hidden |
| 原始 1000 题 | `candidate/gate/cand_gate_ops_all.jsonl` | 逐题 status/cycles/bits |
| sqrt5 单次 | `candidate/gate/cand_gate_sqrt5_r0.jsonl` | sqrt5 run-0 详情 |
| 证据说明 | `candidate/gate/EVIDENCE.md` | 方法、结果、复现命令、边界 |

**关键数**：13 会话全 token 一致；sqrt5 E2E = **100.54 ms** (10,054,160 cyc);
vs baseline 门级提速 E2E 总周期比 **1.2319×**、E2E 几何平均 **1.2398×**、MoE-FFN **7.4195×**；
5 次 sqrt5 硬件周期稳定 10,143,186 cyc。

---

## task-2336 — 30 窗口 SAIF 活动度回放 + 32 线程 OpenROAD 签核功耗  ✅

**对象**：candidate 全芯片门级网表 + OpenRCX SPEF + clean SDC，tt 25°C 1.8 V,
100 MHz。SAIF 由 gatesim 回放 `port-trace.txt`（30 个 P1/P2/P3 MINI-01 workload
的完整 traced replay，548,559 周期）产出，OpenROAD `report_power` 在
`post_signoff_v5.odb` 上 32 线程运行。复用已有 `run_v5_power.tcl`（未改动）。

| 产物 | 路径 | 内容 |
|---|---|---|
| 全芯片综合功耗 | `candidate/power/cpu_power.json` | baseline 163.0 mW + candidate vectorless 189.0 mW + 30-SAIF 全量数据 |
| 全芯片 vectorless | `candidate/power/cpu_vectorless.json` | 189.00 mW（dynamic 188.50 + leakage 0.422） |
| 30-SAIF 工作负载 | `candidate/power/cpu_workload.json` | 30 窗口逐窗口 0-mismatch SAIF 功耗 + sqrt5 能耗 19.70 mJ |
| gatesim 元数据 | `candidate/power/gatesim_v5.json` | 541,445 cyc, **0 mismatched**, **0 races**, 30 窗口, 67,302 实例, 233,420 pins |
| gatesim program | `candidate/power/gatesim_prog_v5_summary.json` | 102,793 nets / 85,293 elements / 16,173 flops / 37 macros |
| vectorless 日志 | `candidate/power/vectorless_v5_run.log` | OpenROAD vectorless transcript |
| 30-SAIF 日志 | `candidate/power/v5_saif30_run.log` | run_v5_power.tcl 完整 transcript |
| 证据说明 | `candidate/power/EVIDENCE.md` | 方法链、结果表、边界 |
| 解析器 | `harness/parse_v5_power.py`（新） | log → JSON（不重跑） |
| vectorless 脚本 | `harness/run_pincmp_v5_vectorless.tcl`（新，辅助） | vectorless-only 快速版 |

**关键数**：
- vectorless **189.00 mW**（Sequential 72.9 + Combinational 8.2 + Clock 107.4 + Macro leakage 0.422；对比 baseline vectorless **163.00 mW**）
- 30-SAIF（0 失配校验 `mismatched_cycles=0`）mean **195.93 mW**（median **193.50 mW**, range **192.00–202.00 mW**；P1 192.90 / P2 193.50 / P3 201.40 mW），annotation coverage **98.34%** (`233,741 / 237,686`)
- Nano sqrt5 单轮能耗 **19.70 mJ** (19.6995 mJ) @ 100.54 ms (10,054,160 cyc)

**对比**：此前 `evidence/phys/power.json` 只对 dot4 小块（4982 cell）做默认翻转率
估计 0.575 mW，全 SoC 沿用 baseline 单点 184.026 mW。现补齐为真全芯片
vectorless + 30-SAIF 真实活动度功耗。

---

## 复现（两条链均不覆盖现有产物）

```bash
# task-2304：聚合（sim 数据已在 scratch/，Dec-8 跑完）
cd deliverables/p3-optimize/cpu_evidence/harness
python3 analyze_soc_grid.py \
  --ops  ../scratch/cand_gate_ops_all.jsonl \
  --nano ../scratch/cand_gate_nano_all.jsonl \
  --wall ../scratch/cand_gate_sqrt5_walls.log \
  --base-ops  ../scratch/base_gate_ops_all.jsonl \
  --base-nano ../scratch/base_gate_nano_all.jsonl \
  --out-ops  ../results/candidate/gate/cpu_ops.json \
  --out-nano ../results/candidate/gate/cpu_nano.json

# task-2336：OpenROAD vectorless + 30 SAIF（SAIF 已在 scratch/saif_v5/）
SAIF_DIR=$(pwd)/../scratch/saif_v5 /home/soclab/.local/bin/openroad -exit run_v5_power.tcl \
  > ../results/candidate/power/v5_saif30_run.log 2>&1
python3 parse_v5_power.py
```

## 边界

- 门级网表为布线后 `cpu_soc_pincmp_v5_final.v`（signoff_v5）；ROM/SRAM 用行为模型，
  非 SDF 标准时序反标。
- 功耗对象为**整颗 CPU die**（mapped VexRiscv SoC top 标准单元 + 12 OpenRAM SRAM
  + 25 ROM bank），不是 dot4 增量块。
- `source/` 全程只读。
