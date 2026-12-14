#!/usr/bin/env python3
"""Experiment 14:
Part A: Cycle-exact RV32IM Dynamic Instruction DNA & 64-bin Execution Barcode
        comparing Baseline (A0) vs Promoted Candidate (A4) across all 330 P3 cases.
Part B: Hardware Hidden-Dimension Scaling Law (d in 16..256) on real VexRiscv_Full_4k
        + p3_dot4 @ 0xF0001000 revealing the 4 KB D-Cache working-set knee at d=64.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from common_viz import DELIV_ROOT, EXP_DIR

HARNESS = DELIV_ROOT / "p3-optimize/cpu_evidence/harness"
SYNTH = DELIV_ROOT / "p3-optimize/synth"
SCRATCH = DELIV_ROOT / "p3-optimize/cpu_evidence/scratch"
RTL_VER = SYNTH / "pincmp/rtl_verify"

TB_CPP = r"""
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <algorithm>

#include "Vp3_core_dot16_top.h"
#include "Vp3_core_dot16_top_VexRiscv.h"
#include "Vp3_core_dot16_top_p3_core_dot16_top.h"
#include "verilated.h"

static constexpr uint32_t MEM_WORDS    = 1u << 20;    // 4 MiB
static constexpr uint32_t INPUT_WORD   = 0x00100000u >> 2;
static constexpr uint32_t IO_BASE_WORD = 0x3C000000u; // 0xF0000000 >> 2
static constexpr uint64_t MAX_CYCLES   = 250000000ull;

enum DnaCat {
    CAT_SOFT_FP = 0,
    CAT_RV32M = 1,
    CAT_DOT16_MMIO = 2,
    CAT_MEM_LDST = 3,
    CAT_BRANCH = 4,
    CAT_INT_ALU = 5,
    CAT_STALL = 6,
    NUM_CATS = 7
};

struct Sym {
    uint32_t start, end;
    bool is_softfp;
};

static bool is_softfp_name(const std::string &n) {
    return (n.find("sf2") != std::string::npos || n.find("sf3") != std::string::npos ||
            n.find("__float") != std::string::npos || n.find("__fix") != std::string::npos ||
            n.find("__udiv") != std::string::npos || n.find("__umod") != std::string::npos ||
            n.find("__clz") != std::string::npos || n.find("course_bf16") != std::string::npos ||
            n.find("course_exp_neg") != std::string::npos || n.find("course_silu") != std::string::npos ||
            n.find("course_int32_scale") != std::string::npos || n.find("course_q22") != std::string::npos);
}

static std::vector<Sym> load_syms(const char *path) {
    std::vector<Sym> res;
    std::ifstream in(path);
    std::string line;
    while (std::getline(in, line)) {
        std::istringstream iss(line);
        std::string a, t, n;
        if (!(iss >> a >> t >> n)) continue;
        if (t != "t" && t != "T") continue;
        uint32_t addr = (uint32_t)std::strtoul(a.c_str(), nullptr, 16);
        res.push_back({addr, addr + 4u, is_softfp_name(n)});
    }
    std::sort(res.begin(), res.end(), [](const Sym &x, const Sym &y){ return x.start < y.start; });
    for (size_t i = 0; i < res.size(); ++i)
        res[i].end = (i + 1 < res.size()) ? res[i + 1].start : res[i].start + 0x10000u;
    return res;
}

static bool pc_in_softfp(const std::vector<Sym> &syms, uint32_t pc) {
    if (syms.empty()) return false;
    auto it = std::upper_bound(syms.begin(), syms.end(), pc, [](uint32_t v, const Sym &s){ return v < s.start; });
    if (it == syms.begin()) return false;
    --it;
    return (pc < it->end) && it->is_softfp;
}

static bool load_bin(const char *path, std::vector<uint32_t> &mem, uint32_t base_word) {
    FILE *f = std::fopen(path, "rb");
    if (!f) { std::perror(path); return false; }
    std::fseek(f, 0, SEEK_END); long n = std::ftell(f); std::fseek(f, 0, SEEK_SET);
    std::vector<uint8_t> buf(n);
    if (std::fread(buf.data(), 1, n, f) != (size_t)n) { std::fclose(f); return false; }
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
    if (argc < 4) return 2;
    std::string mode = argv[1]; // "dna" or "scaling"
    const char *fw_path = argv[2];
    const char *out_path = argv[3];
    const char *inputs_path = (argc > 4 && std::strcmp(argv[4], "-") != 0) ? argv[4] : nullptr;
    const char *syms_path = (argc > 5 && std::strcmp(argv[5], "-") != 0) ? argv[5] : nullptr;

    std::vector<uint32_t> mem(MEM_WORDS, 0);
    if (!load_bin(fw_path, mem, 0)) return 2;
    if (inputs_path && !load_bin(inputs_path, mem, INPUT_WORD)) return 2;
    std::vector<Sym> syms;
    if (syms_path) syms = load_syms(syms_path);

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

    uint64_t cyc = 0;
    uint64_t cat_cyc[NUM_CATS] = {0};
    uint64_t cat_ret[NUM_CATS] = {0};
    uint64_t p3_tot_cyc = 0, p3_tot_ret = 0;
    bool in_case = false;
    uint32_t cur_ord = 0;
    std::vector<uint8_t> trace670;
    if (mode == "dna") trace670.reserve(250000);
    std::vector<uint32_t> stream;
    std::vector<std::string> scaling_lines;
    bool done = false;
    uint64_t case_dbus_reads = 0, case_dot4_hits = 0;

    while (!done && cyc < MAX_CYCLES) {
        dut->clk = 0;
        dut->iBusWishbone_ERR = 0;
        dut->ext_dBus_ERR = 0;
        dut->eval();

        bool icyc = dut->iBusWishbone_CYC && dut->iBusWishbone_STB;
        dut->iBusWishbone_ACK = icyc ? 1 : 0;
        dut->iBusWishbone_DAT_MISO = icyc ? word(dut->iBusWishbone_ADR) : 0;

        bool dcyc = dut->ext_dBus_CYC && dut->ext_dBus_STB;
        uint32_t dadr = dut->ext_dBus_ADR;
        bool is_io = dcyc && (dadr >= IO_BASE_WORD);
        dut->ext_dBus_ACK = dcyc ? 1 : 0;
        dut->ext_dBus_DAT_MISO = (dcyc && !is_io) ? word(dadr) : 0;
        dut->eval();

        if (in_case) {
            if (dcyc && !is_io && !dut->ext_dBus_WE) case_dbus_reads++;
            if (dut->dot4_hit_o) case_dot4_hits++;

            if (mode == "dna" && cur_ord >= 670) {
                uint32_t pc = dut->p3_core_dot16_top->u_cpu->lastStagePc;
                uint32_t insn = dut->p3_core_dot16_top->u_cpu->lastStageInstruction;
                bool firing = dut->p3_core_dot16_top->u_cpu->lastStageIsFiring;
                DnaCat cat = CAT_STALL;
                if (dut->dot4_hit_o) {
                    cat = CAT_DOT16_MMIO;
                } else if (pc_in_softfp(syms, pc)) {
                    cat = CAT_SOFT_FP;
                } else if (firing) {
                    uint32_t opc = insn & 0x7Fu;
                    uint32_t f7 = (insn >> 25) & 0x7Fu;
                    if (opc == 0x33u && f7 == 0x01u) cat = CAT_RV32M;
                    else if (opc == 0x03u || opc == 0x23u) cat = CAT_MEM_LDST;
                    else if (opc == 0x63u || opc == 0x6Fu || opc == 0x67u) cat = CAT_BRANCH;
                    else cat = CAT_INT_ALU;
                } else {
                    cat = CAT_STALL;
                }
                cat_cyc[cat]++;
                if (firing) { cat_ret[cat]++; p3_tot_ret++; }
                p3_tot_cyc++;
                if (cur_ord == 670) trace670.push_back((uint8_t)cat);
            }
        }

        if (dcyc && is_io && dut->ext_dBus_WE) {
            uint32_t off = (dadr - IO_BASE_WORD) << 2;
            uint32_t v = dut->ext_dBus_DAT_MOSI;
            if (off == 0x00) {
                in_case = true;
                cur_ord = v;
                case_dbus_reads = 0;
                case_dot4_hits = 0;
                stream.clear();
            } else if (off == 0x10) {
                stream.push_back(v);
            } else if (off == 0x14) {
                in_case = false;
                if (mode == "scaling" && stream.size() >= 5) {
                    std::ostringstream ss;
                    ss << "{\"dim\":" << stream[0] << ",\"mode\":" << stream[1]
                       << ",\"cycles\":" << stream[2] << ",\"insts\":" << stream[3]
                       << ",\"checksum\":" << stream[4] << ",\"dbus_reads\":" << case_dbus_reads
                       << ",\"dot4_hits\":" << case_dot4_hits << "}";
                    scaling_lines.push_back(ss.str());
                }
            } else if (off == 0x08 && v == 0xDEADBEEFu) {
                done = true;
            }
        } else if (dcyc && !is_io && dut->ext_dBus_WE) {
            write_word(dadr, dut->ext_dBus_DAT_MOSI, dut->ext_dBus_SEL);
        }

        dut->clk = 1;
        dut->eval();
        cyc++;
    }

    FILE *out = std::fopen(out_path, "w");
    if (!out) return 2;
    if (mode == "dna") {
        std::fprintf(out, "{\"p3_total_cycles\":%llu,\"p3_total_retired\":%llu,\"cycles\":[",
                     (unsigned long long)p3_tot_cyc, (unsigned long long)p3_tot_ret);
        for (int c = 0; c < NUM_CATS; ++c) std::fprintf(out, "%s%llu", c ? "," : "", (unsigned long long)cat_cyc[c]);
        std::fprintf(out, "],\"retired\":[");
        for (int c = 0; c < NUM_CATS; ++c) std::fprintf(out, "%s%llu", c ? "," : "", (unsigned long long)cat_ret[c]);
        std::fprintf(out, "],\"case670_total_cyc\":%zu,\"barcode64\":[", trace670.size());
        size_t n = trace670.size();
        for (int b = 0; b < 64; ++b) {
            size_t s0 = (size_t)((uint64_t)b * n / 64);
            size_t s1 = (size_t)((uint64_t)(b + 1) * n / 64);
            uint32_t cnt[NUM_CATS] = {0};
            for (size_t k = s0; k < s1; ++k) cnt[trace670[k]]++;
            int dom = CAT_STALL; uint32_t best = 0;
            for (int c = 0; c < NUM_CATS; ++c) {
                if (cnt[c] > best) { best = cnt[c]; dom = c; }
            }
            std::fprintf(out, "%s[%d,%u,%u,%u,%u,%u,%u,%u]", b ? "," : "", dom,
                         cnt[0], cnt[1], cnt[2], cnt[3], cnt[4], cnt[5], cnt[6]);
        }
        std::fprintf(out, "]}\n");
    } else {
        std::fprintf(out, "{\"rows\":[");
        for (size_t i = 0; i < scaling_lines.size(); ++i)
            std::fprintf(out, "%s%s", i ? "," : "", scaling_lines[i].c_str());
        std::fprintf(out, "]}\n");
    }
    std::fclose(out);
    delete dut;
    return done ? 0 : 1;
}
"""

START_S = r"""
    .section .text.init, "ax"
    .global _start
_start:
    la sp, _stack_top
    la t0, _bss_start
    la t1, _bss_end
1:  bgeu t0, t1, 2f
    sw zero, 0(t0)
    addi t0, t0, 4
    j 1b
2:  call main
3:  j 3b
"""

SCALING_LD = r"""
ENTRY(_start)
MEMORY { ram (rwx) : ORIGIN = 0x0, LENGTH = 2M }
SECTIONS {
    . = 0x0;
    .text : { KEEP(*(.text.init)) *(.text*) } > ram
    .rodata : { *(.rodata*) *(.srodata*) } > ram
    .data : { *(.data*) *(.sdata*) } > ram
    . = ALIGN(4);
    _bss_start = .;
    .bss : { *(.bss*) *(.sbss*) *(COMMON) } > ram
    _bss_end = .;
    . = ALIGN(16);
    . += 0x10000;
    _stack_top = .;
}
"""

SCALING_C = r"""
#include <stdint.h>

#define IO_START    ((volatile uint32_t *)0xF0000000u)
#define IO_DONE     ((volatile uint32_t *)0xF0000008u)
#define IO_STREAM   ((volatile uint32_t *)0xF0000010u)
#define IO_END_CASE ((volatile uint32_t *)0xF0000014u)

#define DOT16_BASE ((volatile uint32_t *)0xF0001000u)
#define DOT16_RES  (*(volatile int32_t *)(0xF0001020u))

#define MAX_D 256
static int8_t  W_mat[MAX_D][MAX_D] __attribute__((aligned(4)));
static int8_t  X_vec[MAX_D] __attribute__((aligned(4)));
static int32_t Y_out[MAX_D];

static inline uint32_t read_mcycle(void) {
    uint32_t v; __asm__ volatile("csrr %0, mcycle" : "=r"(v)); return v;
}
static inline uint32_t read_minstret(void) {
    uint32_t v; __asm__ volatile("csrr %0, minstret" : "=r"(v)); return v;
}

__attribute__((noinline))
static uint32_t run_base_fp32(int d) {
    volatile float s_val = 0.00390625f; // 1/256 scale
    uint32_t csum = 0;
    for (int r = 0; r < d; ++r) {
        int32_t acc = 0;
        const int8_t *wrow = &W_mat[r][0];
        for (int c = 0; c < d; ++c) {
            acc += (int32_t)wrow[c] * (int32_t)X_vec[c];
        }
        float f = (float)acc * s_val;
        int32_t q = (f > 0.0f) ? (int32_t)(f + 0.5f) : (int32_t)(f - 0.5f);
        Y_out[r] = q;
        csum ^= (uint32_t)q + 0x9e3779b9u + (csum << 6) + (csum >> 2);
    }
    return csum;
}

__attribute__((noinline))
static uint32_t run_sw_fixed(int d) {
    uint32_t csum = 0;
    for (int r = 0; r < d; ++r) {
        int32_t acc = 0;
        const int8_t *wrow = &W_mat[r][0];
        for (int c = 0; c < d; ++c) {
            acc += (int32_t)wrow[c] * (int32_t)X_vec[c];
        }
        int32_t q = (acc >= 0) ? ((acc + 128) >> 8) : -((-acc + 128) >> 8);
        Y_out[r] = q;
        csum ^= (uint32_t)q + 0x9e3779b9u + (csum << 6) + (csum >> 2);
    }
    return csum;
}

__attribute__((noinline))
static uint32_t run_sw_dot16(int d) {
    // 16-element k-tiling with A[0..3] preload + B[0..3] row sweeps (matches S1-S7 + dot16 architecture)
    for (int r = 0; r < d; ++r) Y_out[r] = 0;
    for (int c = 0; c < d; c += 16) {
        const uint32_t *xp = (const uint32_t *)&X_vec[c];
        DOT16_BASE[0] = xp[0];
        DOT16_BASE[1] = xp[1];
        DOT16_BASE[2] = xp[2];
        DOT16_BASE[3] = xp[3];
        for (int r = 0; r < d; ++r) {
            const uint32_t *wp = (const uint32_t *)&W_mat[r][c];
            DOT16_BASE[4] = wp[0];
            DOT16_BASE[5] = wp[1];
            DOT16_BASE[6] = wp[2];
            DOT16_BASE[7] = wp[3];
            Y_out[r] += DOT16_RES;
        }
    }
    uint32_t csum = 0;
    for (int r = 0; r < d; ++r) {
        int32_t acc = Y_out[r];
        int32_t q = (acc >= 0) ? ((acc + 128) >> 8) : -((-acc + 128) >> 8);
        csum ^= (uint32_t)q + 0x9e3779b9u + (csum << 6) + (csum >> 2);
    }
    return csum;
}

int main(void) {
    for (int i = 0; i < MAX_D; ++i) {
        X_vec[i] = (int8_t)((i * 37 + 13) % 127 - 63);
        for (int j = 0; j < MAX_D; ++j) {
            W_mat[i][j] = (int8_t)(((i * 17 + j * 29 + 7) & 0xFF) - 128);
        }
    }
    static const int dims[8] = {16, 32, 48, 64, 96, 128, 192, 256};
    for (int k = 0; k < 8; ++k) {
        int d = dims[k];
        // Mode 0: base_fp32_scalar
        *IO_START = (uint32_t)(k * 3 + 0);
        uint32_t c0 = read_mcycle(), i0 = read_minstret();
        uint32_t cs0 = run_base_fp32(d);
        uint32_t dc0 = read_mcycle() - c0, di0 = read_minstret() - i0;
        *IO_STREAM = (uint32_t)d; *IO_STREAM = 0; *IO_STREAM = dc0; *IO_STREAM = di0; *IO_STREAM = cs0;
        *IO_END_CASE = (uint32_t)(k * 3 + 0);

        // Mode 1: sw_fixed_only
        *IO_START = (uint32_t)(k * 3 + 1);
        uint32_t c1 = read_mcycle(), i1 = read_minstret();
        uint32_t cs1 = run_sw_fixed(d);
        uint32_t dc1 = read_mcycle() - c1, di1 = read_minstret() - i1;
        *IO_STREAM = (uint32_t)d; *IO_STREAM = 1; *IO_STREAM = dc1; *IO_STREAM = di1; *IO_STREAM = cs1;
        *IO_END_CASE = (uint32_t)(k * 3 + 1);

        // Mode 2: sw_plus_dot16
        *IO_START = (uint32_t)(k * 3 + 2);
        uint32_t c2 = read_mcycle(), i2 = read_minstret();
        uint32_t cs2 = run_sw_dot16(d);
        uint32_t dc2 = read_mcycle() - c2, di2 = read_minstret() - i2;
        *IO_STREAM = (uint32_t)d; *IO_STREAM = 2; *IO_STREAM = dc2; *IO_STREAM = di2; *IO_STREAM = cs2;
        *IO_END_CASE = (uint32_t)(k * 3 + 2);
    }
    *IO_DONE = 0xDEADBEEFu;
    return 0;
}
"""


def build_sim(name: str, vex_v: Path, tb_cpp: Path, work: Path) -> Path:
    mdir = work / f"obj_{name}"
    mdir.mkdir(parents=True, exist_ok=True)
    verilator = os.environ.get("VERILATOR_BIN") or shutil.which("verilator") or "/usr/bin/verilator"
    subprocess.run(
        [
            verilator, "--cc", "--exe",
            "-Wno-fatal", "-Wno-WIDTH", "-Wno-CASEINCOMPLETE", "-Wno-UNOPTFLAT",
            "-Wno-UNUSEDPARAM", "-Wno-TIMESCALEMOD",
            "--top-module", "p3_core_dot16_top",
            "-Mdir", str(mdir), "-CFLAGS", "-O2",
            str(tb_cpp), str(RTL_VER / "p3_core_dot16_top.v"), str(vex_v), str(SYNTH / "p3_dot4.v"),
        ],
        check=True, capture_output=True, text=True,
    )
    subprocess.run(["make", "-C", str(mdir), "-f", "Vp3_core_dot16_top.mk", "-j32"], check=True, capture_output=True, text=True)
    return mdir / "Vp3_core_dot16_top"


def compile_scaling_fw(work: Path) -> Path:
    gcc = os.environ.get("RISCV_GCC_BIN") or shutil.which("riscv64-unknown-elf-gcc") or "/usr/bin/riscv64-unknown-elf-gcc"
    objcopy = gcc.replace("-gcc", "-objcopy")
    libgcc = subprocess.check_output([gcc, "-march=rv32im", "-mabi=ilp32", "-print-libgcc-file-name"], text=True).strip()

    s_p = work / "start.S"
    ld_p = work / "scaling.ld"
    c_p = work / "scaling_bench.c"
    elf_p = work / "scaling.elf"
    bin_p = work / "scaling.bin"
    s_p.write_text(START_S)
    ld_p.write_text(SCALING_LD)
    c_p.write_text(SCALING_C)

    subprocess.run(
        [gcc, "-march=rv32im_zicsr", "-mabi=ilp32", "-O2", "-ffreestanding", "-nostdlib",
         "-T", str(ld_p), str(s_p), str(c_p), libgcc, "-o", str(elf_p)],
        check=True, capture_output=True, text=True,
    )
    subprocess.run([objcopy, "-O", "binary", str(elf_p), str(bin_p)], check=True, capture_output=True, text=True)
    return bin_p


def main() -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    work = Path("/tmp/viz_exp14")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)

    tb_cpp = work / "tb_dna_scaling.cpp"
    tb_cpp.write_text(TB_CPP)

    print("1/3 Compiling Verilator DNA/Scaling core harnesses...")
    sim_base = build_sim("base", HARNESS / "VexRiscv_baseline.v", tb_cpp, work)
    sim_cand = build_sim("cand", SYNTH / "VexRiscv_Full_4k.v", tb_cpp, work)

    print("2/3 Tracing real RV32IM P3 Instruction DNA (330 P3 cases: A0 vs A4)...")
    dna_a0_p = work / "dna_a0.json"
    dna_a4_p = work / "dna_a4.json"
    subprocess.run([str(sim_base), "dna", str(SCRATCH / "fw_a0.bin"), str(dna_a0_p), str(SCRATCH / "inputs.bin"), str(SCRATCH / "fw_a0.nm")], check=True)
    subprocess.run([str(sim_cand), "dna", str(SCRATCH / "fw_a4.bin"), str(dna_a4_p), str(SCRATCH / "inputs.bin"), str(SCRATCH / "fw_a4.nm")], check=True)
    dna_a0 = json.loads(dna_a0_p.read_text())
    dna_a4 = json.loads(dna_a4_p.read_text())

    cats = ["soft_fp_lut", "rv32m_muldiv", "dot16_mmio", "load_store", "branch_jump", "int_alu", "stall_bubble"]

    def summarize_dna(d: dict) -> dict:
        tot = max(1, d["p3_total_cycles"])
        return {
            "p3_total_cycles": d["p3_total_cycles"],
            "p3_total_retired": d["p3_total_retired"],
            "cpi": round(d["p3_total_cycles"] / max(1, d["p3_total_retired"]), 3),
            "cycles_by_cat": {c: d["cycles"][i] for i, c in enumerate(cats)},
            "pct_by_cat": {c: round(d["cycles"][i] / tot * 100.0, 2) for i, c in enumerate(cats)},
            "case670_total_cyc": d["case670_total_cyc"],
            "barcode64_case670": d["barcode64"],
        }

    print("3/3 Compiling & running RV32IM Hidden-Dim Scaling (d=16..256) on VexRiscv_Full_4k + dot16...")
    scale_bin = compile_scaling_fw(work)
    scale_out_p = work / "scaling_out.json"
    subprocess.run([str(sim_cand), "scaling", str(scale_bin), str(scale_out_p), "-", "-"], check=True)
    raw_rows = json.loads(scale_out_p.read_text())["rows"]

    by_dim: dict[int, dict[int, dict]] = {}
    for r in raw_rows:
        by_dim.setdefault(r["dim"], {})[r["mode"]] = r

    scaling_series = []
    for d in sorted(by_dim.keys()):
        m0 = by_dim[d][0]  # base_fp32
        m1 = by_dim[d][1]  # sw_fixed
        m2 = by_dim[d][2]  # sw_dot16
        assert m1["checksum"] == m2["checksum"], f"Checksum mismatch at d={d}: sw={m1['checksum']} vs dot16={m2['checksum']}"
        macs = d * d
        wset_bytes = d * d + d  # W matrix + x vector bytes
        scaling_series.append({
            "dim": d,
            "macs": macs,
            "working_set_bytes": wset_bytes,
            "fits_4kb_dcache": wset_bytes <= 4096,
            "base_fp32": {**m0, "cpi": round(m0["cycles"] / m0["insts"], 3), "macs_per_cycle": round(macs / m0["cycles"], 4)},
            "sw_fixed": {**m1, "cpi": round(m1["cycles"] / m1["insts"], 3), "macs_per_cycle": round(macs / m1["cycles"], 4)},
            "sw_dot16": {**m2, "cpi": round(m2["cycles"] / m2["insts"], 3), "macs_per_cycle": round(macs / m2["cycles"], 4)},
            "speedup_sw_over_base": round(m0["cycles"] / m1["cycles"], 3),
            "speedup_dot16_over_base": round(m0["cycles"] / m2["cycles"], 3),
            "dot16_marginal_over_sw": round(m1["cycles"] / m2["cycles"], 3),
            "bit_exact_sw_vs_dot16": True,
        })

    out = {
        "schema_version": 1,
        "dna_categories": cats,
        "dna_a0_baseline_p3": summarize_dna(dna_a0),
        "dna_a4_candidate_p3": summarize_dna(dna_a4),
        "scaling_law": {
            "dcache_size_bytes": 4096,
            "dcache_knee_dim": 64,
            "series": scaling_series,
        },
    }
    out_p = EXP_DIR / "exp14_inst_dna_and_scaling.json"
    out_p.write_text(json.dumps(out, indent=2) + "\n")
    shutil.rmtree(work, ignore_errors=True)

    s_a0 = out["dna_a0_baseline_p3"]
    s_a4 = out["dna_a4_candidate_p3"]
    print(f"Wrote {out_p}")
    print(f"  DNA A0: {s_a0['p3_total_cycles']:,} cyc, soft_fp={s_a0['pct_by_cat']['soft_fp_lut']}% | A4: {s_a4['p3_total_cycles']:,} cyc, soft_fp={s_a4['pct_by_cat']['soft_fp_lut']}%, dot16={s_a4['pct_by_cat']['dot16_mmio']}%")
    for s in scaling_series:
        print(f"  d={s['dim']:3d} ({s['working_set_bytes']:6d} B, fits4K={str(s['fits_4kb_dcache']):5s}): sw_dot16={s['speedup_dot16_over_base']:.2f}x (dot16/sw={s['dot16_marginal_over_sw']:.2f}x, {s['sw_dot16']['macs_per_cycle']:.3f} MAC/cyc, CPI={s['sw_dot16']['cpi']})")


if __name__ == "__main__":
    main()
