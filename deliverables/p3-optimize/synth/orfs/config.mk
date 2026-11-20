# ORFS design config for the p3_dot4 compute register (the circuit optimisation
# added to the CPU for P3).  Runs the full front-end + back-end flow on SKY130HD.
export DESIGN_NAME = p3_dot4
export PLATFORM    = sky130hd

export VERILOG_FILES = /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/p3_dot4.v
export SDC_FILE      = /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/orfs/constraint.sdc

export CORE_UTILIZATION = 30
export TNS_END_PERCENT  = 100
export PLACE_DENSITY    = 70
export CORE_MARGIN       = 4
# extra global-routing congestion repair iterations for the IO-heavy 32-bit datapath
export GLOBAL_ROUTE_ARGS = -congestion_iterations 100
