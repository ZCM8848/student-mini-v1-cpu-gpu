# Phase 2: Legalize ONLY newly added proactive diodes, release FIRM, run clean met1-met4 GRT,
# and close Setup >= +0.42 ns AND Hold >= +0.36 ns (absorbing real OpenRCX SPEF delta cleanly!).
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

read_db $res/5_4_full_diode_pre.odb
read_sdc $res/5_2_ant_grt.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

# 1. Legalize ONLY newly added diodes (existing cells were marked FIRM in Phase 1), then release FIRM
detailed_placement
set block [ord::get_db_block]
foreach inst [$block getInsts] {
  if {[$inst getPlacementStatus] eq "FIRM" && [[$inst getMaster] getType] eq "CORE"} {
    $inst setPlacementStatus PLACED
  }
}
check_placement
global_connect

# 2. Clean met1-met4 signal / met3-met4 clock global route (met5 power-only!)
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

global_route -congestion_iterations 25 -congestion_report_iter_step 5 -congestion_report_file $wrk/v3_full_diode_grt_cong.rpt -allow_congestion -verbose
estimate_parasitics -global_routing
puts "FULL_DIODE_GRT_INIT SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# 3. Aggressive Setup (>= +0.42 ns) + Hold (>= +0.36 ns) margin closure BEFORE DRT
#    so real OpenRCX SPEF passes strictly with ZERO setup & ZERO hold violations!
global_route -start_incremental -allow_congestion
repair_timing -setup -setup_margin 0.48 -sequence sizeup,swap,buffer -repair_tns 100 -verbose
repair_timing -hold -hold_margin 0.38 -verbose
detailed_placement
check_placement
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "FULL_DIODE_GRT_AFTER_RSZ SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== FULL_DIODE TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== FULL_DIODE TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary

write_db $res/5_4_full_diode_grt.odb
write_sdc -no_timestamp $res/5_4_full_diode_grt.sdc
puts "FULL_DIODE_GRT_DONE"
