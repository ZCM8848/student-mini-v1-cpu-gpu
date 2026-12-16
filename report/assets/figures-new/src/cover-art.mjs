import {
  C, rect, line, circle, poly, path, shade, wrapSvg,
} from './lib.mjs';

// A4 portrait cover art for 《两颗芯片，一种答案》.
// No <text> elements by design: all typography is overlaid by HTML on the cover.
// Both dies share the same px/mm scale S, so their footprint areas stay in the
// exact ratio 23.92 : 54.76 (GPU side = 7.40 mm, CPU side = sqrt(23.92) mm).
export function buildCoverArt() {
  const W = 2100, H = 2970, S = 68;
  const gpu = { L: 7.40, s: S, x0: 1600, y0: 1520, thick: 48 };
  const cpu = { L: Math.sqrt(23.92), s: S, x0: 1270, y0: 2240, thick: 34 };
  const iso = (d) => (x, y, z) => [d.x0 + (x - y) * d.s * 0.8660254, d.y0 + (x + y) * d.s * 0.5 - z];
  const Qg = iso(gpu), Qc = iso(cpu);

  const gpuTop = [Qg(0, 0, 0), Qg(gpu.L, 0, 0), Qg(gpu.L, gpu.L, 0), Qg(0, gpu.L, 0)];
  const cpuTop = [Qc(0, 0, 0), Qc(cpu.L, 0, 0), Qc(cpu.L, cpu.L, 0), Qc(0, cpu.L, 0)];
  const gpuCore = { x0: 1.96, x1: 5.44, y0: 1.98, y1: 5.42 };
  const cpuCore = { x0: 1.56, x1: 3.33, y0: 1.60, y1: 3.29 };
  const gCorePts = [Qg(gpuCore.x0, gpuCore.y0, 0), Qg(gpuCore.x1, gpuCore.y0, 0), Qg(gpuCore.x1, gpuCore.y1, 0), Qg(gpuCore.x0, gpuCore.y1, 0)];
  const cCorePts = [Qc(cpuCore.x0, cpuCore.y0, 0), Qc(cpuCore.x1, cpuCore.y0, 0), Qc(cpuCore.x1, cpuCore.y1, 0), Qc(cpuCore.x0, cpuCore.y1, 0)];
  const ps = (arr) => arr.map((q) => q[0].toFixed(2) + ',' + q[1].toFixed(2)).join(' ');

  const defs = [
    '<clipPath id="clipGpuTop"><polygon points="' + ps(gpuTop) + '"/></clipPath>',
    '<clipPath id="clipCpuTop"><polygon points="' + ps(cpuTop) + '"/></clipPath>',
    '<clipPath id="clipGpuCore"><polygon points="' + ps(gCorePts) + '"/></clipPath>',
    '<clipPath id="clipCpuCore"><polygon points="' + ps(cCorePts) + '"/></clipPath>',
    '<radialGradient id="warmGlow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#F3E7D3" stop-opacity="0.9"/><stop offset="0.62" stop-color="#F3E7D3" stop-opacity="0.45"/><stop offset="1" stop-color="#F3E7D3" stop-opacity="0"/></radialGradient>',
    '<radialGradient id="tealGlow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#D6E8E4" stop-opacity="0.65"/><stop offset="0.65" stop-color="#D6E8E4" stop-opacity="0.25"/><stop offset="1" stop-color="#D6E8E4" stop-opacity="0"/></radialGradient>',
  ].join('\n');

  function pQuad(Q, x0, y0, x1, y1, z, o) {
    return poly([Q(x0, y0, z), Q(x1, y0, z), Q(x1, y1, z), Q(x0, y1, z)], o);
  }
  function pSeg(Q, x1, y1, x2, y2, z, w, o) {
    const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
    const nx = (-dy / len) * w, ny = (dx / len) * w;
    return poly([Q(x1 + nx, y1 + ny, z), Q(x2 + nx, y2 + ny, z), Q(x2 - nx, y2 - ny, z), Q(x1 - nx, y1 - ny, z)], o);
  }
  function pPad(Q, cx, cy, z, half, o) {
    return pQuad(Q, cx - half, cy - half, cx + half, cy + half, z, o);
  }

  // ----- decorative routing lines (low contrast; only in the right/lower art zone) -----
  function route(points, color, opacity, sw) {
    const d = points.map((p, i) => (i === 0 ? 'M ' : 'L ') + p[0] + ' ' + p[1]).join(' ');
    return path(d, { stroke: color, sw: sw, opacity: opacity, join: 'round', cap: 'round' });
  }
  function via(x, y, color, r) {
    r = r || 10.5;
    return circle(x, y, r, { fill: C.paper, stroke: color, sw: 3.4, opacity: 0.9 }) +
      circle(x, y, r * 0.38, { fill: color, opacity: 0.9 });
  }

  let body = '';
  body += rect(0, 0, W, H, { fill: C.paper });

  // soft colour fields behind the dies (kept out of the left / top-left text zone)
  body += '<ellipse cx="1730" cy="2060" rx="700" ry="760" fill="url(#warmGlow)" opacity="0.9"/>';
  body += '<ellipse cx="1590" cy="1800" rx="540" ry="450" fill="url(#tealGlow)" opacity="0.65"/>';

  // pale concentric arcs framing the lower-right composition
  body += circle(1710, 2035, 650, { stroke: '#EADDC8', sw: 2.4, opacity: 0.95 });
  body += circle(1710, 2035, 580, { stroke: '#EDE2D0', sw: 1.8, opacity: 0.9 });

  // top-right restrained metal routing (descends from above; stays x >= 1688, y <= 1370)
  body += route([[1892, -12], [1892, 300], [1964, 372], [1964, 720], [1912, 772], [1912, 1040]], C.blue, 0.42, 5.2);
  body += route([[1768, -12], [1768, 420], [1688, 500], [1688, 760], [1752, 824], [1752, 1160], [1714, 1198], [1714, 1370]], C.teal, 0.40, 5.2);
  body += route([[2022, -12], [2022, 180], [2056, 214], [2056, 450], [2006, 500], [2006, 852]], C.gold, 0.52, 5.0);
  [[1964, 372, C.blue], [1912, 1040, C.blue], [1688, 500, C.teal], [1752, 824, C.teal], [1714, 1370, C.teal], [2056, 214, C.gold], [2006, 852, C.gold]].forEach((v) => {
    body += via(v[0], v[1], v[2]);
  });

  // bottom restrained bus (stays y >= 2700, x >= 1085)
  body += route([[1085, 2700], [1460, 2700], [1530, 2770], [2110, 2770]], C.gold, 0.46, 5.2);
  body += route([[1135, 2788], [1378, 2788], [1444, 2854], [1816, 2854], [1876, 2794], [2110, 2794]], C.blue, 0.40, 5.2);
  body += route([[1225, 2888], [1390, 2888], [1430, 2848]], C.teal, 0.38, 4.8);
  [[1460, 2700, C.gold], [1530, 2770, C.gold], [1444, 2854, C.blue], [1876, 2794, C.blue], [1390, 2888, C.teal]].forEach((v) => {
    body += via(v[0], v[1], v[2]);
  });

  // ----- die builder (same illustration language as hero-two-dies) -----
  function drawDie(Q, d, opt) {
    const { topFill, leftFill, rightFill, edge, seal, coreFill, coreEdge, coreColors, padFill, padStroke, seed, core, clipTop, clipCore } = opt;
    const L = d.L, thick = d.thick;
    let g = '';
    const lf = [Q(0, L, 0), Q(L, L, 0), Q(L, L, -thick), Q(0, L, -thick)];
    const rf = [Q(L, 0, 0), Q(L, L, 0), Q(L, L, -thick), Q(L, 0, -thick)];
    g += poly(lf, { fill: leftFill, stroke: edge, sw: 2.0 });
    g += poly(rf, { fill: rightFill, stroke: edge, sw: 2.0 });
    g += poly([Q(0, L, 0), Q(L, L, 0), Q(L, L, -6), Q(0, L, -6)], { fill: shade(leftFill, 0.2), opacity: 0.82 });
    g += poly([Q(L, 0, 0), Q(L, L, 0), Q(L, L, -6), Q(L, 0, -6)], { fill: shade(rightFill, 0.13), opacity: 0.68 });
    // subtle specular strips on the slab faces
    g += poly([Q(0.18, L, -10), Q(L - 0.25, L, -10), Q(L - 0.25, L, -15), Q(0.18, L, -15)], { fill: '#FFFFFF', opacity: 0.12 });
    g += poly(lf, { fill: 'none', stroke: edge, sw: 2.0 });
    g += poly(rf, { fill: 'none', stroke: edge, sw: 2.0 });
    g += poly([Q(0, 0, 0), Q(L, 0, 0), Q(L, L, 0), Q(0, L, 0)], { fill: topFill, stroke: edge, sw: 2.1 });

    let top = '';
    // pad ring
    const padStep = L > 6 ? 0.46 : 0.40;
    for (let t = 0.62; t <= L - 0.58; t += padStep) {
      [[t, 0.19], [t, L - 0.19], [0.19, t], [L - 0.19, t]].forEach(([px, py]) => {
        top += pPad(Q, px, py, 0, 0.072, { fill: padFill, stroke: padStroke, sw: 0.75 });
      });
    }
    [[0.12, 0.12], [L - 0.12, 0.12], [L - 0.12, L - 0.12], [0.12, L - 0.12]].forEach(([px, py]) => {
      top += pPad(Q, px, py, 0, 0.10, { fill: shade(padFill, -0.18), stroke: padStroke, sw: 0.9 });
    });
    top += pQuad(Q, 0.36, 0.36, L - 0.36, L - 0.36, 0, { fill: 'none', stroke: seal, sw: 2.8 });
    top += pQuad(Q, 0.50, 0.50, L - 0.50, L - 0.50, 0, { fill: 'none', stroke: seal, sw: 1.2, opacity: 0.55 });
    // core enclosure
    top += poly([Q(core.x0, core.y0, 0), Q(core.x1, core.y0, 0), Q(core.x1, core.y1, 0), Q(core.x0, core.y1, 0)], { fill: coreFill, stroke: coreEdge, sw: 1.5, dash: [6, 5] });

    // core routing fabric
    let coreG = '';
    const nx = Math.floor((core.x1 - core.x0) / 0.23);
    const ny = Math.floor((core.y1 - core.y0) / 0.23);
    for (let iy = 0; iy <= ny; iy++) {
      const yy = core.y0 + 0.10 + iy * 0.23;
      const xa = core.x0 + 0.08 + ((iy + seed) % 3) * 0.11;
      const xb = core.x1 - 0.09 - ((iy + seed + 1) % 3) * 0.12;
      const col = coreColors[(iy + seed) % coreColors.length];
      coreG += pSeg(Q, xa, yy, xb, yy, 0, 0.026, { fill: col, stroke: shade(col, -0.25), sw: 0.55 });
    }
    for (let ix = 0; ix <= nx; ix++) {
      const xx = core.x0 + 0.12 + ix * 0.235;
      const ya = core.y0 + 0.08 + ((ix + seed + 1) % 3) * 0.10;
      const yb = core.y1 - 0.09 - ((ix + seed) % 3) * 0.11;
      const col = coreColors[(ix * 2 + seed + 1) % coreColors.length];
      coreG += pSeg(Q, xx, ya, xx, yb, 0, 0.022, { fill: col, stroke: shade(col, -0.25), sw: 0.55 });
    }
    for (let ix = 0; ix <= nx; ix++) {
      for (let iy = 0; iy <= ny; iy++) {
        if ((ix * 3 + iy * 5 + seed) % 7 === 0) {
          const px = core.x0 + 0.12 + ix * 0.235, py = core.y0 + 0.10 + iy * 0.23;
          if (px > core.x1 - 0.12 || py > core.y1 - 0.12) continue;
          const c = Q(px, py, 0);
          coreG += circle(c[0], c[1], 3.6, { fill: padFill, stroke: padStroke, sw: 0.9 });
        }
      }
    }
    top += '<g clip-path="url(#' + clipCore + ')">' + coreG + '</g>';

    g += '<g clip-path="url(#' + clipTop + ')">' + top + '</g>';
    return g;
  }

  function macroInto(Q, x0, y0, x1, y1, pal, dir) {
    let t = '';
    t += pQuad(Q, x0, y0, x1, y1, 0, { fill: pal[0], stroke: pal[1], sw: 1.6 });
    t += pQuad(Q, x0 + 0.045, y0 + 0.045, x1 - 0.045, y1 - 0.045, 0, { fill: 'none', stroke: shade(pal[0], -0.25), sw: 0.9, opacity: 0.8 });
    const step = dir === 'x' ? 0.125 : 0.115;
    if (dir === 'x') {
      for (let yy = y0 + step; yy < y1 - 0.04; yy += step) {
        t += line(...Q(x0 + 0.08, yy, 0), ...Q(x1 - 0.08, yy, 0), { stroke: shade(pal[0], -0.36), sw: 1.1, opacity: 0.65, cap: 'butt' });
      }
    } else {
      for (let xx = x0 + step; xx < x1 - 0.04; xx += step) {
        t += line(...Q(xx, y0 + 0.08, 0), ...Q(xx, y1 - 0.08, 0), { stroke: shade(pal[0], -0.36), sw: 1.1, opacity: 0.65, cap: 'butt' });
      }
    }
    // little terminal marks inside the macro corners
    const c1 = Q(x0 + 0.09, y0 + 0.09, 0), c2 = Q(x1 - 0.09, y1 - 0.09, 0);
    t += circle(c1[0], c1[1], 2.6, { fill: pal[1], opacity: 0.8 });
    t += circle(c2[0], c2[1], 2.6, { fill: pal[1], opacity: 0.8 });
    return t;
  }

  function macroOverlay(Q, clipId, blocks) {
    let t = '';
    blocks.forEach(([x0, y0, x1, y1, pal, dir]) => { t += macroInto(Q, x0, y0, x1, y1, pal, dir); });
    return '<g clip-path="url(#' + clipId + ')">' + t + '</g>';
  }

  // ----- shadows -----
  body += '<ellipse cx="1650" cy="1838" rx="408" ry="58" fill="#D8CBB5" opacity="0.34"/>';
  body += '<ellipse cx="1295" cy="2465" rx="272" ry="40" fill="#D8CBB5" opacity="0.30"/>';

  // ----- GPU -----
  const gpuPal = [
    ['#C7D9E2', '#405D75'], ['#CFE2DF', '#0F6662'], ['#EBDDC8', '#87602A'], ['#D9E3EA', '#405D75'],
    ['#E7DED2', '#7A5F46'], ['#D3E5E2', '#0F6662'], ['#EAE0D4', '#7A5F46'], ['#C9DBE3', '#405D75'],
  ];
  const colY = [[0.82, 2.08], [2.30, 3.56], [3.78, 5.04], [5.26, 6.58]];
  const topX = [[2.06, 3.06], [3.25, 4.25], [4.44, 5.34]];
  const gpuBlocks = [];
  for (let i = 0; i < 4; i++) {
    gpuBlocks.push([0.72, colY[i][0], 1.72, colY[i][1], gpuPal[(i + 0) % 8], 'y']);
    gpuBlocks.push([5.68, colY[i][0], 6.68, colY[i][1], gpuPal[(i + 3) % 8], 'y']);
  }
  for (let i = 0; i < 3; i++) {
    gpuBlocks.push([topX[i][0], 0.82, topX[i][1], 1.72, gpuPal[(i + 1) % 8], 'x']);
    gpuBlocks.push([topX[i][0], 5.68, topX[i][1], 6.58, gpuPal[(i + 5) % 8], 'x']);
  }
  body += drawDie(Qg, gpu, {
    topFill: '#E0EBE8', leftFill: '#2B7B76', rightFill: '#1E6561', edge: '#124B47', seal: '#2F7F7A',
    coreFill: '#F8F3E9', coreEdge: '#A99D89', coreColors: [C.blue, C.teal, C.gold, '#8B6E54'],
    padFill: C.gold, padStroke: C.goldDark, seed: 2, core: gpuCore, clipTop: 'clipGpuTop', clipCore: 'clipGpuCore',
  });
  body += macroOverlay(Qg, 'clipGpuTop', gpuBlocks);
  body += poly(gpuTop, { fill: 'none', stroke: '#124B47', sw: 2.1 });
  body += line(gpuTop[0][0], gpuTop[0][1], gpuTop[3][0], gpuTop[3][1], { stroke: '#FFFFFF', sw: 2.0, opacity: 0.5, cap: 'butt' });

  // ----- CPU -----
  const cpuPal = [
    ['#F0DCD4', '#B74B33'], ['#D9E3EA', '#405D75'], ['#D3E5E2', '#0F6662'], ['#EBDDC8', '#87602A'],
    ['#E6DCD0', '#7A5F46'], ['#F0DCD4', '#B74B33'],
  ];
  const cpuSideY = [[0.80, 1.66], [1.80, 2.66], [2.80, 3.66]];
  const cpuBlocks = [];
  for (let i = 0; i < 3; i++) {
    cpuBlocks.push([0.66, cpuSideY[i][0], 1.36, cpuSideY[i][1], cpuPal[(i + 1) % 6], 'y']);
    cpuBlocks.push([3.53, cpuSideY[i][0], 4.23, cpuSideY[i][1], cpuPal[(i + 2) % 6], 'y']);
  }
  cpuBlocks.push([1.56, 0.80, 2.48, 1.32, cpuPal[4], 'x']);
  cpuBlocks.push([2.62, 0.80, 3.33, 1.32, cpuPal[0], 'x']);
  cpuBlocks.push([1.56, 3.57, 2.38, 4.09, cpuPal[0], 'x']);
  cpuBlocks.push([2.52, 3.57, 3.33, 4.09, cpuPal[3], 'x']);
  body += drawDie(Qc, cpu, {
    topFill: '#F3E5DE', leftFill: '#B74B33', rightFill: '#9B3C29', edge: '#7B3020', seal: '#B4573F',
    coreFill: '#F8F2E8', coreEdge: '#A99D89', coreColors: [C.blue, C.gold, C.teal, C.rust],
    padFill: C.gold, padStroke: C.goldDark, seed: 1, core: cpuCore, clipTop: 'clipCpuTop', clipCore: 'clipCpuCore',
  });
  body += macroOverlay(Qc, 'clipCpuTop', cpuBlocks);
  body += poly(cpuTop, { fill: 'none', stroke: '#7B3020', sw: 2.1 });
  body += line(cpuTop[0][0], cpuTop[0][1], cpuTop[3][0], cpuTop[3][1], { stroke: '#FFFFFF', sw: 2.0, opacity: 0.5, cap: 'butt' });

  return wrapSvg(W, H, defs, body);
}
