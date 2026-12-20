# Clean single-pass met1-met4 GRT on corridor-safe, timing-locked 5_6_inc3_pre.odb -> 5_6_inc3_grt.odb.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/gpu-signoff/openram/staged
set res  ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk  ${_soc_root}/deliverables/gpu-signoff/work

set_thread_count 48
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
foreach m {vortex_dp_80x64_w4 vortex_sp_32x256_w1 vortex_sp_64x128_w8 vortex_sp_32x1024_w4} {
  read_liberty $mac/$m/${m}_TT_1p8V_25C.lib
}

read_db $res/5_6_inc3_pre.odb
read_sdc $res/5_4_inc2_ready.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]

detailed_placement
set block [ord::get_db_block]
foreach inst [$block getInsts] {
  if {[$inst getPlacementStatus] eq "FIRM" && [[$inst getMaster] getType] ne "BLOCK"} {
    $inst setPlacementStatus PLACED
  }
}
check_placement
global_connect

set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

global_route -congestion_iterations 25 -congestion_report_iter_step 5 -congestion_report_file $wrk/v3_inc3_grt_cong.rpt -allow_congestion -verbose
estimate_parasitics -global_routing
puts "INC3_GRT SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
puts "=== INC3_GRT TOP 10 SETUP ==="
report_checks -path_delay max -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== INC3_GRT TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
write_db $res/5_6_inc3_grt.odb
write_sdc -no_timestamp $res/5_6_inc3_grt.sdc
puts "INC3_GRT_DONE"
