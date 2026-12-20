#!/bin/bash
# Build gpu_sqrt5_host for Vortex GPU RTLSIM.
# Host code (nano.c + operator_scalar.c) compiled with gcc (C linkage).
# Device code (gpu_expert_kernel) compiled with cucc (chipStar).
# Separation avoids chipStar's __host__ __device__ inlining bug.
set -e

W=$(dirname "$(realpath "$0")")
SOC="${SOC_ROOT:-$(cd "$W/../../../.." && pwd)}"
SRC="$SOC/source/student-mini-v1-cpu-gpu/sources"
TP="${VORTEX_TOOLDIR:-${TOOLDIR:-/home/soclab/tools/vortex-prefix}}"

# GPU build dir (has vortex-build, kernel_compat, device_compat.o)
GPU_BUILD="${GPU_RTLSIM_BUILD:-/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7}"

cd "$GPU_BUILD"

# Step 1: compile host C files with gcc (C linkage, host-only)
gcc -c -O2 -ffp-contract=off \
  -I$SRC/software/include -I$SRC/software \
  $SRC/software/student_mini_native_nano.c -o nano_host.o
gcc -c -O2 -ffp-contract=off \
  -I$SRC/software/include -I$SRC/software \
  $SRC/software/operator_scalar.c -o operator_host.o

# Step 2: compile .cu with cucc (device kernel + host main)
HIP_CLANG_PATH=$TP/llvm-vortex/bin \
LD_LIBRARY_PATH=$TP/llvm-vortex/lib:/usr/local/cuda-12.9/lib64 \
$TP/chipstar/bin/cucc -c -O2 -ffp-contract=off -fno-builtin -fno-builtin-abs -fno-builtin-labs \
  -I$SRC/software/include -I$SRC/software \
  -std=c++17 -DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 \
  --offload-pointer-width=32 --hip-path=$TP/chipstar \
  $W/gpu_sqrt5_host.cu -o gpu_sqrt5_host.o

# Step 3: link
clang++ -o gpu_sqrt5_host gpu_sqrt5_host.o nano_host.o operator_host.o \
  -L$TP/chipstar/lib -lCHIP -locml_host_math_funcs \
  -Wl,-rpath,$TP/chipstar/lib \
  -Wl,-rpath-link,$GPU_BUILD/vortex-build/sw/runtime \
  -Wl,-rpath-link,$TP/pocl/lib \
  -Wl,-rpath-link,$TP/llvm-vortex/lib \
  -no-hip-rt -lm

echo "BUILD SUCCESS: $GPU_BUILD/gpu_sqrt5_host"
