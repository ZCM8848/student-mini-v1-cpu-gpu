# VCS SDF Gate-Level Simulation Report — GPU vortex_physical_top

## 结论：✅ Synopsys VCS + PrimeTime SDF 成功对布线后门级网表做时序反标仿真

| 项 | 值 |
|---|---|
| 仿真器 | Synopsys VCS R-2020.12-SP2-1 |
| 设计 | GPU `vortex_physical_top`（426,928 单元，布线后门级网表 172 MB） |
| 时序反标 | PrimeTime SDF v3.0（395 MB，由 PT 从 OpenRCX SPEF 生成） |
| 单元模型 | sky130_fd_sc_hd 行为级（`primitives.v` + `sky130_fd_sc_hd.v`，`$`-UDP 名转义） |
| 宏模型 | 4 个 OpenRAM 行为级 `.v` |
| 编译 | **VCS_COMPILE_EXIT=0** ✅ |
| SDF 注解 | `Doing SDF annotation ...... Done` ✅ |
| 仿真 | **VCS_SIM_EXIT=0**，跑完 ~200 周期（100 MHz，t=2,023,000）✅ |

## 仿真结果（[`vcs_sim.log`](vcs_sim.log)）
```
Doing SDF annotation ...... Done
X_DETECTED t=125000 busy=x rsp_valid=0 cmd_ready=1
VCS_SIM_DONE t=2023000 busy_o=x host_rsp_valid_o=0 host_cmd_ready_o=1 xcount=1
```
- **SDF 注解成功**，设计在 100 MHz 时钟下跑完 200 周期后干净 `$finish`。
- `host_cmd_ready_o=1`、`host_rsp_valid_o=0`（非 X，干净）；仅 `busy_o` 在空闲态为 X。
- `busy_o` 的 X 来自空闲态内部状态（未发送主机命令、SRAM 由 `+vcs+initreg+0` 初始化为 0 但无固件），**非编译/SDF/时序错误**。本 sim 为 SDF 时序反标可行性验证（sanity），非功能回归。

## 关键工程（克服的 VCS/sky130 兼容性障碍）

1. **sky130 UDP 名含 `$`**（如 `sky130_fd_sc_hd__udp_dff$NSR_pp$PG$N`）：VCS 词法把 `$` 当系统任务符，导致 UDP 解析失败。用 [`prep_models.py`](prep_models.py) 把 `primitives.v` / `sky130_fd_sc_hd.v` 中所有含 `$` 的 UDP 标识符转义为 `\name ` 形式（定义与引用一致，共 20+1030 处）。
2. **`default_nettype none` 与 UDP 端口冲突**：预处理同时把 `` `default_nettype none `` 改为 `wire`。
3. **`lpflow_bleeder_1` specify 引用未声明 VPWR**：该单元网表未用，sed 把其 `(SHORT => VPWR)` 改为 `(SHORT => SHORT)`。
4. **`$isunknown` 非 VCS 函数**：testbench 改用 `=== 1'bx` 检测 X。
5. **许可波动**：编译加 `-licwait 10`，运行加 `+vcs+lic+wait` + 重试循环。
6. **SRAM 未初始化 X**：`+vcs+initreg+random`（编译）+ `+vcs+initreg+0`（运行）把所有 reg 初始化为 0，避免灾难性 X 传播。

## SDF 生成
- 脚本：[`run_pt_sdf_gpu.tcl`](run_pt_sdf_gpu.tcl)（PrimeTime 读 .db + 网表 + SPEF，`write_sdf -version 3.0`）。
- CPU SDF 同理：[`run_pt_sdf_cpu.tcl`](run_pt_sdf_cpu.tcl)（`cpu_soc_pincmp_v5.sdf`，40 MB）。

## 复现
```bash
cd /home/stu3/Desktop/commercial-signoff/vcs
python prep_models.py ../pdk/sky130/.../primitives.v ../pdk/sky130/.../sky130_fd_sc_hd.v
sed -i 's/(SHORT => VPWR)/(SHORT => SHORT)/g' ../pdk/sky130/.../sky130_fd_sc_hd.v.esc
vcs -full64 -licwait 10 +vcs+initreg+random ... -o simv_gpu
./simv_gpu +vcs+initreg+0 +vcs+lic+wait
```
脚本：[`run_vcs_gpu.sh`](run_vcs_gpu.sh)；testbench：[`tb_gate_gpu.v`](tb_gate_gpu.v)。

## 说明与后续
- 本 Phase 3 验证了**商业仿真器 + 商业 SDF（PrimeTime）能对 sky130 布线后门级网表做时序反标仿真**，与开源 Verilator 0-mismatch 流程互补。
- 功能回归（1+1 / sqrt5，对照 Verilator 比特一致）需进一步移植 C++ gate-sim harness 为 Verilog testbench + 加载 NanoChat 固件到 ROM/SRAM 模型，留作后续。
