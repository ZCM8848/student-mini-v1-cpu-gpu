# Fast observable antenna repair round (40 threads, -verbose 1, -drc_report_iter_step 5).
# Env: IN_ODB, OUT_ODB, OUT_DRC, OUT_ANT, MODE (jumper|both|diode|split|upsize)
set_thread_count 40
read_db $env(IN_ODB)
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set_routing_layers -signal met1-met4 -clock met3-met4

set before [check_antennas]
puts "FAST_ANT_BEFORE $before"
if {$before == 0} {
  write_db $env(OUT_ODB)
  puts "FAST_ANT_ALREADY_ZERO"
  exit 0
}

set mode $env(MODE)
switch -- $mode {
  "jumper" { repair_antennas -allow_congestion -jumper_only }
  "diode"  { repair_antennas -allow_congestion -diode_only }
  "both"   { repair_antennas -allow_congestion }
  default  { error "Unknown MODE $mode" }
}
global_connect
detailed_route \
  -output_drc $env(OUT_DRC) \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1
set after [check_antennas -report_file $env(OUT_ANT)]
puts "FAST_ANT_AFTER $after"
write_db $env(OUT_ODB)
puts "FAST_ANT_ROUND_DONE"
