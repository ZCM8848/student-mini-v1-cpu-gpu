# Surgical delay-balanced clock tree for data_mem_quad0..3 on signoff_v4 (m2sPipe bypass + fixed dot4 SoC).
# Pure clock-tree buffering (ZERO RTL/logic changes, ZERO false paths).
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/p3-optimize/synth/macros
set res  ${_soc_root}/deliverables/p3-optimize/synth/pincmp/orfs_flow/results/sky130hd/cpu_soc_pincmp/signoff_v4
set rpt  ${_soc_root}/deliverables/p3-optimize/synth/pincmp/orfs_flow/reports/sky130hd/cpu_soc_pincmp/signoff_v4

set_thread_count 32

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty ${_soc_root}/deliverables/p3-optimize/synth/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

read_db $res/5_1_grt.odb
read_sdc $res/5_1_grt.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl

set_dont_use {
  sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8
  sky130_fd_sc_hd__lpflow_bleeder_1
  sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_2
  sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8
  sky130_fd_sc_hd__lpflow_clkbufkapwr_16
  sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_2
  sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8
  sky130_fd_sc_hd__lpflow_clkinvkapwr_16
  sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4
  sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8
  sky130_fd_sc_hd__lpflow_decapkapwr_12
  sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1
  sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1
  sky130_fd_sc_hd__lpflow_inputisolatch_1
  sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_2
  sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8
  sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16
  sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_4
  sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1
  sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2
  sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4
}

set_routing_layers -signal met1-met5 -clock met3-met5
set_global_routing_layer_adjustment met1-met5 0.2
set_propagated_clock [all_clocks]

set block [ord::get_db_block]
set clkbuf_master  [[ord::get_db] findMaster sky130_fd_sc_hd__clkbuf_16]
set dly50_1_master [[ord::get_db] findMaster sky130_fd_sc_hd__clkdlybuf4s50_1]
set dly50_2_master [[ord::get_db] findMaster sky130_fd_sc_hd__clkdlybuf4s50_2]
set dly25_2_master [[ord::get_db] findMaster sky130_fd_sc_hd__clkdlybuf4s25_2]

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set t [[$it getMTerm] getSigType]
    if {$t eq "POWER"} { $it connect [$block findNet VDD] }
    if {$t eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}

proc make_clkbuf {block master name in_net out_net_name x_um y_um} {
  set dbu [$block getDbUnitsPerMicron]
  set inst [odb::dbInst_create $block $master $name]
  $inst setLocation [expr {int($x_um * $dbu)}] [expr {int($y_um * $dbu)}]
  $inst setPlacementStatus PLACED
  connect_pg $block $inst
  set out_net [odb::dbNet_create $block $out_net_name]
  $out_net setSigType CLOCK
  [$inst findITerm A] connect $in_net
  [$inst findITerm X] connect $out_net
  return $out_net
}

# Tap from wire22227/X at (3422.86, 1645.60), fall=5.576ns
set tap_inst [$block findInst wire22227]
if {$tap_inst eq "NULL"} { error "wire22227 not found" }
set tap_net [[$tap_inst findITerm X] getNet]
puts "Tapping data_mem_quad clocks from [$tap_inst getName]/X -> [$tap_net getName]"

# Right branch for quad2 & quad3
set qr_n0    [make_clkbuf $block $clkbuf_master  qclk_r0       $tap_net qclk_net_r0       3750.0 1320.0]
set qr_d2a   [make_clkbuf $block $dly50_2_master qclk_r2_dly   $qr_n0   qclk_net_r2_dly   4118.0  520.0]
set qr_d2b   [make_clkbuf $block $dly25_2_master qclk_r2_dly2  $qr_d2a  qclk_net_r2_dly2  4130.0  520.0]
set qr_leaf2 [make_clkbuf $block $clkbuf_master  qclk_r2_leaf  $qr_d2b  qclk_net_r2_leaf  4145.0  520.0]
set qr_d3    [make_clkbuf $block $dly25_2_master qclk_r3_dly   $qr_n0   qclk_net_r3_dly   4120.0  890.0]
set qr_leaf3 [make_clkbuf $block $clkbuf_master  qclk_r3_leaf  $qr_d3   qclk_net_r3_leaf  4135.0  890.0]

# Left branch for quad0 & quad1
set ql_n0    [make_clkbuf $block $clkbuf_master  qclk_l0      $tap_net qclk_net_l0      2600.0 1320.0]
set ql_n1    [make_clkbuf $block $clkbuf_master  qclk_l1      $ql_n0   qclk_net_l1      1700.0 1320.0]
set ql_d0    [make_clkbuf $block $dly50_1_master qclk_l0_dly  $ql_n1   qclk_net_l0_dly  1205.0  520.0]
set ql_leaf0 [make_clkbuf $block $clkbuf_master  qclk_l0_leaf $ql_d0   qclk_net_l0_leaf 1225.0  520.0]
set ql_d1    [make_clkbuf $block $dly50_2_master qclk_l1_dly  $ql_n1   qclk_net_l1_dly  1205.0  890.0]
set ql_leaf1 [make_clkbuf $block $clkbuf_master  qclk_l1_leaf $ql_d1   qclk_net_l1_leaf 1225.0  890.0]

foreach {mname target_net} [list \
  data_mem_quad0.storage $ql_leaf0 \
  data_mem_quad1.storage $ql_leaf1 \
  data_mem_quad2.storage $qr_leaf2 \
  data_mem_quad3.storage $qr_leaf3 \
] {
  set minst [$block findInst $mname]
  set it [$minst findITerm clk0]
  $it disconnect
  $it connect $target_net
  puts "Rewired $mname/clk0 -> [$target_net getName]"
}

# Recursively clean up now-empty clock buffers (clkbuf_leaf_9_sys_clk and any dangling parents)
set cur_buf [$block findInst clkbuf_leaf_9_sys_clk]
while {$cur_buf ne "NULL"} {
  set out_it [$cur_buf findITerm X]
  set out_net [expr {$out_it ne "NULL" ? [$out_it getNet] : "NULL"}]
  set rem 0
  if {$out_net ne "NULL"} {
    foreach it [$out_net getITerms] { if {[$it isInputSignal]} { incr rem } }
  }
  if {$rem > 0} { break }
  set in_it [$cur_buf findITerm A]
  set in_net [expr {$in_it ne "NULL" ? [$in_it getNet] : "NULL"}]
  set parent_buf "NULL"
  if {$in_net ne "NULL"} {
    foreach it [$in_net getITerms] { if {[$it isOutputSignal]} { set parent_buf [$it getInst] } }
  }
  puts "Cleaning up unused clock buffer [$cur_buf getName]"
  odb::dbInst_destroy $cur_buf
  if {$out_net ne "NULL"} { odb::dbNet_destroy $out_net }
  set cur_buf $parent_buf
}

# Useful skew (+0.50ns) on ROM-bank-only leaf clock buffers to close m2sPipe-bypassed VexRiscv -> bank_*/address[0]
# (ROM banks have +1.73..+2.69ns output setup slack and +2.72ns input hold slack).
set dbu [$block getDbUnitsPerMicron]
foreach leaf_net_name {clknet_leaf_0_sys_clk clknet_leaf_1_sys_clk clknet_leaf_2_sys_clk clknet_leaf_4_sys_clk clknet_leaf_10_sys_clk} {
  set lnet [$block findNet $leaf_net_name]
  if {$lnet eq "NULL"} { continue }
  set drv_inst "NULL"
  foreach it [$lnet getITerms] { if {[$it isOutputSignal]} { set drv_inst [$it getInst] } }
  if {$drv_inst eq "NULL"} { continue }
  set in_it [$drv_inst findITerm A]
  set in_net [$in_it getNet]
  lassign [$drv_inst getLocation] dx dy
  set dly_name "rom_uskew_${leaf_net_name}"
  set dly_net_name "rom_uskew_net_${leaf_net_name}"
  set new_net [make_clkbuf $block $dly50_2_master $dly_name $in_net $dly_net_name [expr {$dx/double($dbu)}] [expr {$dy/double($dbu)}]]
  $in_it disconnect
  $in_it connect $new_net
  puts "Inserted +0.50ns useful skew $dly_name before [$drv_inst getName] driving $leaf_net_name"
}

detailed_placement
check_placement

global_route -congestion_iterations 100 -congestion_report_file $rpt/congestion_qclk.rpt -verbose
estimate_parasitics -global_routing
puts "AFTER_QCLK_BEFORE_REPAIR SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

repair_design -verbose
detailed_placement
global_route -congestion_iterations 100 -congestion_report_file $rpt/congestion_qclk_drv.rpt -verbose
estimate_parasitics -global_routing
puts "AFTER_DRV SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

repair_timing -setup -setup_margin 0.35 -repair_tns 100 -verbose
repair_timing -hold  -hold_margin  0.12 -verbose
detailed_placement
check_placement

global_route -congestion_iterations 100 -congestion_report_file $rpt/congestion_qclk_final.rpt -verbose
repair_antennas -iterations 5
detailed_placement
check_placement
global_route -congestion_iterations 100 -congestion_report_file $rpt/congestion_qclk_ant.rpt -verbose
estimate_parasitics -global_routing

puts "FINAL_V4_QCLK_GRT SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
puts "=== TOP 10 SETUP ==="
report_checks -path_delay max -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== TOP 10 OUTPUT ==="
report_checks -path_delay max -to [all_outputs] -group_path_count 10 -format summary
puts "=== DOT4 SETUP ==="
report_checks -path_delay max -from [get_cells dot4_inst.*] -group_path_count 3 -format summary
report_checks -path_delay max -to   [get_cells dot4_inst.*] -group_path_count 3 -format summary

write_db $res/5_1_grt_qclk.odb
write_sdc -no_timestamp $res/5_1_grt_qclk.sdc
puts "V4_QCLK_ECO_DONE"
