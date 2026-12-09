# 48-thread Incremental Detailed Route on collision-ripped ODB -> DRC=0 + Antenna Check.
# Env: IN_ODB, OUT_ODB, OUT_DRC, OUT_ANT, TAG
set_thread_count 48
read_db $env(IN_ODB)
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
global_connect
set_routing_layers -signal met1-met4 -clock met3-met4

detailed_route \
  -output_drc $env(OUT_DRC) \
  -drc_report_iter_step 5 \
  -droute_end_iter 64 \
  -verbose 1

set ant_after [check_antennas -report_file $env(OUT_ANT)]
puts "$env(TAG)_ANT_AFTER $ant_after"
write_db $env(OUT_ODB)
puts "$env(TAG)_DRT_DONE"
