/* RV32IM bare-metal SoC ROM startup (0x00000000):
 * 1. Set sp = _stack_top (SRAM 0x10002000)
 * 2. Copy .data from ROM (_data_load_start.._data_load_end) to SRAM (_data_start.._data_end)
 * 3. Zero .bss in SRAM (_bss_start.._bss_end)
 * 4. Call main()
 */
    .section .text.init, "ax"
    .global _start
_start:
    la      sp, _stack_top
    la      t0, _data_load_start
    la      t1, _data_start
    la      t2, _data_end
1:  bgeu    t1, t2, 2f
    lw      t3, 0(t0)
    sw      t3, 0(t1)
    addi    t0, t0, 4
    addi    t1, t1, 4
    j       1b
2:  la      t0, _bss_start
    la      t1, _bss_end
3:  bgeu    t0, t1, 4f
    sw      zero, 0(t0)
    addi    t0, t0, 4
    j       3b
4:  call    main
5:  j       5b
