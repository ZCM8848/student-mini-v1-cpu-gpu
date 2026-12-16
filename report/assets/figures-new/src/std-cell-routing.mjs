import {
  C, F, text, rich, rect, line, circle, poly, path, mix, tint, shade, arrow, arrowHead, dot, wrapSvg, esc,
} from './lib.mjs';

export function buildStdCellRouting(opts) {
  const W = 1800, H = 1125;
  const clean = !!(opts && opts.clean);
  const dy = clean ? 190 : 0;
  const Hc = clean ? 936 : H;
  const s = 48, ky = 0.5, X = 11, Y = 3.8, ox = 600, oy = 575, Z2 = 118, Z3 = 236, BD = 44;
  const P = (x, y, z) => [ox + (x - y) * s, oy + (x + y) * s * ky - z];

  // ---------- defs ----------
  const baseA = P(0, 0, 0), baseB = P(X, 0, 0), baseC = P(X, Y, 0), baseD = P(0, Y, 0);
  const m2A = P(0, 0, Z2), m2B = P(X, 0, Z2), m2C = P(X, Y, Z2), m2D = P(0, Y, Z2);
  const m3A = P(0, 0, Z3), m3B = P(X, 0, Z3), m3C = P(X, Y, Z3), m3D = P(0, Y, Z3);
  const ptsStr = (arr) => arr.map((q) => q[0].toFixed(2) + ',' + q[1].toFixed(2)).join(' ');
  let defs = [
    '<clipPath id="clipBase"><polygon points="' + ptsStr([baseA, baseB, baseC, baseD]) + '"/></clipPath>',
    '<pattern id="viaHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#3A454E"/><line x1="0" y1="0" x2="0" y2="6" stroke="#5F6C76" stroke-width="1.8"/></pattern>',
    '<pattern id="slabHatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="12" stroke="#BBA98F" stroke-width="1.1" opacity="0.4"/></pattern>',
    '<linearGradient id="baseSideL" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E9DFCE"/><stop offset="1" stop-color="#DCCFBB"/></linearGradient>',
    '<linearGradient id="baseSideR" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D8CBB7"/><stop offset="1" stop-color="#C9BAA3"/></linearGradient>',
  ].join('\n');

  let body = '';
  if (!clean) {
    body += rect(0, 0, W, H, { fill: C.paper });
    body += text(64, 56, '两颗芯片，一种答案 · SKY130HD STANDARD-CELL ROUTING', { size: 21, weight: 700, fill: C.rust, spacing: 2.1 });
    body += text(60, 122, '单元行之上：从本地互连到上层金属', { size: 56, weight: 700, fill: C.ink });
    body += text(64, 160, '两行等高标准单元、共享的 met1 电源轨，以及正交的 met2 / met3 布线与通孔；', { size: 25, fill: C.ink2 });
    body += text(64, 189, '这是 VexRiscv CPU 与 Vortex GPU 共用的物理语言。层高、间距与线宽均已夸大，非按比例。', { size: 24, fill: C.muted });
  }

  // ---------- helpers ----------
  function pQuad(x0, y0, x1, y1, z, o) {
    return poly([P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)], o);
  }
  function pSeg(x1, y1, x2, y2, z, w, o) {
    const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
    const nx = (-dy / len) * w, ny = (dx / len) * w;
    return poly([P(x1 + nx, y1 + ny, z), P(x2 + nx, y2 + ny, z), P(x2 - nx, y2 - ny, z), P(x1 - nx, y1 - ny, z)], o);
  }
  function pPad(cx, cy, z, half, o) {
    return pQuad(cx - half, cy - half, cx + half, cy + half, z, o);
  }
  function contactDot(x, y, z, fill) {
    const c = P(x, y, z);
    return poly([[c[0], c[1] - 4.4], [c[0] + 5.0, c[1]], [c[0], c[1] + 4.4], [c[0] - 5.0, c[1]]], { fill: fill || C.contact, stroke: '#1B2228', sw: 0.7 });
  }

  // ---------- route definitions ----------
  const via1Sites = [
    [1.35, 0.80], [2.45, 2.55], [4.20, 1.15], [4.20, 2.95],
    [6.65, 2.55], [8.85, 0.70], [10.05, 3.30],
  ];
  const routesM2 = [
    { x: 1.35, y0: 0.80, y1: 3.55 },
    { x: 2.45, y0: 0.55, y1: 2.55 },
    { x: 4.20, y0: 0.45, y1: 3.60 },
    { x: 6.65, y0: 0.35, y1: 2.55 },
    { x: 8.85, y0: 0.70, y1: 3.55 },
    { x: 10.05, y0: 0.35, y1: 3.30 },
  ];
  const via2Sites = [[4.20, 3.30], [8.85, 0.70], [2.45, 2.55], [10.05, 3.30]];
  const routesM3 = [
    { y: 0.70, x0: 0.30, x1: 10.70 },
    { y: 1.55, x0: 0.80, x1: 9.70 },
    { y: 2.55, x0: 0.30, x1: 10.70 },
    { y: 3.30, x0: 1.20, x1: 10.45 },
  ];

  // ---------- base slab sides ----------
  const sL = [P(0, Y, 0), P(X, Y, 0), P(X, Y, -BD), P(0, Y, -BD)];
  const sR = [P(X, 0, 0), P(X, Y, 0), P(X, Y, -BD), P(X, 0, -BD)];
  body += poly(sL, { fill: 'url(#baseSideL)', stroke: C.ink, sw: 1.3 });
  body += poly(sR, { fill: 'url(#baseSideR)', stroke: C.ink, sw: 1.3 });
  body += poly([P(0, Y, 0), P(X, Y, 0), P(X, Y, -8), P(0, Y, -8)], { fill: '#F4EDE1', opacity: 0.65 });
  body += poly([P(X, 0, 0), P(X, Y, 0), P(X, Y, -8), P(X, 0, -8)], { fill: '#EFE6D8', opacity: 0.55 });
  body += poly(sL, { fill: 'none', stroke: C.ink, sw: 1.3 });
  body += poly(sR, { fill: 'none', stroke: C.ink, sw: 1.3 });
  // slab side rivulet lines
  for (let k = 0; k < 5; k++) {
    const a = P(1.2 + k * 2.1, Y, -12), b = P(0.7 + k * 2.1, Y, -38);
    body += line(a[0], a[1], b[0], b[1], { stroke: '#BDAE97', sw: 1.1, opacity: 0.55 });
  }
  // base top surface
  body += poly([baseA, baseB, baseC, baseD], { fill: '#FBF6EC', stroke: C.ink, sw: 1.4 });

  // ---------- base detail (clipped) ----------
  const cells = 10, CW = 1.1, rowH = 1.9;
  let base = '';
  // cell backgrounds + grid
  for (let r = 0; r < 2; r++) {
    for (let c = 0; c < cells; c++) {
      const x0 = c * CW, x1 = x0 + CW, y0 = r * rowH, y1 = y0 + rowH;
      if ((r + c) % 2 === 0) base += pQuad(x0, y0, x1, y1, 0, { fill: '#F6EFE3', stroke: 'none' });
    }
  }
  for (let c = 0; c <= cells; c++) {
    base += line(...P(c * CW, 0, 0), ...P(c * CW, Y, 0), { stroke: '#CDBFAB', sw: 1.2, cap: 'butt' });
  }
  base += line(...P(0, rowH, 0), ...P(X, rowH, 0), { stroke: '#CDBFAB', sw: 1.3, cap: 'butt' });

  // diffusion islands
  for (let r = 0; r < 2; r++) {
    const yT = r * rowH;
    [0.37, 1.11].forEach((off, ai) => {
      for (let c = 0; c < cells; c++) {
        const cs = c * CW, ce = cs + CW;
        const y0 = yT + off, y1 = y0 + (ai === 0 ? 0.30 : 0.34);
        if ((c + ai + r) % 3 === 0) {
          base += pQuad(cs + 0.08, y0, cs + 0.46, y1, 0, { fill: '#B9D7D3', stroke: '#3F817C', sw: 1.15 });
          base += pQuad(cs + 0.60, y0, ce - 0.08, y1, 0, { fill: '#B9D7D3', stroke: '#3F817C', sw: 1.15 });
        } else {
          base += pQuad(cs + 0.08, y0, ce - 0.08, y1, 0, { fill: '#B9D7D3', stroke: '#3F817C', sw: 1.15 });
        }
      }
    });
  }
  // poly fingers
  for (let r = 0; r < 2; r++) {
    const yT = r * rowH;
    for (let c = 0; c < cells; c++) {
      const cs = c * CW;
      const offs = (c % 4 === 3) ? [0.34, 0.66] : [0.28, 0.52, 0.76];
      offs.forEach((off) => {
        base += pSeg(cs + off, yT + 0.15, cs + off, yT + 1.75, 0, 0.043, { fill: '#CB7E68', stroke: '#8E3A27', sw: 0.9 });
      });
    }
  }
  // li1 local routing + local contacts
  const liColsA = [1, 2, 4, 5, 7, 8];
  const liColsB = [0, 2, 3, 5, 6, 8, 9];
  for (let r = 0; r < 2; r++) {
    const yT = r * rowH;
    for (let c = 0; c < cells; c++) {
      const cs = c * CW;
      if (liColsA.includes(c)) {
        const yy = yT + 0.55;
        base += pSeg(cs + 0.18, yy, cs + 0.72, yy, 0, 0.042, { fill: '#96A79B', stroke: '#56655B', sw: 0.9 });
        base += contactDot(cs + 0.23, yy, 0);
      }
      if (liColsB.includes(c)) {
        const yy = yT + 1.22;
        base += pSeg(cs + 0.44, yy, cs + 0.96, yy, 0, 0.042, { fill: '#96A79B', stroke: '#56655B', sw: 0.9 });
        base += contactDot(cs + 0.91, yy, 0);
      }
      if (c === 4 || c === 7) {
        const yy = yT + 1.3;
        base += pSeg(cs + 0.92, yy, cs + 0.92, yT + 0.52, 0, 0.035, { fill: '#8C9D91', stroke: '#56655B', sw: 0.8 });
      }
    }
  }
  // M1 local signal pads and stubs
  for (let r = 0; r < 2; r++) {
    const yT = r * rowH;
    for (let c = 0; c < cells; c++) {
      const cs = c * CW;
      if (c % 2 === 1) {
        const yy = yT + 0.55;
        base += pQuad(cs + 0.74, yy - 0.14, cs + 1.02, yy + 0.14, 0, { fill: '#C26A53', stroke: '#8A3826', sw: 0.9 });
        base += contactDot(cs + 0.86, yy, 0, '#F4E4DD');
      }
      if (c % 3 === 0) {
        const yy = yT + 1.22;
        base += pSeg(cs + 0.38, yy, cs + 0.95, yy, 0, 0.055, { fill: '#C26A53', stroke: '#8A3826', sw: 0.9 });
        base += contactDot(cs + 0.86, yy, 0, '#F4E4DD');
      }
    }
  }
  // M1 landing pads for via1 sites
  via1Sites.forEach(([vx, vy]) => {
    base += pSeg(vx - 0.36, vy, vx + 0.16, vy, 0, 0.056, { fill: '#C26A53', stroke: '#8A3826', sw: 0.9 });
    base += pQuad(vx - 0.17, vy - 0.17, vx + 0.17, vy + 0.17, 0, { fill: '#D07B63', stroke: '#8A3826', sw: 1.0 });
    base += contactDot(vx - 0.32, vy, 0);
  });
  // M1 power rails (VPWR / VGND)
  const railYs = [0.10, 1.90, 3.70];
  railYs.forEach((ry) => {
    base += pQuad(0.04, ry - 0.125, X - 0.04, ry + 0.125, 0, { fill: C.rust, stroke: C.rustDark, sw: 1.2 });
    base += pSeg(0.12, ry - 0.035, X - 0.12, ry - 0.035, 0, 0.022, { fill: '#DE917C', stroke: 'none', opacity: 0.75 });
  });
  const tapXs = [[0.62, 2.25, 4.95, 7.25, 9.62], [1.35, 3.78, 6.08, 8.45, 10.35], [0.62, 2.25, 4.95, 7.25, 9.62]];
  railYs.forEach((ry, i) => {
    tapXs[i].forEach((tx) => {
      base += pPad(tx, ry, 0, 0.105, { fill: '#F1CEC2', stroke: C.rustDark, sw: 0.85 });
      base += pPad(tx, ry, 0, 0.045, { fill: '#A8442F', stroke: 'none' });
    });
  });
  body += '<g clip-path="url(#clipBase)">' + base + '</g>';
  body += poly([baseA, baseB, baseC, baseD], { fill: 'none', stroke: C.ink, sw: 1.4 });
  body += line(baseA[0], baseA[1], baseB[0], baseB[1], { stroke: '#FFFFFF', sw: 1.2, opacity: 0.45, cap: 'butt' });

  // ---------- via stack helper ----------
  function viaStack(x, y, zLow, zHigh, colLow, colHigh) {
    const lo = P(x, y, zLow), hi = P(x, y, zHigh);
    let g = '';
    g += line(lo[0], lo[1] - 24, hi[0], hi[1] + 24, { stroke: '#6B7580', sw: 2.3, dash: [2, 6], opacity: 0.75 });
    g += rect(lo[0] - 4.5, lo[1] - 24, 9, 24, { fill: 'url(#viaHatch)', stroke: C.ink, sw: 1.0, rx: 2 });
    g += rect(hi[0] - 4.5, hi[1], 9, 24, { fill: 'url(#viaHatch)', stroke: C.ink, sw: 1.0, rx: 2 });
    g += line(lo[0] - 7.5, lo[1] - 21, lo[0] + 7.5, lo[1] - 21, { stroke: colLow, sw: 3.2 });
    g += line(hi[0] - 7.5, hi[1] + 21, hi[0] + 7.5, hi[1] + 21, { stroke: colHigh, sw: 3.2 });
    const ym = (lo[1] + hi[1]) / 2 + 4;
    g += line(lo[0] - 5, ym + 2, lo[0] + 5, ym - 5, { stroke: '#7A838B', sw: 1.8 });
    g += line(lo[0] - 5, ym + 9, lo[0] + 5, ym + 2, { stroke: '#7A838B', sw: 1.8 });
    return g;
  }

  // ---------- via1 stacks ----------
  via1Sites.forEach(([vx, vy]) => { body += viaStack(vx, vy, 0, Z2, C.rust, C.blue); });

  // ---------- met2 tier ----------
  body += poly([m2A, m2B, m2C, m2D], { fill: '#FBF6EB', opacity: 0.2, stroke: 'none' });
  body += poly([m2A, m2B, m2C, m2D], { fill: 'none', stroke: '#B6AB97', sw: 1.4, dash: [7, 6] });
  // fill tiles
  const fillsM2 = [];
  for (let iy = 0; iy < 6; iy++) {
    for (let ix = 0; ix < 14; ix++) {
      const x = 0.55 + ix * 0.72, y = 0.45 + iy * 0.54;
      if (x > 10.55 || y > 3.55) continue;
      const nearRoute = routesM2.some((r) => Math.abs(x - r.x) < 0.29);
      const nearVia = via1Sites.some((v) => Math.hypot(x - v[0], y - v[1]) < 0.36);
      const keep = ((ix * 3 + iy * 5) % 7) < 3;
      if (!nearRoute && !nearVia && keep) fillsM2.push([x, y]);
    }
  }
  // a deterministic fill tile used by the callout
  fillsM2.push([7.75, 1.53]);
  fillsM2.forEach(([x, y]) => {
    body += pPad(x, y, Z2, 0.10, { fill: '#7E9AB1', opacity: 0.42, stroke: '#5D7C96', sw: 0.6 });
  });
  // routes
  routesM2.forEach((r) => {
    body += pSeg(r.x, r.y0 - 0.10, r.x, r.y1 + 0.10, Z2, 0.066, { fill: '#4D6C85', stroke: C.blueDark, sw: 1.1 });
    body += pPad(r.x, r.y0, Z2, 0.14, { fill: '#65839B', stroke: C.blueDark, sw: 1.0 });
    body += pPad(r.x, r.y1, Z2, 0.14, { fill: '#65839B', stroke: C.blueDark, sw: 1.0 });
  });
  via1Sites.forEach(([vx, vy]) => {
    body += pPad(vx, vy, Z2, 0.155, { fill: '#6786A0', stroke: C.blueDark, sw: 1.0 });
    body += pPad(vx, vy, Z2, 0.06, { fill: '#D6E1E8', stroke: 'none' });
  });

  // ---------- via2 stacks ----------
  via2Sites.forEach(([vx, vy]) => { body += viaStack(vx, vy, Z2, Z3, C.blue, C.teal); });

  // ---------- met3 tier ----------
  body += poly([m3A, m3B, m3C, m3D], { fill: '#FBF6EB', opacity: 0.1, stroke: 'none' });
  body += poly([m3A, m3B, m3C, m3D], { fill: 'none', stroke: '#B6AB97', sw: 1.4, dash: [7, 6] });
  // fill tiles
  for (let iy = 0; iy < 6; iy++) {
    for (let ix = 0; ix < 14; ix++) {
      const x = 0.55 + ix * 0.74, y = 0.42 + iy * 0.56;
      if (x > 10.55 || y > 3.55) continue;
      const nearRoute = routesM3.some((r) => Math.abs(y - r.y) < 0.27);
      const nearVia = via2Sites.some((v) => Math.hypot(x - v[0], y - v[1]) < 0.35);
      const keep = ((ix + iy * 2) % 5) < 2;
      if (!nearRoute && !nearVia && keep) {
        body += pPad(x, y, Z3, 0.105, { fill: '#7FAEA9', opacity: 0.36, stroke: '#4F8E89', sw: 0.6 });
      }
    }
  }
  // routes
  routesM3.forEach((r) => {
    body += pSeg(r.x0 - 0.10, r.y, r.x1 + 0.10, r.y, Z3, 0.078, { fill: '#2A7C77', stroke: C.tealDark, sw: 1.1 });
    body += pPad(r.x0, r.y, Z3, 0.145, { fill: '#3E908B', stroke: C.tealDark, sw: 1.0 });
    body += pPad(r.x1, r.y, Z3, 0.145, { fill: '#3E908B', stroke: C.tealDark, sw: 1.0 });
  });
  via2Sites.forEach(([vx, vy]) => {
    body += pPad(vx, vy, Z3, 0.17, { fill: '#368984', stroke: C.tealDark, sw: 1.0 });
    body += pPad(vx, vy, Z3, 0.065, { fill: '#DCEBE9', stroke: 'none' });
  });

  // ---------- callouts ----------
  function haloLine(x1, y1, x2, y2) {
    return line(x1, y1, x2, y2, { stroke: C.paper, sw: 5.5, opacity: 0.85 }) + line(x1, y1, x2, y2, { stroke: '#7E7769', sw: 1.5 });
  }
  function calloutTitle(x, y, parts, anchor) {
    return rich(x, y, parts, { size: 27, weight: 700, fill: C.ink, anchor: anchor || 'start' });
  }
  function midLabel(x, yTitle, ySub, title, sub, target, col, opts) {
    opts = opts || {};
    let g = '';
    g += text(x, yTitle, title, { size: opts.size || 27, weight: 700, fill: opts.fill || C.ink });
    g += text(x, ySub, sub, { size: 20.5, fill: C.muted });
    const start = opts.fromX === undefined ? x - 8 : opts.fromX;
    const sy = opts.fromY === undefined ? yTitle + 8 : opts.fromY;
    g += haloLine(start, sy, target[0], target[1]);
    g += dot(target[0], target[1], 4.2, col, C.paper);
    return g;
  }

  // left callouts
  const Tcell = P(0.85, 0.95, 0);
  body += midLabel(64, 590, 618, '单元行 · cell row', '等高标准单元并排，共享电源轨', [Tcell[0] - 4, Tcell[1]], C.teal, { fromX: 386, fromY: 600 });
  const Tloc = P(1.38, 2.62, 0);
  body += midLabel(64, 662, 690, 'poly / diffusion / li1', '栅极跨过有源区；li1 做单元内短接线', [Tloc[0] - 4, Tloc[1]], C.rust, { size: 25, fromX: 388, fromY: 668 });
  const Trail = P(0.55, 3.68, 0);
  body += midLabel(64, 738, 766, 'M1 电源轨 · VPWR / VGND', '沿行边界贯通，供整行单元取电', [Trail[0] - 4, Trail[1]], C.rust, { fromX: 386, fromY: 748 });

  // right callouts
  const Tm3 = P(6.0, 2.55, Z3);
  body += midLabel(1168, 492, 520, 'met3 · 水平干线', '多沿 X 方向；与 met2 正交', [Tm3[0] + 6, Tm3[1]], C.teal, { fill: C.teal, fromX: 1160, fromY: 502 });
  const Tvia = P(8.85, 0.70, Z3 - 12);
  body += midLabel(1168, 572, 600, 'via / via2 · 层间连接', '纵向打孔；只在需要处连接', [Tvia[0] + 4, Tvia[1]], C.contact, { fromX: 1160, fromY: 582 });
  const Tfill = P(7.21, 2.10, Z3);
  body += midLabel(1168, 652, 680, 'dummy fill · 密度填充', '空白处铺冗余金属，平衡图形密度', [Tfill[0] + 4, Tfill[1]], '#5C9A95', { fill: C.blue, fromX: 1160, fromY: 660 });
  const Tm2 = P(8.85, 2.2, Z2);
  body += midLabel(1168, 732, 760, 'met2 · 垂直分支', '多沿 Y 方向，由 M1 经 via 引入', [Tm2[0] + 6, Tm2[1]], C.blue, { fill: C.blue, fromX: 1160, fromY: 742 });

  // ---------- right notes block ----------
  body += line(1168, 792, 1738, 792, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  body += text(1168, 818, '图层 · LAYERS', { size: 19, weight: 700, fill: C.teal, spacing: 1.8 });
  const keys = [
    ['met3', C.teal], ['met2', C.blue], ['met1', C.rust], ['li1', C.sage],
    ['poly', '#CB7E68'], ['diffusion', '#8FB9B4'], ['via / mcon', C.contact], ['dummy fill', '#9DB4C4'],
  ];
  const colX = [1168, 1312, 1452, 1592];
  keys.forEach(([name, col], i) => {
    const colI = i % 4, rowI = Math.floor(i / 4);
    const x = colX[colI], y = 844 + rowI * 27;
    body += rect(x, y - 13, 11, 14, { fill: col, stroke: shade(col, -0.25), sw: 0.7, rx: 2 });
    body += text(x + 19, y, name, { size: 20.5, weight: 600, fill: C.ink2, family: F.mono });
  });
  body += line(1168, 890, 1738, 890, { stroke: C.rule, sw: 1.1, cap: 'butt', dash: [2, 5] });
  body += text(1168, 918, '单元等高并排，met1 电源轨压在行边界并共享。', { size: 21, fill: C.ink2 });
  body += text(1168, 943, 'met2 多沿 Y、met3 多沿 X；交叉处按需打 via。', { size: 21, fill: C.ink2 });
  body += text(1168, 968, '空白区的 dummy fill 用来平衡金属密度，改善 CMP 均匀性。', { size: 21, fill: C.ink2 });
  body += text(1168, 996, '设计语境：VexRiscv CPU + Vortex GPU；GPU 终版签核信号线长', { size: 18.5, fill: C.muted });
  body += text(1168, 1018, 'met1 21.3 m / met2 19.3 m / met3 6.5 m / met4 2.7 m / met5 0 m。', { size: 18.5, fill: C.muted, family: F.zh });

  // ---------- footer ----------
  body += line(56, 1042, 1744, 1042, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  body += text(56, 1070, '通用示意，不对应具体版图坐标；纵向间距与线宽已夸大，非按比例（schematic, not to scale）。', { size: 20.5, fill: C.ink2 });
  body += text(56, 1095, '术语：SKY130HD / sky130_fd_sc_hd — li1、met1–met5、mcon、via；dummy fill 为通用后端密度填充实践。', { size: 19.5, fill: C.muted });
  if (!clean) body += text(1744, 1070, 'TECHNICAL PLATE · 03 / 03', { size: 18, weight: 700, fill: C.faint, anchor: 'end', family: F.mono, spacing: 1.2 });

  if (clean) return wrapSvg(W, Hc, defs, rect(0, 0, W, Hc, { fill: C.paper }) + '<g transform="translate(0,-' + dy + ')">' + body + '</g>');
  return wrapSvg(W, H, defs, body);
}

export function buildStdCellRoutingClean() { return buildStdCellRouting({ clean: true }); }
