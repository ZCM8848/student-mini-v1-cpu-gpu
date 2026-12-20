# Inc2 Step 2 (fresh OpenROAD process in GRT parasitics mode):
# Closes GRT Setup to >= +0.40 ns (SETUP_TNS = 0.0) on smooth 33k-diode 5_4_inc2_grt1.odb.
# Always materializes plain Tcl data from PathEnd objects before mutating netlist!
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

read_db $res/5_4_inc2_grt1.odb
read_sdc $res/5_4_inc2_grt1.sdc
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

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect [$block findNet VDD] } elseif {$st eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}

proc is_pure_buf {mname} {
  return [expr {[string match "*__buf_*" $mname] || [string match "*__clkbuf_*" $mname] || [string match "*__dly*" $mname]}]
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
puts "INC2_S2_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Phase 1: Straighten detoured u_macro inputs (with 1 diode_2 per new repeater)
set mac_pins {}
foreach p [find_timing_paths -path_delay max -group_path_count 2000 -endpoint_path_count 1 -slack_max 0.55] {
  set ep [get_full_name [get_property $p endpoint]]
  if {[string match "*u_macro/*" $ep]} { lappend mac_pins [list [get_property $p slack] $ep] }
}
puts "INC2_S2_MAC candidates=[llength $mac_pins]"
if {[llength $mac_pins] > 0} {
  global_route -start_incremental -allow_congestion
  set rebuilt 0; set idx 0
  foreach item $mac_pins {
    lassign $item sl ep
    set slash [string last / $ep]
    set iname [string range $ep 0 [expr {$slash - 1}]]
    set pname [string range $ep [expr {$slash + 1}] end]
    set min_inst [$block findInst $iname]
    if {$min_inst eq "NULL"} {
      regsub -all {\[} $iname {\\[} iname2
      regsub -all {\]} $iname2 {\\]} iname2
      set min_inst [$block findInst $iname2]
    }
    if {$min_inst eq "NULL"} continue
    set sink_it [$min_inst findITerm $pname]
    if {$sink_it eq "NULL"} continue
    set net [$sink_it getNet]
    if {$net eq "NULL"} continue
    set cur_net $net; set hops 0
    while {$hops < 40} {
      set drv ""
      foreach it [$cur_net getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
      if {$drv eq ""} break
      set dinst [$drv getInst]
      if {![is_pure_buf [[$dinst getMaster] getName]]} break
      set a_it [$dinst findITerm A]
      if {$a_it eq "NULL" || [$a_it getNet] eq "NULL"} break
      set cur_net [$a_it getNet]
      incr hops
    }
    set drv ""
    foreach it [$cur_net getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
    if {$drv eq ""} continue
    lassign [[$drv getInst] getLocation] rx ry
    set bbox [$sink_it getBBox]
    set tx [expr {([$bbox xMin] + [$bbox xMax]) / 2}]
    set ty [expr {([$bbox yMin] + [$bbox yMax]) / 2}]
    set dist [expr {abs($tx - $rx) + abs($ty - $ry)}]
    set nhops [expr {max(1, int(ceil($dist / (520.0 * $dbu))))}]
    set src_net $cur_net
    for {set h 1} {$h <= $nhops} {incr h} {
      incr idx
      set bx [expr {int($rx + ($tx - $rx) * double($h) / ($nhops + 1))}]
      set by [expr {int($ry + ($ty - $ry) * double($h) / ($nhops + 1))}]
      set b [odb::dbInst_create $block $m_buf16 "i2mac_b${idx}"]
      set n [odb::dbNet_create $block "i2mac_n${idx}"]
      connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
      [$b findITerm A] connect $src_net
      [$b findITerm X] connect $n
      set d [odb::dbInst_create $block $m_diode "i2mac_d${idx}"]
      connect_pg $block $d; $d setLocation $bx $by; $d setPlacementStatus PLACED
      [$d findITerm DIODE] connect $src_net
      set src_net $n
    }
    $sink_it disconnect
    $sink_it connect $src_net
    incr rebuilt
  }
  puts "INC2_S2_MAC rebuilt=$rebuilt bufs=$idx"
  detailed_placement; check_placement
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "INC2_S2_AFTER_MAC SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
}

# Phase 2: Upsize/buffer high-slew nets (> 0.50 ns on paths < +0.45 ns)
set bad_nets [dict create]
tee -variable rpt "report_checks -path_delay max -group_path_count 100 -endpoint_path_count 1 -slack_max 0.45 -fields {slew net} -digits 3"
set cur_net ""
foreach line [split $rpt "\n"] {
  if {[regexp {^\s+(\S+)\s+\(net\)\s*$} $line -> nn]} {
    set cur_net $nn
  } elseif {$cur_net ne "" && [regexp {^\s+([0-9.]+)\s+[-0-9.]+\s+[-0-9.]+\s+[\^v]\s+} $line -> sl]} {
    if {$sl > 0.50} {
      if {![dict exists $bad_nets $cur_net] || $sl > [dict get $bad_nets $cur_net]} {
        dict set bad_nets $cur_net $sl
      }
    }
    set cur_net ""
  }
}
puts "INC2_S2_SLEW bad_nets=[dict size $bad_nets]"
if {[dict size $bad_nets] > 0} {
  global_route -start_incremental -allow_congestion
  set sidx 0; set schg 0
  dict for {nn sl} $bad_nets {
    set net [$block findNet $nn]
    if {$net eq "NULL"} {
      regsub -all {\[} $nn {\\[} nn2
      regsub -all {\]} $nn2 {\\]} nn2
      set net [$block findNet $nn2]
    }
    if {$net eq "NULL" || [$net isSpecial] || [$net getSigType] eq "CLOCK"} continue
    set drv ""; set loads {}
    foreach it [$net getITerms] {
      if {[$it isOutputSignal]} { set drv $it } elseif {![string match "*diode*" [[[$it getInst] getMaster] getName]]} { lappend loads $it }
    }
    if {$drv eq ""} continue
    set dinst [$drv getInst]
    set dmaster [[$dinst getMaster] getName]
    if {[regexp {^(.*)_(\d+)$} $dmaster -> base sz]} {
      foreach cand {16 12 8 6 4 2} {
        if {$cand > $sz} {
          set m [$db findMaster "${base}_${cand}"]
          if {$m ne "NULL"} { $dinst swapMaster $m; incr schg; break }
        }
      }
    }
    lassign [$dinst getLocation] dx dy
    if {[llength $loads] >= 6} {
      set lxy {}
      foreach lit $loads { lassign [[$lit getInst] getLocation] lx ly; lappend lxy [list $lx $ly $lit] }
      set lxy [lsort -integer -index 0 $lxy]
      set n [llength $lxy]; set ng [expr {int(ceil($n / 6.0))}]
      for {set g 0} {$g < $ng} {incr g} {
        set grp [lrange $lxy [expr {$g * 6}] [expr {min($n - 1, ($g + 1) * 6 - 1)}]]
        set sx 0; set sy 0
        foreach item $grp { incr sx [lindex $item 0]; incr sy [lindex $item 1] }
        set cx [expr {$sx / [llength $grp]}]; set cy [expr {$sy / [llength $grp]}]
        set bx [expr {int($dx + ($cx - $dx) * 0.45)}]; set by [expr {int($dy + ($cy - $dy) * 0.45)}]
        incr sidx
        set b [odb::dbInst_create $block $m_buf16 "i2sl_b${sidx}"]
        set sn [odb::dbNet_create $block "i2sl_n${sidx}"]
        connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
        [$b findITerm A] connect $net; [$b findITerm X] connect $sn
        set d [odb::dbInst_create $block $m_diode "i2sl_d${sidx}"]
        connect_pg $block $d; $d setLocation $cx $cy; $d setPlacementStatus PLACED
        [$d findITerm DIODE] connect $sn
        foreach item $grp { set lit [lindex $item 2]; $lit disconnect; $lit connect $sn }
      }
      incr schg
    } else {
      foreach lit $loads {
        set lb [$lit getBBox]
        set lx [expr {([$lb xMin] + [$lb xMax]) / 2}]; set ly [expr {([$lb yMin] + [$lb yMax]) / 2}]
        set dist_um [expr {(abs($lx - $dx) + abs($ly - $dy)) / double($dbu)}]
        if {$dist_um > 360.0} {
          set nhops [expr {max(1, int(ceil($dist_um / 420.0)) - 1)}]
          set src_net $net
          for {set h 1} {$h <= $nhops} {incr h} {
            incr sidx
            set bx [expr {int($dx + ($lx - $dx) * double($h) / ($nhops + 1))}]
            set by [expr {int($dy + ($ly - $dy) * double($h) / ($nhops + 1))}]
            set b [odb::dbInst_create $block $m_buf16 "i2sl_rb${sidx}"]
            set sn [odb::dbNet_create $block "i2sl_rn${sidx}"]
            connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
            [$b findITerm A] connect $src_net; [$b findITerm X] connect $sn
            set d [odb::dbInst_create $block $m_diode "i2sl_rd${sidx}"]
            connect_pg $block $d; $d setLocation $bx $by; $d setPlacementStatus PLACED
            [$d findITerm DIODE] connect $src_net
            set src_net $sn
          }
          $lit disconnect; $lit connect $src_net; incr schg
        }
      }
    }
  }
  puts "INC2_S2_SLEW changed=$schg bufs=$sidx"
  detailed_placement; check_placement
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "INC2_S2_AFTER_SLEW SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
}

# Phase 3: Delay clk0 on any u_macro whose port-0 setup < +0.42 ns AND port-0 hold >= 0.90 ns
set mrows [lmap p [find_timing_paths -path_delay max -group_path_count 200 -endpoint_path_count 1 -slack_max 0.42] {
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
if {[dict size $mdict] > 0} {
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
    set need [expr {0.48 - $wsl}]
    set dmn [pick_dly_cell $need [expr {$min_h - 0.45}]]
    puts [format "INC2_S2_MCLK %s wsl=%.3f min_h=%.3f cell=%s" $mn $wsl $min_h $dmn]
    if {$min_h >= 0.90} { lappend mplan [list $minst $dmn] }
  }
  if {[llength $mplan] > 0} {
    global_route -start_incremental -allow_congestion
    set mk 0
    foreach item $mplan {
      lassign $item minst dmn
      incr mk
      set dm [$db findMaster $dmn]
      set clk0_it [$minst findITerm clk0]
      set old_c [$clk0_it getNet]
      lassign [$minst getLocation] mx my
      set b [odb::dbInst_create $block $dm "i2mclk_b${mk}"]
      set n [odb::dbNet_create $block "i2mclk_n${mk}"]
      $n setSigType CLOCK; connect_pg $block $b
      $b setLocation [expr {$mx - 10000}] [expr {$my + 200000}]; $b setPlacementStatus PLACED
      [$b findITerm A] connect $old_c; [$b findITerm X] connect $n
      $clk0_it disconnect; $clk0_it connect $n
    }
    detailed_placement; check_placement
    global_route -end_incremental -allow_congestion
    estimate_parasitics -global_routing
    puts "INC2_S2_AFTER_MCLK SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
  }
}

# Phase 4: Batched useful skew (up to 6 passes, target +0.48 ns, Q-output guard >= +0.45 ns; hold fixed in Step 3!)
for {set pass 1} {$pass <= 6} {incr pass} {
  if {[sta::worst_slack -max] >= 0.42} break
  set rows [lmap p [find_timing_paths -path_delay max -group_path_count 2000 -endpoint_path_count 1 -slack_max 0.46] {
    list [get_property $p endpoint] [get_full_name [get_property $p endpoint]] [get_property $p slack]
  }]
  set groups [dict create]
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
    set need [expr {0.48 - $sl}]
    set allow [expr {$qs - 0.45}]
    if {$allow < 0.10} continue
    dict lappend groups [[$ck getNet] getName] [list $db_inst $ck $need $allow]
  }
  puts "INC2_S2_SKEW_P${pass} rows=[llength $rows] groups=[dict size $groups]"
  if {[dict size $groups] == 0} break
  global_route -start_incremental -allow_congestion
  set k 0; set mv 0
  dict for {leaf_name members} $groups {
    set leaf [$block findNet $leaf_name]
    set allow [tcl::mathfunc::min {*}[lmap m $members { lindex $m 3 }]]
    set need  [tcl::mathfunc::max {*}[lmap m $members { lindex $m 2 }]]
    set use $members
    if {$need > $allow} {
      set filt [lmap m $members { if {[lindex $m 3] >= $need} { set m } else { continue } }]
      if {[llength $filt] > 0} {
        set use $filt; set allow [tcl::mathfunc::min {*}[lmap m $use { lindex $m 3 }]]
      }
    }
    if {$allow < 0.10} continue
    set dm [$db findMaster [pick_dly_cell $need $allow]]
    set sx 0; set sy 0
    foreach m $use { lassign [[lindex $m 0] getLocation] x y; incr sx $x; incr sy $y }
    set cx [expr {$sx / [llength $use]}]; set cy [expr {$sy / [llength $use]}]
    incr k
    set n [odb::dbNet_create $block "i2sk_p${pass}_n${k}"]; $n setSigType CLOCK
    set b [odb::dbInst_create $block $dm "i2sk_p${pass}_b${k}"]
    connect_pg $block $b; $b setLocation $cx $cy; $b setPlacementStatus PLACED
    [$b findITerm A] connect $leaf; [$b findITerm X] connect $n
    foreach m $use { set t [lindex $m 1]; $t disconnect; $t connect $n; incr mv }
  }
  puts "INC2_S2_SKEW_P${pass} bufs=$k moved=$mv"
  if {$mv > 0} { detailed_placement }
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "INC2_S2_AFTER_P${pass} SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
  if {$mv == 0} break
}

check_placement
global_connect
write_db $res/5_4_inc2_s2.odb
write_sdc -no_timestamp $res/5_4_inc2_s2.sdc
puts "INC2_S2_DONE"
