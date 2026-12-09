#!/usr/bin/env python3
"""ORFS physical implementation runner (floorplan -> finish + abstract) for GPU blocks and top."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

BASE = Path("/mnt/hotmodels/SOC/deliverables/gpu-hier-signoff")
SRC_ROOT = Path("/mnt/hotmodels/SOC/source/student-mini-v1-cpu-gpu/sources")
FLOW = Path("/home/soclab/src/orfs-clean-aabf2a/flow")
WORK_HOME = BASE / "work/orfs_work"
OPENROAD = Path("/home/soclab/.local/OpenROAD/bin/openroad")
YOSYS = Path("/home/soclab/tools/oss-cad-suite/bin/yosys")
JEMALLOC = Path("/usr/lib/x86_64-linux-gnu/libjemalloc.so.2")

ABSTRACT_POWER = re.compile(r"\b(?:internal_power|leakage_power)\s*\(|\bcell_leakage_power\s*:")
STAGES = (
    "1_2_yosys", "2_1_floorplan", "2_2_floorplan_macro", "2_3_floorplan_tapcell",
    "2_4_floorplan_pdn", "3_3_place_gp", "3_4_place_resized", "3_5_place_dp",
    "4_1_cts", "5_1_grt", "5_2_route", "5_3_fillcell", "6_report",
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def last_metric(path: Path, key: str) -> float | None:
    values = re.findall(r'"' + re.escape(key) + r'"\s*:\s*([-+0-9.eE]+|null)', path.read_text())
    if not values or values[-1] == "null":
        return None
    return float(values[-1])


def post_route_eco(
    args, work: Path, results: Path, reports: Path, route_odb: Path,
    config_text: str, max_layer: str, heartbeat, started: float
) -> list[dict]:
    platform = FLOW / "platforms/sky130hd"
    extra_libs = re.search(r"^export ADDITIONAL_LIBS = (.*)$", config_text, re.M)
    libs = [str(platform / "lib/sky130_fd_sc_hd__tt_025C_1v80.lib")] + (extra_libs.group(1).split() if extra_libs else [])
    dont_use = re.search(r"export DONT_USE_CELLS \+= ((?:.*\\\n)*.*)", (platform / "config.mk").read_text())
    env = dict(
        PATH="/usr/bin:/bin",
        LD_PRELOAD=str(JEMALLOC),
        STUDENT_MINI_LIBS=" ".join(libs),
        STUDENT_MINI_SDC=str(results / "5_1_grt.sdc"),
        STUDENT_MINI_PLATFORM_DIR=str(platform),
        STUDENT_MINI_DONT_USE=" ".join(dont_use.group(1).replace("\\", " ").split()),
        STUDENT_MINI_MAX_LAYER=max_layer,
        STUDENT_MINI_DRT_BATCH_SIZE="64",
        STUDENT_MINI_ECO_CHIP_IO="1" if args.platform == "gpu-block" else "0",
        STUDENT_MINI_ECO_CONTEXT=str(args.eco_context.resolve()) if args.eco_context else "",
    )
    eco_tcl = "post_route_eco_ctx.tcl" if args.eco_context else "post_route_eco.tcl"
    tim_tcl = "post_route_timing_ctx.tcl" if args.eco_context else "post_route_timing.tcl"

    def tool(script: str, log_name: str, stage: str, extra: dict) -> tuple[int, str, int | None]:
        with (work / log_name).open("x") as log:
            proc = subprocess.Popen(
                ["/usr/bin/time", "-v", str(OPENROAD), "-exit", "-no_splash", "-threads", str(args.threads),
                 str(SRC_ROOT / "integration/student-mini" / script)],
                cwd=work, env={**env, **extra}, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
            )
            while proc.poll() is None:
                heartbeat(stage)
                if time.monotonic() - started > args.timeout:
                    proc.terminate()
                    proc.wait(60)
                    raise TimeoutError(f"{stage} exceeded {args.timeout} s")
                time.sleep(15)
        text = (work / log_name).read_text(errors="replace")
        peak = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", text)
        return proc.returncode, text, int(peak[-1]) * 1024 if peak else None

    def timing(odb: Path, tag: str) -> dict:
        spef = results / f"5_2_route.eco-timing-{tag}.spef"
        code, text, peak = tool(
            tim_tcl, f"eco-timing-{tag}.log", f"eco-timing-{tag}",
            dict(STUDENT_MINI_ODB=str(odb), STUDENT_MINI_SPEF=str(spef)),
        )
        found = re.search(r"^STUDENT_MINI_RCX_TIMING wns=(\S+) tns=(\S+) hold=(\S+)$", text, re.M)
        r2r = re.search(r"^STUDENT_MINI_RCX_R2R wns=(\S+)$", text, re.M)
        if code or not found or not r2r:
            raise RuntimeError(f"post-route timing {tag} failed; see eco-timing-{tag}.log")
        spef.unlink(missing_ok=True)
        return dict(
            wns_ns=float(found.group(1)), tns_ns=float(found.group(2)),
            hold_wns_ns=float(found.group(3)), r2r_wns_ns=float(r2r.group(1)),
            log=f"eco-timing-{tag}.log", peak_rss_bytes=peak,
        )

    def better(now: dict, best: dict) -> bool:
        r2r, wns = now["r2r_wns_ns"] - best["r2r_wns_ns"], now["wns_ns"] - best["wns_ns"]
        return (r2r > 0.005 and wns >= -0.02) or (wns > 0.005 and r2r >= -0.02)

    best = timing(route_odb, "base")
    passes = [dict(eco_pass=0, timing=best, accepted=True)]
    for index in range(1, args.eco_passes + 1):
        if best["wns_ns"] >= 0 and best["hold_wns_ns"] >= 0:
            break
        repaired = results / f"5_2_route.eco{index}.repaired.odb"
        out = results / f"5_2_route.eco{index}.odb"
        entry = dict(eco_pass=index, accepted=False)
        passes.append(entry)
        for attempt in ("", "-retry"):
            code, text, peak = tool(
                eco_tcl, f"eco{index}-repair{attempt}.log", f"eco-{index}-repair",
                dict(STUDENT_MINI_ODB=str(route_odb), STUDENT_MINI_OUT=str(repaired)),
            )
            if not code and "STUDENT_MINI_ECO_COMPLETE" in text:
                break
        else:
            if index == 1 and best["r2r_wns_ns"] < 0:
                raise RuntimeError(f"post-route ECO repair {index} failed; see eco{index}-repair-retry.log")
            entry["repair_failed"] = f"eco{index}-repair-retry.log"
            break
        changes = re.search(r"^STUDENT_MINI_ECO_CHANGES insts=(\d+) dropped_routes=(\d+)$", text, re.M)
        entry.update(
            repair_log=f"eco{index}-repair{attempt}.log", repair_peak_rss_bytes=peak,
            changed_instances=int(changes.group(1)), dropped_routes=int(changes.group(2)),
            dont_touch_nets=re.findall(r"^STUDENT_MINI_ECO_DONT_TOUCH_NET (\S+)$", text, re.M),
            skewed_flops=int((re.findall(r"^STUDENT_MINI_ECO_SKEWED_FLOPS (\d+)$", text, re.M) or ["0"])[-1]),
        )
        code, text, peak = tool(
            "detail_route_fresh.tcl", f"eco{index}-drt.log", f"eco-{index}-detailed-route",
            dict(
                STUDENT_MINI_ODB=str(repaired), STUDENT_MINI_OUT=str(out),
                STUDENT_MINI_DRC=str(reports / f"5_route_drc.eco{index}.rpt"),
                STUDENT_MINI_MAZE=str(results / f"maze.eco{index}.log"),
                STUDENT_MINI_ANT=str(reports / f"drt_antennas.eco{index}.log"),
            ),
        )
        violations = re.findall(r"Number of violations = (\d+)", text)
        if code or "STUDENT_MINI_DRT_COMPLETE" not in text or not violations:
            if index == 1 and best["r2r_wns_ns"] < 0:
                raise RuntimeError(f"post-route ECO detailed route {index} failed; see eco{index}-drt.log")
            entry["drt_failed"] = f"eco{index}-drt.log"
            break
        repaired.unlink()
        entry.update(drt_log=f"eco{index}-drt.log", drt_peak_rss_bytes=peak, drc=int(violations[-1]))
        for cleanup in (1, 2):
            if not entry["drc"]:
                break
            again = results / f"5_2_route.eco{index}.cleanup{cleanup}.odb"
            code, text, peak = tool(
                "detail_route_fresh.tcl", f"eco{index}-drt-cleanup{cleanup}.log",
                f"eco-{index}-detailed-route-cleanup{cleanup}",
                dict(
                    STUDENT_MINI_ODB=str(out), STUDENT_MINI_OUT=str(again),
                    STUDENT_MINI_DRC=str(reports / f"5_route_drc.eco{index}.cleanup{cleanup}.rpt"),
                    STUDENT_MINI_MAZE=str(results / f"maze.eco{index}.cleanup{cleanup}.log"),
                    STUDENT_MINI_ANT=str(reports / f"drt_antennas.eco{index}.cleanup{cleanup}.log"),
                ),
            )
            violations = re.findall(r"Number of violations = (\d+)", text)
            if code or "STUDENT_MINI_DRT_COMPLETE" not in text or not violations:
                break
            shutil.move(str(again), str(out))
            entry.update(
                drt_log=f"eco{index}-drt-cleanup{cleanup}.log", drc=int(violations[-1]),
                drt_cleanups=cleanup, drt_peak_rss_bytes=max(entry["drt_peak_rss_bytes"] or 0, peak or 0),
            )
        if entry["drc"]:
            break
        entry["timing"] = now = timing(out, str(index))
        if not better(now, best) or now["hold_wns_ns"] < min(best["hold_wns_ns"], 0.0):
            break
        entry["accepted"] = True
        shutil.move(str(route_odb), str(results / f"5_2_route.before-eco{index}.odb"))
        shutil.move(str(out), str(route_odb))
        best = now
    return passes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", choices=("gpu", "gpu-block"), required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--expected-macros", type=int, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--variant", type=str)
    parser.add_argument("--threads", type=int, default=16)
    parser.add_argument("--timeout", type=int, default=8 * 3600)
    parser.add_argument("--antenna-rounds", type=int, default=10)
    parser.add_argument("--fresh-drt", action="store_true")
    parser.add_argument("--post-route-eco", action="store_true")
    parser.add_argument("--eco-from", type=Path)
    parser.add_argument("--eco-context", type=Path)
    parser.add_argument("--eco-passes", type=int, default=3)
    parser.add_argument("--resume-stage", choices=("drt", "eco"))
    parser.add_argument("--abstract", action="store_true")
    args = parser.parse_args()

    config = args.config.resolve()
    text = config.read_text()
    design = re.search(r"^export DESIGN_NAME = (\S+)$", text, re.M).group(1)
    layer = re.search(r"^export MAX_ROUTING_LAYER = (met\d)$", text, re.M)
    max_layer = layer.group(1) if layer else "met5"

    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    prior_dir = args.eco_from.resolve() if args.eco_from else None
    prior = json.loads((prior_dir / "completion.json").read_text()) if prior_dir else None

    if prior:
        variant = prior["variant"]
        run_config = Path(prior["run_config"])
        chain = [(prior_dir, prior)]
        while chain[-1][1].get("eco_from"):
            up = Path(chain[-1][1]["eco_from"])
            chain.append((up, json.loads((up / "completion.json").read_text())))
        src = chain[-1][0]
    else:
        variant = args.variant or f"hier-{args.platform}-{sha256(config)[:12]}"
        run_config = work / "config.mk"
        cfg_patched = re.sub(r"^export NUM_CORES\s*=.*$", f"export NUM_CORES = {args.threads}", text, flags=re.M)
        if f"export WORK_HOME" not in cfg_patched:
            cfg_patched += f"\nexport WORK_HOME = {WORK_HOME}\n"
        cfg_patched += "\nexport SKIP_ANTENNA_REPAIR_POST_DRT = 1\n"
        run_config.write_text(cfg_patched)
        chain = []
        src = work

    results = WORK_HOME / "results/sky130hd" / design / variant
    logs = WORK_HOME / "logs/sky130hd" / design / variant
    reports = WORK_HOME / "reports/sky130hd" / design / variant

    result = dict(
        status="HOLD", platform=args.platform, design=design, variant=variant,
        run_config=str(run_config), threads=args.threads, clock_period_ns=10,
        eco_from=str(prior_dir) if prior_dir else None,
        eco_context=str(args.eco_context.resolve()) if args.eco_context else None,
        result_directory=str(results), metrics_directory=str(logs), reports_directory=str(reports),
    )

    def logpath(name: str) -> Path:
        for d in [work] + [d for d, _ in chain]:
            if (d / name).exists():
                return d / name
        return src / name

    started = time.monotonic()

    def heartbeat(stage: str) -> None:
        (work / "heartbeat.json").write_text(json.dumps(dict(
            stage=stage, elapsed_seconds=round(time.monotonic() - started, 1),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )) + "\n")

    try:
        base = [
            "make", "-C", str(FLOW), f"DESIGN_CONFIG={run_config}", f"WORK_HOME={WORK_HOME}",
            f"FLOW_VARIANT={variant}", f"NUM_CORES={args.threads}",
            f"OPENROAD_EXE={OPENROAD}", f"YOSYS_EXE={YOSYS}", "GDS_FINAL_FILE=",
        ]
        route_odb = results / "5_2_route.odb"

        def run(command: list[str], log_name: str, stage: str) -> int:
            with (work / log_name).open("x") as log:
                proc = subprocess.Popen(
                    command, cwd=FLOW, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                    env={**os.environ, "STUDENT_MINI_DRT_BATCH_SIZE": "64"},
                )
                while proc.poll() is None:
                    heartbeat(stage)
                    if time.monotonic() - started > args.timeout:
                        proc.terminate()
                        proc.wait(60)
                        raise TimeoutError(f"{stage} exceeded {args.timeout} s")
                    time.sleep(15)
            return proc.returncode

        if prior:
            for k in ("macro_pdn_preflight", "detailed_route"):
                if k in prior:
                    result[k] = prior[k]
            rounds = [dict(r, resumed=True) for r in prior.get("antenna_rounds", [])]
            first = max([r["round"] for r in rounds] + [0]) + 1
            drc = 0
            result["post_route_eco"] = post_route_eco(
                args, work, results, reports, route_odb, run_config.read_text(),
                max_layer, heartbeat, started,
            )
        else:
            # 1. Floorplan + macro PDN preflight
            if args.resume_stage in ("drt", "eco"):
                found = re.findall(r"^STUDENT_MINI_MACRO_PDN connected=(\d+) unconnected=(\d+)$",
                                   (work / "macro-pdn.log").read_text(errors="replace"), re.M)
                if not found or int(found[0][1]) or int(found[0][0]) != 2 * args.expected_macros:
                    raise RuntimeError(f"macro power pins not on floorplan grid: {found}; see macro-pdn.log")
                result["macro_pdn_preflight"] = dict(connected=int(found[0][0]), unconnected=int(found[0][1]))
            else:
                code = run(base + ["floorplan"], "make-floorplan.log", "ORFS-floorplan")
                if code:
                    result["make_exit_code"] = code
                    raise RuntimeError("ORFS floorplan failed; see make-floorplan.log")
                with (work / "macro-pdn.log").open("x") as log:
                    subprocess.call(
                        [str(OPENROAD), "-exit", "-no_splash", str(SRC_ROOT / "integration/student-mini/macro_pdn_check.tcl")],
                        env={"STUDENT_MINI_ODB": str(results / "2_floorplan.odb"), "PATH": "/usr/bin:/bin"},
                        stdout=log, stderr=subprocess.STDOUT,
                    )
                found = re.findall(r"^STUDENT_MINI_MACRO_PDN connected=(\d+) unconnected=(\d+)$",
                                   (work / "macro-pdn.log").read_text(errors="replace"), re.M)
                if not found or int(found[0][1]) or int(found[0][0]) != 2 * args.expected_macros:
                    raise RuntimeError(f"macro power pins not on floorplan grid: {found}; see macro-pdn.log")
                result["macro_pdn_preflight"] = dict(connected=int(found[0][0]), unconnected=int(found[0][1]))

            # 2. GRT + DRT
            if args.resume_stage == "eco":
                drt_log = (work / "drt.log").read_text(errors="replace")
                violations = re.findall(r"Number of violations = (\d+)", drt_log)
                peak = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", drt_log)
                if not route_odb.is_file() or "STUDENT_MINI_DRT_COMPLETE" not in drt_log or not violations:
                    raise RuntimeError("cannot resume at eco: valid 5_2_route.odb / drt.log missing")
                drc = int(violations[-1])
                peak_bytes = int(peak[-1]) * 1024 if peak else None
                result["detailed_route"] = dict(process="fresh", drc=drc, peak_rss_bytes=peak_bytes, resumed=True)
            elif args.fresh_drt:
                if args.resume_stage != "drt":
                    code = run(base + ["grt"], "make.log", "ORFS-grt")
                    if code:
                        result["make_exit_code"] = code
                        raise RuntimeError("ORFS flow failed before detailed routing; see make.log")
                if not (results / "5_1_grt.odb").is_file():
                    raise RuntimeError("missing 5_1_grt.odb before fresh detailed route")
                reports.mkdir(parents=True, exist_ok=True)
                env = dict(
                    STUDENT_MINI_ODB=str(results / "5_1_grt.odb"),
                    STUDENT_MINI_OUT=str(route_odb),
                    PATH="/usr/bin:/bin",
                    LD_PRELOAD=str(JEMALLOC),
                    STUDENT_MINI_MAX_LAYER=max_layer,
                    STUDENT_MINI_DRT_BATCH_SIZE="64",
                    STUDENT_MINI_DRC=str(reports / "5_route_drc.rpt"),
                    STUDENT_MINI_MAZE=str(results / "maze.log"),
                    STUDENT_MINI_ANT=str(reports / "drt_antennas.log"),
                )
                with (work / "drt.log").open("x") as log:
                    proc = subprocess.Popen(
                        ["/usr/bin/time", "-v", str(OPENROAD), "-exit", "-no_splash", "-threads", str(args.threads),
                         str(SRC_ROOT / "integration/student-mini/detail_route_fresh.tcl")],
                        cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                    )
                    while proc.poll() is None:
                        heartbeat("detailed-route")
                        if time.monotonic() - started > args.timeout:
                            proc.terminate()
                            proc.wait(60)
                            raise TimeoutError("detailed route exceeded timeout")
                        time.sleep(15)
                drt_log = (work / "drt.log").read_text(errors="replace")
                violations = re.findall(r"Number of violations = (\d+)", drt_log)
                peak = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", drt_log)
                if proc.returncode or "STUDENT_MINI_DRT_COMPLETE" not in drt_log or not violations:
                    raise RuntimeError("detailed route failed; see drt.log")
                drc = int(violations[-1])
                peak_bytes = int(peak[-1]) * 1024 if peak else None
                for cleanup in (1, 2):
                    if drc == 0:
                        break
                    again = results / f"5_2_route.cleanup{cleanup}.odb"
                    cenv = dict(
                        env, STUDENT_MINI_ODB=str(route_odb), STUDENT_MINI_OUT=str(again),
                        STUDENT_MINI_DRC=str(reports / f"5_route_drc.cleanup{cleanup}.rpt"),
                        STUDENT_MINI_MAZE=str(results / f"maze.cleanup{cleanup}.log"),
                        STUDENT_MINI_ANT=str(reports / f"drt_antennas.cleanup{cleanup}.log"),
                    )
                    with (work / f"drt-cleanup{cleanup}.log").open("x") as log:
                        cproc = subprocess.Popen(
                            ["/usr/bin/time", "-v", str(OPENROAD), "-exit", "-no_splash", "-threads", str(args.threads),
                             str(SRC_ROOT / "integration/student-mini/detail_route_fresh.tcl")],
                            cwd=work, env=cenv, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                        )
                        while cproc.poll() is None:
                            heartbeat(f"detailed-route-cleanup{cleanup}")
                            time.sleep(15)
                    clog = (work / f"drt-cleanup{cleanup}.log").read_text(errors="replace")
                    cviol = re.findall(r"Number of violations = (\d+)", clog)
                    if cproc.returncode == 0 and "STUDENT_MINI_DRT_COMPLETE" in clog and cviol:
                        shutil.move(str(again), str(route_odb))
                        drc = int(cviol[-1])
                result["detailed_route"] = dict(process="fresh", drc=drc, peak_rss_bytes=peak_bytes)
            else:
                code = run(base + [str(route_odb)], "make.log", "ORFS-route")
                if code:
                    result["make_exit_code"] = code
                    raise RuntimeError("ORFS route failed; see make.log")
                drc = int(last_metric(logs / "5_2_route.json", "detailedroute__route__drc_errors"))

            rounds = []
            first = 1
            if args.post_route_eco and drc:
                result["post_route_eco_skipped"] = f"detailed route left {drc} DRC violations"
            elif args.post_route_eco:
                result["post_route_eco"] = post_route_eco(
                    args, work, results, reports, route_odb, run_config.read_text(),
                    max_layer, heartbeat, started,
                )

        # 3. Antenna repair rounds
        for index in range(first, first + args.antenna_rounds):
            accepted_entry, skipped, stalled = None, False, False
            for mode in ("", "jumper", "diode", "upsize", "split"):
                suffix = f"-{mode}" if mode else ""
                out = results / f"5_2_route.antenna{index}{suffix}.odb"
                env = dict(
                    STUDENT_MINI_ODB=str(route_odb),
                    STUDENT_MINI_OUT=str(out),
                    PATH="/usr/bin:/bin",
                    LD_PRELOAD=str(JEMALLOC),
                    STUDENT_MINI_MAX_LAYER=max_layer,
                    STUDENT_MINI_DRT_BATCH_SIZE="64",
                    STUDENT_MINI_ANTENNA_MODE=mode,
                    STUDENT_MINI_DRC=str(reports / f"5_route_drc.antenna{index}{suffix}.rpt"),
                    STUDENT_MINI_ANT=str(reports / f"drt_antennas.antenna{index}{suffix}.log"),
                )
                log_name = f"antenna{index}{suffix}.log"
                with (work / log_name).open("x") as log:
                    proc = subprocess.Popen(
                        ["/usr/bin/time", "-v", str(OPENROAD), "-exit", "-no_splash", "-threads", str(args.threads),
                         str(SRC_ROOT / "integration/student-mini/antenna_round.tcl")],
                        cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                    )
                    while proc.poll() is None:
                        heartbeat(f"antenna-round-{index}{suffix}")
                        if time.monotonic() - started > args.timeout:
                            proc.terminate()
                            proc.wait(60)
                            raise TimeoutError(f"antenna round {index}{suffix} exceeded timeout")
                        time.sleep(15)
                text_log = (work / log_name).read_text(errors="replace")
                before = re.findall(r"^STUDENT_MINI_ANTENNA_BEFORE (\d+)", text_log, re.M)
                peak = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", text_log)
                if proc.returncode or not before:
                    raise RuntimeError(f"antenna round {index}{suffix} failed; see {log_name}")
                entry = dict(
                    round=index, mode=mode or "default", log=log_name,
                    antenna_nets_before=int(before[0]), drc_before=drc,
                    peak_rss_bytes=int(peak[-1]) * 1024 if peak else None,
                )
                rounds.append(entry)
                result["antenna_rounds"] = rounds
                if "STUDENT_MINI_ANTENNA_ROUND_SKIPPED" in text_log:
                    skipped = True
                    break
                after = re.findall(r"^STUDENT_MINI_ANTENNA_AFTER (\d+)", text_log, re.M)
                violations = re.findall(r"Number of violations = (\d+)", text_log)
                diodes = re.findall(r"Inserted (\d+) diodes", text_log)
                round_drc = int(violations[-1]) if violations else None
                entry.update(
                    antenna_nets_after=int(after[-1]) if after else None,
                    drc_after=round_drc,
                    diodes_inserted=int(diodes[-1]) if diodes else 0,
                    accepted=round_drc == 0,
                )
                if round_drc == 0 and entry["antenna_nets_after"] is not None and (
                    accepted_entry is None or entry["antenna_nets_after"] < accepted_entry[0]["antenna_nets_after"]
                ):
                    accepted_entry = (entry, out)
                if round_drc == 0 and entry["antenna_nets_after"] is not None and entry["antenna_nets_after"] < entry["antenna_nets_before"]:
                    break
            if skipped:
                break
            if accepted_entry is None:
                raise RuntimeError(f"antenna round {index} left DRC violations in every repair mode")
            entry, out = accepted_entry
            for e in rounds:
                if e["round"] == index:
                    e["accepted"] = e is entry
            stalled = entry["antenna_nets_after"] >= entry["antenna_nets_before"]
            shutil.move(str(route_odb), str(results / f"5_2_route.before-antenna{index}.odb"))
            shutil.move(str(out), str(route_odb))
            drc = 0
            if stalled:
                break

        result["antenna_rounds"] = rounds
        result["route_drc_errors"] = drc

        # 4. Finish + optional generate_abstract
        code = run(base + ["finish"] + (["do-generate_abstract"] if args.abstract else []), "make-finish.log", "ORFS-finish")
        result["make_exit_code"] = code
        result["stage_seconds"] = {}
        for stage in STAGES:
            path = logs / (stage + ".log")
            if path.is_file():
                found = re.findall(r"Elapsed time: (?:(\d+):)?(\d+):([\d.]+)", path.read_text(errors="replace"))
                if found:
                    h, m, s = found[-1]
                    result["stage_seconds"][stage] = int(h or 0) * 3600 + int(m) * 60 + float(s)
        if code:
            raise RuntimeError("ORFS finish failed; see make-finish.log")

        # 5. Post-route audits
        sdc = (results / "6_final.sdc").read_text()
        clocks = {n: float(p) for n, p in re.findall(r"^create_clock\b[^\n]*?-name\s+(\S+)[^\n]*?-period\s+([0-9.]+)", sdc, re.M)}
        if clocks.get("core_clock") != 10.0 or not set(clocks) <= {"core_clock", "io_clock"}:
            raise ValueError(f"SDC must define 10 ns core_clock (and io_clock) only: {clocks}")

        finish_setup = last_metric(logs / "6_report.json", "finish__timing__setup__ws")
        finish_hold = last_metric(logs / "6_report.json", "finish__timing__hold__ws")
        for key in (
            "finish__power__total", "finish__design__instance__area",
            "finish__design__instance__count__stdcell", "finish__design__instance__count__macros",
            "finish__design__die__area",
        ):
            result.setdefault("report_metrics", {})[key] = last_metric(logs / "6_report.json", key)

        audit_log = work / "audit.log"
        with audit_log.open("x") as log:
            acode = subprocess.call(
                [str(OPENROAD), "-exit", str(SRC_ROOT / "integration/student-mini/audit_platform_route.tcl")],
                env={"STUDENT_MINI_ROUTE_ODB": str(results / "6_final.odb"), "PATH": "/usr/bin:/bin"},
                stdout=log, stderr=subprocess.STDOUT,
            )
        audit = audit_log.read_text(errors="replace")
        with (work / "audit-pins.log").open("x") as log:
            pcode = subprocess.call(
                [str(OPENROAD), "-python", "-exit", "-no_splash", str(SRC_ROOT / "integration/student-mini/audit_macro_pins.py")],
                env={"STUDENT_MINI_ROUTE_ODB": str(results / "6_final.odb"), "PATH": "/usr/bin:/bin"},
                stdout=log, stderr=subprocess.STDOUT,
            )
        pins_audit = (work / "audit-pins.log").read_text(errors="replace")
        pin_summary = re.findall(r"^PLATFORM_AUDIT_PINS reached=(\d+) not_reached=(\d+) floating=(\d+)$", pins_audit, re.M)
        if pcode or len(pin_summary) != 1 or "PLATFORM_AUDIT_PINS_COMPLETE" not in pins_audit:
            raise ValueError("macro pin audit did not complete")
        reached, no_access, floating = map(int, pin_summary[0])

        summary = re.findall(r"^PLATFORM_AUDIT_MACROS macros=(\d+) supply_ok=(\d+) supply_bad=(\d+) signals=(\d+) unrouted=(\d+)$", audit, re.M)
        pdn = dict(re.findall(r"^PLATFORM_AUDIT_PDN net=(\w+) status=(\w+)", audit, re.M))
        if acode or len(summary) != 1 or "PLATFORM_AUDIT_COMPLETE" not in audit:
            raise ValueError("post-route audit did not complete")
        macros, supply_ok, supply_bad, signals, unrouted = map(int, summary[0])
        if reached + no_access + floating != signals:
            raise ValueError("macro pin audit and route audit disagree on signal pin count")
        antenna = re.findall(r"^PLATFORM_AUDIT_ANTENNA nets=(\d+)$", audit, re.M)
        if len(antenna) != 1:
            raise ValueError("final antenna check missing")
        ant_nets = int(antenna[0])
        pins_v = re.findall(r"ANT-0001\] Found (\d+) pin violations", audit)
        ant_pins = int(pins_v[-1]) if pins_v else 0

        if drc != 0 or ant_nets != 0 or ant_pins != 0:
            raise ValueError(f"route signoff failed: drc={drc}, antenna_nets={ant_nets}, antenna_pins={ant_pins}")
        if (macros != args.expected_macros or supply_bad or supply_ok != 2 * macros or no_access or unrouted
                or pdn != {"VDD": "PASS", "VSS": "PASS"}):
            raise ValueError(f"macro access / supply / PDN audit failed: macros={macros} ok={supply_ok} bad={supply_bad} no_access={no_access} unrouted={unrouted} pdn={pdn}")

        result["route_metrics"] = dict(
            clock_period_ns=10, drc=0, antenna_nets=0, antenna_pins=0,
            budget_setup_ws_ns=finish_setup, budget_hold_ws_ns=finish_hold,
            timing_signoff="full-chip STA",
        )
        result["macro_audit"] = dict(
            macros=macros, supply_pins_connected=supply_ok, supply_pins_bad=supply_bad,
            connected_signal_pins=signals, pins_reached_by_route=reached,
            pins_without_access=no_access, unrouted_pins=unrouted,
            floating_output_pins=floating, power_grid=pdn,
        )

        if max_layer != "met5":
            routed = [src / "drt.log" if args.fresh_drt else logs / "5_2_route.log"]
            routed += [logpath(r.get("log", f"antenna{r['round']}.log")) for r in rounds if r.get("accepted")]
            routed += [d / e["drt_log"] for d, v in [(work, result)] + chain for e in v.get("post_route_eco", []) if e.get("accepted") and "drt_log" in e]
            above = [f"met{k}" for k in range(int(max_layer[3:]) + 1, 6)]
            for path in routed:
                for name in above:
                    found = re.findall(rf"Total wire length on LAYER {name} = (\d+) um", path.read_text(errors="replace"))
                    if found and int(found[-1]):
                        raise ValueError(f"{path.name} routes signals on {name} ({found[-1]} um) above {max_layer}")
            result["max_routing_layer"] = max_layer

        if args.abstract:
            abstract = {"lef": results / f"{design}.lef", "lib": results / f"{design}_typ.lib"}
            if not all(p.is_file() and p.stat().st_size for p in abstract.values()):
                raise ValueError("abstract views missing")
            if ABSTRACT_POWER.findall(abstract["lib"].read_text()):
                raise ValueError("abstract liberty contains power groups (risk of double-counting)")
            result["abstract"] = {k: str(v) for k, v in abstract.items()}

        art_paths = [
            *(results / ("6_final." + s) for s in ("def", "v", "sdc", "spef", "odb")),
            logs / "6_report.json", audit_log, work / "audit-pins.log",
        ]
        if args.abstract:
            art_paths += [results / f"{design}.lef", results / f"{design}_typ.lib"]
        result["artifacts"] = {str(p): sha256(p) for p in art_paths}
        result["status"] = "PLATFORM_PHYSICAL_ROUTE_STAGE_PASS"
        result["reason"] = "10 ns route/finish pass, DRC=0, antenna=0, macro access & PDN pass"
    except Exception as error:
        result["reason"] = f"{type(error).__name__}: {error}"
    result["elapsed_seconds"] = round(time.monotonic() - started, 2)
    (work / "completion.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(dict(work=str(work), status=result["status"], elapsed_s=result["elapsed_seconds"], reason=result["reason"])))
    return 0 if result["status"] == "PLATFORM_PHYSICAL_ROUTE_STAGE_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
