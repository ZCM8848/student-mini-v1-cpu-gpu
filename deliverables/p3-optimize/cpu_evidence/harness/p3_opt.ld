/* Option A + inline fast dispatch link script:
 * Keeps baseline_scalar.o, operator_scalar.o, and libgcc packed at low addresses
 * matching fw_a0, and places .p3_opt / .rodata.p3_opt afterwards. */
ENTRY(_start)
MEMORY { ram (rwx) : ORIGIN = 0x0, LENGTH = 1M }
SECTIONS {
    . = 0x0;
    .text : {
        KEEP(*(.text.init))
        *(EXCLUDE_FILE(*baseline_scalar.o *operator_scalar.o *libgcc.a:*) .text*)
        . = MAX(., 0x01bc);
        *baseline_scalar.o(.text*)
        *(.text*)
        *(.p3_dispatch*)
        *(.p3_opt*)
    } > ram
    .rodata : {
        *(.rodata*)
        *(.srodata*)
        *(.rodata.p3_opt*)
    } > ram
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
