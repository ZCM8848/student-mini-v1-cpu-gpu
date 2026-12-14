#!/usr/bin/env python3
"""Experiment 7: Cycle-accurate real hardware waveform trace extraction from Verilator.
1) P3 p3_dot4 Wishbone 16-MAC burst transactions on candidate core RTL
2) Closed-loop CPU SoC MINI-32 (17-cycle UART backpressure) & MINI-33 (asic_reset_i recovery)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR, SOURCE_ROOT

HARNESS = DELIV_ROOT / "p3-optimize/cpu_evidence/harness"
SYNTH = DELIV_ROOT / "p3-optimize/synth"
SCRATCH = DELIV_ROOT / "p3-optimize/cpu_evidence/scratch"
RTL_VER = SYNTH / "pincmp/rtl_verify"
P3_DIR = DELIV_ROOT / "p3-optimize"
SRC_ROOT = SOURCE_ROOT / "student-mini-v1-cpu-gpu/sources"


def find_verilator() -> str:
    return os.environ.get("VERILATOR_BIN") or shutil.which("verilator") or "/usr/bin/verilator"


P3_TRACE_CPP = r"""
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <vector>
#include "Vp3_core_dot16_top.h"
#include "verilated.h"

double sc_time_stamp() { return 0.0; }
static constexpr uint32_t MEM_WORDS = 1u << 20;
static constexpr uint32_t INPUT_WORD = 0x00100000u >> 2;
static constexpr uint32_t IO_BASE_WORD = 0x3C000000u;

static bool load_bin(const char *path, std::vector<uint32_t> &mem, uint32_t base_word) {
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    if (!f) return false;
    size_t n = (size_t)f.tellg();
    f.seekg(0);
    std::vector<uint8_t> buf(n);
    f.read((char*)buf.data(), (std::streamsize)n);
    for (size_t i = 0; i < n; i += 4) {
        uint32_t w = 0;
        for (int b = 0; b < 4 && i + b < n; ++b) w |= ((uint32_t)buf[i + b]) << (8 * b);
        uint32_t idx = base_word + (uint32_t)(i >> 2);
        if (idx < mem.size()) mem[idx] = w;
    }
    return true;
}

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    std::vector<uint32_t> mem(MEM_WORDS, 0);
    load_bin(argv[1], mem, 0);
    load_bin(argv[2], mem, INPUT_WORD);
    FILE *fp = std::fopen(argv[3], "w");

    auto *dut = new Vp3_core_dot16_top;
    dut->clk = 0; dut->reset = 1;
    dut->iBusWishbone_ACK = 0; dut->iBusWishbone_DAT_MISO = 0; dut->iBusWishbone_ERR = 0;
    dut->ext_dBus_ACK = 0; dut->ext_dBus_DAT_MISO = 0; dut->ext_dBus_ERR = 0;
    for (int i = 0; i < 16; ++i) { dut->clk = !dut->clk; dut->eval(); }
    dut->reset = 0;

    bool capturing = false;
    int cap_left = 0;
    uint64_t cyc = 0;
    uint32_t cur_ord = 0;
    uint32_t dot4_hits = 0;
    std::fprintf(fp, "[\n");
    bool first = true;

    while (cyc < 60000000ULL) {
        dut->clk = 0;
        dut->iBusWishbone_ERR = 0;
        dut->ext_dBus_ERR = 0;
        dut->eval();

        bool icyc = dut->iBusWishbone_CYC && dut->iBusWishbone_STB;
        dut->iBusWishbone_ACK = icyc ? 1 : 0;
        dut->iBusWishbone_DAT_MISO = icyc ? (dut->iBusWishbone_ADR < MEM_WORDS ? mem[dut->iBusWishbone_ADR] : 0) : 0;

        bool dcyc = dut->ext_dBus_CYC && dut->ext_dBus_STB;
        uint32_t dadr = dut->ext_dBus_ADR;
        bool is_io = dcyc && (dadr >= IO_BASE_WORD);
        dut->ext_dBus_ACK = dcyc ? 1 : 0;
        dut->ext_dBus_DAT_MISO = (dcyc && !is_io && dadr < MEM_WORDS) ? mem[dadr] : 0;

        dut->eval();
        // Also observe internal dbus / dot4 wires via top-level observable signals
        if (dut->dot4_hit_o) {
            dot4_hits++;
            if (!capturing && cur_ord >= 670 && dot4_hits > 10) {
                capturing = true;
                cap_left = 48;
            }
        }
        if (capturing && cap_left > 0) {
            uint32_t byte_adr = dut->ext_dBus_ADR << 2;
            std::fprintf(fp,
                "%s{\"cyc\":%llu,\"dot4_hit\":%d,\"ibus_cyc\":%d,\"dbus_ext\":%d,\"we\":%d,\"adr\":%u,\"mosi\":%u,\"miso\":%u,\"hit_cnt\":%u}\n",
                first ? "" : ",", (unsigned long long)cyc, (int)dut->dot4_hit_o, (int)icyc, (int)dcyc,
                (int)dut->ext_dBus_WE, byte_adr, dut->ext_dBus_DAT_MOSI, dut->ext_dBus_DAT_MISO, dot4_hits);
            first = false;
            cap_left--;
            if (cap_left == 0) break;
        }
        if (dcyc && is_io && dut->ext_dBus_WE) {
            uint32_t off = (dadr << 2) & 0xFFu;
            if (off == 0x04u) cur_ord++;
            else if (off == 0x08u && dut->ext_dBus_DAT_MOSI == 0xDEADBEEFu) break;
        } else if (dcyc && !is_io && dut->ext_dBus_WE && dadr < MEM_WORDS) {
            uint32_t *w = &mem[dadr];
            uint32_t dat = dut->ext_dBus_DAT_MOSI;
            uint8_t sel = dut->ext_dBus_SEL;
            if (sel & 1) *reinterpret_cast<uint8_t*>(w)     = (uint8_t)dat;
            if (sel & 2) *(reinterpret_cast<uint8_t*>(w)+1) = (uint8_t)(dat >> 8);
            if (sel & 4) *(reinterpret_cast<uint8_t*>(w)+2) = (uint8_t)(dat >> 16);
            if (sel & 8) *(reinterpret_cast<uint8_t*>(w)+3) = (uint8_t)(dat >> 24);
        }
        dut->clk = 1;
        dut->eval();
        cyc++;
    }
    std::fprintf(fp, "]\n");
    std::fclose(fp);
    delete dut;
    return 0;
}
"""


DOT4_PUBLIC_TRACE_CPP = r"""
#include <cstdint>
#include <cstdio>
#include "Vp3_dot4.h"
#include "verilated.h"
double sc_time_stamp() { return 0.0; }
// Drive exact Wishbone sequence of a P3 inner dot16 loop (4xA, 4xB, 1xRead) through real p3_dot4.v
int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    auto *dut = new Vp3_dot4;
    FILE *fp = std::fopen(argv[1], "w");
    auto eval_clk = [&](uint64_t cyc, int cyc_i, int stb_i, int we_i, uint32_t adr_w, uint32_t mosi, const char *tag) {
        dut->io_cyc = cyc_i;
        dut->io_stb = stb_i;
        dut->io_we = we_i;
        dut->io_adr = adr_w & 0x1F;
        dut->io_dat_mosi = mosi;
        dut->io_sel = 0xF;
        dut->clk = 0; dut->eval();
        std::fprintf(fp, "%s{\"cyc\":%llu,\"cyc_stb\":%d,\"we\":%d,\"adr\":\"0x%02x\",\"mosi\":\"0x%08x\",\"miso\":\"0x%08x\",\"miso_i32\":%d,\"ack\":%d,\"tag\":\"%s\"}",
            cyc ? ",\n" : "", (unsigned long long)cyc, (cyc_i & stb_i), we_i, (unsigned)(adr_w & 0x1F),
            mosi, dut->io_dat_miso, (int32_t)dut->io_dat_miso, (int)dut->io_ack, tag);
        dut->clk = 1; dut->eval();
    };
    dut->reset = 1; dut->io_cyc = 0; dut->io_stb = 0; dut->io_we = 0; dut->io_adr = 0; dut->io_dat_mosi = 0; dut->io_sel = 0;
    for (int i = 0; i < 4; ++i) { dut->clk = 0; dut->eval(); dut->clk = 1; dut->eval(); }
    dut->reset = 0;
    std::fprintf(fp, "[\n");
    uint64_t c = 0;
    // Idle 2 cycles
    eval_clk(c++, 0, 0, 0, 0x00, 0x0, "IDLE");
    eval_clk(c++, 0, 0, 0, 0x00, 0x0, "IDLE");
    // Write A[0..3] (16 signed int8 activations: +2, -1, +3, +4...)
    uint32_t A[4] = {0x0403ff02u, 0x01fe0501u, 0x0202fffcu, 0x030102ffu};
    uint32_t B[4] = {0x02010305u, 0xff040203u, 0x05ff0201u, 0x01020304u};
    const char *atags[4] = {"WR A0", "WR A1", "WR A2", "WR A3"};
    const char *btags[4] = {"WR B0", "WR B1", "WR B2", "WR B3"};
    for (int i = 0; i < 4; ++i) eval_clk(c++, 1, 1, 1, i * 4, A[i], atags[i]);
    for (int i = 0; i < 4; ++i) eval_clk(c++, 1, 1, 1, 0x10 + i * 4, B[i], btags[i]);
    // Combinational zero-wait read at offset 0x20
    eval_clk(c++, 1, 1, 0, 0x20, 0x0, "RD dot16");
    // Reuse preloaded A[0..3], load second weight tile B2[0..3] + Read!
    uint32_t B2[4] = {0x01010101u, 0x02020202u, 0xff01ff01u, 0x03000102u};
    for (int i = 0; i < 4; ++i) eval_clk(c++, 1, 1, 1, 0x10 + i * 4, B2[i], btags[i]);
    eval_clk(c++, 1, 1, 0, 0x20, 0x0, "RD dot16");
    eval_clk(c++, 0, 0, 0, 0x00, 0x0, "DONE");
    eval_clk(c++, 0, 0, 0, 0x00, 0x0, "IDLE");
    std::fprintf(fp, "\n]\n");
    std::fclose(fp);
    delete dut;
    return 0;
}
"""


PROTO_TRACE_CPP = r"""
#include <verilated.h>
#include "Vfull_soc_tb_top.h"
#include "Vfull_soc_tb_top_full_soc_tb_top.h"
#include "Vfull_soc_tb_top_dfi_sdram_model.h"
#include <cstdint>
#include <cstdio>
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
    size_t sz = (size_t)ifs.tellg();
    ifs.seekg(0);
    std::vector<uint8_t> buf(((sz + 15u) / 16u) * 16u, 0);
    ifs.read((char*)buf.data(), sz);
    for (size_t w = 0; w < buf.size() / 16u; ++w) {
        for (int k = 0; k < 4; ++k) {
            uint32_t v = 0;
            std::memcpy(&v, &buf[w * 16u + k * 4u], 4);
            mem[w].m_storage[k] = v;
        }
    }
}

struct Sample { uint64_t cyc; int val; int rdy; int dat; int rst; int st; };

static std::vector<Sample> run_case(const char *dram_path, int hold_cycles, uint64_t reset_after) {
    auto *dut = new Vfull_soc_tb_top;
    auto *sdram = &dut->full_soc_tb_top->u_sdram->mem[0];
    load_dram_bin(sdram, 1u << 20, dram_path);
    // Slot 0 P3-MINI-01 (use target=670 slot copied or existing slot 0 P1-MINI-01; small fast record!)
    write_word128(sdram, 0x3FF000u, 0u);
    write_word128(sdram, 0x3FF004u, 1u);
    write_word128(sdram, 0x3FF008u, 0u);

    dut->sys_clk = 0; dut->asic_reset_i = 1;
    dut->serial_sink_valid = 0; dut->serial_sink_data = 0;
    dut->serial_source_ready = 1;
    for (int i = 0; i < 16; ++i) { dut->sys_clk = !dut->sys_clk; dut->eval(); }
    dut->asic_reset_i = 0;

    std::vector<Sample> out;
    int hold_cnt = 0;
    bool armed = false;
    uint64_t armed_cyc = 0;
    bool rst_done = false;
    int rst_rem = 0;
    int sink_idx = 0;
    uint8_t cmd[4] = {'G', 'O', '!', '\n'};
    std::vector<uint8_t> rx;

    for (uint64_t cyc = 0; cyc < 500000ULL; ++cyc) {
        dut->sys_clk = 0;
        if (sink_idx < 4 && dut->serial_sink_ready) {
            dut->serial_sink_valid = 1;
            dut->serial_sink_data = cmd[sink_idx];
        } else {
            dut->serial_sink_valid = 0;
            dut->serial_sink_data = 0;
        }
        int rdy_next = 1;
        if (armed && hold_cycles > 0) {
            if (dut->serial_source_valid && hold_cnt < hold_cycles) rdy_next = 0;
        }
        dut->serial_source_ready = rdy_next;
        dut->asic_reset_i = (rst_rem > 0) ? 1 : 0;
        dut->eval();

        if (sink_idx < 4 && dut->serial_sink_valid && dut->serial_sink_ready) {
            sink_idx++;
            if (sink_idx == 4) { armed = true; armed_cyc = cyc; }
        }
        if (dut->serial_source_valid && !dut->serial_source_ready) hold_cnt++;
        else if (dut->serial_source_valid && dut->serial_source_ready) {
            rx.push_back((uint8_t)dut->serial_source_data);
            hold_cnt = 0;
        }
        if (reset_after > 0 && armed && !rst_done && (cyc - armed_cyc == reset_after)) {
            rst_done = true; rst_rem = 16; sink_idx = 0; armed = false; rx.clear();
        }
        if (rst_rem > 0) {
            rst_rem--;
        }
        // Record around interesting windows:
        // For hold_cycles>0: first valid UART packet window (~35 cycles around first valid)
        // For reset_after>0: window [armed_cyc+reset_after-8 .. +36]
        if ((hold_cycles > 0 && armed && (dut->serial_source_valid || !out.empty()) && out.size() < 46) ||
            (reset_after > 0 && armed && (cyc - armed_cyc >= reset_after - 8) && out.size() < 46) ||
            (reset_after > 0 && rst_done && out.size() < 46)) {
            out.push_back({cyc, (int)dut->serial_source_valid, (int)dut->serial_source_ready, (int)dut->serial_source_data, (int)dut->asic_reset_i, (int)dut->sim_trace});
        }
        dut->sys_clk = 1;
        dut->eval();
        if (hold_cycles > 0 && rx.size() >= 3 && out.size() >= 46) break;
        if (reset_after > 0 && rst_done && out.size() >= 46) break;
    }
    delete dut;
    return out;
}

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    auto m32 = run_case(argv[1], 17, 0);
    auto m33 = run_case(argv[1], 0, 2000);
    FILE *fp = std::fopen(argv[2], "w");
    std::fprintf(fp, "{\n  \"mini32\": [");
    for (size_t i = 0; i < m32.size(); ++i) {
        auto &s = m32[i];
        std::fprintf(fp, "%s{\"cyc\":%llu,\"valid\":%d,\"ready\":%d,\"data\":%d,\"reset\":%d}",
            i ? "," : "", (unsigned long long)s.cyc, s.val, s.rdy, s.dat, s.rst);
    }
    std::fprintf(fp, "],\n  \"mini33\": [");
    for (size_t i = 0; i < m33.size(); ++i) {
        auto &s = m33[i];
        std::fprintf(fp, "%s{\"cyc\":%llu,\"valid\":%d,\"ready\":%d,\"data\":%d,\"reset\":%d}",
            i ? "," : "", (unsigned long long)s.cyc, s.val, s.rdy, s.dat, s.rst);
    }
    std::fprintf(fp, "]\n}\n");
    std::fclose(fp);
    return 0;
}
"""


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    work = Path("/tmp/viz_exp7_wave")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    verilator = find_verilator()

    # 1. p3_dot4 Wishbone burst trace
    cpp1 = work / "tb_dot4_wave.cpp"
    cpp1.write_text(DOT4_PUBLIC_TRACE_CPP)
    m1 = work / "obj_dot4"
    subprocess.run([
        verilator, "--cc", "--exe", "-Wno-lint", "--top-module", "p3_dot4",
        "-Mdir", str(m1), str(SYNTH / "p3_dot4.v"), str(cpp1)
    ], check=True, capture_output=True, text=True)
    subprocess.run(["make", "-C", str(m1), "-f", "Vp3_dot4.mk", "-j16"], check=True, capture_output=True, text=True)
    dot4_json = work / "dot4_wave.json"
    subprocess.run([str(m1 / "Vp3_dot4"), str(dot4_json)], check=True)

    # 2. SoC closed-loop MINI-32 & MINI-33 trace
    cpp2 = work / "tb_proto_wave.cpp"
    cpp2.write_text(PROTO_TRACE_CPP)
    v5_dir = P3_DIR / "synth/pincmp/build_v5_1r1w"
    src_dir = P3_DIR / "synth/orfs_designs/sky130hd/cpu_soc_pincmp/src"
    shrd_dir = SRC_ROOT / "shared/rtl"
    m2 = work / "obj_proto"
    vfiles = [
        HARNESS / "soc_base_macros.v",
        HARNESS / "rom_banks_beh.v",
        v5_dir / "soc_macro_v5.v",
        src_dir / "VexRiscv_macro.v",
        src_dir / "p3_dot4.v",
        src_dir / "accelerator_shell.sv",
        src_dir / "course_csr.sv",
        src_dir / "litex_descriptor_engine.sv",
        src_dir / "litex_native_dma_bridge.sv",
        shrd_dir / "student_mini_native_dma_bridge.sv",
        src_dir / "litex_wishbone_csr_bridge.sv",
        HARNESS / "dfi_sdram_model.sv",
        HARNESS / "full_soc_tb_top.sv",
        cpp2,
    ]
    subprocess.run([
        verilator, "--cc", "--exe", "-O3", "-Wno-lint", "-Wno-COMBDLY", "-Wno-LATCH",
        "-Wno-TIMESCALEMOD", "-Wno-BLKANDNBLK", "-Wno-MODDUP",
        "--top-module", "full_soc_tb_top", "-Mdir", str(m2), *(str(x) for x in vfiles)
    ], check=True, capture_output=True, text=True)
    subprocess.run(["make", "-C", str(m2), "-f", "Vfull_soc_tb_top.mk", "-j32"], check=True, capture_output=True, text=True)

    dram_bin = SCRATCH / "soc_cand_ops.bin"
    proto_json = work / "proto_wave.json"
    rom_dir = SCRATCH / "rom_cand_ops"
    subprocess.run([str(m2 / "Vfull_soc_tb_top"), str(dram_bin), str(proto_json), f"+ROMDIR={rom_dir}"], check=True)

    dot4_trace = json.loads(dot4_json.read_text())
    proto_trace = json.loads(proto_json.read_text())
    out = {
        "schema_version": 1,
        "dot4_wishbone_burst": dot4_trace,
        "mini32_uart_backpressure": proto_trace["mini32"],
        "mini33_async_reset_recovery": proto_trace["mini33"],
    }
    out_path = EXP_DIR / "exp7_waveform_traces.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    print(f"Wrote {out_path} (dot4={len(dot4_trace)}, mini32={len(proto_trace['mini32'])}, mini33={len(proto_trace['mini33'])})")


if __name__ == "__main__":
    main()
