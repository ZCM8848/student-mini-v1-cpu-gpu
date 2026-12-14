###############################################################################
# PrimeTime - generate SDF for VCS gate-level SDF simulation (CPU SoC)
###############################################################################
set ROOT "/home/stu3/Desktop/commercial-signoff"
set DBDIR "$ROOT/pdk/db"
set NETLIST "$ROOT/inputs/cpu/cpu_soc_pincmp_v5_final.v"
set SPEF  "$ROOT/inputs/cpu/cpu_soc_pincmp_v5.spef"
set SDC   "$ROOT/inputs/cpu/cpu_soc_pincmp_v5.pt.sdc"
set OUT   "$ROOT/vcs"
file mkdir $OUT
set_app_var sh_continue_on_error true
set_host_options -max_cores 8

set link_path "*"
foreach db [lsort [glob -nocomplain $DBDIR/*.db]] { append link_path " $db" }
read_verilog $NETLIST
current_design cpu_student_mini_physical_top_asic
link_design
read_sdc $SDC
set_propagated_clock [get_clocks core_clock]
read_parasitics -format SPEF $SPEF
update_timing -full

write_sdf -version 3.0 -significant_digits 4 $OUT/cpu_soc_pincmp_v5.sdf
puts "SDF_WRITTEN [file size $OUT/cpu_soc_pincmp_v5.sdf]"
exit
