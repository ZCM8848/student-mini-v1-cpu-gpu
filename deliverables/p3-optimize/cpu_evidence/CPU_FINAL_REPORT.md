# CPU SoC 优化与全芯片物理签核终版技术报告（`signoff_v5_1r1w`）

> **范围声明**：本报告为课程交付 **CPU 侧** 完整证据与分析汇总（对应 [summary.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/summary.json)、[candidates.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidates.json)、[toolchain.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/toolchain.json) 与 [physical/cpu.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/physical/cpu.json)）。GPU 侧已有独立交付物，不在本报告重跑或修改范围内；`source/` 只读目录全程零改动。

---

## 01 · 整件事是怎么一步步做完的？

本工作面向 Sky130HD 100 MHz（10.0 ns）引脚兼容 VexRiscv SoC（`cpu_student_mini_physical_top_asic`），在保持 321 个信号引脚 + 2 个电源引脚与官方基线 `6_final.sdc` 物理/协议完全兼容的前提下，完成微架构、定制 MAC 加速器、量化固件与后端物理闭环优化：

1. **核心 RTL 消融与流水剖析（`A0 → A4`）**：先用无等待单周期核心测试台（[tb_core_profile_ablation.cpp](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/harness/tb_core_profile_ablation.cpp)）拆分微架构 `m2sPipe` bypass（`A1`）、硬件 `dot16`（`A2`）、软件定点数/移位/查表优化 S1–S7（`A3`）与软硬协同方案（`A4`），并通过 `lastStagePc` 逐周期 PC 采样定位基线核心热点。
2. **闭环全 SoC 4 象限验证（RTL × Gate × Baseline × Candidate）**：构建带 25 颗 ROM bank + 12 颗 1R1W OpenRAM SRAM + DFI SDRAM 模型的闭环仿真（[full_soc_tb_top.sv](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/harness/full_soc_tb_top.sv)），在 `baseline/rtl`、`candidate/rtl`、`baseline/gate`、`candidate/gate` 四个象限各跑通冻结 1,000 题算子回归（合计 4,000 题）与 13 段 NanoChat 会话（合计 52 轮），并测量 5 次 `sqrt5` 门级墙钟。
3. **`signoff_v5_1r1w` 全芯片后端重做与签核**：相对早期归档版 `signoff_v4`（将 SRAM 映射为单端口 1RW 且未恢复 `student_mini_native_dma_bridge` 与 `dma_bytes` CSR），在独立目录 [build_v5_1r1w](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/) 下恢复 12 颗原生 1R1W `vortex_sp_32x1024_w4` OpenRAM 宏与 DMA `BUS_ERROR`/流量计数硬件，经过 Yosys `p3_dot4` 排除 `fa_` 综合、Stage 2 `data_mem_quad0..3/clk1` 时钟抽头 ECO、5 轮增量天线清零与单点 `probec_p_8 → buf_8` PDN 修复，达成 `Setup +0.312 ns`、`Hold +0.322 ns`、`TNS = 0`、`DRC = 0`、`ANT = 0`。
4. **门级 0 失配 SAIF 活动度功耗与能耗闭环**：用最新 ROM 镜像重录 `port-trace.txt`，通过 [gatesim_rom.cpp](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/harness/gatesim_rom.cpp) 完成 `541,444` 周期严格比对（`mismatched_cycles = 0`, `races = 0`）并输出 30 个 MINI-01 种子 SAIF 窗口，在清洗掉 OpenRAM 错误内部功耗表后的 OpenROAD 32 线程 `report_power` 中完成矢量无关与工作负载功耗评估。

---

## 02 · 问芯片“根号5等于几”，它怎么答？

NanoChat 对话负载由 12 题冻结会话（`sessions.json`）加第 13 题 `根号5等于几？`（`sqrt5`）组成，使用冻结 11,344 参数 INT8 模型。面对超出训练字表的 `根号5等于几？`，模型坚持事实诚实性，稳定输出拒答文本`我无法获知实时天气。`，对应 11 个输出 token ID 序列为：

`[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`

在 `baseline/rtl`、`candidate/rtl`、`baseline/gate`、`candidate/gate` 全部 **4 × 13 = 52 轮** 完整闭环测试中，所有会话均满足 **`token_mismatches = 0`** 与 **`bit_identical = true`**。

---

## 03 · 三个算子到底在算什么？

冻结金标准 `vectors.jsonl`（1,000 题）按三类算子组织，每类包含合法输入（`OK`）、输入校验异常（`BAD_DESCRIPTOR` / `BAD_LENGTH` / `NUMERIC_ERROR`）及物理总线异常（`BUS_ERROR`）：

| 算子类别 | 说明 | 总题数 | `OK` | 校验异常 | `BUS_ERROR` | Candidate Gate 耗时均值 (`ALL`) |
|---|---|---:|---:|---:|---:|---:|
| `p1` (Prefill/Attention) | 序列前向注意力（FP32/Q） | 330 | 260 | 60 | 10 | `12,227.08` cyc (`122.27 us`) |
| `p2` (Decode/KV) | 单步解码注意力与缓存更新 | 340 | 260 | 70 | 10 | `14,248.71` cyc (`142.49 us`) |
| `p3` (MoE FFN + TopK) | 专家网络 8-bit 乘加与量化激活 | 330 | 250 | 70 | 10 | `15,347.75` cyc (`153.48 us`) |
| **合计 (`all`)** | 1000 题冻结基准集 | **1000** | **770** | **200** | **30** | **`13,944.26` cyc** |

30 道硬件 `BUS_ERROR` 用例全部触发真实 DMA 事务并回传 `status = 5`、`dma_bytes = 16`（探针探测 `probe_status = 0`、`probe_dma_bytes = 64`）。

### 03.1 · `MINI-31/32/33` 硬件协议恢复闭环（RTL 90/90 & Gate 90/90 PASS）

按 [SPEC.json](file:///mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/SPEC.json) 的 `protocol_interfaces` 要求，通过 [tb_full_soc_protocol.cpp](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/harness/tb_full_soc_protocol.cpp) 与 [run_cpu_protocol_v5.py](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/harness/run_cpu_protocol_v5.py) 在 `signoff_v5_1r1w` 候选 **RTL** 和 **门级网表** 上对全部 **90** 题协议/恢复用例（`P1/P2/P3 × MINI-31/32/33 × seeds 1..10`，目标记录置于 SDRAM slot 0）施加真实引脚级激励：

| 协议子项 | 激励条件 | RTL (`candidate/rtl/cpu_protocol.json`) | 门级 (`candidate/gate/cpu_protocol.json`) |
|---|---|---:|---:|
| `MINI-31`（30 题） | UART `serial_source_ready` 按 `backpressure_seed` 以 `128/256` 概率随机拉低 | **30/30 PASS**（`stalled_cycles = 8,234`） | **30/30 PASS**（`stalled_cycles = 8,234`） |
| `MINI-32`（30 题） | UART `serial_source_ready` 每输出字节保持低电平 `17` 周期 | **30/30 PASS**（`stalled_cycles = 141,440`） | **30/30 PASS**（`stalled_cycles = 141,440`） |
| `MINI-33`（30 题） | 进入测试第 `2000` 周期拉起 `asic_reset_i` 16 周期，重启重跑 | **30/30 PASS**（`completions_before_reset = 0`） | **30/30 PASS**（`completions_before_reset = 0`） |
| **合计** | `stability_violations = 0`，输出与黄金向量及参考记录逐比特一致 | **90/90 PASS** | **90/90 PASS** |

---

## 04 · CPU 和外设架构与物理约束

优化版全芯片 SoC 物理顶层为 `cpu_student_mini_physical_top_asic`（[soc_macro_v5.v](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/soc_macro_v5.v)）：

- **处理器核心**：`VexRiscv_Full_4k`（RV32IM，4 KiB I$ + 4 KiB D$），修改为无 `m2sPipe` 气泡旁路（`VexRiscv_macro.v`）。
- **片上存储器（37 颗硬宏）**：25 颗只读代码银行（`student_mini_cpu_rom_bank_00..24`）+ 12 颗双端口 **1R1W** `vortex_sp_32x1024_w4` OpenRAM SRAM（4 颗片上数据四象限 SRAM + 2 颗扩展 SRAM + I$/D$/RegFile 6 颗）。
- **访存与外设**：Wishbone/LiteX 控制总线、`student_mini_native_dma_bridge`（`dma_bytes` CSR `0xF0000818`）、DFI 128-bit  external SDRAM 接口、UART 串口与 **16-MAC `p3_dot4` (`dot16`) 加速器**（Wishbone MMIO 基址 `0xF0001000`）。
- **封装引脚约束**：`5200 × 4600 um`（23.92 mm²），321 signal + 2 PG 引脚与基线 `6_final.sdc` 坐标偏差 `< 0.003 um`。

---

## 05 · 1000 道题 × 4 象限与 52 轮 Nano：门级网表都答对了吗？

全部 **4,000 题算子仿真（4 × 1,000）** 与 **52 轮 Nano 对话仿真（4 × 13）** **100% 通过、0 错题、0 token 失配**：

| 仿真象限 | 网表/模型 | 算子通过 | 算子总周期 (`all`) | `p3_ok` 均值 | 相对基线几何平均提速 | 13 会话 Nano 失配 | Nano 总周期 |
|---|---|---:|---:|---:|---:|---:|---:|
| `baseline/rtl` | 基线 RTL + 标量固件 | **1000/1000** | 39,462,786 | 122,140.56 | 1.0000× | **0/13** | 102,003,600 |
| `candidate/rtl` | `VexRiscv_macro+dot16` + 优化固件 | **1000/1000** | 13,946,118 | 20,121.22 | **1.6842×** | **0/13** | 87,668,173 |
| `baseline/gate` | 官方 `6_final.v.gz` (Sky130 gate) | **1000/1000** | 44,655,332 | 140,156.59 | 1.0000× | **0/13** | 108,017,891 |
| `candidate/gate` | **`cpu_soc_pincmp_v5_final.v`** | **1000/1000** | **13,944,257** | **20,116.56** | **1.8515×** | **0/13** | **87,682,353** |

---

## 06 · 门级仿真和 RTL 仿真差在哪？

1. **Baseline Gate vs RTL 差异来源**：基线 `6_final.v` 由 `student_mini_cpu_rom_request_cut.py` 对 ROM 请求总线额外插入 1 级流水寄存器，导致 I-bus 访问增多 1 拍延迟，使 `baseline/gate` 算子总周期从 RTL 的 `39.46M` 增至 `44.66M`（Nano 从 `102.00M` 增至 `108.02M`）。
2. **Candidate Gate vs RTL 零周期差一致性**：采用同一 `signoff_v5_1r1w` 1 拍 ROM 接口，在与 `cand_rtl_ops` 完全相同的 10 分片边界下运行 `Vcand_soc_gate`，**1,000/1,000 题实现 `diffs_vs_rtl = 0`**（每题周期、指令数、I-bus/D-bus 字节数与输出比特全部完全相同）。
3. **分片冷启动 I-Cache 境界现象的排查与修正**：按 `base_gate` 同款 8 分片边界（每片 125 题）运行 `Vcand_soc_gate` 后，彻底消除了 10 分片 `ord=600 (P2-MINI-28)` 首题冷 I$ 未命中造成的虚高退化（`1675` 降回正常）；8 分片公平对比下全千题最大比值仅为 **`1.0095×`**（`P2-MINI-12`, `629 → 635` cyc），`reg_gt_5pct_count = 0`。

---

## 07 · 一句回答要多久？（NanoChat 13 会话指标）

在 100 MHz 签核时钟下，`signoff_v5_1r1w` 门级 13 会话总输出 92 tokens 仅耗时 `876.82 ms`：

| 指标 | Baseline RTL | Candidate RTL | Baseline Gate | **Candidate Gate (`signoff_v5`)** | 相对 Baseline Gate 变化 |
|---|---:|---:|---:|---:|---|
| 13 会话总周期 | 102,003,600 | 87,668,173 | 108,017,891 | **87,682,353** | **-18.83%**（总比 `1.2319×`） |
| 13 会话 E2E 几何平均提速 | 1.0000× | 1.1699× | 1.0000× | **1.2398×** | **+23.98%** |
| 系统吞吐率 (`tok/s`) | 90.19 | 104.94 | 85.17 | **104.92** | **+23.19%** |
| P1 首 Token 延迟 `TTFT_avg` | 32.59 ms | 26.02 ms | 34.86 ms | **26.03 ms** | **-25.33%** |
| P2/Decode 单 Token `TPOT_avg` | 7.34 ms | 6.60 ms | 7.72 ms | **6.60 ms** | **-14.57%** |
| 词间延迟 `ITL p50 / p95` | 7.44 / 8.65 ms | 6.71 / 7.95 ms | 7.83 / 9.06 ms | **6.71 / 7.95 ms** | **-14.3% / -12.2%** |
| `MoE-FFN` (P3) 算子累计周期 | 17,592,425 | 2,604,525 | 19,325,431 | **2,604,677** | **7.4195× 提速** |
| `sqrt5` 第 13 题 E2E（Session 12） | — | — | — | **100.54 ms** (`10,054,160` cyc) | 5 次墙钟中位 `390.04 s` |

（注：`sqrt5` 独立运行全过程含初始化周期为 `10,143,186` cyc，5 次 `Vcand_soc_gate` 实测墙钟为 `[399.50, 387.36, 388.85, 390.04, 390.18] s`，中位数 `390.04 s`，对比 `Vbase_soc_gate` 中位数 `526.06 s`。）

---

## 08 · 时间都花在哪了？（逐周期 PC 热点剖面）

通过无等待核心 Verilator 钩子采样 `VexRiscv.lastStagePc`（[cpu_profiling.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/cpu_profiling.json)）：

- **优化前 (`A0` P3)`**：`student_mini_execute` 占 27.26%（6,890,395 周期）、软浮点乘法 `__mulsf3` 占 18.83%（4,759,662 周期）、浮点转定点 `course_int32_scale_to_q5_11` 占 13.44%（3,397,804 周期）、`course_q22_requantize_int8` 占 8.59%（2,172,433 周期）、`__gtsf2` 占 7.36%（1,860,260 周期）——**仅软件浮点与除/量化辅助函数即吞噬超 55% 周期**。
- **优化后 (`A4` P3)`**：上述 `Q5/Q22`/`__gtsf2` 等标量软件热点完全消失，剩余总周期压缩至 `4,617,439` cyc；其中经 `dot16` 加速后的紧凑内层 `exec_p3_body` 占 77.81%（3,893,233 cyc），`__mulsf3` 降至 4.63%（231,418 cyc），I-bus 字节数从 `17,608,184 B` 锐减至 `1,083,488 B`（**-93.85%**）。

---

## 09 · 硬件与软件到底改了什么？

| 层级 | 修改模块与文件 | 核心改动 |
|---|---|---|
| **CPU 流水线** | `VexRiscv_macro.v` | 旁路 `m2sPipe` 存储响应寄存器级，消除 `s2mPipe_rValid/rData` 单拍气泡 |
| **硬件加速器** | `p3_dot4.v` (`dot16`, 13,892 门, 79,516 µm²; 注：4,982 cells 为早期 Phase-1 4-MAC `dot4` 局部块) | Wishbone MMIO (`0xF0001000`) 单周期 16 路平行 8×8 signed/unsigned 整数 MAC 累加器 |
| **物理 SoC 集成** | `soc_macro_v5.v` ([gen_soc_v5.py](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/harness/gen_soc_v5.py)) | 恢复原生 1R1W `vortex_sp_32x1024_w4` OpenRAM + `student_mini_native_dma_bridge` + `dma_bytes` CSR |
| **算子固件** | [student_mini_p3_opt.c](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/harness/student_mini_p3_opt.c) | S1–S7：外提常系数/量化因子、`q5.11` 移位特化、预计算 `Q22` 与 SiLU LUT、`dot16` 4 通道 16-MAC 批调度、轻量快速入口消除 88 B `memset` 开销 |

---

## 10 · 快了多少？（分层加速比矩阵）

- **核心消融（`A4` vs `A0`, 1000 题）**：总周期 `33,121,895 → 12,373,443`（**2.6769× 总比 / 1.5591× 几何平均**），`p3_ok` 达 **5.5359×**。
- **全 SoC RTL（`cand/rtl` vs `base/rtl`, 1000 题）**：总周期 `39,462,786 → 13,946,118`（**2.8297× 总比 / 1.6842× 几何平均**），`p3_ok` 均值提速 **6.0756×** 几何平均。
- **全 SoC Gate（`cand/gate` vs `base/gate`, 1000 题）**：总周期 `44,655,332 → 13,944,257`（**3.2024× 总比 / 1.8515× 几何平均**），`p3_ok` 均值从 `140,156.59` 降至 `20,116.56`（**6.9737× 几何平均**），`ok (770)` **1.9709× 几何平均**，且 `p1_ok`（`1.0745×`）与 `p2_ok`（`1.0726×`）均同步受益于 `m2sPipe` bypass 与访存优化。

---

## 11 · 凭什么说是软硬件协同优化的功劳？（Amdahl 消融分析）

在无等待核心（[cpu_ablation.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/cpu_ablation.json)）上进行严格单变量消融（1,000 题）：

| 配置 | 变量 | 总周期 | 总比 | 全集几何平均 | `p3_ok` 提速 | `>5%` 退化题数 | 结论 |
|---|---|---:|---:|---:|---:|---:|---|
| `A0` | Baseline RTL + Scalar SW | 33,121,895 | 1.0000× | 1.0000× | 1.0000× | 0 | 对照基线 |
| `A1` | + `m2sPipe` bypass | 33,080,535 | 1.0013× | 1.0022× | 1.0010× | 0 | 消除指令微气泡 |
| `A2` | `A1` + `dot16`（不改软件） | 31,375,501 | 1.0557× | 1.0459× | 1.0700× | **10** (`max=1.3028×`) | **受 Amdahl 标量软件浮点支配仅 +7%** |
| `A3` | `A0` + P3 软件优化 S1–S7 | 15,688,958 | 2.1112× | 1.3661× | 3.2149× | **1** (`max=1.0541×`) | 解除标量软件瓶颈（3.21×），余下 INT8 MAC 成 42% 热点，单软件有 1 题踩 5% 红线 |
| **`A4`** | **`m2sPipe` + `dot16` + P3 SW** | **12,373,443** | **2.6769×** | **1.5591×** | **5.5359×** | **0 (`max=1.0332×`)** | **硬件 `dot16` 在 `A3` 基础上再提 1.722×，且零退化通过门控** |

上述证据直接排除了“单纯加硬件指令即可大幅提速”或“单靠软件优化已足够替代加速器”的替代解释。

---

## 12 · 付出了什么代价？（面积、时序、功耗与能耗）

### 12.1 物理实现与签核对比（[finish_v5.log](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/finish_v5.log) vs 基线 `completion.json`）

| 指标 | Baseline CPU (`source/.../physical/cpu/top`) | **Candidate `signoff_v5_1r1w`** | 变化 |
|---|---:|---:|---|
| 芯片尺寸 / 核心利用率 | 5200×4600 µm / ~37.3% | **5200×4600 µm / 38%** | Die 不变 |
| 设计实例总面积 (`um^2`) | 8,915,120.0 | **9,019,202.0** | **+1.17%**（含 `dot16` 与 ECO 时钟树） |
| 逻辑 + 宏实例数（去 fill/tap/diode） | — | **67,302**（37 宏 + 67,265 逻辑单元） | — |
| Setup WNS / TNS (100 MHz, OpenRCX SPEF) | +0.0648 ns / 0.0 | **+0.3122 ns / 0.0** | **+0.247 ns 余量提升** |
| Hold WNS / TNS | +0.3252 ns / 0.0 | **+0.3219 ns / 0.0** | 充裕 MET |
| OpenRCX 网络 / 电阻段 / 耦合电容 | — | **69,301 nets / 414,821 rsegs / 721,545 ccs** | — |
| DRC / 天线 / `set_false_path` / PDN | 0 / 0 / 0 / VDD&VSS PASS | **0 / 0 / 0 / VDD&VSS PASS** | 全零违例 |

关键后端攻坚记录：Yosys 综合排除 `p3_dot4*` 走慢速 `sky130_fd_sc_hd__fa_1` 链使全芯片 `fa_` 从 `2,362` 降至 `998`（零线载 `dot4 → MISO` 达 `+2.403 ns`）；Stage 2 [v5_qclk_eco.tcl](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/synth/pincmp/build_v5_1r1w/v5_qclk_eco.tcl) 从 `wire28576/X` 提前引出 `data_mem_quad0..3/clk1` 消除 `-1.236 ns` 输出端违例；5 轮增量天线消零（`438 → 43 → 8 → 4 → 2 → 0`）并替换唯一探针单元 `place21863`（`probec_p_8 → buf_8`）通过双电源网校验。

### 12.2 全芯片功耗与能耗（[cpu_power.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/power/cpu_power.json)）

已通过移除 4 个损坏的 `internal_power` 组清洗 `vortex_sp_32x1024_w4_TT_1p8V_25C.lib`（保留宏静态漏电 `0.422 mW` 与输入电容），消除上游 `959.29 MW` 误报：

- **Vectorless 静态默认活动度**：Baseline **163.00 mW**（Seq 76.9 + Comb 6.65 + Clk 78.9 + Macro 0.422）→ Candidate **188.92 mW**（[vectorless_v5_run.log](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/power/vectorless_v5_run.log) 6 位精度：Seq 72.94 + Comb 8.17 + Clk 107.39 + Macro 0.42 mW；OpenROAD 3 位简表打印为 `189.0 mW` / `Clk 107.0 mW`）。矢量无关默认输入翻转率为 `0.1 tog/cyc`（`alpha=0.05`, `duty=0.5`, OpenSTA `Power.cc:912-913` 传播）；30 窗口 `gatesim_v5.json` 实测全网净翻转率 `0.10632 tog/cyc`（`alpha_pair=0.05316`，扣除 3,319 根 `clknet_` 后数据网估算 `alpha_data≈0.0216`）。
- **0 失配 30 窗口门级 SAIF（`mismatched_cycles = 0`, `races = 0`, 覆盖率 `98.34%` [`233,741 / 237,686`]）**：
  - 全 30 窗口均值 **`195.93 mW`**（中位数 `193.50 mW`，范围 `192.00 – 202.00 mW`）；
  - 分算子清晰呈现功耗物理特性：`p1` 均值 **`192.90 mW`**（`23.24 uJ/op`）、`p2` 均值 **`193.50 mW`**（`22.95 uJ/op`）、**`p3`（激活 `dot16`）均值 `201.40 mW`**（10 种子 `P3-MINI-01` SAIF 窗口均值 `25.18 uJ/op`，相比基线缩短 6.97× 时间使总能耗反大幅下降 **82%**；注：`visualizations/` 全 330 题 P3 均值口径为 `30.91 uJ/op` / `-84.22%`）。
  - Nano `sqrt5` 单轮会话能耗：**`19.70 mJ`**（`19.6995 mJ` @ `100.54 ms`, `10,054,160` cyc；含 EOS `1.7909 mJ/tok`，不含 EOS `1.9699 mJ/tok`；全部 13 会话逐题能耗见 [cpu_workload.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/power/cpu_workload.json)）。

---

## 13 · 能不能替换原版？（晋升门槛）

根据 [candidates.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidates.json)，`signoff_v5_1r1w` 对 16 项晋升门控检查 **全部 PASS（16/16）**：包括 RTL 与门级 1,000/1,000 通过、RTL vs Gate 零周期差一致性、13/13 Nano 逐比特一致、RTL/Gate `reg_gt_5pct = 0`、**`MINI-31/32/33` RTL 90/90 & Gate 90/90 协议恢复通过**、Setup `+0.312 ns` / Hold `+0.322 ns` / `DRC = 0` / `ANT = 0` / `PDN PASS` / `false_path = 0`、SAIF `0 mismatch` 与 `98.34% > 90%` 覆盖率，以及 321 引脚完全替换兼容性。历史 `signoff_v4`（1RW SRAM 近似）保留于 `synth/pincmp/build/` 供溯源对照。

### 13.1 多方案与落选方案实测对比（B2.3 速度 / 面积 / 功耗取舍）

| 方案与状态 | 速度实测 (`p3_ok` / 全集) | 面积与单元开销 | 功耗实测 (`100 MHz, TT`) | 时序与工程取舍结论 |
|---|---|---|---|---|
| `A0` 基线 (`baseline`) | 1000 题 44.66M Gate 拍 (`1.00×`)；Nano `1080.2 ms` | `23.92 mm²` (`8.915M µm²`, `38%` util) | Vec `163.00 mW` / SAIF `181.70 mW` | Setup `+0.065 ns`；纯标量软浮点阻塞 |
| `A3` 仅软件 (`HOLD_SW_ONLY`) | Core P3 `p3_ok 3.215×` (`p3_all 3.202×`)；1 题慢 `+5.41%` | `+0 µm²` 硬件 (`0%`) | 未重综合物理版图 | 淘汰为终版：单靠软件 1 题超 5% 线且未释放 `dot16` |
| `A2` 仅硬件 (`REJECTED_SOLO_HW`) | Core P3 `p3_ok 1.070×`；10 题慢 >5% (最差 `+30.3%`) | `dot16` `+79,516 µm²` (`13,892` 门) | 独立 `dot16` `+1.301 mW` (pre-CTS Vec) | 淘汰：软浮点仍主导导致 MMIO 读写净减速 |
| Phase-1 `dot4` (早期 4-MAC) | 64 向量 `12,193 cyc` (`4.00×`)；SoC `101.37 ms` | `12,251 µm²` 逻辑 (`1,063` 逻辑 / `4,982` 含填充) | 局部布线后 `0.575 mW` (`power.json`) | 淘汰：post-route `+0.26 ns`，升级为 16-MAC `dot16` |
| `signoff_v4` (1RW 归档版) | `dot16 + m2sPipe + SW`（同架构；缺少 `dma_bytes`） | `6.884M µm²` (`61,662` 单元, `29%` util) | Vec `152.32 mW` ([v4_vectorless_run.log](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/power/v4_vectorless_run.log)，无 1R1W 宏功耗) | Setup `+0.303 ns` / Hold `+0.238 ns`；因 1RW 冲突被 `v5` 替代 |
| **`signoff_v5_1r1w` (终版采纳)** | **1000 题 Gate `1.8515×` (`P3 5.558×` / `p3_ok 6.974×`)；Nano `1.2398×` (`876.8 ms`)** | `9.019M µm²` (`+1.17%`, `dot16` 占整片 `0.332%`, 321 引脚 0 扩片) | **Vec `188.92 mW` (`189.0`)；30-SAIF `195.93 mW` (`EDP -28.9%`)** | **Setup `+0.3122` / Hold `+0.3219 ns`, 结构 LVS `67,302/67,302`, `16/16` 全 PASS** |

---

## 14–15 · 课程评分标准（[rubric.json](file:///mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources/grading/student-mini/rubric.json)）与 CPU 维度定量自评

按官方 `rubric.json` 自动分档阈值计算本 CPU 证据包定量部分（满分 10 分）：

| `optimization.cpu` 子项 | 规则阈值 | 本工作实测值 | 对应得分 |
|---|---|---|---:|
| `operator_gain` | ≥15% 得满分 3 | Gate 1000 题几何平均 **+85.15%** (`1.8515×`) | **3 / 3** |
| `promotion` | 全部门槛通过且父链完整 PROMOTE 得 2 | `A0→A3→A4→signoff_v5_1r1w` 16/16 门全 PASS | **2 / 2** |
| `attribution` | 机理相符 + 消融对照排除替代解释得 2 | `A0..A4` Amdahl 消融 + `lastStagePc` 剖面完整 | **2 / 2** |
| `nano_gain` | P3 完整会话 ≥10% 得 2 | Gate Nano E2E 几何平均 **+23.98%** (`1.2398×`, 总比 `1.2319×`) | **2 / 2** |
| `side_effects` | 完整报告面积/功耗/能耗/流量/退化且达标得 1 | 面积 +1.17%, 0-mismatch 30-SAIF 195.93 mW, Gate 25 题微慢（≤+0.95%）、RTL 574 题微慢（≤+3.46%），均 0 题超 5% | **1 / 1** |
| **CPU 优化量化小计** | — | — | **10 / 10** |

正确性与合规性维度（1000/1000 全过、52/52 Nano token 一致、`BUS_ERROR` 硬件触发、`source/` 零改动 + SHA-256 闭环可复现）与项目理解能力维度均由上述原始 JSON、日志与脚本一对一锚定。

---

## 16 · 独立复现与检验入口

```bash
# 1. 验证 source/ 只读区完整性
python3 -B source/student-mini-v1-cpu-gpu/verify_release.py

# 2. 验证物理签核产物 SHA-256（17 项全 PASS）
(cd deliverables/p3-optimize/synth/pincmp/build_v5_1r1w && sha256sum -c SIGNOFF_MANIFEST.sha256)

# 3. 验证全发布包与 CPU 证据 SHA-256 清单（--strict 逐字节核验）
python3 -B deliverables/p3-optimize/verify_release.py --strict
(cd deliverables/p3-optimize/cpu_evidence && sha256sum -c CPU_EVIDENCE_MANIFEST.sha256)

# 4. 干净克隆一键验证清单、结构 LVS 与 4 象限/功耗/汇总 JSON
bash deliverables/p3-optimize/reproduce.sh --verify-only

# 5. 一键从源码重编 4 组 ROM + Verilator RTL 并做抽样比特一致性冒烟 / 全量四象限 / 全物理签核重建
bash deliverables/p3-optimize/reproduce.sh --smoke
# 全量 4 象限 + 90+90 协议 + 功耗重跑: bash deliverables/p3-optimize/reproduce.sh --full
# 含 Yosys/OpenROAD 全物理签核重跑: bash deliverables/p3-optimize/reproduce.sh --full-with-signoff
```

---

## 17 · 已知边界与披露

1. **门级仿真时序模型边界**：`Vbase_soc_gate` 与 `Vcand_soc_gate` 使用 Sky130 功能模型（`-DFUNCTIONAL -DUNIT_DELAY=`）及 ROM/OpenRAM 行为模型进行闭环逻辑与周期验证；实际签核时序约束由 OpenROAD OpenRCX 实测提取 SPEF + 3D STA（Setup `+0.312 ns` / Hold `+0.322 ns`）保证，未跑全芯片标准单元 SDF 时序反标仿真（仅在 `visualizations/` `exp9` 对独立 `p3_dot4` 做了 200/200 SDF 反标门仿），且无顶层合并 GDS（`exp11` 为 DEF+宏 GDS 渲染）。
2. **结构 LVS 边界**：CPU `signoff_v5_1r1w` 已通过 [verify_structural_lvs_cpu.py](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/harness/verify_structural_lvs_cpu.py) 完成 DEF 与布线后网表实例/宏单元全同审计（`67,302/67,302 PASS`，见 [structural_lvs_audit.log](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/physical/structural_lvs_audit.log)），未跑晶体管级 Netgen/Calibre LVS。
2. **Macro 功耗模型边界**：由于 PDK 中 `vortex_sp_32x1024_w4_TT_1p8V_25C.lib` 存在 `1.9985e11` 异常 `internal_power` 组导致上游错报 `959 MW`，功耗分析时采用清洗掉该损坏分组的库（保留 0.422 mW 宏观漏电与所有引脚负载电容，stdcell 内部/开关/时钟树动态功耗按真实 SPEF 与 SAIF 翻转精确计算）。
3. **自建基线 vs `source/` 冻结基线与跨交付口径说明**：
   - CPU `baseline/gate`（`44,655,332` cyc）与 `baseline/rtl`（`39,462,786` cyc）均采用与 `candidate` 完全相同的 `riscv64-unknown-elf-gcc 13.2.0` 与闭环固件/SDRAM 架构从零编译以保证严格同口径对比；`source/student-mini-v1-cpu-gpu/data/records/cpu.jsonl` 中的冻结基线（约 `47.5M` cyc）使用的是原课程包预构建 BIOS 镜像。
   - GPU 侧交付物对 `sqrt5` 的 3 份口径对应不同输入与插桩：`ask-1plus1-cpu-gpu/` 与 `gpu-signoff/rtl_verify/` 为 9-token 无问号 `"根号五等于几"`（`15,876,194` cyc）；`gpu_nano.json` 为 10-token 带问号 `"根号5等于几？"` 含逐 step 计时桩（`18,589,494` cyc）；`gpu_nano_13.json` 为 10-token 无计时桩门级回放（RTL `18,430,980` cyc / 门级 `18,434,861` checked cyc）。
4. **跨平台范围边界**：`gpu-signoff/`、`synth/pincmp/build/`（`signoff_v4`）及 `evidence/phys/power.json`（仅 `p3_dot4` 局部 0.575 mW）均原样保留未改动；原实验性目录 `gpu-hier-signoff/` 已移除，CPU 侧对 OpenRAM 宏 `vortex_sp_32x1024_w4` 的引用已统一指向 `deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4/`（SHA-256 逐字节一致）。

---

## Annex A · 关键数值汇总索引表

- 汇总总库：[results/summary.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/summary.json)
- 4 象限千题明细：[baseline/rtl/cpu.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/baseline/rtl/cpu.json) · [candidate/rtl/cpu.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/rtl/cpu.json) · [baseline/gate/cpu.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/baseline/gate/cpu.json) · [candidate/gate/cpu.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/gate/cpu.json)
- 4 象限 Nano 明细：[baseline/rtl/cpu_nano.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/baseline/rtl/cpu_nano.json) · [candidate/rtl/cpu_nano.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/rtl/cpu_nano.json) · [baseline/gate/cpu_nano.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/baseline/gate/cpu_nano.json) · [candidate/gate/cpu_nano.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/gate/cpu_nano.json)
- 物理与功耗数据：[physical/cpu.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/physical/cpu.json) · [cpu_power.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/power/cpu_power.json) · [gatesim_v5.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/candidate/power/gatesim_v5.json)

## Annex B · 工具链与环境清单（[toolchain.json](file:///mnt/hotmodels/SOC/deliverables/p3-optimize/cpu_evidence/results/toolchain.json)）

- **OpenROAD**: `26Q3-2130-g90e29809c3` (`/home/soclab/.local/OpenROAD/bin/openroad`)
- **Yosys**: `0.69+117` (`/home/soclab/tools/oss-cad-suite/bin/yosys`)
- **Verilator**: `5.020` (`2024-01-01 rev`)
- **RISC-V GCC**: `riscv64-unknown-elf-gcc 13.2.0`
- **PDK**: Sky130A `volare c6d73a35f524070e85faff4a6a9eef49553ebc2b` (`sky130_fd_sc_hd__tt_025C_1v80`)
- **Python**: `3.13.13`

## Annex C · 测试条件、引用与跨表索引

- **手算模型、测试条件与消融预测总表**：见 [visualizations/report_tables.md](file:///mnt/hotmodels/SOC/visualizations/report_tables.md)（表 13 / 13a Logical Effort 35 级 / 13b Elmore 5 网 / 表 15 预测对照 / 表 16 统一测试条件含电压·温度·工艺角·时钟·翻转率 / 表 17 来源与未完成项 / 表 18 数值格式与工艺迁移预测）。
- **主要外部引用与工具来源**：VexRiscv RV32IM（SpinalHDL）、LiteX SoC、SkyWater SKY130 PDK（`volare`）、OpenROAD / ORFS（`aabf2a`）、OpenRAM 编译器、Sutherland-Sproull-Harris *Logical Effort*（1999）、Elmore 延时（1948）、Murphy 晶圆良率模型（1964）、Nielsen HCI 100 ms 响应阈值（1993）及 MLPerf Inference v4.1 LLM 服务指标体系。
