SOC_ROOT ?= $(abspath $(CURDIR)/../../../..)
TOOLDIR ?= /home/soclab/tools/vortex-prefix

VORTEX_BUILD ?= $(SOC_ROOT)/deliverables/gpu-signoff/gpu_evidence/work/vortex_phys_notrace/vortex-build
VORTEX_RT_LIB ?= $(VORTEX_BUILD)/sw/runtime

CHIPSTAR_PATH := $(TOOLDIR)/chipstar
POCL_PATH := $(TOOLDIR)/pocl
LLVM_PATH := $(TOOLDIR)/llvm-vortex
HIPCC := $(CHIPSTAR_PATH)/bin/cucc
INC_LUT := $(SOC_ROOT)/source/student-mini-v1-cpu-gpu/sources/software/include

CONFIGS := -DVX_CFG_NUM_CORES=1 -DVX_CFG_NUM_WARPS=2 -DVX_CFG_NUM_THREADS=4 -DVX_CFG_FPU_TYPE=STD
HIPCC_FLAGS := -O2 -ffp-contract=off -fno-fast-math -fno-builtin -fno-builtin-abs -fno-builtin-labs \
               -std=c++17 $(CONFIGS) --offload-pointer-width=32 \
               --hip-path=$(CHIPSTAR_PATH) -L$(CHIPSTAR_PATH)/lib -Wl,-rpath,$(CHIPSTAR_PATH)/lib \
               -Wl,-rpath-link,$(VORTEX_RT_LIB) -Wl,-rpath-link,$(POCL_PATH)/lib -Wl,-rpath-link,$(LLVM_PATH)/lib \
               -I. -I$(INC_LUT) $(EXTRA_HIPCC_FLAGS)

ifneq (,$(wildcard /usr/include/c++/11/cstddef))
HIPCC_FLAGS += --gcc-install-dir=/usr/lib/gcc/x86_64-linux-gnu/11
endif

OUT ?= student_mini
SRCS := $(CURDIR)/student_mini.cu
RV_CXX := $(TOOLDIR)/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-g++

all: $(OUT)

device_compat.o: device_compat.cc
	$(RV_CXX) -march=rv32imaf -mabi=ilp32f -O2 -ffreestanding -fno-builtin -fno-exceptions -fno-rtti -c $< -o $@

$(OUT): $(SRCS) common.h device_compat.o
	HIP_CLANG_PATH=$(LLVM_PATH)/bin LD_LIBRARY_PATH=$(LLVM_PATH)/lib:$(LD_LIBRARY_PATH) $(HIPCC) $(HIPCC_FLAGS) $< -o $@

clean:
	rm -f $(OUT) *.vxbin *.dump *.ll *.log *.spv

.PHONY: all clean
