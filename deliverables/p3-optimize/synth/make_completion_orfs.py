#!/usr/bin/env python3
"""Generate completion.json for the full-SoC physical implementation via ORFS."""
import shutil
import hashlib, json, os, re
from pathlib import Path

BASE = Path(os.environ.get('SOC_ROOT', Path(__file__).resolve().parents[3])).resolve() / 'deliverables/p3-optimize/synth'
ORFS = BASE / 'orfs_run'
RES = ORFS / 'results/sky130hd/cpu_soc/base'
LOGS = ORFS / 'logs/sky130hd/cpu_soc/base'
PLAT = os.environ.get('SKY130_PLAT_DIR', os.path.join(os.environ.get('ORFS_FLOW', '/home/soclab/src/orfs-clean-aabf2a/flow'), 'platforms/sky130hd'))

def sha256(p):
    if not Path(p).exists(): return None
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()

# ---- inputs ----
inputs = {
    'surgery.py': BASE/'surgery.py',
    'soc_macro.v': BASE/'soc_macro.v',
    'VexRiscv_macro.v': BASE/'VexRiscv_macro.v',
    'p3_dot4.v': BASE/'p3_dot4.v',
    'bb_macros.v': BASE/'bb_macros.v',
    'vortex_sp_wrapper.v': BASE/'macros/vortex_sp_wrapper.v',
    'sram_sky130.lef': BASE/'macros/sram_sky130.lef',
    'sram_liberty': BASE/'openram/output_vortex_sp_TT_1p8V_25C.lib',
    'sram_gds': BASE/'openram/output_vortex_sp.gds',
    'orfs_config': BASE/'orfs_designs/sky130hd/cpu_soc/config.mk',
    'orfs_macro_placement': BASE/'orfs_designs/sky130hd/cpu_soc/macro-placement.tcl',
    'orfs_sdc': BASE/'orfs_designs/sky130hd/cpu_soc/constraint.sdc',
    'yosys': Path(os.environ.get('YOSYS_BIN') or shutil.which('yosys') or '/home/soclab/tools/oss-cad-suite/bin/yosys'),
    'openroad': Path(os.environ.get('OPENROAD_BIN') or shutil.which('openroad') or '/home/soclab/.local/OpenROAD/bin/openroad'),
    'klayout': Path('/usr/bin/klayout'),
}
for i in range(25):
    inputs[f'rom_bank_{i:02d}.lef'] = BASE/f'macros/rom_banks/student_mini_cpu_rom_bank_{i:02d}.lef'
    inputs[f'rom_bank_{i:02d}.lib'] = BASE/f'macros/rom_banks/student_mini_cpu_rom_bank_{i:02d}_typ.lib'
    inputs[f'rom_bank_{i:02d}.gds'] = BASE/f'macros/rom_gds/student_mini_cpu_rom_bank_{i:02d}.gds'
bindings = {str(p): sha256(p) for name, p in inputs.items() if Path(p).exists()}

# ---- outputs ----
outputs = {}
for name in ['6_final.def', '6_final.spef', '6_final.sdc', '6_final.v', '6_final.gds']:
    p = RES / name
    if p.exists():
        outputs[name] = {'path': str(p), 'sha256': sha256(p), 'bytes': p.stat().st_size}

# ---- metrics from ORFS report.json ----
metrics = {}
rpt = LOGS / '6_report.json'
if rpt.exists():
    d = json.load(open(rpt))
    metrics = {
        'wns_ns': d.get('wns', d.get('setup__wns', '?')),
        'tns_ns': d.get('tns', d.get('setup__tns', '?')),
        'drc': d.get('drc__violations', d.get('route__drc_errors', '?')),
        'antenna': d.get('antenna__violations', d.get('route__antenna_errors', '?')),
        'area': d.get('design__instance__area', '?'),
    }
# fallback: parse finish log
fl = ORFS / 'finish3.log'
if not metrics and fl.exists():
    txt = fl.read_text(errors='replace')
    m = re.search(r'wns\s+[=:]?\s*(-?[\d.]+)', txt, re.I)
    if m: metrics['wns_ns'] = float(m.group(1))
    m = re.search(r'tns\s+[=:]?\s*(-?[\d.]+)', txt, re.I)
    if m: metrics['tns_ns'] = float(m.group(1))

completion = {
    'status': 'FULL_SOC_PHYSICAL_IMPLEMENTATION_ORFS',
    'design': 'cpu_student_mini_physical_top_asic',
    'platform': 'sky130hd (sky130A PDK, ORFS flow)',
    'clock_period_ns': 10.0,
    'frequency_mhz': 100,
    'components': ['VexRiscv_Full_4k + LiteX SoC', 'p3_dot4 @ 0xF0001000',
                   '12 x vortex_sp_32x1024_w4 SRAM (OpenRAM-generated)',
                   '25 x student_mini_cpu_rom_bank_NN'],
    'macros': {'sram': 12, 'rom': 25, 'total': 37},
    'metrics': metrics,
    'tools': {'yosys': '0.69+117', 'openroad': '26Q3-2130', 'openram': '1.2.49', 'klayout': '0.30.12'},
    'bindings': bindings,
    'outputs': outputs,
}
dst = BASE / 'chip-top-build' / 'completion.json'
dst.write_text(json.dumps(completion, indent=2) + '\n')
print(f'wrote {dst}')
print('metrics:', metrics)
print('outputs:', list(outputs.keys()))
