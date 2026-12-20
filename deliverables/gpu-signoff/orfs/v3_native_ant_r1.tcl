# Native OpenROAD antenna_round.tcl flow on DRC=0 pre-shielded 5_3_ant_routed.odb -> 5_4_ant_r1.odb.
# Fixes the single gcell-border DRT-1231 on _354467_/S0 (net88908) by re-routing net88908 cleanly
# and shifting worker tile boundary via -or_seed 2.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work/v3_native_ant

set_thread_count 48
read_db $res/5_3_ant_routed.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_routing_layers -signal met1-met4 -clock met3-met4

# Cleanly re-guide net88908 (the 1 net whose met1 shape crossed gcell border y=2332200 at _354467_/S0)
set block [ord::get_db_block]
set n_fix [$block findNet "net88908"]
if {$n_fix ne "NULL" && [$n_fix getWire] ne "NULL"} {
  global_route -start_incremental -allow_congestion
  odb::dbWire_destroy [$n_fix getWire]
  global_route -end_incremental -allow_congestion
  puts "REGUIDED_NET88908_OK"
}

set before [check_antennas]
puts "NATIVE_R1_ANT_BEFORE $before"
repair_antennas -allow_congestion
global_connect
check_placement

detailed_route \
  -output_drc $wrk/r1.drc \
  -drc_report_iter_step 5 \
  -or_seed 2 \
  -droute_end_iter 64 \
  -verbose 1

set after [check_antennas -report_file $wrk/r1.ant]
puts "NATIVE_R1_ANT_AFTER $after"
write_db $res/5_4_ant_r1.odb
puts "NATIVE_R1_DONE"
