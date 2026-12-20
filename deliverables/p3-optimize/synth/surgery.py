#!/usr/bin/env python3
"""RTL surgery: replace inferred memories with hard-macro instances.

import pathlib
import os
Produces (deterministic, verified single-occurrence replacements):
  VexRiscv_macro.v  : 6 vortex_sp instances (I$ data/tags, D$ data merged/tags, regfile x2)
  soc_macro.v       : 2 sram + 4 data_mem_quad vortex_sp + 25 ROM banks + SDRAM model storage removed
  bb_macros.v       : blackbox decls for output_vortex_sp + 25 rom banks
Total macros after synthesis: 12 SRAM + 25 ROM = 37.
"""
import re, sys

BASE = str(pathlib.Path(os.environ.get('SOC_ROOT', pathlib.Path(__file__).resolve().parents[3])).resolve() / 'deliverables/p3-optimize/synth')

def sub1(text, pat, repl, tag, flags=0):
    new, n = re.subn(pat, repl, text, count=1, flags=flags)
    assert n == 1, f'FAIL {tag}: {n} matches'
    return new

def rd(p):  return open(f'{BASE}/{p}').read()
def wr(p, s): open(f'{BASE}/{p}', 'w').write(s)

# ============================================================ VexRiscv
v = rd('VexRiscv_Full_4k.v')

# ---- regfile: decl lines reg->wire + intermediate douts
v = sub1(v,
    r'  reg        \[31:0\]   _zz_RegFilePlugin_regFile_port0;\n  reg        \[31:0\]   _zz_RegFilePlugin_regFile_port1;',
    '  wire       [31:0]   _zz_RegFilePlugin_regFile_port0;\n'
    '  wire       [31:0]   _zz_RegFilePlugin_regFile_port1;\n'
    '  wire       [31:0]   RegFilePlugin_regFile_0_dout;\n'
    '  wire       [31:0]   RegFilePlugin_regFile_1_dout;',
    'regfile-decl')

# delete regfile array decl
v = sub1(v,
    r'  \(\* no_rw_check , ram_style = "block" \*\) reg \[31:0\] RegFilePlugin_regFile \[0:31\] /\* verilator public \*/ ;',
    '  // RegFilePlugin_regFile: replaced by vortex_sp_32x1024_w4 macros (regFile.0 / regFile.1)',
    'regfile-array')

# replace the 3 always blocks with 2 macro instances
v = sub1(v,
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_decode_RegFilePlugin_rs1Data\) begin\n'
    r'      _zz_RegFilePlugin_regFile_port0 <= RegFilePlugin_regFile\[decode_RegFilePlugin_regFileReadAddress1\];\n'
    r'    end\n'
    r'  end\n\n'
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_decode_RegFilePlugin_rs2Data\) begin\n'
    r'      _zz_RegFilePlugin_regFile_port1 <= RegFilePlugin_regFile\[decode_RegFilePlugin_regFileReadAddress2\];\n'
    r'    end\n'
    r'  end\n\n'
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_1\) begin\n'
    r'      RegFilePlugin_regFile\[lastStageRegFileWrite_payload_address\] <= lastStageRegFileWrite_payload_data;\n'
    r'    end\n'
    r'  end',
    '  // regfile macros: copy 0 serves read port 1, copy 1 serves read port 2\n'
    '  vortex_sp_32x1024_w4 RegFilePlugin_regFile_0 (\n'
    '    .clk0(clk), .csb0(~_zz_1), .wmask0(4\'b1111),\n'
    '    .addr0({5\'d0, lastStageRegFileWrite_payload_address}),\n'
    '    .din0(lastStageRegFileWrite_payload_data),\n'
    '    .clk1(clk), .csb1(~_zz_decode_RegFilePlugin_rs1Data),\n'
    '    .addr1({5\'d0, decode_RegFilePlugin_regFileReadAddress1}),\n'
    '    .dout1(RegFilePlugin_regFile_0_dout));\n'
    '  assign _zz_RegFilePlugin_regFile_port0 = RegFilePlugin_regFile_0_dout;\n\n'
    '  vortex_sp_32x1024_w4 RegFilePlugin_regFile_1 (\n'
    '    .clk0(clk), .csb0(~_zz_1), .wmask0(4\'b1111),\n'
    '    .addr0({5\'d0, lastStageRegFileWrite_payload_address}),\n'
    '    .din0(lastStageRegFileWrite_payload_data),\n'
    '    .clk1(clk), .csb1(~_zz_decode_RegFilePlugin_rs2Data),\n'
    '    .addr1({5\'d0, decode_RegFilePlugin_regFileReadAddress2}),\n'
    '    .dout1(RegFilePlugin_regFile_1_dout));\n'
    '  assign _zz_RegFilePlugin_regFile_port1 = RegFilePlugin_regFile_1_dout;',
    'regfile-blocks')

# ---- InstructionCache decls reg->wire
v = sub1(v,
    r'  reg        \[31:0\]   _zz_banks_0_port1;\n  reg        \[21:0\]   _zz_ways_0_tags_port1;',
    '  wire       [31:0]   _zz_banks_0_port1;\n'
    '  wire       [21:0]   _zz_ways_0_tags_port1;\n'
    '  wire       [31:0]   icache_banks_0_dout;\n'
    '  wire       [31:0]   icache_ways_0_tags_dout;',
    'icache-decl')

# delete I$ array decls
v = sub1(v,
    r'  \(\* no_rw_check , ram_style = "block" \*\) reg \[31:0\] banks_0 \[0:1023\];\n'
    r'  \(\* no_rw_check , ram_style = "block" \*\) reg \[21:0\] ways_0_tags \[0:127\];',
    '  // banks_0 + ways_0_tags: replaced by vortex_sp_32x1024_w4 macros',
    'icache-arrays')

# replace I$ 4 always blocks with 2 macros
v = sub1(v,
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_1\) begin\n'
    r'      banks_0\[lineLoader_write_data_0_payload_address\] <= lineLoader_write_data_0_payload_data;\n'
    r'    end\n'
    r'  end\n\n'
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_fetchStage_read_banksValue_0_dataMem_1\) begin\n'
    r'      _zz_banks_0_port1 <= banks_0\[_zz_fetchStage_read_banksValue_0_dataMem\];\n'
    r'    end\n'
    r'  end\n\n'
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_2\) begin\n'
    r'      ways_0_tags\[lineLoader_write_tag_0_payload_address\] <= _zz_ways_0_tags_port;\n'
    r'    end\n'
    r'  end\n\n'
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_fetchStage_read_waysValues_0_tag_valid_1\) begin\n'
    r'      _zz_ways_0_tags_port1 <= ways_0_tags\[_zz_fetchStage_read_waysValues_0_tag_valid\];\n'
    r'    end\n'
    r'  end',
    '  vortex_sp_32x1024_w4 banks_0 (\n'
    '    .clk0(clk), .csb0(~_zz_1), .wmask0(4\'b1111),\n'
    '    .addr0(lineLoader_write_data_0_payload_address),\n'
    '    .din0(lineLoader_write_data_0_payload_data),\n'
    '    .clk1(clk), .csb1(~_zz_fetchStage_read_banksValue_0_dataMem_1),\n'
    '    .addr1(_zz_fetchStage_read_banksValue_0_dataMem),\n'
    '    .dout1(icache_banks_0_dout));\n'
    '  assign _zz_banks_0_port1 = icache_banks_0_dout;\n\n'
    '  vortex_sp_32x1024_w4 ways_0_tags (\n'
    '    .clk0(clk), .csb0(~_zz_2), .wmask0(4\'b1111),\n'
    '    .addr0({3\'d0, lineLoader_write_tag_0_payload_address}),\n'
    '    .din0({10\'d0, _zz_ways_0_tags_port}),\n'
    '    .clk1(clk), .csb1(~_zz_fetchStage_read_waysValues_0_tag_valid_1),\n'
    '    .addr1({3\'d0, _zz_fetchStage_read_waysValues_0_tag_valid}),\n'
    '    .dout1(icache_ways_0_tags_dout));\n'
    '  assign _zz_ways_0_tags_port1 = icache_ways_0_tags_dout[21:0];',
    'icache-blocks')

# ---- DataCache: decls reg->wire
v = sub1(v,
    r'  reg        \[21:0\]   _zz_ways_0_tags_port0;\n  reg        \[31:0\]   _zz_ways_0_data_port0;',
    '  wire       [21:0]   _zz_ways_0_tags_port0;\n'
    '  wire       [31:0]   _zz_ways_0_data_port0;\n'
    '  wire       [31:0]   dcache_ways_0_tags_dout;',
    'dcache-decl')

# delete D$ array decls (tags + 4 symbols + 4 read regs)
v = sub1(v,
    r'  \(\* no_rw_check , ram_style = "block" \*\) reg \[21:0\] ways_0_tags \[0:127\];\n'
    r'  \(\* no_rw_check , ram_style = "block" \*\) reg \[7:0\] ways_0_data_symbol0 \[0:1023\];\n'
    r'  \(\* no_rw_check , ram_style = "block" \*\) reg \[7:0\] ways_0_data_symbol1 \[0:1023\];\n'
    r'  \(\* no_rw_check , ram_style = "block" \*\) reg \[7:0\] ways_0_data_symbol2 \[0:1023\];\n'
    r'  \(\* no_rw_check , ram_style = "block" \*\) reg \[7:0\] ways_0_data_symbol3 \[0:1023\];\n'
    r'  reg \[7:0\] _zz_ways_0_datasymbol_read;\n'
    r'  reg \[7:0\] _zz_ways_0_datasymbol_read_1;\n'
    r'  reg \[7:0\] _zz_ways_0_datasymbol_read_2;\n'
    r'  reg \[7:0\] _zz_ways_0_datasymbol_read_3;',
    '  // ways_0_tags + 4 data symbols: replaced by vortex_sp macros (merged data)',
    'dcache-arrays')

# replace D$ tags read always with macro
v = sub1(v,
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_ways_0_tagsReadRsp_valid\) begin\n'
    r'      _zz_ways_0_tags_port0 <= ways_0_tags\[tagsReadCmd_payload\];\n'
    r'    end\n'
    r'  end\n\n'
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_2\) begin\n'
    r'      ways_0_tags\[tagsWriteCmd_payload_address\] <= _zz_ways_0_tags_port;\n'
    r'    end\n'
    r'  end',
    '  vortex_sp_32x1024_w4 ways_0_tags (\n'
    '    .clk0(clk), .csb0(~_zz_2), .wmask0(4\'b1111),\n'
    '    .addr0({3\'d0, tagsWriteCmd_payload_address}),\n'
    '    .din0({10\'d0, _zz_ways_0_tags_port}),\n'
    '    .clk1(clk), .csb1(~_zz_ways_0_tagsReadRsp_valid),\n'
    '    .addr1({3\'d0, tagsReadCmd_payload}),\n'
    '    .dout1(dcache_ways_0_tags_dout));\n'
    '  assign _zz_ways_0_tags_port0 = dcache_ways_0_tags_dout[21:0];',
    'dcache-tags')

# replace D$ data read/write with merged macro
v = sub1(v,
    r'  always @\(\*\) begin\n'
    r'    _zz_ways_0_data_port0 = \{_zz_ways_0_datasymbol_read_3, _zz_ways_0_datasymbol_read_2, _zz_ways_0_datasymbol_read_1, _zz_ways_0_datasymbol_read\};\n'
    r'  end\n'
    r'  always @\(posedge clk\) begin\n'
    r'    if\(_zz_ways_0_dataReadRspMem\) begin\n'
    r'      _zz_ways_0_datasymbol_read <= ways_0_data_symbol0\[dataReadCmd_payload\];\n'
    r'      _zz_ways_0_datasymbol_read_1 <= ways_0_data_symbol1\[dataReadCmd_payload\];\n'
    r'      _zz_ways_0_datasymbol_read_2 <= ways_0_data_symbol2\[dataReadCmd_payload\];\n'
    r'      _zz_ways_0_datasymbol_read_3 <= ways_0_data_symbol3\[dataReadCmd_payload\];\n'
    r'    end\n'
    r'  end',
    '  vortex_sp_32x1024_w4 ways_0_data_merged (\n'
    '    .clk0(clk), .csb0(~_zz_1), .wmask0(dataWriteCmd_payload_mask),\n'
    '    .addr0(dataWriteCmd_payload_address),\n'
    '    .din0(dataWriteCmd_payload_data),\n'
    '    .clk1(clk), .csb1(~_zz_ways_0_dataReadRspMem),\n'
    '    .addr1(dataReadCmd_payload),\n'
    '    .dout1(_zz_ways_0_data_port0));',
    'dcache-data-read')

# delete D$ data write always block
v = sub1(v,
    r'  always @\(posedge clk\) begin\n'
    r'    if\(dataWriteCmd_payload_mask\[0\] && _zz_1\) begin\n'
    r'      ways_0_data_symbol0\[dataWriteCmd_payload_address\] <= dataWriteCmd_payload_data\[7 : 0\];\n'
    r'    end\n'
    r'    if\(dataWriteCmd_payload_mask\[1\] && _zz_1\) begin\n'
    r'      ways_0_data_symbol1\[dataWriteCmd_payload_address\] <= dataWriteCmd_payload_data\[15 : 8\];\n'
    r'    end\n'
    r'    if\(dataWriteCmd_payload_mask\[2\] && _zz_1\) begin\n'
    r'      ways_0_data_symbol2\[dataWriteCmd_payload_address\] <= dataWriteCmd_payload_data\[23 : 16\];\n'
    r'    end\n'
    r'    if\(dataWriteCmd_payload_mask\[3\] && _zz_1\) begin\n'
    r'      ways_0_data_symbol3\[dataWriteCmd_payload_address\] <= dataWriteCmd_payload_data\[31 : 24\];\n'
    r'    end\n'
    r'  end',
    '  // data symbol writes handled by ways_0_data_merged macro',
    'dcache-data-write')

wr('VexRiscv_macro.v', v)
_ninst = len(re.findall(r'vortex_sp_32x1024_w4 (?:RegFilePlugin_regFile_[01]|ways_0_tags|ways_0_data_merged|banks_0) \(', v))
print('VexRiscv_macro.v written, vortex instances:', _ninst)
assert _ninst == 6, 'expect 6 vortex instances in VexRiscv'

# ============================================================ soc_top
s = rd('soc_top.v')

# ---- ROM: 25 banks
rom_insts = []
rom_cases = []
for i in range(25):
    nn = f'{i:02d}'
    rom_insts.append(
        f'\tstudent_mini_cpu_rom_bank_{nn} bank_{nn} (.sys_clk(sys_clk_1), '
        f'.address(rom_req_adr[8:0]), .data(rom_bank_dout_{nn}));')
    rom_cases.append(f'\t\t6\'d{i}: rom_dat0 = rom_bank_dout_{nn};')
rom_new = (
    'wire [14:0] rom_req_adr = build_soc_coursesimsoc_coursesimsoc_adr;\n'
    'reg [5:0] rom_bank_sel_q;\n'
    'always @(posedge sys_clk_1) begin\n'
    '\trom_bank_sel_q <= rom_req_adr[14:9];\n'
    'end\n'
    + '\n'.join(f'wire [31:0] rom_bank_dout_{i:02d};' for i in range(25)) + '\n'
    + '\n'.join(rom_insts) + '\n'
    'reg [31:0] rom_dat0;\n'
    'always @(*) begin\n'
    '\tcase (rom_bank_sel_q)\n'
    + '\n'.join(rom_cases) + '\n'
    '\t\tdefault: rom_dat0 = 32\'d0;\n'
    '\tendcase\n'
    'end\n'
    'assign build_soc_coursesimsoc_coursesimsoc_dat_r = rom_dat0;')
s = sub1(s,
    r'reg \[31:0\] rom\[0:32767\];\n'
    r'initial begin\n'
    r'\t\$readmemh\("sim_rom\.init", rom\);\n'
    r'end\n'
    r'reg \[31:0\] rom_dat0;\n'
    r'always @\(posedge sys_clk_1\) begin\n'
    r'\trom_dat0 <= rom\[build_soc_coursesimsoc_coursesimsoc_adr\];\n'
    r'end\n'
    r'assign build_soc_coursesimsoc_coursesimsoc_dat_r = rom_dat0;',
    rom_new, 'soc-rom')

# ---- sram: 2 macros
sram_new = (
    'wire sram_wr_any = |build_soc_coursesimsoc_ram_we;\n'
    'wire sram_lo_wr = sram_wr_any & ~build_soc_coursesimsoc_ram_adr[10];\n'
    'wire sram_hi_wr = sram_wr_any &  build_soc_coursesimsoc_ram_adr[10];\n'
    'reg  sram_hi_q;\n'
    'always @(posedge sys_clk_1) sram_hi_q <= build_soc_coursesimsoc_ram_adr[10];\n'
    'wire [31:0] sram_lo_dout, sram_hi_dout;\n'
    'vortex_sp_32x1024_w4 sram_0_0 (\n'
    '\t.clk0(sys_clk_1), .csb0(~sram_lo_wr), .wmask0(build_soc_coursesimsoc_ram_we),\n'
    '\t.addr0(build_soc_coursesimsoc_ram_adr[9:0]), .din0(build_soc_coursesimsoc_ram_dat_w),\n'
    '\t.clk1(sys_clk_1), .csb1(1\'b0), .addr1(build_soc_coursesimsoc_ram_adr[9:0]),\n'
    '\t.dout1(sram_lo_dout));\n'
    'vortex_sp_32x1024_w4 sram_0_1 (\n'
    '\t.clk0(sys_clk_1), .csb0(~sram_hi_wr), .wmask0(build_soc_coursesimsoc_ram_we),\n'
    '\t.addr0(build_soc_coursesimsoc_ram_adr[9:0]), .din0(build_soc_coursesimsoc_ram_dat_w),\n'
    '\t.clk1(sys_clk_1), .csb1(1\'b0), .addr1(build_soc_coursesimsoc_ram_adr[9:0]),\n'
    '\t.dout1(sram_hi_dout));\n'
    'assign build_soc_coursesimsoc_ram_dat_r = sram_hi_q ? sram_hi_dout : sram_lo_dout;')
s = sub1(s,
    r'reg \[31:0\] sram\[0:2047\];\n'
    r'initial begin\n'
    r'\t\$readmemh\("sim_sram\.init", sram\);\n'
    r'end\n'
    r'reg \[10:0\] sram_adr0;\n'
    r'always @\(posedge sys_clk_1\) begin : mem_write_block\n'
    r'\tinteger we_index;\n'
    r'\tfor\(we_index = 0; we_index < 4; we_index=we_index\+1\)\n'
    r'\t\tif \(build_soc_coursesimsoc_ram_we\[we_index\]\)\n'
    r'\t\t\tsram\[build_soc_coursesimsoc_ram_adr\]\[we_index\*8 \+: 8\] <= build_soc_coursesimsoc_ram_dat_w\[we_index\*8 \+: 8\];\n'
    r'\tsram_adr0 <= build_soc_coursesimsoc_ram_adr;\n'
    r'end\n'
    r'assign build_soc_coursesimsoc_ram_dat_r = sram\[sram_adr0\];',
    sram_new, 'soc-sram')

# ---- mem_1..4: giant SDRAM sim storage -> constant 0
for n in range(1, 5):
    k = n - 1
    s = sub1(s,
        r'// Memory mem_' + str(n) + r': 4194304-words x 128-bit\n'
        r'//------------------------------------------------------------------------------\n'
        r'// Port 0 \| Read: Sync  \| Write: Sync \| Mode: Write-First \| Write-Granularity: 8\n'
        r'// Port 1 \| Read: Async \| Write: ---- \| \n'
        r'reg \[127:0\] mem_' + str(n) + r'\[0:4194303\];\n'
        r'reg \[21:0\] mem_' + str(n) + r'_adr0;\n'
        r'always @\(posedge sys_clk_1\) begin : mem_write_block_' + str(n) + r'\n'
        r'.*?'
        r'assign build_soc_coursesimsoc_bankmodel' + str(k) + r'_write_port_dat_r = mem_' + str(n) + r'\[mem_' + str(n) + r'_adr0\];\n'
        r'assign build_soc_coursesimsoc_bankmodel' + str(k) + r'_read_port_dat_r = mem_' + str(n) + r'\[build_soc_coursesimsoc_bankmodel' + str(k) + r'_read_port_adr\];',
        f'// SDRAM sim storage mem_{n} removed for ASIC (external SDRAM); model reads return 0\n'
        f'assign build_soc_coursesimsoc_bankmodel{k}_write_port_dat_r = 128\'d0;\n'
        f'assign build_soc_coursesimsoc_bankmodel{k}_read_port_dat_r = 128\'d0;',
        f'soc-mem{n}', flags=re.DOTALL)

# ---- data_mem grains: 16 -> 4 quads
quad_new = ['// data_mem: 16 x 512x8 grains merged into 4 vortex_sp quad macros (L2, 32b each)']
for K in range(4):
    lanes = f'{4*K+3}:{4*K}'
    bits  = f'{32*K+31}:{32*K}'
    quad_new.append(
        f'wire [31:0] data_mem_quad{K}_dout;\n'
        f'vortex_sp_32x1024_w4 data_mem_quad{K} (\n'
        f'\t.clk0(sys_clk_1), .csb0(~(|build_soc_coursesimsoc_data_port_we[{lanes}])),\n'
        f'\t.wmask0(build_soc_coursesimsoc_data_port_we[{lanes}]),\n'
        f'\t.addr0(build_soc_coursesimsoc_data_port_adr),\n'
        f'\t.din0(build_soc_coursesimsoc_data_port_dat_w[{bits}]),\n'
        f'\t.clk1(sys_clk_1), .csb1(1\'b0), .addr1(build_soc_coursesimsoc_data_port_adr),\n'
        f'\t.dout1(data_mem_quad{K}_dout));\n'
        f'assign build_soc_coursesimsoc_data_port_dat_r[{bits}] = data_mem_quad{K}_dout;')
quad_new = '\n'.join(quad_new)
# whole grain region: grain0 header .. grain15 end-assign
s = sub1(s,
    r'// Memory data_mem_grain0: 512-words x 8-bit\n'
    r'.*?'
    r'assign build_soc_coursesimsoc_data_port_dat_r\[127:120\] = data_mem_grain15\[data_mem_grain15_adr0\];',
    quad_new, 'soc-quads', flags=re.DOTALL)

wr('soc_macro.v', s)
nv = len(re.findall(r'vortex_sp_32x1024_w4 (?:sram_0_[01]|data_mem_quad[0-3]) \(', s))
nb = len(re.findall(r'student_mini_cpu_rom_bank_\d\d bank_', s))
print(f'soc_macro.v written: {nv} vortex instances, {nb} rom banks')
assert nv == 6 and nb == 25, 'expect 6 vortex + 25 rom in soc'

# ============================================================ blackboxes
bb = ['(* blackbox *)',
      'module output_vortex_sp (input wire clk0, input wire csb0, input wire web0,',
      '  input wire [3:0] wmask0, input wire spare_wen0, input wire [10:0] addr0,',
      '  input wire [32:0] din0, output wire [32:0] dout0);',
      'endmodule']
for i in range(25):
    bb.append(f'(* blackbox *) module student_mini_cpu_rom_bank_{i:02d} '
              '(input wire sys_clk, input wire [8:0] address, output wire [31:0] data); endmodule')
wr('bb_macros.v', '\n'.join(bb) + '\n')
print('bb_macros.v written')
print('SURGERY OK')
