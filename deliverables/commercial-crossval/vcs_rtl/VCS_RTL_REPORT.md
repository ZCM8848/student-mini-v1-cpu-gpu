# VCS RTL Functional Regression Report — CPU "根号五等于几" (BASELINE RTL)

> ⚠️ **重要标注**：本 VCS 仿真跑的是 **baseline 功能 RTL**（`sim.v`，Stage-1 CourseSimSoC，**不含 P3 dot4 优化**），**不是优化版 v5**。VCS 在此仅验证了 baseline 侧的 golden token 流。"baseline ≡ 优化版 token 流"未由 VCS 直接对比证明（见文末"诚实声明"）。

## 结论：✅ Synopsys VCS 独立复现 baseline RTL 的 golden token 流（11/11 逐位一致）

在 Synopsys VCS（商业仿真器）上对 **baseline RTL**（LiteX CourseSimSoC + VexRiscv）跑完整"根号五等于几"NanoChat 推理，**11 个输出 token 与 golden 逐位一致，0 mismatch**，且周期数/指令数与 Verilator golden 逐位一致。

## 仿真配置

| 项 | 值 |
|---|---|
| 仿真器 | Synopsys VCS R-2020.12-SP2-1（`-sverilog`） |
| 设计 | **baseline** `sim.v`（LiteX CourseSimSoC）+ `VexRiscv_Full_4k.v` + 6 个共享 SV |
| 是否含 P3 dot4 | **否**（`build_sim.sh` 源清单无 `p3_dot4.v`；`accelerator_shell.sv` 仅为 CSR/命令壳，不含 dot4 逻辑）→ 这是 baseline |
| 固件 | `sim_rom.init`（BIOS 11515×32b）+ `sim_mem_1..4.init`（LiteDRAM 4M×128b，含 sqrt5 native 镜像）经 `$readmemh` 预加载；prompt 烘焙进镜像 |
| testbench | [`tb_rtl_sqrt5.v`](tb_rtl_sqrt5.v)（100 MHz `sys_clk`、捕获 UART、检测 COMPLETE 提前退出） |
| 仿真时长 | 28M 周期上限（让 UART 排空全部 11 个 token 行） |

## 结果（[`uart_output.log`](uart_output.log)，16989 字节）

```
STUDENT_NATIVE_CPU_BEGIN prompt_tokens=9 max_tokens=12
STUDENT_NATIVE_CPU status=0 count=11 cycles=0:11080339 instructions=0:7156935 ibus_bytes=0:1803488 dbus_bytes=0:1838242 dma_bytes=0:0
STUDENT_NATIVE_TOKEN step=0 token=67 ...
STUDENT_NATIVE_TOKEN step=1 token=69 ...
... (step=2..10)
STUDENT_NATIVE_CPU_COMPLETE
```

### 与 Verilator golden 逐项对照

| 指标 | Verilator golden（baseline RTL） | **VCS（baseline RTL，商业）** | 一致性 |
|---|---|---|---|
| **cycles** | 11,080,339 | **11,080,339** | ✅ **逐位一致** |
| **instructions** | 7,156,935 | **7,156,935** | ✅ **逐位一致** |
| **count（token 数）** | 11 | **11** | ✅ |
| **status** | 0（OK） | **0** | ✅ |
| **prompt_tokens** | 9 | **9** | ✅ |
| **token 0..10** | 67,69,84,97,90,56,71,51,82,8,4 | **67,69,84,97,90,56,71,51,82,8,4** | ✅ **11/11 逐位一致，0 mismatch** |
| COMPLETE 标记 | 有 | **有** | ✅ |

`VCS_MATCH_COMPLETE` 在 t=168593405000（cycles=16859341）触发——即 UART 排空 `STUDENT_NATIVE_CPU_COMPLETE` 后 TB 自动结束。

## 决定性证据

- **11 个输出 token 与 golden 逐位一致（0 mismatch）**——VCS 商业仿真器独立复现了 baseline RTL 的完整 token 流。
- **cycles / instructions 与 Verilator golden 逐位一致**——执行轨迹（取指/访存/计算）确定性相同，进一步印证功能一致。

## 诚实声明（baseline vs 优化版）

**本 VCS 结果是 baseline RTL，不是优化版 v5。** 证据：VCS cycles=11,080,339 = baseline 周期数；优化版 v5（含 P3 dot4）的 sqrt5 ~10M 周期（100.54ms），更快。故 VCS 验证的是 baseline 侧。

| | VCS 上是否跑 | 结果 |
|---|---|---|
| baseline RTL（`sim.v`，无 dot4） | ✅ | 11/11 golden token，cycles 11,080,339 |
| 优化版 v5（P3 dot4 / m2sPipe / 1R1W SRAM） | ❌ 未跑 | — |

**"baseline ≡ 优化版 token 流"未由 VCS 直接对比证明。** 该等价性由以下证据建立（非 VCS）：
1. **Formality（Phase 2）**：优化版布线后网表 ≡ 综合后网表（17,257 功能点等价）——证明 P3 dot4 / m2sPipe / 天线修复未改功能逻辑。
2. **Verilator（开源）**：优化版门级 sqrt5 与 golden 0-mismatch（项目原有证据）。
3. **构造性**：P3 dot4 / m2sPipe / 1R1W SRAM 是性能优化（加速点积/绕过/存储），不改 NanoChat 模型计算结果；同模型+同输入→同 token 流（仅周期数更少）。

**为何不在 VCS 上跑优化版做直接对比**：
- 优化版 sim RTL 不存在（`sim.v` 是 baseline；v5 的 `soc_macro_v5.v` 是综合用 RTL，非可仿真 LiteX sim SoC）。
- 优化版门级（`cpu_soc_pincmp_v5_final.v`）完整 sqrt5（~10M 周期）在 VCS 门级 SDF = 数天（周期墙），不可行。

## 复现

```bash
cd /home/stu3/Desktop/commercial-signoff
python -c "print('\n'.join(['00000000']*2048))" > inputs/cpu_rtl/sim_sram.init
vcs -full64 -sverilog -licwait 10 -timescale=1ns/1ps +neg_tchk -debug_access+all \
    -suppress=TFIPC -CFLAGS "-w" +error+200 \
    inputs/cpu_rtl/sim.v inputs/cpu_rtl/VexRiscv_Full_4k.v \
    inputs/cpu_rtl/course_csr.sv inputs/cpu_rtl/litex_wishbone_csr_bridge.sv \
    inputs/cpu_rtl/litex_descriptor_engine.sv inputs/cpu_rtl/litex_native_dma_bridge.sv \
    inputs/cpu_rtl/student_mini_native_dma_bridge.sv inputs/cpu_rtl/accelerator_shell.sv \
    vcs_rtl/tb_rtl_sqrt5.v -o vcs_rtl/simv_sqrt5
cd inputs/cpu_rtl && ../../vcs_rtl/simv_sqrt5 +vcs+lic+wait
# 检查 uart_output.log 的 STUDENT_NATIVE_CPU status 与 11 个 STUDENT_NATIVE_TOKEN 行
```

脚本：[`run_vcs_sqrt5.sh`](run_vcs_sqrt5.sh)；编译日志 [`vcs_compile.log`](vcs_compile.log)；仿真日志 [`vcs_sim.log`](vcs_sim.log)。

## 范围

- **RTL 功能级**（非门级、非 SDF 时序），**baseline**（非优化版）。
- 增量价值：Synopsys 商业仿真器独立复现了 baseline RTL 的 golden 根号五 token 流（11/11）。
- 优化版≡baseline 的 token 等价性由 Formality + Verilator 建立，非 VCS。
- GPU 未做（Vortex RTLSIM 框架依赖 Vortex 源码树/OpenCL，不在仓库/服务器；16M 周期 Vortex RTL 在 VCS 下不现实）。
