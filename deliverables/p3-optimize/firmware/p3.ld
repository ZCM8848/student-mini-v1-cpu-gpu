/* Bare-metal link script: everything in a single 1 MiB SRAM at 0x0.
 * _start (reset vector) is placed first at 0x0. */
ENTRY(_start)
MEMORY { ram (rwx) : ORIGIN = 0x0, LENGTH = 1M }
SECTIONS {
    . = 0x0;
    .text : {
        KEEP(*(.text.init))
        *(.text*)
    } > ram
    .rodata : { *(.rodata*) *(.srodata*) } > ram
    .data : { *(.data*) *(.sdata*) } > ram
    . = ALIGN(4);
    _bss_start = .;
    .bss : { *(.bss*) *(.sbss*) *(COMMON) } > ram
    _bss_end = .;
    . = ALIGN(16);
    _heap_start = .;
    . += 0x10000;
    _stack_top = .;
}
