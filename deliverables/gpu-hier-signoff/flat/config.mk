# Flat ORFS physical config (run ONLY through 3_place.odb for 4-quadrant partitioning)
# Unmodified baseline GPU vortex_physical_top, SKY130HD, 100 MHz, 7400 x 7400 um.
export DESIGN_NICKNAME = gpu_hier_flat
export DESIGN_NAME     = vortex_physical_top
export PLATFORM        = sky130hd

HIER_ROOT := /mnt/hotmodels/SOC/deliverables/gpu-hier-signoff
SRC_ROOT  := /mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources
STAGED    := $(HIER_ROOT)/openram/staged
export WORK_HOME = $(HIER_ROOT)/work/orfs_work

export VERILOG_FILES = \
  $(HIER_ROOT)/rtl/macros-blackboxes.v \
  $(HIER_ROOT)/rtl/vortex_banked_large_sram_wrappers.sv \
  $(HIER_ROOT)/rtl/gpu_status_command_adapter.sv \
  $(HIER_ROOT)/rtl/gpu_fault_memory_adapter.sv \
  $(HIER_ROOT)/rtl/vortex_physical_top.sv \
  $(HIER_ROOT)/rtl/project-banked.v

export VERILOG_FILES_BLACKBOX = $(HIER_ROOT)/rtl/macros-blackboxes.v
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

export SDC_FILE = $(HIER_ROOT)/flat/constraint.sdc

# Timing-driven synthesis (ABC 8.0 ns target for 10.0 ns signoff margin)
export ABC_CLOCK_PERIOD_IN_PS = 8000
export ABC_AREA = 0
export TNS_END_PERCENT = 100
export SYNTH_MEMORY_MAX_BITS = 10000

# Floorplan: exact 7400 x 7400 um die, quadrant-clustered macros
export DIE_AREA  = 0 0 7400 7400
export CORE_AREA = 10 10 7390 7390
export PLACE_DENSITY = 0.25

export IO_CONSTRAINTS      = $(HIER_ROOT)/flat/pin_placement.tcl
export MACRO_PLACEMENT_TCL = $(HIER_ROOT)/flat/macro_placement.tcl
export MACRO_PLACE_HALO    = 25 25

# PDN & RC calibration
export PDN_TCL = $(HIER_ROOT)/flat/pdn.tcl
export PRE_PDN_TCL = $(SRC_ROOT)/ppa/openram/connect_openram_power.tcl
export PRE_GLOBAL_PLACE_TCL = $(SRC_ROOT)/integration/student-mini/rc_calibrated.tcl
export PRE_RESIZE_TCL       = $(SRC_ROOT)/integration/student-mini/rc_calibrated.tcl

export NUM_CORES    = 32
export YOSYS        = /home/soclab/.local/yosys/bin/yosys
export YOSYS_EXE    = /home/soclab/.local/yosys/bin/yosys
export SYNTH_SCRIPT = $(HIER_ROOT)/flat/synth_batch_abc.tcl
export OPENROAD     = /home/soclab/.local/OpenROAD/bin/openroad
export OPENROAD_EXE = /home/soclab/.local/OpenROAD/bin/openroad
export KLAYOUT      = /usr/bin/klayout
export GDS_FINAL_FILE =
