# GPU 侧最终提交非优化类证据总汇报告（未修改原版 `vortex_physical_top` · 100 MHz SKY130HD）

> 说明：本报告严格遵循评分细则（附 A，除 GPU 优化加分项外全部条目），所有证据文件均独立存放于 `deliverables/gpu-signoff/gpu_evidence/`，未改动 `source/`、CPU 侧 `deliverables/p3-optimize/`、`deliverables/ask-1plus1-cpu-gpu/` 及既有物理签核产物 `deliverables/gpu-signoff/build/`。

---

## 一、核心结论总览

| 评分维度（非优化） | 完成度 | 关键测量读数（主口径：100 MHz 硬件周期） | 原始证据文件 |
|---|---|---|---|
| **A.6.1 SPEC 合规与版本绑定** | ✅ 100% | INT8/INT32/Q5.11/Q1.15/FP32/BF16-RNE 逐位一致；全工具实测版本与 `SPEC.json`/`vectors.jsonl`/`sessions.json`/`ptq.npz` SHA-256 已绑定 | [`results/toolchain.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/toolchain.json) |
| **A.6.2 算子正确性（RTL 1,000 题）** | ✅ 1000/1000 | 总计 **175,122,348** 周期（`15,485,928` 指令）；与冻结 `gpu.jsonl` 输出状态与数值 **1000/1000** 逐位一致（因独立从零编译未复用 `source/` 预构建产物，周期 `1.751 亿` vs 冻结 `1.794 亿`） | [`results/baseline/rtl/gpu.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/rtl/gpu.json) |
| **A.6.2 算子正确性（布线后门级网表回放）** | ✅ 1000/1000 | 在终版签核扁平门级网表 [`gpu_vortex_pincmp_final.v`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/gpu_vortex_pincmp_final.v) 上逐周期比对 **178,531,625** 周期（含各题复位至内核结束全周期；内核 MPM 周期 `175,122,348`）：**0 不一致**，**0 竞争**（write-first 下 `824,784` 次同址读写冲突，0 次传出端口） | [`results/baseline/gate/gpu.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/gate/gpu.json) |
| **A.6.3 & A.6.7 Nano 13 轮对话与 √5** | ✅ 13/13 | 12 冻结题 100% token/hidden/logits 比特一致；`根号5等于几？` 输出 `[67,69,84,97,90,56,71,51,82,8,4]`（`"我无法获知实时天气。"`），TTFT `65.32 ms`、TPOT `12.06 ms`、E2E `185.89 ms` | [`results/baseline/rtl/gpu_nano.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/rtl/gpu_nano.json) |
| **Sec 06 第 2 页 √5 门级回放与冲突排查** | ✅ PASS | Write-first 运行记下 `948` 个不一致周期（总冲突 `17889` 次）；切换为匹配 RTL 模型的 Read-first 后在 **18,434,861** 周期上 **0 不一致、0 竞争** | [`results/baseline/gate/gpu_nano_sqrt5.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/gate/gpu_nano_sqrt5.json) |
| **A.6.5 瓶颈剖析（SimX + 1000 题周期分布）** | ✅ PASS | P1/P2 中 `__udivdi3` 占 `55.6%–64.5%`；P3 占 1000 题总周期 **54.63%**，核内由被内联的 64 位舍入/除法热循环主导 | [`results/baseline/profiling/gpu_profiling.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/profiling/gpu_profiling.json) |
| **Sec 12 矢量无关与 30 负载 SAIF 签核功耗/能耗** | ✅ PASS | 矢量无关 `1381.48 mW`；30 负载门级 SAIF 覆盖率最低 **100.00%**，平均功耗 **1304.98 mW**（范围 `1304.84–1305.08 mW`），Nano √5 单轮能耗 `242.59 mJ` | [`results/baseline/power/gpu_workload.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/power/gpu_workload.json) |
| **物理签核汇总与不可变索引** | ✅ PASS | 100 MHz Setup `+0.0459 ns` / Hold `+0.0623 ns`，DRC 0，ANT 0，SPEF 0 警告 | [`results/baseline/physical/gpu.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/physical/gpu.json) |

---

## 二、1,000 题四分类与按算子统计（RTL & 布线后门级网表逐周期回放）

- **门级网表**：[`gpu_vortex_pincmp_final.v`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/build/gpu_vortex_pincmp_final.v)（`426,928` 逻辑+宏单元 + `51,983` `diode_2` + `37` OpenRAM 模型，扁平全芯片单顶层 `vortex_physical_top`）

| 题库四分类 | 题数 | RTL 通过 | 门级通过 | 门级比对周期数 | 不一致 / 竞争 | 同址读写冲突数 |
|---|---:|---:|---:|---:|---:|---:|
| 基本功能 (`01–12`) | 360 (36×10) | 360/360 | 360/360 | 69,983,022 | 0 / 0 | 304,372 |
| 数值边界 (`13–24`) | 360 (36×10) | 360/360 | 360/360 | 79,596,519 | 0 / 0 | 325,472 |
| 布局与非法输入 (`25–30`) | 180 (18×10) | 180/180 | 180/180 | 5,480,580 | 0 / 0 | 103,160 |
| 协议与恢复 (`31–34`) | 100 (10×10) | 100/100 | 100/100 | 23,471,504 | 0 / 0 | 91,780 |
| **合计** | **1,000** | **1000/1000** | **1000/1000** | **178,531,625** | **0 / 0** | **824,784** |

- **按算子与 MPM 访存流量**（来源：[`results/baseline/rtl/gpu.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/rtl/gpu.json)）：
  - `P1`（330 题）：总周期 `36,472,097`，几何平均 `92363.3`，DCache `2,623,736 B`，DMA `9,547,008 B`
  - `P2`（340 题）：总周期 `42,987,629`，几何平均 `101619.6`，DCache `3,510,160 B`，DMA `9,964,672 B`
  - `P3`（330 题）：总周期 `95,662,622`，几何平均 `196828.9`，DCache `8,715,648 B`，DMA `9,127,552 B`

---

## 三、Nano 13 轮对话、`根号5等于几？` 如实分析与门级假失败排查

- **Token 编码与如实解释（`"根号5等于几？"`）**：
  - 词表含 106 个字符 + 6 个特殊标记（共 112 个活跃 token，256 槽位）。
  - `"根"`、`"号"`、`"5"` 不在词表内，在输入序列 `[1, 2, 5, 5, 5, 92, 16, 27, 111, 3]` 的 `[2, 3, 4]` 位置被映射为 `UNK=5`（总输入 `10` token，不含特殊标记为 `7`）。
  - 模型仅 1 层 `11,344` 参数且训练集仅含问候/自我介绍/天气/简单算术四类模板，因此稳定输出 11 个 token `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`（不含 EOS 为 `10`），解码 `"我无法获知实时天气。"`——**与 CPU-RTL、CPU-Gate、GPU-RTL、GPU-Gate 全平台逐 token 完全相同**。
- **性能与口径严格区分**（`1 cycle = 10 ns @ 100 MHz`）：
  - **硬件时间（主口径）**：`TTFT = 65.32 ms`（`6,531,803` 周期），`TPOT = 12.06 ms`，`ITL` 中位 `12.05 ms` / 最大 `13.15 ms`，`E2E = 185.89 ms`（`18,589,494` 周期）；`prefill = 153.1 tok/s`，`decode = 82.9 tok/s`，`output = 59.2 tok/s`。
  - **主机仿真墙钟（辅口径，非芯片性能）**：`根号5等于几？` 连续 5 次独立 RTL 仿真中位耗时 `428.68 s`（5 次：`[496.9426, 408.9815, 511.846, 416.0642, 428.68]`）。
- **门级回放与同周期同址读写冲突（Sec 06 第 2 页复现）**：
  - 同一份签核网表与 `18,430,980` 周期轨迹：
    - 默认 `write-first`（[`gatesim`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/harness/gatesim)）：触发 `17889` 次冲突，首处不一致发生在 cycle `86920`，累计 `948` 周期不一致；
    - 仅改用匹配 RTL OpenRAM 行为语义的 `read-first`（[`gatesim_readfirst`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/harness/gatesim_readfirst)）：**`18,434,861` 周期 `0` 不一致、`0` 竞争**。

---

## 四、签核后门级 SAIF 功耗与能耗（OpenROAD + OpenRCX SPEF · tt 25°C 1.8V）

- **矢量无关基准功耗**：[`gpu_vectorless.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/baseline/power/gpu_vectorless.json) → 动态 `1381.03 mW` + 静态漏电 `0.4533 mW` = **`1381.48 mW`**
- **30 负载真实 SAIF 功耗与能耗**（`TOP/vortex_physical_top`，`1,552,112` 引脚标注覆盖率 **100.00%**，移除了 OpenRAM 库异常的 `3e10..2e11` `internal_power` 组并保留漏电与引脚电容）：
  - `P1-MINI-01`（10 种子均值）：功耗 `1305.00 mW`，MINI-01 平均每次 `1.417 mJ`（全 330 题均周期估算 `1.442 mJ/op`）
  - `P2-MINI-01`（10 种子均值）：功耗 `1304.96 mW`，MINI-01 平均每次 `1.401 mJ`（全 340 题均周期估算 `1.650 mJ/op`）
  - `P3-MINI-01`（10 种子均值）：功耗 `1304.98 mW`，MINI-01 平均每次 `2.684 mJ`（全 330 题均周期估算 `3.783 mJ/op`）
  - **Nano `根号5等于几？` 能耗**：单次完整会话 `242.59 mJ`（按 30 负载功耗区间 `242.56–242.61 mJ`），每输出 token（含 EOS ÷11）`22.05 mJ/tok`（不含 EOS ÷10：`24.26 mJ/tok`）。

---

## 五、证据索引与完整性校验

所有主证据 JSON、脚本及本报告均已记录于 [`EVIDENCE_MANIFEST.sha256`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/EVIDENCE_MANIFEST.sha256)，执行 `sha256sum -c EVIDENCE_MANIFEST.sha256` 全部通过；总汇总文件为 [`results/summary.json`](file:///mnt/hotmodels/SOC/deliverables/gpu-signoff/gpu_evidence/results/summary.json)。
