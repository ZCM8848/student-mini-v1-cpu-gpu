# Fresh-process antenna repair round + incremental detailed route for GPU vortex_physical_top.
# Env: SIGNOFF_ODB, SIGNOFF_OUT, SIGNOFF_DRC, SIGNOFF_ANT, SIGNOFF_ANTENNA_MODE (""|jumper|diode|split|upsize)
set_thread_count 48
read_db $env(SIGNOFF_ODB)
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_global_routing_layer_adjustment met1-met4 0.0
set_routing_layers -signal met1-met4 -clock met3-met4

set before [check_antennas]
puts "SIGNOFF_ANTENNA_BEFORE $before"
if {$before == 0} {
  puts "SIGNOFF_ANTENNA_ROUND_SKIPPED"
  write_db $env(SIGNOFF_OUT)
  exit 0
}

set mode [expr {[info exists env(SIGNOFF_ANTENNA_MODE)] ? $env(SIGNOFF_ANTENNA_MODE) : ""}]

proc split_long_antenna_wires {report} {
  set block [ord::get_db_block]
  set dbu [$block getDbUnitsPerMicron]
  set buf [[ord::get_db] findMaster sky130_fd_sc_hd__buf_8]
  set dio [[ord::get_db] findMaster sky130_fd_sc_hd__diode_2]
  set viol {}
  set f [open $report]
  set cur ""; set pin ""
  while {[gets $f line] >= 0} {
    if {[regexp {^Net: (\S+)} $line -> n]} { set cur $n; set pin "" }
    if {[regexp {^\s+Pin:\s+(\S+)} $line -> p]} { set pin $p }
    if {[string match *VIOLATED* $line] && $pin ne ""} { lappend viol [list $cur $pin]; set pin "" }
  }
  close $f
  global_route -start_incremental -allow_congestion
  set added 0; set tag [clock seconds]; set k 0
  foreach pr [lsort -unique $viol] {
    lassign $pr nn pin
    set net [$block findNet $nn]
    set slash [string last / $pin]
    set inst [$block findInst [string range $pin 0 [expr {$slash - 1}]]]
    if {$net eq "NULL" || $inst eq "NULL"} { continue }
    set load [$inst findITerm [string range $pin [expr {$slash + 1}] end]]
    set drv ""
    foreach it [$net getITerms] { if {[$it isOutputSignal]} { set drv $it } }
    if {$drv eq "" || $load eq "NULL"} { continue }
    lassign [[$drv getInst] getLocation] dx dy
    lassign [$inst getLocation] lx ly
    set nbuf [expr {max(1, int(ceil((abs($lx - $dx) + abs($ly - $dy)) / (140.0 * $dbu))) - 1)}]
    set target $load
    for {set j 1} {$j <= $nbuf} {incr j} {
      set b [odb::dbInst_create $block $buf "antenna_split_${tag}_${k}_$j"]
      set nnet [odb::dbNet_create $block "antenna_split_net_${tag}_${k}_$j"]
      $target disconnect
      $target connect $nnet
      [$b findITerm X] connect $nnet
      [$b findITerm A] connect $net
      foreach pg {VPWR VPB} { set t [$b findITerm $pg]; if {$t ne "NULL"} { $t connect [$block findNet VDD] } }
      foreach pg {VGND VNB} { set t [$b findITerm $pg]; if {$t ne "NULL"} { $t connect [$block findNet VSS] } }
      $b setLocation [expr {round($lx + ($dx - $lx) * $j / double($nbuf + 1))}] [expr {round($ly + ($dy - $ly) * $j / double($nbuf + 1))}]
      $b setPlacementStatus PLACED
      set d [odb::dbInst_create $block $dio "antenna_split_d_${tag}_${k}_$j"]
      foreach pg {VPWR VPB} { set t [$d findITerm $pg]; if {$t ne "NULL"} { $t connect [$block findNet VDD] } }
      foreach pg {VGND VNB} { set t [$d findITerm $pg]; if {$t ne "NULL"} { $t connect [$block findNet VSS] } }
      $d setLocation [expr {round($lx + ($dx - $lx) * $j / double($nbuf + 1))}] [expr {round($ly + ($dy - $ly) * $j / double($nbuf + 1))}]
      $d setPlacementStatus PLACED
      [$d findITerm DIODE] connect $net
      set target [$b findITerm A]
      incr added
    }
    incr k
  }
  detailed_placement
  check_placement
  global_route -end_incremental -allow_congestion
  puts "SIGNOFF_ANTENNA_SPLIT pins=$k buffers=$added"
}

proc upsize_antenna_gates {report} {
  set block [ord::get_db_block]
  set db [ord::get_db]
  set need [dict create]
  set f [open $report]
  set pin ""; set partial 0
  while {[gets $f line] >= 0} {
    if {[regexp {^Net: } $line]} { set pin "" }
    if {[regexp {^\s+Pin:\s+(\S+)} $line -> p]} { set pin $p }
    if {[regexp {Partial area ratio:\s+([0-9.]+)} $line -> v]} { set partial $v }
    if {$pin ne "" && [regexp {Required ratio:\s+([0-9.]+) \(Side area\) \(VIOLATED\)} $line -> r] && $r > 0} {
      set q [expr {$partial / $r}]
      if {![dict exists $need $pin] || $q > [dict get $need $pin]} { dict set need $pin $q }
    }
  }
  close $f
  global_route -start_incremental -allow_congestion
  set swapped 0; set upsized {}
  dict for {pin q} $need {
    set slash [string last / $pin]
    set inst [$block findInst [string range $pin 0 [expr {$slash - 1}]]]
    if {$inst eq "NULL"} { continue }
    set master [[$inst getMaster] getName]
    if {![regexp {^(.*)_(\d+)$} $master -> base size]} { continue }
    set best ""
    foreach cand {1 2 3 4 6 8 12 16} {
      if {$cand <= $size || $cand < $size * $q * 1.1} { continue }
      set m [$db findMaster ${base}_$cand]
      if {$m ne "NULL"} { set best $m; break }
    }
    if {$best eq ""} { continue }
    foreach it [$inst getITerms] {
      set net [$it getNet]
      if {$net ne "NULL" && ![$net isSpecial] && [$net getWire] ne "NULL"} { odb::dbWire_destroy [$net getWire] }
    }
    $inst swapMaster $best
    lappend upsized $inst
    incr swapped
  }
  set fixed {}
  foreach i [$block getInsts] {
    if {$i in $upsized || [$i getPlacementStatus] ne "PLACED"} { continue }
    $i setPlacementStatus FIRM
    lappend fixed $i
  }
  detailed_placement
  foreach i $fixed { $i setPlacementStatus PLACED }
  check_placement
  global_route -end_incremental -allow_congestion
  puts "SIGNOFF_ANTENNA_UPSIZE swapped=$swapped"
}

if {$mode eq "jumper"} {
  repair_antennas -allow_congestion -ratio_margin 5 -jumper_only
} elseif {$mode eq "diode"} {
  repair_antennas -allow_congestion -ratio_margin 5 -diode_only
} elseif {$mode eq "split"} {
  check_antennas -report_file $env(SIGNOFF_ANT).pre
  split_long_antenna_wires $env(SIGNOFF_ANT).pre
} elseif {$mode eq "upsize"} {
  check_antennas -report_file $env(SIGNOFF_ANT).pre
  upsize_antenna_gates $env(SIGNOFF_ANT).pre
} else {
  repair_antennas -allow_congestion -ratio_margin 5
}

global_connect
detailed_route -output_drc $env(SIGNOFF_DRC) -drc_report_iter_step 5 -droute_end_iter 64 -verbose 1
set after [check_antennas -report_file $env(SIGNOFF_ANT)]
puts "SIGNOFF_ANTENNA_AFTER $after"
write_db $env(SIGNOFF_OUT)
