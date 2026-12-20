# Batch 2 on DRC=0 5_7_inc3_b1.odb: clear ALL remaining ~408 outer-chip antennas (ZERO corridor touches!)
# Executes DIODE, UPSIZE (in-place swapMaster + local-only DPL), and local SHIELD (<=30um) -> 5_7_inc3_b2.odb.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work/v3_inc3_b2

set_thread_count 48
read_db $res/5_7_inc3_b1.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_global_routing_layer_adjustment met1 0.80
set_global_routing_layer_adjustment met2 0.20
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

puts "B2_BEFORE=[check_antennas]"

set block [ord::get_db_block]
set db [ord::get_db]
set vdd [$block findNet VDD]
set vss [$block findNet VSS]

# Lock existing PLACED cells FIRM so DPL legalizes ONLY upsized cells!
set locked {}
foreach i [$block getInsts] {
  if {[$i getPlacementStatus] eq "PLACED"} {
    $i setPlacementStatus FIRM
    lappend locked $i
  }
}

global_route -start_incremental -allow_congestion
set f [open $env(PLAN_TSV) r]
set kd 0; set ku 0; set ks 0
while {[gets $f line] >= 0} {
  if {$line eq ""} continue
  lassign [split $line "\t"] act nn pin mname cx cy cori ratio dist
  set net [$block findNet $nn]
  if {$net eq "NULL"} continue
  if {$act eq "DIODE"} {
    incr kd
    set d [odb::dbInst_create $block [$db findMaster $mname] "i3b2_d_${kd}"]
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
    set b [odb::dbInst_create $block $master "i3b2_sh_b${ks}"]
    set sn [odb::dbNet_create $block "i3b2_sh_n${ks}"]
    foreach it [$b getITerms] {
      set st [[$it getMTerm] getSigType]
      if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
    }
    $b setOrient $cori; $b setLocation $cx $cy; $b setPlacementStatus FIRM
    $load disconnect; $load connect $sn
    [$b findITerm X] connect $sn
    [$b findITerm A] connect $net
  }
}
close $f
puts "B2_APPLIED diodes=$kd upsized=$ku shields=$ks"

if {$ku > 0} {
  detailed_placement
}
foreach i [$block getInsts] {
  if {[$i getPlacementStatus] eq "FIRM" && [[$i getMaster] getType] ne "BLOCK"} {
    $i setPlacementStatus PLACED
  }
}
check_placement
global_connect
global_route -end_incremental -allow_congestion

detailed_route \
  -output_drc $wrk/b2.drc \
  -drc_report_iter_step 5 \
  -droute_end_iter 24 \
  -verbose 1

set after [check_antennas -report_file $wrk/b2.ant]
puts "B2_AFTER=$after"
write_db $res/5_7_inc3_b2.odb
puts "B2_DONE"
