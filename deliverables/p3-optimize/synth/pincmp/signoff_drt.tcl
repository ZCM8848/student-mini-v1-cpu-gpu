# Detailed routing in a fresh OpenROAD process (no liberty/STA overhead).
# Env: SIGNOFF_ODB, SIGNOFF_OUT, SIGNOFF_DRC, SIGNOFF_MAZE, SIGNOFF_ANT
set_thread_count 32
read_db $env(SIGNOFF_ODB)
if {![grt::have_routes]} { error "no global routing guides in $env(SIGNOFF_ODB)" }
set_routing_layers -signal met1-met5 -clock met3-met5
detailed_route -output_drc $env(SIGNOFF_DRC) -output_maze $env(SIGNOFF_MAZE) \
  -drc_report_iter_step 5 -droute_end_iter 64 -verbose 1
set ant [check_antennas -report_file $env(SIGNOFF_ANT)]
puts "SIGNOFF_DRT_ANTENNA_NETS $ant"
write_db $env(SIGNOFF_OUT)
puts "SIGNOFF_DRT_COMPLETE"
