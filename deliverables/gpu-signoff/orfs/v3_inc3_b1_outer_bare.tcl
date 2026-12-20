# Batch 1 on DRC=0 5_7_inc3_routed.odb: insert ONLY ~776 outer-chip bare single diodes (ZERO corridor touches!)
# Uses safe layer adjustments (met1/met2 0.15, met3/met4 0.05) + 48t incremental DRT -> 5_7_inc3_b1.odb.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set res ${_soc_root}/deliverables/gpu-signoff/work/orfs_work/results/sky130hd/gpu_vortex_pincmp/signoff_v3
set wrk ${_soc_root}/deliverables/gpu-signoff/work/v3_inc3_b1

set_thread_count 48
read_db $res/5_7_inc3_routed.odb
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_global_routing_layer_adjustment met1 0.15
set_global_routing_layer_adjustment met2 0.15
set_global_routing_layer_adjustment met3 0.05
set_global_routing_layer_adjustment met4 0.05
set_routing_layers -signal met1-met4 -clock met3-met4

puts "B1_BEFORE=[check_antennas]"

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
  set d [odb::dbInst_create $block $m_dio "i3b1_d_${k}"]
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
puts "B1_INSERTED=$k"

check_placement
global_connect
global_route -end_incremental -allow_congestion

detailed_route \
  -output_drc $wrk/b1.drc \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1

set after [check_antennas -report_file $wrk/b1.ant]
puts "B1_AFTER=$after"
write_db $res/5_7_inc3_b1.odb
puts "B1_DONE"
