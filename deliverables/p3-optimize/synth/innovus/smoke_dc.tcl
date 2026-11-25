# DC synthesis smoke test: analyze + elaborate + link only, no compile.
# Run:  dc_shell -f smoke_dc.tcl
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set SRC  "$PROJ/deliverables/p3-optimize/synth/orfs_designs/sky130hd/cpu_soc/src"
set RTL  "$PROJ/build/innovus/rtl"
set PDK  "$PROJ/pdk/sky130A/libs.ref/sky130_fd_sc_hd"
set LIBDB "$PROJ/build/innovus/lib_db"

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
report_area
report_timing -max_paths 5
exit
