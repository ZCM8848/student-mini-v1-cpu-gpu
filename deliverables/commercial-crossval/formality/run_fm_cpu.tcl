###############################################################################
# Formality gate-vs-gate equivalence - CPU SoC
# Golden (reference)  : soc_pincmp_v5_mapped.v  (post-synthesis, pre-route)
# Revised (impl)      : cpu_soc_pincmp_v5_final.v (post-route + ECO + antenna)
# Proves P&R / v5_qclk_eco / m2sPipe bypass / antenna repair preserved logic
###############################################################################
set ROOT "/home/stu3/Desktop/commercial-signoff"
set DBDIR "$ROOT/pdk/db"
set MAPPED "$ROOT/inputs/cpu/soc_pincmp_v5_mapped.v"
set FINAL  "$ROOT/inputs/cpu/cpu_soc_pincmp_v5_final.v"
set OUT    "$ROOT/formality"
file mkdir $OUT
set_app_var sh_continue_on_error true
# ignore power/ground pins (avoids spurious VDD/VSS compare-point failures on macros)
catch { set_app_var hdlin_ignore_pg_pins true }
catch { set_app_var verification_ignore_pg_pins true }
catch { set_app_var svf_ignore_pg_pins true }

# cell libraries (shared by both netlists)
foreach db [lsort [glob -nocomplain $DBDIR/*.db]] { read_db $db }

read_verilog -r $MAPPED
set_top r:/WORK/cpu_student_mini_physical_top_asic
read_verilog -i $FINAL
set_top i:/WORK/cpu_student_mini_physical_top_asic

match
redirect $OUT/match.rpt { report_match }
puts "MATCH_DONE"

set result [verify]
puts "VERIFY_RESULT=$result"
redirect $OUT/verify.rpt { report_verify -summary }
exit
