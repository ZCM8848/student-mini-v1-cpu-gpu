# 48-thread fresh detailed_route on 5_8_inc4_grt.odb -> 5_8_inc4_routed.odb
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work

set_thread_count 48
read_db $res/5_8_inc4_grt_pol.odb
set_routing_layers -signal met1-met4 -clock met3-met4

detailed_route \
  -output_drc $wrk/drt_v3_inc4.drc \
  -drc_report_iter_step 5 \
  -droute_end_iter 55 \
  -verbose 1

set ant [check_antennas -report_file $wrk/drt_v3_inc4.ant]
puts "INC4_DRT_AFTER_ANT=$ant"
write_db $res/5_8_inc4_routed.odb
puts "INC4_DRT_DONE"
