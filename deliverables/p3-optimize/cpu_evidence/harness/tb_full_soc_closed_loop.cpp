#include <verilated.h>
#include "Vfull_soc_tb_top.h"
#include "Vfull_soc_tb_top_full_soc_tb_top.h"
#include "Vfull_soc_tb_top_dfi_sdram_model.h"
#ifdef DEBUG_CPU
#include "Vfull_soc_tb_top_cpu_student_mini_physical_top_asic.h"
#include "Vfull_soc_tb_top_VexRiscv.h"
#endif

#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

double sc_time_stamp() { return 0.0; }

static void write_word128(VlWide<4> *mem, uint32_t byte_off, uint32_t val32) {
    uint32_t idx128 = byte_off >> 4;
    uint32_t lane32 = (byte_off >> 2) & 3u;
    mem[idx128].m_storage[lane32] = val32;
}

static void load_dram_bin(VlWide<4> *mem, size_t max_words128, const char *path) {
    std::ifstream ifs(path, std::ios::binary | std::ios::ate);
    if (!ifs) { std::fprintf(stderr, "Cannot open DRAM bin: %s\n", path); std::exit(2); }
    size_t sz = (size_t)ifs.tellg();
    if ((sz + 15u) / 16u > max_words128) {
        std::fprintf(stderr, "DRAM image too large: %zu bytes\n", sz); std::exit(2);
    }
    ifs.seekg(0);
    std::vector<uint8_t> buf(((sz + 15u) / 16u) * 16u, 0);
    ifs.read((char *)buf.data(), sz);
    for (size_t w = 0; w < buf.size() / 16u; ++w) {
        for (int k = 0; k < 4; ++k) {
            uint32_t v = 0;
            std::memcpy(&v, &buf[w * 16u + k * 4u], 4);
            mem[w].m_storage[k] = v;
        }
    }
}

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    const char *dram_path = nullptr;
    const char *out_path = nullptr;
    uint32_t shard_start = 0, shard_end = 0, mode = 0;
    bool has_shard = false;
    uint64_t max_cycles = 250000000ULL;
    bool debug = false;

    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--dram" && i + 1 < argc) dram_path = argv[++i];
        else if (a == "--out" && i + 1 < argc) out_path = argv[++i];
        else if (a == "--shard" && i + 2 < argc) {
            has_shard = true;
            shard_start = (uint32_t)std::strtoul(argv[++i], nullptr, 0);
            shard_end = (uint32_t)std::strtoul(argv[++i], nullptr, 0);
        } else if (a == "--mode" && i + 1 < argc) {
            mode = (uint32_t)std::strtoul(argv[++i], nullptr, 0);
        } else if (a == "--max-cycles" && i + 1 < argc) {
            max_cycles = std::strtoull(argv[++i], nullptr, 0);
        } else if (a == "--debug") {
            debug = true;
        }
    }
    if (!out_path) {
        std::fprintf(stderr, "Usage: %s [--dram file] [--shard start end] [--mode m] --out file +ROMDIR=dir\n", argv[0]);
        return 2;
    }

    auto *dut = new Vfull_soc_tb_top;
    auto *sdram_mem = &dut->full_soc_tb_top->u_sdram->mem[0];
    constexpr size_t MAX_WORDS128 = 1u << 20;
    if (dram_path) {
        load_dram_bin(sdram_mem, MAX_WORDS128, dram_path);
    }
    if (has_shard || mode != 0u) {
        write_word128(sdram_mem, 0x3FF000u, shard_start);
        write_word128(sdram_mem, 0x3FF004u, shard_end);
        write_word128(sdram_mem, 0x3FF008u, mode);
        write_word128(sdram_mem, 0x3FF00Cu, 0xCAFE0001u);
    }

    std::ofstream ofs(out_path);
    std::string line_buf;
    bool done = false;

    dut->sys_clk = 0;
    dut->asic_reset_i = 1;
    dut->serial_sink_valid = 0;
    dut->serial_sink_data = 0;
    dut->serial_source_ready = 1;
    dut->eval();

    auto t0 = std::chrono::steady_clock::now();
    uint64_t cyc = 0;
    for (; cyc < max_cycles && !done; ++cyc) {
        dut->asic_reset_i = (cyc < 16ULL) ? 1 : 0;
        dut->sys_clk = 0;
        dut->eval();
        dut->sys_clk = 1;
        dut->eval();
#ifdef DEBUG_CPU
        if (debug && ((cyc >= 15 && cyc < 120) || (cyc % 10000ULL == 0))) {
            auto *cpu = dut->full_soc_tb_top->actual->VexRiscv;
            std::printf("[DBG cyc=%llu] pc=%08x fire=%d rst=%d\n",
                (unsigned long long)cyc, cpu->lastStagePc, cpu->lastStageIsFiring, dut->asic_reset_i);
        }
#endif
        if (dut->serial_source_valid && dut->serial_source_ready) {
            char ch = (char)(dut->serial_source_data & 0xFFu);
            ofs.put(ch);
            if (ch == '\n') {
                if (line_buf == "SOC_DONE" ||
                    line_buf.rfind("STUDENT_NATIVE_CPU_COMPLETE ", 0) == 0 ||
                    line_buf.rfind("STUDENT_CPU_COMPLETE ", 0) == 0) {
                    done = true;
                }
                line_buf.clear();
            } else if (ch != '\r') {
                line_buf.push_back(ch);
            }
        }
    }
    auto t1 = std::chrono::steady_clock::now();
    double wall = std::chrono::duration<double>(t1 - t0).count();
    ofs.flush();
    dut->final();
    delete dut;

    std::printf("SOC_SIM_SUMMARY done=%d cycles=%llu wall_seconds=%.6f\n",
                done ? 1 : 0, (unsigned long long)cyc, wall);
    return done ? 0 : 3;
}
