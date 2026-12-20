_SOC_ROOT := $(if $(SOC_ROOT),$(SOC_ROOT),$(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../../../../../..))
# Pin-compatible full CPU SoC sign-off (baseline 321-pin + Phase-1 dot16 on dBus).
# Clean zero-false-path constraints matching baseline 6_final.sdc (100 MHz, 10 ns).
export DESIGN_NICKNAME = cpu_soc_pincmp
export DESIGN_NAME     = cpu_student_mini_physical_top_asic
export PLATFORM        = sky130hd

# RTL: pin-compatible top + VexRiscv + p3_dot4 (dot16) + wrapper + blackboxes + shared RTL
export VERILOG_FILES = $(sort $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/src/*.v)) \
                       $(sort $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/src/*.sv))

# Pure baseline-matching SDC (10 ns clock on sys_clk, 0.5 ns IO delays, ZERO false paths)
export SDC_FILE = $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/constraint.sdc

# Selective adder mapping: keep sky130hd cells_adders_hd.v for the SoC (keeps 64-bit
# counters fast with +1.3 ns slack) while skipping fa_1 locking inside p3_dot4 (dot16)
# so ABC builds a fast parallel Wallace/CLA tree (~7.8 ns instead of 13.2 ns).
# (STA/PnR timing closure strictly uses the real 10 ns zero-false-path constraint.sdc.)
export SKIP_ADDER_MAP_MODULES = p3_dot4
export ABC_CLOCK_PERIOD_IN_PS = 8000
export ABC_AREA = 0
export TNS_END_PERCENT = 100

# Floorplan (baseline die/core: 5200x4600 um)
export DIE_AREA = 0 0 5200 4600
export CORE_AREA = 20 20 5180 4580
export PLACE_DENSITY = 0.30

# Golden macro placement: all 12 SRAM pins facing logic, unobstructed bottom 318-pin DFI corridor
export MACRO_PLACEMENT_TCL = $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/macro-placement-signoff.tcl
export MACRO_PLACE_HALO = 15 15

# OpenRAM power connection (vccd1 -> VDD, vssd1 -> VSS) BEFORE PDN generation
export PRE_PDN_TCL = $(_SOC_ROOT)/source/student-mini-v1-cpu-gpu/sources/ppa/openram/connect_openram_power.tcl

# Calibrated wire RC (1.1x scale matching RCX SPEF) during place/resize/CTS/GRT
export PRE_GLOBAL_PLACE_TCL = $(_SOC_ROOT)/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
export PRE_RESIZE_TCL       = $(_SOC_ROOT)/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
export PRE_CTS_TCL          = $(_SOC_ROOT)/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
export PRE_GLOBAL_ROUTE_TCL = $(_SOC_ROOT)/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl

# Timing repair margins (protect against SPEF vs GRT estimate gap)
export SETUP_SLACK_MARGIN = 0.25
export HOLD_SLACK_MARGIN  = 0.08
export OPT_POST_GRT_WNS   = 1

# Macro LEFs + Liberty + GDS (12 SRAM + 25 ROM = 37 macros)
export ADDITIONAL_LEFS = $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/lef/*.lef)
export ADDITIONAL_LIBS = $(_SOC_ROOT)/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib \
  $(wildcard $(_SOC_ROOT)/deliverables/p3-optimize/synth/macros/rom_banks/*_typ.lib)
export ADDITIONAL_GDS = $(wildcard $(DESIGN_HOME)/$(PLATFORM)/$(DESIGN_NICKNAME)/gds/*.gds)

# Routing: signal met1-met5, clock strictly met3-met5 (low-RC upper metals, matching baseline)
export MIN_ROUTING_LAYER     = met1
export MIN_CLK_ROUTING_LAYER = met3
export MAX_ROUTING_LAYER     = met5
export GRT_CONGESTION_ITERATIONS = 100

# Separate post-DRT antenna rounds (baseline-grade iterative repair + DRT)
export SKIP_ANTENNA_REPAIR_POST_DRT = 1

# Synthesis memory limit & parallelism
export SYNTH_MEMORY_MAX_BITS = 20000
export NUM_CORES = 32

# Tool paths
export YOSYS        ?= $(shell command -v yosys 2>/dev/null || echo /home/soclab/tools/oss-cad-suite/bin/yosys)
export YOSYS_EXE    ?= $(YOSYS)
export OPENROAD     ?= $(shell command -v openroad 2>/dev/null || echo /home/soclab/.local/OpenROAD/bin/openroad)
export OPENROAD_EXE ?= $(OPENROAD)
export KLAYOUT      = /usr/bin/klayout
