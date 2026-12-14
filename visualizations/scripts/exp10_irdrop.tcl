set soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : "."}]
set deliv "$soc_root/deliverables/p3-optimize/synth"
set plat [expr {[info exists ::env(PLAT_DIR)] ? $::env(PLAT_DIR) : "/home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd"}]
set out_dir [expr {[info exists ::env(OUT_DIR)] ? $::env(OUT_DIR) : "/tmp/viz_exp10"}]

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $deliv/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty [format "%s/macros/rom_banks/student_mini_cpu_rom_bank_%02d_typ.lib" $deliv $i]
}
read_db $deliv/pincmp/build_v5_1r1w/post_signoff_v5.odb
read_sdc $deliv/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.sdc
read_spef $deliv/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.spef

set_pdnsim_net_voltage -net VDD -voltage 1.8
set_pdnsim_net_voltage -net VSS -voltage 0.0

puts "=== CASE1_VDD_FULL ==="
analyze_power_grid -net VDD -voltage_file $out_dir/vdd_c4.csv -enable_em -em_outfile $out_dir/vdd_c4_em.csv

puts "=== CASE2_VDD_WIREBOND_8PAD ==="
analyze_power_grid -net VDD -vsrc $out_dir/vdd_wirebond_8pad.vsrc -voltage_file $out_dir/vdd_wb.csv -enable_em -em_outfile $out_dir/vdd_wb_em.csv

puts "=== CASE3_VSS_FULL ==="
analyze_power_grid -net VSS -voltage_file $out_dir/vss_c4.csv

puts "EXP10_IRDROP_DONE"
