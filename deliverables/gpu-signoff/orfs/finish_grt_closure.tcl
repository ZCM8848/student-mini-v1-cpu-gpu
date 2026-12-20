# Final fast timing closure starting from saved 5_0_grt_base.odb -> 5_1_grt.odb & 5_1_grt.sdc.
# Uses clean open/close incremental GRT brackets to avoid EST-0104.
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

read_db $res/5_0_grt_base.odb
read_sdc $res/5_0_grt_base.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_global_routing_layer_adjustment met5 0.0
set_routing_layers -signal met1-met5 -clock met3-met5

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

# Straighten any remaining long/unbuffered macro input paths (< slack_thresh)
proc rebuild_macro_trees {slack_thresh tag} {
  global block db dbu
  set buf16 [$db findMaster sky130_fd_sc_hd__buf_16]
  set buf8  [$db findMaster sky130_fd_sc_hd__buf_8]

  set mac_pins {}
  foreach p [find_timing_paths -path_delay max -group_path_count 2000 -endpoint_path_count 1 -slack_max $slack_thresh] {
    set ep [get_full_name [get_property $p endpoint]]
    if {[string match "*u_macro/*" $ep]} {
      lappend mac_pins [list [get_property $p slack] $ep]
    }
  }
  puts "REBUILD_MACRO_$tag candidates=[llength $mac_pins]"
  if {[llength $mac_pins] == 0} { return 0 }

  set rebuilt 0
  set idx 0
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

    # Walk up pure buffers to real logic driver
    set cur_net $net
    set hops 0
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
    lassign [$min_inst getLocation] mx my
    set tx [expr {int($mx + 270 * $dbu)}]
    set ty [expr {int($my + 410 * $dbu)}]
    set dist [expr {abs($tx - $rx) + abs($ty - $ry)}]
    set nhops [expr {max(1, int(ceil($dist / (600.0 * $dbu))))}]

    set src_net $cur_net
    for {set h 1} {$h <= $nhops} {incr h} {
      incr idx
      set bx [expr {int($rx + ($tx - $rx) * double($h) / ($nhops + 1))}]
      set by [expr {int($ry + ($ty - $ry) * double($h) / ($nhops + 1))}]
      # Keep repeaters out of dense macro interior y=[100..1025] if crossing horizontally
      if {$by < int(1050 * $dbu) && $h < $nhops} { set by [expr {int(1060 * $dbu)}] }
      set b [odb::dbInst_create $block $buf16 "macfix_${tag}_b${idx}"]
      set n [odb::dbNet_create $block "macfix_${tag}_n${idx}"]
      connect_pg $block $b
      $b setLocation $bx $by
      $b setPlacementStatus PLACED
      [$b findITerm A] connect $src_net
      [$b findITerm X] connect $n
      set src_net $n
    }
    $sink_it disconnect
    $sink_it connect $src_net
    incr rebuilt
    puts [format "REBUILT_MAC_%s sink=%s/%s old_sl=%+.3f hops=%d->%d" $tag [$min_inst getName] $pname $sl $hops $nhops]
  }
  return $rebuilt
}

# Batched useful skew (allow_rst=1 also handles rst_ni->reg/D endpoints safely within hold/q margin)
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
  puts "BATCH_SKEW_P${pass_id} violating=$seen cand=$cand skipped=$skipped groups=[dict size $groups]"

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
    while {[$block findNet "bskew2_p${pass_id}_n$k"] ne "NULL" || [$block findInst "bskew2_p${pass_id}_b$k"] ne "NULL"} { incr k }
    set net [odb::dbNet_create $block "bskew2_p${pass_id}_n$k"]
    $net setSigType CLOCK
    set buf [odb::dbInst_create $block $master "bskew2_p${pass_id}_b$k"]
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
estimate_parasitics -global_routing
puts "START_5_0 SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Step A: Fix the 5 remaining unbuffered/detoured macro input pins (including din0[19] at -2.883ns!)
global_route -start_incremental -allow_congestion
set nmac [rebuild_macro_trees 0.50 "grt1"]
if {$nmac > 0} {
  detailed_placement
  check_placement
}
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing
puts "AFTER_MACFIX SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

# Step B: 6 fast passes of batched useful skew (internal + rst_ni flops with clean hold/q margin!)
for {set pass 1} {$pass <= 6} {incr pass} {
  if {[sta::worst_slack -max] >= 0.38} { break }
  global_route -start_incremental -allow_congestion
  set mv [batch_useful_skew $pass 0.45 0.15 0.45 1]
  if {$mv > 0} { detailed_placement }
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "AFTER_BSKEW_P${pass} SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
  if {$mv == 0} { break }
}

# Save clean skewed DB BEFORE repair_timing (fresh OpenROAD process avoids EST-0104 after direct odb edits!)
check_placement
puts "=== PRE-RSZ TOP 15 SETUP (ONLY ~8 VIOLATING) ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== PRE-RSZ WORST SETUP FULL ==="
report_checks -path_delay max -fields {slew cap input_pins net} -digits 3
write_db $res/5_0b_skewed.odb
write_sdc -no_timestamp $res/5_0b_skewed.sdc
puts "STEP1_SKEW_SAVED_DONE"
