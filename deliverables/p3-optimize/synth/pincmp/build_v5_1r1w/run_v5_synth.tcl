yosys -import

set repo_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : [file normalize [file join [file dirname [info script]] .. .. .. .. ..]]}]
set orfs [expr {[info exists ::env(ORFS_FLOW)] ? $::env(ORFS_FLOW) : "/home/soclab/src/orfs-clean-aabf2a/flow"}]
set plat $orfs/platforms/sky130hd
set p3_dir $repo_root/deliverables/p3-optimize
set mac  $p3_dir/synth/macros
set src  $p3_dir/synth/orfs_designs/sky130hd/cpu_soc_pincmp/src
set shrd $repo_root/source/student-mini-v1-cpu-gpu/sources/shared/rtl
set v5   [file normalize [file dirname [info script]]]

set kstone $orfs/platforms/common/lcu_kogge_stone.v
set addmap $orfs/platforms/sky130hd/cells_adders_hd.v
set latmap $orfs/platforms/sky130hd/cells_latch_hd.v
set constr $v5/abc.constr

set lib_std  $plat/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
set lib_sram $repo_root/deliverables/gpu-signoff/openram/staged/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4_TT_1p8V_25C.lib

set slang_args [list -D SYNTHESIS --keep-hierarchy --compat=vcs --ignore-assertions \
    --top cpu_student_mini_physical_top_asic \
    --blackboxed-module vortex_sp_32x1024_w4]
for {set i 0} {$i < 25} {incr i} {
    lappend slang_args --blackboxed-module [format "student_mini_cpu_rom_bank_%02d" $i]
}
lappend slang_args \
    $v5/soc_macro_v5.v \
    $src/VexRiscv_macro.v \
    $src/p3_dot4.v \
    $src/accelerator_shell.sv \
    $src/course_csr.sv \
    $src/litex_descriptor_engine.sv \
    $src/litex_native_dma_bridge.sv \
    $shrd/student_mini_native_dma_bridge.sv \
    $src/litex_wishbone_csr_bridge.sv \
    $mac/vortex_sp_32x1024_w4_bb.v \
    $mac/rom_bank_blackboxes.v

read_slang {*}$slang_args
setattr -unset init

hierarchy -check -top cpu_student_mini_physical_top_asic
select p3_dot4*
setattr -mod -set keep_hierarchy 1
select -clear
synth -flatten -run :fine -extra-map $kstone
synth -top cpu_student_mini_physical_top_asic -run fine: -noabc -extra-map $kstone
chformal -remove
delete t:\$print
renames -wire
opt -purge

extract_fa cpu_student_mini_physical_top_asic
techmap -map $addmap cpu_student_mini_physical_top_asic
techmap cpu_student_mini_physical_top_asic
select p3_dot4*
setattr -mod -unset keep_hierarchy
select -clear
flatten
opt -fast -purge

dfflegalize -cell \$_DLATCH_P_ x -cell \$_DLATCH_N_ x {t:$_DLATCH_*}
techmap -map $latmap

read_liberty -lib $lib_std
read_liberty -lib $lib_sram
for {set i 0} {$i < 25} {incr i} {
    read_liberty -lib [format "%s/rom_banks/student_mini_cpu_rom_bank_%02d_typ.lib" $mac $i]
}

set abc_dont_use [list \
  -dont_use sky130_fd_sc_hd__probe_p_8 -dont_use sky130_fd_sc_hd__probec_p_8 \
  -dont_use sky130_fd_sc_hd__lpflow_bleeder_1 \
  -dont_use sky130_fd_sc_hd__lpflow_clkbufkapwr_1 -dont_use sky130_fd_sc_hd__lpflow_clkbufkapwr_2 \
  -dont_use sky130_fd_sc_hd__lpflow_clkbufkapwr_4 -dont_use sky130_fd_sc_hd__lpflow_clkbufkapwr_8 \
  -dont_use sky130_fd_sc_hd__lpflow_clkbufkapwr_16 \
  -dont_use sky130_fd_sc_hd__lpflow_clkinvkapwr_1 -dont_use sky130_fd_sc_hd__lpflow_clkinvkapwr_2 \
  -dont_use sky130_fd_sc_hd__lpflow_clkinvkapwr_4 -dont_use sky130_fd_sc_hd__lpflow_clkinvkapwr_8 \
  -dont_use sky130_fd_sc_hd__lpflow_clkinvkapwr_16 \
  -dont_use sky130_fd_sc_hd__lpflow_decapkapwr_3 -dont_use sky130_fd_sc_hd__lpflow_decapkapwr_4 \
  -dont_use sky130_fd_sc_hd__lpflow_decapkapwr_6 -dont_use sky130_fd_sc_hd__lpflow_decapkapwr_8 \
  -dont_use sky130_fd_sc_hd__lpflow_decapkapwr_12 \
  -dont_use sky130_fd_sc_hd__lpflow_inputiso0n_1 -dont_use sky130_fd_sc_hd__lpflow_inputiso0p_1 \
  -dont_use sky130_fd_sc_hd__lpflow_inputiso1n_1 -dont_use sky130_fd_sc_hd__lpflow_inputiso1p_1 \
  -dont_use sky130_fd_sc_hd__lpflow_inputisolatch_1 \
  -dont_use sky130_fd_sc_hd__lpflow_isobufsrc_1 -dont_use sky130_fd_sc_hd__lpflow_isobufsrc_2 \
  -dont_use sky130_fd_sc_hd__lpflow_isobufsrc_4 -dont_use sky130_fd_sc_hd__lpflow_isobufsrc_8 \
  -dont_use sky130_fd_sc_hd__lpflow_isobufsrc_16 -dont_use sky130_fd_sc_hd__lpflow_isobufsrckapwr_16 \
  -dont_use sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_4 \
  -dont_use sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_1 \
  -dont_use sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_2 \
  -dont_use sky130_fd_sc_hd__lpflow_lsbuf_lh_hl_isowell_tap_4]

dfflibmap -liberty $lib_std {*}$abc_dont_use
opt
setundef -zero
abc -script $orfs/scripts/abc_speed.script -liberty $lib_std {*}$abc_dont_use -constr $constr -D 8000
splitnets -ports
opt_clean -purge
hilomap -singleton -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO
insbuf -buf sky130_fd_sc_hd__buf_1 A X
stat -liberty $lib_std
write_verilog -noattr -noexpr $v5/soc_pincmp_v5_mapped.v
