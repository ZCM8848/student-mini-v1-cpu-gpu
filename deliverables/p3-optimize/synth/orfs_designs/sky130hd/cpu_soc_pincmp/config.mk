_SOC_ROOT := $(if $(SOC_ROOT),$(SOC_ROOT),$(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../../../../../..))
# Pin-compatible full CPU SoC (baseline 321-pin pinout + dot4 on dBus).
# Identical to cpu_soc config but reads soc_macro_pincmp.v (DFI exposed as
# top-level ports matching baseline; asic_reset_i added; bankmodel rddata
# drive removed) and uses baseline-matching SDC.
export DESIGN_NICKNAME = cpu_soc_pincmp
export DESIGN_NAME     = cpu_student_mini_physical_top_asic
export PLATFORM        = sky130hd

# RTL: pin-compatible top + VexRiscv + p3_dot4 + wrapper + blackboxes + shared RTL
export VERILOG_FILES = $(sort $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/src/*.v)) \
                       $(sort $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/src/*.sv))


# SDC (baseline-matching: clock 10ns on sys_clk, 0.5ns io delays on all pins
# incl. DFI + asic_reset_i)
export SDC_FILE      = $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/constraint.sdc

# Clock period for abc -D (100 MHz = 10 ns = 10000 ps)
export SDC_FILE_CLOCK_PERIOD = $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/clock_period.txt

# Floorplan (baseline die/core — same as chip-top-build & baseline)
export DIE_AREA = 0 0 5200 4600
export CORE_AREA = 20 20 5180 4580
export PLACE_DENSITY = 0.30
export PLACE_PINS_ARGS = -min_distance 4 -min_distance_in_tracks

# Macro placement (baseline coordinates, same 37 macros: 12 SRAM + 25 ROM)
export MACRO_PLACEMENT_TCL = $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/macro-placement-v2.tcl
export MACRO_PLACE_HALO = 35 35

# Macro LEFs + Liberty + GDS (12 SRAM + 25 ROM = 37 macros, shared with cpu_soc)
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

# Skip antenna repair in main route loop (separate rounds like baseline)
# SKIP_ANTENNA_REPAIR removed (need ANT=0 for sign-off)

# Threads
export NUM_CORES = 64
export SYNTH_MEMORY_MAX_BITS = 20000
export GRT_ALLOW_CONGESTION = 1
export GRT_CONGESTION_ITERATIONS = 100
export GENERATE_ARTIFACTS_ON_FAILURE = 1

# Tool paths (writable ORFS flow)
export YOSYS        ?= $(shell command -v yosys 2>/dev/null || echo /home/soclab/tools/oss-cad-suite/bin/yosys)
export OPENROAD     ?= $(shell command -v openroad 2>/dev/null || echo /home/soclab/.local/OpenROAD/bin/openroad)
export OPENROAD_EXE ?= $(OPENROAD)
export KLAYOUT = /usr/bin/klayout

# Allow congestion in global routing (let detailed_route resolve it)
export GLOBAL_ROUTE_ARGS = -allow_congestion
# SKIP_INCREMENTAL_REPAIR removed (let ORFS repair between GRT and DRT)
