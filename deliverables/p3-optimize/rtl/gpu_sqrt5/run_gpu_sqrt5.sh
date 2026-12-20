#!/bin/bash
# Run gpu_sqrt5 on Vortex GPU RTLSIM.
# The host runs mini_native_generate (attention on CPU),
# the P3 expert runs on Vortex GPU via chipStar.
set -e

TP="${VORTEX_TOOLDIR:-${TOOLDIR:-/home/soclab/tools/vortex-prefix}}"
VORTEX_SRC="${VORTEX_SRC:-$VORTEX_SRC}"
GPU_BUILD="${GPU_RTLSIM_BUILD:-/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7}"
W=$GPU_BUILD

cd "$W"

export CHIP_BE=opencl
export VORTEX_DRIVER=rtlsim
export OCL_ICD_VENDORS="${OCL_ICD_VENDORS:-/home/casey/nano-run/opencl/vendors}"
export HIP_CLANG_PATH=$TP/llvm-vortex/bin
export POCL_IGNORE_CL_STD=1
export POCL_VORTEX_XLEN=32
export LLVM_PREFIX=$TP/llvm-vortex
export POCL_PATH_LLVM_SPIRV=$TP/llvm-vortex/bin/llvm-spirv
export POCL_VORTEX_BINTOOL="OBJCOPY=$TP/llvm-vortex/bin/llvm-objcopy $VORTEX_SRC/sw/kernel/scripts/vxbin.py"
export POCL_VORTEX_CFLAGS="-O2 -ffp-contract=off -I$W/vortex-build/sw --target=riscv32-unknown-elf -O3 -mcmodel=medany --sysroot=$TP/riscv32-gnu-toolchain/riscv32-unknown-elf --gcc-toolchain=$TP/riscv32-gnu-toolchain -fno-rtti -fno-exceptions -nostartfiles -nostdlib -fdata-sections -ffunction-sections -I$W/vortex-build/sw -I$W/vortex-build/hw -I$VORTEX_SRC/sw/kernel/include -DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 -DNDEBUG -D__VORTEX__ -march=rv32imaf -mabi=ilp32f"
export POCL_VORTEX_LDFLAGS="$W/device_compat.o -fuse-ld=lld -Wl,-z,norelro -Wl,-Bstatic,--gc-sections,-T$VORTEX_SRC/sw/kernel/scripts/link32.ld,--defsym=STARTUP_ADDR=0x80000000 $W/kernel_compat/libvortex2.a -L$TP/libc32/lib -lm -lc $TP/libcrt32/lib/baremetal/libclang_rt.builtins-riscv32.a"
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:$TP/chipstar/lib:$TP/pocl/lib:$W/vortex-build/sw/runtime:$TP/llvm-vortex/lib

echo "Launching GPU sqrt5 on Vortex RTLSIM..."
./gpu_sqrt5_host
