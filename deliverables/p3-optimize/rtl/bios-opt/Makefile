# BIOS package with the OPTIMISED P3 expert.
# Mirrors native_nano_bios/Makefile but:
#  - keeps student_mini_native_nano.c byte-identical to the shipped source
#    (preserves the code layout / I-cache behaviour of every other function);
#  - objcopy-renames the source's mini_native_scalar_expert out of the way;
#  - links expert_algo.o (firmware/expert_algo.c) which provides the optimised
#    mini_native_scalar_expert (algo: hoist + q5.11 shift + q22 precompute).
include ../include/generated/variables.mak
override BIOS_DIRECTORY := $(SOC_DIRECTORY)/software/bios
UPSTREAM_BIOS_DIRECTORY := $(BIOS_DIRECTORY)
include $(UPSTREAM_BIOS_DIRECTORY)/Makefile
OBJCOPY ?= riscv64-unknown-elf-objcopy
COURSE_MINI_ENTRY_OBJECTS ?= student_mini_native_session.o
OBJECTS += $(COURSE_MINI_ENTRY_OBJECTS) student_mini_native_nano.o expert_algo.o operator_scalar.o
bios.elf: $(COURSE_MINI_ENTRY_OBJECTS) student_mini_native_nano.o expert_algo.o operator_scalar.o
CFLAGS += -ffp-contract=off -fno-fast-math -I$(UPSTREAM_BIOS_DIRECTORY) -I$(COURSE_NATIVE_IMAGE_DIR) -I$(COURSE_ROOT)/software/include
BIOS_OPT_DIR := $(dir $(firstword $(MAKEFILE_LIST)))
VPATH = $(BIOS_OPT_DIR):$(COURSE_ROOT)/software:$(UPSTREAM_BIOS_DIRECTORY):$(UPSTREAM_BIOS_DIRECTORY)/cmds:$(CPU_DIRECTORY)

# Override: compile the shipped source unchanged, then rename its expert so
# expert_algo.o's mini_native_scalar_expert wins at link time.
student_mini_native_nano.o: $(COURSE_ROOT)/software/student_mini_native_nano.c
	$(CC) $(CFLAGS) -c $< -o $@
	$(OBJCOPY) --redefine-sym mini_native_scalar_expert=mini_native_scalar_expert_src $@
