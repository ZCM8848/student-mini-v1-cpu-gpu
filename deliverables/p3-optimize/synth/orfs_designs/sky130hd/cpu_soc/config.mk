_SOC_ROOT := $(if $(SOC_ROOT),$(SOC_ROOT),$(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../../../../../..))
export DESIGN_NICKNAME = cpu_soc
export DESIGN_NAME     = cpu_student_mini_physical_top_asic
export PLATFORM        = sky130hd

# RTL: top + VexRiscv + p3_dot4 + wrapper + blackboxes + all shared RTL
export VERILOG_FILES = $(sort $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/src/*.v)) \
                       $(sort $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/src/*.sv))


# SDC
export SDC_FILE      = $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/constraint.sdc

# Clock period for abc -D (100 MHz = 10 ns = 10000 ps)
export SDC_FILE_CLOCK_PERIOD = $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/clock_period.txt

# Floorplan (baseline die/core)
export DIE_AREA = 0 0 5200 4600
export CORE_AREA = 20 20 5180 4580
export PLACE_DENSITY = 0.30
export PLACE_PINS_ARGS = -min_distance 4 -min_distance_in_tracks

# Macro placement (baseline coordinates, adjusted x for wider OpenRAM macro)
export MACRO_PLACEMENT_TCL = $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/macro-placement-v2.tcl
export MACRO_PLACE_HALO = 35 35

# Macro LEFs + Liberty + GDS (12 SRAM + 25 ROM = 37 macros)
export ADDITIONAL_LEFS = $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/lef/*.lef)

export ADDITIONAL_LIBS = $(_SOC_ROOT)/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib \
  $(wildcard $(_SOC_ROOT)/deliverables/p3-optimize/synth/macros/rom_banks/*_typ.lib)

export ADDITIONAL_GDS = $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/gds/*.gds)

# Timing-driven synthesis (NOT area-optimized)
export ABC_AREA = 0
export TNS_END_PERCENT = 100

# CTS
export CTS_CLUSTER_SIZE = 30
export CTS_CLUSTER_DIAMETER = 100

# PDN
export FP_PDN_RAIL_WIDTH = 0.48
export FP_PDN_RAIL_OFFSET = 0

# Skip antenna repair in main route loop (we'll do separate rounds like baseline)
export SKIP_ANTENNA_REPAIR_POST_DRT = 1

# Threads
export NUM_CORES = 64
export SYNTH_MEMORY_MAX_BITS = 20000
export GRT_ALLOW_CONGESTION = 1
export GRT_CONGESTION_ITERATIONS = 100
export GENERATE_ARTIFACTS_ON_FAILURE = 1
