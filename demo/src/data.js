/* data.js — decode the embedded packs and expose the fact sheet + helpers */
window.D = (function () {
  const P = window.__PACKS, A = {};
  const dec = s => {
    const bin = atob(s), u = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    return u;
  };
  const u16 = s => { const b = dec(s); return new Uint16Array(b.buffer, 0, b.length >> 1); };
  const i16 = s => { const b = dec(s); return new Int16Array(b.buffer, 0, b.length >> 1); };
  const u32 = s => { const b = dec(s); return new Uint32Array(b.buffer, 0, b.length >> 2); };

  /* ---- headline facts: final README / CPU_FINAL_REPORT / SIGNOFF_REPORT / report_tables ---- */
  const facts = {
    clock: 100, period: 10, process: 'SKY130HD', date: '2026.11—12',
    cpu: { die: '5.2 × 4.6 mm', area: 23.92, setup: 0.3122, hold: 0.3219, tns: 0, drc: 0, ant: 0,
      wire: 6.7511, vias: 562107, std: 67302, macros: 37, sram: 12, rom: 25,
      power: 195.93, range: [192, 202], cover: 98.34, vectorless: 188.92, basePower: 163.0,
      sqrt5: 100.54, sqrt5mj: 19.70, quad: '4,000/4,000', gateGeo: 1.8515, p3Geo: 5.558,
      p3Total: 6.94, nano: '52/52', e2e: 1.2398, e2eTotal: 1.2319, moe: 7.4195, score: '10/10' },
    gpu: { die: '7.4 × 7.4 mm', area: 54.76, setup: 0.0459, hold: 0.0623, tns: 0, drc: 0, ant: 0,
      wire: 49.856, vias: 4225563, std: 426928, macros: 37,
      power: 1304.98, cover: 100.0, vectorless: 1381.48,
      sqrt5: 185.89, sqrt5mj: 242.59, cycles: 178531625, gateCycles: 18434861,
      rtl: '1,000/1,000', gate: '1,000/1,000', parity: '2,062/2,062', sessions: '13/13',
      opt: { gateCycles: 124457401, geomean: 1.2358, p3Ok: 2.3900, e2e: 1.3228,
        sqrt5: 144.02, sqrt5mj: 188.03, power: 1305.52, sessions: '13/13', proto: '90/90', score: '10/10' } },
    verify: { quad: 4000, gpuRtl: 1000, gpuGate: 1000, gpuOptRtl: 1000, gpuOptGate: 1000,
      mismatches: 0, races: 0, sessions: 13,
      nanoCpu: 52, saif: 30, factorial: '8/8', softfloat0: 71.68, softfloat4: 10.19 },
    power: { tmax: 32.35, tavg: 31.86, tamb: 25, dT: 7.35, densityCpu: 8.191, densityGpu: 23.831,
      irC4: 0.462, irWb: 23.36, irLimit: 90, em: 2535, energy13: 171.799, baseEnergy13: 196.27,
      gpuEnergy13: 2064.56 },
    ops: { baseCycles: 44655332, candCycles: 13944257, total: 3.202417,
      ci: [1.758706, 1.950699], regress: 0, p: '9.13e-252' },
    area: { p3: 79516.3, gates: 13892, pct: 0.332 },
    effort: { commits: 91, mainCommits: 75, days: 24.8, experiments: 19, figures: 37, repoGB: 29,
      intervals: 279, saif: 30, sessions: 52 + 26 },
    tools: { openroad: 'OpenROAD', yosys: 'Yosys', sta: 'OpenSTA', klayout: 'KLayout 0.30.12',
      verilator: 'Verilator 5.040', rcx: 'OpenRCX', pdn: 'PDNSim', gds: 'GDSII' },
    commercial: { matched: 42, formality: 17257, conformal: 16327, files: 59,
      ptCpu: [0.385294, 0.278770], ptGpu: [-0.101818, -0.176690],
      ptNote: 'PrimeTime S-2021.06-SP3 · Formality · Conformal · VCS' },
    sources: {
      cpu: 'README.md · 核心验收指标总览 / visualizations/report_tables.md',
      gpu: 'README.md · GPU 未修改基线签核 / SIGNOFF_REPORT.md',
      verify: 'exp1_ops_stats.json / exp2_nano_llm.json / gpu_evidence',
      power: 'exp4_ppa_energy.json / exp10_power_grid_irdrop.json / exp13_power_density_thermal.json',
      ant: 'exp8_physical_extras.json · ant_work_v5 / inc4 logs'
    }
  };

  /* ---- die ---- */
  const die = P.die;
  const trace = P.trace;
  const tn = trace.n, rb = dec(trace.records);
  const evC = new Uint32Array(tn), evM = new Uint32Array(tn), evF = new Uint8Array(tn);
  for (let i = 0; i < tn; i++) {
    const o = i * 9;
    evC[i] = rb[o] | rb[o + 1] << 8 | rb[o + 2] << 16 | rb[o + 3] << 24;
    evM[i] = rb[o + 4] | rb[o + 5] << 8 | rb[o + 6] << 16 | rb[o + 7] << 24;
    evF[i] = rb[o + 8];
  }

  const ops = P.ops;
  const opc = {
    br: u32(ops.cycles.base_rtl_cyc), bcr: u32(ops.cycles.cand_rtl_cyc),
    bg: u32(ops.cycles.base_gate_cyc), bcg: u32(ops.cycles.cand_gate_cyc),
    n: ops.n, op: ops.op, cat: ops.cat, sp: ops.speedup
  };
  const sta = P.sta;
  sta.cpu.setupF = Float32Array.from(sta.cpu.setup);
  sta.cpu.holdF = Float32Array.from(sta.cpu.hold);

  return {
    P, A, facts, b64: dec, die, trace: Object.assign({}, trace, { evC, evM, evF }),
    sta, ant: P.ant, power: P.power, ops: opc, opsRaw: ops, nano: P.nano, git: P.git,
    commercial: P.commercial, problem: P.problem, cost: P.cost, models_gpu: P.models_gpu,
    assets: A
  };
})();

window.U = {
  clamp: (v, a = 0, b = 1) => v < a ? a : v > b ? b : v,
  lerp: (a, b, t) => a + (b - a) * t,
  smooth: t => t * t * (3 - 2 * t),
  ease: t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2,
  damp: (a, b, l, dt) => a + (b - a) * (1 - Math.exp(-l * dt)),
  pad: (n, w = 6) => String(Math.max(0, Math.round(n))).padStart(w, '0'),
  int: n => Math.round(n).toLocaleString('en-US'),
  num: (n, d = 1) => (+n).toFixed(d),
  date: sec => new Date(sec * 1000).toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' }),
  hash: n => { let x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); },
  rng(seed) {
    let s = seed >>> 0;
    return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  },
  gauss(r) { let u = 0, v = 0; while (!u) u = r(); while (!v) v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(6.283185 * v); },
  reduced: matchMedia('(prefers-reduced-motion: reduce)').matches,
  mobile: matchMedia('(max-width: 980px)').matches,
  dpr: Math.min(devicePixelRatio || 1, 2)
};
