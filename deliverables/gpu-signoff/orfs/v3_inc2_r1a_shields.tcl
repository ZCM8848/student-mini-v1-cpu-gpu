# Round 1A: Insert ONLY the ~825 met1-wire-free buf_12/buf_16 shields for high-ratio (>2300 / already-dioded) pins
# on DRC=0 5_5_inc2_routed.odb -> incremental DRT -> 5_6_inc2_r1a_shielded.odb (DRC=0, zero >2773 diode piles!).
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work/v3_inc2_r1a

set_thread_count 48
read_db $res/5_5_inc2_routed.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_global_routing_layer_adjustment met1-met4 0.0
set_routing_layers -signal met1-met4 -clock met3-met4

set before [check_antennas]
puts "R1A_ANT_BEFORE $before"

set block [ord::get_db_block]
set db [ord::get_db]
set vdd [$block findNet VDD]
set vss [$block findNet VSS]

global_route -start_incremental -allow_congestion
set f [open $env(PLAN_TSV) r]
set k 0
while {[gets $f line] >= 0} {
  if {$line eq ""} continue
  lassign [split $line "\t"] nn pin mname cx cy cori ratio dist
  set net [$block findNet $nn]
  set slash [string last / $pin]
  if {$net eq "NULL" || $slash < 0} continue
  set inst [$block findInst [string range $pin 0 [expr {$slash - 1}]]]
  if {$inst eq "NULL"} continue
  set load [$inst findITerm [string range $pin [expr {$slash + 1}] end]]
  if {$load eq "NULL" || [$load getNet] ne $net} continue
  set master [$db findMaster $mname]
  if {$master eq "NULL"} continue

  incr k
  set b [odb::dbInst_create $block $master "r1a_sh_b${k}"]
  set nnet [odb::dbNet_create $block "r1a_sh_n${k}"]
  foreach it [$b getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
  }
  $b setOrient $cori
  $b setLocation $cx $cy
  $b setPlacementStatus PLACED
  $load disconnect
  $load connect $nnet
  [$b findITerm X] connect $nnet
  [$b findITerm A] connect $net
}
close $f
puts "R1A_INSERTED_SHIELDS $k"

check_placement
global_connect
global_route -end_incremental -allow_congestion

detailed_route \
  -output_drc $wrk/r1a.drc \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1

set after [check_antennas -report_file $wrk/r1a.ant]
puts "R1A_ANT_AFTER $after"
write_db $res/5_6_inc2_r1a_shielded.odb
puts "R1A_DONE"
