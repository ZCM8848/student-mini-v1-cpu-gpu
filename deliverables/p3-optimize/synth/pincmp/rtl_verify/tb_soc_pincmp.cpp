// Full-chip top-level Verilator testbench for cpu_student_mini_physical_top_asic
// (soc_macro_pincmp.v + VexRiscv_macro.v with m2sPipe bypass + p3_dot4.v + behavioral SRAM/ROM macros).
#include <cstdint>
#include <cstdio>
#include <string>
#include "Vcpu_student_mini_physical_top_asic.h"
#include "verilated.h"

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    auto *dut = new Vcpu_student_mini_physical_top_asic;

    dut->sys_clk = 0;
    dut->asic_reset_i = 1;
    dut->serial_sink_valid = 0;
    dut->serial_sink_data = 0;
    dut->serial_source_ready = 1;
    dut->build_soc_coursesimsoc_dfi_p0_rddata_valid = 0;
    for (int w = 0; w < 4; ++w) dut->build_soc_coursesimsoc_dfi_p0_rddata[w] = 0;

    // Reset 16 cycles
    for (int i = 0; i < 32; ++i) {
        dut->sys_clk = !dut->sys_clk;
        dut->eval();
    }
    dut->asic_reset_i = 0;

    std::string uart_buf;
    bool saw_pass = false, saw_fail = false;
    const uint64_t MAX_CYCLES = 2000000ull;
    uint64_t cyc = 0;

    for (; cyc < MAX_CYCLES; ++cyc) {
        dut->sys_clk = 0;
        dut->eval();
        if (dut->serial_source_valid && dut->serial_source_ready) {
            char c = (char)dut->serial_source_data;
            std::putchar(c);
            std::fflush(stdout);
            uart_buf.push_back(c);
            if (uart_buf.find("SOC_PINCMP_PASS\n") != std::string::npos) { saw_pass = true; break; }
            if (uart_buf.find("SOC_PINCMP_FAIL\n") != std::string::npos) { saw_fail = true; break; }
        }
        dut->sys_clk = 1;
        dut->eval();
    }

    std::printf("FULL_SOC_TOP_RTL_SUMMARY cycles=%llu pass=%d fail=%d\n",
                (unsigned long long)cyc, saw_pass ? 1 : 0, saw_fail ? 1 : 0);
    delete dut;
    return (saw_pass && !saw_fail) ? 0 : 1;
}
