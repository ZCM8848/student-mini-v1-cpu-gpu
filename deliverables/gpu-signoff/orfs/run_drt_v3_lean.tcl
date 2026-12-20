# Clean 48-thread Detailed Route on lean-diode + GRT-timing-locked signoff_v3 GPU (5_4_lean_locked.odb -> 5_5_lean_routed.odb).
# Strictly met1-met4 signal / met3-met4 clock (met5 power-only), hotspot kept clean, zero stale wires.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work

set_thread_count 48
read_db $res/5_4_lean_locked.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
global_connect
set_routing_layers -signal met1-met4 -clock met3-met4

detailed_route \
  -output_drc $wrk/drt_v3_lean.drc \
  -output_maze $wrk/drt_v3_lean_maze.log \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1

set ant [check_antennas -report_file $wrk/drt_v3_lean.ant]
puts "DRT_V3_LEAN_ANT_NETS $ant"
write_db $res/5_5_lean_routed.odb
puts "DRT_V3_LEAN_DONE"
