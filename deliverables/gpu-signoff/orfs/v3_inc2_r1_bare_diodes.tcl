# Round 1 (Bare Single-Diode Pass): Insert strictly 1 local diode_2 (avg ~5um, max <=25um, met1-free!)
# per bare violating pin on DRC=0 5_5_inc2_routed.odb -> incremental DRT -> 5_6_inc2_r1_bare.odb.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work/v3_inc2_r1_bare

set_thread_count 48
read_db $res/5_5_inc2_routed.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_global_routing_layer_adjustment met1-met4 0.0
set_routing_layers -signal met1-met4 -clock met3-met4

puts "R1BARE_BEFORE=[check_antennas]"

set block [ord::get_db_block]
set db [ord::get_db]
set m_dio [$db findMaster sky130_fd_sc_hd__diode_2]
set vdd [$block findNet VDD]
set vss [$block findNet VSS]

global_route -start_incremental -allow_congestion
set f [open $env(PLAN_TSV) r]
set k 0
while {[gets $f line] >= 0} {
  if {$line eq ""} continue
  lassign [split $line "\t"] nn pin cx cy cori ratio dist
  set net [$block findNet $nn]
  if {$net eq "NULL"} continue
  incr k
  set d [odb::dbInst_create $block $m_dio "r1bare_d_${k}"]
  foreach it [$d getITerms] {
    set st [[$it getMTerm] getSigType]
    if {$st eq "POWER"} { $it connect $vdd } elseif {$st eq "GROUND"} { $it connect $vss }
  }
  $d setOrient $cori
  $d setLocation $cx $cy
  $d setPlacementStatus PLACED
  [$d findITerm DIODE] connect $net
}
close $f
puts "R1BARE_INSERTED=$k"

check_placement
global_connect
global_route -end_incremental -allow_congestion

detailed_route \
  -output_drc $wrk/r1bare.drc \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1

set after [check_antennas -report_file $wrk/r1bare.ant]
puts "R1BARE_AFTER=$after"
write_db $res/5_6_inc2_r1_bare.odb
puts "R1BARE_DONE"
