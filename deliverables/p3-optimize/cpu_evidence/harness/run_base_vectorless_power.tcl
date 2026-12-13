# Baseline Vectorless Power (source physical/cpu/top/6_final.v + .spef + .sdc)
set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. .. .. ..]]}]
set orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat      $orfs_flow/platforms/sky130hd
set p3_dir    $repo_root/deliverables/p3-optimize
set mac       $p3_dir/synth/macros
set sram_dir  $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4
set base_dir  $p3_dir/cpu_evidence/scratch/base_gate
set src_cpu   $repo_root/source/student-mini-v1-cpu-gpu/physical/cpu/top

set_thread_count 4
read_lef $plat/lef/sky130_fd_sc_hd.tlef
read_lef $plat/lef/sky130_fd_sc_hd_merged.lef
read_lef $sram_dir/vortex_sp_32x1024_w4.lef
for {set i 0} {$i < 25} {incr i} {
  read_lef $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i].lef
}
read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $p3_dir/cpu_evidence/harness/power_libs/vortex_sp_32x1024_w4_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty $mac/rom_banks/student_mini_cpu_rom_bank_[format %02d $i]_typ.lib
}

file mkdir $base_dir
if {![file exists $base_dir/6_final.v]} {
  exec gzip -dc $src_cpu/6_final.v.gz > $base_dir/6_final.v
}
if {![file exists $base_dir/6_final.spef]} {
  exec gzip -dc $src_cpu/6_final.spef.gz > $base_dir/6_final.spef
}

read_verilog $base_dir/6_final.v
link_design cpu_student_mini_physical_top_asic
read_sdc $src_cpu/6_final.sdc
set_propagated_clock [all_clocks]
read_spef $base_dir/6_final.spef

puts "=== BASELINE_VECTORLESS_POWER ==="
report_power -corner default
puts "BASE_VECTORLESS_COMPLETE"
