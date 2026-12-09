# Zone-isolated incremental antenna/DRC/hold round on 5_8_inc4_routed.odb -> strictly DRC=0, ANT=0!
# Env: IN_ODB, PLAN_TSV, OUT_ODB, OUT_DRC, OUT_ANT, TAG, ZONE
set_thread_count 48
read_db $env(IN_ODB)
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }

set zone $env(ZONE)
if {$zone == 0} {
  set_global_routing_layer_adjustment met1 0.80
  set_global_routing_layer_adjustment met2 0.20
  set_global_routing_layer_adjustment met3 0.05
  set_global_routing_layer_adjustment met4 0.05
} else {
  # In warm_corr / hot_strip, free 100% of met3/met4 while blocking met1 horizontal jams!
  set_global_routing_layer_adjustment met1 0.85
  set_global_routing_layer_adjustment met2 0.25
  set_global_routing_layer_adjustment met3 0.0
  set_global_routing_layer_adjustment met4 0.0
}
set_routing_layers -signal met1-met4 -clock met3-met4

set tag $env(TAG)
puts "${tag}_BEFORE=[check_antennas]"

set block [ord::get_db_block]
set db [ord::get_db]
set vdd [$block findNet VDD]
set vss [$block findNet VSS]

foreach i [$block getInsts] {
  if {[$i getPlacementStatus] eq "PLACED"} { $i setPlacementStatus FIRM }
}

global_route -start_incremental -allow_congestion
set f [open $env(PLAN_TSV) r]
set kd 0; set ku 0; set ks 0; set kdet 0
while {[gets $f line] >= 0} {
  if {$line eq ""} continue
  lassign [split $line "\t"] act nn pin mname cx cy cori ratio dist
  set net [$block findNet $nn]
  if {$net eq "NULL"} continue
  if {$act eq "DIODE"} {
    incr kd
    set d [odb::dbInst_create $block [$db findMaster $mname] "${tag}_d_${kd}"]
    foreach it [$d getITerms] {
      set st [[$it getMTerm] getSigType]
      if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
    }
    $d setOrient $cori; $d setLocation $cx $cy; $d setPlacementStatus FIRM
    [$d findITerm DIODE] connect $net
  } elseif {$act eq "UPSIZE"} {
    set slash [string last / $pin]
    if {$slash < 0} continue
    set inst [$block findInst [string range $pin 0 [expr {$slash - 1}]]]
    set master [$db findMaster $mname]
    if {$inst eq "NULL" || $master eq "NULL"} continue
    $inst setPlacementStatus PLACED
    $inst swapMaster $master
    incr ku
  } elseif {$act eq "SHIELD"} {
    set slash [string last / $pin]
    if {$slash < 0} continue
    set inst [$block findInst [string range $pin 0 [expr {$slash - 1}]]]
    if {$inst eq "NULL"} continue
    set load [$inst findITerm [string range $pin [expr {$slash + 1}] end]]
    set master [$db findMaster $mname]
    if {$load eq "NULL" || [$load getNet] ne $net || $master eq "NULL"} continue
    incr ks
    set b [odb::dbInst_create $block $master "${tag}_sh_b${ks}"]
    set sn [odb::dbNet_create $block "${tag}_sh_n${ks}"]
    if {[$net getSigType] eq "CLOCK"} { $sn setSigType CLOCK }
    foreach it [$b getITerms] {
      set st [[$it getMTerm] getSigType]
      if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
    }
    $b setOrient $cori; $b setLocation $cx $cy; $b setPlacementStatus FIRM
    $load disconnect; $load connect $sn
    [$b findITerm X] connect $sn
    [$b findITerm A] connect $net
  } elseif {$act eq "DETOUR"} {
    set master [$db findMaster $mname]
    if {$master eq "NULL"} continue
    incr kdet
    set b [odb::dbInst_create $block $master "${tag}_det_b${kdet}"]
    set sn [odb::dbNet_create $block "${tag}_det_n${kdet}"]
    foreach it [$b getITerms] {
      set st [[$it getMTerm] getSigType]
      if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
    }
    $b setOrient $cori; $b setLocation $cx $cy; $b setPlacementStatus FIRM
    if {$pin eq "ALL_SOUTH"} {
      set mv {}
      foreach it [$net getITerms] {
        if {![$it isOutputSignal]} {
          lassign [[$it getInst] getLocation] ix iy
          if {$iy < 1200000} { lappend mv $it }
        }
      }
      foreach it $mv { $it disconnect; $it connect $sn }
    } else {
      set slash [string last / $pin]
      set inst [$block findInst [string range $pin 0 [expr {$slash - 1}]]]
      if {$inst ne "NULL"} {
        set load [$inst findITerm [string range $pin [expr {$slash + 1}] end]]
        if {$load ne "NULL" && [$load getNet] eq $net} { $load disconnect; $load connect $sn }
      }
      # Also move any south-side diode on this net to $sn so $net never jumps back across the macro!
      set mv_d {}
      foreach it [$net getITerms] {
        if {[string match "*__diode_*" [[[$it getInst] getMaster] getName]]} {
          lassign [[$it getInst] getLocation] ix iy
          if {$iy < 1200000} { lappend mv_d $it }
        }
      }
      foreach it $mv_d { $it disconnect; $it connect $sn }
    }
    [$b findITerm X] connect $sn
    [$b findITerm A] connect $net
  }
}
close $f
puts "${tag}_APPLIED diodes=$kd upsized=$ku shields=$ks detours=$kdet"

if {$ku > 0} { detailed_placement }
foreach i [$block getInsts] {
  if {[$i getPlacementStatus] eq "FIRM" && [[$i getMaster] getType] ne "BLOCK"} { $i setPlacementStatus PLACED }
}
check_placement
global_connect
global_route -end_incremental -allow_congestion

detailed_route \
  -output_drc $env(OUT_DRC) \
  -drc_report_iter_step 5 \
  -droute_end_iter 34 \
  -verbose 1

# Fast 60-second seed-perturbation rescue if only 1..15 micro-DRCs remain!
if {[file exists $env(OUT_DRC)] && [file size $env(OUT_DRC)] > 0} {
  set rf [open $env(OUT_DRC) r]; set rtxt [read $rf]; close $rf
  set nv [regexp -all "violation type:" $rtxt]
  if {$nv > 0 && $nv <= 15} {
    puts "${tag}_SEED_RESCUE nv=$nv -> retrying 14 iters with -or_seed 7"
    detailed_route -output_drc $env(OUT_DRC) -or_seed 7 -droute_end_iter 14 -verbose 1
  }
}

set after [check_antennas -report_file $env(OUT_ANT)]
puts "${tag}_AFTER=$after"
write_db $env(OUT_ODB)
puts "${tag}_DONE"
