# Full-chip CPU vectorless sign-off power on the SIGNED-OFF pincmp signoff_v4 build.
# (Does NOT touch run_base_vectorless_power.tcl or run_v5_power.tcl.)
# Target: synth/pincmp/build/  (cpu_soc_pincmp, signoff_v4, ALL PASS)
# Boundary: full CPU die = mapped VexRiscv SoC top (std cells) + 12 OpenRAM SRAM macros + 25 ROM-bank hard macros
# Corner: sky130_fd_sc_hd__tt_025C_1v80, 100 MHz, 0 false_path (clean sign-off SDC)
set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. .. .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat      $orfs_flow/platforms/sky130hd
set p3_dir    $repo_root/deliverables/p3-optimize
set mac       $p3_dir/synth/macros
set sram_dir  $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4
set build_dir $p3_dir/synth/pincmp/build

set_thread_count 32

# Liberty (std cells + cleaned SRAM + 25 ROM banks)
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $p3_dir/cpu_evidence/harness/power_libs/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

# Load the signed-off full-chip OpenROAD DB (design + placement + routing + parasitics)
read_db $build_dir/post_signoff_final.odb
# Re-affirm the clean sign-off SDC + final SPEF from the signoff_v4 build
read_sdc $build_dir/cpu_soc_pincmp.sdc
set_propagated_clock [all_clocks]
read_spef $build_dir/cpu_soc_pincmp.spef

puts "=== PINCMP_V4_VECTORLESS_POWER_START ==="
report_power -corner default
report_power -corner default -digits 6
puts "=== PINCMP_V4_VECTORLESS_POWER_END ==="
puts "PINCMP_V4_VECTORLESS_COMPLETE"
