# OpenROAD power estimate for the p3_dot4 block (post-route, with parasitics).
# Method mirrors baseline (report_power on routed netlist + final SPEF, tt 25C 1.8V).
# Activity: default static propagation (the dot4 is a small combinational-read
# register block; trace-driven gatesim program is built under synth/gatesim-build/
# for a future cycle-accurate SAIF annotation).
set plat /home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd
set out  /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/orfs/work
set ev   /mnt/hotmodels/SOC/deliverables/p3-optimize/evidence/phys

read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_def $ev/6_final.def
read_sdc $ev/6_final.sdc
read_spef $ev/6_final.spef

create_clock -name clk -period 10 [get_ports clk]
set_propagated_clock [all_clocks]
# default switching activity for unannotated nets (baseline uses trace-driven SAIF;
# this is a static estimate for the tiny dot4 block)

report_power
report_power -digits 6
puts "POWER_DONE"
