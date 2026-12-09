# Clear signal dbWires after antenna diode insertion and rebuild clean GRT (64 threads)
set plat      /home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd
set mac       /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/macros
set sram_dir  /mnt/hotmodels/SOC/deliverables/gpu-hier-signoff/openram/staged/vortex_sp_32x1024_w4
set build_dir /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/pincmp/build_v5_1r1w
set clean_sdc /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/pincmp/orfs_flow/designs/sky130hd/cpu_soc_pincmp/constraint.sdc

set_thread_count 64
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $sram_dir/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

read_db $env(IN_ODB)
read_sdc $clean_sdc
set_propagated_clock [all_clocks]

foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_global_routing_layer_adjustment met1-met5 0.2
set_routing_layers -signal met1-met5 -clock met3-met5

set before [check_antennas]
puts "V5_CLEAN_GRT_ANT_BEFORE=$before"
repair_antennas -allow_congestion -ratio_margin 5
check_placement
global_connect

set block [ord::get_db_block]
set cleared 0
foreach net [$block getNets] {
  if {![$net isSpecial] && [$net getWire] ne "NULL"} {
    odb::dbWire_destroy [$net getWire]
    incr cleared
  }
}
puts "V5_CLEAN_GRT_CLEARED_WIRES=$cleared"

set_global_routing_layer_adjustment met1-met5 0.2
set_routing_layers -signal met1-met5 -clock met3-met5
global_route -congestion_iterations 50 -verbose

estimate_parasitics -global_routing
puts "V5_CLEAN_GRT_STA SETUP_WNS=[sta::worst_slack -max] HOLD_WNS=[sta::worst_slack -min]"
write_db $env(OUT_ODB)
puts "V5_CLEAN_GRT_COMPLETE"
