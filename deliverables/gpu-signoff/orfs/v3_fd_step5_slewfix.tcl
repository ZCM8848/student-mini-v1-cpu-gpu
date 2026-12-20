# Surgical 3-minute closure of the final 59 negative endpoints on 5_4_full_diode_closed.odb!
# Root cause: ~5-10 high-fanout nets (like net92898, cap=1.17pF, slew=7.78ns) gained proactive diodes
# and need driver upsize (buf_16) + 2-way/4-way spatial fanout split (with 1 diode_2 per split net!).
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

read_db $res/5_4_full_diode_closed.odb
read_sdc $res/5_4_full_diode_closed.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_dont_use {sky130_fd_sc_hd__probe_p_8 sky130_fd_sc_hd__probec_p_8 sky130_fd_sc_hd__lpflow_bleeder_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_1 sky130_fd_sc_hd__lpflow_clkbufkapwr_16 sky130_fd_sc_hd__lpflow_clkbufkapwr_2 sky130_fd_sc_hd__lpflow_clkbufkapwr_4 sky130_fd_sc_hd__lpflow_clkbufkapwr_8 sky130_fd_sc_hd__lpflow_clkinvkapwr_1 sky130_fd_sc_hd__lpflow_clkinvkapwr_16 sky130_fd_sc_hd__lpflow_clkinvkapwr_2 sky130_fd_sc_hd__lpflow_clkinvkapwr_4 sky130_fd_sc_hd__lpflow_clkinvkapwr_8 sky130_fd_sc_hd__lpflow_decapkapwr_12 sky130_fd_sc_hd__lpflow_decapkapwr_3 sky130_fd_sc_hd__lpflow_decapkapwr_4 sky130_fd_sc_hd__lpflow_decapkapwr_6 sky130_fd_sc_hd__lpflow_decapkapwr_8 sky130_fd_sc_hd__lpflow_inputiso0n_1 sky130_fd_sc_hd__lpflow_inputiso0p_1 sky130_fd_sc_hd__lpflow_inputiso1n_1 sky130_fd_sc_hd__lpflow_inputiso1p_1 sky130_fd_sc_hd__lpflow_inputisolatch_1 sky130_fd_sc_hd__lpflow_isobufsrc_1 sky130_fd_sc_hd__lpflow_isobufsrc_16 sky130_fd_sc_hd__lpflow_isobufsrc_2 sky130_fd_sc_hd__lpflow_isobufsrc_4 sky130_fd_sc_hd__lpflow_isobufsrc_8 sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4 sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4}

set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

estimate_parasitics -global_routing
puts "S5_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

set block [ord::get_db_block]
set db [ord::get_db]
set m_buf16 [$db findMaster sky130_fd_sc_hd__buf_16]
set m_buf12 [$db findMaster sky130_fd_sc_hd__buf_12]
set m_diode [$db findMaster sky130_fd_sc_hd__diode_2]

proc connect_pg {block inst} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect [$block findNet VDD] } elseif {$st eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}

# Find every net on violating paths (slack < 0.45 ns) whose max slew > 0.65 ns or high cap,
# spatially cluster its loads into groups of <= 8 loads driven by buf_16 (+1 diode_2 each)!
global_route -start_incremental -allow_congestion

set bad_nets [dict create]
tee -variable rpt {report_checks -path_delay max -group_path_count 80 -endpoint_path_count 1 -slack_max 0.45 -fields {slew net} -digits 3}
set cur_net ""
foreach line [split $rpt "\n"] {
  if {[regexp {^\s+(\S+)\s+\(net\)\s*$} $line -> nn]} {
    set cur_net $nn
  } elseif {$cur_net ne "" && [regexp {^\s+([0-9.]+)\s+[-0-9.]+\s+[-0-9.]+\s+[\^v]\s+} $line -> sl]} {
    if {$sl > 0.65} {
      if {![dict exists $bad_nets $cur_net] || $sl > [dict get $bad_nets $cur_net]} {
        dict set bad_nets $cur_net $sl
      }
    }
    set cur_net ""
  }
}
puts "S5_HIGH_SLEW_NETS=[dict size $bad_nets]"

set split_cnt 0
set idx 0
dict for {nn sl} $bad_nets {
  set net [$block findNet $nn]
  if {$net eq "NULL"} {
    regsub -all {\[} $nn {\\[} nn2
    regsub -all {\]} $nn2 {\\]} nn2
    set net [$block findNet $nn2]
  }
  if {$net eq "NULL" || [$net isSpecial] || [$net getSigType] eq "CLOCK"} { continue }
  # Collect non-diode loads + diodes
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
  puts [format "  BAD_NET %-50s slew=%.3f loads=%d diodes=%d" $nn $sl [llength $loads] [llength $diodes]]
  if {$drv eq ""} { continue }
  # Upsize driver if it's a pure buffer
  set dinst [$drv getInst]
  set dmaster [[$dinst getMaster] getName]
  if {[string match "*__buf_*" $dmaster] && $dmaster ne "sky130_fd_sc_hd__buf_16"} {
    $dinst swapMaster $m_buf16
  }
  # Remove excess redundant proactive diodes on this overloaded net (keep 1 per split group!)
  foreach d $diodes { odb::dbInst_destroy $d }

  if {[llength $loads] >= 6} {
    # Sort loads by x-coordinate and split into spatial groups of max 6 loads, each driven by buf_16!
    set lxy {}
    foreach lit $loads {
      lassign [[$lit getInst] getLocation] lx ly
      lappend lxy [list $lx $ly $lit]
    }
    set lxy [lsort -integer -index 0 $lxy]
    set n [llength $lxy]
    set ng [expr {int(ceil($n / 6.0))}]
    lassign [$dinst getLocation] dx dy
    for {set g 0} {$g < $ng} {incr g} {
      set i0 [expr {$g * 6}]
      set i1 [expr {min($n - 1, ($g + 1) * 6 - 1)}]
      set grp [lrange $lxy $i0 $i1]
      set sx 0; set sy 0
      foreach item $grp { incr sx [lindex $item 0]; incr sy [lindex $item 1] }
      set cx [expr {$sx / [llength $grp]}]; set cy [expr {$sy / [llength $grp]}]
      # Place buffer 35% of the way from driver to group centroid
      set bx [expr {int($dx + ($cx - $dx) * 0.45)}]
      set by [expr {int($dy + ($cy - $dy) * 0.45)}]
      incr idx
      set b [odb::dbInst_create $block $m_buf16 "s5_sp_b${idx}"]
      set sn [odb::dbNet_create $block "s5_sp_n${idx}"]
      connect_pg $block $b
      $b setLocation $bx $by
      $b setPlacementStatus PLACED
      [$b findITerm A] connect $net
      [$b findITerm X] connect $sn
      # 1 diode_2 on buffer input + 1 diode_2 at group centroid on output
      set d1 [odb::dbInst_create $block $m_diode "s5_sp_da${idx}"]
      connect_pg $block $d1; $d1 setLocation $bx $by; $d1 setPlacementStatus PLACED
      [$d1 findITerm DIODE] connect $net
      set d2 [odb::dbInst_create $block $m_diode "s5_sp_db${idx}"]
      connect_pg $block $d2; $d2 setLocation $cx $cy; $d2 setPlacementStatus PLACED
      [$d2 findITerm DIODE] connect $sn
      foreach item $grp {
        set lit [lindex $item 2]
        $lit disconnect
        $lit connect $sn
      }
    }
    incr split_cnt
  } else {
    # Small fanout: put 1 single diode at centroid of loads
    if {[llength $loads] > 0} {
      lassign [[[lindex $loads 0] getInst] getLocation] lx ly
      incr idx
      set d1 [odb::dbInst_create $block $m_diode "s5_sp_dc${idx}"]
      connect_pg $block $d1; $d1 setLocation $lx $ly; $d1 setPlacementStatus PLACED
      [$d1 findITerm DIODE] connect $net
    }
  }
}
puts "S5_SPLIT_DONE split_nets=$split_cnt new_bufs=$idx"

detailed_placement
check_placement
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing
puts "S5_AFTER_SPLIT SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
puts "=== S5 TOP 15 SETUP ==="
report_checks -path_delay max -group_path_count 15 -endpoint_path_count 1 -format summary
puts "=== S5 TOP 10 HOLD ==="
report_checks -path_delay min -group_path_count 10 -endpoint_path_count 1 -format summary

write_db $res/5_4_full_diode_split.odb
write_sdc -no_timestamp $res/5_4_full_diode_split.sdc
puts "S5_DONE"
