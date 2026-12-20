# Insert antenna diodes on post-DRT ODB, then destroy signal dbWires and run a clean
# full global_route (with SDC clock recognition + 0.2 layer adjustment) so DRT converges
# cleanly in ~12 min with 0/0/0 congestion instead of stalling single-threaded on piled-up
# incremental guides.
# Env: SIGNOFF_ODB, SIGNOFF_OUT, SIGNOFF_RATIO_MARGIN (default 5)
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set clean_sdc ${_soc_root}/deliverables/p3-optimize/synth/pincmp/orfs_flow/designs/sky130hd/cpu_soc_pincmp/constraint.sdc

set_thread_count 32
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

read_db $env(SIGNOFF_ODB)
read_sdc $clean_sdc
set_propagated_clock [all_clocks]

foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_global_routing_layer_adjustment met1-met5 0.2
set_routing_layers -signal met1-met5 -clock met3-met5

set margin [expr {[info exists env(SIGNOFF_RATIO_MARGIN)] ? $env(SIGNOFF_RATIO_MARGIN) : 5}]
set before [check_antennas]
puts "SIGNOFF_CLEAN_GRT_ANT_BEFORE $before margin=$margin"

# 1. Insert antenna diodes & legalize
repair_antennas -allow_congestion -ratio_margin $margin
check_placement
global_connect

# 2. Clear all non-special detailed dbWires so global_route builds fresh congestion-free guides
set block [ord::get_db_block]
set cleared 0
foreach net [$block getNets] {
  if {![$net isSpecial] && [$net getWire] ne "NULL"} {
    odb::dbWire_destroy [$net getWire]
    incr cleared
  }
}
puts "SIGNOFF_CLEAN_GRT_CLEARED_WIRES $cleared"

# 3. Clean full global_route (recognizes all clock nets via SDC -> met3-met5)
set_global_routing_layer_adjustment met1-met5 0.2
set_routing_layers -signal met1-met5 -clock met3-met5
global_route -congestion_iterations 50 -verbose

# 4. Quick GRT-based STA sanity check
estimate_parasitics -global_routing
set swns [sta::worst_slack -max]
set hwns [sta::worst_slack -min]
puts "SIGNOFF_CLEAN_GRT_STA SETUP_WNS=$swns HOLD_WNS=$hwns"

write_db $env(SIGNOFF_OUT)
puts "SIGNOFF_CLEAN_GRT_DONE"
