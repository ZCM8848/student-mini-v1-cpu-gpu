// Verilator testbench for REAL p3_core_dot16_top.v (VexRiscv m2sPipe bypass + real p3_dot4.v)
// Verifies ALL 12 official source/ golden NanoChat sessions + sqrt5 with configurable Wishbone wait states.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "Vp3_core_dot16_top.h"
#include "verilated.h"

static constexpr uint32_t MEM_WORDS = 1u << 18; // 1 MiB
static constexpr uint32_t IO_BASE_WORD = 0x3C000000u; // 0xF0000000 >> 2
static constexpr uint64_t MAX_CYCLES = 800000000ull;

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    if (argc < 2) {
        std::fprintf(stderr, "usage: %s firmware.bin [--wait N]\n", argv[0]);
        return 2;
    }
    int wait_cycles = 0;
    for (int i = 2; i + 1 < argc; ++i) {
        if (std::strcmp(argv[i], "--wait") == 0) wait_cycles = std::atoi(argv[i + 1]);
    }

    std::vector<uint32_t> mem(MEM_WORDS, 0);
    FILE *f = std::fopen(argv[1], "rb");
    if (!f) { std::perror("open firmware"); return 2; }
    std::fseek(f, 0, SEEK_END); long n = std::ftell(f); std::fseek(f, 0, SEEK_SET);
    std::vector<uint8_t> buf(n);
    if (std::fread(buf.data(), 1, n, f) != (size_t)n) { std::perror("read firmware"); return 2; }
    std::fclose(f);
    for (long i = 0; i + 3 < n; i += 4)
        mem[i >> 2] = (uint32_t)buf[i] | ((uint32_t)buf[i+1]<<8) |
                      ((uint32_t)buf[i+2]<<16) | ((uint32_t)buf[i+3]<<24);

    auto word = [&](uint32_t adr) -> uint32_t { return adr < MEM_WORDS ? mem[adr] : 0; };
    auto write_word = [&](uint32_t adr, uint32_t dat, uint8_t sel) {
        if (adr >= MEM_WORDS) return;
        uint32_t *w = &mem[adr];
        if (sel & 1) *reinterpret_cast<uint8_t*>(w)     = (uint8_t)dat;
        if (sel & 2) *(reinterpret_cast<uint8_t*>(w)+1) = (uint8_t)(dat>>8);
        if (sel & 4) *(reinterpret_cast<uint8_t*>(w)+2) = (uint8_t)(dat>>16);
        if (sel & 8) *(reinterpret_cast<uint8_t*>(w)+3) = (uint8_t)(dat>>24);
    };

    Vp3_core_dot16_top *dut = new Vp3_core_dot16_top;
    dut->clk = 0; dut->reset = 1;
    dut->iBusWishbone_ACK = 0; dut->iBusWishbone_DAT_MISO = 0; dut->iBusWishbone_ERR = 0;
    dut->ext_dBus_ACK = 0; dut->ext_dBus_DAT_MISO = 0; dut->ext_dBus_ERR = 0;
    for (int i = 0; i < 16; ++i) { dut->clk = !dut->clk; dut->eval(); }
    dut->reset = 0;

    int i_wait = 0, d_wait = 0;
    uint64_t cyc = 0, dot4_txns = 0, start_cyc = 0;
    uint32_t cur_sess = 0, cur_p3 = 0, final_result = 0;
    std::vector<uint32_t> cur_toks;
    int tok_remaining = 0;
    bool done = false;
    uint32_t passed_cnt = 0, total_cnt = 0;

    while (!done && cyc < MAX_CYCLES) {
        // Low phase: settle combinational outputs
        dut->clk = 0;
        dut->iBusWishbone_ERR = 0;
        dut->ext_dBus_ERR = 0;
        dut->eval();

        // I-Bus Wishbone (with wait_cycles latency)
        bool icyc = dut->iBusWishbone_CYC && dut->iBusWishbone_STB;
        bool iack = icyc && (i_wait >= wait_cycles);
        dut->iBusWishbone_ACK = iack ? 1 : 0;
        dut->iBusWishbone_DAT_MISO = iack ? word(dut->iBusWishbone_ADR) : 0;

        // External D-Bus Wishbone (dot4_sel already masked inside RTL!)
        bool dcyc = dut->ext_dBus_CYC && dut->ext_dBus_STB;
        uint32_t dadr = dut->ext_dBus_ADR;
        bool is_io = dcyc && (dadr >= IO_BASE_WORD);
        bool dack = dcyc && (is_io || d_wait >= wait_cycles);
        dut->ext_dBus_ACK = dack ? 1 : 0;
        dut->ext_dBus_DAT_MISO = (dack && !is_io) ? word(dadr) : 0;
        dut->eval();

        // Rising edge
        if (dut->dot4_hit_o) dot4_txns++;
        if (iack) i_wait = 0; else if (icyc) i_wait++; else i_wait = 0;
        if (dack) {
            d_wait = 0;
            if (is_io && dut->ext_dBus_WE) {
                uint32_t off = (dadr - IO_BASE_WORD) << 2;
                uint32_t v = dut->ext_dBus_DAT_MOSI;
                if (off == 0x00) {
                    if ((v & 0xF0000000u) == 0xA0000000u) {
                        cur_sess = v & 0xFFFFu;
                        start_cyc = cyc;
                    } else if ((v & 0xF0000000u) == 0xB0000000u) {
                        cur_p3 = v & 0xFFFFu;
                    }
                } else if (off == 0x10) {
                    if ((v & 0xF0000000u) == 0xC0000000u) {
                        cur_toks.clear();
                        tok_remaining = v & 0xFFu;
                    } else if ((v & 0xF0000000u) == 0xD0000000u) {
                        uint32_t ok = v & 1u;
                        total_cnt++;
                        if (ok) passed_cnt++;
                        std::printf("SESSION idx=%u ok=%u p3_calls=%u cycles=%llu tokens=[",
                                    cur_sess, ok, cur_p3, (unsigned long long)(cyc - start_cyc));
                        for (size_t k = 0; k < cur_toks.size(); ++k)
                            std::printf("%s%u", k ? "," : "", cur_toks[k]);
                        std::printf("]\n");
                        std::fflush(stdout);
                    } else if (tok_remaining > 0) {
                        cur_toks.push_back(v);
                        tok_remaining--;
                    }
                } else if (off == 0x04) {
                    final_result = v;
                } else if (off == 0x08 && v == 0xDEADBEEFu) {
                    done = true;
                }
            } else if (!is_io && dut->ext_dBus_WE) {
                write_word(dadr, dut->ext_dBus_DAT_MOSI, dut->ext_dBus_SEL);
            }
        } else if (dcyc) {
            d_wait++;
        } else {
            d_wait = 0;
        }

        dut->clk = 1;
        dut->eval();
        cyc++;
    }

    std::printf("GOLDEN_RTL_SUMMARY wait_cycles=%d sessions=%u passed=%u final_result=%u dot4_hw_txns=%llu total_cycles=%llu done=%d\n",
                wait_cycles, total_cnt, passed_cnt, final_result,
                (unsigned long long)dot4_txns, (unsigned long long)cyc, done ? 1 : 0);
    delete dut;
    return (done && total_cnt == 13 && passed_cnt == 13 && final_result == 13 && dot4_txns > 0) ? 0 : 1;
}
