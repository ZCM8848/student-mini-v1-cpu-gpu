#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SOC_ROOT="${SOC_ROOT:-$(cd "${SCRIPT_DIR}/../.." && pwd)}"
PY="${PYTHON_BIN:-/usr/bin/python3}"

echo "==> Running evaluation experiments Wave 1 (exp1-exp5, SOC_ROOT=$SOC_ROOT)"
"${PY}" -B "${SCRIPT_DIR}/exp1_ops_stats.py" &
P1=$!
"${PY}" -B "${SCRIPT_DIR}/exp2_nano_llm.py" &
P2=$!
"${PY}" -B "${SCRIPT_DIR}/exp3_arch_ablation.py" &
P3=$!
"${PY}" -B "${SCRIPT_DIR}/exp4_ppa_energy.py" &
P4=$!
"${PY}" -B "${SCRIPT_DIR}/exp5_physical_sta.py" &
P5=$!

wait "$P1" "$P2" "$P3" "$P4" "$P5"

echo "==> Running evaluation experiments Wave 2 (exp6-exp9)"
"${PY}" -B "${SCRIPT_DIR}/exp6_factorial_2x3.py" &
P6=$!
"${PY}" -B "${SCRIPT_DIR}/exp7_waveform_traces.py" &
P7=$!
"${PY}" -B "${SCRIPT_DIR}/exp8_physical_extras.py" &
P8=$!
"${PY}" -B "${SCRIPT_DIR}/exp9_sdf_timing_sim.py" &
P9=$!

wait "$P6" "$P7" "$P8" "$P9"

echo "==> Running hardware-depth & out-of-the-box experiments Wave 3 (exp10-exp19)"
"${PY}" -B "${SCRIPT_DIR}/exp10_power_grid_irdrop.py" &
P10=$!
"${PY}" -B "${SCRIPT_DIR}/exp11_cpu_gds_and_area_breakdown.py" &
P11=$!
"${PY}" -B "${SCRIPT_DIR}/exp12_pin_compat_and_wafer_econ.py" &
P12=$!
"${PY}" -B "${SCRIPT_DIR}/exp13_power_density_thermal.py" &
P13=$!
"${PY}" -B "${SCRIPT_DIR}/exp14_inst_dna_and_scaling.py" &
P14=$!
"${PY}" -B "${SCRIPT_DIR}/exp15_edge_battery_hci.py" &
P15=$!
"${PY}" -B "${SCRIPT_DIR}/exp16_commercial_crossval.py" &
P16=$!
"${PY}" -B "${SCRIPT_DIR}/exp17_hand_model_vs_sim.py" &
P17=$!
"${PY}" -B "${SCRIPT_DIR}/exp18_gpu_sw_opt.py" &
P18=$!

wait "$P10" "$P11" "$P12" "$P13" "$P14" "$P15" "$P16" "$P17" "$P18"
"${PY}" -B "${SCRIPT_DIR}/exp19_format_and_migration.py"

echo "==> Generating 37 publication figures (Group A-L) in parallel"
"${PY}" -B "${SCRIPT_DIR}/plot_group_a_perf.py" &
GA=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_b_llm.py" &
GB=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_c_arch.py" &
GC=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_d_ppa.py" &
GD=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_e_phys.py" &
GE=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_f_arch_evo.py" &
GF=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_g_rigor_silicon.py" &
GG=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_h_hardware_depth.py" &
GH=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_i_dropin_silicon.py" &
GI=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_j_dna_scaling_edge.py" &
GJ=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_k_commercial.py" &
GK=$!
"${PY}" -B "${SCRIPT_DIR}/plot_group_l_models_and_gpu_opt.py" &
GL=$!

wait "$GA" "$GB" "$GC" "$GD" "$GE" "$GF" "$GG" "$GH" "$GI" "$GJ" "$GK" "$GL"

echo "==> Exporting Markdown/LaTeX tables (21 tables), building gallery & verifying 74 image outputs"
"${PY}" -B "${SCRIPT_DIR}/export_report_tables.py"
"${PY}" -B "${SCRIPT_DIR}/build_gallery.py"
echo "ALL_VISUALIZATIONS_DONE"
