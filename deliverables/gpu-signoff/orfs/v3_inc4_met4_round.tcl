# Incremental global_route + detailed_route round for Stage-1 met4 elimination!
# Env: IN_ODB, PLAN_TSV, OUT_ODB, OUT_DRC, OUT_ANT, TAG
set_thread_count 48
read_db $env(IN_ODB)
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }

set_global_routing_layer_adjustment met1 0.85
set_global_routing_layer_adjustment met2 0.25
set_global_routing_layer_adjustment met3 0.0
set_global_routing_layer_adjustment met4 0.0
set_routing_layers -signal met1-met4 -clock met3-met4

set tag $env(TAG)
puts "${tag}_BEFORE=[check_antennas]"

set block [ord::get_db_block]
set db [ord::get_db]
set vdd [$block findNet VDD]
set vss [$block findNet VSS]
set m_b16 [$db findMaster sky130_fd_sc_hd__buf_16]
set m_dio [$db findMaster sky130_fd_sc_hd__diode_2]
set m_cb16 [$db findMaster sky130_fd_sc_hd__clkbuf_16]

foreach i [$block getInsts] {
  if {[$i getPlacementStatus] eq "PLACED"} { $i setPlacementStatus FIRM }
}

global_route -start_incremental -allow_congestion

set f [open $env(PLAN_TSV) r]
set kclk 0; set ku 0; set ksh 0
while {[gets $f line] >= 0} {
  if {$line eq ""} continue
  set cols [split $line "\t"]
  set act [lindex $cols 0]
  if {$act eq "CLONE_CLK"} {
    lassign $cols _ src_name new_name new_net cx cy cori move_csv
    set src [$block findInst $src_name]
    if {$src eq "NULL"} { error "Missing clock source inst $src_name" }
    set par_net [[$src findITerm A] getNet]
    set old_clk_net [[$src findITerm X] getNet]
    set cb [odb::dbInst_create $block $m_cb16 $new_name]
    set cn [odb::dbNet_create $block $new_net]
    $cn setSigType CLOCK
    foreach it [$cb getITerms] {
      set st [[$it getMTerm] getSigType]
      if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
    }
    $cb setOrient $cori; $cb setLocation $cx $cy; $cb setPlacementStatus FIRM
    [$cb findITerm A] connect $par_net
    [$cb findITerm X] connect $cn
    foreach pin [split $move_csv ","] {
      if {$pin eq ""} continue
      set slash [string last / $pin]
      set inst [$block findInst [string range $pin 0 [expr {$slash - 1}]]]
      if {$inst eq "NULL"} { error "Missing pin inst for CLONE_CLK: $pin" }
      set it [$inst findITerm [string range $pin [expr {$slash + 1}] end]]
      if {$it ne "NULL"} { $it disconnect; $it connect $cn }
    }
    incr kclk
  } elseif {$act eq "UPSIZE"} {
    lassign $cols _ iname mname
    set inst [$block findInst $iname]
    set master [$db findMaster $mname]
    if {$inst eq "NULL" || $master eq "NULL"} { error "Missing UPSIZE target: $iname -> $mname" }
    $inst setPlacementStatus PLACED
    $inst swapMaster $master
    incr ku
  } elseif {$act eq "SHIELD_M4"} {
    lassign $cols _ nn bname dname bx by bori dx dy dori move_csv
    set net [$block findNet $nn]
    if {$net eq "NULL"} { error "Missing net for SHIELD_M4: $nn" }
    set b [odb::dbInst_create $block $m_b16 $bname]
    set sn [odb::dbNet_create $block "${bname}_net"]
    foreach it [$b getITerms] {
      set st [[$it getMTerm] getSigType]
      if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
    }
    $b setOrient $bori; $b setLocation $bx $by; $b setPlacementStatus FIRM
    foreach pin [split $move_csv ","] {
      if {$pin eq ""} continue
      set slash [string last / $pin]
      set inst [$block findInst [string range $pin 0 [expr {$slash - 1}]]]
      if {$inst eq "NULL"} { error "Missing pin inst for SHIELD_M4: $pin" }
      set it [$inst findITerm [string range $pin [expr {$slash + 1}] end]]
      if {$it ne "NULL" && [$it getNet] eq $net} { $it disconnect; $it connect $sn }
    }
    [$b findITerm X] connect $sn
    [$b findITerm A] connect $net
    # Input-side diode right beside buf_16/A
    set d [odb::dbInst_create $block $m_dio $dname]
    foreach it [$d getITerms] {
      set st [[$it getMTerm] getSigType]
      if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
    }
    $d setOrient $dori; $d setLocation $dx $dy; $d setPlacementStatus FIRM
    [$d findITerm DIODE] connect $net
    incr ksh
  }
}
close $f
puts "${tag}_APPLIED clk_clones=$kclk upsizes=$ku shields=$ksh"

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
