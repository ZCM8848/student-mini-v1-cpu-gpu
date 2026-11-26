// Verilator C++ testbench for VexRiscv_Full_4k: single-cycle Wishbone SRAM +
// memory-mapped IO markers.  Counts cycles per P3 expert call.
//
// Usage: Vp3 <firmware.bin>
//
// Memory map:
//   0x00000000 .. 0x000FFFFF  unified I+D SRAM (1 MiB, zero-wait-state)
//   0xF0000000               MARK  (write v) -> testbench records (cycle, v)
//   0xF0000004               RESULT (write)
//   0xF0000008               DONE  (write 0xDEADBEEF -> stop)
//
// Firmware brackets each expert() call with:
//   MARK = 0xA0000000 | idx   (start)
//   MARK = 0xB0000000 | pass  (end)
// Testbench pairs them and prints "idx cycles pass".
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "VVexRiscv.h"
#include "VVexRiscv___024root.h"
#include "VVexRiscv_VexRiscv.h"
#include "verilated.h"

static constexpr uint32_t MEM_WORDS = 1u << 18;   // 256 KiB = 1 MiB
static constexpr uint32_t IO_BASE_WORD = 0x3C000000u; // 0xF0000000 >> 2
static constexpr uint32_t DOT4_BASE_WORD = 0x3C000400u; // 0xF0001000 >> 2
static constexpr uint64_t MAX_CYCLES = 200000000ull;

struct Mem {
    std::vector<uint32_t> words;
    Mem() : words(MEM_WORDS, 0) {}
};

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    if (argc < 2) { std::fprintf(stderr, "usage: %s firmware.bin\n", argv[0]); return 2; }

    // Load firmware bytes into memory (little-endian words).
    Mem mem;
    FILE *f = std::fopen(argv[1], "rb");
    if (!f) { std::perror("open firmware"); return 2; }
    std::fseek(f, 0, SEEK_END); long n = std::ftell(f); std::fseek(f, 0, SEEK_SET);
    std::vector<uint8_t> buf(n);
    if (std::fread(buf.data(), 1, n, f) != (size_t)n) { std::perror("read firmware"); return 2; }
    std::fclose(f);
    for (long i = 0; i + 3 < n; i += 4)
        mem.words[i >> 2] = (uint32_t)buf[i] | ((uint32_t)buf[i+1]<<8) |
                            ((uint32_t)buf[i+2]<<16) | ((uint32_t)buf[i+3]<<24);
    std::fprintf(stderr, "loaded %ld firmware bytes\n", n);

    VVexRiscv *dut = new VVexRiscv;
    dut->externalResetVector = 0;
    dut->timerInterrupt = 0;
    dut->softwareInterrupt = 0;
    dut->externalInterruptArray = 0;
    // p3_dot4 v2: 4 A registers + 1 B register.
    // Writes: 0x00=A0, 0x04=A1, 0x08=A2, 0x0C=A3, 0x10=B
    // Reads: 0x10=dot4(A0,B), 0x14=dot4(A1,B), 0x18=dot4(A2,B), 0x1C=dot4(A3,B)
    uint32_t dot4_a[4] = {0,0,0,0}, dot4_b = 0;
    auto sext8 = [](uint32_t w, int i) -> int32_t {
        int8_t b = (int8_t)((w >> (8*i)) & 0xff);
        return (int32_t)b;
    };
    auto dot4_compute = [&](uint32_t a, uint32_t b) -> int32_t {
        return sext8(a,0)*sext8(b,0) + sext8(a,1)*sext8(b,1)
             + sext8(a,2)*sext8(b,2) + sext8(a,3)*sext8(b,3);
    };

    auto word = [&](uint32_t adr) -> uint32_t { return adr < MEM_WORDS ? mem.words[adr] : 0; };
    auto write_word = [&](uint32_t adr, uint32_t dat, uint8_t sel) {
        if (adr >= MEM_WORDS) return;
        uint32_t *w = &mem.words[adr];
        if (sel & 1) *reinterpret_cast<uint8_t*>(w)     = (uint8_t)dat;
        if (sel & 2) *(reinterpret_cast<uint8_t*>(w)+1) = (uint8_t)(dat>>8);
        if (sel & 4) *(reinterpret_cast<uint8_t*>(w)+2) = (uint8_t)(dat>>16);
        if (sel & 8) *(reinterpret_cast<uint8_t*>(w)+3) = (uint8_t)(dat>>24);
    };

    // marker log + pairing state
    std::vector<std::tuple<int,uint64_t,int>> calls; // (idx, cycles, pass)
    bool expecting_start = true;
    uint64_t start_cycle = 0; int start_idx = 0;
    uint32_t final_result = 0xDEAD;
    bool done = false;

    uint64_t cyc = 0;
    // reset for 8 cycles
    dut->clk = 0; dut->reset = 1;
    for (int i = 0; i < 16; i++) { dut->clk = !dut->clk; dut->eval(); cyc += dut->clk; }
    dut->reset = 0;

    uint64_t trace_until = 0;
    uint64_t dwrite_print = 0;
    uint32_t last_io_off = 0xFFFFFFFFu;
    uint64_t last_io_cyc = 0;
    while (!done && cyc < MAX_CYCLES) {
        // combinational memory model for both buses
        // I-bus (read only)
        uint32_t iadr = dut->iBusWishbone_ADR;
        uint32_t icycle = dut->iBusWishbone_CYC && dut->iBusWishbone_STB;
        dut->iBusWishbone_ACK = icycle ? 1 : 0;
        dut->iBusWishbone_DAT_MISO = icycle ? word(iadr) : 0;
        dut->iBusWishbone_ERR = 0;

        uint32_t dadr = dut->dBusWishbone_ADR;
        uint32_t dcyc = dut->dBusWishbone_CYC && dut->dBusWishbone_STB;
        bool dwrite_now = dcyc && dut->dBusWishbone_WE;
        bool dot4_hit = dcyc && dadr >= DOT4_BASE_WORD && dadr <= DOT4_BASE_WORD + 7;
        if (dot4_hit) {
            // p3_dot4 v2: 4 A registers, 1 B register.
            // Writes: off 0x00=A0, 0x04=A1, 0x08=A2, 0x0C=A3, 0x10=B
            // Reads: off 0x10=dot4(A0,B), 0x14=dot4(A1,B), 0x18=dot4(A2,B), 0x1C=dot4(A3,B)
            uint32_t off = (dadr - DOT4_BASE_WORD) << 2;
            dut->dBusWishbone_ACK = 1;
            dut->dBusWishbone_ERR = 0;
            if (dut->dBusWishbone_WE) {
                // Write: latch register
                uint32_t val = dut->dBusWishbone_DAT_MOSI;
                switch (off) {
                    case 0x00: dot4_a[0] = val; break;
                    case 0x04: dot4_a[1] = val; break;
                    case 0x08: dot4_a[2] = val; break;
                    case 0x0C: dot4_a[3] = val; break;
                    case 0x10: dot4_b = val; break;
                }
                dut->dBusWishbone_DAT_MISO = 0;
            } else {
                // Read: return dot4 result selected by address
                int sel = (off >> 2) & 3; // off 0x10→sel=0, 0x14→1, 0x18→2, 0x1C→3
                dut->dBusWishbone_DAT_MISO = (uint32_t)dot4_compute(dot4_a[sel], dot4_b);
            }
        } else {
            if (dcyc && dadr >= IO_BASE_WORD) {
            // IO region: zero-wait-state ACK; capture writes once per (cyc,off)
            dut->dBusWishbone_ACK = 1;
            dut->dBusWishbone_DAT_MISO = 0;
            dut->dBusWishbone_ERR = 0;
            if (dwrite_now) {
                uint32_t off = (dadr - IO_BASE_WORD) << 2; // byte offset within IO
                if (off != last_io_off || cyc != last_io_cyc) {
                    last_io_off = off; last_io_cyc = cyc;
                    uint32_t v = dut->dBusWishbone_DAT_MOSI;
                    if (off == 0x00) { // MARK
                        uint32_t tag = v & 0xF0000000u;
                        if (tag == 0xA0000000u) {
                            expecting_start = false;
                            start_cycle = cyc; start_idx = (int)(v & 0xFFFFFFu);
                        } else if (tag == 0xB0000000u) {
                            uint64_t delta = cyc - start_cycle;
                            int pass = (int)(v & 1u);
                            calls.emplace_back(start_idx, delta, pass);
                            expecting_start = true;
                        }
                    } else if (off == 0x04) {
                        final_result = v;
                    } else if (off == 0x08) {
                        if (v == 0xDEADBEEFu) done = true;
                    }
                }
            }
            } else if (dcyc) {
                dut->dBusWishbone_ACK = 1;
                dut->dBusWishbone_ERR = 0;
                if (dut->dBusWishbone_WE)
                    write_word(dadr, dut->dBusWishbone_DAT_MOSI, dut->dBusWishbone_SEL);
                dut->dBusWishbone_DAT_MISO = word(dadr);
            } else {
                dut->dBusWishbone_ACK = 0;
                dut->dBusWishbone_DAT_MISO = 0;
                dut->dBusWishbone_ERR = 0;
            }
        }

        // clock edge
        if (cyc < trace_until) {
            VVexRiscv_VexRiscv *core = dut->rootp->VexRiscv;
            std::fprintf(stderr, "cyc=%llu iCYC=%d iSTB=%d iADR=%08x iACK=%d | dCYC=%d dSTB=%d dWE=%d dADR=%08x dACK=%d | booted=%d pc=%08x fetchValid=%d iBusCmdValid=%d zzAdr=%d fetcherHalt=%d\n",
                (unsigned long long)cyc,
                dut->iBusWishbone_CYC, dut->iBusWishbone_STB, (unsigned)dut->iBusWishbone_ADR,
                dut->iBusWishbone_ACK,
                dut->dBusWishbone_CYC, dut->dBusWishbone_STB, dut->dBusWishbone_WE,
                (unsigned)dut->dBusWishbone_ADR, dut->dBusWishbone_ACK,
                core->IBusCachedPlugin_fetchPc_booted, (unsigned)core->IBusCachedPlugin_fetchPc_pcReg,
                core->IBusCachedPlugin_fetchPc_output_valid, core->iBus_cmd_valid,
                core->_zz_iBusWishbone_ADR, core->IBusCachedPlugin_fetcherHalt);
        } else if (cyc % 1000000 == 0) {
            VVexRiscv_VexRiscv *core = dut->rootp->VexRiscv;
            std::fprintf(stderr, "heartbeat cyc=%llu pc=%08x calls=%zu dwrites=%llu\n",
                (unsigned long long)cyc, (unsigned)core->IBusCachedPlugin_fetchPc_pcReg, calls.size(), (unsigned long long)dwrite_print);
        }
        if (dut->dBusWishbone_CYC && dut->dBusWishbone_STB && dut->dBusWishbone_WE) {
            uint32_t da = dut->dBusWishbone_ADR;
            if (da >= 0x3C00000 && dwrite_print < 0) {
                uint32_t off = (da - 0x3C00000u) << 2;
                std::fprintf(stderr, "IOWRITE cyc=%llu off=%08x dat=%08x\n",
                    (unsigned long long)cyc, off, (unsigned)dut->dBusWishbone_DAT_MOSI);
                dwrite_print++;
            }
        }
        dut->clk = !dut->clk;
        dut->eval();
        if (dut->clk) cyc++;
    }

    // report
    uint64_t total_expert_cycles = 0;
    int passed = 0;
    for (auto &c : calls) {
        total_expert_cycles += std::get<1>(c);
        if (std::get<2>(c)) passed++;
        std::printf("call idx=%d cycles=%llu pass=%d\n",
                    std::get<0>(c), (unsigned long long)std::get<1>(c), std::get<2>(c));
    }
    std::printf("SUMMARY calls=%zu passed=%d total_expert_cycles=%llu final_result=%u "
                "end_cycle=%llu\n",
                calls.size(), passed, (unsigned long long)total_expert_cycles,
                final_result, (unsigned long long)cyc);
    delete dut;
    return (passed == (int)calls.size() && done) ? 0 : 1;
}
