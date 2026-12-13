#include <verilated.h>
#include "Vfull_soc_tb_top.h"
#include "Vfull_soc_tb_top_full_soc_tb_top.h"
#include "Vfull_soc_tb_top_dfi_sdram_model.h"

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
    const char *proto_str = nullptr;
    long target = -1;
    uint64_t max_cycles = 5000000ULL;

    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--dram" && i + 1 < argc) dram_path = argv[++i];
        else if (a == "--out" && i + 1 < argc) out_path = argv[++i];
        else if (a == "--target" && i + 1 < argc) target = std::strtol(argv[++i], nullptr, 0);
        else if (a == "--protocol" && i + 1 < argc) proto_str = argv[++i];
        else if (a == "--max-cycles" && i + 1 < argc) max_cycles = std::strtoull(argv[++i], nullptr, 0);
    }

    long prob = 0, seed = 0, hold = 0, reset_after = 0;
    if (!dram_path || !out_path || !proto_str || target < 0 ||
        std::sscanf(proto_str, "%ld,%ld,%ld,%ld", &prob, &seed, &hold, &reset_after) != 4) {
        std::fprintf(stderr, "Usage: %s --dram file --target ord --protocol prob256,seed,hold,reset_after --out file +ROMDIR=dir\n", argv[0]);
        return 2;
    }

    auto *dut = new Vfull_soc_tb_top;
    auto *sdram_mem = &dut->full_soc_tb_top->u_sdram->mem[0];
    constexpr size_t MAX_WORDS128 = 1u << 20;
    load_dram_bin(sdram_mem, MAX_WORDS128, dram_path);

    // Place frozen target record (1936 bytes = 121 x 16B words) into slot 0.
    constexpr size_t REC_WORDS128 = 1936u / 16u;
    static_assert(1936u % 16u == 0u, "Record size must be 16-byte aligned");
    if (target != 0) {
        size_t src_base = (size_t)target * REC_WORDS128;
        if (src_base + REC_WORDS128 > MAX_WORDS128) {
            std::fprintf(stderr, "Target ordinal out of range: %ld\n", target);
            return 2;
        }
        for (size_t w = 0; w < REC_WORDS128; ++w) {
            for (int k = 0; k < 4; ++k) {
                sdram_mem[w].m_storage[k] = sdram_mem[src_base + w].m_storage[k];
            }
        }
    }

    // Run only slot 0 (start=0, end=1, mode=0).
    write_word128(sdram_mem, 0x3FF000u, 0u);
    write_word128(sdram_mem, 0x3FF004u, 1u);
    write_word128(sdram_mem, 0x3FF008u, 0u);
    write_word128(sdram_mem, 0x3FF00Cu, 0xCAFE0001u);

    std::ofstream ofs(out_path);
    std::string line_buf;

    uint32_t state = seed ? (uint32_t(seed) ^ 0x9e3779b9u) : 1u;
    long held = 0;
    long completions = 0;
    long completions_before_reset = 0;
    int64_t reset_cycle = -1;
    int64_t armed_at = -1;
    long reset_left = 0;
    long lines_after_reset = 0;
    long stalled = 0;
    long violations = 0;
    long accepted = 0;
    bool reset_done = false;
    bool prev_wait = false;
    bool done = false;
    char prev_data = 0;

    dut->sys_clk = 0;
    dut->asic_reset_i = 1;
    dut->serial_sink_valid = 0;
    dut->serial_sink_data = 0;
    dut->serial_source_ready = 1;
    dut->eval();

    auto t0 = std::chrono::steady_clock::now();
    uint64_t cyc = 0;
    for (; cyc < max_cycles && !done; ++cyc) {
        bool boot_rst = (cyc < 16ULL);
        if (reset_after > 0 && !reset_done && armed_at >= 0 && (int64_t)cyc - armed_at == reset_after) {
            reset_cycle = (int64_t)cyc;
            reset_left = 16;
            reset_done = true;
        }
        bool tb_rst = (reset_left > 0);
        if (reset_left > 0) --reset_left;
        if (tb_rst) {
            line_buf.clear();
            held = 0;
        }
        dut->asic_reset_i = (boot_rst || tb_rst) ? 1 : 0;

        bool ready = true;
        if (prob > 0) {
            state ^= state << 13;
            state ^= state >> 17;
            state ^= state << 5;
            ready = (long)(state & 0xffu) >= prob;
        }
        dut->serial_source_ready = ready ? 1 : 0;
        dut->eval();

        bool valid = (dut->serial_source_valid != 0);
        char value = (char)(dut->serial_source_data & 0xFFu);
        if (hold > 0 && valid && held < hold) {
            dut->serial_source_ready = 0;
            ready = false;
            ++held;
            dut->eval();
        }
        if (prev_wait && (!valid || value != prev_data)) {
            ++violations;
        }
        bool take = valid && ready;
        if (valid && !ready) {
            ++stalled;
        }
        prev_wait = valid && !ready && !dut->asic_reset_i;
        prev_data = value;

        dut->sys_clk = 1;
        dut->eval();

        if (take) {
            ++accepted;
            held = 0;
            ofs.put(value);
            if (value == '\n') {
                if (reset_done) ++lines_after_reset;
                if (armed_at < 0 && !reset_done && line_buf.rfind("{\"probe_status\":", 0) == 0) {
                    armed_at = (int64_t)cyc;
                }
                if (line_buf.rfind("{\"ordinal\":0,", 0) == 0) {
                    ++completions;
                    if (reset_after > 0 && !reset_done) {
                        ++completions_before_reset;
                    }
                }
                if (line_buf == "SOC_DONE") {
                    if (reset_after == 0 || reset_done) {
                        done = true;
                    }
                }
                line_buf.clear();
            } else if (value != '\r') {
                line_buf.push_back(value);
            }
        }

        dut->sys_clk = 0;
        dut->eval();
    }
    auto t1 = std::chrono::steady_clock::now();
    double wall = std::chrono::duration<double>(t1 - t0).count();
    ofs.flush();
    dut->final();
    delete dut;

    std::printf(
        "STUDENT_CPU_PROTOCOL target=%ld prob256=%ld seed=%ld hold=%ld reset_after=%ld "
        "completions=%ld completions_before_reset=%ld reset_cycle=%lld armed_cycle=%lld "
        "lines_after_reset=%ld stalled_cycles=%ld stability_violations=%ld accepted_bytes=%ld "
        "cycles=%llu done=%d wall_seconds=%.6f\n",
        target, prob, seed, hold, reset_after,
        completions, completions_before_reset, (long long)reset_cycle, (long long)armed_at,
        lines_after_reset, stalled, violations, accepted,
        (unsigned long long)cyc, done ? 1 : 0, wall);
    std::fflush(stdout);

    bool ok = done && completions == 1 && violations == 0 && completions_before_reset == 0 &&
              (reset_after == 0 || (reset_done && reset_cycle > armed_at));
    return ok ? 0 : 3;
}
