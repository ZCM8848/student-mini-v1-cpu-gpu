ENTRY(_start)
MEMORY {
  ROM  (rx)  : ORIGIN = 0x00000000, LENGTH = 48K
  SRAM (rwx) : ORIGIN = 0x10000000, LENGTH = 8K
}
SECTIONS {
  .text : {
    *(.text.start)
    *(.text*)
    *(.rodata*)
  } > ROM
  .data : {
    _sdata = .;
    *(.data*)
    _edata = .;
  } > SRAM AT > ROM
  _sidata = LOADADDR(.data);
  .bss (NOLOAD) : {
    _sbss = .;
    *(.bss*)
    *(COMMON)
    _ebss = .;
  } > SRAM
  _stack_top = ORIGIN(SRAM) + LENGTH(SRAM);
}
