# Surgical closure of the final 6 setup endpoints (TNS = -3.88 ns) on 5_4_full_diode_split.odb!
# Handles BOTH 1-5 load long/high-slew nets (upsize driver + midpoint buf_16 + 1 diode_2)
# AND final useful skew on rst_ni / conv_reg flops.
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

read_db $res/5_4_full_diode_split.odb
read_sdc $res/5_4_full_diode_split.sdc
source $plat/setRC.tcl
source ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/integration/student-mini/rc_calibrated.tcl
set_propagated_clock [get_clocks core_clock]
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

estimate_parasitics -global_routing
puts "S6A_START SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"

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

global_route -start_incremental -allow_congestion

# 1. Fix ANY net with slew > 0.50 ns on the remaining paths (slack < 0.40 ns)
set bad_nets [dict create]
tee -variable rpt {report_checks -path_delay max -group_path_count 20 -endpoint_path_count 1 -slack_max 0.40 -fields {slew net} -digits 3}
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
puts "S6A_HIGH_SLEW_NETS=[dict size $bad_nets]"

set idx 0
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
  # Upsize ANY logic/buffer driver to max available drive strength
  if {[regexp {^(.*)_(\d+)$} $dmaster -> base sz]} {
    foreach cand {16 12 8 6 4 2} {
      if {$cand > $sz} {
        set m [$db findMaster "${base}_${cand}"]
        if {$m ne "NULL"} {
          $dinst swapMaster $m
          puts "  UPSIZED [$dinst getName] $dmaster -> [$m getName] (net=$nn slew=$sl)"
          break
        }
      }
    }
  }
  # If wire is long (> 350 um), insert midpoint buf_16 repeaters (+1 diode_2 each!)
  lassign [$dinst getLocation] dx dy
  foreach lit $loads {
    set linst [$lit getInst]
    set lb [$lit getBBox]
    set lx [expr {([$lb xMin] + [$lb xMax]) / 2}]
    set ly [expr {([$lb yMin] + [$lb yMax]) / 2}]
    set dist_um [expr {(abs($lx - $dx) + abs($ly - $dy)) / double($dbu)}]
    if {$dist_um > 350.0} {
      set nhops [expr {max(1, int(ceil($dist_um / 420.0)) - 1)}]
      if {$nhops < 1} { set nhops 1 }
      set src_net $net
      for {set h 1} {$h <= $nhops} {incr h} {
        incr idx
        set bx [expr {int($dx + ($lx - $dx) * double($h) / ($nhops + 1))}]
        set by [expr {int($dy + ($ly - $dy) * double($h) / ($nhops + 1))}]
        set b [odb::dbInst_create $block $m_buf16 "s6_rep_b${idx}"]
        set sn [odb::dbNet_create $block "s6_rep_n${idx}"]
        connect_pg $block $b
        $b setLocation $bx $by
        $b setPlacementStatus PLACED
        [$b findITerm A] connect $src_net
        [$b findITerm X] connect $sn
        set d [odb::dbInst_create $block $m_diode "s6_rep_d${idx}"]
        connect_pg $block $d; $d setLocation $bx $by; $d setPlacementStatus PLACED
        [$d findITerm DIODE] connect $src_net
        set src_net $sn
      }
      $lit disconnect
      $lit connect $src_net
      puts [format "  MID_REP net=%s dist=%.0fum hops=%d" $nn $dist_um $nhops]
    }
  }
}

# 2. Useful skew on any remaining negative flop (rst_ni->data_out_r[24], buffer_r[24], conv_reg.pipe[20])
set dly_m [$db findMaster sky130_fd_sc_hd__clkdlybuf4s50_2]
set dly_s [$db findMaster sky130_fd_sc_hd__clkdlybuf4s25_1]
set skew_idx 0
foreach p [find_timing_paths -path_delay max -group_path_count 20 -endpoint_path_count 1 -slack_max 0.35] {
  set ep_pin [get_property $p endpoint]
  set ep [get_full_name $ep_pin]
  set sl [get_property $p slack]
  set cut [string last / $ep]
  if {$cut < 0 || [string range $ep [expr {$cut + 1}] end] ne "D"} { continue }
  set db_inst [sta::sta_to_db_inst [get_cells -of_objects $ep_pin]]
  if {$db_inst eq "NULL"} { continue }
  set ck [$db_inst findITerm CLK]
  if {$ck eq "NULL" || [$ck getNet] eq "NULL"} { continue }
  set need [expr {0.42 - $sl}]
  set dm [expr {$need >= 0.45 ? $dly_m : $dly_s}]
  set old_clk [$ck getNet]
  lassign [$db_inst getLocation] ix iy
  incr skew_idx
  set b [odb::dbInst_create $block $dm "s6_skew_b${skew_idx}"]
  set n [odb::dbNet_create $block "s6_skew_n${skew_idx}"]
  $n setSigType CLOCK
  connect_pg $block $b
  $b setLocation $ix $iy
  $b setPlacementStatus PLACED
  [$b findITerm A] connect $old_clk
  [$b findITerm X] connect $n
  $ck disconnect
  $ck connect $n
  puts [format "  SKEWED %s sl=%+.3f with %s" [$db_inst getName] $sl [$dm getName]]
}

detailed_placement
check_placement
global_route -end_incremental -allow_congestion
estimate_parasitics -global_routing
puts "S6A_FINAL SETUP_WNS=[sta::worst_slack -max] SETUP_TNS=[sta::total_negative_slack -max] HOLD_WNS=[sta::worst_slack -min] HOLD_TNS=[sta::total_negative_slack -min]"
write_db $res/5_4_full_diode_s6a.odb
write_sdc -no_timestamp $res/5_4_full_diode_s6a.sdc
puts "S6A_DONE"
