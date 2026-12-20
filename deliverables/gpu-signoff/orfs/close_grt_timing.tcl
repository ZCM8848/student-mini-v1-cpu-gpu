# Clean post-CTS timing closure + low-congestion GRT + useful skew for flat GPU signoff_v2.
# Starts from saved 4_2_cts_repaired.odb -> produces timing-closed 5_1_grt.odb & 5_1_grt.sdc.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/gpu-signoff/openram/staged
set res  ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v2

set_thread_count 32
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
foreach m {vortex_dp_80x64_w4 vortex_sp_32x256_w1 vortex_sp_64x128_w8 vortex_sp_32x1024_w4} {
  read_liberty $mac/$m/${m}_TT_1p8V_25C.lib
}

read_db $res/4_2_cts_repaired.odb
read_sdc $res/4_2_cts_repaired.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

# Step 1: Fast placement-level second setup/hold repair pass (fixes remaining _0/_1 gates & rst_ni tree)
estimate_parasitics -placement
puts "PRE_PASS2 SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min]"
repair_timing -setup -setup_margin 0.45 -repair_tns 100 -verbose
repair_timing -hold -hold_margin 0.15 -verbose
detailed_placement
check_placement
estimate_parasitics -placement
puts "POST_PASS2 SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min]"

# Step 2: Clear CTS_NDR rules on top clock trunk nets
set block [ord::get_db_block]
set cleared_ndr 0
foreach net [$block getNets] {
  if {[$net getNonDefaultRule] ne "NULL"} {
    $net setNonDefaultRule NULL
    incr cleared_ndr
  }
}
puts "CLEARED_CLOCK_NDR_NETS=$cleared_ndr"

# Step 3: Clean global routing (avoid over-derating met3-met5 & avoid 50-iter detour blowup)
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_global_routing_layer_adjustment met5 0.0
set_routing_layers -signal met1-met5 -clock met3-met5
global_route -congestion_iterations 10 -allow_congestion -verbose
estimate_parasitics -global_routing
puts "POST_GRT_PRE_OPT SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
puts "=== POST-GRT PRE-OPT TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary

# Step 4: Post-GRT incremental setup repair + hold repair + multi-pass useful skew
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/useful_skew_eco.tcl

global_route -start_incremental -allow_congestion
repair_timing -setup -setup_margin 0.40 -sequence sizeup,swap,buffer -repair_tns 100 -verbose
if {[sta::worst_slack -min] < 0.12} {
  repair_timing -hold -hold_margin 0.15 -verbose
}
puts "POST_GRT_RSZ SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

for {set pass 1} {$pass <= 4} {incr pass} {
  if {[sta::worst_slack -max] >= 0.35} { break }
  set moved [useful_skew 0.45 0.15 0.40]
  puts "USEFUL_SKEW_PASS_$pass moved=$moved wns=[sta::worst_slack -max] tns=[sta::total_negative_slack -max] hold=[sta::worst_slack -min]"
  if {$moved == 0} { break }
}
if {[sta::worst_slack -min] < 0.12} {
  repair_timing -hold -hold_margin 0.15 -verbose
}

detailed_placement
check_placement
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "POST_GRT_FINAL SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== POST-GRT FINAL TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== POST-GRT FINAL TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== POST-GRT FINAL WORST SETUP FULL ==="
report_checks -path_delay max -fields {slew cap input_pins net} -digits 3
puts "=== POST-GRT FINAL CLOCK SKEW ==="
report_clock_skew -digits 4

write_db $res/5_1_grt.odb
write_sdc -no_timestamp $res/5_1_grt.sdc
puts "CLOSE_GRT_TIMING_DONE"
