// Unified Verilator harness for VexRiscv core RTL ablation, Nano 13-session timing,
// real RTL traffic/mcycle/minstret counters, and PC-sampled function-level profiling.
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

#include "Vp3_core_dot16_top.h"
#include "Vp3_core_dot16_top_VexRiscv.h"
#include "Vp3_core_dot16_top_p3_core_dot16_top.h"
#include "verilated.h"

static constexpr uint32_t MEM_WORDS    = 1u << 20;    // 4 MiB (0x000000..0x3FFFFF)
static constexpr uint32_t INPUT_WORD   = 0x00100000u >> 2;
static constexpr uint32_t IO_BASE_WORD = 0x3C000000u; // 0xF0000000 >> 2
static constexpr uint64_t MAX_CYCLES   = 800000000ull;

struct Sym {
    uint32_t start;
    uint32_t end;
    std::string name;
};

static std::vector<Sym> load_syms(const char *path) {
    std::vector<Sym> res;
    std::ifstream in(path);
    std::string line;
    while (std::getline(in, line)) {
        // Expect lines from: nm -n --defined-only ... formatted or parsed: addr type name
        std::istringstream iss(line);
        std::string addr_s, ty_s, name;
        if (!(iss >> addr_s >> ty_s >> name)) continue;
        if (ty_s != "t" && ty_s != "T") continue;
        uint32_t addr = (uint32_t)std::strtoul(addr_s.c_str(), nullptr, 16);
        res.push_back({addr, addr + 4u, name});
    }
    std::sort(res.begin(), res.end(), [](const Sym &a, const Sym &b){ return a.start < b.start; });
    for (size_t i = 0; i < res.size(); ++i) {
        if (i + 1 < res.size()) res[i].end = res[i + 1].start;
        else res[i].end = res[i].start + 0x10000u;
    }
    return res;
}

static size_t lookup_sym(const std::vector<Sym> &syms, uint32_t pc) {
    if (syms.empty()) return SIZE_MAX;
    auto it = std::upper_bound(syms.begin(), syms.end(), pc, [](uint32_t v, const Sym &s){ return v < s.start; });
    if (it == syms.begin()) return SIZE_MAX;
    --it;
    if (pc < it->end) return (size_t)(it - syms.begin());
    return SIZE_MAX;
}

static bool load_bin(const char *path, std::vector<uint32_t> &mem, uint32_t base_word) {
    FILE *f = std::fopen(path, "rb");
    if (!f) { std::perror(path); return false; }
    std::fseek(f, 0, SEEK_END); long n = std::ftell(f); std::fseek(f, 0, SEEK_SET);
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
        std::fprintf(stderr, "usage: %s ops|nano firmware.bin out.jsonl [--inputs inputs.bin] [--wait N] [--profile syms.nm prof.json]\n", argv[0]);
        return 2;
    }
    std::string mode = argv[1];
    const char *fw_path = argv[2];
    const char *out_path = argv[3];
    const char *inputs_path = nullptr;
    const char *syms_path = nullptr;
    const char *prof_path = nullptr;
    int wait_cycles = 0;
    for (int i = 4; i < argc; ++i) {
        if (!std::strcmp(argv[i], "--inputs") && i + 1 < argc) inputs_path = argv[++i];
        else if (!std::strcmp(argv[i], "--wait") && i + 1 < argc) wait_cycles = std::atoi(argv[++i]);
        else if (!std::strcmp(argv[i], "--profile") && i + 2 < argc) { syms_path = argv[++i]; prof_path = argv[++i]; }
    }

    std::vector<uint32_t> mem(MEM_WORDS, 0);
    if (!load_bin(fw_path, mem, 0)) return 2;
    if (inputs_path && !load_bin(inputs_path, mem, INPUT_WORD)) return 2;

    std::vector<Sym> syms;
    bool do_prof = (syms_path != nullptr && prof_path != nullptr);
    if (do_prof) syms = load_syms(syms_path);
    // 3 operator buckets: P1 (0..329), P2 (330..669), P3 (670..999)
    std::vector<uint64_t> prof_cyc[3], prof_ins[3];
    if (do_prof) {
        for (int b = 0; b < 3; ++b) {
            prof_cyc[b].assign(syms.size() + 1, 0);
            prof_ins[b].assign(syms.size() + 1, 0);
        }
    }

    FILE *out = std::fopen(out_path, "w");
    if (!out) { std::perror(out_path); return 2; }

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
    uint64_t cyc = 0, start_cyc = 0;
    uint64_t ibus_bytes = 0, dbus_bytes = 0, dot4_txns = 0;
    uint32_t passed_cnt = 0;
    bool in_case = false;
    int cur_op_bucket = -1;
    bool done = false;
    std::vector<uint32_t> stream;
    stream.reserve(128);

    auto t0 = std::chrono::steady_clock::now();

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

        if (in_case) {
            if (iack) ibus_bytes += 4;
            if (dut->dot4_hit_o) dot4_txns++;
            if (dack && !is_io) {
                uint8_t sel = dut->ext_dBus_SEL;
                dbus_bytes += __builtin_popcount((unsigned)(sel & 0xFu));
            }
            if (do_prof && cur_op_bucket >= 0) {
                uint32_t pc = dut->p3_core_dot16_top->u_cpu->lastStagePc;
                bool firing = dut->p3_core_dot16_top->u_cpu->lastStageIsFiring;
                size_t idx = lookup_sym(syms, pc);
                size_t slot = (idx == SIZE_MAX) ? syms.size() : idx;
                prof_cyc[cur_op_bucket][slot]++;
                if (firing) prof_ins[cur_op_bucket][slot]++;
            }
        }

        if (iack) i_wait = 0; else if (icyc) i_wait++; else i_wait = 0;
        if (dack) {
            d_wait = 0;
            if (is_io && dut->ext_dBus_WE) {
                uint32_t off = (dadr - IO_BASE_WORD) << 2;
                uint32_t v = dut->ext_dBus_DAT_MOSI;
                if (off == 0x00) {
                    in_case = true;
                    start_cyc = cyc;
                    ibus_bytes = dbus_bytes = dot4_txns = 0;
                    stream.clear();
                    if (mode == "ops") {
                        cur_op_bucket = (v < 330) ? 0 : (v < 670 ? 1 : 2);
                    } else {
                        cur_op_bucket = 2;
                    }
                } else if (off == 0x04) {
                    passed_cnt = v;
                } else if (off == 0x10) {
                    stream.push_back(v);
                } else if (off == 0x14) {
                    in_case = false;
                    uint64_t wall_cyc = cyc - start_cyc;
                    if (mode == "ops" && stream.size() >= 7) {
                        uint32_t ord = stream[0], st = stream[1], dc = stream[2], di = stream[3];
                        uint32_t cnt = stream[4], scnt = stream[5];
                        int32_t prim = (int32_t)stream[6];
                        std::fprintf(out, "{\"ordinal\":%u,\"status\":%u,\"cycles\":%u,\"wall_cycles\":%llu,\"instructions\":%u,"
                                          "\"ibus_bytes\":%llu,\"dbus_bytes\":%llu,\"dot4_hw_txns\":%llu,\"primitive\":%d,\"bits\":[",
                                     ord, st, dc, (unsigned long long)wall_cyc, di,
                                     (unsigned long long)ibus_bytes, (unsigned long long)dbus_bytes,
                                     (unsigned long long)dot4_txns, prim);
                        for (uint32_t j = 0; j < cnt && 7 + j < stream.size(); ++j)
                            std::fprintf(out, "%s%u", j ? "," : "", stream[7 + j]);
                        std::fprintf(out, "],\"selected\":[");
                        for (uint32_t j = 0; j < scnt && 7 + cnt + j < stream.size(); ++j)
                            std::fprintf(out, "%s%u", j ? "," : "", stream[7 + cnt + j]);
                        std::fprintf(out, "]}\n");
                    } else if (mode == "nano" && stream.size() >= 12) {
                        uint32_t s_idx = stream[0], ok = stream[1], dc = stream[2], di = stream[3];
                        uint32_t plen = stream[4], olen = stream[5];
                        uint32_t p1c = stream[6], p2c = stream[7], p3c = stream[8];
                        uint32_t op0 = stream[9], op1 = stream[10], op2 = stream[11];
                        std::fprintf(out, "{\"session\":%u,\"ok\":%u,\"cycles\":%u,\"wall_cycles\":%llu,\"instructions\":%u,"
                                          "\"ibus_bytes\":%llu,\"dbus_bytes\":%llu,\"dot4_hw_txns\":%llu,"
                                          "\"prompt_tokens\":%u,\"output_tokens\":%u,\"p1_calls\":%u,\"p2_calls\":%u,\"p3_calls\":%u,"
                                          "\"op_cycles\":[%u,%u,%u],\"tokens\":[",
                                     s_idx, ok, dc, (unsigned long long)wall_cyc, di,
                                     (unsigned long long)ibus_bytes, (unsigned long long)dbus_bytes, (unsigned long long)dot4_txns,
                                     plen, olen, p1c, p2c, p3c, op0, op1, op2);
                        for (uint32_t j = 0; j < olen && 12 + j < stream.size(); ++j)
                            std::fprintf(out, "%s%u", j ? "," : "", stream[12 + j]);
                        std::fprintf(out, "],\"step_cycles\":[");
                        for (uint32_t j = 0; j < olen && 12 + olen + j < stream.size(); ++j)
                            std::fprintf(out, "%s%u", j ? "," : "", stream[12 + olen + j]);
                        std::fprintf(out, "]}\n");
                    }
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

    auto t1 = std::chrono::steady_clock::now();
    double wall_s = std::chrono::duration<double>(t1 - t0).count();
    std::fclose(out);

    if (do_prof) {
        FILE *pf = std::fopen(prof_path, "w");
        if (pf) {
            const char *names[3] = {"p1", "p2", "p3"};
            std::fprintf(pf, "{\n");
            for (int b = 0; b < 3; ++b) {
                std::fprintf(pf, "  \"%s\": {\n    \"functions\": [\n", names[b]);
                bool first = true;
                for (size_t i = 0; i <= syms.size(); ++i) {
                    if (prof_cyc[b][i] == 0 && prof_ins[b][i] == 0) continue;
                    const char *sname = (i < syms.size()) ? syms[i].name.c_str() : "<unknown>";
                    if (!first) std::fprintf(pf, ",\n");
                    first = false;
                    std::fprintf(pf, "      {\"name\": \"%s\", \"cycles\": %llu, \"instructions\": %llu}",
                                 sname, (unsigned long long)prof_cyc[b][i], (unsigned long long)prof_ins[b][i]);
                }
                std::fprintf(pf, "\n    ]\n  }%s\n", b < 2 ? "," : "");
            }
            std::fprintf(pf, "}\n");
            std::fclose(pf);
        }
    }

    std::printf("CORE_SIM_SUMMARY mode=%s wait=%d passed=%u total_cycles=%llu wall_seconds=%.6f done=%d\n",
                mode.c_str(), wait_cycles, passed_cnt, (unsigned long long)cyc, wall_s, (int)done);
    delete dut;
    return done ? 0 : 1;
}
