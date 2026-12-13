# Signoff v5 1R1W Stage 2: Early clock-tap ECO for data_mem_quad0..3/clk1
set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. .. .. .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat      $orfs_flow/platforms/sky130hd
set p3_dir    $repo_root/deliverables/p3-optimize
set mac       $p3_dir/synth/macros
set sram_dir  $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4
set build_dir [file normalize [file dirname [info script]]]
set rccal_tcl $repo_root/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl

set_thread_count 64

read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_lef $sram_dir/vortex_sp_32x1024_w4.lef
for {set i 0} {$i < 25} {incr i} {
  read_lef $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i].lef
}

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $sram_dir/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

read_db $build_dir/5_1_grt_v5.odb
read_sdc $build_dir/5_1_grt_v5.sdc
set_propagated_clock [all_clocks]
source $plat/setRC.tcl
source $rccal_tcl

set db [ord::get_db]
set block [ord::get_db_block]
set dbu [$block getDbUnitsPerMicron]
set clkbuf_master [$db findMaster sky130_fd_sc_hd__clkbuf_16]
if {$clkbuf_master eq "NULL"} { error "sky130_fd_sc_hd__clkbuf_16 not found" }

proc connect_pg {block inst} {
  set vdd [$block findNet VDD]
  set vss [$block findNet VSS]
  foreach mt {VPWR VPB} {
    set it [$inst findITerm $mt]
    if {$it ne "NULL" && $vdd ne "NULL"} { $it connect $vdd }
  }
  foreach mt {VGND VNB} {
    set it [$inst findITerm $mt]
    if {$it ne "NULL" && $vss ne "NULL"} { $it connect $vss }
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

# Tap from wire28576/X (net28556, fall=5.639ns)
set tap_inst [$block findInst wire28576]
if {$tap_inst eq "NULL"} { error "wire28576 not found" }
set tap_net [[$tap_inst findITerm X] getNet]
puts "Tapping data_mem_quad0..3/clk1 from [$tap_inst getName]/X -> [$tap_net getName]"

# Right branch: quad2 & quad3
set qr_n0    [make_clkbuf $block $clkbuf_master qclk1_r0 $tap_net qclk1_net_r0 3750.0 1450.0]
set qr_leaf2 [make_clkbuf $block $clkbuf_master qclk1_r2 $qr_n0   qclk1_net_r2 3750.0 1220.0]
set qr_leaf3 [make_clkbuf $block $clkbuf_master qclk1_r3 $qr_n0   qclk1_net_r3 4380.0 1220.0]

# Left branch: quad0 & quad1
set ql_n0    [make_clkbuf $block $clkbuf_master qclk1_l0      $tap_net qclk1_net_l0      2700.0 1450.0]
set ql_leaf1 [make_clkbuf $block $clkbuf_master qclk1_l1      $ql_n0   qclk1_net_l1      2750.0 1220.0]
set ql_n0b   [make_clkbuf $block $clkbuf_master qclk1_l0b     $ql_n0   qclk1_net_l0b     2200.0 1320.0]
set ql_leaf0 [make_clkbuf $block $clkbuf_master qclk1_l0_leaf $ql_n0b  qclk1_net_l0_leaf 1920.0 1220.0]

foreach {qnum target_net} [list 0 $ql_leaf0 1 $ql_leaf1 2 $qr_leaf2 3 $qr_leaf3] {
  set qname "data_mem_quad${qnum}"
  set minst [$block findInst $qname]
  if {$minst eq "NULL"} { error "$qname not found" }
  set it [$minst findITerm clk1]
  $it disconnect
  $it connect $target_net
  puts "Rewired $qname/clk1 -> [$target_net getName]"
}

# Cleanup any unused leaf/parent clock buffers
foreach leaf_name {clkbuf_leaf_13_sys_clk clkbuf_leaf_12_sys_clk clkbuf_leaf_11_sys_clk} {
  set cur_buf [$block findInst $leaf_name]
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
}

detailed_placement
check_placement

set_global_routing_layer_adjustment met1-met5 0.2
set_routing_layers -signal met1-met5 -clock met3-met5
global_route -congestion_iterations 100 -allow_congestion -verbose
estimate_parasitics -global_routing

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "V5_STAGE2_PRE_REPAIR_STA SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"

if {$swns < 0.05 || $hwns < 0.05} {
  if {$swns < 0.05} {
    repair_timing -setup -setup_margin 0.08 -skip_last_gasp -skip_buffer_removal -skip_gate_cloning -verbose
  }
  if {$hwns < 0.05} {
    repair_timing -hold -hold_margin 0.08 -verbose
  }
  detailed_placement
  global_route -congestion_iterations 100 -allow_congestion -verbose
  estimate_parasitics -global_routing
}

set swns [sta::worst_slack -max]
set stns [sta::total_negative_slack -max]
set hwns [sta::worst_slack -min]
set htns [sta::total_negative_slack -min]
puts "V5_STAGE2_STA SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== STAGE2 TOP 10 SETUP ==="
report_checks -path_delay max -group_path_count 10 -endpoint_path_count 1 -format summary -digits 3
puts "=== STAGE2 TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary -digits 3

write_db $build_dir/5_1_grt_v5_closed.odb
write_sdc -no_timestamp $build_dir/5_1_grt_v5_closed.sdc
puts "V5_STAGE2_COMPLETE"
