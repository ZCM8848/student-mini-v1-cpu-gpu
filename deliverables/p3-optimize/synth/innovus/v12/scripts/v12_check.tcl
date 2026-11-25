# Post-P&R power/connectivity inventory for the 37 macros.
if {[info exists ::env(PROJ)]} {
    set PROJ $::env(PROJ)
} else {
    set PROJ "/home/stu3/Desktop/student-mini-v1-cpu-gpu"
}
set V12 "$PROJ/build/v12-rebuild"
restoreDesign "$V12/work/pnr2.enc.dat" cpu_student_mini_physical_top_asic

foreach n {VDD GND} {
    set p [get_pins -of_objects [get_nets $n]]
    puts "PG_NET_${n}_PINS=[sizeof_collection $p]"
}

set sram [get_cells -hier -filter "ref_name==output_vortex_sp"]
puts "SRAM_MACROS=[sizeof_collection $sram]"
set sram_pg 0
foreach_in_collection c $sram {
    incr sram_pg [sizeof_collection [get_pins -of_objects $c -filter "name =~ *vccd1*"]]
    incr sram_pg [sizeof_collection [get_pins -of_objects $c -filter "name =~ *vssd1*"]]
}
puts "SRAM_PG_PINS=$sram_pg"

set rom [get_cells -hier -filter "ref_name =~ *rom_bank*"]
puts "ROM_MACROS=[sizeof_collection $rom]"
set rom_pg 0
foreach_in_collection c $rom {
    incr rom_pg [sizeof_collection [get_pins -of_objects $c -filter "name =~ *VDD*"]]
    incr rom_pg [sizeof_collection [get_pins -of_objects $c -filter "name =~ *VSS*"]]
}
puts "ROM_PG_PINS=$rom_pg"
puts "CHECK_DONE"
exit
