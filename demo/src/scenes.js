/* scenes.js — the observatory: chapter geometry, camera choreography and data-driven motion */
window.Scenes = (function () {
  'use strict';
  const { M4 } = GL;
  const T = (x, y, z) => M4.trans(x, y, z);
  const RY = a => M4.rotY(a);
  const SC = s => M4.scale(s, s, s);
  const MUL = (...m) => m.reduce((a, b) => M4.mul(a, b));
  const V = (x, y, z) => [x, y, z];
  const clamp = U.clamp, lerp = U.lerp;
  const COL = {
    cpu: [.30, .90, 1.0], gpu: [.68, .53, 1.0], hot: [1.0, .40, .83], mint: [.32, .97, .72],
    gold: [1.0, .80, .44], white: [.82, .90, 1.0], dim: [.26, .34, .56], line: [.22, .33, .62]
  };
  const C = (k, m = 1) => { const c = COL[k] || COL.white; return [c[0] * m, c[1] * m, c[2] * m]; };
  const mixc = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

  const S = {
    time: 0, sec: 0, prog: 0, built: false, drag: { x: 0, y: 0 }, theme: 0,
    trace: { pos: 0, idx: 0, playing: true, speed: 1, cycle: 0, count: 0, active: false, started: false, pulses: 0 },
    ant: { round: 0, start: -1, active: false, cpu: 438, gpu: 1271 },
    field: 0, mode: 0, onTrace: null, onAnt: null, onZero: null,
    labels: [], gitNodes: [], textures: {}
  };

  /* ---------------------------------------------------------- geometry helpers */
  function pushSeg(a, ca, ua, b, cb, ub, out) {
    out.push(a[0], a[1], a[2], ca[0], ca[1], ca[2], 1, ua);
    out.push(b[0], b[1], b[2], cb[0], cb[1], cb[2], 1, ub);
  }
  function circle(cx, cz, r, y, col, alpha, n = 72, dash = 0) {
    const out = [];
    for (let i = 0; i < n; i++) {
      if (dash && (i % dash === 0)) continue;
      const a0 = i / n * Math.PI * 2, a1 = (i + 1) / n * Math.PI * 2;
      const p0 = [cx + Math.cos(a0) * r, y, cz + Math.sin(a0) * r];
      const p1 = [cx + Math.cos(a1) * r, y, cz + Math.sin(a1) * r];
      pushSeg(p0, col, i / n, p1, col, (i + 1) / n, out);
    }
    return new Float32Array(out);
  }
  function rect(w, d, y, col) {
    const out = [], p = [[-w / 2, y, -d / 2], [w / 2, y, -d / 2], [w / 2, y, d / 2], [-w / 2, y, d / 2]];
    for (let i = 0; i < 4; i++) pushSeg(p[i], col, i / 4, p[(i + 1) % 4], col, (i + 1) / 4, out);
    return new Float32Array(out);
  }
  function bezier(a, b, lift, t) {
    const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + lift, (a[2] + b[2]) / 2];
    const u = 1 - t;
    return [u * u * a[0] + 2 * u * t * m[0] + t * t * b[0],
      u * u * a[1] + 2 * u * t * m[1] + t * t * b[1],
      u * u * a[2] + 2 * u * t * m[2] + t * t * b[2]];
  }
  function label(html, sec) {
    const el = document.createElement('div');
    el.className = 'glabel sec-' + sec;
    el.innerHTML = html;
    document.body.appendChild(el);
    const o = { el, sec, pos: [0, 0, 0], on: true };
    S.labels.push(o); return o;
  }

  /* ---------------------------------------------------------- textures */
  function texOf(u8, nx, ny) { return GL.makeTex(u8, nx, ny); }
  function buildTextures() {
    const d = D.die, t = S.textures;
    t.cpuWire = texOf(D.b64(d.cpu.grid.wire), d.cpu.grid.nx, d.cpu.grid.ny);
    t.gpuWire = texOf(D.b64(d.gpu.grid.wire), d.gpu.grid.nx, d.gpu.grid.ny);
    t.cpuStd = texOf(D.b64(d.cpu.grid.std), d.cpu.grid.nx, d.cpu.grid.ny);
    t.gpuStd = texOf(D.b64(d.gpu.grid.std), d.gpu.grid.nx, d.gpu.grid.ny);
    t.temp = texOf(D.b64(d.cpu.temp.t), d.cpu.grid.nx, d.cpu.grid.ny);
    t.ir = texOf(D.b64(d.cpu.temp.ir), d.cpu.grid.nx, d.cpu.grid.ny);
    t.em = texOf(D.b64(d.cpu.temp.em), d.cpu.grid.nx, d.cpu.grid.ny);
    t.power = texOf(D.b64(d.cpu.temp.p), d.cpu.grid.nx, d.cpu.grid.ny);
  }

  /* ---------------------------------------------------------- chip */
  function metalVerts(data, layer, count, col, seed) {
    const w = data.die_um[0] / 1000, d = data.die_um[1] / 1000;
    const r = U.rng(seed + layer * 131);
    const out = [];
    const horiz = layer % 2 === 0;
    for (let i = 0; i < count; i++) {
      const x = (r() - .5) * w * .92, z = (r() - .5) * d * .92;
      const len = (.02 + Math.pow(r(), 2.4) * .42) * (horiz ? w : d);
      const a = horiz ? [x, .0, z] : [x, .0, z];
      const b = horiz ? [Math.min(w / 2 * .96, x + len), .0, z] : [x, .0, Math.min(d / 2 * .96, z + len)];
      if (Math.abs(b[0] - a[0]) < .02 && Math.abs(b[2] - a[2]) < .02) continue;
      const al = .30 + r() * .4;
      pushSeg(a, col, r(), b, col, r(), out);
      // via dots are handled by the chip pin sparkle; a few short vertical ticks here
      if (r() < .16) pushSeg(b, col, r(), [b[0], .035, b[2]], col, r(), out);
    }
    return new Float32Array(out);
  }

  function makeChip(plat, sec, model, opt) {
    opt = opt || {};
    const data = D.die[plat], mm = 1000;
    const w = data.die_um[0] / mm, d = data.die_um[1] / mm;
    const refs = { plat, sec, model, w, d, parts: [] };
    const add = (o, part) => { refs.parts.push(o); o.part = part; return o; };
    const slabCol = [.028, .042, .10];
    refs.slab = add(GL.boxObj([0, -.055, 0, w, .11, d, slabCol[0], slabCol[1], slabCol[2], .96], sec, { model }), 'slab');
    refs.plane = add(GL.planeObj(w, d, [S.textures[plat + 'Wire'], S.textures[plat + 'Std']], sec,
      { model: M4.mul(model, T(0, .006, 0)), field: 0, alpha: .58 }), 'plane');
    refs.outline = add(GL.lineObj(rect(w, d, .075, C(plat, .85)), sec, { model, alpha: .75 }), 'outline');
    // macros (real DEF rectangles)
    const inst = [];
    for (const m of data.macros_list) {
      const x = (m[0] + m[2] / 2 - data.die_um[0] / 2) / mm;
      const z = -((m[1] + m[3] / 2) - data.die_um[1] / 2) / mm;
      const kind = m[4];
      const cmap = [C('cpu', .62), C('gpu', .68), C('mint', .56), C('gold', .62), C('hot', .64), C('dim', .8)][kind] || C('dim');
      const h = .045 + (kind === 4 ? .01 : 0);
      inst.push(x, h / 2, z, m[2] / mm, h, m[3] / mm, cmap[0], cmap[1], cmap[2], .82);
    }
    refs.macros = add(GL.boxObj(inst, sec, { model }), 'macros');
    // pins
    const pts = [];
    for (const p of data.pins) {
      const x = (p[0] - data.die_um[0] / 2) / mm;
      const z = -(p[1] - data.die_um[1] / 2) / mm;
      const c = p[2] ? C('hot', .8) : C('mint', .8);
      pts.push(x, .02, z, c[0], c[1], c[2], plat === 'cpu' ? .035 : .018, Math.random());
    }
    refs.pins = add(GL.pointObj(new Float32Array(pts), sec, { model, alpha: .85 }), 'pins');
    // 5 metal layers: sampled Manhattan wires proportional to the real per-layer wire length
    refs.layers = [];
    if (opt.metal) {
      const wm = data.wire_m, mx = Math.max(...Object.values(wm));
      const lc = [C('cpu', .75), C('gpu', .8), C('mint', .7), C('gold', .75), C('hot', .7)];
      Object.keys(wm).forEach((k, i) => {
        const count = Math.round(28 + wm[k] / mx * (plat === 'cpu' ? 250 : 310));
        if (count < 4) return;
        const verts = metalVerts(data, i, count, lc[i], plat === 'cpu' ? 7 : 19);
        const o = GL.lineObj(verts, sec, { model: M4.mul(model, T(0, .12 + i * .10, 0)), flow: 1, alpha: 0 });
        o.layer = i; o.baseY = .13 + i * .105; o.explodeY = .18 + i * .34;
        o.part = 'layer'; refs.layers.push(o); refs.parts.push(o);
      });
    }
    return refs;
  }

  function setChipModel(refs, model) {
    refs.model = model;
    for (const o of refs.parts) {
      if (o.part === 'layer') o.model = M4.mul(model, T(0, lerp(o.baseY, o.explodeY, refs.explode || 0), 0));
      else if (o.part === 'plane') o.model = M4.mul(model, T(0, .006, 0));
      else o.model = model;
    }
  }

  /* ---------------------------------------------------------- stars / tunnel */
  function buildStars() { S.stars = { op: 0 }; }
  function buildTunnel() {
    const arr = [], r = U.rng(3341);
    for (let i = 0; i < 190; i++) {
      const a = r() * Math.PI * 2, rad = 5 + r() * 16;
      const x = Math.cos(a) * rad, y = -3 + r() * 12, z = -30 + r() * 28;
      const len = 4 + r() * 26;
      const c = r() < .5 ? C('line') : (r() < .5 ? C('gpu', .5) : C('cpu', .4));
      pushSeg([x, y, z], c, r(), [x, y, z + len], c, r(), arr);
    }
    S.tunnel = GL.lineObj(new Float32Array(arr), 2, { alpha: 0, flow: 1 });
  }

  /* ---------------------------------------------------------- hero */
  function buildHero() {
    const sec = 0;
    const cm = MUL(T(0.8, -.15, .2), RY(-.42), SC(.58));
    const gm = MUL(T(6.1, -.1, -.5), RY(.32), SC(.68));
    S.heroC = makeChip('cpu', sec, cm, {});
    S.heroG = makeChip('gpu', sec, gm, {});
    S.heroC.explode = 0; S.heroG.explode = 0;
    const ring1 = circle(0.8, .2, 3.0, .02, C('cpu', .55), .35, 96, 5);
    const ring2 = circle(6.1, -.5, 4.1, .02, C('gpu', .55), .35, 96, 7);
    S.heroR1 = GL.lineObj(ring1, sec, { alpha: 0, flow: 1 });
    S.heroR2 = GL.lineObj(ring2, sec, { alpha: 0, flow: 1 });
    // satellite dust
    const arr = [], r = U.rng(77);
    for (let i = 0; i < 240; i++) {
      const a = r() * Math.PI * 2, rad = 2.6 + r() * 4.2;
      const x = (r() < .5 ? .8 : 6.1) + Math.cos(a) * rad;
      const z = (r() < .5 ? .2 : -.5) + Math.sin(a) * rad;
      const y = .1 + r() * 2.2;
      const c = r() < .5 ? C('cpu', .7) : C('gpu', .7);
      arr.push(x, y, z, c[0], c[1], c[2], .02 + r() * .05, r() * 100);
    }
    S.heroDust = GL.pointObj(new Float32Array(arr), sec, { alpha: 0 });
    S.labHeroC = label('<b>CPU</b> 23.92 mm² · 4,000/4,000', sec);
    S.labHeroG = label('<b>GPU</b> 54.76 mm² · 178.5M cycles', sec);
  }

  /* ---------------------------------------------------------- system / orrery */
  function buildSystem() {
    const sec = 1;
    S.p3Chip = makeChip('cpu', sec, MUL(T(1.15, 0, 0), RY(.18), SC(.78)), {});
    S.p3Chip.plane.alpha = .68;
    const pcts = [27.26, 18.83, 13.44, 8.59, 7.36, 6.57, 6.33];
    const cols = [C('hot'), C('gpu'), C('cpu'), C('mint'), C('gold'), C('gpu', .6), C('cpu', .6)];
    const inst = [];
    pcts.forEach((p, i) => {
      const x = -2.45 + i * .78, h = .24 + p / 27.26 * 1.75;
      inst.push(x, .10 + h / 2, 1.55, .44, h, .44, cols[i][0], cols[i][1], cols[i][2], .92);
    });
    S.p3Bars = GL.boxObj(inst, sec, { model: M4.ident() });
    S.p3Ring = GL.lineObj(circle(1.15, 0, 3.55, .01, C('line', .8), .28, 110, 4), sec, { model: SC(.78), alpha: .3, flow: 1 });
  }

  /* ---------------------------------------------------------- dual */
  function buildDual() {
    const sec = 2, s = .82;
    const cm = MUL(T(-4.15, 0, 0), RY(.20), SC(.78));
    const gm = MUL(T(3.95, 0, 0), RY(-.16), SC(.78));
    S.cpu = makeChip('cpu', sec, cm, { metal: true });
    S.gpu = makeChip('gpu', sec, gm, { metal: true });
    S.cpu.explode = 0; S.gpu.explode = 0;
    S.dualRingC = GL.lineObj(circle(-4.15, 0, 3.7, .01, C('cpu', .5), .35, 96, 5), sec, { alpha: 0, flow: 1 });
    S.dualRingG = GL.lineObj(circle(3.95, 0, 5.1, .01, C('gpu', .5), .35, 110, 7), sec, { alpha: 0, flow: 1 });
    // pipeline pulse (one point travelling the die perimeter)
    S.pipeP = GL.pointObj(new Float32Array(8), sec, { model: cm, alpha: 0 });
    S.pipe = { u: 0 };
    // GPU thread tide
    const tide = new Float32Array(110 * 8), p = [];
    const r = U.rng(5150);
    for (let i = 0; i < 110; i++) {
      p.push({ x: (r() - .5) * S.gpu.w * .9, z: (r() - .5) * S.gpu.d * .9, v: .4 + r() * 1.1, s: .5 + r() * .8 });
    }
    S.tideData = p;
    S.tide = GL.pointObj(tide, sec, { model: gm, alpha: 0 });
    S.labDualC = label('<b>CPU</b> 67,302 · +0.3122 ns', sec);
    S.labDualG = label('<b>GPU</b> 426,928 · +0.0459 ns', sec);
    S.tunnel = S.tunnel || null;
  }

  function init() {
    if (!GL.ok) return;
    buildTextures();
    buildStars();
    buildTunnel();
    buildHero();
    buildSystem();
    buildDual();
    buildTrace();
    buildAnt();
    buildSlack();
    buildPower();
    buildZero();
    buildGenesis();
    buildCommercial();
    buildCost();
    buildFinale();
    S.built = true;
  }


  /* ================================================================ trace */
  const TRACE_GROUPS = [
    { k: 'DFI CMD', c: C('cpu', .85), ang: -2.55 },
    { k: 'DFI ADDR', c: C('mint', .8), ang: -1.80 },
    { k: 'DFI WR', c: C('gpu', .9), ang: -1.05 },
    { k: 'DFI RD', c: C('hot', .9), ang: .30 },
    { k: 'UART', c: C('mint', .9), ang: 1.10 },
    { k: 'CLK', c: C('gold', .9), ang: 1.90 }
  ];
  const GIDX = { 'DFI CMD': 0, 'DFI ADDR': 1, 'DFI WR': 2, 'DFI RD': 3, 'UART': 4, 'CLK': 5, 'RST': 5, 'TRACE': 5 };
  let TR_MAX = 2600;
  function buildTrace() {
    const sec = 3, s = .78;
    S.traceChip = makeChip('cpu', sec, MUL(T(0, 0, 0), RY(.10), SC(s)), {});
    S.traceRing = GL.lineObj(circle(0, 0, 6.2, .015, C('line', .9), .28, 160, 3), sec, { alpha: 0, flow: 1 });
    S.traceCore = GL.pointObj(new Float32Array([0, .2, 0, .8, .95, 1, .4, 1]), sec, { alpha: 0 });
    // signal -> group map & group widths
    const sig = D.trace.signals;
    S.sigGroup = sig.map(x => GIDX[x.g] == null ? 5 : GIDX[x.g]);
    S.groupStr = TRACE_GROUPS.map(() => 1);
    sig.forEach((x, i) => { S.groupStr[S.sigGroup[i]] += x.w > 8 ? 2 : 0; });
    S.groupStr = S.groupStr.map(n => Math.min(5, 1 + Math.round(Math.log2(n))));
    S.traceBuses = TRACE_GROUPS.map((g, gi) => {
      const strands = S.groupStr[gi], out = [];
      for (let st = 0; st < strands; st++) {
        for (let i = 0; i < 26; i++) {
          const u0 = i / 26, u1 = (i + 1) / 26;
          const a = busPt(gi, u0, st, strands), b = busPt(gi, u1, st, strands);
          pushSeg(a, g.c, u0, b, g.c, u1, out);
        }
      }
      const o = GL.lineObj(new Float32Array(out), sec, { alpha: 0, flow: 1 });
      o.boost = 0; return o;
    });
    // pulse pool
    S.pulses = [];
    for (let i = 0; i < TR_MAX; i++) S.pulses.push({ on: false, g: 0, u: 0, st: 0, sp: 1, sz: .05 });
    S.pulseData = new Float32Array(TR_MAX * 8);
    S.traceP = GL.pointObj(S.pulseData, sec, { alpha: .95 });
    S.traceP.count = 0;
    S.trace.hold = 0;
  }
  function busPt(g, u, st, strands) {
    const grp = TRACE_GROUPS[g];
    const r0 = 1.75, r1 = 6.2;
    const r = lerp(r0, r1, u);
    const a = grp.ang + Math.sin(u * 3.14) * .06;
    const off = (st - (strands - 1) / 2) * .075;
    return [Math.cos(a) * r - Math.sin(a) * off, .18 + Math.sin(u * Math.PI) * 1.15, Math.sin(a) * r + Math.cos(a) * off];
  }
  function spawnTraceEvent(ei, budget) {
    const m = D.trace.evM[ei], fl = D.trace.evF[ei];
    if (!m) return 0;
    let made = 0;
    for (let si = 0; si < D.trace.signals.length && made < budget; si++) {
      if (!(m & (1 << si))) continue;
      const g = S.sigGroup[si] == null ? 5 : S.sigGroup[si];
      const n = 1 + Math.min(3, Math.floor(fl / 26));
      S.traceBuses[g].boost = Math.min(1, S.traceBuses[g].boost + .22 + fl / 160);
      for (let k = 0; k < n && made < budget; k++) {
        const p = S.pulses.find(q => !q.on);
        if (!p) return made;
        p.on = true; p.g = g; p.u = 0; p.sp = 1.3 + Math.random() * 1.4;
        p.sz = .045 + Math.min(.20, fl / 240) + Math.random() * .045;
        p.st = Math.floor(Math.random() * S.groupStr[g]); p.life = 0;
        made++;
      }
    }
    return made;
  }
  function resetTrace() {
    S.trace.pos = 0; S.trace.idx = 0; S.trace.last = 0; S.trace.cycle = 0; S.trace.hold = 0;
    for (const p of S.pulses) p.on = false;
    S.traceP.count = 0;
  }
  function updateTrace(dt, time) {
    const TR = S.trace;
    const n = D.trace.n;
    if (!TR.started) { resetTrace(); TR.started = true; }
    if (TR.playing) {
      if (TR.hold > 0) {
        TR.hold -= dt;
        if (TR.hold <= 0) resetTrace();
      } else {
        TR.pos += dt * TR.speed * .032;
        if (TR.pos >= 1) { TR.pos = 1; TR.hold = 1.1; }
        const idx = Math.max(0, Math.min(n - 1, Math.floor(TR.pos * (n - 1))));
        let budget = 96;
        if (idx < TR.last) TR.last = 0;
        const from = TR.last + 1, to = idx;
        if (to >= from) {
          const step = Math.max(1, Math.floor((to - from) / 48));
          for (let i = from; i <= to && budget > 0; i += step) budget -= spawnTraceEvent(i, Math.min(10, budget));
          TR.last = to;
        }
        TR.idx = idx;
        TR.cycle = D.trace.evC[idx];
      }
    }
    // move pulses
    let count = 0, pd = S.pulseData;
    for (let i = 0; i < TR_MAX; i++) {
      const p = S.pulses[i];
      if (!p.on) continue;
      p.u += dt * p.sp;
      if (p.u >= 1) { p.on = false; continue; }
      const pos = busPt(p.g, p.u, p.st, S.groupStr[p.g]);
      const c = TRACE_GROUPS[p.g].c;
      pd[count * 8] = pos[0]; pd[count * 8 + 1] = pos[1]; pd[count * 8 + 2] = pos[2];
      pd[count * 8 + 3] = c[0]; pd[count * 8 + 4] = c[1]; pd[count * 8 + 5] = c[2];
      pd[count * 8 + 6] = p.sz; pd[count * 8 + 7] = p.u * 9 + p.g;
      count++;
    }
    GL.updatePoints(S.traceP, pd, count);
    // ribbons + surface scan
    for (const b of S.traceBuses) {
      b.boost *= Math.exp(-dt * 2.2);
      b.alpha = .64 + b.boost * 1.0;
    }
    S.traceChip.plane.scan = (time * .18) % 1.35 - .15;
    S.traceChip.plane.alpha = .72 + .2 * Math.min(1, S.traceBuses.reduce((a, b) => a + b.boost, 0) * .35);
    if (S.onTrace) S.onTrace(TR);
  }

  /* ================================================================ antenna */
  function sampleSites(data, counts, seed) {
    const nx = data.grid.nx, ny = data.grid.ny;
    const grid = D.b64(data.grid.wire);
    const w = data.die_um[0] / 1000, d = data.die_um[1] / 1000;
    const r = U.rng(seed);
    const all = [];
    for (const n of counts) {
      const list = [];
      for (let k = 0; k < n; k++) {
        let cx = 0, cy = 0, tries = 0;
        while (tries++ < 24) {
          cx = Math.floor(r() * nx); cy = Math.floor(r() * ny);
          if (r() * 255 < grid[cy * nx + cx] + 16) break;
        }
        const fx = (cx + r()) / nx, fy = (cy + r()) / ny;
        list.push([(fx - .5) * w, .022 + r() * .03, -(fy - .5) * d]);
      }
      all.push(list);
    }
    return all;
  }
  function buildAnt() {
    const sec = 4, rnd = U.rng(404);
    /* microscopic antenna scene: long metal line, vias, gate, diode, plasma + charge */
    const grid = [];
    for (let i = -9; i <= 9; i += .6) pushSeg([i, 0, -5.2], C('line'), 0, [i, 0, 5.2], C('line'), 1, grid);
    for (let j = -5.2; j <= 5.2; j += .6) pushSeg([-9, 0, j], C('line'), 0, [9, 0, j], C('line'), 1, grid);
    S.antGrid = GL.lineObj(new Float32Array(grid), sec, { alpha: .2 });

    const cells = [];
    for (let gx = -15; gx <= 15; gx++) for (let gz = -9; gz <= -5; gz++) {
      if (rnd() < .18) continue;
      const x = gx * .52, z = gz * .52;
      const c = rnd() < .5 ? C('gpu', .30) : C('cpu', .25);
      cells.push(x, .07 + rnd() * .14, z, .42, .14 + rnd() * .22, .42, c[0], c[1], c[2], .5);
    }
    S.antCells = GL.boxObj(cells, sec, { model: M4.ident() });

    // long metal line (antenna): charge builds toward the gate end
    const metal = [];
    for (let i = 0; i < 28; i++) {
      const x = -8.1 + i * .6, t = i / 27;
      const c = t < .55 ? C('cpu', .95) : (t < .8 ? C('gpu', .95) : C('hot', .95));
      metal.push(x, 1.55, 0, .54, .16, .62, c[0], c[1], c[2], .96);
    }
    S.antMetal = GL.boxObj(metal, sec, { model: M4.ident() });
    const upper = [];
    for (let i = 0; i < 16; i++) {
      const c = C('gpu', .7);
      upper.push(-6.6 + i * .48, 2.35, -.8, .42, .12, .5, c[0], c[1], c[2], .7);
    }
    S.antUpper = GL.boxObj(upper, sec, { model: M4.ident() });

    const via = [];
    [[-6.6, 0, 1.55, 2.35], [.8, -.8, 1.55, 2.35], [3.0, 0, .56, 1.55]].forEach(([x, z, y0, y1]) => {
      const c = C('gold', .9);
      via.push(x, (y0 + y1) / 2, z, .26, y1 - y0, .26, c[0], c[1], c[2], .95);
    });
    S.antVia = GL.boxObj(via, sec, { model: M4.ident() });

    // transistor gate + diode
    const gates = [];
    const gc = C('hot', .95), mo = C('mint', .85);
    gates.push(3.0, .37, 0, 1.0, .5, 2.1, gc[0], gc[1], gc[2], .95);
    gates.push(3.0, .10, 0, 1.25, .08, 2.35, mo[0], mo[1], mo[2], .7);
    gates.push(-5.0, .32, 1.75, .9, .4, .9, gc[0], gc[1], gc[2], .6);
    gates.push(-5.0, .32, .85, .9, .4, .9, mo[0], mo[1], mo[2], .6);
    S.antGate = GL.boxObj(gates, sec, { model: M4.ident() });

    // moving charge particles along the long line
    S.antChargeBase = [];
    for (let i = 0; i < 180; i++) S.antChargeBase.push({ ph: rnd(), sp: .006 + rnd() * .012, z: (rnd() - .5) * .44, sz: .035 + rnd() * .04 });
    S.antChargeN = S.antChargeBase.length;
    S.antChargeBuf = new Float32Array(S.antChargeN * 8);
    S.antCharge = GL.pointObj(S.antChargeBuf, sec, { alpha: .95 });

    // plasma cloud above the line
    const plasma = [];
    for (let i = 0; i < 420; i++) {
      const x = -6.4 + rnd() * 10.6, y = 2.55 + rnd() * 1.15, z = -.7 + rnd() * 1.7;
      const c = rnd() < .55 ? C('gpu', .75) : C('cpu', .6);
      plasma.push(x, y, z, c[0], c[1], c[2], .03 + rnd() * .05, i);
    }
    S.antPlasma = GL.pointObj(new Float32Array(plasma), sec, { alpha: .55 });

    // gate glow / breakdown spot
    S.antGlow = GL.pointObj(new Float32Array([3.0, .72, 0, 1, .4, .9, .65, 0]), sec, { alpha: .7 });
    S.antRing = GL.lineObj(circle(3.0, .03, 1.55, .01, C('hot', .8), .35, 110, 3), sec, { alpha: .18, flow: 1 });
  }
  function updateAnt(dt, time) {
    const A = S.ant, cpuR = D.ant.cpu, gpuR = D.ant.gpu;
    if (A.start < 0) A.start = time;
    const step = 1.75, nR = 7, elapsed = time - A.start;
    let r = Math.floor(elapsed / step);
    if (elapsed > nR * step + 2.6) { A.start = time; r = 0; }
    r = Math.min(r, nR - 1);
    A.round = r;
    const cpuRound = Math.min(r, cpuR.length - 1), gpuRound = Math.min(r, gpuR.length - 1);
    A.cpu = cpuR[cpuRound].ant_nets; A.gpu = gpuR[gpuRound].ant_nets;
    // charge flow: particles ride the metal toward the gate; the last stretch turns hot
    const base = S.antChargeBase, buf = S.antChargeBuf, n = S.antChargeN;
    for (let i = 0; i < n; i++) {
      const p = base[i];
      const u = (p.ph + time * p.sp) % 1;
      const x = -8.1 + u * 11.1;
      const hot = u > .78;
      const c = hot ? C('hot', .95) : C('cpu', .9);
      buf[i * 8] = x;
      buf[i * 8 + 1] = 1.72 + Math.sin(time * 2.2 + i * .6) * .10;
      buf[i * 8 + 2] = p.z;
      buf[i * 8 + 3] = c[0]; buf[i * 8 + 4] = c[1]; buf[i * 8 + 5] = c[2];
      buf[i * 8 + 6] = p.sz * (hot ? 1.3 : 1) * (.82 + .18 * Math.sin(time * 3 + i));
      buf[i * 8 + 7] = i;
    }
    GL.updatePoints(S.antCharge, buf, n);
    S.antGlow.alpha = .35 + .35 * (.5 + .5 * Math.sin(time * 3.2));
    S.antRing.alpha = .16 + .1 * (.5 + .5 * Math.sin(time * 2.1));
    if (S.onAnt) S.onAnt({ round: r, cpu: A.cpu, gpu: A.gpu,
      cpuStage: cpuR[cpuRound].round, gpuStage: gpuR[gpuRound].stage,
      cpuMax: cpuR.length - 1, gpuMax: gpuR.length - 1 });
  }

  /* ================================================================ slack */
  function buildSlack() {
    const sec = 5, model = MUL(T(-.2, 0, 0), RY(-.18), SC(.82));
    S.slackChip = makeChip('cpu', sec, model, {});
    S.slackChip.plane.alpha = .52;
    S.slackChip.macros.alpha = .34;
    S.slackChip.pins.alpha = .38;
    S.slackRing = GL.lineObj(circle(0, 0, 3.65, .0, C('cpu', .45), .32, 110, 5), sec, { model, alpha: 0, flow: 1 });
    // 1000 real setup slacks lifted into a cloud
    const data = D.die.cpu, w = data.die_um[0] / 1000, d = data.die_um[1] / 1000;
    const grid = D.b64(data.grid.wire), nx = data.grid.nx, ny = data.grid.ny;
    const r = U.rng(8181), pts = [];
    const vals = D.sta.cpu.setupF, lo = Math.min(...vals), hi = Math.max(...vals);
    for (let i = 0; i < vals.length; i++) {
      let cx = Math.floor(r() * nx), cy = Math.floor(r() * ny);
      for (let t = 0; t < 5 && r() * 255 > grid[cy * nx + cx] + 12; t++) { cx = Math.floor(r() * nx); cy = Math.floor(r() * ny); }
      const x = ((cx + r()) / nx - .5) * w, z = -(((cy + r()) / ny) - .5) * d;
      const t = (vals[i] - lo) / (hi - lo || 1);
      const y = .22 + t * 1.15 + r() * .04;
      const c = mixc(C('cpu', .85), C('gpu', .9), t);
      pts.push(x, y, z, c[0], c[1], c[2], .028 + r() * .035, r() * 90);
    }
    S.slackCloud = GL.pointObj(new Float32Array(pts), sec, { model, alpha: 0 });
    // 86-stage critical path, raised into a filament
    const stages = D.sta.cpu.path, path = [];
    const rw = U.rng(1210);
    let x = -w * .40, z = d * .30;
    const cols = { launch_clk: C('cpu', .9), clk_to_q: C('cpu', .8), logic_cell: C('gpu', .9), buffer_cell: C('hot', .85), wire_net: C('mint', .8) };
    for (let i = 0; i < stages.length; i++) {
      x += (rw() - .45) * w * .11; z += (rw() - .5) * d * .13;
      x = clamp(x, -w * .44, w * .44); z = clamp(z, -d * .44, d * .44);
      const st = stages[i], y = .28 + st[1] / 12.27 * 1.7;
      path.push({ p: [x, y, z], c: cols[st[2]] || C('white'), kind: st[2], cum: st[1] });
    }
    const out = [];
    for (let i = 0; i < path.length - 1; i++) {
      const a = path[i], b = path[i + 1];
      pushSeg(a.p, a.c, i / path.length, b.p, b.c, (i + 1) / path.length, out);
    }
    S.path = path;
    S.pathLine = GL.lineObj(new Float32Array(out), sec, { model, alpha: .9, flow: 1 });
    S.pathNodes = GL.pointObj(new Float32Array(path.flatMap((s, i) => [s.p[0], s.p[1], s.p[2], s.c[0], s.c[1], s.c[2], .032, i])), sec, { model, alpha: .75 });
    S.pathPulse = GL.pointObj(new Float32Array(8), sec, { model, alpha: .95 });
    S.pathPulse.u = 0;
  }
  function updateSlack(dt, time) {
    S.pathPulse.u = (S.pathPulse.u + dt * .09) % 1;
    const f = S.pathPulse.u * (S.path.length - 1), i = Math.floor(f), t = f - i;
    const a = S.path[i].p, b = S.path[Math.min(S.path.length - 1, i + 1)].p;
    const x = lerp(a[0], b[0], t), y = lerp(a[1], b[1], t), z = lerp(a[2], b[2], t);
    const buf = new Float32Array([x, y, z, .85, .97, 1, .16, 0]);
    GL.updatePoints(S.pathPulse, buf, 1);
    S.slackCloud.alpha = .85;
  }

  /* ================================================================ power */
  function buildPower() {
    const sec = 6, model = MUL(T(-.75, 0, 0), RY(.14), SC(.94));
    S.powerChip = makeChip('cpu', sec, model, {});
    S.powerChip.plane.op = 0;
    S.powerChip.macros.alpha = .55;
    const d = D.die.cpu, w = d.die_um[0] / 1000, dep = d.die_um[1] / 1000;
    const planeOpt = { model: M4.mul(model, T(0, .012, 0)), alpha: .95 };
    const tex = S.textures;
    S.tempPlane = GL.planeObj(w, dep, [tex.temp], sec, Object.assign({ field: 1 }, planeOpt));
    S.irPlane = GL.planeObj(w, dep, [tex.ir], sec, Object.assign({ field: 2 }, planeOpt));
    S.emPlane = GL.planeObj(w, dep, [tex.em], sec, Object.assign({ field: 2 }, planeOpt));
    S.powerRings = [0, 1].map(i => GL.lineObj(circle(0, 0, 2.6 + i * 1.1, .02, i ? C('gpu', .55) : C('hot', .55), .3, 100, 4), sec, { model, alpha: 0, flow: 1 }));
    // rising heat
    const n = 130, data = new Float32Array(n * 8), pp = [];
    const r = U.rng(771);
    for (let i = 0; i < n; i++) pp.push({ x: (r() - .5) * w * .8, z: (r() - .5) * dep * .8, y: r() * 2.4, v: .18 + r() * .5, s: .6 + r() });
    S.heat = pp; S.heatData = data;
    S.heatP = GL.pointObj(data, sec, { model, alpha: .8 });
    // GPU reference core
    const gm = MUL(T(8.2, 0, -.6), RY(-.25), SC(.52));
    S.powerG = makeChip('gpu', sec, gm, {});
    S.powerG.plane.alpha = .55;
  }
  function updatePower(dt, time) {
    const P = S.power, w = D.die.cpu.die_um[0] / 1000, d = D.die.cpu.die_um[1] / 1000;
    S.powerChip.plane.op = 0;
    S.heatP.alpha = .8;
    for (const o of S.powerG.parts) o.op = 0;
    S.tempPlane.op = S.field === 0 ? 1 : 0;
    S.irPlane.op = S.field === 1 ? 1 : 0;
    S.emPlane.op = S.field === 2 ? 1 : 0;
    S.tempPlane.scan = (time * .09) % 1.3 - .15;
    S.irPlane.scan = (time * .14 + .3) % 1.3 - .15;
    S.emPlane.scan = (time * .11 + .6) % 1.3 - .15;
    // heat particles
    const pp = S.heat, data = S.heatData;
    for (let i = 0; i < pp.length; i++) {
      const q = pp[i];
      q.y += q.v * dt;
      if (q.y > 2.6) { q.y = .1; q.x = (Math.random() - .5) * w * .8; q.z = (Math.random() - .5) * d * .8; }
      const t = q.y / 2.6;
      const c = mixc(C('hot', .9), C('gold', .6), t);
      data[i * 8] = q.x; data[i * 8 + 1] = q.y; data[i * 8 + 2] = q.z;
      data[i * 8 + 3] = c[0]; data[i * 8 + 4] = c[1]; data[i * 8 + 5] = c[2];
      data[i * 8 + 6] = .025 + q.s * .04; data[i * 8 + 7] = i;
    }
    GL.updatePoints(S.heatP, data, pp.length);
    for (const r of S.powerRings) r.alpha = S.field === 1 ? .5 : .22;
  }

  /* ================================================================ zero */
  function buildZero() {
    const sec = 7;
    // 6,000 verification checks as a 100 x 60 dot matrix:
    //   40 rows CPU 4,000 | 10 rows GPU RTL 1,000 | 10 rows GPU gate 1,000
    const pts = [], r = U.rng(2026);
    for (let i = 0; i < 6000; i++) {
      const col = i % 100, row = Math.floor(i / 100);
      const x = (col - 49.5) / 100 * 15.2, z = (row - 29.5) / 60 * 9.2;
      const y = .08 + Math.sin(col * .11) * .02;
      let c;
      if (row < 40) c = (col + row) % 5 === 0 ? C('mint', .85) : C('cpu', .82);
      else if (row < 50) c = C('gpu', .9);
      else c = C('hot', .85);
      pts.push(x, y, z, c[0], c[1], c[2], row < 40 ? .036 : .044, col * .7 + row);
    }
    S.zeroGroup = GL.pointObj(new Float32Array(pts), sec, { alpha: 0 });
    S.zeroRing = GL.lineObj(circle(0, 0, 8.4, .0, C('line', .8), .22, 180, 3), sec, { alpha: .22, flow: 1 });
    S.zeroScan = GL.lineObj(circle(0, 0, 1, .04, C('mint', .9), .7, 120), sec, { alpha: 0, flow: 1 });
    S.zeroScan.t = 0;
    S.zeroCore = GL.pointObj(new Float32Array([0, .3, 0, .75, .95, 1, .45, 1]), sec, { alpha: .8 });
  }
  function updateZero(dt, time) {
    S.zeroScan.t = (S.zeroScan.t + dt * .16) % 1;
    const k = 1 + S.zeroScan.t * 8.2;
    S.zeroScan.model = SC(k);
    S.zeroScan.alpha = Math.max(0, .55 * (1 - S.zeroScan.t));
    S.zeroGroup.alpha = .92;
  }

  /* ================================================================ genesis */
  function buildGenesis() {
    const sec = 8, g = D.git;
    const ts = g.commits.map(c => c.t), t0 = Math.min(...ts), t1 = Math.max(...ts);
    const ch = g.commits.map(c => Math.min(c.churn, 500000));
    const cap = Math.max(1, ...ch);
    const laneCol = { 0: C('cpu', .9), 1: C('gpu', .9), '-1': C('hot', .85), 2: C('gold', .8), 3: C('mint', .8), 4: C('dim', .9), '-2': C('mint', .65) };
    const nodes = [], byH = {};
    for (const c of g.commits) {
      const x = -2.4 + (c.t - t0) / (t1 - t0 || 1) * 9.2;
      const y = c.lane * 2.6;
      const z = .12 + Math.log1p(Math.min(ch[g.commits.indexOf(c)], cap)) / Math.log1p(cap) * 8.0;
      const n = { h: c.h, x, y, z, lane: c.lane, t: c.t, s: c.s, iso: c.iso, churn: c.churn, c: laneCol[c.lane] || C('white') };
      nodes.push(n); byH[c.h] = n;
    }
    S.gitNodes = nodes;
    const nodePts = [], stems = [], edges = [];
    for (const n of nodes) {
      nodePts.push(n.x, n.y, n.z, n.c[0], n.c[1], n.c[2], .075 + Math.min(.20, Math.sqrt(n.churn / cap) * .22), n.t);
      pushSeg([n.x, n.y, 0], C('line', .8), n.t, [n.x, n.y, n.z], n.c, n.t, stems);
    }
    for (const c of g.commits) {
      const n = byH[c.h]; if (!n) continue;
      for (const ph of c.p) {
        const p = byH[ph]; if (!p) continue;
        for (let k = 0; k < 8; k++) {
          const u0 = k / 8, u1 = (k + 1) / 8;
          const a = [lerp(p.x, n.x, u0), lerp(p.y, n.y, u0), lerp(p.z, n.z, u0) + Math.sin(u0 * 3.14) * .18];
          const b = [lerp(p.x, n.x, u1), lerp(p.y, n.y, u1), lerp(p.z, n.z, u1) + Math.sin(u1 * 3.14) * .18];
          pushSeg(a, mixc(p.c, n.c, u0), u0, b, mixc(p.c, n.c, u1), u1, edges);
        }
      }
    }
    S.gitStems = GL.lineObj(new Float32Array(stems), sec, { alpha: 0 });
    S.gitEdges = GL.lineObj(new Float32Array(edges), sec, { alpha: 0, flow: 1 });
    S.gitPts = GL.pointObj(new Float32Array(nodePts), sec, { alpha: .95 });
    S.gitComet = GL.pointObj(new Float32Array(8), sec, { alpha: .9 });
    // per-day commit density skyline along the base
    (() => {
      const day = 86400, buckets = new Map();
      for (const c of g.commits) {
        const k = Math.floor((c.t - t0) / day);
        buckets.set(k, (buckets.get(k) || 0) + 1);
      }
      const out = [], maxb = Math.max(...buckets.values(), 1);
      for (const [k, v] of buckets) {
        const x = -2.4 + (k * day) / (t1 - t0 || 1) * 9.2;
        const hh = .25 + v / maxb * 2.4;
        pushSeg([x, -5.0, 0], C('line', .9), k, [x, -5.0, hh], C('mint', .7), k, out);
      }
      S.gitDays = GL.lineObj(new Float32Array(out), sec, { alpha: .28 });
    })();
    S.gitDateTicks = GL.lineObj((() => {
      const out = [];
      for (let i = 0; i <= 8; i++) {
        const x = -2.4 + i / 8 * 9.2;
        pushSeg([x, -4.7, 0], C('line', .7), i, [x, -4.7, 1.2], C('line', .7), i, out);
      }
      return new Float32Array(out);
    })(), sec, { alpha: 0 });
    S.gitPickables = nodes;
  }
  function updateGenesis(dt, time) {
    const g = D.git, nodes = S.gitNodes;
    const main = nodes.filter(n => n.lane === 0).sort((a, b) => a.t - b.t);
    if (main.length > 1) {
      const u = (time * .045) % 1, f = u * (main.length - 1), i = Math.floor(f), t = f - i;
      const a = main[i], b = main[Math.min(main.length - 1, i + 1)];
      const x = lerp(a.x, b.x, t), y = lerp(a.y, b.y, t) + .15, z = lerp(a.z, b.z, t) + .25;
      GL.updatePoints(S.gitComet, new Float32Array([x, y, z, .85, .95, 1, .2, 0]), 1);
    }
    S.gitEdges.alpha = .55;
    S.gitStems.alpha = .35;
  }
  S.gitPick = function (mx, my) {
    if (S.sec !== 8) return null;
    let best = null;
    for (const n of S.gitNodes) {
      const p = GL.project([n.x, n.y, n.z]);
      if (!p.vis) continue;
      const d = Math.hypot(p.x - mx, p.y - my);
      if (d < 17 && (!best || d < best.d)) best = { n, d };
    }
    return best ? best.n : null;
  };

  /* ================================================================ commercial audit */
  function buildCommercial() {
    const sec = 10, inst = [], r = U.rng(4242);
    // 200 mm wafer pictogram: die tiles inside a circular wafer, plus probe rings
    for (let gy = -11; gy <= 11; gy++) for (let gx = -11; gx <= 11; gx++) {
      const x = gx * .46, z = gy * .46, rad = Math.hypot(x, z);
      if (rad > 5.05) continue;
      const k = r(), hi = k > .86;
      const c = hi ? (k > .93 ? C('hot', .8) : C('mint', .75)) : (k > .5 ? C('cpu', .38) : C('gpu', .40));
      inst.push(x, .03, z, .34, .05, .34, c[0], c[1], c[2], hi ? .95 : .6);
    }
    S.wafer = GL.boxObj(inst, sec, { model: SC(.78) });
    S.waferRings = [3.3, 4.4, 5.25].map((rad, i) => GL.lineObj(circle(0, 0, rad, .006, C('line', .9), .32, 140, i === 2 ? 3 : 0), sec, { alpha: 0, flow: 1, model: SC(.78) }));
    const cross = [], rr = 5.6;
    pushSeg([-rr, .01, 0], C('line'), 0, [rr, .01, 0], C('line'), 1, cross);
    pushSeg([0, .01, -rr], C('line'), 0, [0, .01, rr], C('line'), 1, cross);
    S.waferCross = GL.lineObj(new Float32Array(cross), sec, { alpha: 0, model: SC(.78) });
    S.waferProbe = GL.pointObj(new Float32Array(8), sec, { alpha: 0.9, model: SC(.78) });
    S.waferProbe.u = 0;
  }
  function updateCommercial(dt, time) {
    S.waferProbe.u = (S.waferProbe.u + dt * .11) % 1;
    const a = S.waferProbe.u * 6.283, rad = 5.35;
    GL.updatePoints(S.waferProbe, new Float32Array([Math.cos(a) * rad, .22, Math.sin(a) * rad, .75, .95, 1, .18, 0]), 1);
    S.waferRings.forEach((r, i) => { r.alpha = .18 + i * .04; });
    S.waferCross.alpha = .16;
  }

  /* ================================================================ cost & deployment */
  function buildCost() {
    const sec = 11;
    S.costC = makeChip('cpu', sec, MUL(T(0, 0, 0), RY(-.22), SC(.78)), {});
    S.costRing = GL.lineObj(circle(0, 0, 5.2, .0, C('line', .8), .22, 160, 4), sec, { alpha: 0, flow: 1 });
  }

  /* ================================================================ finale */
  function buildFinale() {
    const sec = 9;
    const cm = MUL(T(-3.5, 0, 0), RY(-.30), SC(.55));
    const gm = MUL(T(3.7, 0, -.8), RY(.24), SC(.60));
    S.finC = makeChip('cpu', sec, cm, {});
    S.finG = makeChip('gpu', sec, gm, {});
    S.finRing = GL.lineObj(circle(0, 0, 7.4, .0, C('line', .8), .22, 160, 4), sec, { alpha: 0, flow: 1 });
    const arr = [], r = U.rng(600);
    for (let i = 0; i < 140; i++) {
      const a = r() * 6.283, rad = 4 + r() * 5;
      const c = r() < .5 ? C('cpu', .6) : C('gpu', .6);
      arr.push(Math.cos(a) * rad, .2 + r() * 1.6, Math.sin(a) * rad, c[0], c[1], c[2], .02 + r() * .04, r() * 90);
    }
    S.finDust = GL.pointObj(new Float32Array(arr), sec, { alpha: 0 });
  }

  /* ================================================================ camera + update */
  const CAMS = [
    { eye: [0.4, 8.8, 17.2], target: [0.4, .1, 0], fov: 37 },      // 0 hero
    { eye: [-1.6, 8.6, 16.0], target: [-6.0, 1.0, 0], fov: 38 },   // 1 P3 problem
    { eye: [-2.6, 9.8, 20.5], target: [-2.5, -1.5, 0], fov: 38 },  // 2 dual
    { eye: [-1.2, 13.6, 8.4], target: [-.9, 0, 0], fov: 40 },     // 3 trace
    { eye: [3.2, 5.0, 13.4], target: [-4.4, -0.55, 0], fov: 40 },  // 4 antenna microscope
    { eye: [2.6, 7.8, 12.0], target: [1.1, .2, 0], fov: 39 },     // 5 slack
    { eye: [1.4, 9.8, 11.2], target: [1.2, 0, 0], fov: 39 },      // 6 power
    { eye: [-.6, 12.4, 17.4], target: [-.8, 0, 0], fov: 37 },     // 7 zero
    { eye: [4.2, 8.4, 19.6], target: [-3.1, -1.3, .6], fov: 38 },  // 8 genesis
    { eye: [0, 10.4, 22.0], target: [0, .2, 0], fov: 36 },        // 9 finale
    { eye: [1.5, 9.4, 15.2], target: [-3.0, -1.2, 0], fov: 38 },  // 10 commercial audit
    { eye: [0.6, 8.6, 16.2], target: [-3.0, -1.1, 0], fov: 38 }    // 11 cost
  ];
  S.cam = null;
  function updateCamera(dt, time, sec) {
    const base = CAMS[sec] || CAMS[0];
    let dx = base.eye[0] - base.target[0], dy = base.eye[1] - base.target[1], dz = base.eye[2] - base.target[2];
    const yaw = S.drag.x * .62 + Math.sin(time * .035 + sec * .8) * .035;
    const pitch = clamp(S.drag.y * .42, -.38, .38);
    let x = dx * Math.cos(yaw) + dz * Math.sin(yaw);
    let z = -dx * Math.sin(yaw) + dz * Math.cos(yaw);
    let y = dy * Math.cos(pitch) - z * Math.sin(pitch);
    z = dy * Math.sin(pitch) + z * Math.cos(pitch);
    // portrait screens: pull the camera back so the model stays in frame
    const asp = innerWidth / Math.max(1, innerHeight);
    const pull = asp < 1 ? Math.min(2.3, 1.14 / asp) : 1;
    x *= pull; y *= pull; z *= pull;
    const eye = [base.target[0] + x, base.target[1] + y, base.target[2] + z];
    if (!S.cam) S.cam = { eye: eye.slice(), target: base.target.slice(), fov: base.fov };
    const k = 1 - Math.exp(-dt * 2.0);
    for (let i = 0; i < 3; i++) {
      S.cam.eye[i] += (eye[i] - S.cam.eye[i]) * k;
      S.cam.target[i] += (base.target[i] - S.cam.target[i]) * k;
    }
    S.cam.fov += (base.fov - S.cam.fov) * k;
    GL.setCamera(S.cam);
  }
  function updateLabels(sec) {
    for (const L of S.labels) {
      if (L.sec !== sec) { L.el.style.opacity = 0; continue; }
      const p = GL.project(L.pos);
      if (!p.vis) { L.el.style.opacity = 0; continue; }
      L.el.style.opacity = .92;
      L.el.style.transform = `translate(${p.x + 12}px,${p.y - 8}px)`;
    }
  }

  S.update = function (dt, time, sec, prog) {
    if (!S.built) return;
    S.time = time; S.sec = sec; S.prog = prog;
    // global visibility reset
    for (const o of GL.objects) o.op = 0;
    S.stars.op = 0;
    if (S.tunnel) S.tunnel.op = sec === 2 ? .5 : 0;
    for (const o of GL.objects) if (o.sec === sec) o.op = 1;
    // section animation
    if (sec === 0) {
      const t = time * .035;
      setChipModel(S.heroC, MUL(T(0.8, -.15, .2), RY(-.42 + t * .6), SC(.58)));
      setChipModel(S.heroG, MUL(T(6.1, -.1, -.5), RY(.32 - t * .4), SC(.68)));
      S.heroR1.alpha = .35; S.heroR2.alpha = .35; S.heroDust.alpha = 0;
      S.labHeroC.pos = M4.xf(S.heroC.model, [0, 1.0, 0]); S.labHeroG.pos = M4.xf(S.heroG.model, [0, 1.1, 0]);
    } else if (sec === 1) {
      S.p3Chip.plane.scan = (time * .07) % 1.3 - .15;
      S.p3Ring.alpha = .28;
      S.p3Bars.alpha = .92;
    } else if (sec === 2) {
      const explode = S.mode === 1 ? 1 : 0;
      S.cpu.explode += (explode - S.cpu.explode) * Math.min(1, dt * 3.2);
      S.gpu.explode += (explode - S.gpu.explode) * Math.min(1, dt * 3.2);
      setChipModel(S.cpu, S.cpu.model); setChipModel(S.gpu, S.gpu.model);
      for (const L of S.cpu.layers.concat(S.gpu.layers)) {
        L.op = S.mode === 1 ? 1 : (S.mode === 2 ? .10 : .0);
        L.alpha = S.mode === 1 ? .95 : .55;
      }
      S.cpu.plane.op = S.mode === 1 ? .28 : 1; S.gpu.plane.op = S.mode === 1 ? .28 : 1;
      S.cpu.macros.op = 1; S.gpu.macros.op = 1;
      S.cpu.macros.alpha = S.mode === 1 ? .45 : .9; S.gpu.macros.alpha = S.mode === 1 ? .45 : .9;
      S.cpu.pins.op = 1; S.gpu.pins.op = 1;
      S.cpu.outline.alpha = .8; S.gpu.outline.alpha = .8;
      S.dualRingC.alpha = .32; S.dualRingG.alpha = .32;
      // pipeline spark travels the CPU perimeter
      S.pipe.u = (S.pipe.u + dt * .16) % 1;
      const w = S.cpu.w / 2, d = S.cpu.d / 2;
      const u = S.pipe.u, per = 4 * (w + d);
      let px, pz;
      const q = u * per, side = Math.floor(q / (per / 4)), f = (q % (per / 4)) / (per / 4);
      if (side === 0) { px = -w + 2 * w * f; pz = -d; }
      else if (side === 1) { px = w; pz = -d + 2 * d * f; }
      else if (side === 2) { px = w - 2 * w * f; pz = d; }
      else { px = -w; pz = d - 2 * d * f; }
      GL.updatePoints(S.pipeP, new Float32Array([px, .18, pz, .85, .97, 1, .11, 0]), 1);
      // GPU thread tide
      const td = S.tideData, data = new Float32Array(td.length * 8);
      for (let i = 0; i < td.length; i++) {
        const q2 = td[i]; q2.x += q2.v * dt * .8;
        if (q2.x > S.gpu.w * .45) q2.x = -S.gpu.w * .45;
        const c = i % 7 === 0 ? C('mint', .8) : C('gpu', .85);
        data[i * 8] = q2.x; data[i * 8 + 1] = .05 + Math.sin(q2.x * 3 + time * 2) * .02; data[i * 8 + 2] = q2.z;
        data[i * 8 + 3] = c[0]; data[i * 8 + 4] = c[1]; data[i * 8 + 5] = c[2];
        data[i * 8 + 6] = .028 + q2.s * .022; data[i * 8 + 7] = i;
      }
      GL.updatePoints(S.tide, data, td.length);
      S.labDualC.pos = M4.xf(S.cpu.model, [0, 1.05, 0]); S.labDualG.pos = M4.xf(S.gpu.model, [0, 1.35, 0]);
    } else if (sec === 3) {
      updateTrace(dt, time);
      S.traceRing.alpha = .28; S.traceCore.alpha = .7;
      S.traceChip.outline.alpha = .8;
    } else if (sec === 4) {
      updateAnt(dt, time);
      S.antGrid.alpha = .2; S.antMetal.alpha = .96; S.antCells.alpha = .55;
    } else if (sec === 5) {
      updateSlack(dt, time);
      S.slackRing.alpha = .3;
    } else if (sec === 6) {
      updatePower(dt, time);
    } else if (sec === 7) {
      updateZero(dt, time);
    } else if (sec === 8) {
      updateGenesis(dt, time);
      S.gitDateTicks.alpha = .35;
    } else if (sec === 9) {
      S.finRing.alpha = .24; S.finDust.alpha = 0;
    } else if (sec === 10) {
      updateCommercial(dt, time);
    } else if (sec === 11) {
      S.costRing.alpha = .24;
      S.costC.plane.scan = (time * .08) % 1.3 - .15;
    }
    // labels + camera
    updateLabels(sec);
    updateCamera(dt, time, sec);
    GL.setTheme(S.theme);
  };

  S.init = init;
  S.setTheme = t => { S.theme = t ? 1 : 0; };
  S.setMode = m => { S.mode = m | 0; };
  S.setField = m => { S.field = m | 0; };
  S.togglePlay = () => { S.trace.playing = !S.trace.playing; return S.trace.playing; };
  S.setSpeed = v => { S.trace.speed = v; };
  S.resetTrace = () => { resetTrace(); S.trace.started = true; };
  S.seekTrace = f => {
    const TR = S.trace, n = D.trace.n;
    TR.pos = clamp(f, 0, 1); TR.last = Math.max(0, Math.floor(TR.pos * (n - 1)) - 1);
    TR.hold = 0; TR.started = true; TR.idx = Math.max(0, Math.floor(TR.pos * (n - 1)));
    TR.cycle = D.trace.evC[TR.idx]; TR.cycle = D.trace.evC[TR.idx];
    for (const p of S.pulses) p.on = false; S.traceP.count = 0;
  };
  S.traceInfo = () => S.trace;
  S.setDrag = (x, y) => { S.drag.x = x; S.drag.y = y; };
  S.antInfo = () => S.ant;
  S.build = () => { if (!S.built) init(); };
  return S;
})();
