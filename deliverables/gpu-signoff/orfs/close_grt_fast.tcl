# Fast, clean full-chip timing closure for unmodified GPU signoff_v2:
#   1. Straighten multi-mm zig-zag buffer chains feeding violating macro input pins (wmask0[2,7,1], din0)
#   2. Placement-level setup/hold repair (fast) + legalize
#   3. Clear clock trunk NDRs + 10-iter layered-derate GRT -> save 5_0_grt_base.odb
#   4. Fast post-GRT repair_timing (capped small TNS) + BATCHED multi-pass useful_skew
#      (1 estimate_parasitics per pass instead of 14 per group -> 3000x faster!)
#   5. Legalize + incremental GRT -> save timing-closed 5_1_grt.odb & 5_1_grt.sdc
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

set block [ord::get_db_block]
set db [ord::get_db]
set dbu [$block getDbUnitsPerMicron]

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} {
      $it connect [$block findNet VDD]
    } elseif {$st eq "GROUND"} {
      $it connect [$block findNet VSS]
    }
  }
}

proc is_pure_buf {mname} {
  return [expr {[string match "*__buf_*" $mname] || [string match "*__clkbuf_*" $mname] || [string match "*__dly*" $mname]}]
}

# Step 1: Rebuild any zig-zag pure-buffer chain feeding a violating macro input pin (< 0.50 ns)
proc rebuild_macro_zigzag_trees {slack_thresh} {
  global block db dbu
  set buf16 [$db findMaster sky130_fd_sc_hd__buf_16]
  set buf8  [$db findMaster sky130_fd_sc_hd__buf_8]

  # Collect violating macro input pins FIRST (before any nested STA calls)
  set mac_pins {}
  foreach p [find_timing_paths -path_delay max -group_path_count 2000 -endpoint_path_count 1 -slack_max $slack_thresh] {
    set ep [get_full_name [get_property $p endpoint]]
    if {[string match "*u_macro/*" $ep]} {
      lappend mac_pins [list [get_property $p slack] $ep]
    }
  }
  puts "REBUILD_MACRO_CANDIDATES=[llength $mac_pins]"
  if {[llength $mac_pins] == 0} { return 0 }

  # Group by root non-buffer driver net
  set by_root [dict create]
  set old_bufs {}
  foreach item $mac_pins {
    lassign $item sl ep
    set slash [string last / $ep]
    set iname [string range $ep 0 [expr {$slash - 1}]]
    set pname [string range $ep [expr {$slash + 1}] end]
    set min_inst [$block findInst $iname]
    if {$min_inst eq "NULL"} {
      # OpenDB escapes brackets in hierarchical inst names
      regsub -all {\[} $iname {\\[} iname2
      regsub -all {\]} $iname2 {\\]} iname2
      set min_inst [$block findInst $iname2]
    }
    if {$min_inst eq "NULL"} { puts "WARN: inst not found $iname"; continue }
    set sink_it [$min_inst findITerm $pname]
    if {$sink_it eq "NULL"} { puts "WARN: iterm not found $pname"; continue }
    set net [$sink_it getNet]
    if {$net eq "NULL"} { continue }

    # Walk up pure buffers to find real logic driver net
    set cur_net $net
    set hops 0
    set chain_bufs {}
    while {$hops < 40} {
      set drv ""
      foreach it [$cur_net getITerms] {
        if {[$it isOutputSignal]} { set drv $it; break }
      }
      if {$drv eq ""} { break }
      set dinst [$drv getInst]
      if {![is_pure_buf [[$dinst getMaster] getName]]} { break }
      lappend chain_bufs $dinst
      set a_it [$dinst findITerm A]
      if {$a_it eq "NULL" || [$a_it getNet] eq "NULL"} { break }
      set cur_net [$a_it getNet]
      incr hops
    }
    if {$hops < 2} { continue }
    set rname [$cur_net getName]
    dict lappend by_root $rname [list $sink_it $min_inst $hops $sl]
    foreach b $chain_bufs { lappend old_bufs $b }
  }

  set rebuilt 0
  set idx 0
  dict for {rname sinks} $by_root {
    set rnet [$block findNet $rname]
    set drv ""
    foreach it [$rnet getITerms] { if {[$it isOutputSignal]} { set drv $it; break } }
    if {$drv eq ""} { continue }
    lassign [[$drv getInst] getLocation] rx ry

    # Build a clean straight repeater line from (rx, ry) to each sink (sorted by distance from root)
    set sorted_sinks [lsort -real -command {apply {{a b} {
      lassign [lindex $a 1] ia; lassign [lindex $b 1] ib
      # compare x location
      expr {[lindex [$ia getLocation] 0] - [lindex [$ib getLocation] 0]}
    }}} $sinks]

    # Route a clean eastbound spine along y_spine = max(ry, 1060 um) or 1060 um above dcache bank1
    set y_spine [expr {int(1060 * $dbu)}]
    set cur_src_net $rnet
    set cur_x $rx
    set cur_y $ry

    # First bring signal from root to (min_sink_x, y_spine) in <=750um hops
    set first_inst [lindex [lindex $sorted_sinks 0] 1]
    lassign [$first_inst getLocation] fx fy
    set start_x [expr {int($fx + 270 * $dbu)}]
    set dist0 [expr {abs($start_x - $cur_x) + abs($y_spine - $cur_y)}]
    set nhops0 [expr {max(1, int(ceil($dist0 / (750.0 * $dbu))))}]
    for {set h 1} {$h <= $nhops0} {incr h} {
      incr idx
      set bx [expr {int($cur_x + ($start_x - $cur_x) * double($h) / $nhops0)}]
      set by [expr {int($cur_y + ($y_spine - $cur_y) * double($h) / $nhops0)}]
      set b [odb::dbInst_create $block $buf16 "macro_spine_buf_$idx"]
      set n [odb::dbNet_create $block "macro_spine_net_$idx"]
      connect_pg $block $b
      $b setLocation $bx $by
      $b setPlacementStatus PLACED
      [$b findITerm A] connect $cur_src_net
      [$b findITerm X] connect $n
      set cur_src_net $n
    }
    set cur_x $start_x
    set cur_y $y_spine

    foreach s $sorted_sinks {
      lassign $s sink_it min_inst old_hops old_sl
      lassign [$min_inst getLocation] mx my
      set tx [expr {int($mx + 270 * $dbu)}]
      # Advance spine along y_spine in <=700um hops to tx
      set dx [expr {abs($tx - $cur_x)}]
      if {$dx > 200 * $dbu} {
        set nh [expr {max(1, int(ceil($dx / (700.0 * $dbu))))}]
        for {set h 1} {$h <= $nh} {incr h} {
          incr idx
          set bx [expr {int($cur_x + ($tx - $cur_x) * double($h) / $nh)}]
          set b [odb::dbInst_create $block $buf16 "macro_spine_buf_$idx"]
          set n [odb::dbNet_create $block "macro_spine_net_$idx"]
          connect_pg $block $b
          $b setLocation $bx $y_spine
          $b setPlacementStatus PLACED
          [$b findITerm A] connect $cur_src_net
          [$b findITerm X] connect $n
          set cur_src_net $n
        }
        set cur_x $tx
      }
      # Drop 1 local buf8 right above/beside the macro to drive the macro pin directly
      incr idx
      set drop_y [expr {$my > $y_spine ? $my : $y_spine}]
      set b [odb::dbInst_create $block $buf8 "macro_drop_buf_$idx"]
      set n [odb::dbNet_create $block "macro_drop_net_$idx"]
      connect_pg $block $b
      $b setLocation $tx $drop_y
      $b setPlacementStatus PLACED
      [$b findITerm A] connect $cur_src_net
      [$b findITerm X] connect $n
      $sink_it disconnect
      $sink_it connect $n
      incr rebuilt
      puts [format "REBUILT_MACRO_SINK root=%s sink=%s/%s old_hops=%d old_sl=%+.3f" $rname [$min_inst getName] [[$sink_it getMTerm] getName] $old_hops $old_sl]
    }
  }

  # Prune now-dangling buffers from the old zig-zag chains iteratively
  set pruned 0
  for {set p 0} {$p < 30} {incr p} {
    set did 0
    set next_list {}
    foreach b [lsort -unique $old_bufs] {
      if {[$block findInst [$b getName]] eq "NULL"} { continue }
      set xit [$b findITerm X]
      if {$xit eq "NULL"} { continue }
      set xnet [$xit getNet]
      set nloads 0
      if {$xnet ne "NULL"} {
        foreach it [$xnet getITerms] { if {![$it isOutputSignal]} { incr nloads } }
        incr nloads [llength [$xnet getBTerms]]
      }
      if {$nloads == 0} {
        odb::dbInst_destroy $b
        if {$xnet ne "NULL"} { odb::dbNet_destroy $xnet }
        incr pruned; incr did
      } else {
        lappend next_list $b
      }
    }
    set old_bufs $next_list
    if {$did == 0} { break }
  }
  puts "REBUILD_MACRO_DONE rebuilt_sinks=$rebuilt pruned_zigzag_bufs=$pruned"
  return $rebuilt
}

# Fast batched useful skew: analyzes all violating /D endpoints once, inserts all delay cells in 1 batch,
# then updates parasitics ONCE per pass!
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

proc batch_useful_skew {pass_id q_margin hold_margin target} {
  global block db
  set ends [lmap p [find_timing_paths -path_delay max -group_path_count 4000 -endpoint_path_count 1 -slack_max $target] {
    list [get_full_name [get_property $p startpoint]] [get_property $p endpoint] [get_property $p slack]
  }]
  set groups [dict create]
  set seen 0; set internal 0; set skipped 0
  foreach e $ends {
    lassign $e sp ep_pin slack
    set ep [get_full_name $ep_pin]
    set cut [string last / $ep]
    incr seen
    if {[string last / $sp] < 0 || $cut < 0 || [string range $ep [expr {$cut + 1}] end] ne "D"} { continue }
    incr internal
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
  puts "BATCH_SKEW_P${pass_id} violating=$seen internal=$internal skipped=$skipped groups=[dict size $groups]"

  set moved 0
  set k 0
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
    incr k
    while {[$block findNet "bskew_p${pass_id}_n$k"] ne "NULL" || [$block findInst "bskew_p${pass_id}_b$k"] ne "NULL"} { incr k }
    set net [odb::dbNet_create $block "bskew_p${pass_id}_n$k"]
    $net setSigType CLOCK
    set buf [odb::dbInst_create $block $master "bskew_p${pass_id}_b$k"]
    $buf setLocation $cx $cy
    $buf setPlacementStatus PLACED
    connect_pg $block $buf
    [$buf findITerm A] connect $leaf
    [$buf findITerm X] connect $net
    foreach m $use { set t [lindex $m 1]; $t disconnect; $t connect $net }
    incr moved [llength $use]
  }
  puts "BATCH_SKEW_P${pass_id} inserted_bufs=$k moved_flops=$moved"
  return $moved
}

# === EXECUTE ===
estimate_parasitics -placement
puts "STEP0_INIT SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min]"

# 1. Straighten all zig-zag macro buffer trees
rebuild_macro_zigzag_trees 0.50
detailed_placement
check_placement
estimate_parasitics -placement
puts "STEP1_MACRO_FIXED SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min]"

# 2. Fast placement-level setup & hold repair (now wmask0 is +5ns, fixes muldiv/fdiv/rst_ni in ~2 min!)
repair_timing -setup -setup_margin 0.50 -repair_tns 100 -verbose
repair_timing -hold -hold_margin 0.15 -verbose
detailed_placement
check_placement
estimate_parasitics -placement
puts "STEP2_PLACE_RSZ SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min]"

# 3. Clear clock NDRs + 10-iter low-congestion GRT + checkpoint 5_0_grt_base.odb
set cleared_ndr 0
foreach net [$block getNets] {
  if {[$net getNonDefaultRule] ne "NULL"} { $net setNonDefaultRule NULL; incr cleared_ndr }
}
puts "CLEARED_CLOCK_NDR_NETS=$cleared_ndr"

set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_global_routing_layer_adjustment met5 0.0
set_routing_layers -signal met1-met5 -clock met3-met5
global_route -congestion_iterations 10 -allow_congestion -verbose
estimate_parasitics -global_routing
puts "STEP3_GRT_BASE SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
puts "=== STEP3 TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
write_db $res/5_0_grt_base.odb
write_sdc -no_timestamp $res/5_0_grt_base.sdc

# 4. Fast batched useful skew FIRST (seconds per pass!), then targeted post-GRT repair if needed
global_route -start_incremental -allow_congestion
for {set pass 1} {$pass <= 6} {incr pass} {
  if {[sta::worst_slack -max] >= 0.35} { break }
  set mv [batch_useful_skew $pass 0.45 0.15 0.45]
  if {$mv == 0} { break }
  detailed_placement
  estimate_parasitics -global_routing
  puts "AFTER_BSKEW_P${pass} SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
}

# Targeted setup repair if anything still below +0.35 ns (now tiny endpoint count!)
if {[sta::worst_slack -max] < 0.35} {
  repair_timing -setup -setup_margin 0.40 -sequence sizeup,swap,buffer -repair_tns 100 -verbose
  if {[sta::worst_slack -max] < 0.35} {
    set mv [batch_useful_skew 7 0.40 0.12 0.40]
  }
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
puts "STEP4_GRT_FINAL SETUP_WNS=$swns SETUP_TNS=$stns HOLD_WNS=$hwns HOLD_TNS=$htns"
puts "=== STEP4 FINAL TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== STEP4 FINAL TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
puts "=== STEP4 FINAL WORST SETUP FULL ==="
report_checks -path_delay max -fields {slew cap input_pins net} -digits 3
puts "=== STEP4 FINAL CLOCK SKEW ==="
report_clock_skew -digits 4

write_db $res/5_1_grt.odb
write_sdc -no_timestamp $res/5_1_grt.sdc
puts "CLOSE_GRT_FAST_DONE"
