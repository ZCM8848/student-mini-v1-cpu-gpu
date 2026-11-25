# DC synthesis for the student-mini CPU SoC, sky130hd, 100 MHz.
# Usage: PROJ=/home/stu3/Desktop/student-mini-v1-cpu-gpu dc_shell -f synth_dc.tcl
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set SRC  "$PROJ/deliverables/p3-optimize/synth/orfs_designs/sky130hd/cpu_soc/src"
set RTL  "$PROJ/build/innovus/rtl"
set PDK  "$PROJ/pdk/sky130A/libs.ref/sky130_fd_sc_hd"
set LIBDB "$PROJ/build/innovus/lib_db"
set OUT  "$PROJ/build/innovus/synth"
file mkdir $OUT

set target_library [glob -nocomplain "$LIBDB/*.db"]
set link_library [concat "*" $target_library]
set search_path [list . $SRC $RTL]

set_app_var hdlin_enable_hier_map true
analyze -format sverilog [list \
    "$RTL/soc_macro.v" \
    "$RTL/VexRiscv_macro.v" \
    "$RTL/p3_dot4.v" \
    "$RTL/vortex_sp_wrapper.v" \
    "$SRC/accelerator_shell.sv" \
    "$SRC/course_csr.sv" \
    "$SRC/litex_descriptor_engine.sv" \
    "$SRC/litex_wishbone_csr_bridge.sv" \
    "$SRC/litex_native_dma_bridge.sv" ]

elaborate cpu_student_mini_physical_top_asic
link

# 100 MHz, 2 ns I/O budget, 100 ps clock uncertainty.
create_clock -name clk -period 10.0 [get_ports sys_clk]
set_clock_uncertainty 0.1 [get_clocks clk]
set_input_delay  2.0 -clock clk [remove_from_collection [all_inputs] [get_ports sys_clk]]
set_output_delay 2.0 -clock clk [all_outputs]

# Keep hierarchy so macro instance paths stay readable for placement.
set_ungroup [get_designs *] false
set_host_options -max_cores 8

compile_ultra

write -format verilog -hierarchy -output "$OUT/soc_mapped.v"
write_sdc "$OUT/soc_mapped.sdc"
redirect "$OUT/timing.rpt" { report_timing -max_paths 30 }
redirect "$OUT/qor.rpt"    { report_qor }
redirect "$OUT/area.rpt"   { report_area }
exit
