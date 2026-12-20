# Incremental Antenna Repair Round 1 on DRC=0 5_3_ant_routed.odb -> 5_4_ant_inc1.odb.
# Strategy:
#   - Keeps 98.8% (407,000+) of clean DRC=0 dbWires 100% INTACT (so no clean net pops over 400!).
#   - Step A: ONLY for the ~700 pins with side_ratio > 2300 (which diodes alone cannot fix cleanly),
#     destroy their dbWire, shield/split with buf_16/buf_8 + 1 diode_2 per segment, legalize ONLY
#     new cells, and incrementally global-route ONLY those ~650 nets.
#   - Step B: Run OpenROAD repair_antennas -allow_congestion -ratio_margin 5 on the remaining
#     ~4,350 intact small-ratio nets (all <= 2300 -> max 1-2 diodes/pin, ZERO 50-diode clusters!).
#   - Step C: 48-thread incremental detailed_route (-verbose 1) -> DRC=0 and huge drop in ANT!
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work

set_thread_count 48
read_db $res/5_3_ant_routed.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_routing_layers -signal met1-met4 -clock met3-met4

set ant_before [check_antennas]
puts "INC_R1_ANT_BEFORE $ant_before"

# Parse drt_v3_ant.ant to find ONLY high-ratio pins (actual > 2300.0)
set ant_rpt "$wrk/drt_v3_ant.ant"
set high_pins [dict create]
set f [open $ant_rpt]
set cur_net ""; set cur_pin ""; set cur_layer ""; set prev ""
while {[gets $f line] >= 0} {
  if {[regexp {^Net:\s+(\S+)} $line -> n]} { set cur_net $n; set cur_pin ""; set cur_layer "" }
  if {[regexp {^\s+Pin:\s+(\S+)} $line -> p]} { set cur_pin $p; set cur_layer "" }
  if {[regexp {^\s+Layer:\s+(\S+)} $line -> l]} { set cur_layer $l }
  if {[string match "*VIOLATED*" $line] && $cur_net ne "" && $cur_pin ne "" && [string match "met*" $cur_layer]} {
    if {[regexp {(?:Partial|Cumulative) area ratio:\s+([0-9.]+)} $prev -> val]} {
      if {$val > 2300.0} {
        set k [list $cur_net $cur_pin]
        if {![dict exists $high_pins $k] || $val > [dict get $high_pins $k]} {
          dict set high_pins $k $val
        }
      }
    }
  }
  set prev $line
}
close $f
puts "INC_R1_HIGH_RATIO_PINS=[dict size $high_pins]"

set block [ord::get_db_block]
set db [ord::get_db]
set dbu [$block getDbUnitsPerMicron]
set m_diode [$db findMaster sky130_fd_sc_hd__diode_2]
set m_buf8  [$db findMaster sky130_fd_sc_hd__buf_8]
set m_buf12 [$db findMaster sky130_fd_sc_hd__buf_12]
set m_buf16 [$db findMaster sky130_fd_sc_hd__buf_16]
set vdd [$block findNet VDD]
set vss [$block findNet VSS]

proc connect_pg {inst vdd vss} {
  foreach it [$inst getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
  }
}

proc add_diode {block m_diode vdd vss net x y tag} {
  set d [odb::dbInst_create $block $m_diode "inc1_d_$tag"]
  connect_pg $d $vdd $vss
  $d setLocation $x $y
  $d setPlacementStatus PLACED
  [$d findITerm DIODE] connect $net
  return $d
}

proc get_driver_xy {net} {
  foreach it [$net getITerms] {
    if {[$it isOutputSignal]} { return [[$it getInst] getLocation] }
  }
  foreach bt [$net getBTerms] {
    if {[$bt getIoType] eq "INPUT"} {
      set b [$bt getBBox]
      return [list [expr {([$b xMin]+[$b xMax])/2}] [expr {([$b yMin]+[$b yMax])/2}]]
    }
  }
  return ""
}

# Lock all existing PLACED instances so ONLY newly inserted buffers/diodes move!
set existing_placed {}
foreach inst [$block getInsts] {
  if {[$inst getPlacementStatus] eq "PLACED"} { lappend existing_placed $inst }
}

# Step A: Shield/split ONLY high-ratio (>2300) pins incrementally
global_route -start_incremental -allow_congestion

set n_buf 0; set n_d 0; set idx 0; set wiped_hi 0
dict for {key ratio} $high_pins {
  lassign $key nname pname
  set net [$block findNet $nname]
  if {$net eq "NULL"} { continue }
  if {[$net getSigType] eq "CLOCK"} { continue }
  set slash [string last / $pname]
  if {$slash < 0} { continue }
  set iname [string range $pname 0 [expr {$slash - 1}]]
  set mterm_name [string range $pname [expr {$slash + 1}] end]
  set inst [$block findInst $iname]
  if {$inst eq "NULL" || [[$inst getMaster] getType] eq "BLOCK"} { continue }
  set load [$inst findITerm $mterm_name]
  if {$load eq "NULL" || [$load getNet] ne $net} { continue }

  # Destroy old dbWire ONLY on this high-ratio net so repair_antennas won't pile 50 diodes on it
  if {[$net getWire] ne "NULL"} {
    odb::dbWire_destroy [$net getWire]
    incr wiped_hi
  }

  lassign [$inst getLocation] lx ly
  set drv_xy [get_driver_xy $net]
  if {$drv_xy eq ""} { set dx $lx; set dy $ly } else { lassign $drv_xy dx dy }
  set dist_um [expr {(abs($lx - $dx) + abs($ly - $dy)) / double($dbu)}]

  set nseg 1
  if {$dist_um > 480.0} {
    set nseg [expr {min(4, max(2, int(ceil($dist_um / 380.0))))}]
  } elseif {$ratio > 9000.0} {
    set nseg 2
  }
  set target $load
  for {set s 1} {$s <= $nseg} {incr s} {
    incr idx
    if {$s == 1} {
      set bm [expr {$ratio > 6000.0 ? $m_buf16 : $m_buf12}]
      set frac [expr {min(0.08, 18.0 / max(18.0, $dist_um))}]
    } else {
      set bm $m_buf8
      set frac [expr {double($s - 1) / double($nseg)}]
    }
    set bx [expr {max(int(20*$dbu), min(int(7380*$dbu), int(round($lx + ($dx - $lx) * $frac))))}]
    set by [expr {max(int(20*$dbu), min(int(7380*$dbu), int(round($ly + ($dy - $ly) * $frac))))}]
    set b [odb::dbInst_create $block $bm "inc1_sh_${idx}"]
    set nn [odb::dbNet_create $block "inc1_sh_n_${idx}"]
    connect_pg $b $vdd $vss
    $b setLocation $bx $by
    $b setPlacementStatus PLACED
    $target disconnect
    $target connect $nn
    [$b findITerm X] connect $nn
    [$b findITerm A] connect $net
    if {$s == $nseg} {
      add_diode $block $m_diode $vdd $vss $net $bx $by "a${idx}"
    } else {
      add_diode $block $m_diode $vdd $vss $nn $bx $by "b${idx}"
    }
    incr n_buf; incr n_d
    set target [$b findITerm A]
  }
}
puts "INC_R1_HIGH_SHIELDED wiped_nets=$wiped_hi bufs=$n_buf diodes=$n_d"

foreach inst $existing_placed { $inst setPlacementStatus FIRM }
detailed_placement
foreach inst $existing_placed { $inst setPlacementStatus PLACED }
check_placement
global_route -end_incremental -allow_congestion

# Step B: Now repair_antennas sees ONLY the remaining <=2300 intact nets -> max 1-2 diodes/pin!
set ant_mid [check_antennas]
puts "INC_R1_ANT_REMAINING_FOR_DIODES $ant_mid"
if {$ant_mid > 0} {
  repair_antennas -allow_congestion -ratio_margin 5
}
global_connect
check_placement

# Step C: Incremental 48-thread DRT (-verbose 1, -drc_report_iter_step 5)
detailed_route \
  -output_drc $wrk/v3_inc_ant_r1.drc \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1

set ant_after [check_antennas -report_file $wrk/v3_inc_ant_r1.ant]
puts "INC_R1_ANT_AFTER $ant_after"
write_db $res/5_4_ant_inc1.odb
puts "INC_R1_DONE"
