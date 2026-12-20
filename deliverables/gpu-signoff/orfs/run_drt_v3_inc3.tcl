# Clean 48-thread Detailed Route on corridor-safe, timing-locked 5_6_inc3_grt.odb -> 5_7_inc3_routed.odb.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work

set_thread_count 48
read_db $res/5_6_inc3_grt.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
global_connect
set_routing_layers -signal met1-met4 -clock met3-met4

detailed_route \
  -output_drc $wrk/drt_v3_inc3.drc \
  -output_maze $wrk/drt_v3_inc3_maze.log \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1

set ant [check_antennas -report_file $wrk/drt_v3_inc3.ant]
puts "DRT_V3_INC3_ANT_NETS $ant"
write_db $res/5_7_inc3_routed.odb
puts "DRT_V3_INC3_DONE"
