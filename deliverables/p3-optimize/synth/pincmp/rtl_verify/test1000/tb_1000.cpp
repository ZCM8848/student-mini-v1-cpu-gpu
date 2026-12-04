// Verilator testbench for running ALL 1000 source/ CPU tests on REAL p3_core_dot16_top
// (modified VexRiscv_Full_4k.v with m2sPipe bypass + real p3_dot4.v dot16 hardware).
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "Vp3_core_dot16_top.h"
#include "verilated.h"

static constexpr uint32_t MEM_WORDS    = 1u << 20;    // 4 MiB (0x000000..0x3FFFFF)
static constexpr uint32_t INPUT_WORD   = 0x00100000u >> 2;
static constexpr uint32_t IO_BASE_WORD = 0x3C000000u; // 0xF0000000 >> 2
static constexpr uint64_t MAX_CYCLES   = 600000000ull;

static bool load_file(const char *path, std::vector<uint32_t> &mem, uint32_t base_word) {
    FILE *f = std::fopen(path, "rb");
    if (!f) { std::perror(path); return false; }
    std::fseek(f, 0, SEEK_END);
    long n = std::ftell(f);
    std::fseek(f, 0, SEEK_SET);
    std::vector<uint8_t> buf(n);
    if (std::fread(buf.data(), 1, n, f) != (size_t)n) { std::perror("fread"); std::fclose(f); return false; }
    std::fclose(f);
    for (long i = 0; i < n; i += 4) {
        uint32_t w = 0;
        for (int b = 0; b < 4 && i + b < n; ++b) w |= ((uint32_t)buf[i + b]) << (8 * b);
        uint32_t idx = base_word + (uint32_t)(i >> 2);
        if (idx < mem.size()) mem[idx] = w;
    }
    return true;
}

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    if (argc < 4) {
        std::fprintf(stderr, "usage: %s firmware.bin inputs.bin out.jsonl [--wait N]\n", argv[0]);
        return 2;
    }
    int wait_cycles = 0;
    for (int i = 4; i + 1 < argc; ++i) {
        if (std::strcmp(argv[i], "--wait") == 0) wait_cycles = std::atoi(argv[i + 1]);
    }

    std::vector<uint32_t> mem(MEM_WORDS, 0);
    if (!load_file(argv[1], mem, 0)) return 2;
    if (!load_file(argv[2], mem, INPUT_WORD)) return 2;

    FILE *out = std::fopen(argv[3], "w");
    if (!out) { std::perror(argv[3]); return 2; }

    auto word = [&](uint32_t adr) -> uint32_t { return adr < MEM_WORDS ? mem[adr] : 0; };
    auto write_word = [&](uint32_t adr, uint32_t dat, uint8_t sel) {
        if (adr >= MEM_WORDS) return;
        uint32_t *w = &mem[adr];
        if (sel & 1) *reinterpret_cast<uint8_t*>(w)     = (uint8_t)dat;
        if (sel & 2) *(reinterpret_cast<uint8_t*>(w)+1) = (uint8_t)(dat >> 8);
        if (sel & 4) *(reinterpret_cast<uint8_t*>(w)+2) = (uint8_t)(dat >> 16);
        if (sel & 8) *(reinterpret_cast<uint8_t*>(w)+3) = (uint8_t)(dat >> 24);
    };

    Vp3_core_dot16_top *dut = new Vp3_core_dot16_top;
    dut->clk = 0; dut->reset = 1;
    dut->iBusWishbone_ACK = 0; dut->iBusWishbone_DAT_MISO = 0; dut->iBusWishbone_ERR = 0;
    dut->ext_dBus_ACK = 0; dut->ext_dBus_DAT_MISO = 0; dut->ext_dBus_ERR = 0;
    for (int i = 0; i < 16; ++i) { dut->clk = !dut->clk; dut->eval(); }
    dut->reset = 0;

    int i_wait = 0, d_wait = 0;
    uint64_t cyc = 0, dot4_txns = 0, start_cyc = 0;
    bool done = false;
    uint32_t cases_done = 0;
    std::vector<uint32_t> stream;
    stream.reserve(64);

    while (!done && cyc < MAX_CYCLES) {
        dut->clk = 0;
        dut->iBusWishbone_ERR = 0;
        dut->ext_dBus_ERR = 0;
        dut->eval();

        bool icyc = dut->iBusWishbone_CYC && dut->iBusWishbone_STB;
        bool iack = icyc && (i_wait >= wait_cycles);
        dut->iBusWishbone_ACK = iack ? 1 : 0;
        dut->iBusWishbone_DAT_MISO = iack ? word(dut->iBusWishbone_ADR) : 0;

        bool dcyc = dut->ext_dBus_CYC && dut->ext_dBus_STB;
        uint32_t dadr = dut->ext_dBus_ADR;
        bool is_io = dcyc && (dadr >= IO_BASE_WORD);
        bool dack = dcyc && (is_io || d_wait >= wait_cycles);
        dut->ext_dBus_ACK = dack ? 1 : 0;
        dut->ext_dBus_DAT_MISO = (dack && !is_io) ? word(dadr) : 0;
        dut->eval();

        if (dut->dot4_hit_o) dot4_txns++;
        if (iack) i_wait = 0; else if (icyc) i_wait++; else i_wait = 0;
        if (dack) {
            d_wait = 0;
            if (is_io && dut->ext_dBus_WE) {
                uint32_t off = (dadr - IO_BASE_WORD) << 2;
                uint32_t v = dut->ext_dBus_DAT_MOSI;
                if (off == 0x00) {
                    start_cyc = cyc;
                    stream.clear();
                } else if (off == 0x10) {
                    stream.push_back(v);
                } else if (off == 0x14) {
                    uint64_t elapsed = cyc - start_cyc;
                    if (stream.size() >= 5) {
                        uint32_t ord = stream[0], st = stream[1], cnt = stream[2], scnt = stream[3];
                        int32_t prim = (int32_t)stream[4];
                        std::fprintf(out, "{\"ordinal\":%u,\"status\":%u,\"cycles\":%llu,\"primitive\":%d,\"bits\":[",
                                     ord, st, (unsigned long long)elapsed, prim);
                        for (uint32_t j = 0; j < cnt && 5 + j < stream.size(); ++j)
                            std::fprintf(out, "%s%u", j ? "," : "", stream[5 + j]);
                        std::fprintf(out, "],\"selected\":[");
                        for (uint32_t j = 0; j < scnt && 5 + cnt + j < stream.size(); ++j)
                            std::fprintf(out, "%s%u", j ? "," : "", stream[5 + cnt + j]);
                        std::fprintf(out, "]}\n");
                    }
                    cases_done++;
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

    std::fclose(out);
    std::printf("RTL_1000_SUMMARY wait_cycles=%d cases_done=%u dot4_hw_txns=%llu total_cycles=%llu done=%d\n",
                wait_cycles, cases_done, (unsigned long long)dot4_txns, (unsigned long long)cyc, (int)done);
    delete dut;
    return (done && cases_done == 1000) ? 0 : 1;
}
