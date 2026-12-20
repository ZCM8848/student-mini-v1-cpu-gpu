# Inc2 Step 4: Lightweight micro-polish (~30-60 cells total) on fresh-GRT 5_4_inc2_ready.odb!
# Preserves 99.99% of the fresh single-pass GRT guides while pushing Setup >= +0.35 ns (TNS = 0.0).
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat [expr {[info exists ::env(SKY130_PLAT_DIR)] ? $::env(SKY130_PLAT_DIR) : "${_orfs_flow}/platforms/sky130hd"}]
set mac  ${_soc_root}/deliverables/gpu-signoff/openram/staged
set res  ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3

set_thread_count 48
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
foreach m {vortex_dp_80x64_w4 vortex_sp_32x256_w1 vortex_sp_64x128_w8 vortex_sp_32x1024_w4} {
  read_liberty $mac/$m/${m}_TT_1p8V_25C.lib
}

read_db $res/5_4_inc2_ready.odb
read_sdc $res/5_4_inc2_ready.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

set block [ord::get_db_block]
set db [ord::get_db]
set dbu [$block getDbUnitsPerMicron]
set m_buf16 [$db findMaster sky130_fd_sc_hd__buf_16]
set m_diode [$db findMaster sky130_fd_sc_hd__diode_2]
set m_dly50 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s50_2]
set m_dly25 [$db findMaster sky130_fd_sc_hd__clkdlybuf4s25_1]

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect [$block findNet VDD] } elseif {$st eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}

proc us_worst {pin kind dir} {
  set p [lindex [find_timing_paths -$dir $pin -path_delay $kind] 0]
  if {$p eq ""} { return 1e9 }
  return [get_property $p slack]
}

proc pick_dly_cell {need allow} {
  set want [expr {min($need, $allow)}]
  if {$want >= 0.48} { return "sky130_fd_sc_hd__clkdlybuf4s50_2" }
  if {$want >= 0.30} { return "sky130_fd_sc_hd__clkdlybuf4s25_1" }
  if {$want >= 0.22} { return "sky130_fd_sc_hd__clkdlybuf4s18_1" }
  if {$want >= 0.16} { return "sky130_fd_sc_hd__clkdlybuf4s15_1" }
  return "sky130_fd_sc_hd__clkbuf_1"
}

estimate_parasitics -global_routing
puts "INC2_S4_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Phase 1: Upsize high-slew drivers + delay macro clk0 (up to 3 cascaded dly50 if port-0 hold allows!)
set bad_nets [dict create]
tee -variable rpt "report_checks -path_delay max -group_path_count 60 -endpoint_path_count 1 -slack_max 0.40 -fields {slew net} -digits 3"
set cur_net ""
foreach line [split $rpt "\n"] {
  if {[regexp {^\s+(\S+)\s+\(net\)\s*$} $line -> nn]} { set cur_net $nn } \
  elseif {$cur_net ne "" && [regexp {^\s+([0-9.]+)\s+[-0-9.]+\s+[-0-9.]+\s+[\^v]\s+} $line -> sl]} {
    if {$sl > 0.50} {
      if {![dict exists $bad_nets $cur_net] || $sl > [dict get $bad_nets $cur_net]} { dict set bad_nets $cur_net $sl }
    }
    set cur_net ""
  }
}

set mrows [lmap p [find_timing_paths -path_delay max -group_path_count 400 -endpoint_path_count 1 -slack_max 0.40] {
  list [get_full_name [get_property $p endpoint]] [get_property $p slack]
}]
set mdict [dict create]
foreach row $mrows {
  lassign $row ep sl
  if {![string match "*u_macro/*" $ep]} continue
  set cut [string last / $ep]
  set mn [string range $ep 0 [expr {$cut - 1}]]
  set pn [string range $ep [expr {$cut + 1}] end]
  if {![string match "*0*" $pn]} continue
  if {![dict exists $mdict $mn] || $sl < [dict get $mdict $mn]} { dict set mdict $mn $sl }
}
set mplan {}
dict for {mn wsl} $mdict {
  regsub -all {\[} $mn {\\[} mn_db; regsub -all {\]} $mn_db {\\]} mn_db
  set minst [$block findInst $mn_db]
  if {$minst eq "NULL"} { set minst [$block findInst $mn] }
  if {$minst eq "NULL"} continue
  set min_h 1e9
  foreach it [$minst getITerms] {
    set ipn [[$it getMTerm] getName]
    if {[string match "*0*" $ipn] && $ipn ne "clk0"} {
      set sp [get_pins -quiet "$mn_db/$ipn"]
      if {$sp eq ""} continue
      set ph [lindex [find_timing_paths -to $sp -path_delay min] 0]
      if {$ph ne ""} { set hsl [get_property $ph slack]; if {$hsl < $min_h} { set min_h $hsl } }
    }
  }
  set need [expr {0.42 - $wsl}]
  set allow [expr {$min_h - 0.55}]
  set nstages [expr {int(ceil(min($need, $allow) / 0.55))}]
  if {$nstages > 4} { set nstages 4 }
  puts [format "INC2_S4_MAC %s wsl=%.3f min_h=%.3f need=%.3f nstages=%d" $mn $wsl $min_h $need $nstages]
  if {$nstages >= 1} { lappend mplan [list $minst $nstages] }
}

global_route -start_incremental -allow_congestion
set up_cnt 0
dict for {nn sl} $bad_nets {
  set net [$block findNet $nn]
  if {$net eq "NULL"} {
    regsub -all {\[} $nn {\\[} nn2; regsub -all {\]} $nn2 {\\]} nn2
    set net [$block findNet $nn2]
  }
  if {$net eq "NULL" || [$net isSpecial] || [$net getSigType] eq "CLOCK"} continue
  set drv ""
  foreach it [$net getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
  if {$drv eq ""} continue
  set dinst [$drv getInst]
  set dmaster [[$dinst getMaster] getName]
  if {[regexp {^(.*)_(\d+)$} $dmaster -> base sz]} {
    foreach cand {16 12 8 6 4 2} {
      if {$cand > $sz} {
        set m [$db findMaster "${base}_${cand}"]
        if {$m ne "NULL"} { $dinst swapMaster $m; incr up_cnt; break }
      }
    }
  }
}
set mk 0
foreach item $mplan {
  lassign $item minst nstages
  set clk0_it [$minst findITerm clk0]
  set cur_c [$clk0_it getNet]
  lassign [$minst getLocation] mx my
  for {set s 1} {$s <= $nstages} {incr s} {
    incr mk
    set b [odb::dbInst_create $block $m_dly50 "i2s4_mclk_b${mk}"]
    set n [odb::dbNet_create $block "i2s4_mclk_n${mk}"]
    $n setSigType CLOCK; connect_pg $block $b
    $b setLocation [expr {$mx - 10000}] [expr {$my + 180000 + $s * 5440}]; $b setPlacementStatus PLACED
    [$b findITerm A] connect $cur_c; [$b findITerm X] connect $n
    set cur_c $n
  }
  $clk0_it disconnect; $clk0_it connect $cur_c
}
puts "INC2_S4_P1 upsized=$up_cnt mac_dly_bufs=$mk"
detailed_placement; check_placement
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing
puts "INC2_S4_AFTER_P1 SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Phase 2: Micro useful skew on remaining flops < +0.38 ns (up to 4 quick passes)
for {set pass 1} {$pass <= 4} {incr pass} {
  if {[sta::worst_slack -max] >= 0.36} break
  set rows [lmap p [find_timing_paths -path_delay max -group_path_count 300 -endpoint_path_count 1 -slack_max 0.38] {
    list [get_property $p endpoint] [get_full_name [get_property $p endpoint]] [get_property $p slack]
  }]
  set plan {}
  foreach row $rows {
    lassign $row ep_pin ep sl
    set cut [string last / $ep]
    if {$cut < 0 || [string range $ep [expr {$cut + 1}] end] ne "D"} continue
    set db_inst [sta::sta_to_db_inst [get_cells -of_objects $ep_pin]]
    if {$db_inst eq "NULL"} continue
    set ck [$db_inst findITerm CLK]
    if {$ck eq "NULL" || [$ck getNet] eq "NULL"} continue
    set name [$db_inst getName]
    set qs 1e9
    foreach it [$db_inst getITerms] {
      if {[$it isOutputSignal]} {
        set o [[$it getMTerm] getName]
        set qs [expr {min($qs, [us_worst [get_pins $name/$o] max from])}]
      }
    }
    set need [expr {0.42 - $sl}]
    set allow [expr {$qs - 0.42}]
    if {$allow < 0.12} continue
    lappend plan [list $db_inst $ck [pick_dly_cell $need $allow]]
  }
  puts "INC2_S4_SKEW_P${pass} rows=[llength $rows] planned=[llength $plan]"
  if {[llength $plan] == 0} break
  global_route -start_incremental -allow_congestion
  set k 0
  foreach item $plan {
    lassign $item db_inst ck dmn
    incr k
    set dm [$db findMaster $dmn]
    set old_c [$ck getNet]
    lassign [$db_inst getLocation] ix iy
    set b [odb::dbInst_create $block $dm "i2s4_sk_p${pass}_b${k}"]
    set n [odb::dbNet_create $block "i2s4_sk_p${pass}_n${k}"]
    $n setSigType CLOCK; connect_pg $block $b
    $b setLocation $ix $iy; $b setPlacementStatus PLACED
    [$b findITerm A] connect $old_c; [$b findITerm X] connect $n
    $ck disconnect; $ck connect $n
  }
  detailed_placement
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "INC2_S4_AFTER_P${pass} SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
}

check_placement; global_connect
write_db $res/5_4_inc2_s4.odb
write_sdc -no_timestamp $res/5_4_inc2_s4.sdc
puts "INC2_S4_DONE"
