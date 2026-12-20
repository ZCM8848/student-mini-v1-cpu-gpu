# Lean Step 4: Surgical 2-minute closure of the final ~15 negative/tight setup endpoints on 5_4_lean_locked.odb
# Always extracts plain Tcl strings/floats from PathEnd objects BEFORE mutating netlist or calling nested find_timing_paths!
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

read_db $res/5_4_lean_locked.odb
read_sdc $res/5_4_lean_locked.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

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

proc safe_xy {x y} {
  global dbu
  set hx0 [expr {1350 * $dbu}]; set hx1 [expr {3200 * $dbu}]
  set hy0 [expr {880 * $dbu}];  set hy1 [expr {1155 * $dbu}]
  if {$x >= $hx0 && $x <= $hx1 && $y >= $hy0 && $y <= $hy1} {
    if {$y < [expr {1017 * $dbu}]} { set y [expr {860 * $dbu}] } else { set y [expr {1175 * $dbu}] }
  }
  return [list $x $y]
}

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
puts "LEAN_S4_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Phase 1: Fix any net with slew > 0.42 ns on paths < +0.45 ns (upsize driver + midpoint buf_16 + diode_2)
set bad_nets [dict create]
tee -variable rpt "report_checks -path_delay max -group_path_count 60 -endpoint_path_count 1 -slack_max 0.45 -fields {slew net} -digits 3"
set cur_net ""
foreach line [split $rpt "\n"] {
  if {[regexp {^\s+(\S+)\s+\(net\)\s*$} $line -> nn]} {
    set cur_net $nn
  } elseif {$cur_net ne "" && [regexp {^\s+([0-9.]+)\s+[-0-9.]+\s+[-0-9.]+\s+[\^v]\s+} $line -> sl]} {
    if {$sl > 0.42} {
      if {![dict exists $bad_nets $cur_net] || $sl > [dict get $bad_nets $cur_net]} {
        dict set bad_nets $cur_net $sl
      }
    }
    set cur_net ""
  }
}
puts "LEAN_S4_SLEW_NETS=[dict size $bad_nets]"
if {[dict size $bad_nets] > 0} {
  global_route -start_incremental -allow_congestion
  set ridx 0
  dict for {nn sl} $bad_nets {
    set net [$block findNet $nn]
    if {$net eq "NULL"} {
      regsub -all {\[} $nn {\\[} nn2
      regsub -all {\]} $nn2 {\\]} nn2
      set net [$block findNet $nn2]
    }
    if {$net eq "NULL" || [$net isSpecial] || [$net getSigType] eq "CLOCK"} { continue }
    set drv ""; set loads {}
    foreach it [$net getITerms] {
      if {[$it isOutputSignal]} { set drv $it } elseif {![string match "*diode*" [[[$it getInst] getMaster] getName]]} { lappend loads $it }
    }
    if {$drv eq ""} { continue }
    set dinst [$drv getInst]
    set dmaster [[$dinst getMaster] getName]
    if {[regexp {^(.*)_(\d+)$} $dmaster -> base sz]} {
      foreach cand {16 12 8 6 4 2} {
        if {$cand > $sz} {
          set m [$db findMaster "${base}_${cand}"]
          if {$m ne "NULL"} { $dinst swapMaster $m; break }
        }
      }
    }
    lassign [$dinst getLocation] dx dy
    foreach lit $loads {
      set lb [$lit getBBox]
      set lx [expr {([$lb xMin] + [$lb xMax]) / 2}]
      set ly [expr {([$lb yMin] + [$lb yMax]) / 2}]
      set dist_um [expr {(abs($lx - $dx) + abs($ly - $dy)) / double($dbu)}]
      if {$dist_um > 320.0} {
        set nhops [expr {max(1, int(ceil($dist_um / 380.0)) - 1)}]
        set src_net $net
        for {set h 1} {$h <= $nhops} {incr h} {
          incr ridx
          set bx [expr {int($dx + ($lx - $dx) * double($h) / ($nhops + 1))}]
          set by [expr {int($dy + ($ly - $dy) * double($h) / ($nhops + 1))}]
          lassign [safe_xy $bx $by] bx by
          set b [odb::dbInst_create $block $m_buf16 "ls4_rep_b${ridx}"]
          set sn [odb::dbNet_create $block "ls4_rep_n${ridx}"]
          connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
          [$b findITerm A] connect $src_net
          [$b findITerm X] connect $sn
          set d [odb::dbInst_create $block $m_diode "ls4_rep_d${ridx}"]
          connect_pg $block $d; $d setLocation $bx $by; $d setPlacementStatus PLACED
          [$d findITerm DIODE] connect $src_net
          set src_net $sn
        }
        $lit disconnect
        $lit connect $src_net
      }
    }
  }
  detailed_placement
  check_placement
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "LEAN_S4_AFTER_P1 SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
}

# Phase 2: Delay clk0 on any u_macro whose port-0 setup < +0.42 ns AND port-0 hold > 0.70 ns
set mac_rows [lmap p [find_timing_paths -path_delay max -group_path_count 200 -endpoint_path_count 1 -slack_max 0.42] {
  list [get_full_name [get_property $p endpoint]] [get_property $p slack]
}]
set mac_skewed [dict create]
foreach row $mac_rows {
  lassign $row ep sl
  if {![string match "*u_macro/*" $ep]} { continue }
  set cut [string last / $ep]
  set mn [string range $ep 0 [expr {$cut - 1}]]
  set pn [string range $ep [expr {$cut + 1}] end]
  if {![string match "*0*" $pn]} { continue }
  if {![dict exists $mac_skewed $mn] || $sl < [dict get $mac_skewed $mn]} {
    dict set mac_skewed $mn $sl
  }
}
if {[dict size $mac_skewed] > 0} {
  set mac_plan {}
  dict for {mn worst_sl} $mac_skewed {
    regsub -all {\[} $mn {\\[} mn_db
    regsub -all {\]} $mn_db {\\]} mn_db
    set minst [$block findInst $mn_db]
    if {$minst eq "NULL"} { set minst [$block findInst $mn] }
    if {$minst eq "NULL"} { continue }
    set min_h 1e9
    foreach it [$minst getITerms] {
      set ipn [[$it getMTerm] getName]
      if {[string match "*0*" $ipn] && $ipn ne "clk0"} {
        set sp [get_pins -quiet "$mn_db/$ipn"]
        if {$sp eq ""} { continue }
        set ph [lindex [find_timing_paths -to $sp -path_delay min] 0]
        if {$ph ne ""} {
          set hsl [get_property $ph slack]
          if {$hsl < $min_h} { set min_h $hsl }
        }
      }
    }
    set need [expr {0.48 - $worst_sl}]
    set dm_name [pick_dly_cell $need [expr {$min_h - 0.40}]]
    puts [format "LEAN_S4_MAC_CLK0 %s worst_sl=%.3f min_h=%.3f need=%.3f cell=%s" $mn $worst_sl $min_h $need $dm_name]
    if {$min_h >= 0.70} { lappend mac_plan [list $minst $dm_name] }
  }
  if {[llength $mac_plan] > 0} {
    global_route -start_incremental -allow_congestion
    set msk_idx 0
    foreach item $mac_plan {
      lassign $item minst dm_name
      set dm [$db findMaster $dm_name]
      set clk0_it [$minst findITerm clk0]
      set old_c [$clk0_it getNet]
      lassign [$minst getLocation] mx my
      lassign [safe_xy [expr {$mx - 10000}] [expr {$my + 200000}]] bx by
      incr msk_idx
      set b [odb::dbInst_create $block $dm "ls4_mclk_b${msk_idx}"]
      set n [odb::dbNet_create $block "ls4_mclk_n${msk_idx}"]
      $n setSigType CLOCK
      connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
      [$b findITerm A] connect $old_c
      [$b findITerm X] connect $n
      $clk0_it disconnect
      $clk0_it connect $n
    }
    detailed_placement
    check_placement
    global_route -end_incremental -allow_congestion
    estimate_parasitics -global_routing
    puts "LEAN_S4_AFTER_P2 SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
  }
}

# Phase 3: Surgical useful skew on remaining flops with slack < +0.42 ns
# ALWAYS materialize all path data and Q-output slacks BEFORE mutating netlist!
for {set pass 1} {$pass <= 5} {incr pass} {
  if {[sta::worst_slack -max] >= 0.40} { break }
  set rows [lmap p [find_timing_paths -path_delay max -group_path_count 200 -endpoint_path_count 1 -slack_max 0.42] {
    list [get_property $p endpoint] [get_full_name [get_property $p endpoint]] [get_property $p slack]
  }]
  set plan {}
  foreach row $rows {
    lassign $row ep_pin ep sl
    set cut [string last / $ep]
    if {$cut < 0 || [string range $ep [expr {$cut + 1}] end] ne "D"} { continue }
    set db_inst [sta::sta_to_db_inst [get_cells -of_objects $ep_pin]]
    if {$db_inst eq "NULL"} { continue }
    set ck [$db_inst findITerm CLK]
    if {$ck eq "NULL" || [$ck getNet] eq "NULL"} { continue }
    set name [$db_inst getName]
    set qs 1e9
    foreach it [$db_inst getITerms] {
      if {[$it isOutputSignal]} {
        set o [[$it getMTerm] getName]
        set qs [expr {min($qs, [us_worst [get_pins $name/$o] max from])}]
      }
    }
    set need [expr {0.48 - $sl}]
    set allow [expr {$qs - 0.45}]
    if {$allow < 0.12} { continue }
    lappend plan [list $db_inst $ck [pick_dly_cell $need $allow]]
  }
  puts "LEAN_S4_SKEW_P${pass} planned=[llength $plan] (rows=[llength $rows])"
  if {[llength $plan] == 0} { break }
  global_route -start_incremental -allow_congestion
  set k 0
  foreach item $plan {
    lassign $item db_inst ck dm_name
    set dm [$db findMaster $dm_name]
    set old_c [$ck getNet]
    lassign [$db_inst getLocation] ix iy
    lassign [safe_xy $ix $iy] bx by
    incr k
    set b [odb::dbInst_create $block $dm "ls4_sk_p${pass}_b${k}"]
    set n [odb::dbNet_create $block "ls4_sk_p${pass}_n${k}"]
    $n setSigType CLOCK
    connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
    [$b findITerm A] connect $old_c
    [$b findITerm X] connect $n
    $ck disconnect
    $ck connect $n
  }
  detailed_placement
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "LEAN_S4_AFTER_P${pass} SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
}

check_placement
write_db $res/5_4_lean_s4.odb
write_sdc -no_timestamp $res/5_4_lean_s4.sdc
puts "LEAN_S4_DONE"
