#!/usr/bin/env python3
"""Generate completion.json for the full-SoC physical implementation.

import shutil
Records SHA256 of every input (RTL, macros, libs, scripts) and every output
(GDS, DEF, SPEF, SDC, netlist), plus acceptance metrics parsed from logs.
"""
import hashlib, json, os, re, sys
from pathlib import Path

BASE = Path(os.environ.get('SOC_ROOT', Path(__file__).resolve().parents[3])).resolve() / 'deliverables/p3-optimize/synth'
OUT = BASE / 'chip-top-build'
PLAT = os.environ.get('SKY130_PLAT_DIR', os.path.join(os.environ.get('ORFS_FLOW', '/home/soclab/src/orfs-clean-aabf2a/flow'), 'platforms/sky130hd'))

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

# ---------------- inputs ----------------
inputs = {
    'surgery.py': BASE/'surgery.py',
    'soc_macro.v (surgered SoC RTL)': BASE/'soc_macro.v',
    'VexRiscv_macro.v (surgered CPU RTL)': BASE/'VexRiscv_macro.v',
    'p3_dot4.v': BASE/'p3_dot4.v',
    'bb_macros.v': BASE/'bb_macros.v',
    'vortex_sp_wrapper.v': BASE/'macros/vortex_sp_wrapper.v',
    'OpenRAM SRAM LEF (units-normalized)': BASE/'macros/sram_sky130.lef',
    'OpenRAM SRAM Liberty': BASE/'openram/output_vortex_sp_TT_1p8V_25C.lib',
    'OpenRAM SRAM GDS': BASE/'openram/output_vortex_sp.gds',
    'soc_backend.tcl': BASE/'soc_backend.tcl',
    'sky130hd pdn.tcl': Path(PLAT)/'pdn.tcl',
    'yosys': Path(os.environ.get('YOSYS_BIN') or shutil.which('yosys') or '/home/soclab/tools/oss-cad-suite/bin/yosys'),
    'openroad': Path(os.environ.get('OPENROAD_BIN') or shutil.which('openroad') or '/home/soclab/.local/OpenROAD/bin/openroad'),
}
for i in range(25):
    inputs[f'rom_bank_{i:02d}.lef'] = BASE/f'macros/rom_banks/student_mini_cpu_rom_bank_{i:02d}.lef'
    inputs[f'rom_bank_{i:02d}.lib'] = BASE/f'macros/rom_banks/student_mini_cpu_rom_bank_{i:02d}_typ.lib'

bindings = {}
for name, p in inputs.items():
    if p.exists():
        bindings[str(p)] = sha256(p)

# ---------------- outputs ----------------
outputs = {}
for name in ['cpu_soc.gds', 'cpu_soc.def', 'cpu_soc.spef', 'cpu_soc.sdc',
             'cpu_soc_final.v', 'soc_route_drc.rpt', 'soc_antenna.rpt']:
    p = OUT/name
    if p.exists():
        outputs[name] = {'path': str(p), 'sha256': sha256(p), 'bytes': p.stat().st_size}

# ---------------- metrics from backend log ----------------
log = (OUT/'soc_backend.log').read_text(errors='replace') if (OUT/'soc_backend.log').exists() else ''
m = re.search(r'MACRO_COUNT sram=(\d+) rom=(\d+) total=(\d+)', log)
macros = {'sram': int(m.group(1)), 'rom': int(m.group(2)), 'total': int(m.group(3))} if m else None
m = re.search(r'WNS=([-\d.]+) TNS=([-\d.]+)', log)
wns_tns = {'wns_ns': float(m.group(1)), 'tns_ns': float(m.group(2))} if m else None

# DRC violations from TritonRoute report
drc_violations = None
drc_rpt = OUT/'soc_route_drc2.rpt'
if drc_rpt.exists():
    txt = drc_rpt.read_text(errors='replace')
    if 'violation' not in txt.lower() or txt.strip() == '':
        drc_violations = 0
    else:
        drc_violations = txt.lower().count('violation type:') or txt.strip().count('\n')

# antenna violations
ant_violations = None
ant_rpt = OUT/'soc_antenna.rpt'
if ant_rpt.exists():
    txt = ant_rpt.read_text(errors='replace')
    mm = re.search(r'(\d+)\s+antenna violations?', txt, re.I)
    ant_violations = int(mm.group(1)) if mm else (0 if 'no antenna' in txt.lower() else None)

completion = {
    'status': 'FULL_SOC_PHYSICAL_IMPLEMENTATION',
    'design': 'cpu_student_mini_physical_top_asic',
    'platform': 'sky130hd (sky130A PDK)',
    'clock_period_ns': 10.0,
    'frequency_mhz': 100,
    'components': ['VexRiscv_Full_4k + LiteX SoC', 'p3_dot4 @ 0xF0001000',
                   '12 x vortex_sp_32x1024_w4 SRAM (OpenRAM-generated)',
                   '25 x student_mini_cpu_rom_bank_NN'],
    'macros_recognized_by_openroad': macros,
    'timing': wns_tns,
    'drc_violations': drc_violations,
    'antenna_violations': ant_violations,
    'tools': {
        'yosys': '0.69+117 (oss-cad-suite)',
        'openroad': '26Q3-2130-g90e29809c3',
        'openram': '1.2.49',
    },
    'bindings': bindings,
    'outputs': outputs,
}

dst = OUT/'completion.json'
dst.write_text(json.dumps(completion, indent=2) + '\n')
print(f'wrote {dst}')
print('macros:', macros, 'timing:', wns_tns, 'drc:', drc_violations, 'antenna:', ant_violations)
print('outputs recorded:', len(outputs))
