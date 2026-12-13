#!/bin/bash
# Run one or more cases on the bus-fault-capable RTLSIM build.
# usage: run_fault_rtlsim.sh <start> <count> [outdir]
set -u
B="$(cd "$(dirname "$0")" && pwd)"
RT="${GPU_RTLSIM_BUILD:-/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7}"
TP="${VORTEX_TOOLDIR:-/home/soclab/tools/vortex-prefix}"
VORTEX_SRC="${VORTEX_SRC:-/home/soclab/src/vortex}"
BASELINE_INPUTS="${BASELINE_INPUTS_BIN:-/home/casey/nano-run/baseline-inputs/bcf2f79f54e3aac5bda5a7b56898600757cbb88cb136f4cd4535852ceaac7e6f/inputs.bin}"
START=${1:-0}; COUNT=${2:-1}; OUT=${3:-$B/fault-cases}
mkdir -p "$OUT"
export CHIP_BE=opencl
export OCL_ICD_VENDORS="${OCL_ICD_VENDORS:-/home/casey/nano-run/opencl/vendors}"
export HIP_CLANG_PATH=$TP/llvm-vortex/bin
export POCL_IGNORE_CL_STD=1
export POCL_VORTEX_XLEN=32
export LLVM_PREFIX=$TP/llvm-vortex
export POCL_PATH_LLVM_SPIRV=$TP/llvm-vortex/bin/llvm-spirv
export POCL_VORTEX_BINTOOL="OBJCOPY=$TP/llvm-vortex/bin/llvm-objcopy $VORTEX_SRC/sw/kernel/scripts/vxbin.py"
export POCL_VORTEX_CFLAGS="-O2 -ffp-contract=off -I$RT/vortex-build/sw --target=riscv32-unknown-elf -O3 -mcmodel=medany --sysroot=$TP/riscv32-gnu-toolchain/riscv32-unknown-elf --gcc-toolchain=$TP/riscv32-gnu-toolchain -fno-rtti -fno-exceptions -nostartfiles -nostdlib -fdata-sections -ffunction-sections -I$RT/vortex-build/sw -I$RT/vortex-build/hw -I$VORTEX_SRC/sw/kernel/include -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 -DNDEBUG -D__VORTEX__ -Xclang -target-feature -Xclang +xvortex -Xclang -target-feature -Xclang +zicond -mllvm -disable-loop-idiom-all -mllvm -vortex-branch-divergence=0 -march=rv32imaf -mabi=ilp32f"
export POCL_VORTEX_LDFLAGS="$RT/device_compat.o -fuse-ld=lld -Wl,-z,norelro -Wl,-Bstatic,--gc-sections,-T$VORTEX_SRC/sw/kernel/scripts/link32.ld,--defsym=STARTUP_ADDR=0x80000000 $RT/kernel_compat/libvortex2.a -L$TP/libc32/lib -lm -lc $TP/libcrt32/lib/baremetal/libclang_rt.builtins-riscv32.a"
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:$TP/chipstar/lib:$TP/pocl/lib:$B/runtime:$TP/llvm-vortex/lib
export VORTEX_DRIVER=rtlsim
cd "$B/student_mini" || exit 3
exec ./student_mini "$BASELINE_INPUTS" "$START" "$COUNT"
