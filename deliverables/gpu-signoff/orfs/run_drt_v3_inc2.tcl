# Clean 48-thread Detailed Route on smooth 33k-diode, single-pass-GRT, timing-locked 5_4_inc2_ready.odb -> 5_5_inc2_routed.odb.
# Strictly met1-met4 signal / met3-met4 clock (met5 power-only).
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work

set_thread_count 48
read_db $res/5_4_inc2_ready.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
global_connect
set_routing_layers -signal met1-met4 -clock met3-met4

detailed_route \
  -output_drc $wrk/drt_v3_inc2.drc \
  -output_maze $wrk/drt_v3_inc2_maze.log \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1

set ant [check_antennas -report_file $wrk/drt_v3_inc2.ant]
puts "DRT_V3_INC2_ANT_NETS $ant"
write_db $res/5_5_inc2_routed.odb
puts "DRT_V3_INC2_DONE"
