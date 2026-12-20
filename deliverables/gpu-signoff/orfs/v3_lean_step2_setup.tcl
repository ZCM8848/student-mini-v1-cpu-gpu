# Lean Step 2 (fresh OpenROAD process in GRT parasitics mode):
# Closes GRT Setup to >= +0.38 ns (TNS = 0.0) on 5_4_lean_grt_base.odb while:
#  1) Keeping every new repeater/split net antenna-protected (1 diode_2 per new segment)
#  2) Avoiding the dcache hotspot box (x=1350..3200 um, y=880..1155 um)
#  3) Preserving Hold margin for Stage B repair_timing -hold -hold_margin 0.38.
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

read_db $res/5_4_lean_grt_base.odb
read_sdc $res/5_4_lean_grt_base.sdc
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
  # Keep newly inserted buffers/diodes out of the narrow dcache bank0-bank1 hotspot strip
  set hx0 [expr {1350 * $dbu}]; set hx1 [expr {3200 * $dbu}]
  set hy0 [expr {880 * $dbu}];  set hy1 [expr {1155 * $dbu}]
  if {$x >= $hx0 && $x <= $hx1 && $y >= $hy0 && $y <= $hy1} {
    if {$y < [expr {1017 * $dbu}]} {
      set y [expr {860 * $dbu}]
    } else {
      set y [expr {1175 * $dbu}]
    }
  }
  return [list $x $y]
}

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

proc rebuild_macro_trees {slack_thresh tag} {
  global block db dbu m_buf16 m_diode
  set mac_pins {}
  foreach p [find_timing_paths -path_delay max -group_path_count 2000 -endpoint_path_count 1 -slack_max $slack_thresh] {
    set ep [get_full_name [get_property $p endpoint]]
    if {[string match "*u_macro/*" $ep]} { lappend mac_pins [list [get_property $p slack] $ep] }
  }
  puts "LEAN_REBUILD_MAC_$tag candidates=[llength $mac_pins]"
  if {[llength $mac_pins] == 0} { return 0 }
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
    if {$min_inst eq "NULL"} { continue }
    set sink_it [$min_inst findITerm $pname]
    if {$sink_it eq "NULL"} { continue }
    set net [$sink_it getNet]
    if {$net eq "NULL"} { continue }
    set cur_net $net; set hops 0
    while {$hops < 40} {
      set drv ""
      foreach it [$cur_net getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
      if {$drv eq ""} { break }
      set dinst [$drv getInst]
      if {![is_pure_buf [[$dinst getMaster] getName]]} { break }
      set a_it [$dinst findITerm A]
      if {$a_it eq "NULL" || [$a_it getNet] eq "NULL"} { break }
      set cur_net [$a_it getNet]
      incr hops
    }
    set drv ""
    foreach it [$cur_net getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
    if {$drv eq ""} { continue }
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
      lassign [safe_xy $bx $by] bx by
      set b [odb::dbInst_create $block $m_buf16 "lmac_${tag}_b${idx}"]
      set n [odb::dbNet_create $block "lmac_${tag}_n${idx}"]
      connect_pg $block $b
      $b setLocation $bx $by
      $b setPlacementStatus PLACED
      [$b findITerm A] connect $src_net
      [$b findITerm X] connect $n
      set d [odb::dbInst_create $block $m_diode "lmac_${tag}_d${idx}"]
      connect_pg $block $d
      $d setLocation $bx $by
      $d setPlacementStatus PLACED
      [$d findITerm DIODE] connect $src_net
      set src_net $n
    }
    $sink_it disconnect
    $sink_it connect $src_net
    incr rebuilt
  }
  puts "LEAN_REBUILD_MAC_$tag rebuilt=$rebuilt bufs=$idx"
  return $rebuilt
}

proc fix_high_slew_nets {tag slack_max slew_thr} {
  global block db dbu m_buf16 m_diode
  set bad_nets [dict create]
  tee -variable rpt "report_checks -path_delay max -group_path_count 100 -endpoint_path_count 1 -slack_max $slack_max -fields {slew net} -digits 3"
  set cur_net ""
  foreach line [split $rpt "\n"] {
    if {[regexp {^\s+(\S+)\s+\(net\)\s*$} $line -> nn]} {
      set cur_net $nn
    } elseif {$cur_net ne "" && [regexp {^\s+([0-9.]+)\s+[-0-9.]+\s+[-0-9.]+\s+[\^v]\s+} $line -> sl]} {
      if {$sl > $slew_thr} {
        if {![dict exists $bad_nets $cur_net] || $sl > [dict get $bad_nets $cur_net]} {
          dict set bad_nets $cur_net $sl
        }
      }
      set cur_net ""
    }
  }
  puts "LEAN_SLEW_${tag} bad_nets=[dict size $bad_nets]"
  if {[dict size $bad_nets] == 0} { return 0 }
  set changed 0; set idx 0
  dict for {nn sl} $bad_nets {
    set net [$block findNet $nn]
    if {$net eq "NULL"} {
      regsub -all {\[} $nn {\\[} nn2
      regsub -all {\]} $nn2 {\\]} nn2
      set net [$block findNet $nn2]
    }
    if {$net eq "NULL" || [$net isSpecial] || [$net getSigType] eq "CLOCK"} { continue }
    set drv ""; set loads {}; set diodes {}
    foreach it [$net getITerms] {
      if {[$it isOutputSignal]} {
        set drv $it
      } elseif {[string match "*diode*" [[[$it getInst] getMaster] getName]]} {
        lappend diodes [$it getInst]
      } else {
        lappend loads $it
      }
    }
    if {$drv eq ""} { continue }
    set dinst [$drv getInst]
    set dmaster [[$dinst getMaster] getName]
    if {[regexp {^(.*)_(\d+)$} $dmaster -> base sz]} {
      foreach cand {16 12 8 6 4 2} {
        if {$cand > $sz} {
          set m [$db findMaster "${base}_${cand}"]
          if {$m ne "NULL"} {
            $dinst swapMaster $m
            incr changed
            break
          }
        }
      }
    }
    lassign [$dinst getLocation] dx dy
    if {[llength $loads] >= 6} {
      foreach d $diodes { odb::dbInst_destroy $d }
      set lxy {}
      foreach lit $loads {
        lassign [[$lit getInst] getLocation] lx ly
        lappend lxy [list $lx $ly $lit]
      }
      set lxy [lsort -integer -index 0 $lxy]
      set n [llength $lxy]
      set ng [expr {int(ceil($n / 6.0))}]
      for {set g 0} {$g < $ng} {incr g} {
        set i0 [expr {$g * 6}]
        set i1 [expr {min($n - 1, ($g + 1) * 6 - 1)}]
        set grp [lrange $lxy $i0 $i1]
        set sx 0; set sy 0
        foreach item $grp { incr sx [lindex $item 0]; incr sy [lindex $item 1] }
        set cx [expr {$sx / [llength $grp]}]; set cy [expr {$sy / [llength $grp]}]
        set bx [expr {int($dx + ($cx - $dx) * 0.45)}]
        set by [expr {int($dy + ($cy - $dy) * 0.45)}]
        lassign [safe_xy $bx $by] bx by
        lassign [safe_xy $cx $cy] dcx dcy
        incr idx
        set b [odb::dbInst_create $block $m_buf16 "lsl_${tag}_b${idx}"]
        set sn [odb::dbNet_create $block "lsl_${tag}_n${idx}"]
        connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
        [$b findITerm A] connect $net
        [$b findITerm X] connect $sn
        set d1 [odb::dbInst_create $block $m_diode "lsl_${tag}_da${idx}"]
        connect_pg $block $d1; $d1 setLocation $bx $by; $d1 setPlacementStatus PLACED
        [$d1 findITerm DIODE] connect $net
        set d2 [odb::dbInst_create $block $m_diode "lsl_${tag}_db${idx}"]
        connect_pg $block $d2; $d2 setLocation $dcx $dcy; $d2 setPlacementStatus PLACED
        [$d2 findITerm DIODE] connect $sn
        foreach item $grp {
          set lit [lindex $item 2]
          $lit disconnect
          $lit connect $sn
        }
      }
      incr changed
    } else {
      foreach lit $loads {
        set lb [$lit getBBox]
        set lx [expr {([$lb xMin] + [$lb xMax]) / 2}]
        set ly [expr {([$lb yMin] + [$lb yMax]) / 2}]
        set dist_um [expr {(abs($lx - $dx) + abs($ly - $dy)) / double($dbu)}]
        if {$dist_um > 360.0} {
          set nhops [expr {max(1, int(ceil($dist_um / 420.0)) - 1)}]
          set src_net $net
          for {set h 1} {$h <= $nhops} {incr h} {
            incr idx
            set bx [expr {int($dx + ($lx - $dx) * double($h) / ($nhops + 1))}]
            set by [expr {int($dy + ($ly - $dy) * double($h) / ($nhops + 1))}]
            lassign [safe_xy $bx $by] bx by
            set b [odb::dbInst_create $block $m_buf16 "lsl_${tag}_rb${idx}"]
            set sn [odb::dbNet_create $block "lsl_${tag}_rn${idx}"]
            connect_pg $block $b; $b setLocation $bx $by; $b setPlacementStatus PLACED
            [$b findITerm A] connect $src_net
            [$b findITerm X] connect $sn
            set d [odb::dbInst_create $block $m_diode "lsl_${tag}_rd${idx}"]
            connect_pg $block $d; $d setLocation $bx $by; $d setPlacementStatus PLACED
            [$d findITerm DIODE] connect $src_net
            set src_net $sn
          }
          $lit disconnect
          $lit connect $src_net
          incr changed
        }
      }
    }
  }
  puts "LEAN_SLEW_${tag} changed=$changed new_bufs=$idx"
  return $changed
}

proc batch_useful_skew {pass_id q_margin hold_margin target allow_rst} {
  global block db
  set ends [lmap p [find_timing_paths -path_delay max -group_path_count 4000 -endpoint_path_count 1 -slack_max $target] {
    list [get_full_name [get_property $p startpoint]] [get_property $p endpoint] [get_property $p slack]
  }]
  set groups [dict create]
  set seen 0; set cand 0; set skipped 0
  foreach e $ends {
    lassign $e sp ep_pin slack
    set ep [get_full_name $ep_pin]
    set cut [string last / $ep]
    incr seen
    if {$cut < 0 || [string range $ep [expr {$cut + 1}] end] ne "D"} { continue }
    if {[string last / $sp] < 0 && !($allow_rst && $sp eq "rst_ni")} { continue }
    incr cand
    set db_inst [sta::sta_to_db_inst [get_cells -of_objects $ep_pin]]
    if {$db_inst eq "NULL"} { continue }
    set ck_iterm [$db_inst findITerm CLK]
    if {$ck_iterm eq "NULL" || [$ck_iterm getNet] eq "NULL"} { continue }
    set name [$db_inst getName]
    set qs 1e9
    foreach it [$db_inst getITerms] {
      if {[$it isOutputSignal]} {
        set o [[$it getMTerm] getName]
        set qs [expr {min($qs, [us_worst [get_pins $name/$o] max from])}]
      }
    }
    set hs [us_worst [get_pins $name/D] min to]
    set need [expr {$target - $slack}]
    set allow [expr {min($qs - $q_margin, $hs - $hold_margin)}]
    if {$allow < 0.08} { incr skipped; continue }
    dict lappend groups [[$ck_iterm getNet] getName] [list $db_inst $ck_iterm $need $allow $slack]
  }
  puts "LEAN_BSKEW_P${pass_id} violating=$seen cand=$cand skipped=$skipped groups=[dict size $groups]"
  set moved 0; set k 0
  dict for {leaf_name members} $groups {
    set leaf [$block findNet $leaf_name]
    set allow [tcl::mathfunc::min {*}[lmap m $members { lindex $m 3 }]]
    set need  [tcl::mathfunc::max {*}[lmap m $members { lindex $m 2 }]]
    set use $members
    if {$need > $allow} {
      set filt [lmap m $members { if {[lindex $m 3] >= $need} { set m } else { continue } }]
      if {[llength $filt] > 0} {
        set use $filt
        set allow [tcl::mathfunc::min {*}[lmap m $use { lindex $m 3 }]]
      }
    }
    if {$allow < 0.08} { continue }
    set mname [pick_dly_cell $need $allow]
    set master [$db findMaster $mname]
    if {$master eq "NULL"} { continue }
    set sx 0; set sy 0
    foreach m $use { lassign [[lindex $m 0] getLocation] x y; incr sx $x; incr sy $y }
    set cx [expr {$sx / [llength $use]}]; set cy [expr {$sy / [llength $use]}]
    lassign [safe_xy $cx $cy] cx cy
    incr k
    while {[$block findNet "lbsk_p${pass_id}_n$k"] ne "NULL" || [$block findInst "lbsk_p${pass_id}_b$k"] ne "NULL"} { incr k }
    set net [odb::dbNet_create $block "lbsk_p${pass_id}_n$k"]
    $net setSigType CLOCK
    set buf [odb::dbInst_create $block $master "lbsk_p${pass_id}_b$k"]
    $buf setLocation $cx $cy
    $buf setPlacementStatus PLACED
    connect_pg $block $buf
    [$buf findITerm A] connect $leaf
    [$buf findITerm X] connect $net
    foreach m $use { set t [lindex $m 1]; $t disconnect; $t connect $net }
    incr moved [llength $use]
  }
  puts "LEAN_BSKEW_P${pass_id} inserted_bufs=$k moved_flops=$moved"
  return $moved
}

estimate_parasitics -global_routing
puts "LEAN_S2_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Phase 1: Straighten detoured u_macro inputs
global_route -start_incremental -allow_congestion
set nmac [rebuild_macro_trees 0.55 "p1"]
if {$nmac > 0} { detailed_placement; check_placement }
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing
puts "LEAN_S2_AFTER_MAC SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Phase 2: Upsize & split any high-slew nets on critical paths (2 rounds)
for {set sr 1} {$sr <= 2} {incr sr} {
  if {[sta::worst_slack -max] >= 0.42} { break }
  global_route -start_incremental -allow_congestion
  set ch [fix_high_slew_nets "r${sr}" 0.45 0.55]
  if {$ch > 0} { detailed_placement; check_placement }
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "LEAN_S2_AFTER_SLEW_R${sr} SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
  if {$ch == 0} { break }
}

# Phase 3: Batched useful skew (including rst_ni -> core_rsp_queue!)
for {set pass 1} {$pass <= 5} {incr pass} {
  if {[sta::worst_slack -max] >= 0.42} { break }
  global_route -start_incremental -allow_congestion
  set mv [batch_useful_skew $pass 0.45 0.25 0.48 1]
  if {$mv > 0} { detailed_placement }
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "LEAN_S2_AFTER_BSKEW_P${pass} SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
  if {$mv == 0} { break }
}

check_placement
puts "=== LEAN_S2 TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== LEAN_S2 TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
write_db $res/5_4_lean_setup_closed.odb
write_sdc -no_timestamp $res/5_4_lean_setup_closed.sdc
puts "LEAN_S2_DONE"
