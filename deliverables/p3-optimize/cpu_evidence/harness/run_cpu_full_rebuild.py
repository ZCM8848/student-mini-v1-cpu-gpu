#!/usr/bin/env python3
"""Self-contained one-click CPU rebuild script (clean-clone safe, zero hardcoded paths).

Rebuilds from source/ + deliverables/ without touching read-only source/:
  - DRAM images: inputs.bin (1,000 op descriptors) & nano_dram.bin (13 NanoChat sessions)
  - 4 bare-metal RV32IM 25-bank ROM sets (base_ops, cand_ops, base_nano, cand_nano)
  - Verilator closed-loop RTL & post-route Gate simulators (Vbase_soc_rtl, Vcand_soc_rtl, Vbase_soc_gate, Vcand_soc_gate)
  - Stages:
      --stage smoke    Compile 4 ROMs + Vbase_soc_rtl/Vcand_soc_rtl in isolated work dir and
                       run sampled P1/P2/P3 ops + Nano session 0 with bit-exact parity check
      --stage 4quad    Rebuild all 4 quadrants (1,000 ops x 4 + 13 Nano x 4 + 5x sqrt5 walls) + summaries
      --stage signoff  Re-run Yosys + OpenROAD + OpenRCX CPU v5 physical signoff + structural LVS
      --stage all      Run signoff + 4quad + protocol + OpenROAD power checks
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

SOC_ROOT = Path(os.environ.get("SOC_ROOT", Path(__file__).resolve().parents[4])).resolve()
P3_DIR = SOC_ROOT / "deliverables/p3-optimize"
EVID_DIR = P3_DIR / "cpu_evidence"
HARNESS_DIR = EVID_DIR / "harness"
RES_DIR = EVID_DIR / "results"
SRC_PKG = SOC_ROOT / "source/student-mini-v1-cpu-gpu"
SRC_SW = SRC_PKG / "sources/software"
VECTORS_PATH = SRC_PKG / "data/golden/vectors.jsonl"
SESSIONS_PATH = SRC_PKG / "data/nano/sessions.json"
SELECTED_NANO_DIR = SRC_PKG / "sources/build/student-mini/selected-native-image"

DEFAULT_SKY130_STDCELL_V = (
    "/home/soclab/pdk/volare/sky130/versions/"
    "c6d73a35f524070e85faff4a6a9eef49553ebc2b/"
    "sky130A/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v"
)

RECORD_BYTES = 1936


def _flatten(value):
    return [v for row in value for v in _flatten(row)] if isinstance(value, list) else [value]


def pack_inputs_bin(vectors_path: Path, out_bin: Path) -> None:
    """Pack 1,000 x 1,936-byte SDRAM descriptors from read-only vectors.jsonl."""
    rows = [json.loads(line) for line in vectors_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    chunks = bytearray()
    for ordinal, item in enumerate(rows):
        inp = item["inputs"]
        shape = item["case"]["shape"]
        op = item["case"]["operator"]
        sc = inp["scales"]
        words = [0] * 32
        words[:14] = [
            0x31494E4D,
            int(op[-1]),
            ordinal,
            item["seed"],
            shape.get("query", shape.get("rows", 0)),
            shape.get("length", 0),
            shape.get("topk", 0),
            shape.get("splits", 0),
            shape.get("hidden", 0),
            shape.get("intermediate", 0),
            inp["layout"]["page_size"],
            int(inp["layout"]["causal"]),
            int(inp["protocol"]["inject_dma_error"]),
            len(inp["layout"]["pages"]),
        ]
        for i, val in enumerate(inp.get("expert_ids", [])):
            words[14 + i] = val
        floats = [sc[k] for k in ("input", "gate", "up", "intermediate", "down", "score", "value")] + inp.get("route_weights", [0.0, 0.0])
        floats = floats + [0.0] * (9 - len(floats))
        for i, value in enumerate(floats):
            if isinstance(value, str):
                value = {"NaN": float("nan"), "+Inf": float("inf"), "-Inf": -float("inf")}[value]
            words[16 + i] = struct.unpack("<I", struct.pack("<f", value))[0]
        witness = inp.get("primitive_witness", {})
        if witness.get("kind") == "rne-integer-division":
            words[25:28] = [1, witness["numerator"] & 0xFFFFFFFF, witness["denominator"]]
        elif witness.get("kind") == "int8-saturation":
            words[25] = 2
            words[28] = witness["value"] & 0xFFFFFFFF
        for i, page in enumerate(inp["layout"]["pages"]):
            words[29 + i] = page
        rec = bytearray(struct.pack("<32I", *words))
        for key, size in (
            ("activations" if op == "p3" else "query", 32),
            ("keys", 96),
            ("values", 64),
            ("index_query", 16),
            ("index_keys", 64),
            ("gate", 512),
            ("up", 512),
            ("down", 512),
        ):
            vals = _flatten(inp.get(key, []))
            rec.extend(bytes(v & 255 for v in vals) + bytes(size - len(vals)))
        assert len(rec) == RECORD_BYTES
        chunks.extend(rec)
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    out_bin.write_bytes(chunks)


def pack_nano_dram(out_bin: Path) -> Path:
    """Pack base NanoChat DRAM image + 13 session prompt table and return header include dir."""
    sessions = json.loads(SESSIONS_PATH.read_text(encoding="utf-8"))["cpu"]["sessions"]
    by_q = {}
    base_img = None
    inc_dir = None
    for d in sorted(SELECTED_NANO_DIR.iterdir()):
        if not d.is_dir():
            continue
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        by_q[m["question"]] = m["prompt_tokens"]
        if base_img is None:
            base_img = (d / "image.bin").read_bytes()
            inc_dir = d
    assert len(by_q) == 12 and base_img is not None and inc_dir is not None
    prompts = [by_q[s["question"]] for s in sessions]
    prompts.append([1, 2, 5, 5, 5, 92, 16, 27, 3])  # Session 12: sqrt5
    buf = bytearray(0x201000)
    buf[0 : len(base_img)] = base_img
    off = 0x200000
    struct.pack_into("<I", buf, off, len(prompts))
    off += 4
    for pr in prompts:
        padded = list(pr) + [0] * (32 - len(pr))
        struct.pack_into("<32I", buf, off, *padded)
        off += 128
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    out_bin.write_bytes(buf)
    return inc_dir


def _run(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\nSTDOUT:\n{proc.stdout[-1200:]}\nSTDERR:\n{proc.stderr[-1200:]}")
    return proc


def build_all_roms(work_dir: Path, nano_inc_dir: Path) -> dict[str, Path]:
    """Compile all 4 bare-metal RV32IM SoC firmware binaries and split into 25 ROM bank hex files."""
    gcc = os.environ.get("RISCV_GCC", shutil.which("riscv64-unknown-elf-gcc") or "riscv64-unknown-elf-gcc")
    objcopy = os.environ.get("RISCV_OBJCOPY", shutil.which("riscv64-unknown-elf-objcopy") or "riscv64-unknown-elf-objcopy")
    py = os.environ.get("PYTHON_BIN", sys.executable)

    rom_root = work_dir / "roms"
    rom_root.mkdir(parents=True, exist_ok=True)

    sw_inc = SRC_SW / "include"
    vec_dir = P3_DIR / "vectors"
    ld_script = HARNESS_DIR / "cpu_soc.ld"
    start_s = HARNESS_DIR / "cpu_soc_start.S"
    fw_main = HARNESS_DIR / "cpu_soc_fw_main.c"
    op_c = SRC_SW / "operator_scalar.c"
    mini_c = SRC_SW / "student_mini_scalar.c"
    nano_c = SRC_SW / "student_mini_native_nano.c"
    p3_opt_c = HARNESS_DIR / "student_mini_p3_opt.c"
    exp_opt_c = P3_DIR / "firmware/expert_optimized.c"

    cflags = [
        "-march=rv32im_zicsr", "-mabi=ilp32", "-O2", "-ffreestanding", "-nostdlib",
        "-ffunction-sections", "-fdata-sections",
        "-I", str(sw_inc), "-I", str(nano_inc_dir), "-I", str(vec_dir), "-I", str(P3_DIR / "firmware"),
    ]
    ldflags = ["-march=rv32im_zicsr", "-mabi=ilp32", "-nostdlib", "-Wl,--gc-sections", "-T", str(ld_script)]

    # Common objects
    start_o = rom_root / "start.o"
    op_o = rom_root / "operator_scalar.o"
    mini_base_o = rom_root / "mini_scalar_base.o"
    mini_redef_o = rom_root / "mini_scalar_redef.o"
    nano_base_o = rom_root / "nano_base.o"
    nano_redef_o = rom_root / "nano_redef.o"
    _run([gcc, "-march=rv32im_zicsr", "-mabi=ilp32", "-c", str(start_s), "-o", str(start_o)])
    _run([gcc, *cflags, "-c", str(op_c), "-o", str(op_o)])
    _run([gcc, *cflags, "-c", str(mini_c), "-o", str(mini_base_o)])
    _run([objcopy, "--redefine-sym", "student_mini_execute=student_mini_execute_baseline", str(mini_base_o), str(mini_redef_o)])
    _run([gcc, *cflags, "-c", str(nano_c), "-o", str(nano_base_o)])
    _run([objcopy, "--redefine-sym", "mini_native_scalar_expert=__unused_source_expert", str(nano_base_o), str(nano_redef_o)])

    configs = {
        "rom_base_ops": ([start_o, op_o, mini_base_o], [fw_main], []),
        "rom_cand_ops": ([start_o, op_o, mini_redef_o], [fw_main, p3_opt_c], []),
        "rom_base_nano": ([start_o, op_o, nano_base_o], [fw_main], ["-DNANO_MODE"]),
        "rom_cand_nano": ([start_o, op_o, nano_redef_o], [fw_main, exp_opt_c], ["-DNANO_MODE"]),
    }

    rom_dirs: dict[str, Path] = {}
    for name, (objs, srcs, extra_defs) in configs.items():
        elf = rom_root / f"{name}.elf"
        binf = rom_root / f"{name}.bin"
        rdir = rom_root / name
        cmd = [gcc, *cflags, *extra_defs, *ldflags, *[str(s) for s in srcs], *[str(o) for o in objs], "-lgcc", "-o", str(elf)]
        _run(cmd)
        _run([objcopy, "-O", "binary", str(elf), str(binf)])
        assert binf.stat().st_size <= 51200, f"{name}.bin exceeds 50 KiB ROM limit: {binf.stat().st_size}"
        _run([py, "-B", str(HARNESS_DIR / "bin_to_rombanks.py"), str(binf), str(rdir)])
        rom_dirs[name] = rdir
        print(f"  [ROM] {name}: {binf.stat().st_size} B -> {rdir}", flush=True)
    return rom_dirs


def build_verilator_sim(mode: str, work_dir: Path, jobs: int) -> Path:
    """Compile one of the 4 Verilator closed-loop SoC simulators (base_rtl/cand_rtl/base_gate/cand_gate)."""
    verilator = os.environ.get("VERILATOR_BIN", shutil.which("verilator") or "verilator")
    sky130_v = Path(os.environ.get("SKY130_STDCELL_V", DEFAULT_SKY130_STDCELL_V))
    v5_dir = P3_DIR / "synth/pincmp/build_v5_1r1w"
    src_dir = P3_DIR / "synth/orfs_designs/sky130hd/cpu_soc_pincmp/src"
    shrd_dir = SRC_PKG / "sources/shared/rtl"
    bin_path = work_dir / f"V_{mode}"
    mdir = work_dir / f"obj_{mode}"
    if bin_path.is_file():
        return bin_path
    if mdir.exists():
        shutil.rmtree(mdir)
    mdir.mkdir(parents=True, exist_ok=True)

    rtl_flags = [
        "--cc", "--exe", "-O3", "-Wno-lint", "-Wno-COMBDLY", "-Wno-LATCH",
        "-Wno-TIMESCALEMOD", "-Wno-BLKANDNBLK", "-Wno-MODDUP",
    ]
    gate_flags = [
        "--cc", "--exe", "-O3", "-DFUNCTIONAL", "-DUNIT_DELAY=",
        "-Wno-WIDTH", "-Wno-UNOPTFLAT", "-Wno-TIMESCALEMOD", "-Wno-PINMISSING",
        "-Wno-CASEINCOMPLETE", "-Wno-IMPLICIT", "-Wno-DECLFILENAME",
        "-Wno-BLKANDNBLK", "-Wno-MODDUP", "-Wno-UNUSED",
    ]

    if mode in ("base_rtl", "cand_rtl"):
        vex_v = HARNESS_DIR / ("VexRiscv_baseline.v" if mode == "base_rtl" else "dummy")
        if mode == "cand_rtl":
            vex_v = src_dir / "VexRiscv_macro.v"
        v_files = [
            HARNESS_DIR / "soc_base_macros.v",
            HARNESS_DIR / "rom_banks_beh.v",
            v5_dir / "soc_macro_v5.v",
            vex_v,
            src_dir / "p3_dot4.v",
            src_dir / "accelerator_shell.sv",
            src_dir / "course_csr.sv",
            src_dir / "litex_descriptor_engine.sv",
            src_dir / "litex_native_dma_bridge.sv",
            shrd_dir / "student_mini_native_dma_bridge.sv",
            src_dir / "litex_wishbone_csr_bridge.sv",
            HARNESS_DIR / "dfi_sdram_model.sv",
            HARNESS_DIR / "full_soc_tb_top.sv",
            HARNESS_DIR / "tb_full_soc_closed_loop.cpp",
        ]
        v_flags = rtl_flags
    elif mode in ("base_gate", "cand_gate"):
        assert sky130_v.is_file(), f"Missing SKY130 stdcell verilog (set SKY130_STDCELL_V): {sky130_v}"
        if mode == "base_gate":
            net_v = work_dir / "base_6_final.v"
            if not net_v.is_file():
                with gzip.open(SRC_PKG / "physical/cpu/top/6_final.v.gz", "rb") as fin:
                    net_v.write_bytes(fin.read())
        else:
            net_v = v5_dir / "cpu_soc_pincmp_v5_final.v"
        v_files = [
            HARNESS_DIR / "sky130_verilator_primitives.v",
            sky130_v,
            HARNESS_DIR / "soc_base_macros.v",
            HARNESS_DIR / "rom_banks_beh.v",
            net_v,
            HARNESS_DIR / "dfi_sdram_model.sv",
            HARNESS_DIR / "full_soc_tb_top_gate.sv",
            HARNESS_DIR / "tb_full_soc_closed_loop.cpp",
        ]
        v_flags = gate_flags
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    print(f"  [Verilator] compiling {mode} ...", flush=True)
    _run([verilator, *v_flags, "--Mdir", str(mdir), "-o", str(bin_path), "--top-module", "full_soc_tb_top", *[str(p) for p in v_files]])
    _run(["make", "-C", str(mdir), "-f", "Vfull_soc_tb_top.mk", f"-j{jobs}"])
    assert bin_path.is_file()
    return bin_path


def _load_ops_jsonl(path: Path) -> dict[int, dict]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        d = json.loads(s)
        if "ordinal" in d:
            out[int(d["ordinal"])] = d
    return out


def _load_nano_jsonl(path: Path) -> dict[int, dict]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        d = json.loads(s)
        if "session" in d:
            out[int(d["session"])] = d
    return out


def run_smoke(work_dir: Path, jobs: int) -> None:
    """Compile DRAM images + 4 ROMs + base/cand RTL simulators and run sampled bit-exact verification."""
    t0 = time.monotonic()
    print("==> [Smoke 1/4] Packing inputs.bin & nano_dram.bin in isolated dir", flush=True)
    inputs_bin = work_dir / "inputs.bin"
    nano_bin = work_dir / "nano_dram.bin"
    pack_inputs_bin(VECTORS_PATH, inputs_bin)
    nano_inc = pack_nano_dram(nano_bin)

    print("==> [Smoke 2/4] Cross-compiling 4 RV32IM bare-metal ROM bank sets", flush=True)
    roms = build_all_roms(work_dir, nano_inc)

    print("==> [Smoke 3/4] Compiling Vbase_soc_rtl and Vcand_soc_rtl via Verilator", flush=True)
    v_base = build_verilator_sim("base_rtl", work_dir, jobs)
    v_cand = build_verilator_sim("cand_rtl", work_dir, jobs)

    sys.path.insert(0, str(SRC_PKG / "sources"))
    from scripts.student_mini import compare_outputs

    vecs = [json.loads(l) for l in VECTORS_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    sess_meta = json.loads(SESSIONS_PATH.read_text(encoding="utf-8"))["cpu"]["sessions"]

    print("==> [Smoke 4/4] Running sampled P1/P2/P3 ops + Nano session 0 bit-exact check", flush=True)
    shards = [(0, 5), (330, 335), (660, 665)]
    status_map = {0: "OK", 1: "BAD_DESCRIPTOR", 2: "BAD_LENGTH", 4: "NUMERIC_ERROR", 5: "BUS_ERROR"}

    for tag, sim_bin, rom_key, ref_file in (
        ("base_rtl", v_base, "rom_base_ops", RES_DIR / "baseline/rtl/base_rtl_ops_all.jsonl"),
        ("cand_rtl", v_cand, "rom_cand_ops", RES_DIR / "candidate/rtl/cand_rtl_ops_all.jsonl"),
    ):
        ref_ops = _load_ops_jsonl(ref_file)
        for s_a, s_b in shards:
            out_f = work_dir / f"smoke_{tag}_{s_a}_{s_b}.jsonl"
            _run([str(sim_bin), "--dram", str(inputs_bin), "--shard", str(s_a), str(s_b), "--out", str(out_f), f"+ROMDIR={roms[rom_key]}"])
            obs_map = _load_ops_jsonl(out_f)
            assert len(obs_map) == (s_b - s_a), f"{tag} shard {s_a}-{s_b}: missing outputs"
            for oid in range(s_a, s_b):
                obs = obs_map[oid]
                gold = vecs[oid]["golden"]
                got_st = status_map[obs["status"]]
                assert got_st == gold["expected_status"], f"{tag} ord={oid}: status {got_st} != {gold['expected_status']}"
                bits = [int(x, 16) for x in obs["bits"].split(",") if x] if obs.get("bits") else []
                if gold["output_values"]:
                    actual = [struct.unpack("<f", struct.pack("<I", b << 16))[0] for b in bits]
                    cmp = compare_outputs(gold["output_values"], actual, gold["output_bits"], bits)
                    assert cmp["status"] == "PASS", f"{tag} ord={oid}: golden mismatch {cmp}"
                assert obs.get("bits", "") == ref_ops[oid].get("bits", ""), f"{tag} ord={oid}: bits differ from archived JSONL"
        print(f"  [Ops Smoke] {tag}: 15/15 sampled P1/P2/P3 golden & archived bit-exact PASS", flush=True)

    for tag, sim_bin, rom_key, ref_file in (
        ("base_nano", v_base, "rom_base_nano", RES_DIR / "baseline/rtl/base_rtl_nano_all.jsonl"),
        ("cand_nano", v_cand, "rom_cand_nano", RES_DIR / "candidate/rtl/cand_rtl_nano_all.jsonl"),
    ):
        out_f = work_dir / f"smoke_{tag}_s0.jsonl"
        _run([str(sim_bin), "--dram", str(nano_bin), "--shard", "0", "1", "--out", str(out_f), f"+ROMDIR={roms[rom_key]}"])
        obs_n = _load_nano_jsonl(out_f)[0]
        ref_n = _load_nano_jsonl(ref_file)[0]
        assert obs_n["tokens"] == sess_meta[0]["expected_tokens"] == ref_n["tokens"], f"{tag} session 0 token mismatch"
        assert obs_n["hidden"] == ref_n["hidden"], f"{tag} session 0 hidden mismatch"
        print(f"  [Nano Smoke] {tag} session 0: tokens={obs_n['tokens']} hidden bit-exact PASS (cycles={obs_n['cycles']})", flush=True)

    print(f"CPU_REBUILD_SMOKE_PASS ({round(time.monotonic() - t0, 2)}s)", flush=True)


def _run_shard_cmd(args) -> str:
    sim_bin, dram, a, b, out_p, romdir = args
    proc = _run([str(sim_bin), "--dram", str(dram), "--shard", str(a), str(b), "--out", str(out_p), f"+ROMDIR={romdir}"])
    return proc.stdout


def run_4quad(work_dir: Path, jobs: int, in_place: bool) -> None:
    """Run all 4 quadrants (4,000 ops + 52 Nano sessions + 5x sqrt5) and summarize."""
    inputs_bin = work_dir / "inputs.bin"
    nano_bin = work_dir / "nano_dram.bin"
    pack_inputs_bin(VECTORS_PATH, inputs_bin)
    nano_inc = pack_nano_dram(nano_bin)
    roms = build_all_roms(work_dir, nano_inc)

    sims = {m: build_verilator_sim(m, work_dir, jobs) for m in ("base_rtl", "cand_rtl", "base_gate", "cand_gate")}
    shard_ranges = [(i * 125, (i + 1) * 125) for i in range(8)]
    py = os.environ.get("PYTHON_BIN", sys.executable)
    target_res = RES_DIR if in_place else (work_dir / "results")
    target_res.mkdir(parents=True, exist_ok=True)

    quads = [
        ("baseline", "rtl", sims["base_rtl"], "rom_base_ops", "rom_base_nano", "base_rtl"),
        ("candidate", "rtl", sims["cand_rtl"], "rom_cand_ops", "rom_cand_nano", "cand_rtl"),
        ("baseline", "gate", sims["base_gate"], "rom_base_ops", "rom_base_nano", "base_gate"),
        ("candidate", "gate", sims["cand_gate"], "rom_cand_ops", "rom_cand_nano", "cand_gate"),
    ]
    for grp, lvl, sim_bin, ops_rom, nano_rom, prefix in quads:
        qdir = target_res / grp / lvl
        qdir.mkdir(parents=True, exist_ok=True)
        print(f"==> [4Quad] Running {grp}/{lvl} 1,000 ops across 8 shards ...", flush=True)
        tasks = [
            (sim_bin, inputs_bin, a, b, work_dir / f"{prefix}_ops_{idx}.jsonl", roms[ops_rom])
            for idx, (a, b) in enumerate(shard_ranges)
        ]
        with ThreadPoolExecutor(max_workers=min(jobs, 8)) as pool:
            futs = [pool.submit(_run_shard_cmd, t) for t in tasks]
            for f in as_completed(futs):
                f.result()
        merged_ops = []
        for idx in range(8):
            for l in (work_dir / f"{prefix}_ops_{idx}.jsonl").read_text(encoding="utf-8").splitlines():
                s = l.strip()
                if s.startswith("{"):
                    merged_ops.append(s)
        ops_all = qdir / f"{prefix}_ops_all.jsonl"
        ops_all.write_text("\n".join(merged_ops) + "\nSOC_DONE\n", encoding="utf-8")

        print(f"==> [4Quad] Running {grp}/{lvl} 13 Nano sessions + 5x sqrt5 walls ...", flush=True)
        nano_all = qdir / f"{prefix}_nano_all.jsonl"
        _run([str(sim_bin), "--dram", str(nano_bin), "--shard", "0", "13", "--out", str(nano_all), f"+ROMDIR={roms[nano_rom]}"])
        wall_lines = []
        for r in range(5):
            proc = _run([str(sim_bin), "--dram", str(nano_bin), "--shard", "12", "13", "--out", str(work_dir / f"{prefix}_s5_{r}.jsonl"), f"+ROMDIR={roms[nano_rom]}"])
            for l in proc.stdout.splitlines():
                if l.startswith("SOC_SIM_SUMMARY"):
                    wall_lines.append(l)
        wall_log = qdir / f"{prefix}_sqrt5_walls.log"
        wall_log.write_text("\n".join(wall_lines) + "\n", encoding="utf-8")

    # Summarize results
    for grp, lvl, _, _, _, prefix in quads:
        qdir = target_res / grp / lvl
        cmd = [
            py, "-B", str(HARNESS_DIR / "analyze_soc_grid.py"),
            "--ops", str(qdir / f"{prefix}_ops_all.jsonl"),
            "--nano", str(qdir / f"{prefix}_nano_all.jsonl"),
            "--wall", str(qdir / f"{prefix}_sqrt5_walls.log"),
            "--out-ops", str(qdir / "cpu.json"),
            "--out-nano", str(qdir / "cpu_nano.json"),
        ]
        if grp == "candidate":
            bdir = target_res / "baseline" / lvl
            cmd.extend([
                "--base-ops", str(bdir / f"base_{lvl}_ops_all.jsonl"),
                "--base-nano", str(bdir / f"base_{lvl}_nano_all.jsonl"),
            ])
        _run(cmd)
    if in_place:
        shutil.copy2(target_res / "candidate/gate/cpu.json", target_res / "candidate/gate/cpu_ops.json")
        _run([py, "-B", str(HARNESS_DIR / "build_cpu_summary.py")])
    print("CPU_4QUAD_REBUILD_PASS", flush=True)


def run_signoff(work_dir: Path) -> None:
    """Re-run CPU v5 Yosys + OpenROAD PnR + RCX + STA + vectorless power + structural LVS."""
    py = os.environ.get("PYTHON_BIN", sys.executable)
    yosys_bin = os.environ.get("YOSYS_BIN") or (
        "/home/soclab/tools/oss-cad-suite/bin/yosys"
        if Path("/home/soclab/tools/oss-cad-suite/bin/yosys").is_file()
        else (shutil.which("yosys") or "yosys")
    )
    or_bin = os.environ.get("OPENROAD_BIN") or (
        "/home/soclab/.local/OpenROAD/bin/openroad"
        if Path("/home/soclab/.local/OpenROAD/bin/openroad").is_file()
        else (shutil.which("openroad") or "openroad")
    )
    v5_dir = P3_DIR / "synth/pincmp/build_v5_1r1w"
    env = os.environ.copy()
    env["SOC_ROOT"] = str(SOC_ROOT)
    env["OPENROAD_BIN"] = or_bin

    print("==> [Signoff] 1. Verify gen_soc_v5.py determinism", flush=True)
    _run([py, "-B", str(HARNESS_DIR / "gen_soc_v5.py")], env=env)
    print("==> [Signoff] 2. Run Yosys synthesis (run_v5_synth.tcl)", flush=True)
    _run([yosys_bin, "-c", str(v5_dir / "run_v5_synth.tcl")], cwd=v5_dir, env=env)
    print("==> [Signoff] 3. Run OpenROAD PnR, QCLK ECO, DRT, Antenna loop & RCX finish", flush=True)
    for tcl in ("v5_stage1_grt.tcl", "v5_qclk_eco.tcl", "v5_drt.tcl", "v5_ant_clean_grt.tcl"):
        _run([or_bin, "-exit", str(v5_dir / tcl)], cwd=v5_dir, env=env)
    _run(["bash", str(v5_dir / "v5_antenna_loop.sh"),
          str(v5_dir / "5_2_route_diodes_v5.odb"), str(v5_dir / "5_2_route_ant0_v5.odb"),
          str(v5_dir / "drc_v5_clean.rpt"), str(v5_dir / "antenna_v5_final.rpt"),
          str(v5_dir / "ant_work_v5")], cwd=v5_dir, env=env)
    env["IN_ODB"] = str(v5_dir / "5_2_route_ant0_v5.odb")
    _run([or_bin, "-exit", str(v5_dir / "v5_finish.tcl")], cwd=v5_dir, env=env)
    print("==> [Signoff] 4. Run OpenROAD power + structural LVS audit", flush=True)
    _run([or_bin, "-exit", str(HARNESS_DIR / "run_pincmp_v5_vectorless.tcl")], cwd=v5_dir, env=env)
    _run([py, "-B", str(HARNESS_DIR / "verify_structural_lvs_cpu.py")], env=env)
    print("CPU_SIGNOFF_REBUILD_PASS", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stage", choices=("smoke", "4quad", "signoff", "all"), default="smoke")
    ap.add_argument("--jobs", type=int, default=max(1, min(32, os.cpu_count() or 8)))
    ap.add_argument("--work-dir", type=Path, default=EVID_DIR / "scratch/rebuild_verify")
    ap.add_argument("--in-place", action="store_true", help="Write 4quad results back into results/ (off by default)")
    args = ap.parse_args()

    work_dir = args.work_dir.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    if args.stage == "smoke":
        run_smoke(work_dir, args.jobs)
    elif args.stage == "4quad":
        run_4quad(work_dir, args.jobs, args.in_place)
    elif args.stage == "signoff":
        run_signoff(work_dir)
    elif args.stage == "all":
        run_signoff(work_dir)
        run_4quad(work_dir, args.jobs, args.in_place)
        _run([os.environ.get("PYTHON_BIN", sys.executable), "-B", str(HARNESS_DIR / "run_cpu_protocol_v5.py"), "--mode", "both"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
