# Post-CTS io_clock latency alignment, setup/hold timing repair, useful skew (if needed),
# legalization, clean global route (with clock NDRs cleared to prevent GRT-0273 reset loops),
# and post-GRT incremental timing closure.
# Clean 10.0 ns constraint, ZERO set_false_path.
# Env: FLOW_VARIANT (default signoff_v2)
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/gpu-signoff/openram/staged
set fv   [expr {[info exists env(FLOW_VARIANT)] ? $env(FLOW_VARIANT) : "signoff_v2"}]
set res  ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/$fv

set_thread_count 32
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
foreach m {vortex_dp_80x64_w4 vortex_sp_32x256_w1 vortex_sp_64x128_w8 vortex_sp_32x1024_w4} {
  read_liberty $mac/$m/${m}_TT_1p8V_25C.lib
}

read_db $res/4_1_cts.odb
read_sdc $res/4_cts.sdc
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl

set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

# Measure actual flat CTS insertion delay midpoint from report_clock_skew
estimate_parasitics -placement
tee -variable skew_out {report_clock_skew -digits 4}
set io_lat 5.8000
if {[regexp -- {([0-9.]+)\s+source latency} $skew_out -> src_lat] &&
    [regexp -- {-?([0-9.]+)\s+target latency} $skew_out -> tgt_lat]} {
  set io_lat [format %.4f [expr {($src_lat + $tgt_lat) / 2.0}]]
}
puts "MEASURED_IO_CLOCK_LATENCY=$io_lat"
set_clock_latency $io_lat [get_clocks io_clock]

puts "=== PRE-REPAIR TIMING ==="
puts "PRE_REPAIR SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# 1. Post-CTS setup & hold repair (aggressive margins for SPEF signoff)
repair_timing -setup -setup_margin 0.40 -repair_tns 100 -verbose
repair_timing -hold -hold_margin 0.15 -verbose
detailed_placement
check_placement
estimate_parasitics -placement

puts "POST_CTS_REPAIR SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
puts "=== POST-CTS TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== POST-CTS TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary

write_db $res/4_2_cts_repaired.odb
write_sdc -no_timestamp $res/4_2_cts_repaired.sdc

# 2. Clear CTS_NDR_* rules on top clock trunk nets so GRT does not enter GRT-0273 reset loop
set block [ord::get_db_block]
set cleared_ndr 0
foreach net [$block getNets] {
  if {[$net getNonDefaultRule] ne "NULL"} {
    $net setNonDefaultRule NULL
    incr cleared_ndr
  }
}
puts "CLEARED_CLOCK_NDR_NETS=$cleared_ndr"

# 3. Clean global routing (met1-met5 signal, met3-met5 clock)
set_global_routing_layer_adjustment met1-met5 0.2
set_routing_layers -signal met1-met5 -clock met3-met5
global_route -congestion_iterations 50 -congestion_report_iter_step 5 -allow_congestion -verbose
estimate_parasitics -global_routing
puts "POST_GRT_PRE_OPT SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# 4. Incremental post-GRT setup/hold repair + useful skew (up to 3 passes if needed)
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/useful_skew_eco.tcl

global_route -start_incremental -allow_congestion
repair_timing -setup -setup_margin 0.35 -sequence sizeup,swap,buffer -repair_tns 100 -verbose
repair_timing -hold -hold_margin 0.12 -verbose

for {set pass 1} {$pass <= 3} {incr pass} {
  if {[sta::worst_slack -max] >= 0.30} { break }
  set moved [useful_skew 0.50 0.15 0.35]
  puts "USEFUL_SKEW_PASS_$pass moved=$moved wns=[sta::worst_slack -max] tns=[sta::total_negative_slack -max] hold=[sta::worst_slack -min]"
  if {$moved == 0} { break }
}
if {[sta::worst_slack -min] < 0.10} {
  repair_timing -hold -hold_margin 0.12 -verbose
}

detailed_placement
check_placement
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing

set swns2 [sta::worst_slack -max]
set stns2 [sta::total_negative_slack -max]
set hwns2 [sta::worst_slack -min]
set htns2 [sta::total_negative_slack -min]
puts "POST_GRT_REPAIR SETUP_WNS=$swns2 SETUP_TNS=$stns2 HOLD_WNS=$hwns2 HOLD_TNS=$htns2"
puts "=== POST-GRT TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== POST-GRT TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== POST-GRT WORST SETUP FULL ==="
report_checks -path_delay max -fields {slew cap input_pins} -digits 3

write_db $res/5_1_grt.odb
write_sdc -no_timestamp $res/5_1_grt.sdc
puts "POST_CTS_REPAIR_AND_GRT_DONE"
