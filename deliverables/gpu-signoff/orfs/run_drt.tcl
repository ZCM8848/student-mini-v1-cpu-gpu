# Clean fresh-process 48-thread Detailed Route for timing-closed flat GPU signoff_v2 (5_1_grt.odb -> 5_2_route.odb).
# Runs without liberty for low RAM / fast convergence to DRC=0.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v2
set wrk ${_soc_root}/deliverables/gpu-signoff/work

set_thread_count 48
read_db $res/5_1_grt.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
global_connect
set_routing_layers -signal met1-met5 -clock met3-met5

detailed_route \
  -output_drc $wrk/drt_v2.drc \
  -output_maze $wrk/drt_v2_maze.log \
  -droute_end_iter 64 \
  -verbose 1

set ant [check_antennas -report_file $wrk/drt_v2.ant]
puts "DRT_V2_ANTENNA_NETS $ant"
write_db $res/5_2_route.odb
puts "DRT_V2_DONE"
