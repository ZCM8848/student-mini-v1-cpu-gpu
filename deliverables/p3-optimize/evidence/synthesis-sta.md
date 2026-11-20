# 电路优化：p3_dot4 计算寄存器 + 时序签核

## 电路

`synth/p3_dot4.v` —— CPU 紧耦合 INT8 4 路点积计算寄存器（Wishbone 经典从端，
零等待，uncached IO 区 0xF0001000）：

- 写 +0x00：锁存操作数 A（32 位 = 4 个 INT8）
- 写 +0x04：锁存操作数 B（32 位 = 4 个 INT8）
- 读 +0x00：返回 `dot4(A,B) = Σ_i sext8(A[8i+:8])·sext8(B[8i+:8])`（组合读）

**无 DMA、无描述符、无自主执行**：CPU 在 P3 固件循环中亲自发起每次读写。它是
CPU 执行扩展（类似 AES-NI 寄存器），不是 route A 专用加速器（后者有 P1/P2/P3
baseline、DMA、描述符引擎；本课程明确排除）。VexRiscv 核心本身未修改（时序以
SPEC.json 已签核的 SKY130HD 100 MHz 物理实现为准）。

固件 `firmware/expert_circuit.c` 把 gate/up/down 的 INT8 MAC 内层循环搬到 dot4：
权重在打包时转置为 out-major（`vectors/weights.h` 的 `_t` 数组，bit-identical 字节
重排），使每个输出的 16 个权重连续可 4 字打包；整数 MAC 可结合，故
`Σ_k x[k]·W[k,j]` 重组为 `Σ_w dot4(x[4w..4w+3], W_t[j][4w..4w+3])`，与标量 C 位级一致。

## 仿真

`rtl/tb.cpp` 用 C++ 精确建模 `p3_dot4.v`（组合读 + 寄存器写，行为与 RTL 一致），
接在 dBus 的 0xF0001000 区。同一份 RTL 既被 Verilator 仿真建模，又被 OpenROAD
综合签核。

## 综合 + 时序签核（SKY130HD, 100 MHz, tt 25°C 1.8 V）

脚本：`synth/synth_dot4.ys`（yosys 0.33 → 门级网表）、`synth/sta.tcl`（OpenROAD 26Q3 STA）。
库：`sky130_fd_sc_hd__tt_025C_1v80.lib`（SPEC.json hardware.physical 指定的同一 PDK）。

结果（`evidence/dot4-sta.log`）：

```
create_clock clk -period 10.0
最差路径（setup, max）：
  Startpoint: _5665_ (dff, clk)
  Endpoint:   io_dat_miso[16] (output, clk)
  data arrival time   = 6.91 ns
  data required time  = 10.00 ns
  slack (MET)         = +3.09 ns
WNS = +3.09 ns (max)   TNS = 0.00 (无违例)
```

- **最差 setup slack = +3.09 ns（MET，无时序违例）**。
- 关键路径：clk→op_a/op_b 寄存器 → 4 路 INT8 乘 + 加法树 → io_dat_miso，6.91 ns。
- 综合 cell 数（yosys stat）：主要 276×xnor2、119×xor2、77×xnor3、14×or3 等（符号扩展 + 乘加树）。

## 结论

电路优化（dot4 计算寄存器）在 SKY130HD 100 MHz 下**综合级**时序干净（WNS +3.09 ns，无违例），
并在仿真中把 P3 MAC 循环加速，使 circuit 全生成比 algo 再省 ~10 万周期。

> **更新**：dot4 已推进到**完整后端**（floorplan→place→CTS→route→antenna→filler→寄生提取→
> 最终 STA），布线后含寄生 SPEF 的最差 setup slack = **+0.26 ns**（hold +0.50 ns，0 DRC，
> 0 antenna），仍 MET、100 MHz 无违例。详见 `phys/physical-design.md` + `phys/completion.json`
>（`PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`）。综合级 STA（本文 +3.09 ns）与布线后 STA
>（+0.26 ns）形成完整的时序签核链。dot4 功耗见 `phys/power.json`（0.575 mW）。
