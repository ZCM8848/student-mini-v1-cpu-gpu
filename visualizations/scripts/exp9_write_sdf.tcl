# Export post-route full-chip SDF from post_signoff_v5.odb + OpenRCX SPEF
# Writes to OUT_SDF (env, default /tmp/cpu_v5_signoff.sdf) so deliverables/ remains clean.
set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set p3_dir    $repo_root/deliverables/p3-optimize
set mac       $p3_dir/synth/macros
set sram_dir  $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4
set build_dir $p3_dir/synth/pincmp/build_v5_1r1w
set out_sdf   [expr {[info exists ::env(OUT_SDF)] ? $::env(OUT_SDF) : "/tmp/cpu_v5_signoff.sdf"}]

set_thread_count 32
read_liberty $orfs_flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $sram_dir/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}
read_db $build_dir/post_signoff_v5.odb
read_sdc $build_dir/cpu_soc_pincmp_v5.sdc
set_propagated_clock [all_clocks]
read_spef $build_dir/cpu_soc_pincmp_v5.spef

write_sdf -corner default $out_sdf
puts "WROTE_SDF $out_sdf"
exit 0
