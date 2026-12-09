/* Closed-loop Full-SoC link script:
 * Code & read-only LUTs live in 50 KiB ROM (0x00000000, 25 x 2 KiB banks);
 * initialized .data, .bss, and stack live in 8 KiB on-chip SRAM (0x10000000).
 * Option A section order keeps baseline P1/P2 hot code & operator_scalar/libgcc
 * contiguously placed before .p3_opt/.rodata.p3_opt.
 */
ENTRY(_start)
MEMORY {
    rom  (rx)  : ORIGIN = 0x00000000, LENGTH = 51200
    sram (rwx) : ORIGIN = 0x10000000, LENGTH = 8192
}
SECTIONS {
    .text : {
        KEEP(*(.text.init))
        *(.text*)
        *(.p3_dispatch*)
        *(.p3_opt*)
    } > rom

    .rodata : {
        *(.rodata*)
        *(.srodata*)
        *(.rodata.p3_opt*)
    } > rom

    . = ALIGN(4);
    _data_load_start = .;

    .data : AT(_data_load_start) {
        . = ALIGN(4);
        _data_start = .;
        *(.data*)
        *(.sdata*)
        . = ALIGN(4);
        _data_end = .;
    } > sram

    .bss (NOLOAD) : {
        . = ALIGN(4);
        _bss_start = .;
        *(.bss*)
        *(.sbss*)
        *(COMMON)
        . = ALIGN(4);
        _bss_end = .;
    } > sram

    . = ORIGIN(sram) + LENGTH(sram);
    _stack_top = .;
}
