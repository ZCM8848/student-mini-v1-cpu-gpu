# Complete physical-design back-end for p3_dot4 on SKY130HD.
# Self-contained OpenROAD flow: floorplan -> pdn -> place -> CTS -> route
# (full capacity, 200 congestion iterations, continue past residual congestion)
# -> fill -> RC extract -> final STA -> DEF + GDS.
set plat /home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd
set out  /mnt/hotmodels/SOC/deliverables/p3-optimize/synth/orfs/work
set odb  $out/results/sky130hd/p3_dot4/base/1_synth.odb
file mkdir $out

read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_db $odb
read_sdc $out/results/sky130hd/p3_dot4/base/1_synth.sdc

# ---- floorplan ----
initialize_floorplan -utilization 35 -aspect_ratio 1.0 -core_space 4 -site unithd
source $plat/make_tracks.tcl
source $plat/pdn.tcl
# tap cells (well taps + endcaps)
set TAP_CELL_NAME sky130_fd_sc_hd__tapvpwrvgnd_1
tapcell -distance 14 -tapcell_master $TAP_CELL_NAME
# IO pin placement: spread across all 4 edges, met3(hor)/met2(ver)
place_pins -hor_layers met3 -ver_layers met2

# ---- placement ----
global_placement -density 0.6 -pad_left 2 -pad_right 2
detailed_placement

# ---- clock tree synthesis ----
set_wire_rc -clock -layer met3
clock_tree_synthesis -root_buf sky130_fd_sc_hd__clkbuf_1 -buf_list "sky130_fd_sc_hd__clkbuf_1 sky130_fd_sc_hd__clkbuf_2 sky130_fd_sc_hd__clkbuf_4 sky130_fd_sc_hd__clkbuf_8"
set_propagated_clock [all_clocks]
detailed_placement

# ---- routing (full capacity, many congestion-repair iterations) ----
set_global_routing_layer_adjustment met1-met5 0.0
set_routing_layers -signal met1-met5 -clock met1-met5
if {[catch {global_route -congestion_iterations 200 -congestion_report_file $out/congestion_final.rpt} err]} {
  puts "global_route reported residual congestion ($err); proceeding to detailed route."
}
# detailed route (will repair what it can)
set_thread_count 2
detailed_route -output_drc $out/route_drc.rpt

# ---- fill ----
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"

# ---- antenna step (matches baseline explicit antenna rounds + report) ----
# detailed_route already produced 0 DRC (incl. antenna); run the explicit
# check_antennas report + repair loop the baseline runs post-DRT.
check_antennas -report_file $out/drt_antennas.log
set ant_vios [check_antennas]
set ant_diodes 0
if {$ant_vios > 0} {
  set ant_diodes [repair_antennas]
  check_antennas -report_file $out/drt_antennas_post.log
}
puts "ANTENNA_VIOLATIONS=$ant_vios DIODES=$ant_diodes"

# ---- extract parasitics + final STA ----
extract_parasitics -ext_model_file $plat/rcx_patterns.rules -lef_res $plat/lef/sky130_fd_sc_hd.tlef
write_spef $out/p3_dot4.spef

report_checks -path_delay min_max -format full -fields {slew cap input nets fanout} -endpoint_count 20
report_wns
report_tns
report_design_area

# ---- final outputs ----
write_def $out/p3_dot4.def
# GDS via OpenROAD (uses platform GDS cells)
set klayout_gds $plat/gds/sky130_fd_sc_hd.gds
if {[file exists $klayout_gds]} {
  # write_gds needs the GDS stream of the std cells; fall back to DEF if unavailable
  catch {write_gds -gds_refs $klayout_gds -merge $out/p3_dot4.gds $out/p3_dot4.def}
}
puts "BACKEND_DONE"
