# RTLSIM 总线故障注入

本目录是给 Vortex RTLSIM 增加总线故障注入能力的实现与 30 个 `*-MINI-30` 故障用例的实测证据。

## 设计

- 故障 host kernel 来自交付包 `integration/vortex/student_mini_host_fault.inc`：kernel 对
  `status==6` 的用例执行一次真实的 `0xE0000000` 读（volatile load），kernel 本身仍返回
  `status=6`，不直接写 `BUS_ERROR`。
- 修改后的 `rtlsim_shim.sv` 在 Vortex 核心存储接口检测该保留窗口：
  - 核心 line 地址 `0x03800000..0x0380003F`（对应 byte `0xE0000000` 的 64-byte 线）；
  - 只对读请求生效；置起 sticky `fault_o`，每次 launch 的 `start` 清零。
- 修改后的 `processor.cpp` 在每次 launch 完成后读取 `fault_o`，输出
  `STUDENT_GPU_DEVICE_STATUS fault=<0|1> busy=<0|1>`。
- `assess_fault.py` 只在 `fault=1` 时把 kernel 的 `status=6` 提升为 `BUS_ERROR`；这是从
  设备侧 witness 推导状态，不是软件写死答案。
- 30 个故障 case 用**一条 case 一个进程**运行，保证 sticky fault 与 case 一一对应；
  970 条非故障记录来自标准 1000-case RTLSIM 的同一次实际运行。

## 结果

- 30/30 故障 case 均得到 `fault=1`、kernel `status=6`，提升为 `BUS_ERROR`。
- 与标准 RTLSIM 的 970 条非故障记录合并：**GPU 1000/1000**，数值 FAIL 0、不支持 0。
- 状态分布：`OK 770 / NUMERIC_ERROR 150 / BAD_DESCRIPTOR 30 / BAD_LENGTH 20 / BUS_ERROR 30`。
- 证据：`../evidence/1000-gpu-fault.json`、`../evidence/1000-summary-fault.json`、
  `fault-cases/ord-*.log`。

## 构建（工作包环境）

```bash
cd deliverables/ask-1plus1-cpu-gpu/rtl/fault-rtlsim
# 1) overlay: 复制 /home/soclab/src/vortex/sim/rtlsim，替换 rtlsim_shim.sv 与 processor.cpp
#    本目录 source/sim/rtlsim 保存了修改后的文件；symlink sw/hw/third_party/ci/VX_config.toml
# 2) 构建 fault runtime
RT=/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7
make -C $RT/vortex-build/sw/runtime/rtlsim VORTEX_HOME=$PWD/source DESTDIR=$PWD/runtime -j2
# 3) 构建 fault host
cd student_mini && make student_mini
```

`source/` 中保留了修改后的两个 RTL/C++ 文件；其他 RTLSIM 源文件是环境中的原始文件。
`runtime/` 中保存了本次实际使用的 `librtlsim.so`、`libvortex-rtlsim.so`、`libvortex.so`。

## 运行

```bash
cd deliverables/ask-1plus1-cpu-gpu/rtl
fault-rtlsim/run_fault_rtlsim.sh 290 1 fault-rtlsim/fault-cases
# 30 个 ordinal：从 evidence/1000-gpu.json 的 unsupported 列表取
python3 assess_fault.py
```

## 边界

- RTLSIM（Verilator）证据，不是门级/物理/功耗/时序签核。
- 30 条故障 case 是逐 case 的 fault-capable RTLSIM；970 条来自标准 RTLSIM。合并结果
  不是单个 1000-case 进程，也不是物理平台故障注入。
- 没有读取 `data/records/`、`data/nano/sessions.json` 或以前的执行记录。
