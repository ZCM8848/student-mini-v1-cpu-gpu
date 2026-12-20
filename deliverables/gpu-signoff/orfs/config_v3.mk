# Flat full-chip ORFS physical sign-off config for unmodified GPU vortex_physical_top.
# SKY130HD, 100 MHz (10.0 ns), ZERO set_false_path, 7400 x 7400 um pin-compatible die,
# 37 freshly generated OpenRAM 1W+1R SRAM macros (via3 dogbones + 1000 DBU normalized LEF).
export DESIGN_NICKNAME = gpu_vortex_pincmp
export DESIGN_NAME     = vortex_physical_top
export PLATFORM        = sky130hd

GPU_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
SRC_ROOT := $(abspath $(GPU_ROOT)/../../source/student-mini-v1-cpu-gpu/sources)
STAGED   := $(GPU_ROOT)/openram/staged

export VERILOG_FILES = \
  $(GPU_ROOT)/rtl/macros-blackboxes.v \
  $(GPU_ROOT)/rtl/vortex_banked_large_sram_wrappers.sv \
  $(GPU_ROOT)/rtl/gpu_status_command_adapter.sv \
  $(GPU_ROOT)/rtl/gpu_fault_memory_adapter.sv \
  $(GPU_ROOT)/rtl/vortex_physical_top.sv \
  $(GPU_ROOT)/rtl/project-banked.v

export VERILOG_FILES_BLACKBOX = $(GPU_ROOT)/rtl/macros-blackboxes.v
export SYNTH_BLACKBOXES = vortex_dp_80x64_w4 vortex_sp_32x256_w1 vortex_sp_32x512_w4 vortex_sp_32x1024_w4 vortex_sp_64x128_w8 vortex_sp_128x128_w16

export ADDITIONAL_LEFS = \
  $(STAGED)/vortex_dp_80x64_w4/vortex_dp_80x64_w4.lef \
  $(STAGED)/vortex_sp_32x256_w1/vortex_sp_32x256_w1.lef \
  $(STAGED)/vortex_sp_64x128_w8/vortex_sp_64x128_w8.lef \
  $(STAGED)/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4.lef

export ADDITIONAL_LIBS = \
  $(STAGED)/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib \
  $(STAGED)/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib \
  $(STAGED)/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib \
  $(STAGED)/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4_TT_1p8V_25C.lib

export ADDITIONAL_GDS = \
  $(STAGED)/vortex_dp_80x64_w4/vortex_dp_80x64_w4.gds \
  $(STAGED)/vortex_sp_32x256_w1/vortex_sp_32x256_w1.gds \
  $(STAGED)/vortex_sp_64x128_w8/vortex_sp_64x128_w8.gds \
  $(STAGED)/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4.gds

# Clean 100 MHz (10.0 ns) constraint, ZERO false_path
export SDC_FILE = $(GPU_ROOT)/orfs/constraint.sdc

# Timing-driven synthesis (ABC 8.0 ns target for 10.0 ns signoff margin)
export ABC_CLOCK_PERIOD_IN_PS = 8000
export ABC_AREA = 0
export TNS_END_PERCENT = 100
export SYNTH_MEMORY_MAX_BITS = 10000

# Floorplan: exact 7400 x 7400 um pin-compatible die
export DIE_AREA  = 0 0 7400 7400
export CORE_AREA = 10 10 7390 7390
export PLACE_DENSITY = 0.30

# Exact 2,366 baseline LEFT-edge signal pins + 37-macro grid-aligned placement
export IO_CONSTRAINTS      = $(GPU_ROOT)/orfs/pin_placement.tcl
export MACRO_PLACEMENT_TCL = $(GPU_ROOT)/orfs/macro_placement_v3.tcl
export MACRO_PLACE_HALO    = 25 25

# Full-chip PDN with explicit OpenRAM vccd1/vssd1 -> VDD/VSS connections
export PDN_TCL = $(GPU_ROOT)/orfs/pdn.tcl
export PRE_PDN_TCL = $(SRC_ROOT)/ppa/openram/connect_openram_power.tcl

# Calibrated wire RC (matching OpenRCX SPEF) during place/resize/CTS/GRT
export PRE_GLOBAL_PLACE_TCL = $(SRC_ROOT)/integration/student-mini/rc_calibrated.tcl
export PRE_RESIZE_TCL       = $(SRC_ROOT)/integration/student-mini/rc_calibrated.tcl
export PRE_CTS_TCL          = $(SRC_ROOT)/integration/student-mini/rc_calibrated.tcl
export PRE_GLOBAL_ROUTE_TCL = $(SRC_ROOT)/integration/student-mini/rc_calibrated.tcl

# Timing repair margins (run post-CTS repair after measuring real flat CTS insertion delay)
export SKIP_CTS_REPAIR_TIMING = 1
export SETUP_SLACK_MARGIN = 0.25
export HOLD_SLACK_MARGIN  = 0.08
export OPT_POST_GRT_WNS   = 1

# Routing: signal met1-met5, clock met3-met5
export MIN_ROUTING_LAYER     = met1
export MIN_CLK_ROUTING_LAYER = met3
export MAX_ROUTING_LAYER     = met4
export GRT_CONGESTION_ITERATIONS = 100
export GLOBAL_ROUTE_ARGS = -congestion_report_iter_step 5 -allow_congestion

# Run antenna repair as clean fresh-process post-DRT rounds (run_antenna_loop.sh)
export SKIP_ANTENNA_REPAIR_POST_DRT = 1

# Parallelism & tool paths
export NUM_CORES    = 48
export YOSYS        ?= $(shell command -v yosys 2>/dev/null || echo /home/soclab/.local/yosys/bin/yosys)
export YOSYS_EXE    ?= $(YOSYS)
export SYNTH_SCRIPT = $(GPU_ROOT)/orfs/synth_batch_abc.tcl
export OPENROAD     ?= $(shell command -v openroad 2>/dev/null || echo /home/soclab/.local/OpenROAD/bin/openroad)
export OPENROAD_EXE ?= $(OPENROAD)
export KLAYOUT      = /usr/bin/klayout
export GDS_FINAL_FILE =
