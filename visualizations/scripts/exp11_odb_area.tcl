set soc_root [expr {[info exists ::env(SOC_ROOT)] ? $::env(SOC_ROOT) : "."}]
set deliv "$soc_root/deliverables/p3-optimize/synth"
set out_tsv [expr {[info exists ::env(OUT_TSV)] ? $::env(OUT_TSV) : "/tmp/viz_exp11_area.tsv"}]

read_db $deliv/pincmp/build_v5_1r1w/post_signoff_v5.odb
set block [ord::get_db_block]
set dbu [expr {double([$block getDbUnitsPerMicron])}]
set dbu2 [expr {$dbu * $dbu}]

set die [$block getDieArea]
set die_w_um [expr {([$die xMax] - [$die xMin]) / $dbu}]
set die_h_um [expr {([$die yMax] - [$die yMin]) / $dbu}]

array set cnt {}
array set area {}
set dot4_xs {}
set dot4_ys {}

foreach inst [$block getInsts] {
  set iname [$inst getName]
  set mname [[$inst getMaster] getName]
  set bb [$inst getBBox]
  set a_um2 [expr {([$bb getDX] * [$bb getDY]) / $dbu2}]

  if {[string match "vortex_sp_*" $mname]} {
    set cat "sram_macros_12"
  } elseif {[string match "student_mini_cpu_rom_*" $mname]} {
    set cat "rom_macros_25"
  } elseif {[string match "*diode*" $mname]} {
    set cat "antenna_diodes"
  } elseif {[string match "FILLER_*" $iname] || [string match "*__fill*" $mname]} {
    set cat "physical_fillers"
  } elseif {[string match "TAP_*" $iname] || [string match "DECAP_*" $iname] || [string match "*__decap*" $mname] || [string match "*__tap*" $mname]} {
    set cat "physical_decap_tap"
  } elseif {[string match "clk*" $iname] || [string match "qclk*" $iname] || [string match "*__clk*" $mname]} {
    set cat "cts_clock_tree"
  } elseif {[string match "*dot4_inst*" $iname]} {
    set cat "dot4_regs_named"
    lappend dot4_xs [expr {(0.5 * ([$bb xMin] + [$bb xMax])) / $dbu}]
    lappend dot4_ys [expr {(0.5 * ([$bb yMin] + [$bb yMax])) / $dbu}]
  } elseif {[string match "VexRiscv*" $iname] || [string match "tag*" $iname] || [string match "storage*" $iname]} {
    set cat "vexriscv_core"
  } elseif {[string match "accelerator_shell*" $iname] || [string match "litex_*" $iname] || [string match "student_mini_*" $iname] || [string match "build*" $iname] || [string match "rom*" $iname] || [string match "sram*" $iname] || [string match "data*" $iname] || [string match "bank*" $iname]} {
    set cat "soc_periph_dma"
  } elseif {[string match "hold*" $iname] || [string match "load*" $iname] || [string match "max*" $iname] || [string match "input*" $iname] || [string match "output*" $iname] || [string match "fanout*" $iname] || [string match "repeater*" $iname] || [string match "wire*" $iname] || [string match "*__dly*" $mname]} {
    set cat "timing_hold_buffers"
  } else {
    set cat "flattened_comb_logic"
  }

  if {![info exists cnt($cat)]} {
    set cnt($cat) 0
    set area($cat) 0.0
  }
  incr cnt($cat)
  set area($cat) [expr {$area($cat) + $a_um2}]
}

set f [open $out_tsv w]
puts $f "DIE\t$die_w_um\t$die_h_um"
foreach c [lsort [array names cnt]] {
  puts $f [format "CAT\t%s\t%d\t%.3f" $c $cnt($c) $area($c)]
}
set n4 [llength $dot4_xs]
set sx 0.0
set sy 0.0
foreach x $dot4_xs {set sx [expr {$sx + $x}]}
foreach y $dot4_ys {set sy [expr {$sy + $y}]}
if {$n4 > 0} {
  puts $f [format "DOT4_CENTER\t%d\t%.2f\t%.2f" $n4 [expr {$sx / $n4}] [expr {$sy / $n4}]]
}
close $f
puts "WROTE_ODB_AREA $out_tsv"
