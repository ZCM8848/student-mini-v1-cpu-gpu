# Reusable Incremental Antenna Repair Prep (Step A shield >RATIO_CUT + Step B single-diode repair_antennas).
# Env: IN_ODB, IN_ANT, OUT_PRE_ODB, OUT_NEW_CELLS, TAG, RATIO_CUT (default 2300.0)
set_thread_count 48
read_db $env(IN_ODB)
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_routing_layers -signal met1-met4 -clock met3-met4

set tag $env(TAG)
set ratio_cut [expr {[info exists env(RATIO_CUT)] ? double($env(RATIO_CUT)) : 2300.0}]
set ant_before [check_antennas]
puts "${tag}_ANT_BEFORE $ant_before"

# Record ALL existing instance names BEFORE any edits
set block [ord::get_db_block]
set db [ord::get_db]
set dbu [$block getDbUnitsPerMicron]
set old_insts [dict create]
set existing_placed {}
foreach inst [$block getInsts] {
  dict set old_insts [$inst getName] 1
  if {[$inst getPlacementStatus] eq "PLACED"} { lappend existing_placed $inst }
}

# Parse IN_ANT to find high-ratio pins (> ratio_cut)
set high_pins [dict create]
set f [open $env(IN_ANT)]
set cur_net ""; set cur_pin ""; set cur_layer ""; set prev ""
while {[gets $f line] >= 0} {
  if {[regexp {^Net:\s+(\S+)} $line -> n]} { set cur_net $n; set cur_pin ""; set cur_layer "" }
  if {[regexp {^\s+Pin:\s+(\S+)} $line -> p]} { set cur_pin $p; set cur_layer "" }
  if {[regexp {^\s+Layer:\s+(\S+)} $line -> l]} { set cur_layer $l }
  if {[string match "*VIOLATED*" $line] && $cur_net ne "" && $cur_pin ne "" && [string match "met*" $cur_layer]} {
    if {[regexp {(?:Partial|Cumulative) area ratio:\s+([0-9.]+)} $prev -> val]} {
      if {$val > $ratio_cut} {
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
puts "${tag}_HIGH_RATIO_PINS=[dict size $high_pins]"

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
proc add_diode {block m_diode vdd vss net x y name} {
  set d [odb::dbInst_create $block $m_diode $name]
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

# Step A: Incrementally shield/split ONLY >ratio_cut pins (keeps 99%+ clean dbWires intact)
if {[dict size $high_pins] > 0} {
  global_route -start_incremental -allow_congestion
  set n_buf 0; set n_d 0; set idx 0; set wiped_hi 0
  dict for {key ratio} $high_pins {
    lassign $key nname pname
    set net [$block findNet $nname]
    if {$net eq "NULL" || [$net getSigType] eq "CLOCK"} { continue }
    set slash [string last / $pname]
    if {$slash < 0} { continue }
    set iname [string range $pname 0 [expr {$slash - 1}]]
    set mterm_name [string range $pname [expr {$slash + 1}] end]
    set inst [$block findInst $iname]
    if {$inst eq "NULL" || [[$inst getMaster] getType] eq "BLOCK"} { continue }
    set load [$inst findITerm $mterm_name]
    if {$load eq "NULL" || [$load getNet] ne $net} { continue }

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
      set b [odb::dbInst_create $block $bm "${tag}_sh_${idx}"]
      set nn [odb::dbNet_create $block "${tag}_sh_n_${idx}"]
      connect_pg $b $vdd $vss
      $b setLocation $bx $by
      $b setPlacementStatus PLACED
      $target disconnect
      $target connect $nn
      [$b findITerm X] connect $nn
      [$b findITerm A] connect $net
      if {$s == $nseg} {
        add_diode $block $m_diode $vdd $vss $net $bx $by "${tag}_da_${idx}"
      } else {
        add_diode $block $m_diode $vdd $vss $nn $bx $by "${tag}_db_${idx}"
      }
      incr n_buf; incr n_d
      set target [$b findITerm A]
    }
  }
  puts "${tag}_HIGH_SHIELDED wiped_nets=$wiped_hi bufs=$n_buf diodes=$n_d"
  foreach inst $existing_placed { $inst setPlacementStatus FIRM }
  detailed_placement
  foreach inst $existing_placed { $inst setPlacementStatus PLACED }
  check_placement
  global_route -end_incremental -allow_congestion
}

# Step B: Repair remaining intact <=ratio_cut nets with single diodes
set ant_mid [check_antennas]
puts "${tag}_ANT_FOR_DIODES $ant_mid"
if {$ant_mid > 0} {
  repair_antennas -allow_congestion -ratio_margin 5
}
global_connect
check_placement

# Write list of ALL newly created cells (for spatial neighbor-wire collision rip-up)
set outf [open $env(OUT_NEW_CELLS) w]
set new_cnt 0
foreach inst [$block getInsts] {
  set nm [$inst getName]
  if {![dict exists $old_insts $nm]} {
    puts $outf $nm
    incr new_cnt
  }
}
close $outf
puts "${tag}_NEW_CELLS_TOTAL $new_cnt"

write_db $env(OUT_PRE_ODB)
puts "${tag}_PREP_DONE"
