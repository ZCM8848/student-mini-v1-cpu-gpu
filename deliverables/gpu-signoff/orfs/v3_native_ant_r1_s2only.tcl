# Native OpenROAD antenna_round.tcl on DRC=0 pre-shielded 5_3_ant_routed.odb -> 5_4_ant_r1.odb.
# NO manual dbWire_destroy (avoids DRT-0206!) + -or_seed 2 (shifts worker grid away from _354467_/S0 border).
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work/v3_native_ant

set_thread_count 48
read_db $res/5_3_ant_routed.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_routing_layers -signal met1-met4 -clock met3-met4

set before [check_antennas]
puts "NATIVE_S2ONLY_ANT_BEFORE $before"
repair_antennas -allow_congestion
global_connect
check_placement

detailed_route \
  -output_drc $wrk/r1_s2only.drc \
  -drc_report_iter_step 5 \
  -or_seed 2 \
  -droute_end_iter 64 \
  -verbose 1

set after [check_antennas -report_file $wrk/r1_s2only.ant]
puts "NATIVE_S2ONLY_ANT_AFTER $after"
write_db $res/5_4_ant_r1.odb
puts "NATIVE_S2ONLY_DONE"
