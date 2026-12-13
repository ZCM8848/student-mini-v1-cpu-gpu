// Closed-loop Verilator SoC testbench top connecting cpu_student_mini_physical_top_asic
// directly to external LiteDRAM behavioral DFI SDRAM model (dfi_sdram_model).
// Optional -DTRACE_PORTS records cycle-accurate port-trace.txt (matching gatesim.cpp
// and scripts/student_mini_cpu_port_trace.py) on Candidate Full-SoC RTL.
module full_soc_tb_top (
    input  wire       sys_clk,
    input  wire       asic_reset_i,
    input  wire       serial_sink_valid,
    input  wire [7:0] serial_sink_data,
    input  wire       serial_source_ready,
    output wire       serial_sink_ready,
    output wire       serial_source_valid,
    output wire [7:0] serial_source_data,
    output wire       sim_trace
);
    wire         dfi_act_n;
    wire [12:0]  dfi_address;
    wire [1:0]   dfi_bank;
    wire         dfi_cas_n;
    wire         dfi_cke;
    wire         dfi_cs_n;
    wire         dfi_odt;
    wire         dfi_ras_n;
    wire         dfi_rddata_en;
    wire [127:0] dfi_rddata;
    wire         dfi_rddata_valid;
    wire         dfi_reset_n;
    wire         dfi_we_n;
    wire [127:0] dfi_wrdata;
    wire         dfi_wrdata_en;
    wire [15:0]  dfi_wrdata_mask;

    cpu_student_mini_physical_top_asic actual (
        .sys_clk                                  (sys_clk),
        .asic_reset_i                             (asic_reset_i),
        .build_soc_coursesimsoc_dfi_p0_act_n      (dfi_act_n),
        .\build_soc_coursesimsoc_dfi_p0_address[0]     (dfi_address[0]),
        .\build_soc_coursesimsoc_dfi_p0_address[1]     (dfi_address[1]),
        .\build_soc_coursesimsoc_dfi_p0_address[2]     (dfi_address[2]),
        .\build_soc_coursesimsoc_dfi_p0_address[3]     (dfi_address[3]),
        .\build_soc_coursesimsoc_dfi_p0_address[4]     (dfi_address[4]),
        .\build_soc_coursesimsoc_dfi_p0_address[5]     (dfi_address[5]),
        .\build_soc_coursesimsoc_dfi_p0_address[6]     (dfi_address[6]),
        .\build_soc_coursesimsoc_dfi_p0_address[7]     (dfi_address[7]),
        .\build_soc_coursesimsoc_dfi_p0_address[8]     (dfi_address[8]),
        .\build_soc_coursesimsoc_dfi_p0_address[9]     (dfi_address[9]),
        .\build_soc_coursesimsoc_dfi_p0_address[10]     (dfi_address[10]),
        .\build_soc_coursesimsoc_dfi_p0_address[11]     (dfi_address[11]),
        .\build_soc_coursesimsoc_dfi_p0_address[12]     (dfi_address[12]),
        .\build_soc_coursesimsoc_dfi_p0_bank[0]        (dfi_bank[0]),
        .\build_soc_coursesimsoc_dfi_p0_bank[1]        (dfi_bank[1]),
        .build_soc_coursesimsoc_dfi_p0_cas_n      (dfi_cas_n),
        .build_soc_coursesimsoc_dfi_p0_cke        (dfi_cke),
        .build_soc_coursesimsoc_dfi_p0_cs_n       (dfi_cs_n),
        .build_soc_coursesimsoc_dfi_p0_odt        (dfi_odt),
        .build_soc_coursesimsoc_dfi_p0_ras_n      (dfi_ras_n),
        .build_soc_coursesimsoc_dfi_p0_rddata_en  (dfi_rddata_en),
        .\build_soc_coursesimsoc_dfi_p0_rddata[0]      (dfi_rddata[0]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[1]      (dfi_rddata[1]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[2]      (dfi_rddata[2]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[3]      (dfi_rddata[3]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[4]      (dfi_rddata[4]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[5]      (dfi_rddata[5]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[6]      (dfi_rddata[6]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[7]      (dfi_rddata[7]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[8]      (dfi_rddata[8]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[9]      (dfi_rddata[9]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[10]      (dfi_rddata[10]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[11]      (dfi_rddata[11]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[12]      (dfi_rddata[12]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[13]      (dfi_rddata[13]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[14]      (dfi_rddata[14]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[15]      (dfi_rddata[15]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[16]      (dfi_rddata[16]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[17]      (dfi_rddata[17]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[18]      (dfi_rddata[18]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[19]      (dfi_rddata[19]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[20]      (dfi_rddata[20]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[21]      (dfi_rddata[21]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[22]      (dfi_rddata[22]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[23]      (dfi_rddata[23]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[24]      (dfi_rddata[24]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[25]      (dfi_rddata[25]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[26]      (dfi_rddata[26]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[27]      (dfi_rddata[27]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[28]      (dfi_rddata[28]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[29]      (dfi_rddata[29]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[30]      (dfi_rddata[30]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[31]      (dfi_rddata[31]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[32]      (dfi_rddata[32]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[33]      (dfi_rddata[33]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[34]      (dfi_rddata[34]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[35]      (dfi_rddata[35]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[36]      (dfi_rddata[36]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[37]      (dfi_rddata[37]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[38]      (dfi_rddata[38]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[39]      (dfi_rddata[39]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[40]      (dfi_rddata[40]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[41]      (dfi_rddata[41]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[42]      (dfi_rddata[42]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[43]      (dfi_rddata[43]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[44]      (dfi_rddata[44]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[45]      (dfi_rddata[45]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[46]      (dfi_rddata[46]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[47]      (dfi_rddata[47]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[48]      (dfi_rddata[48]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[49]      (dfi_rddata[49]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[50]      (dfi_rddata[50]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[51]      (dfi_rddata[51]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[52]      (dfi_rddata[52]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[53]      (dfi_rddata[53]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[54]      (dfi_rddata[54]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[55]      (dfi_rddata[55]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[56]      (dfi_rddata[56]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[57]      (dfi_rddata[57]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[58]      (dfi_rddata[58]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[59]      (dfi_rddata[59]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[60]      (dfi_rddata[60]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[61]      (dfi_rddata[61]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[62]      (dfi_rddata[62]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[63]      (dfi_rddata[63]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[64]      (dfi_rddata[64]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[65]      (dfi_rddata[65]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[66]      (dfi_rddata[66]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[67]      (dfi_rddata[67]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[68]      (dfi_rddata[68]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[69]      (dfi_rddata[69]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[70]      (dfi_rddata[70]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[71]      (dfi_rddata[71]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[72]      (dfi_rddata[72]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[73]      (dfi_rddata[73]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[74]      (dfi_rddata[74]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[75]      (dfi_rddata[75]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[76]      (dfi_rddata[76]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[77]      (dfi_rddata[77]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[78]      (dfi_rddata[78]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[79]      (dfi_rddata[79]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[80]      (dfi_rddata[80]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[81]      (dfi_rddata[81]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[82]      (dfi_rddata[82]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[83]      (dfi_rddata[83]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[84]      (dfi_rddata[84]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[85]      (dfi_rddata[85]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[86]      (dfi_rddata[86]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[87]      (dfi_rddata[87]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[88]      (dfi_rddata[88]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[89]      (dfi_rddata[89]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[90]      (dfi_rddata[90]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[91]      (dfi_rddata[91]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[92]      (dfi_rddata[92]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[93]      (dfi_rddata[93]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[94]      (dfi_rddata[94]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[95]      (dfi_rddata[95]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[96]      (dfi_rddata[96]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[97]      (dfi_rddata[97]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[98]      (dfi_rddata[98]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[99]      (dfi_rddata[99]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[100]      (dfi_rddata[100]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[101]      (dfi_rddata[101]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[102]      (dfi_rddata[102]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[103]      (dfi_rddata[103]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[104]      (dfi_rddata[104]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[105]      (dfi_rddata[105]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[106]      (dfi_rddata[106]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[107]      (dfi_rddata[107]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[108]      (dfi_rddata[108]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[109]      (dfi_rddata[109]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[110]      (dfi_rddata[110]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[111]      (dfi_rddata[111]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[112]      (dfi_rddata[112]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[113]      (dfi_rddata[113]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[114]      (dfi_rddata[114]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[115]      (dfi_rddata[115]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[116]      (dfi_rddata[116]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[117]      (dfi_rddata[117]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[118]      (dfi_rddata[118]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[119]      (dfi_rddata[119]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[120]      (dfi_rddata[120]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[121]      (dfi_rddata[121]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[122]      (dfi_rddata[122]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[123]      (dfi_rddata[123]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[124]      (dfi_rddata[124]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[125]      (dfi_rddata[125]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[126]      (dfi_rddata[126]),
        .\build_soc_coursesimsoc_dfi_p0_rddata[127]      (dfi_rddata[127]),
        .build_soc_coursesimsoc_dfi_p0_rddata_valid(dfi_rddata_valid),
        .build_soc_coursesimsoc_dfi_p0_reset_n    (dfi_reset_n),
        .build_soc_coursesimsoc_dfi_p0_we_n       (dfi_we_n),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[0]      (dfi_wrdata[0]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[1]      (dfi_wrdata[1]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[2]      (dfi_wrdata[2]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[3]      (dfi_wrdata[3]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[4]      (dfi_wrdata[4]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[5]      (dfi_wrdata[5]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[6]      (dfi_wrdata[6]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[7]      (dfi_wrdata[7]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[8]      (dfi_wrdata[8]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[9]      (dfi_wrdata[9]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[10]      (dfi_wrdata[10]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[11]      (dfi_wrdata[11]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[12]      (dfi_wrdata[12]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[13]      (dfi_wrdata[13]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[14]      (dfi_wrdata[14]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[15]      (dfi_wrdata[15]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[16]      (dfi_wrdata[16]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[17]      (dfi_wrdata[17]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[18]      (dfi_wrdata[18]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[19]      (dfi_wrdata[19]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[20]      (dfi_wrdata[20]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[21]      (dfi_wrdata[21]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[22]      (dfi_wrdata[22]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[23]      (dfi_wrdata[23]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[24]      (dfi_wrdata[24]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[25]      (dfi_wrdata[25]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[26]      (dfi_wrdata[26]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[27]      (dfi_wrdata[27]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[28]      (dfi_wrdata[28]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[29]      (dfi_wrdata[29]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[30]      (dfi_wrdata[30]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[31]      (dfi_wrdata[31]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[32]      (dfi_wrdata[32]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[33]      (dfi_wrdata[33]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[34]      (dfi_wrdata[34]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[35]      (dfi_wrdata[35]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[36]      (dfi_wrdata[36]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[37]      (dfi_wrdata[37]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[38]      (dfi_wrdata[38]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[39]      (dfi_wrdata[39]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[40]      (dfi_wrdata[40]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[41]      (dfi_wrdata[41]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[42]      (dfi_wrdata[42]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[43]      (dfi_wrdata[43]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[44]      (dfi_wrdata[44]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[45]      (dfi_wrdata[45]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[46]      (dfi_wrdata[46]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[47]      (dfi_wrdata[47]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[48]      (dfi_wrdata[48]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[49]      (dfi_wrdata[49]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[50]      (dfi_wrdata[50]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[51]      (dfi_wrdata[51]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[52]      (dfi_wrdata[52]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[53]      (dfi_wrdata[53]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[54]      (dfi_wrdata[54]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[55]      (dfi_wrdata[55]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[56]      (dfi_wrdata[56]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[57]      (dfi_wrdata[57]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[58]      (dfi_wrdata[58]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[59]      (dfi_wrdata[59]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[60]      (dfi_wrdata[60]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[61]      (dfi_wrdata[61]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[62]      (dfi_wrdata[62]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[63]      (dfi_wrdata[63]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[64]      (dfi_wrdata[64]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[65]      (dfi_wrdata[65]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[66]      (dfi_wrdata[66]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[67]      (dfi_wrdata[67]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[68]      (dfi_wrdata[68]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[69]      (dfi_wrdata[69]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[70]      (dfi_wrdata[70]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[71]      (dfi_wrdata[71]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[72]      (dfi_wrdata[72]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[73]      (dfi_wrdata[73]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[74]      (dfi_wrdata[74]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[75]      (dfi_wrdata[75]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[76]      (dfi_wrdata[76]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[77]      (dfi_wrdata[77]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[78]      (dfi_wrdata[78]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[79]      (dfi_wrdata[79]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[80]      (dfi_wrdata[80]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[81]      (dfi_wrdata[81]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[82]      (dfi_wrdata[82]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[83]      (dfi_wrdata[83]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[84]      (dfi_wrdata[84]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[85]      (dfi_wrdata[85]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[86]      (dfi_wrdata[86]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[87]      (dfi_wrdata[87]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[88]      (dfi_wrdata[88]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[89]      (dfi_wrdata[89]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[90]      (dfi_wrdata[90]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[91]      (dfi_wrdata[91]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[92]      (dfi_wrdata[92]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[93]      (dfi_wrdata[93]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[94]      (dfi_wrdata[94]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[95]      (dfi_wrdata[95]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[96]      (dfi_wrdata[96]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[97]      (dfi_wrdata[97]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[98]      (dfi_wrdata[98]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[99]      (dfi_wrdata[99]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[100]      (dfi_wrdata[100]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[101]      (dfi_wrdata[101]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[102]      (dfi_wrdata[102]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[103]      (dfi_wrdata[103]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[104]      (dfi_wrdata[104]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[105]      (dfi_wrdata[105]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[106]      (dfi_wrdata[106]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[107]      (dfi_wrdata[107]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[108]      (dfi_wrdata[108]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[109]      (dfi_wrdata[109]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[110]      (dfi_wrdata[110]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[111]      (dfi_wrdata[111]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[112]      (dfi_wrdata[112]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[113]      (dfi_wrdata[113]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[114]      (dfi_wrdata[114]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[115]      (dfi_wrdata[115]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[116]      (dfi_wrdata[116]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[117]      (dfi_wrdata[117]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[118]      (dfi_wrdata[118]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[119]      (dfi_wrdata[119]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[120]      (dfi_wrdata[120]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[121]      (dfi_wrdata[121]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[122]      (dfi_wrdata[122]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[123]      (dfi_wrdata[123]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[124]      (dfi_wrdata[124]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[125]      (dfi_wrdata[125]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[126]      (dfi_wrdata[126]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata[127]      (dfi_wrdata[127]),
        .build_soc_coursesimsoc_dfi_p0_wrdata_en  (dfi_wrdata_en),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[0] (dfi_wrdata_mask[0]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[1] (dfi_wrdata_mask[1]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[2] (dfi_wrdata_mask[2]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[3] (dfi_wrdata_mask[3]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[4] (dfi_wrdata_mask[4]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[5] (dfi_wrdata_mask[5]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[6] (dfi_wrdata_mask[6]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[7] (dfi_wrdata_mask[7]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[8] (dfi_wrdata_mask[8]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[9] (dfi_wrdata_mask[9]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[10] (dfi_wrdata_mask[10]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[11] (dfi_wrdata_mask[11]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[12] (dfi_wrdata_mask[12]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[13] (dfi_wrdata_mask[13]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[14] (dfi_wrdata_mask[14]),
        .\build_soc_coursesimsoc_dfi_p0_wrdata_mask[15] (dfi_wrdata_mask[15]),
        .serial_sink_ready                        (serial_sink_ready),
        .serial_sink_valid                        (serial_sink_valid),
        .\serial_sink_data[0]                          (serial_sink_data[0]),
        .\serial_sink_data[1]                          (serial_sink_data[1]),
        .\serial_sink_data[2]                          (serial_sink_data[2]),
        .\serial_sink_data[3]                          (serial_sink_data[3]),
        .\serial_sink_data[4]                          (serial_sink_data[4]),
        .\serial_sink_data[5]                          (serial_sink_data[5]),
        .\serial_sink_data[6]                          (serial_sink_data[6]),
        .\serial_sink_data[7]                          (serial_sink_data[7]),
        .serial_source_ready                      (serial_source_ready),
        .serial_source_valid                      (serial_source_valid),
        .\serial_source_data[0]                        (serial_source_data[0]),
        .\serial_source_data[1]                        (serial_source_data[1]),
        .\serial_source_data[2]                        (serial_source_data[2]),
        .\serial_source_data[3]                        (serial_source_data[3]),
        .\serial_source_data[4]                        (serial_source_data[4]),
        .\serial_source_data[5]                        (serial_source_data[5]),
        .\serial_source_data[6]                        (serial_source_data[6]),
        .\serial_source_data[7]                        (serial_source_data[7]),
        .sim_trace                                (sim_trace)
    );

    dfi_sdram_model u_sdram (
        .sys_clk            (sys_clk),
        .dfi_p0_act_n       (dfi_act_n),
        .dfi_p0_address     (dfi_address),
        .dfi_p0_bank        (dfi_bank),
        .dfi_p0_cas_n       (dfi_cas_n),
        .dfi_p0_cke         (dfi_cke),
        .dfi_p0_cs_n        (dfi_cs_n),
        .dfi_p0_odt         (dfi_odt),
        .dfi_p0_ras_n       (dfi_ras_n),
        .dfi_p0_rddata_en   (dfi_rddata_en),
        .dfi_p0_rddata      (dfi_rddata),
        .dfi_p0_rddata_valid(dfi_rddata_valid),
        .dfi_p0_reset_n     (dfi_reset_n),
        .dfi_p0_we_n        (dfi_we_n),
        .dfi_p0_wrdata      (dfi_wrdata),
        .dfi_p0_wrdata_en   (dfi_wrdata_en),
        .dfi_p0_wrdata_mask (dfi_wrdata_mask)
    );

`ifdef TRACE_PORTS
    wire [139:0] trace_in = {
        asic_reset_i,
        dfi_rddata_valid,
        dfi_rddata,
        serial_sink_valid,
        serial_sink_data,
        serial_source_ready
    };
    wire [179:0] trace_out = {
        dfi_act_n,
        dfi_cas_n,
        dfi_cke,
        dfi_cs_n,
        dfi_odt,
        dfi_ras_n,
        dfi_rddata_en,
        dfi_reset_n,
        dfi_we_n,
        dfi_wrdata_en,
        dfi_address,
        dfi_bank,
        dfi_wrdata,
        dfi_wrdata_mask,
        serial_sink_ready,
        serial_source_valid,
        serial_source_data,
        sim_trace
    };
    integer trace_fd;
    longint trace_cycle;
    reg [139:0] trace_in_q;
    reg [179:0] trace_out_q;
    reg trace_started, trace_reset_q, trace_capture_q;
    reg [1023:0] trace_path;
    initial begin
        if ($value$plusargs("PORTTRACE=%s", trace_path)) begin
            trace_fd = $fopen(trace_path, "w");
        end else begin
            trace_fd = $fopen("port-trace.txt", "w");
        end
        $fwrite(trace_fd, "L C sys_clk 1\n");
        $fwrite(trace_fd, "L I asic_reset_i 1\n");
        $fwrite(trace_fd, "L I build_soc_coursesimsoc_dfi_p0_rddata_valid 1\n");
        $fwrite(trace_fd, "L I build_soc_coursesimsoc_dfi_p0_rddata 128\n");
        $fwrite(trace_fd, "L I serial_sink_valid 1\n");
        $fwrite(trace_fd, "L I serial_sink_data 8\n");
        $fwrite(trace_fd, "L I serial_source_ready 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_act_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_cas_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_cke 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_cs_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_odt 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_ras_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_rddata_en 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_reset_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_we_n 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_wrdata_en 1\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_address 13\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_bank 2\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_wrdata 128\n");
        $fwrite(trace_fd, "L O build_soc_coursesimsoc_dfi_p0_wrdata_mask 16\n");
        $fwrite(trace_fd, "L O serial_sink_ready 1\n");
        $fwrite(trace_fd, "L O serial_source_valid 1\n");
        $fwrite(trace_fd, "L O serial_source_data 8\n");
        $fwrite(trace_fd, "L O sim_trace 1\n");
        trace_cycle = 0;
        trace_started = 1'b0;
        trace_reset_q = 1'b0;
        trace_capture_q = 1'b0;
    end
    always @(posedge sys_clk) begin
        if (trace_started && trace_reset_q && !actual.build_soc_cpu_traffic_reset_storage)
            $fwrite(trace_fd, "W %0d B\n", trace_cycle);
        if (trace_started && !trace_capture_q && actual.build_soc_cpu_traffic_capture_storage)
            $fwrite(trace_fd, "W %0d E\n", trace_cycle);
        if (!trace_started || trace_in != trace_in_q)
            $fwrite(trace_fd, "I %0d %h\n", trace_cycle, trace_in);
        if (!trace_started || trace_out != trace_out_q)
            $fwrite(trace_fd, "O %0d %h\n", trace_cycle, trace_out);
        trace_in_q      <= trace_in;
        trace_out_q     <= trace_out;
        trace_reset_q   <= actual.build_soc_cpu_traffic_reset_storage;
        trace_capture_q <= actual.build_soc_cpu_traffic_capture_storage;
        trace_started   <= 1'b1;
        trace_cycle     <= trace_cycle + 1;
    end
    final begin
        $fwrite(trace_fd, "E %0d\n", trace_cycle);
        $fclose(trace_fd);
    end
`endif
endmodule
