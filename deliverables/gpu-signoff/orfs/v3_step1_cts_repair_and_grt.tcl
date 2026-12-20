# signoff_v3 Step 1: Post-CTS io_clock alignment, setup/hold repair, clock NDR clear,
# and clean met1-met4 global routing (met5 power-only, matching source/).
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

read_db $res/4_1_cts.odb
read_sdc $res/4_cts.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

# Measure actual flat CTS insertion delay midpoint
estimate_parasitics -placement
tee -variable skew_out {report_clock_skew -digits 4}
set io_lat 5.8000
if {[regexp -- {([0-9.]+)\s+source latency} $skew_out -> src_lat] &&
    [regexp -- {-?([0-9.]+)\s+target latency} $skew_out -> tgt_lat]} {
  set io_lat [format %.4f [expr {($src_lat + $tgt_lat) / 2.0}]]
}
puts "V3_MEASURED_IO_CLOCK_LATENCY=$io_lat"
set_clock_latency $io_lat [get_clocks io_clock]

puts "V3_PRE_REPAIR SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

repair_timing -setup -setup_margin 0.40 -repair_tns 100 -verbose
repair_timing -hold -hold_margin 0.18 -verbose
detailed_placement
check_placement
estimate_parasitics -placement
puts "V3_POST_CTS_REPAIR SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

write_db $res/4_2_cts_repaired.odb
write_sdc -no_timestamp $res/4_2_cts_repaired.sdc

# Clear CTS_NDR_* rules on clock nets to avoid GRT-0273 reset loop
set block [ord::get_db_block]
set cleared_ndr 0
foreach net [$block getNets] {
  if {[$net getNonDefaultRule] ne "NULL"} {
    $net setNonDefaultRule NULL
    incr cleared_ndr
  }
}
puts "V3_CLEARED_CLOCK_NDR_NETS=$cleared_ndr"

# Clean met1-met4 signal / met3-met4 clock global route (met5 power-only!)
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

global_route -congestion_iterations 25 -congestion_report_iter_step 5 -congestion_report_file $wrk/v3_grt_cong.rpt -allow_congestion -verbose
estimate_parasitics -global_routing
puts "V3_5_0_GRT SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
puts "=== V3 5_0 TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== V3 5_0 TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary

write_db $res/5_0_grt_base.odb
write_sdc -no_timestamp $res/5_0_grt_base.sdc
puts "V3_STEP1_DONE"
