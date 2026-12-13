#!/usr/bin/env python3
"""Prepare the native Nano GPU device image for the RTLSIM runtime.

The device source is the delivered/verified M-gpu projection.  Only the
embedded input-image header is replaced (prompt segment, token count and
user string come from the sqrt-five image); model weights and arithmetic are
unchanged.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "gpu-rtlsim"
SRC = Path(os.environ.get(
    "NATIVE_GPU_SRC",
    "/home/soclab/work/student-mini-v1-cpu-gpu-I3/branches/M-gpu/build/"
    "student-mini/native-gpu/"
    "07971304e2711fcea05a88f2de7a1dbccb6835ad181c2a4f2c578f87f29114b7",
))
RT = Path(os.environ.get(
    "GPU_RTLSIM_BUILD",
    "/home/soclab/work/student-mini-v1-cpu-gpu-I2/build/student-mini/gpu/"
    "7b34c735d172525619b0b1f620f720c05e6dabfad538fa50b056647f939588c7",
))
IMAGE_HEADER = HERE / "image-sqrt5" / "student_mini_native_image.h"


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    cu = (SRC / "native_nano.cu").read_text(encoding="utf-8")
    start = cu.index("#ifndef STUDENT_MINI_NATIVE_IMAGE_H")
    end = cu.index("#define COURSE_NATIVE_IMAGE_BYTES")
    header = IMAGE_HEADER.read_text(encoding="utf-8")
    cu = cu[:start] + header + "\n" + cu[end:]
    (WORK / "native_nano.cu").write_text(cu, encoding="utf-8")
    shutil.copyfile(SRC / "device_compat.cc", WORK / "device_compat.cc")
    (WORK / "common.h").write_text(
        "// Input-only native model, sqrt-five image; no expected answer.\n",
        encoding="utf-8",
    )
    (WORK / "kernel_compat").mkdir(exist_ok=True)
    shutil.copyfile(RT / "kernel_compat/libvortex2.a", WORK / "kernel_compat/libvortex2.a")
    make = f"""VORTEX_BUILD := {RT}/vortex-build
include $(VORTEX_BUILD)/config.mk
ROOT_DIR := $(VORTEX_BUILD)
VORTEX_RT_SRC := $(VORTEX_BUILD)/sw/runtime
VORTEX_RT_LIB := $(VORTEX_BUILD)/sw/runtime
VORTEX_KN_PATH := $(CURDIR)/kernel_compat
PROJECT := native_nano
SRCS := $(CURDIR)/native_nano.cu
HIPCC := $(TOOLDIR)/chipstar/bin/cucc
CONFIGS := -DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD
HIPCC_FLAGS += -O2 -ffp-contract=off -fno-fast-math -fno-builtin -fno-builtin-abs -fno-builtin-labs
VX_CFLAGS += -O2 -ffp-contract=off -I$(VORTEX_BUILD)/sw
VX_CFLAGS += -mllvm -vortex-branch-divergence=0
VX_LDFLAGS += $(CURDIR)/device_compat.o
include $(VORTEX_HOME)/tests/hip/common.mk
device_compat.o: device_compat.cc
\t$(RISCV_TOOLCHAIN_PATH)/bin/$(RISCV_PREFIX)-g++ -march=rv32imaf -mabi=ilp32f -O2 -ffreestanding -fno-builtin -fno-exceptions -fno-rtti -c $< -o $@
$(PROJECT): device_compat.o
"""
    (WORK / "Makefile").write_text(make, encoding="utf-8")
    print("prepared", WORK, "header", IMAGE_HEADER)


if __name__ == "__main__":
    main()
