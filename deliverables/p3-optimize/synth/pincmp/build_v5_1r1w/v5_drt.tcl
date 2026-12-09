# Fresh-process 64-thread Detailed Route (no Liberty/STA overhead)
set build_dir /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/pincmp/build_v5_1r1w
set_thread_count 64
read_db $env(IN_ODB)
if {![grt::have_routes]} { error "no global routing guides in $env(IN_ODB)" }
set_routing_layers -signal met1-met5 -clock met3-met5
detailed_route -output_drc $env(OUT_DRC) -droute_end_iter 64 -drc_report_iter_step 5 -verbose 1
set ant [check_antennas -report_file $env(OUT_ANT)]
puts "V5_DRT_ANTENNA_NETS=$ant"
write_db $env(OUT_ODB)
puts "V5_DRT_COMPLETE"
