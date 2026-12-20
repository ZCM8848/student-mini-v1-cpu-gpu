# P3 optimization build/run harness. Uses only workspace files + system tools.
# Tools (absolute paths from SPEC.json / work-package):
VERILATOR ?= $(shell command -v verilator 2>/dev/null || echo /home/soclab/tools/verilator-5.040/bin/verilator)
RISCV_GCC := riscv64-unknown-elf-gcc
RISCV_OBJCOPY := riscv64-unknown-elf-objcopy

# Source tree (read-only)
SRC := $(CURDIR)/../../../source/student-mini-v1-cpu-gpu/sources
INC := $(SRC)/software/include
SW := $(SRC)/software

FW_DIR := $(CURDIR)/../firmware
VEC := $(CURDIR)/../vectors
BUILD := $(CURDIR)/build

# Firmware variants. P3_IMPL selects the expert implementation:
#   baseline -> shipped mini_native_scalar_expert (compile SW .c)
#   algo     -> firmware/expert_algo.c
#   circuit  -> firmware/expert_circuit.c
P3_IMPL ?= baseline

RISCV_FLAGS := -march=rv32im -mabi=ilp32 -ffreestanding -nostartfiles -nodefaultlibs -fno-builtin \
               -ffunction-sections -fdata-sections -O2 -Wall \
               -I$(INC) -I$(SW) -I$(VEC) -I$(FW_DIR)
LINK_FLAGS := -lgcc

ifeq ($(P3_IMPL),baseline)
EXPERT_SRC := $(FW_DIR)/expert_baseline.c $(SW)/operator_scalar.c
FW_TAG := baseline
else ifeq ($(P3_IMPL),algo)
EXPERT_SRC := $(FW_DIR)/expert_algo.c $(SW)/operator_scalar.c
FW_TAG := algo
RISCV_FLAGS += -funroll-loops
else ifeq ($(P3_IMPL),circuit)
EXPERT_SRC := $(FW_DIR)/expert_circuit.c $(SW)/operator_scalar.c
RISCV_FLAGS += -DP3_CIRCUIT
FW_TAG := circuit
else ifeq ($(P3_IMPL),optimized)
EXPERT_SRC := $(FW_DIR)/expert_optimized.c $(SW)/operator_scalar.c
RISCV_FLAGS += -DP3_CIRCUIT -DP3_OPTIMIZED -funroll-loops -Wno-misleading-indentation
FW_TAG := optimized
else
$(error unknown P3_IMPL=$(P3_IMPL))
endif

# RTL: VexRiscv core. The p3_dot4 compute register (synth/p3_dot4.v) is modeled
# bit-exactly in tb.cpp (combinational read, registered writes) and synthesized
# separately in synth/ for timing verification.
RTL_FILE := VexRiscv_Full_4k.v

FW_ELF := $(BUILD)/firmware-$(FW_TAG).elf
FW_BIN := $(BUILD)/firmware-$(FW_TAG).bin
SIM := $(BUILD)/Vp3-$(FW_TAG)

.PHONY: all firmware sim run clean

all: run

firmware: $(FW_BIN)

$(FW_BIN): $(FW_DIR)/main.c $(FW_DIR)/start.S $(FW_DIR)/p3.ld $(EXPERT_SRC) $(VEC)/vectors.h $(VEC)/weights.h
	@mkdir -p $(BUILD)
	$(RISCV_GCC) $(RISCV_FLAGS) -T$(FW_DIR)/p3.ld \
	    $(FW_DIR)/start.S $(FW_DIR)/main.c $(EXPERT_SRC) \
	    -o $(FW_ELF) -Wl,--gc-sections -Wl,-Map=$(BUILD)/firmware-$(FW_TAG).map $(LINK_FLAGS)
	$(RISCV_OBJCOPY) -O binary $(FW_ELF) $(FW_BIN)
	@echo "firmware $(FW_TAG): $$(stat -c%s $(FW_BIN)) bytes"

$(SIM): tb.cpp $(RTL_FILE)
	@mkdir -p $(BUILD)
	$(VERILATOR) --cc --exe --build -O2 --top-module VexRiscv \
	    -Wno-WIDTH -Wno-UNOPTFLAT -Wno-DECLFILENAME -Wno-MULTIDRIVEN \
	    --x-initial 0 --x-assign 0 \
	    -CFLAGS "-O2 -I$(BUILD) -I$(BUILD)/vobj-$(FW_TAG)" -Mdir $(BUILD)/vobj-$(FW_TAG) \
	    --exe tb.cpp $(RTL_FILE)
	@cp $(BUILD)/vobj-$(FW_TAG)/VVexRiscv $(SIM)

sim: $(SIM)
run: firmware sim
	$(SIM) $(FW_BIN) | tee $(BUILD)/run-$(FW_TAG).log
	@echo "=== $(FW_TAG) done; log: $(BUILD)/run-$(FW_TAG).log ==="

clean:
	rm -rf $(BUILD)

# ---- full-generation end-to-end (sqrt5) ----
# Compiles the shipped mini_native_generate (source, untouched) + the selected
# P3 expert; the source's own expert symbol is renamed out of the way so the
# selected expert_baseline/algo/circuit provides mini_native_scalar_expert.
FULL_SW    := $(SW)/student_mini_native_nano.c
FULL_MAIN  := $(FW_DIR)/full_main.c
FULL_ELF   := $(BUILD)/full-$(FW_TAG).elf
FULL_BIN   := $(BUILD)/full-$(FW_TAG).bin
# variant-specific object names so switching P3_IMPL always recompiles
FULL_SW_O  := $(BUILD)/full_sw-$(FW_TAG).o
FULL_OP_O  := $(BUILD)/full_op-$(FW_TAG).o
FULL_EX_O  := $(BUILD)/full_expert-$(FW_TAG).o
FULL_MAIN_O:= $(BUILD)/full_main-$(FW_TAG).o
FULL_START_O:=$(BUILD)/start-$(FW_TAG).o

ifeq ($(P3_IMPL),circuit)
FULL_EXPERT := $(FW_DIR)/expert_circuit.c
else ifeq ($(P3_IMPL),algo)
FULL_EXPERT := $(FW_DIR)/expert_algo.c
else ifeq ($(P3_IMPL),optimized)
FULL_EXPERT := $(FW_DIR)/expert_optimized.c
else
FULL_EXPERT := $(FW_DIR)/expert_baseline.c
endif

.PHONY: full-firmware full-run

full-firmware: $(FULL_BIN)

$(FULL_BIN): $(FULL_SW_O) $(FULL_OP_O) $(FULL_EX_O) $(FULL_MAIN_O) $(FULL_START_O) $(FW_DIR)/p3.ld
	$(RISCV_GCC) $(RISCV_FLAGS) -T$(FW_DIR)/p3.ld \
	    $(FULL_START_O) $(FULL_MAIN_O) $(FULL_EX_O) $(FULL_OP_O) $(FULL_SW_O) \
	    -o $(FULL_ELF) -Wl,--gc-sections -Wl,-Map=$(BUILD)/full-$(FW_TAG).map $(LINK_FLAGS)
	$(RISCV_OBJCOPY) -O binary $(FULL_ELF) $(FULL_BIN)
	@echo "full firmware $(FW_TAG): $$(stat -c%s $(FULL_BIN)) bytes"

$(FULL_SW_O): $(FULL_SW)
	@mkdir -p $(BUILD)
	$(RISCV_GCC) $(RISCV_FLAGS) -c $< -o $@
	$(RISCV_OBJCOPY) --redefine-sym mini_native_scalar_expert=mini_native_scalar_expert_src $@

$(FULL_OP_O): $(SW)/operator_scalar.c
	@mkdir -p $(BUILD)
	$(RISCV_GCC) $(RISCV_FLAGS) -c $< -o $@

$(FULL_EX_O): $(FULL_EXPERT)
	@mkdir -p $(BUILD)
	$(RISCV_GCC) $(RISCV_FLAGS) -c $< -o $@

$(FULL_MAIN_O): $(FULL_MAIN) $(VEC)/weights.h
	@mkdir -p $(BUILD)
	$(RISCV_GCC) $(RISCV_FLAGS) -c $< -o $@

$(FULL_START_O): $(FW_DIR)/start.S
	@mkdir -p $(BUILD)
	$(RISCV_GCC) $(RISCV_FLAGS) -c $< -o $@

full-run: full-firmware sim
	$(SIM) $(FULL_BIN) | tee $(BUILD)/full-run-$(FW_TAG).log
	@echo "=== full $(FW_TAG) done; log: $(BUILD)/full-run-$(FW_TAG).log ==="
