# Golden macro placement for pin-compatible CPU SoC (5200x4600 um die, 37 macros).
# Geometry rules:
# - Bottom 318 pins sit at x=[2117.2, 3235.9], y=0.24 -> completely unobstructed DFI corridor x=[2040, 3290].
# - output_vortex_sp (808.845 x 351.29 um) has main pins on bottom edge (y=0) and clk0/csb0/web0 on left edge (x=0):
#   * R0:   main pins bottom, clk0 left
#   * MX:   main pins top,    clk0 left
#   * MY:   main pins bottom, clk0 right
#   * R180: main pins top,    clk0 right
# - Every SRAM is oriented so its data/addr pins face the logic corridor and its clk0 faces inward.
# - All coordinates snapped to unithd site grid (x = k*0.46, y = m*2.72).

# 4 data_mem_quad macros flanking the unobstructed bottom DFI corridor (near dfi_p0_wrdata x=[2738,2901], y=0.24)
# Note: dout0[25..31] sit on the right half/edge (x=654..809) of output_vortex_sp in R0/MX,
# so left flank uses MX/R0 (dout0[25..31] face RIGHT into DFI corridor) and right flank uses R180/MY
# (dout0[25..31] face LEFT into DFI corridor, clk0 faces RIGHT toward sys_clk at x=5199.6).
# Left flank: x=[1260.40, 2069.245] -> 48 um clear of leftmost bottom pin x=2117.2
# GCell-aligned y: quad0 top=579.77 (97.5% open GCell), quad1 bot=826.88 (83.8% open GCell)
place_macro -macro_name {data_mem_quad0.storage} -location {1260.40 228.48} -orientation MX
place_macro -macro_name {data_mem_quad1.storage} -location {1260.40 826.88} -orientation R0

# Right flank: x=[3279.80, 4088.645] -> 44 um clear of rightmost bottom pin x=3235.9
place_macro -macro_name {data_mem_quad2.storage} -location {3279.80 228.48} -orientation R180
place_macro -macro_name {data_mem_quad3.storage} -location {3279.80 826.88} -orientation MY

# 2 system SRAM macros on right flank facing the central Wishbone/CPU logic band
place_macro -macro_name {sram_0_0.storage} -location {4250.40 1659.20} -orientation MX
place_macro -macro_name {sram_0_1.storage} -location {4250.40 2366.40} -orientation R0

# 6 VexRiscv SRAM macros tightly grouped above central CPU+dot16 logic band, all R0 (pins facing DOWN into core)
# Row 1 (closest to CPU core: RegFile 0/1 + DCache data), y=3448.96 (84.9% open GCell, top 3800.25)
place_macro -macro_name {VexRiscv.RegFilePlugin_regFile_0.storage}       -location {2119.68 3448.96} -orientation R0
place_macro -macro_name {VexRiscv.RegFilePlugin_regFile_1.storage}       -location {3059.92 3448.96} -orientation R0
place_macro -macro_name {VexRiscv.dataCache_1.ways_0_data_merged.storage} -location {4000.16 3448.96} -orientation R0

# Row 2 (ICache bank/tags + DCache tags), y=4028.32 (81.4% open GCell, top 4379.61 < 4580)
place_macro -macro_name {VexRiscv.IBusCachedPlugin_cache.banks_0.storage}     -location {2119.68 4028.32} -orientation R0
place_macro -macro_name {VexRiscv.IBusCachedPlugin_cache.ways_0_tags.storage} -location {3059.92 4028.32} -orientation R0
place_macro -macro_name {VexRiscv.dataCache_1.ways_0_tags.storage}            -location {4000.16 4028.32} -orientation R0

# 25 hardened ROM banks (300 x 300 um, pins on bottom edge) in a 5x5 cluster on the left of the central logic band
# x: 160.08..1980.40 (gap 80 um), y: 1479.68..3298.88 (gap 80 um, >225 um above data_mem_quad1 top=1254.33)
set rom_x {160.08 540.04 920.00 1300.42 1680.38}
set rom_y {1479.68 1860.48 2241.28 2622.08 3002.88}
for {set i 0} {$i < 25} {incr i} {
    place_macro -macro_name bank_[format %02d $i] \
        -location [list [lindex $rom_x [expr {$i % 5}]] [lindex $rom_y [expr {$i / 5}]]] \
        -orientation R0
}
