import {
  C, F, text, rich, rect, line, circle, poly, path, mix, tint, shade, arrow, arrowHead, dot, wrapSvg, esc,
} from './lib.mjs';

export function buildHeroTwoDies() {
  const W = 1800, H = 1125;

  // ---------- die geometry ----------
  const gpu = { L: 7.40, s: 48, x0: 1280, y0: 430, thick: 36 };
  const cpu = { L: 4.89, s: 48, x0: 800, y0: 728, thick: 26 };
  const iso = (s) => (x, y, z) => [s.x0 + (x - y) * s.s * 0.8660254, s.y0 + (x + y) * s.s * 0.5 - z];
  const Qg = iso(gpu), Qc = iso(cpu);

  const gpuTop = [Qg(0, 0, 0), Qg(gpu.L, 0, 0), Qg(gpu.L, gpu.L, 0), Qg(0, gpu.L, 0)];
  const gpuCore = { x0: 1.96, x1: 5.44, y0: 1.98, y1: 5.42 };
  const cpuCore = { x0: 1.56, x1: 3.33, y0: 1.60, y1: 3.29 };
  const QcCore = [Qc(cpuCore.x0, cpuCore.y0, 0), Qc(cpuCore.x1, cpuCore.y0, 0), Qc(cpuCore.x1, cpuCore.y1, 0), Qc(cpuCore.x0, cpuCore.y1, 0)];
  const QgCore = [Qg(gpuCore.x0, gpuCore.y0, 0), Qg(gpuCore.x1, gpuCore.y0, 0), Qg(gpuCore.x1, gpuCore.y1, 0), Qg(gpuCore.x0, gpuCore.y1, 0)];
  const ps = (arr) => arr.map((q) => q[0].toFixed(2) + ',' + q[1].toFixed(2)).join(' ');

  let defs = [
    '<clipPath id="clipGpuTop"><polygon points="' + ps(gpuTop) + '"/></clipPath>',
    '<clipPath id="clipCpuTop"><polygon points="' + ps([Qc(0, 0, 0), Qc(cpu.L, 0, 0), Qc(cpu.L, cpu.L, 0), Qc(0, cpu.L, 0)]) + '"/></clipPath>',
    '<clipPath id="clipGpuCore"><polygon points="' + ps(QgCore) + '"/></clipPath>',
    '<clipPath id="clipCpuCore"><polygon points="' + ps(QcCore) + '"/></clipPath>',
    '<radialGradient id="warmGlow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#F3E7D3" stop-opacity="0.85"/><stop offset="1" stop-color="#F3E7D3" stop-opacity="0"/></radialGradient>',
  ].join('\n');

  let body = '';
  body += rect(0, 0, W, H, { fill: C.paper });
  // faint editorial background geometry
  body += circle(1380, 640, 432, { fill: 'url(#warmGlow)', opacity: 0.8 });
  body += circle(1380, 640, 432, { stroke: '#EFE4D2', sw: 1.5 });
  body += circle(1380, 640, 474, { stroke: '#F1E8D9', sw: 1.2, opacity: 0.9 });
  body += line(84, 1040, 1744, 1040, { stroke: C.rule, sw: 1.2, cap: 'butt' });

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

  // ---------- die builder ----------
  function drawDie(Q, L, thick, opt) {
    const { topFill, leftFill, rightFill, edge, seal, macroPalette, coreFill, coreEdge, coreColors, padFill, padStroke, seed, core } = opt;
    let g = '';
    // slab sides
    const lf = [Q(0, L, 0), Q(L, L, 0), Q(L, L, -thick), Q(0, L, -thick)];
    const rf = [Q(L, 0, 0), Q(L, L, 0), Q(L, L, -thick), Q(L, 0, -thick)];
    g += poly(lf, { fill: leftFill, stroke: edge, sw: 1.5 });
    g += poly(rf, { fill: rightFill, stroke: edge, sw: 1.5 });
    // thin edge highlight strips
    g += poly([Q(0, L, 0), Q(L, L, 0), Q(L, L, -5), Q(0, L, -5)], { fill: shade(leftFill, 0.18), opacity: 0.8 });
    g += poly([Q(L, 0, 0), Q(L, L, 0), Q(L, L, -5), Q(L, 0, -5)], { fill: shade(rightFill, 0.12), opacity: 0.65 });
    g += poly(lf, { fill: 'none', stroke: edge, sw: 1.5 });
    g += poly(rf, { fill: 'none', stroke: edge, sw: 1.5 });
    // top face
    g += poly([Q(0, 0, 0), Q(L, 0, 0), Q(L, L, 0), Q(0, L, 0)], { fill: topFill, stroke: edge, sw: 1.6 });

    let top = '';
    // pad ring
    const padStep = L > 6 ? 0.46 : 0.40;
    for (let t = 0.62; t <= L - 0.58; t += padStep) {
      [[t, 0.19], [t, L - 0.19], [0.19, t], [L - 0.19, t]].forEach(([px, py]) => {
        top += pPad(Q, px, py, 0, 0.072, { fill: padFill, stroke: padStroke, sw: 0.65 });
      });
    }
    // corner markers
    [[0.12, 0.12], [L - 0.12, 0.12], [L - 0.12, L - 0.12], [0.12, L - 0.12]].forEach(([px, py]) => {
      top += pPad(Q, px, py, 0, 0.10, { fill: shade(padFill, -0.18), stroke: padStroke, sw: 0.8 });
    });
    // seal ring
    top += pQuad(Q, 0.36, 0.36, L - 0.36, L - 0.36, 0, { fill: 'none', stroke: seal, sw: 2.4 });
    top += pQuad(Q, 0.50, 0.50, L - 0.50, L - 0.50, 0, { fill: 'none', stroke: seal, sw: 1.0, opacity: 0.55 });

    // macro blocks
    const drawMacro = (x0, y0, x1, y1, pal, dir) => {
      top += pQuad(Q, x0, y0, x1, y1, 0, { fill: pal[0], stroke: pal[1], sw: 1.25 });
      // inner bevel line
      top += pQuad(Q, x0 + 0.045, y0 + 0.045, x1 - 0.045, y1 - 0.045, 0, { fill: 'none', stroke: shade(pal[0], -0.25), sw: 0.7, opacity: 0.8 });
      const step = dir === 'x' ? 0.125 : 0.115;
      if (dir === 'x') {
        for (let yy = y0 + step; yy < y1 - 0.04; yy += step) {
          top += line(...Q(x0 + 0.08, yy, 0), ...Q(x1 - 0.08, yy, 0), { stroke: shade(pal[0], -0.36), sw: 0.85, opacity: 0.65, cap: 'butt' });
        }
      } else {
        for (let xx = x0 + step; xx < x1 - 0.04; xx += step) {
          top += line(...Q(xx, y0 + 0.08, 0), ...Q(xx, y1 - 0.08, 0), { stroke: shade(pal[0], -0.36), sw: 0.85, opacity: 0.65, cap: 'butt' });
        }
      }
      // corner ticks
      const c = Q(x0, y0, 0), c2 = Q(x1, y1, 0);
      top += circle(c[0], c[1], 2.0, { fill: pal[1], opacity: 0.8 });
      top += circle(c2[0], c2[1], 2.0, { fill: pal[1], opacity: 0.8 });
    };

    // core routing fabric
    top += poly([Q(core.x0, core.y0, 0), Q(core.x1, core.y0, 0), Q(core.x1, core.y1, 0), Q(core.x0, core.y1, 0)], { fill: coreFill, stroke: coreEdge, sw: 1.2, dash: [5, 4] });

    let coreG = '';
    const nx = Math.floor((core.x1 - core.x0) / 0.23);
    const ny = Math.floor((core.y1 - core.y0) / 0.23);
    for (let iy = 0; iy <= ny; iy++) {
      const yy = core.y0 + 0.10 + iy * 0.23;
      const xa = core.x0 + 0.08 + ((iy + seed) % 3) * 0.11;
      const xb = core.x1 - 0.09 - ((iy + seed + 1) % 3) * 0.12;
      const col = coreColors[(iy + seed) % coreColors.length];
      coreG += pSeg(Q, xa, yy, xb, yy, 0, 0.026, { fill: col, stroke: shade(col, -0.25), sw: 0.45 });
    }
    for (let ix = 0; ix <= nx; ix++) {
      const xx = core.x0 + 0.12 + ix * 0.235;
      const ya = core.y0 + 0.08 + ((ix + seed + 1) % 3) * 0.10;
      const yb = core.y1 - 0.09 - ((ix + seed) % 3) * 0.11;
      const col = coreColors[(ix * 2 + seed + 1) % coreColors.length];
      coreG += pSeg(Q, xx, ya, xx, yb, 0, 0.022, { fill: col, stroke: shade(col, -0.25), sw: 0.45 });
    }
    // via dots at deterministic crossings
    for (let ix = 0; ix <= nx; ix++) {
      for (let iy = 0; iy <= ny; iy++) {
        if ((ix * 3 + iy * 5 + seed) % 7 === 0) {
          const px = core.x0 + 0.12 + ix * 0.235, py = core.y0 + 0.10 + iy * 0.23;
          if (px > core.x1 - 0.12 || py > core.y1 - 0.12) continue;
          const c = Q(px, py, 0);
          coreG += circle(c[0], c[1], 2.7, { fill: padFill, stroke: padStroke, sw: 0.7 });
        }
      }
    }
    top += '<g clip-path="url(#' + (L > 6 ? 'clipGpuCore' : 'clipCpuCore') + ')">' + coreG + '</g>';

    g += '<g clip-path="url(#' + (L > 6 ? 'clipGpuTop' : 'clipCpuTop') + ')">' + top + '</g>';
    g += poly([Q(0, 0, 0), Q(L, 0, 0), Q(L, L, 0), Q(0, L, 0)], { fill: 'none', stroke: edge, sw: 1.6 });
    g += line(Q(0, 0, 0)[0], Q(0, 0, 0)[1], Q(0, L, 0)[0], Q(0, L, 0)[1], { stroke: '#FFFFFF', sw: 1.5, opacity: 0.5, cap: 'butt' });
    return g;
  }

  // glow/shadows under dies
  body += '<ellipse cx="1322" cy="656" rx="332" ry="46" fill="#DCD0BC" opacity="0.36"/>';
  body += '<ellipse cx="818" cy="858" rx="220" ry="34" fill="#DCD0BC" opacity="0.32"/>';

  // GPU macro frame
  const gpuPal = [
    ['#C7D9E2', '#405D75'], ['#CFE2DF', '#0F6662'], ['#EBDDC8', '#87602A'], ['#D9E3EA', '#405D75'],
    ['#E7DED2', '#7A5F46'], ['#D3E5E2', '#0F6662'], ['#EAE0D4', '#7A5F46'], ['#C9DBE3', '#405D75'],
  ];
  let G = '';
  // left column 4 blocks, right column 4 blocks, top/bottom rows 3 blocks each
  const colY = [[0.82, 2.08], [2.30, 3.56], [3.78, 5.04], [5.26, 6.58]];
  for (let i = 0; i < 4; i++) {
    G += '<g>' + '' + '</g>';
    // use drawDie's macro style via local function (defined below in generic form)
  }
  // Instead of reaching into drawDie, build GPU with precomputed macros via helper below.
  function macroInto(Q, x0, y0, x1, y1, pal, dir) {
    let t = '';
    t += pQuad(Q, x0, y0, x1, y1, 0, { fill: pal[0], stroke: pal[1], sw: 1.25 });
    t += pQuad(Q, x0 + 0.045, y0 + 0.045, x1 - 0.045, y1 - 0.045, 0, { fill: 'none', stroke: shade(pal[0], -0.25), sw: 0.7, opacity: 0.8 });
    const step = dir === 'x' ? 0.125 : 0.115;
    if (dir === 'x') {
      for (let yy = y0 + step; yy < y1 - 0.04; yy += step) {
        t += line(...Q(x0 + 0.08, yy, 0), ...Q(x1 - 0.08, yy, 0), { stroke: shade(pal[0], -0.36), sw: 0.85, opacity: 0.65, cap: 'butt' });
      }
    } else {
      for (let xx = x0 + step; xx < x1 - 0.04; xx += step) {
        t += line(...Q(xx, y0 + 0.08, 0), ...Q(xx, y1 - 0.08, 0), { stroke: shade(pal[0], -0.36), sw: 0.85, opacity: 0.65, cap: 'butt' });
      }
    }
    return t;
  }

  // We need macro blocks inside the clipped top group; simplest: wrap them as an extra overlay group after drawDie.
  function macroOverlay(Q, clipId, blocks) {
    let t = '';
    blocks.forEach(([x0, y0, x1, y1, pal, dir]) => { t += macroInto(Q, x0, y0, x1, y1, pal, dir); });
    return '<g clip-path="url(#' + clipId + ')">' + t + '</g>';
  }

  // Draw GPU base (pads, ring, core) then macro overlay, then re-stroke die outline.
  const gpuBlocks = [];
  for (let i = 0; i < 4; i++) {
    gpuBlocks.push([0.72, colY[i][0], 1.72, colY[i][1], gpuPal[(i + 0) % 8], 'y']);
    gpuBlocks.push([5.68, colY[i][0], 6.68, colY[i][1], gpuPal[(i + 3) % 8], 'y']);
  }
  const topX = [[2.06, 3.06], [3.25, 4.25], [4.44, 5.34]];
  for (let i = 0; i < 3; i++) {
    gpuBlocks.push([topX[i][0], 0.82, topX[i][1], 1.72, gpuPal[(i + 1) % 8], 'x']);
    gpuBlocks.push([topX[i][0], 5.68, topX[i][1], 6.58, gpuPal[(i + 5) % 8], 'x']);
  }
  // GPU die without blocks, then overlay blocks, then outline. To keep ordering right, drawDie has no blocks; overlay is clipped to top and sits inside ring.
  body += drawDie(Qg, gpu.L, gpu.thick, {
    topFill: '#E0EBE8', leftFill: '#2B7B76', rightFill: '#1E6561', edge: '#124B47', seal: '#2F7F7A',
    macroPalette: gpuPal, coreFill: '#F8F3E9', coreEdge: '#A99D89', coreColors: [C.blue, C.teal, C.gold, '#8B6E54'], padFill: C.gold, padStroke: C.goldDark, seed: 2, core: gpuCore,
  });
  body += macroOverlay(Qg, 'clipGpuTop', gpuBlocks);
  body += poly([Qg(0, 0, 0), Qg(gpu.L, 0, 0), Qg(gpu.L, gpu.L, 0), Qg(0, gpu.L, 0)], { fill: 'none', stroke: '#124B47', sw: 1.6 });

  // CPU palette + blocks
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

  body += drawDie(Qc, cpu.L, cpu.thick, {
    topFill: '#F3E5DE', leftFill: '#B74B33', rightFill: '#9B3C29', edge: '#7B3020', seal: '#B4573F',
    macroPalette: cpuPal, coreFill: '#F8F2E8', coreEdge: '#A99D89', coreColors: [C.blue, C.gold, C.teal, C.rust], padFill: C.gold, padStroke: C.goldDark, seed: 1, core: cpuCore,
  });
  body += macroOverlay(Qc, 'clipCpuTop', cpuBlocks);
  body += poly([Qc(0, 0, 0), Qc(cpu.L, 0, 0), Qc(cpu.L, cpu.L, 0), Qc(0, cpu.L, 0)], { fill: 'none', stroke: '#7B3020', sw: 1.6 });

  // small die callouts
  body += line(1578, 616, 1612, 600, { stroke: '#2F7F7A', sw: 1.6 });
  body += dot(1578, 616, 4, C.teal, C.paper);
  body += text(1620, 598, 'GPU', { size: 26, weight: 700, fill: C.teal, family: F.en });
  body += text(1620, 624, '7.40 mm 见方', { size: 19.5, fill: C.ink2 });
  body += line(1026, 914, 1002, 894, { stroke: C.rust, sw: 1.6 });
  body += dot(1002, 894, 4, C.rust, C.paper);
  body += rich(1036, 916, [
    { t: 'CPU', family: F.en, size: 26, weight: 700, fill: C.rust },
    { t: ' · 约 4.89 mm 见方', family: F.zh, size: 21, weight: 400, fill: C.ink2 },
  ], { size: 23 });

  // ---------- typography ----------
  body += text(84, 86, 'TWO DIES · ONE ANSWER · SKY130HD 100 MHz SoC', { size: 21, weight: 700, fill: C.rust, spacing: 2.2, family: F.en });
  body += text(80, 212, '两颗芯片，', { size: 100, weight: 700, fill: C.ink });
  body += text(80, 320, '一种答案', { size: 100, weight: 700, fill: C.ink });
  // rust full stop after the title
  body += circle(507, 311, 9, { fill: C.rust });
  body += text(84, 380, '同一套 SKY130HD 工艺，同一批 1000 道算子题。', { size: 26, fill: C.ink2 });
  body += text(84, 412, 'VexRiscv CPU 与 Vortex GPU 用不同的节奏，走到同一组答案。', { size: 26, fill: C.ink2 });

  // stat rows
  body += line(88, 452, 562, 452, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  body += rect(88, 476, 8, 56, { fill: C.rust, rx: 3 });
  body += text(114, 506, 'VexRiscv CPU', { size: 36, weight: 700, fill: C.ink });
  body += text(386, 504, 'RV32IM', { size: 21, weight: 700, fill: C.rust, family: F.mono });
  body += text(114, 538, '23.92 mm² 裸片 · 约 4.89 mm 见方', { size: 22.5, fill: C.ink2 });
  body += rect(88, 580, 8, 56, { fill: C.teal, rx: 3 });
  body += text(114, 610, 'Vortex GPU', { size: 36, weight: 700, fill: C.ink });
  body += text(366, 608, '1c · 2w · 4t', { size: 21, weight: 700, fill: C.teal, family: F.mono });
  body += text(114, 642, '54.76 mm² 裸片 · 7.40 mm 见方', { size: 22.5, fill: C.ink2 });
  body += text(114, 690, '同一套工艺 · 100 MHz 时钟 · 1000 道题逐位一致', { size: 21, fill: C.muted });

  // bottom-left area ratio block
  body += line(88, 786, 562, 786, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  body += text(88, 820, 'RELATIVE DIE AREA · 裸片面积比', { size: 19, weight: 700, fill: C.rust, spacing: 1.6 });
  body += text(86, 902, '2.29 : 1', { size: 74, weight: 700, fill: C.ink, family: F.en });
  body += text(424, 898, 'GPU : CPU', { size: 22, weight: 600, fill: C.muted, family: F.mono });
  body += text(90, 940, '54.76 mm² : 23.92 mm²，两枚裸片按真实面积等比绘制。', { size: 21, fill: C.ink2 });

  // footer
  body += text(56, 1068, '两枚裸片按 23.92 mm² : 54.76 mm² 的真实面积等比绘制（边长约 4.89 mm 与 7.40 mm）；芯片内部纹理为装饰性示意，不代表真实版图。', { size: 20.5, fill: C.ink2 });
  body += text(56, 1093, '数据：report/data/exp18_gpu_sw_opt.json（dual_platform_scorecard）与 exp19_format_and_migration.json；设计：VexRiscv CPU + Vortex GPU，SKY130HD，100 MHz。', { size: 19.5, fill: C.muted });
  body += text(1744, 1068, 'HERO PLATE · GALLERY', { size: 18, weight: 700, fill: C.faint, anchor: 'end', family: F.mono, spacing: 1.2 });

  return wrapSvg(W, H, defs, body);
}
