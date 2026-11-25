# Modified: I$ banks_0 + D$ data_merged adjacent (critical path 3.36m -> 0.84m)
place_macro -macro_name {sram_0_0.storage} -location {100 469.76} -orientation R0
place_macro -macro_name {sram_0_1.storage} -location {940 469.76} -orientation R0
place_macro -macro_name {data_mem_quad0.storage} -location {1780 469.76} -orientation R0
place_macro -macro_name {data_mem_quad1.storage} -location {2620 469.76} -orientation R0
place_macro -macro_name {data_mem_quad2.storage} -location {3460 469.76} -orientation R0
place_macro -macro_name {data_mem_quad3.storage} -location {4300 469.76} -orientation R0
# TOP ROW: banks_0 + data_merged ADJACENT, then tags + regfile
place_macro -macro_name {VexRiscv.IBusCachedPlugin_cache.banks_0.storage} -location {100 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.dataCache_1.ways_0_data_merged.storage} -location {940 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.IBusCachedPlugin_cache.ways_0_tags.storage} -location {1780 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.dataCache_1.ways_0_tags.storage} -location {2620 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.RegFilePlugin_regFile_0.storage} -location {3460 3519.56} -orientation MX
place_macro -macro_name {VexRiscv.RegFilePlugin_regFile_1.storage} -location {4300 3519.56} -orientation MX
set rom_x {400 790 1180 1570 1960}
set rom_y {1481 1871 2261 2651 3041}
for {set i 0} {$i < 25} {incr i} {
    place_macro -macro_name bank_[format %02d $i] \
        -location [list [lindex $rom_x [expr {$i % 5}]] [lindex $rom_y [expr {$i / 5}]]] \
        -orientation R0
}
