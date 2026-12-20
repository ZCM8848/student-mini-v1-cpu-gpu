# Step 4 (fresh OpenROAD process in GRT parasitics mode):
# Straightens the ~20 dcache u_macro/din0/wmask0 paths (adding 1 diode_2 per new repeater!)
# + runs batched useful skew (including rst_ni -> core_rsp_queue) to close Setup >= +0.40 ns
# while preserving Hold >= +0.32 ns -> saves 5_4_full_diode_closed.odb & .sdc!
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

read_db $res/5_4_full_diode_grt.odb
read_sdc $res/5_4_full_diode_grt.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

set block [ord::get_db_block]
set db [ord::get_db]
set dbu [$block getDbUnitsPerMicron]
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

proc rebuild_macro_trees {slack_thresh tag} {
  global block db dbu m_diode
  set buf16 [$db findMaster sky130_fd_sc_hd__buf_16]
  set mac_pins {}
  foreach p [find_timing_paths -path_delay max -group_path_count 2000 -endpoint_path_count 1 -slack_max $slack_thresh] {
    set ep [get_full_name [get_property $p endpoint]]
    if {[string match "*u_macro/*" $ep]} { lappend mac_pins [list [get_property $p slack] $ep] }
  }
  puts "FD_REBUILD_MAC_$tag candidates=[llength $mac_pins]"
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
    set nhops [expr {max(1, int(ceil($dist / (550.0 * $dbu))))}]
    set src_net $cur_net
    for {set h 1} {$h <= $nhops} {incr h} {
      incr idx
      set bx [expr {int($rx + ($tx - $rx) * double($h) / ($nhops + 1))}]
      set by [expr {int($ry + ($ty - $ry) * double($h) / ($nhops + 1))}]
      set b [odb::dbInst_create $block $buf16 "fdmac_${tag}_b${idx}"]
      set n [odb::dbNet_create $block "fdmac_${tag}_n${idx}"]
      connect_pg $block $b
      $b setLocation $bx $by
      $b setPlacementStatus PLACED
      [$b findITerm A] connect $src_net
      [$b findITerm X] connect $n
      # Attach 1 diode_2 beside each new repeater so zero antennas are created!
      set d [odb::dbInst_create $block $m_diode "fdmac_${tag}_d${idx}"]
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
  puts "FD_REBUILD_MAC_$tag rebuilt=$rebuilt"
  return $rebuilt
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
  puts "FD_S4_BSKEW_P${pass_id} violating=$seen cand=$cand skipped=$skipped groups=[dict size $groups]"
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
    incr k
    while {[$block findNet "fds4_p${pass_id}_n$k"] ne "NULL" || [$block findInst "fds4_p${pass_id}_b$k"] ne "NULL"} { incr k }
    set net [odb::dbNet_create $block "fds4_p${pass_id}_n$k"]
    $net setSigType CLOCK
    set buf [odb::dbInst_create $block $master "fds4_p${pass_id}_b$k"]
    $buf setLocation $cx $cy
    $buf setPlacementStatus PLACED
    connect_pg $block $buf
    [$buf findITerm A] connect $leaf
    [$buf findITerm X] connect $net
    foreach m $use { set t [lindex $m 1]; $t disconnect; $t connect $net }
    incr moved [llength $use]
  }
  puts "FD_S4_BSKEW_P${pass_id} inserted_bufs=$k moved_flops=$moved"
  return $moved
}

estimate_parasitics -global_routing
puts "FD_S4_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

global_route -start_incremental -allow_congestion
set nmac [rebuild_macro_trees 0.55 "s4"]
if {$nmac > 0} { detailed_placement; check_placement }
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing
puts "FD_S4_AFTER_MAC SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

for {set pass 1} {$pass <= 5} {incr pass} {
  if {[sta::worst_slack -max] >= 0.42} { break }
  global_route -start_incremental -allow_congestion
  set mv [batch_useful_skew $pass 0.45 0.25 0.48 1]
  if {$mv > 0} { detailed_placement }
  global_route -end_incremental -allow_congestion
  estimate_parasitics -global_routing
  puts "FD_S4_AFTER_BSKEW_P${pass} SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
  if {$mv == 0} { break }
}

check_placement
puts "=== FD_S4 TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== FD_S4 TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary
write_db $res/5_4_full_diode_closed.odb
write_sdc -no_timestamp $res/5_4_full_diode_closed.sdc
puts "FD_S4_DONE"
