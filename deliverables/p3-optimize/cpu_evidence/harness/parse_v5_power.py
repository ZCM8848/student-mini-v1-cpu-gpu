#!/usr/bin/env python3
"""Parse OpenROAD report_power output from run_v5_power.tcl into JSON deliverables.

Produces (mirroring the gpu-signoff power schema):
  candidate/power/cpu_vectorless.json  - full-chip vectorless power
  candidate/power/cpu_workload.json   - 30-window gate-level SAIF power + Nano sqrt5 energy

Reuses the existing run_v5_power.tcl log; does not re-run anything.
"""
import json, re, statistics
from pathlib import Path

ROOT = Path("/mnt/hotmodels/SOC/deliverables/p3-optimize")
LOG = ROOT / "cpu_evidence/results/candidate/power/v5_saif30_run.log"
SAIF_DIR = ROOT / "cpu_evidence/scratch/saif_v5"
OUT = ROOT / "cpu_evidence/results/candidate/power"
CLOCK_HZ = 100_000_000

VEC_RE = re.compile(
    r"^(Sequential|Combinational|Clock|Macro|Pad|Total)\s+"
    r"([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)", re.M)


def parse_block(text: str):
    """Take the LAST report_power table in the text block; return dict by group."""
    tables = VEC_RE.findall(text)
    if not tables:
        return None
    # last occurrence of each group = the -digits 6 table (second report_power call)
    by = {}
    for g, i, s, l, t in tables:
        by[g] = dict(internal=float(i), switching=float(s), leakage=float(l), total=float(t))
    return by


def split_sections(log: str):
    """Yield (kind, window_idx_or_None, text) for each === section ===."""
    cur_kind, cur_idx, cur = None, None, []
    for line in log.splitlines():
        m = re.match(r"=== (CANDIDATE_VECTORLESS_POWER|CANDIDATE_SAIF_WINDOW)(?:\s+(\d+))?", line)
        if m:
            if cur_kind:
                yield cur_kind, cur_idx, "\n".join(cur)
            cur_kind = m.group(1)
            cur_idx = int(m.group(2)) if m.group(2) else None
            cur = []
        else:
            cur.append(line)
    if cur_kind:
        yield cur_kind, cur_idx, "\n".join(cur)


def sha256(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    log = LOG.read_text()
    sections = list(split_sections(log))
    vec_block = next((t for k, _, t in sections if k == "CANDIDATE_VECTORLESS_POWER"), "")
    vec = parse_block(vec_block)
    if vec is None:
        raise SystemExit("no vectorless table found")

    tot = vec["Total"]
    vectorless_json = {
        "schema_version": 1,
        "platform": "cpu",
        "top_module": "cpu_student_mini_physical_top_asic",
        "build": "synth/pincmp/build_v5_1r1w (signoff_v5, 1R1W ROM, dot16 + m2sPipe bypass)",
        "method": "OpenROAD vectorless report_power on post_signoff_v5.odb + OpenRCX SPEF + clean sign-off SDC (tt_025C_1v80, 100 MHz)",
        "frequency_hz": CLOCK_HZ,
        "corner": "sky130_fd_sc_hd__tt_025C_1v80",
        "boundary": "full CPU die: mapped VexRiscv SoC top (std cells) + 12 OpenRAM SRAM macros + 25 ROM-bank hard macros; external SDRAM/host/board excluded",
        "note": "OpenRAM/ROM internal_power analytical groups removed from cleaned liberty (broken characterization); macro leakage & pin capacitance retained",
        "dynamic_mw": (tot["internal"] + tot["switching"]) * 1000.0,
        "leakage_mw": tot["leakage"] * 1000.0,
        "total_mw": tot["total"] * 1000.0,
        "groups": {g: {k: v * 1000.0 for k, v in d.items()} for g, d in vec.items()},
        "odb_sha256": sha256(ROOT / "synth/pincmp/build_v5_1r1w/post_signoff_v5.odb"),
        "spef_sha256": sha256(ROOT / "synth/pincmp/build_v5_1r1w/cpu_soc_pincmp_v5.spef"),
    }
    (OUT / "cpu_vectorless.json").write_text(json.dumps(vectorless_json, indent=2) + "\n")

    # 30 SAIF windows
    windows = []
    for kind, idx, text in sections:
        if kind != "CANDIDATE_SAIF_WINDOW":
            continue
        g = parse_block(text)
        if not g or "Total" not in g:
            continue
        t = g["Total"]
        cov = None
        am = re.search(r"Annotated\s+(\d+)\s+pin activities", text)
        if am:
            cov = round(int(am.group(1)) / 233420 * 100.0, 2)  # 233420 = gatesim saif_pins
        saif_path = SAIF_DIR / f"window-{idx}.saif"
        windows.append({
            "window": idx,
            "saif": str(saif_path),
            "saif_sha256": sha256(saif_path) if saif_path.exists() else None,
            "annotation_coverage_percent": cov,
            "power_mw": {gg: {k: v * 1000.0 for k, v in d.items()} for gg, d in g.items()},
            "total_mw": t["total"] * 1000.0,
        })
    windows.sort(key=lambda w: w["window"])

    # Nano sqrt5 E2E @ 100 MHz from the real-soc RTL measurement (release.json real_soc_rtl)
    # optimized sqrt5 = 10,136,521 cycles => 101.37 ms
    sqrt5_cycles_opt = 10136521
    sqrt5_ms = sqrt5_cycles_opt / CLOCK_HZ * 1000.0
    mean_wkl_mw = statistics.mean(w["total_mw"] for w in windows) if windows else 0.0
    nano_energy_mj = mean_wkl_mw * sqrt5_ms / 1000.0

    workload_json = {
        "schema_version": 1,
        "platform": "cpu",
        "top_module": "cpu_student_mini_physical_top_asic",
        "build": "synth/pincmp/build_v5_1r1w (signoff_v5)",
        "method": "30 per-seed gate-level SAIF replay (P1/P2/P3 MINI-01 seeds 1-10) through traced port-trace.txt + gatesim + OpenROAD report_power on post_signoff_v5.odb + OpenRCX SPEF (tt_025C_1v80, 100 MHz, 32 threads)",
        "frequency_hz": CLOCK_HZ,
        "corner": "sky130_fd_sc_hd__tt_025C_1v80",
        "boundary": "full CPU die: mapped VexRiscv SoC top (std cells) + 12 OpenRAM SRAM macros + 25 ROM-bank hard macros",
        "stimulus": "port-trace.txt (complete traced replay of the 30 workloads, 548,559 cycles, 31 marker pairs; gatesim windows 1-30 = the 30 workloads)",
        "gatesim": "cpu_evidence/scratch/gatesim_prog_v5 (102,793 nets, 85,293 elements, 16,173 flops, 37 macros, 67,302 SAIF instances, 233,420 pins)",
        "window_count": len(windows),
        "workload_30_saif_mean_mw": mean_wkl_mw,
        "workload_30_saif_range_mw": [min(w["total_mw"] for w in windows), max(w["total_mw"] for w in windows)] if windows else [0, 0],
        "nano_sqrt5": {
            "basis": "30-workload gate-level SAIF OpenROAD power (full-chip cpu_soc_pincmp_v5) x Nano sqrt5 100 MHz E2E time (optimized P3, 10,136,521 cycles = 101.37 ms)",
            "sqrt5_cycles": sqrt5_cycles_opt,
            "sqrt5_ms": sqrt5_ms,
            "session_energy_mj_at_mean_power": nano_energy_mj,
        },
        "windows": windows,
        "basis": "30-workload gate-level SAIF OpenROAD power (full-chip cpu_soc_pincmp_v5) x Nano sqrt5 100 MHz E2E time",
    }
    (OUT / "cpu_workload.json").write_text(json.dumps(workload_json, indent=2) + "\n")

    print(f"vectorless total = {vectorless_json['total_mw']:.2f} mW")
    print(f"30-SAIF mean = {mean_wkl_mw:.2f} mW (range {workload_json['workload_30_saif_range_mw'][0]:.2f}-{workload_json['workload_30_saif_range_mw'][1]:.2f})")
    print(f"sqrt5 energy = {nano_energy_mj:.2f} mJ @ {sqrt5_ms:.2f} ms")
    print(f"wrote {OUT/'cpu_vectorless.json'} and {OUT/'cpu_workload.json'}")


if __name__ == "__main__":
    main()
