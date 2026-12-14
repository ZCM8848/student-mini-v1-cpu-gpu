set ROOT "/home/stu3/Desktop/commercial-signoff"
set DBDIR "$ROOT/pdk/db"
set NETLIST "$ROOT/inputs/gpu/gpu_vortex_pincmp_final.v"
set SPEF  "$ROOT/inputs/gpu/gpu_vortex_pincmp.spef"
set SDC   "$ROOT/inputs/gpu/gpu_vortex_pincmp.pt.sdc"
set OUT   "$ROOT/vcs"
file mkdir $OUT
set_app_var sh_continue_on_error true
set_host_options -max_cores 8
set link_path "*"
foreach db [lsort [glob -nocomplain $DBDIR/*.db]] { append link_path " $db" }
read_verilog $NETLIST
current_design vortex_physical_top
link_design
read_sdc $SDC
set_propagated_clock [get_clocks core_clock]
read_parasitics -format SPEF $SPEF
update_timing -full
write_sdf -version 3.0 -significant_digits 4 $OUT/gpu_vortex_pincmp.sdf
puts "SDF_WRITTEN_GPU [file size $OUT/gpu_vortex_pincmp.sdf]"
exit
