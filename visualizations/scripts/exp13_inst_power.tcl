set soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : "."}]
set deliv "$soc_root/deliverables/p3-optimize/synth"
set plat [expr {[info exists ::env(PLAT_DIR)] ? $::env(PLAT_DIR) : "/home/soclab/src/orfs-clean-aabf2a/flow/platforms/sky130hd"}]
set out_tsv [expr {[info exists ::env(OUT_TSV)] ? $::env(OUT_TSV) : "/tmp/viz_exp13_power.tsv"}]

read_liberty $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $deliv/openram/output_vortex_sp_TT_1p8V_25C.lib
for {set i 0} {$i < 25} {incr i} {
  read_liberty [format "%s/macros/rom_banks/student_mini_cpu_rom_bank_%02d_typ.lib" $deliv $i]
}
read_db $deliv/pincmp/build_v5_1r1w/post_signoff_v5.odb
read_sdc $deliv/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.sdc
read_spef $deliv/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.spef

set block [ord::get_db_block]
set dbu [expr {double([$block getDbUnitsPerMicron])}]
set sc [sta::cmd_scene]

set f [open $out_tsv w]
puts $f "inst\tmaster\tx1_um\ty1_um\tx2_um\ty2_um\tint_w\tsw_w\tleak_w\ttot_w"
foreach c [get_cells *] {
  set iname [get_full_name $c]
  set inst [$block findInst $iname]
  if {$inst eq "NULL"} {
    continue
  }
  set mname [[$inst getMaster] getName]
  set bb [$inst getBBox]
  set x1 [expr {[$bb xMin] / $dbu}]
  set y1 [expr {[$bb yMin] / $dbu}]
  set x2 [expr {[$bb xMax] / $dbu}]
  set y2 [expr {[$bb yMax] / $dbu}]
  set p [sta::instance_power $c $sc]
  puts $f [format "%s\t%s\t%.3f\t%.3f\t%.3f\t%.3f\t%.6e\t%.6e\t%.6e\t%.6e" $iname $mname $x1 $y1 $x2 $y2 [lindex $p 0] [lindex $p 1] [lindex $p 2] [lindex $p 3]]
}
close $f
puts "WROTE_INST_POWER $out_tsv"
