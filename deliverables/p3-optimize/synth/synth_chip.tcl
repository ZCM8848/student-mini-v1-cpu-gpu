# ORFS-compatible synth for chip_top with memory_libmap to vortex_sp macro.
# Mirrors ORFS synth.tcl's cleanup (chformal, splitnets, hilomap, write_verilog
# -nohex -nodec) so OpenROAD read_verilog accepts the output.
set _soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] ../../..]]}]
set _orfs_flow [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set mac ${_soc_root}/deliverables/p3-optimize/synth/macros
set lib [expr {[info exists ::env(SKY130_LIB)] ? $::env(SKY130_LIB) : "${_orfs_flow}/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"}]
set out ${_soc_root}/deliverables/p3-optimize/synth/chip-top-build

read_verilog ${_soc_root}/deliverables/p3-optimize/synth/chip_top.v
read_verilog ${_soc_root}/deliverables/p3-optimize/synth/p3_dot4.v
read_verilog ${_soc_root}/source/student-mini-v1-cpu-gpu/sources/build/vexriscv-profiles/VexRiscv_Full_4k.v
read_verilog $mac/vortex_sp_32x1024_w4_bb.v
hierarchy -top chip_top
proc
opt
memory -nomap
memory_libmap -lib $mac/vortex_sp_memlib.txt
opt -full
read_verilog $mac/vortex_sp_techmap.v
techmap
chformal -remove
synth -top chip_top -run fine: -noabc
abc -liberty $lib -dff
dfflibmap -liberty $lib
setundef -zero
splitnets
opt_clean -purge
hilomap -singleton -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO
tee -o $out/synth_check.txt check
tee -o $out/synth_stat.txt stat
write_verilog -nohex -nodec $out/chip_top_synth.v
