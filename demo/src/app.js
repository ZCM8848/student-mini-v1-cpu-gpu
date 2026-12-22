/* ==========================================================================
   两颗芯片，一种答案 — 团队答辩演示引擎
   No dependencies. Runs from file://. Presentation, overview, notes, timer, print.
   ========================================================================== */
(function () {
  'use strict';
  const params = new URLSearchParams(location.search);
  const STILL = params.has('still');
  if (STILL) document.documentElement.classList.add('still');

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  const stage = $('#stage');
  const deck = $('#deck');
  const slideEls = $$('.slide', deck);
  const mainSlides = slideEls.filter((s) => s.dataset.appendix !== '1');
  const appSlides = slideEls.filter((s) => s.dataset.appendix === '1');

  let current = -1;
  let uiIdleTimer = null;

  /* -------------------------------------------------------------------------
     Fit the fixed 1600×900 stage into any viewport
     ------------------------------------------------------------------------- */
  function fitStage() {
    const de = document.documentElement;
    const vv = window.visualViewport;
    const vw = (vv && vv.width) || de.clientWidth || window.innerWidth;
    const vh = (vv && vv.height) || de.clientHeight || window.innerHeight;
    const fs = !!document.fullscreenElement || de.classList.contains('fs-mode');
    const scale = Math.min(vw / 1600, vh / 900) * (fs ? 1.002 : 1);
    stage.style.transform = 'scale(' + scale + ')';
  }
  window.addEventListener('resize', fitStage);
  document.addEventListener('resize', fitStage);
  document.addEventListener('fullscreenchange', fitStage);
  if (window.visualViewport) window.visualViewport.addEventListener('resize', fitStage);
  if (window.ResizeObserver) new ResizeObserver(fitStage).observe(document.documentElement);
  fitStage();

  /* -------------------------------------------------------------------------
     Inject running head / foot + derive labels
     ------------------------------------------------------------------------- */
  function labelFor(idx) {
    const s = slideEls[idx];
    if (s.dataset.appendix === '1') {
      return 'A' + (appSlides.indexOf(s) + 1) + ' / A' + appSlides.length;
    }
    return String(mainSlides.indexOf(s) + 1).padStart(2, '0') + ' / ' + String(mainSlides.length).padStart(2, '0');
  }
  function shortLabel(idx) {
    const s = slideEls[idx];
    if (s.dataset.appendix === '1') return 'A' + (appSlides.indexOf(s) + 1);
    return String(mainSlides.indexOf(s) + 1).padStart(2, '0');
  }
  function isAppendix(idx) { return slideEls[idx].dataset.appendix === '1'; }

  slideEls.forEach((s, idx) => {
    const appendix = s.dataset.appendix === '1';
    if (s.classList.contains('bare')) return;
    const chapter = s.dataset.chapter || '';
    const label = labelFor(idx);
    const head = document.createElement('header');
    head.className = 'runhead';
    head.innerHTML = '<span class="rh-left">两颗芯片，一种答案</span><span class="rh-right">' + chapter + '</span>';
    const foot = document.createElement('footer');
    foot.className = 'runfoot';
    const parts = label.split(' / ');
    foot.innerHTML = '<span class="rf-left">' + (appendix ? 'Q&amp;A BACKUP · 证据可追溯 · 不计入 5 min 主陈述' : '团队答辩 · 5 min 陈述 + 5 min 问答 · SKY130HD 100 MHz') + '</span>' +
      '<span class="rf-right"><span class="pgnum">' + parts[0] + '</span><span class="pgtotal">/ ' + parts[1] + '</span></span>';
    s.appendChild(head);
    s.appendChild(foot);
  });

  /* -------------------------------------------------------------------------
     Isometric hero dies + animated circuit traces (inline SVG)
     ------------------------------------------------------------------------- */
  function dieInternals(type, s) {
    const gpu = type === 'gpu';
    const main = gpu ? '#0f6662' : '#b74b33';
    const mainD = gpu ? '#0b4a47' : '#8f3524';
    const secondary = gpu ? '#b74b33' : '#0f6662';
    const base = gpu ? '#e4efe9' : '#f8eae4';
    const inner = gpu ? '#f7f8f3' : '#fdf8f3';
    const palettes = gpu
      ? [['#f3e7d1', '#bd8b45'], ['#dce7ef', '#6f8ca3'], ['#dcebe6', '#0f6662'], ['#f1e4d2', '#bd8b45']]
      : [['#f3e7d1', '#bd8b45'], ['#e1ece3', '#3c7a58'], ['#dde5eb', '#405d75'], ['#f8e6df', '#b74b33']];
    const half = s / 2;
    let out = '';
    // outer die top
    out += '<rect x="' + (-half) + '" y="' + (-half) + '" width="' + s + '" height="' + s + '" rx="' + (s * 0.032) + '" fill="' + base + '" stroke="' + main + '" stroke-width="' + Math.max(3, s * 0.018) + '"/>';
    out += '<rect x="' + (-half * 0.915) + '" y="' + (-half * 0.915) + '" width="' + (s * 0.915) + '" height="' + (s * 0.915) + '" rx="' + (s * 0.022) + '" fill="' + inner + '" stroke="' + (gpu ? '#9fc0ba' : '#d9a898') + '" stroke-width="' + Math.max(1.2, s * 0.006) + '"/>';
    out += '<rect x="' + (-half * 0.86) + '" y="' + (-half * 0.86) + '" width="' + (s * 0.86) + '" height="' + (s * 0.86) + '" rx="' + (s * 0.014) + '" fill="none" stroke="#c9a76d" stroke-width="' + Math.max(1, s * 0.005) + '" stroke-dasharray="' + (s * 0.022) + ' ' + (s * 0.015) + '" opacity=".85"/>';
    // pin dots along four edges
    const pinR = Math.max(1.5, s * 0.0095);
    const pinPos = [];
    for (let i = -6; i <= 6; i++) pinPos.push(i * 0.058 * s);
    pinPos.forEach((p) => {
      [[p, -half * 0.958], [p, half * 0.958], [-half * 0.958, p], [half * 0.958, p]].forEach((pt) => {
        out += '<circle cx="' + pt[0].toFixed(1) + '" cy="' + pt[1].toFixed(1) + '" r="' + pinR.toFixed(1) + '" fill="#bd8b45" opacity=".9"/>';
      });
    });
    // macro tiles: left/right columns + top/bottom rows
    const tiles = [];
    const sideYs = [-0.435, -0.265, -0.095, 0.075, 0.255];
    sideYs.forEach((y, i) => {
      tiles.push({ x: -0.435, y: y, w: 0.135, h: 0.145 });
      tiles.push({ x: 0.300, y: y, w: 0.135, h: 0.145, c: i + 1 });
    });
    // top & bottom remaining band between core & seal ring
    [-0.435, 0.300].forEach((y, row) => {
      [0.0, 0.0].forEach(() => {});
      [-0.25, -0.07, 0.11].forEach((x, i) => {
        // avoid overlapping top of side columns; core spans -0.27..0.27
        if ((row === 0 && x > -0.28) || row === 1) tiles.push({ x: x, y: y, w: 0.14, h: 0.145, c: i + row + 2 });
      });
    });
    // remove bottom overlap duplicates? bottom row occupies x -0.25..0.25, no overlap with side columns at x<=-0.30 or >=0.30
    tiles.forEach((t, i) => {
      const col = palettes[(i + (gpu ? 0 : 1)) % palettes.length];
      const tx = t.x * s, ty = t.y * s, tw = t.w * s, th = t.h * s;
      const sh = Math.max(2, s * 0.013);
      out += '<rect x="' + (tx + sh).toFixed(1) + '" y="' + (ty + sh).toFixed(1) + '" width="' + tw.toFixed(1) + '" height="' + th.toFixed(1) + '" rx="' + (s * 0.012) + '" fill="#3d321f" opacity=".11"/>';
      out += '<rect x="' + tx.toFixed(1) + '" y="' + ty.toFixed(1) + '" width="' + tw.toFixed(1) + '" height="' + th.toFixed(1) + '" rx="' + (s * 0.012) + '" fill="' + col[0] + '" stroke="' + col[1] + '" stroke-width="' + Math.max(1.1, s * 0.0055) + '"/>';
      out += '<line x1="' + (tx + tw * 0.18).toFixed(1) + '" y1="' + (ty + th * 0.2).toFixed(1) + '" x2="' + (tx + tw * 0.82).toFixed(1) + '" y2="' + (ty + th * 0.2).toFixed(1) + '" stroke="#ffffff" stroke-width="' + Math.max(1, s * 0.004) + '" opacity=".65"/>';
      out += '<line x1="' + (tx + tw * 0.18).toFixed(1) + '" y1="' + (ty + th * 0.38).toFixed(1) + '" x2="' + (tx + tw * 0.55).toFixed(1) + '" y2="' + (ty + th * 0.38).toFixed(1) + '" stroke="' + col[1] + '" stroke-width="' + Math.max(0.8, s * 0.0035) + '" opacity=".45"/>';
    });
    // central core grid
    const core0 = -0.27 * s, coreS = 0.54 * s;
    out += '<rect x="' + core0.toFixed(1) + '" y="' + core0.toFixed(1) + '" width="' + coreS.toFixed(1) + '" height="' + coreS.toFixed(1) + '" rx="' + (s * 0.012) + '" fill="#fbf8f0" stroke="' + main + '" stroke-width="' + Math.max(1.8, s * 0.009) + '"/>';
    // create pattern / array of cells in local coordinates
    const n = gpu ? 9 : 7;
    const cell = coreS * 0.88 / n;
    const start = core0 + (coreS - cell * n) / 2;
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < n; j++) {
        const mod = (i + j) % 3;
        const fill = mod === 0 ? main : (mod === 1 ? secondary : '#f3e7d1');
        const op = mod === 2 ? '.95' : '.78';
        out += '<rect x="' + (start + i * cell + cell * 0.13).toFixed(1) + '" y="' + (start + j * cell + cell * 0.13).toFixed(1) + '" width="' + (cell * 0.74).toFixed(1) + '" height="' + (cell * 0.74).toFixed(1) + '" rx="' + Math.max(0.6, cell * 0.12).toFixed(1) + '" fill="' + fill + '" opacity="' + op + '"/>';
      }
    }
    // tiny corner markers
    out += '<circle cx="' + (-half * 0.79) + '" cy="' + (-half * 0.79) + '" r="' + Math.max(2, s * 0.014) + '" fill="' + main + '" opacity=".65"/>';
    out += '<circle cx="' + (half * 0.79) + '" cy="' + (half * 0.79) + '" r="' + Math.max(2, s * 0.014) + '" fill="' + main + '" opacity=".65"/>';
    return out;
  }

  function dieSVG(prefix, type, cx, cy, s, t, delay) {
    const gpu = type === 'gpu';
    const main = gpu ? '#0f6662' : '#b74b33';
    const mainD = gpu ? '#0a4542' : '#7f2f20';
    const front = gpu ? '#0c5652' : '#9a3e2a';
    const w = 0.866 * s / 2;
    const h = s / 4;
    const internals = dieInternals(type, s);
    return (
      '<g transform="translate(' + cx + ' ' + cy + ')">' +
        '<ellipse cx="12" cy="' + (h * 1.25 + t) + '" rx="' + (w * 1.2) + '" ry="' + (h * 0.62) + '" fill="' + main + '" opacity=".14" filter="url(#blur-' + prefix + ')"/>' +
        '<g class="die-float ' + type + '" style="animation-delay:' + delay + 's">' +
          '<polygon points="' + (-w) + ',0 0,' + h + ' 0,' + (h + t) + ' ' + (-w) + ',' + t + '" fill="' + front + '" stroke="' + mainD + '" stroke-width="1.6" stroke-linejoin="round"/>' +
          '<polygon points="' + w + ',0 0,' + h + ' 0,' + (h + t) + ' ' + w + ',' + t + '" fill="' + mainD + '" stroke="' + mainD + '" stroke-width="1.6" stroke-linejoin="round"/>' +
          '<line x1="' + (-w) + '" y1="' + t + '" x2="0" y2="' + (h + t) + '" stroke="#ffffff" stroke-width="1.2" opacity=".22"/>' +
          '<line x1="' + w + '" y1="' + t + '" x2="0" y2="' + (h + t) + '" stroke="#ffffff" stroke-width="1.2" opacity=".16"/>' +
          '<g transform="matrix(0.866,0.5,-0.866,0.5,0,0)">' + internals + '</g>' +
          // crisp edge highlight along top-front edges
          '<polyline points="' + (-w) + ',0 0,' + h + ' ' + w + ',0" fill="none" stroke="#fffaf0" stroke-width="1.5" opacity=".55"/>' +
        '</g>' +
      '</g>'
    );
  }

  function traceEl(d, color, dd, vias, pulsePath, dur, begin) {
    let s = '<path d="' + d + '" fill="none" stroke="' + color + '" stroke-width="1.4" opacity=".13" stroke-linejoin="round" stroke-linecap="round"/>';
    s += '<path class="draw" d="' + d + '" fill="none" stroke="' + color + '" stroke-width="2.3" opacity=".9" stroke-linejoin="round" stroke-linecap="round" pathLength="1" style="--dd:' + dd + 's"/>';
    (vias || []).forEach((v) => {
      s += '<circle cx="' + v[0] + '" cy="' + v[1] + '" r="4.6" fill="#fcf9f2" stroke="' + color + '" stroke-width="2.2"/>';
      s += '<circle cx="' + v[0] + '" cy="' + v[1] + '" r="1.5" fill="' + color + '"/>';
    });
    if (pulsePath) {
      const m = pulsePath.match(/M\s*(-?[\d.]+)[ ,]+(-?[\d.]+)/);
      const px = m ? m[1] : 0, py = m ? m[2] : 0;
      s += '<circle class="hero-pulse" cx="' + px + '" cy="' + py + '" r="4.4" fill="' + color + '"><animateMotion dur="' + dur + 's" begin="' + begin + 's" repeatCount="indefinite" path="' + pulsePath + '"/></circle>';
      s += '<circle class="hero-pulse" cx="' + px + '" cy="' + py + '" r="8.5" fill="' + color + '" opacity=".13"><animateMotion dur="' + dur + 's" begin="' + begin + 's" repeatCount="indefinite" path="' + pulsePath + '"/></circle>';
    }
    return s;
  }

  function buildHero(variant) {
    const mini = variant === 'platforms';
    const prefix = mini ? 'hm' : (variant === 'closing' ? 'hc' : 'hcv');
    const vb = mini ? '0 0 700 560' : '0 0 880 900';
    const gpu = mini ? { cx: 446, cy: 196, s: 238, t: 22 } : { cx: 575, cy: 386, s: 300, t: 28 };
    const cpu = mini ? { cx: 206, cy: 414, s: 158, t: 17 } : { cx: 325, cy: 624, s: 214, t: 22 };
    const ringCx = mini ? 350 : 500;
    const ringCy = mini ? 280 : 445;
    const r360 = mini ? 244 : 352;
    const r300 = mini ? 212 : 304;
    const r120 = mini ? 100 : 150;
    const cx = ringCx, cy = ringCy;
    let svg = '<svg viewBox="' + vb + '" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">';
    svg += '<defs><filter id="blur-' + prefix + '" x="-40%" y="-80%" width="180%" height="260%"><feGaussianBlur stdDeviation="' + (mini ? 8 : 11) + '"/></filter></defs>';
    // concentric orbit rings
    svg += '<g fill="none">';
    svg += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r360 + '" stroke="#bd8b45" stroke-width="1.1" opacity=".32" stroke-dasharray="1 9" stroke-linecap="round" class="orbit" style="transform-origin:' + cx + 'px ' + cy + 'px"/>';
    svg += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r300 + '" stroke="#b74b33" stroke-width="1" opacity=".2"/>';
    svg += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r120 + '" stroke="#0f6662" stroke-width="1" opacity=".16"/>';
    svg += '<circle cx="' + cx + '" cy="' + cy + '" r="' + (r300 - 12) + '" stroke="#bd8b45" stroke-width="1" opacity=".18" stroke-dasharray="4 13"/>';
    svg += '</g>';
    svg += '<circle class="hero-pulse" cx="' + cx + '" cy="' + (cy - r360) + '" r="3.6" fill="#bd8b45"><animateMotion dur="' + (mini ? 22 : 30) + 's" repeatCount="indefinite" path="M ' + cx + ',' + (cy - r360) + ' A ' + r360 + ',' + r360 + ' 0 1,1 ' + cx + ',' + (cy + r360) + ' A ' + r360 + ',' + r360 + ' 0 1,1 ' + cx + ',' + (cy - r360) + '"/></circle>';
    if (!mini) {
      svg += traceEl('M 800 0 V 118 L 752 166 V 236 L 806 236 V 286', '#0f6662', 0.42, [[800, 118], [752, 166], [806, 236], [806, 286]], 'M 800 0 V 118 L 752 166 V 236 L 806 236 V 286', 4.6, 0.4);
      svg += traceEl('M 852 28 V 176 L 824 204 V 258', '#bd8b45', 0.6, [[852, 176], [824, 204], [824, 258]], 'M 852 28 V 176 L 824 204 V 258', 5.2, 1.2);
      svg += traceEl('M 700 0 V 62 L 728 90 V 154', '#405d75', 0.78, [[700, 62], [728, 90], [728, 154]], 'M 700 0 V 62 L 728 90 V 154', 5.8, 2.1);
      svg += traceEl('M 142 34 H 188 L 214 60 V 112', '#b74b33', 0.9, [[188, 34], [214, 60], [214, 112]], null, 0, 0);
      svg += traceEl('M 180 792 H 256 L 292 826 H 396 L 424 798 H 508', '#bd8b45', 1.02, [[256, 792], [292, 826], [424, 798], [508, 792]], 'M 180 792 H 256 L 292 826 H 396 L 424 798 H 508', 6.2, 0.8);
      svg += traceEl('M 590 842 H 668 L 704 806 H 790 L 820 776 H 880', '#0f6662', 1.14, [[668, 842], [704, 806], [790, 806], [820, 776]], 'M 590 842 H 668 L 704 806 H 790 L 820 776 H 880', 5.4, 1.8);
    } else {
      svg += traceEl('M 588 354 L 616 382 V 462 H 668', '#0f6662', 0.42, [[588, 354], [616, 382], [616, 462], [668, 462]], 'M 588 354 L 616 382 V 462 H 668', 3.8, 0.4);
      svg += traceEl('M 610 18 V 70 L 642 102 V 144', '#bd8b45', 0.6, [[610, 70], [642, 102], [642, 144]], 'M 610 18 V 70 L 642 102 V 144', 4.4, 1.2);
      svg += traceEl('M 36 40 H 86 L 112 66 V 110', '#b74b33', 0.78, [[86, 40], [112, 66], [112, 110]], null, 0, 0);
      svg += traceEl('M 520 522 H 584 L 612 494 H 674', '#405d75', 0.9, [[584, 522], [612, 494], [674, 494]], 'M 520 522 H 584 L 612 494 H 674', 4.8, 0.9);
    }
    svg += dieSVG(prefix, 'gpu', gpu.cx, gpu.cy, gpu.s, gpu.t, 0);
    svg += dieSVG(prefix, 'cpu', cpu.cx, cpu.cy, cpu.s, cpu.t, 1.2);
    svg += '</svg>';
    return svg;
  }

  $$('.js-hero').forEach((el) => { el.innerHTML = buildHero(el.dataset.variant || 'cover'); });
  $$('.js-hero-mini').forEach((el) => { el.innerHTML = buildHero('platforms'); });

  /* -------------------------------------------------------------------------
     Logical-effort 35-stage chart (built from exp17 data)
     ------------------------------------------------------------------------- */
  // 35-stage Logical Effort vs OpenSTA gate delay (ns), from exp17 / sta_signoff.rpt
  const LE = [0.227, 0.267, 0.100, 0.206, 0.192, 0.104, 0.198, 0.230, 0.562, 1.925, 0.128, 0.854, 0.126, 0.392, 0.142, 0.316, 0.159, 0.162, 0.270, 0.149, 0.064, 0.094, 0.258, 0.149, 0.100, 0.061, 0.491, 0.173, 0.341, 0.167, 0.064, 0.122, 0.402, 0.078, 0.132];
  const STA = [0.353, 0.162, 0.137, 0.161, 0.192, 0.147, 0.141, 0.507, 0.535, 0.713, 0.246, 0.571, 0.193, 0.313, 0.146, 0.242, 0.314, 0.183, 0.223, 0.250, 0.112, 0.117, 0.195, 0.250, 0.131, 0.063, 0.181, 0.215, 0.239, 0.291, 0.141, 0.114, 0.132, 0.143, 0.153];

  function buildLEChart() {
    $$('.le-chart').forEach((host) => {
      const wide = host.dataset.wide === '1';
      const mini = host.dataset.mini === '1';
      const W = wide ? 700 : (mini ? 460 : 830);
      const H = wide ? 204 : (mini ? 228 : 352);
      const ml = wide ? 34 : (mini ? 27 : 36);
      const mr = wide ? 12 : (mini ? 5 : 10);
      const mt = wide ? 26 : (mini ? 28 : 42);
      const mb = wide ? 24 : (mini ? 18 : 28);
      const pw = W - ml - mr, ph = H - mt - mb, maxY = 2.0, step = pw / 35;
      const fsAxis = wide ? 10.5 : (mini ? 8.4 : 10);
      let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="35 级逻辑努力与 OpenSTA 逐级延迟">';
      // horizontal grid
      [0, 0.5, 1.0, 1.5, 2.0].forEach((v) => {
        const y = mt + ph - (v / maxY) * ph;
        s += '<line x1="' + ml + '" y1="' + y.toFixed(1) + '" x2="' + (W - mr) + '" y2="' + y.toFixed(1) + '" stroke="#d9d0bf" stroke-width="' + (v === 0 ? 1.4 : 1) + '" stroke-dasharray="' + (v === 0 ? '0' : '3 4') + '"/>';
        if (!mini || v === 0 || v === 1 || v === 2) {
          s += '<text x="' + (ml - 6) + '" y="' + (y + 3.4).toFixed(1) + '" text-anchor="end" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="' + fsAxis + '" fill="#8d8577">' + (v === 0 ? '0' : v.toFixed(1)) + '</text>';
        }
      });
      // highlight stages 8, 10, 27, 33 (indices 7, 9, 26, 32)
      [7, 9, 26, 32].forEach((i) => {
        const x = ml + i * step;
        const fill = i === 7 ? 'rgba(15,102,98,.09)' : 'rgba(183,75,51,.09)';
        s += '<rect x="' + (x - 0.8).toFixed(1) + '" y="' + mt + '" width="' + (step + 1.6).toFixed(1) + '" height="' + ph + '" fill="' + fill + '"/>';
      });
      for (let i = 0; i < 35; i++) {
        const x = ml + i * step;
        const yLE = mt + ph - (LE[i] / maxY) * ph;
        const ySTA = mt + ph - (STA[i] / maxY) * ph;
        const hLE = (LE[i] / maxY) * ph;
        const hSTA = (STA[i] / maxY) * ph;
        const delay = Math.round(i * (mini ? 11 : 10));
        const bw = step * 0.36;
        s += '<g><title>第 ' + (i + 1) + ' 级：LE ' + LE[i].toFixed(3) + ' ns · STA 门 ' + STA[i].toFixed(3) + ' ns</title>';
        s += '<rect x="' + (x + step * 0.09).toFixed(1) + '" y="' + yLE.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(0.8, hLE).toFixed(1) + '" fill="#b74b33" rx="0.8" class="le-bar" style="--d:' + delay + 'ms"/>';
        s += '<rect x="' + (x + step * 0.53).toFixed(1) + '" y="' + ySTA.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(0.8, hSTA).toFixed(1) + '" fill="#0f6662" rx="0.8" class="le-bar" style="--d:' + (delay + 70) + 'ms"/>';
        s += '</g>';
        const axTicks = [1, 5, 10, 15, 20, 25, 30, 35];
        if ((mini ? [1, 10, 20, 30, 35] : axTicks).includes(i + 1)) {
          s += '<text x="' + (x + step * 0.5).toFixed(1) + '" y="' + (H - 6) + '" text-anchor="middle" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="' + fsAxis + '" fill="#6d675d">' + (i + 1) + '</text>';
        }
      }
      // annotations
      const x8 = ml + 7 * step + step * 0.5, x10 = ml + 9 * step + step * 0.5;
      const x27 = ml + 26 * step + step * 0.5, x33 = ml + 32 * step + step * 0.5;
      s += '<g font-family="\'Noto Sans SC\',\'Microsoft YaHei\',sans-serif" font-size="' + (wide ? 10.5 : (mini ? 9 : 10.5)) + '" font-weight="700">';
      s += '<text x="' + (x8 - 3).toFixed(1) + '" y="' + (mt + ph - (STA[7] / maxY) * ph - 7).toFixed(1) + '" text-anchor="middle" fill="#0b4a47">#8 −55%</text>';
      s += '<text x="' + (x10 + 10).toFixed(1) + '" y="' + (mt - 9).toFixed(1) + '" text-anchor="start" fill="#8f3524">#10 mux4_2 +170% (1.925 vs 0.713)</text>';
      s += '<line x1="' + (x10 + 3).toFixed(1) + '" y1="' + (mt - 6) + '" x2="' + (x10 + 3).toFixed(1) + '" y2="' + (mt + ph - (LE[9] / maxY) * ph - 2).toFixed(1) + '" stroke="#b74b33" stroke-width="1" stroke-dasharray="2 2" opacity=".7"/>';
      if (wide) {
        s += '<text x="' + x27.toFixed(1) + '" y="' + (mt + ph - (LE[26] / maxY) * ph - 7).toFixed(1) + '" text-anchor="middle" fill="#8f3524">#27 +171%</text>';
        s += '<text x="' + (x33 - 2).toFixed(1) + '" y="' + (mt + ph - (LE[32] / maxY) * ph - 7).toFixed(1) + '" text-anchor="middle" fill="#8f3524">#33 +204%</text>';
      }
      s += '</g>';
      s += '</svg>';
      host.innerHTML = s;
    });
  }
  buildLEChart();

  /* -------------------------------------------------------------------------
     C.4 Hidden-dimension scaling chart (from exp14_inst_dna_and_scaling.json)
     ------------------------------------------------------------------------- */
  function buildScalingChart() {
    const host = $('#scalingChart');
    if (!host) return;
    const data = [
      { d: 16,  ws: 272,   marg: 3.061, cpi: 1.899 },
      { d: 32,  ws: 1056,  marg: 3.541, cpi: 2.324 },
      { d: 48,  ws: 2352,  marg: 3.729, cpi: 2.507 },
      { d: 64,  ws: 4160,  marg: 3.989, cpi: 2.482 },
      { d: 96,  ws: 9312,  marg: 4.121, cpi: 2.580 },
      { d: 128, ws: 16512, marg: 4.209, cpi: 2.623 },
      { d: 192, ws: 37056, marg: 4.288, cpi: 2.677 },
      { d: 256, ws: 65792, marg: 4.316, cpi: 2.705 },
    ];
    const W = 680, H = 208, ml = 46, mr = 46, mt = 24, mb = 30;
    const pw = W - ml - mr, ph = H - mt - mb;
    const n = data.length;
    const xOf = (i) => ml + (pw * i) / (n - 1);
    const yMarg = (v) => mt + ph - ((v - 2.6) / (4.6 - 2.6)) * ph;
    const yCpi = (v) => mt + ph - ((v - 1.6) / (3.0 - 1.6)) * ph;

    let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="d=16 到 256 边际加速与 CPI 曲线">';
    // horizontal grid & left/right ticks
    [2.8, 3.2, 3.6, 4.0, 4.4].forEach((v) => {
      const y = yMarg(v);
      s += '<line x1="' + ml + '" y1="' + y.toFixed(1) + '" x2="' + (W - mr) + '" y2="' + y.toFixed(1) + '" stroke="#d9d0bf" stroke-width="1" stroke-dasharray="3 4"/>';
      s += '<text x="' + (ml - 6) + '" y="' + (y + 3.5).toFixed(1) + '" text-anchor="end" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="10.5" fill="#b74b33">' + v.toFixed(1) + '×</text>';
    });
    [1.8, 2.1, 2.4, 2.7].forEach((v) => {
      const y = yCpi(v);
      s += '<text x="' + (W - mr + 6) + '" y="' + (y + 3.5).toFixed(1) + '" text-anchor="start" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="10.5" fill="#0f6662">' + v.toFixed(1) + '</text>';
    });
    // D-cache knee highlight (d=64 index=3)
    const xKnee = xOf(3);
    s += '<rect x="' + xKnee.toFixed(1) + '" y="' + mt + '" width="' + (W - mr - xKnee).toFixed(1) + '" height="' + ph + '" fill="rgba(189,139,69,.075)"/>';
    s += '<line x1="' + xKnee.toFixed(1) + '" y1="' + (mt - 2) + '" x2="' + xKnee.toFixed(1) + '" y2="' + (mt + ph) + '" stroke="#bd8b45" stroke-width="1.6" stroke-dasharray="4 3"/>';
    s += '<text x="' + (xKnee + 6).toFixed(1) + '" y="' + (mt + 11) + '" font-family="\'Noto Sans SC\',\'Microsoft YaHei\',sans-serif" font-size="10.2" font-weight="700" fill="#87602a">4 KB D$ 溢出拐点 (d=64, 4,160 B)</text>';

    let pMarg = '', pCpi = '';
    data.forEach((pt, i) => {
      const cmd = i === 0 ? 'M' : 'L';
      pMarg += cmd + xOf(i).toFixed(1) + ',' + yMarg(pt.marg).toFixed(1) + ' ';
      pCpi += cmd + xOf(i).toFixed(1) + ',' + yCpi(pt.cpi).toFixed(1) + ' ';
    });
    s += '<path class="scaling-line" d="' + pMarg.trim() + '" fill="none" stroke="#b74b33" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" pathLength="1"/>';
    s += '<path class="scaling-line" d="' + pCpi.trim() + '" fill="none" stroke="#0f6662" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" pathLength="1"/>';

    data.forEach((pt, i) => {
      const x = xOf(i), ym = yMarg(pt.marg), yc = yCpi(pt.cpi);
      s += '<g><title>d=' + pt.d + ' · 工作集 ' + pt.ws + ' B · dot16 边际 ' + pt.marg.toFixed(2) + '× · CPI ' + pt.cpi.toFixed(2) + '</title>';
      s += '<circle cx="' + x.toFixed(1) + '" cy="' + ym.toFixed(1) + '" r="4.2" fill="#fcf9f2" stroke="#b74b33" stroke-width="2.2"/>';
      s += '<circle cx="' + x.toFixed(1) + '" cy="' + yc.toFixed(1) + '" r="4.0" fill="#fcf9f2" stroke="#0f6662" stroke-width="2.2"/>';
      s += '</g>';
      if (i === 0 || i === 3 || i === n - 1) {
        s += '<text x="' + x.toFixed(1) + '" y="' + (ym - 9).toFixed(1) + '" text-anchor="' + (i === 0 ? 'start' : (i === n - 1 ? 'end' : 'middle')) + '" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="10.2" font-weight="700" fill="#8f3524">' + pt.marg.toFixed(2) + '×</text>';
        s += '<text x="' + x.toFixed(1) + '" y="' + (yc + 15).toFixed(1) + '" text-anchor="' + (i === 0 ? 'start' : (i === n - 1 ? 'end' : 'middle')) + '" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="10.2" font-weight="700" fill="#0b4a47">' + pt.cpi.toFixed(2) + '</text>';
      }
      s += '<text x="' + x.toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="10.5" font-weight="650" fill="#6d675d">' + pt.d + '</text>';
    });
    s += '<text x="' + (ml - 6) + '" y="' + (mt - 8) + '" text-anchor="end" font-family="\'Noto Sans SC\',\'Microsoft YaHei\',sans-serif" font-size="9.8" font-weight="700" fill="#b74b33">边际加速</text>';
    s += '<text x="' + (W - mr + 6) + '" y="' + (mt - 8) + '" text-anchor="start" font-family="\'Noto Sans SC\',\'Microsoft YaHei\',sans-serif" font-size="9.8" font-weight="700" fill="#0f6662">CPI</text>';
    s += '<text x="' + (ml + pw / 2).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" font-family="\'Noto Sans SC\',\'Microsoft YaHei\',sans-serif" font-size="9.5" fill="#9a907f"></text>';
    s += '</svg>';
    host.innerHTML = s;
  }
  buildScalingChart();

  /* =========================================================================
     BACKEND 01 · exploded standard-cell row (die -> layers)
     ========================================================================= */
  const EX_LAYERS = [
    { id: 'substrate', z: 0, fill: '#ede2cf', stroke: '#b9a88e', side: 'left',  code: '01 · SILICON', label: '硅片 / 阱 p-sub · n-well' },
    { id: 'active',    z: 42, fill: '#eef6f3', stroke: '#0f6662', side: 'right', code: '02 · ACTIVE',  label: '有源区 n+ / p+ 扩散' },
    { id: 'poly',      z: 84, fill: '#fbefe9', stroke: '#b74b33', side: 'left',  code: '03 · POLY',    label: '多晶硅栅极' },
    { id: 'li1',       z: 126, fill: '#f3efe7', stroke: '#7a5f46', side: 'right', code: '04 · LI1',     label: '本地互连 li1' },
    { id: 'met1',      z: 168, fill: '#fbece6', stroke: '#b74b33', side: 'left',  code: '05 · MET1',    label: '电源轨 VPWR / VGND' },
    { id: 'met2',      z: 210, fill: '#eaf0f5', stroke: '#405d75', side: 'right', code: '06 · MET2',    label: '垂直分支（沿 Y）' },
    { id: 'met3',      z: 252, fill: '#e5f2ee', stroke: '#0f6662', side: 'left',  code: '07 · MET3',    label: '水平干线（沿 X）' }
  ];
  const EX_INFO = {
    all: { k: '全部层 · 标准单元行', v: '等高单元并排、met1 电源轨在行边界共享；met2 走 Y、met3 走 X，交叉处按需打 via；空白区铺 dummy fill 平衡金属密度，改善 CMP 均匀性。' },
    substrate: { k: '01 · 硅片 / 阱', v: '最底层是 p 衬底与 n 阱；标准单元行等高并排，行高固定，行边界用于共享电源轨。' },
    active: { k: '02 · 有源区', v: 'n+ / p+ 扩散区形成源极与漏极；同一行内 10 个单元等宽或等差排布，源漏按单元功能复用。' },
    poly: { k: '03 · 多晶硅栅极', v: '多晶硅跨过有源区形成栅极；栅极间距决定单元宽度，2 输入、3 输入单元在行内并排摆放。' },
    li1: { k: '04 · li1 本地互连', v: 'li1 把晶体管源漏 / 栅极就近连到单元内部节点，减少占用 met1 的走线资源；接触孔 licon / mcon 连接器件与金属。' },
    met1: { k: '05 · met1 电源轨', v: 'met1 横向：两条贯通电源轨 VPWR / VGND 位于行边界，供整行单元取电；其余短段做单元内部信号与引脚。' },
    met2: { k: '06 · met2 垂直分支', v: 'met2 纵向：由 met1 经 via 引出，做垂直信号分支；与 met3 正交布线，减少布线冲突与拥塞。' },
    met3: { k: '07 · met3 水平干线', v: 'met3 横向：作为水平干线跨单元 / 跨模块，交叉处按需 via；空白区铺 dummy fill（示意图）改善 CMP 均匀性。' }
  };
  function exPlaneContent(id) {
    let c = '';
    if (id === 'substrate') {
      c += '<rect x="-196" y="-84" width="392" height="168" rx="4" fill="#f8f1e5" stroke="#d3c5ad" stroke-width="1.6"/>';
      c += '<rect x="-196" y="-84" width="116" height="168" fill="#405d75" opacity=".075"/>';
      c += '<rect x="-52" y="-84" width="104" height="168" fill="#b74b33" opacity=".05"/>';
      c += '<rect x="150" y="-84" width="46" height="168" fill="#bd8b45" opacity=".09"/>';
      for (let i = 0; i <= 10; i++) { const x = -190 + i * 38; c += '<line x1="' + x + '" y1="-84" x2="' + x + '" y2="84" stroke="#cec0a8" stroke-width="1" stroke-dasharray="2 3"/>'; }
      c += '<line x1="-196" y1="-84" x2="196" y2="-84" stroke="#b9a88e" stroke-width="1.2"/>';
    } else if (id === 'active') {
      c += '<rect x="-195" y="-84" width="390" height="168" rx="4" fill="none" stroke="#0f6662" stroke-width="1.2" stroke-dasharray="5 4" opacity=".55"/>';
      for (let i = 0; i < 10; i++) {
        const x = -190 + i * 38;
        c += '<rect x="' + (x + 5) + '" y="-64" width="27" height="39" rx="2" fill="#a9d3ca" stroke="#0f6662" stroke-width="1.2"/>';
        c += '<rect x="' + (x + 5) + '" y="25" width="27" height="39" rx="2" fill="#a9d3ca" stroke="#0f6662" stroke-width="1.2"/>';
        c += '<rect x="' + (x + 15) + '" y="-54" width="7" height="7" rx="1" fill="#4c5961"/><rect x="' + (x + 15) + '" y="46" width="7" height="7" rx="1" fill="#4c5961"/>';
      }
    } else if (id === 'poly') {
      c += '<rect x="-195" y="-84" width="390" height="168" rx="4" fill="none" stroke="#b74b33" stroke-width="1.2" stroke-dasharray="5 4" opacity=".45"/>';
      for (let i = 0; i < 10; i++) {
        const x = -190 + i * 38;
        c += '<rect x="' + (x + 8) + '" y="-82" width="6" height="164" rx="1.8" fill="#b74b33" opacity=".9"/>';
        c += '<rect x="' + (x + 24) + '" y="-82" width="6" height="164" rx="1.8" fill="#c86a52" opacity=".86"/>';
      }
    } else if (id === 'li1') {
      for (let i = 0; i < 10; i++) {
        const x = -190 + i * 38;
        c += '<path d="M ' + (x + 7) + ' -48 H ' + (x + 25) + ' V -16" fill="none" stroke="#7a5f46" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/>';
        c += '<path d="M ' + (x + 31) + ' 46 H ' + (x + 16) + ' V 18" fill="none" stroke="#9b8269" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>';
        c += '<circle cx="' + (x + 7) + '" cy="-48" r="2.6" fill="#39434b"/><circle cx="' + (x + 25) + '" cy="-16" r="2.6" fill="#39434b"/><circle cx="' + (x + 31) + '" cy="46" r="2.4" fill="#39434b"/>';
      }
    } else if (id === 'met1') {
      c += '<rect x="-198" y="-93" width="396" height="12" rx="2" fill="#b74b33" opacity=".95"/><rect x="-198" y="81" width="396" height="12" rx="2" fill="#b74b33" opacity=".95"/>';
      c += '<line x1="-192" y1="-87" x2="192" y2="-87" stroke="#fff3ec" stroke-width="1.3" opacity=".5"/><line x1="-192" y1="87" x2="192" y2="87" stroke="#fff3ec" stroke-width="1.3" opacity=".45"/>';
      for (let i = 0; i < 10; i++) {
        const x = -190 + i * 38;
        [-28, 2, 32].forEach((y, j) => {
          c += '<rect x="' + (x + 8) + '" y="' + y + '" width="' + (j === 1 ? 24 : 18) + '" height="4" rx="1.4" fill="#c86a52" opacity=".8"/>';
          c += '<rect x="' + (x + 15) + '" y="' + (y - 1.5) + '" width="5.5" height="5.5" rx="1" fill="#5b5046"/>';
        });
      }
    } else if (id === 'met2') {
      const xs = [-152, -105, -58, -11, 36, 83, 130, 177];
      xs.forEach((x, i) => {
        c += '<line x1="' + x + '" y1="-95" x2="' + x + '" y2="95" stroke="#405d75" stroke-width="6.5" stroke-linecap="round" opacity=".92"/>';
        [-84, -28, 2, 32, 84].forEach((y, j) => {
          if ((i + j) % 2 === 0) c += '<rect x="' + (x - 3.6) + '" y="' + (y - 3.6) + '" width="7.2" height="7.2" rx="1.2" fill="#bd8b45" stroke="#fffaf0" stroke-width=".8"/>';
        });
      });
    } else if (id === 'met3') {
      const ys = [-56, -18, 20, 58];
      ys.forEach((y, i) => {
        c += '<line x1="-198" y1="' + y + '" x2="198" y2="' + y + '" stroke="#0f6662" stroke-width="7.8" stroke-linecap="round" opacity=".93"/>';
        [-152, -58, 36, 130].forEach((x, j) => {
          if ((i + j) % 2 === 0) c += '<rect x="' + (x - 4) + '" y="' + (y - 4) + '" width="8" height="8" rx="1.2" fill="#405d75" stroke="#fffaf0" stroke-width=".8"/>';
        });
      });
      [[-186, -90], [-70, -90], [156, -90], [-150, 88], [6, 88], [176, 88]].forEach((p) => {
        c += '<rect x="' + p[0] + '" y="' + p[1] + '" width="17" height="10" rx="1.5" fill="#a9cfc8" opacity=".55"/>';
      });
    }
    return c;
  }
  function buildExplodeSVG() {
    const BASE = 360;
    let svg = '<svg viewBox="0 0 1000 450" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet" role="img" aria-label="标准单元行与金属层爆炸示意">';
    // faint lift axis
    svg += '<line x1="500" y1="54" x2="500" y2="418" stroke="#b9ad99" stroke-width="1" stroke-dasharray="3 6" opacity=".5"/>';
    EX_LAYERS.forEach((l) => {
      const ty = BASE - l.z;
      svg += '<g class="ex-layer ex-plane" data-layer="' + l.id + '" data-z="' + l.z + '" style="transform:translateY(' + ty + 'px)">';
      svg += '<g transform="matrix(0.90,0.20,-0.90,0.20,500,0)">';
      svg += '<rect x="-215" y="-110" width="430" height="220" rx="7" fill="' + l.fill + '" stroke="' + l.stroke + '" stroke-width="2.6" opacity=".93"/>';
      svg += '<rect x="-207" y="-102" width="414" height="204" rx="5" fill="none" stroke="' + l.stroke + '" stroke-width="1" stroke-dasharray="6 5" opacity=".34"/>';
      svg += exPlaneContent(l.id);
      svg += '</g></g>';
      const lx = l.side === 'left' ? 18 : 800;
      svg += '<g class="ex-layer ex-label" data-layer="' + l.id + '" data-z="' + l.z + '" style="transform:translateY(' + ty + 'px)">';
      svg += '<g transform="translate(' + lx + ',0)">';
      svg += '<rect x="0" y="-20" width="182" height="40" rx="4" fill="#fcf9f2" stroke="' + l.stroke + '" stroke-width="1.3"/>';
      svg += '<rect x="0" y="-20" width="4" height="40" rx="1.5" fill="' + l.stroke + '"/>';
      svg += '<text x="11" y="-5" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="8.6" font-weight="700" fill="' + l.stroke + '" letter-spacing=".8">' + l.code + '</text>';
      svg += '<text x="11" y="11" font-family="\'Noto Sans SC\',\'Microsoft YaHei\',sans-serif" font-size="12" font-weight="700" fill="#20242a">' + l.label + '</text>';
      svg += '</g></g>';
    });
    svg += '</svg>';
    return svg;
  }
  const slideEnterHooks = {};
  (function initExplode() {
    const stageEl = $('#explodeStage');
    const host = $('#explodeHost');
    if (!stageEl || !host) return;
    host.innerHTML = buildExplodeSVG();
    const zEls = $$('.ex-layer', stageEl);
    const slider = $('#exSlider'), sliderVal = $('#exSliderVal'), pill = $('#exModePill');
    const infoK = $('#exInfoK'), infoV = $('#exInfoV'), chips = $$('.ex-chip');
    const BASE = 360;
    let ex = 1, anim = null;
    function apply(val) {
      ex = Math.max(0, Math.min(1, val));
      stageEl.style.setProperty('--ex', ex.toFixed(3));
      zEls.forEach((el) => {
        const z = Number(el.dataset.z || 0);
        el.style.transform = 'translateY(' + (BASE - z * ex).toFixed(1) + 'px)';
      });
      if (slider) slider.value = Math.round(ex * 100);
      if (sliderVal) sliderVal.textContent = Math.round(ex * 100) + '%';
    }
    function animateTo(target, dur) {
      if (anim) cancelAnimationFrame(anim);
      if (STILL) { apply(target); return; }
      const from = ex, start = performance.now();
      const step = (now) => {
        const t = Math.min(1, (now - start) / dur);
        const e = 1 - Math.pow(1 - t, 3);
        apply(from + (target - from) * e);
        if (t < 1) anim = requestAnimationFrame(step); else anim = null;
      };
      anim = requestAnimationFrame(step);
    }
    function setFocus(layer) {
      if (!EX_INFO[layer]) layer = 'all';
      stageEl.dataset.focus = layer;
      chips.forEach((c) => {
        const on = c.dataset.layer === layer;
        c.classList.toggle('active', on);
        c.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      if (infoK) infoK.textContent = EX_INFO[layer].k;
      if (infoV) infoV.textContent = EX_INFO[layer].v;
      if (pill) pill.textContent = layer === 'all' ? '全部 7 层' : EX_INFO[layer].k.split(' · ')[1];
    }
    chips.forEach((c) => c.addEventListener('click', () => setFocus(c.dataset.layer)));
    stageEl.addEventListener('click', (e) => {
      const g = e.target.closest('.ex-layer');
      if (g && g.dataset.layer) setFocus(g.dataset.layer);
    });
    if (slider) slider.addEventListener('input', () => { if (anim) cancelAnimationFrame(anim); apply(Number(slider.value) / 100); });
    const replay = $('#exReplayBtn');
    if (replay) replay.addEventListener('click', () => { setFocus('all'); apply(0); animateTo(1, 1500); });
    apply(1); setFocus('all');
    slideEnterHooks.p1 = function () {
      setFocus('all');
      if (STILL) { apply(1); return; }
      apply(0);
      animateTo(1, 1500);
    };
  })();

  /* =========================================================================
     BACKEND 02 · antenna closure line charts (CPU 5 rounds / GPU 7 stages)
     ========================================================================= */
  const ANT_SERIES = {
    cpu: {
      host: 'antCpuChart', values: [438, 43, 8, 4, 2, 0], labels: ['R0', 'R1', 'R2', 'R3', 'R4', 'R5'],
      color: '#b74b33', fill: 'rgba(183,75,51,.08)', max: 500, ticks: [0, 100, 200, 300, 400, 500], unit: '条'
    },
    gpu: {
      host: 'antGpuChart', values: [1271, 309, 172, 146, 31, 1, 0], labels: ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6'],
      color: '#0f6662', fill: 'rgba(15,102,98,.08)', max: 1600, ticks: [0, 400, 800, 1200, 1600], unit: '条'
    }
  };
  function buildAntChart(cfg) {
    const host = document.getElementById(cfg.host);
    if (!host) return;
    const W = 660, H = 256, ml = 48, mr = 22, mt = 26, mb = 32;
    const pw = W - ml - mr, ph = H - mt - mb, n = cfg.values.length;
    const xOf = (i) => ml + (pw * i) / (n - 1);
    const yOf = (v) => mt + ph - (v / cfg.max) * ph;
    let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet" role="img" aria-label="天线网数量消除折线图">';
    // grid & y labels
    cfg.ticks.forEach((v) => {
      const y = yOf(v);
      s += '<line x1="' + ml + '" y1="' + y.toFixed(1) + '" x2="' + (W - mr) + '" y2="' + y.toFixed(1) + '" stroke="#d9d0bf" stroke-width="' + (v === 0 ? 1.3 : 1) + '" stroke-dasharray="' + (v === 0 ? '0' : '3 4') + '"/>';
      s += '<text x="' + (ml - 7) + '" y="' + (y + 3.4).toFixed(1) + '" text-anchor="end" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="10" fill="#9a907f">' + v.toLocaleString('en-US') + '</text>';
    });
    // area + line
    let line = '', area = '';
    cfg.values.forEach((v, i) => {
      const cmd = i === 0 ? 'M' : 'L';
      line += cmd + xOf(i).toFixed(1) + ',' + yOf(v).toFixed(1) + ' ';
      area += cmd + xOf(i).toFixed(1) + ',' + yOf(v).toFixed(1) + ' ';
    });
    area += 'L' + xOf(n - 1).toFixed(1) + ',' + (mt + ph) + ' L' + xOf(0).toFixed(1) + ',' + (mt + ph) + ' Z';
    s += '<path d="' + area + '" fill="' + cfg.fill + '"/>';
    s += '<path class="ant-line" d="' + line.trim() + '" fill="none" stroke="' + cfg.color + '" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" pathLength="1" style="--clean:' + cfg.color + '"/>';
    // dots, values, x labels
    cfg.values.forEach((v, i) => {
      const x = xOf(i), y = yOf(v), d = 280 + i * 110;
      const isLast = i === n - 1;
      s += '<g><title>' + cfg.labels[i] + '：' + v + ' ' + cfg.unit + '</title>';
      if (isLast) {
        s += '<circle class="ant-ring" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="11" fill="none" stroke="' + cfg.color + '" stroke-width="1.6"/>';
      }
      s += '<circle class="ant-dot" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + (isLast ? 6 : 5.2) + '" fill="' + (isLast ? cfg.color : '#fcf9f2') + '" stroke="' + cfg.color + '" stroke-width="2.5" style="--d:' + d + 'ms"/>';
      s += '</g>';
      const vy = Math.max(mt - 4, y - (isLast ? 13 : 12));
      s += '<text class="ant-val" x="' + x.toFixed(1) + '" y="' + vy.toFixed(1) + '" text-anchor="middle" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="12.5" font-weight="700" fill="' + (isLast ? cfg.color : '#20242a') + '" style="--d:' + (d + 70) + 'ms">' + v.toLocaleString('en-US') + '</text>';
      s += '<text x="' + x.toFixed(1) + '" y="' + (H - 9) + '" text-anchor="middle" font-family="\'Cascadia Mono\',\'Consolas\',monospace" font-size="10.5" font-weight="600" fill="#6d675d">' + cfg.labels[i] + '</text>';
    });
    s += '</svg>';
    host.innerHTML = s;
  }
  buildAntChart(ANT_SERIES.cpu);
  buildAntChart(ANT_SERIES.gpu);

  /* -------------------------------------------------------------------------
     Overview cards
     ------------------------------------------------------------------------- */
  function buildOverview() {
    const mainHost = $('#ovMain');
    const appHost = $('#ovAppendix');
    if (!mainHost) return;
    let mh = '', ah = '';
    slideEls.forEach((s, idx) => {
      const app = s.dataset.appendix === '1';
      const lbl = shortLabel(idx);
      const card = document.createElement('button');
      card.type = 'button';
      card.className = 'ov-card';
      card.dataset.index = idx;
      if (app) card.dataset.appendix = '1';
      card.innerHTML = '<div class="oc-top"><span>' + (app ? '备用 ' + lbl : lbl) + '</span><span class="oc-time">' + (s.dataset.time || '') + '</span></div>' +
        '<div class="oc-k">' + (s.dataset.kicker || '') + '</div>' +
        '<div class="oc-t">' + (s.dataset.title || '') + '</div>' +
        '<div class="oc-s">' + (s.dataset.sub || '') + '</div>';
      if (app) ah += card.outerHTML; else mh += card.outerHTML;
    });
    mainHost.innerHTML = mh;
    if (appHost) appHost.innerHTML = ah;
  }
  buildOverview();

  /* -------------------------------------------------------------------------
     Collapsible quick-jump bar
     ------------------------------------------------------------------------- */
  function buildQuickNav() {
    const host = $('#qnBody');
    if (!host) return;
    const groups = [];
    const map = new Map();
    slideEls.forEach((s, idx) => {
      const app = s.dataset.appendix === '1';
      const group = s.dataset.jumpGroup || (app ? '问答备用' : '其他');
      if (!map.has(group)) {
        const g = { name: group, app: app, backend: group.indexOf('后端') >= 0 || group.indexOf('物理') >= 0 || s.dataset.backend === '1', commercial: group.indexOf('模型与仿真') >= 0 || group.indexOf('商业签核') >= 0 || s.dataset.commercial === '1', contrib: group.indexOf('团队贡献') >= 0 || s.dataset.contrib === '1', items: [] };
        map.set(group, g);
        groups.push(g);
      }
      const g = map.get(group);
      const short = s.dataset.short || s.dataset.title || s.id;
      const lbl = shortLabel(idx);
      const time = app ? '' : (s.dataset.time || '');
      g.items.push('<button type="button" class="qn-item' + (app ? ' mini' : '') + '" data-index="' + idx + '"><span class="qn-num">' + lbl + '</span><span class="qn-name">' + short + '</span><span class="qn-time">' + time + '</span></button>');
    });
    let html = '';
    groups.forEach((g) => {
      const cls = g.contrib ? ' contrib' : (g.commercial ? ' commercial' : (g.backend ? ' backend' : (g.app ? ' qa' : '')));
      html += '<div class="qn-group' + cls + '"><div class="qn-group-title">' + g.name + '</div><div class="qn-items' + (g.app ? ' grid2' : '') + '">' + g.items.join('') + '</div></div>';
    });
    host.innerHTML = html;
  }
  buildQuickNav();
  const quickNav = $('#quickNav');
  const quickHandle = $('#quickToggle');
  let edgeLeaveTimer = null;
  function closeQuick() {
    document.body.classList.remove('quick-open', 'edge-hot');
    if (edgeLeaveTimer) { clearTimeout(edgeLeaveTimer); edgeLeaveTimer = null; }
    if (quickNav) quickNav.setAttribute('aria-hidden', 'true');
  }
  function toggleQuick(force) {
    if (!quickNav) return;
    const open = typeof force === 'boolean' ? force : !document.body.classList.contains('quick-open');
    if (open) {
      closeOverlays();
      document.body.classList.add('quick-open');
      quickNav.setAttribute('aria-hidden', 'false');
      const curItem = quickNav.querySelector('.qn-item.current');
      if (curItem && curItem.scrollIntoView) curItem.scrollIntoView({ block: 'nearest' });
    } else {
      closeQuick();
    }
  }
  // Edge-hover “快速跳转” tab: hidden off-screen by default; slides out when the pointer touches the left edge.
  function onEdgePointer(e) {
    if (document.body.classList.contains('quick-open')) return;
    const x = typeof e.clientX === 'number' ? e.clientX : 9999;
    const hovering = quickHandle && quickHandle.matches && quickHandle.matches(':hover');
    if (x <= 28) {
      if (edgeLeaveTimer) { clearTimeout(edgeLeaveTimer); edgeLeaveTimer = null; }
      document.body.classList.add('edge-hot');
    } else if (document.body.classList.contains('edge-hot')) {
      if (x <= 96 || hovering) {
        if (edgeLeaveTimer) { clearTimeout(edgeLeaveTimer); edgeLeaveTimer = null; }
      } else if (!edgeLeaveTimer) {
        edgeLeaveTimer = setTimeout(() => {
          edgeLeaveTimer = null;
          if (document.body.classList.contains('quick-open')) return;
          if (quickHandle && quickHandle.matches && quickHandle.matches(':hover')) return;
          document.body.classList.remove('edge-hot');
        }, 320);
      }
    }
  }
  document.addEventListener('mousemove', onEdgePointer, { passive: true });
  document.addEventListener('pointermove', onEdgePointer, { passive: true });
  document.addEventListener('mouseleave', () => { if (!document.body.classList.contains('quick-open')) document.body.classList.remove('edge-hot'); });
  if (quickHandle) {
    quickHandle.addEventListener('mouseenter', () => { if (!document.body.classList.contains('quick-open')) document.body.classList.add('edge-hot'); });
    quickHandle.addEventListener('focus', () => { if (!document.body.classList.contains('quick-open')) document.body.classList.add('edge-hot'); });
  }

  /* -------------------------------------------------------------------------
     Counters
     ------------------------------------------------------------------------- */
  function prepCounters() {
    $$('.count', deck).forEach((el) => {
      const raw = el.textContent.trim();
      if (!el.dataset.finalText) el.dataset.finalText = raw;
      el.dataset.valFinal = el.dataset.finalText.replace(/,/g, '');
    });
  }
  prepCounters();

  function cancelCounters(slide) {
    $$('.count', slide).forEach((el) => {
      if (el._raf) cancelAnimationFrame(el._raf);
      el._raf = null;
      el.textContent = el.dataset.finalText;
    });
  }

  function runCounters(slide) {
    $$('.count', slide).forEach((el) => {
      const finalText = el.dataset.finalText;
      if (STILL) { el.textContent = finalText; return; }
      const target = parseFloat(el.dataset.valFinal);
      const dec = parseInt(el.dataset.dec || '0', 10);
      const sep = el.dataset.sep === '1';
      if (!isFinite(target) || target === 0) { el.textContent = finalText; return; }
      if (el._raf) cancelAnimationFrame(el._raf);
      const start = performance.now();
      const dur = 950;
      const tick = (now) => {
        const t = Math.min(1, (now - start) / dur);
        const e = 1 - Math.pow(1 - t, 3);
        const v = target * e;
        el.textContent = sep ? Math.round(v).toLocaleString('en-US') : v.toFixed(dec);
        if (t < 1) el._raf = requestAnimationFrame(tick);
        else { el.textContent = finalText; el._raf = null; }
      };
      el.textContent = sep ? '0' : (0).toFixed(dec);
      el._raf = requestAnimationFrame(tick);
    });
  }

  /* -------------------------------------------------------------------------
     Notes panel
     ------------------------------------------------------------------------- */
  const notesBody = $('#notesBody');
  function updateNotes(idx) {
    if (!notesBody) return;
    const s = slideEls[idx];
    const tpl = s.querySelector('template.slide-notes');
    const next = slideEls[idx + 1];
    const nextLine = next ? ('下一个 ' + shortLabel(idx + 1) + ' · ' + (next.dataset.title || '')) : '已是最后一页 · 按 Home 回到封面';
    const meta = '<div class="notes-meta"><span>' + (s.dataset.time || '') + '</span><span>' + labelFor(idx) + '</span><span>' + (s.dataset.appendix === '1' ? 'Q&amp;A 备用' : '5 min 主陈述') + '</span></div>';
    const kick = '<div class="n-kicker">' + (s.dataset.kicker || '') + '</div>';
    const body = tpl ? tpl.innerHTML : '<p></p>';
    notesBody.innerHTML = meta + '<h3>' + (s.dataset.title || '') + '</h3>' + kick + '<div class="n-label">讲述要点 / SCRIPT</div><div class="n-script">' + body + '</div><div class="n-next"><b>下一页 / NEXT</b>' + nextLine + '</div><div class="n-keys">← → 翻页 · J 快速跳转 · O 总览 · N 讲稿 · T 计时 · F 全屏 · ? 帮助 · Esc 关闭</div>';
    const ovCards = $$('.ov-card');
    ovCards.forEach((c) => c.classList.toggle('current', Number(c.dataset.index) === idx));
    const qnItems = $$('.qn-item');
    qnItems.forEach((c) => c.classList.toggle('current', Number(c.dataset.index) === idx));
  }

  /* -------------------------------------------------------------------------
     Timer
     ------------------------------------------------------------------------- */
  const timerHud = $('#timerHud');
  const timerText = $('#timerText');
  let timerStarted = false, timerRunning = false, timerLast = null, timerElapsed = 0;
  function fmtTime(ms) {
    const total = Math.max(0, Math.floor(ms / 1000));
    const m = String(Math.floor(total / 60)).padStart(2, '0');
    const s = String(total % 60).padStart(2, '0');
    return m + ':' + s;
  }
  function startTimer() {
    if (timerStarted) return;
    timerStarted = true;
    timerRunning = true;
    timerLast = performance.now();
  }
  function tickTimer(now) {
    if (timerRunning && timerLast != null) {
      timerElapsed += now - timerLast;
      timerLast = now;
      if (timerText) timerText.textContent = fmtTime(timerElapsed);
      if (timerHud) timerHud.classList.toggle('over', timerElapsed >= 300000);
    }
    requestAnimationFrame(tickTimer);
  }
  requestAnimationFrame(tickTimer);
  function toggleTimerHud(force) {
    const on = typeof force === 'boolean' ? force : !document.body.classList.contains('timer-on');
    document.body.classList.toggle('timer-on', on);
    if (on && timerText) timerText.textContent = fmtTime(timerElapsed);
  }
  function resetTimer() {
    timerElapsed = 0;
    timerLast = performance.now();
    if (timerText) timerText.textContent = '00:00';
    if (timerHud) timerHud.classList.remove('over');
  }

  /* -------------------------------------------------------------------------
     Slide navigation
     ------------------------------------------------------------------------- */
  const progressBar = $('#progressBar');
  const ctrlPos = $('#ctrlPos');
  const notesPanel = $('#notes');

  function updateChrome(idx) {
    const app = isAppendix(idx);
    const mainIdx = app ? mainSlides.length - 1 : mainSlides.indexOf(slideEls[idx]);
    const pct = app ? 100 : ((mainIdx + 1) / mainSlides.length) * 100;
    if (progressBar) {
      progressBar.style.width = pct.toFixed(2) + '%';
      progressBar.style.background = app ? 'linear-gradient(90deg,#bd8b45,#87602a)' : '';
    }
    if (ctrlPos) ctrlPos.textContent = labelFor(idx);
  }

  function showSlide(idx, opts) {
    opts = opts || {};
    if (idx < 0) idx = 0;
    if (idx >= slideEls.length) idx = slideEls.length - 1;
    if (idx === current) return;
    const prev = current;
    if (prev >= 0) {
      const ps = slideEls[prev];
      cancelCounters(ps);
      ps.classList.remove('active');
      if (!STILL && !opts.initial) {
        ps.classList.add('leaving');
        setTimeout(() => ps.classList.remove('leaving'), 480);
      }
    }
    slideEls.forEach((s, i) => { if (i !== idx) s.classList.remove('active'); });
    const cur = slideEls[idx];
    cur.classList.remove('leaving');
    // force reflow so CSS animations restart on re-entry
    void cur.offsetWidth;
    cur.classList.add('active');
    current = idx;
    updateChrome(idx);
    updateNotes(idx);
    runCounters(cur);
    if (slideEnterHooks[cur.id]) { try { slideEnterHooks[cur.id](); } catch (err) {} }
    try { history.replaceState(null, '', '#' + cur.id); } catch (e) {}
    if (!STILL && !opts.initial && !opts.noTimerStart && idx > 0) startTimer();
  }
  function go(delta) { showSlide(current + delta); }
  function goTo(idx, opts) {
    closeOverlays();
    showSlide(idx, opts);
  }

  /* -------------------------------------------------------------------------
     Overlay helpers & actions
     ------------------------------------------------------------------------- */
  const ovOverview = $('#overview');
  const ovHelp = $('#help');
  function closeOverlays() {
    document.body.classList.remove('overview-open', 'help-open');
    if (ovOverview) ovOverview.classList.remove('open');
    if (ovHelp) ovHelp.classList.remove('open');
    closeQuick();
  }
  function toggleOverview(force) {
    if (!ovOverview) return;
    const open = typeof force === 'boolean' ? force : !ovOverview.classList.contains('open');
    if (open) { closeOverlays(); ovOverview.classList.add('open'); document.body.classList.add('overview-open'); const curCard = ovOverview.querySelector('.ov-card.current'); if (curCard) curCard.focus({ preventScroll: true }); if (ovOverview.scrollTo) ovOverview.scrollTo(0, 0); }
    else { ovOverview.classList.remove('open'); document.body.classList.remove('overview-open'); }
  }
  function toggleHelp(force) {
    if (!ovHelp) return;
    const open = typeof force === 'boolean' ? force : !ovHelp.classList.contains('open');
    if (open) { closeOverlays(); ovHelp.classList.add('open'); document.body.classList.add('help-open'); }
    else { ovHelp.classList.remove('open'); document.body.classList.remove('help-open'); }
  }
  function toggleNotes(force) {
    const open = typeof force === 'boolean' ? force : !document.body.classList.contains('notes-open');
    document.body.classList.toggle('notes-open', open);
    if (notesPanel) notesPanel.setAttribute('aria-hidden', open ? 'false' : 'true');
  }
  function toggleFullscreen() {
    const doc = document;
    const el = doc.documentElement;
    if (!doc.fullscreenElement) {
      if (el.requestFullscreen) el.requestFullscreen().catch(() => {});
    } else if (doc.exitFullscreen) {
      doc.exitFullscreen().catch(() => {});
    }
  }
  document.addEventListener('fullscreenchange', () => {
    document.documentElement.classList.toggle('fs-mode', !!document.fullscreenElement);
    const refit = () => { fitStage(); if (window.requestAnimationFrame) requestAnimationFrame(fitStage); };
    refit();
    [40, 120, 320, 650].forEach((ms) => setTimeout(refit, ms));
  });

  // action click delegation
  document.addEventListener('click', (e) => {
    const actEl = e.target.closest('[data-act]');
    if (actEl) {
      const act = actEl.dataset.act;
      if (act === 'prev') go(-1);
      else if (act === 'next') go(1);
      else if (act === 'overview') toggleOverview();
      else if (act === 'quick') toggleQuick();
      else if (act === 'close-quick') toggleQuick(false);
      else if (act === 'notes') toggleNotes();
      else if (act === 'timer') toggleTimerHud();
      else if (act === 'timer-reset') resetTimer();
      else if (act === 'fullscreen') toggleFullscreen();
      else if (act === 'help') toggleHelp();
      else if (act === 'close-overview') toggleOverview(false);
      else if (act === 'close-help') toggleHelp(false);
      else if (act === 'close-notes') toggleNotes(false);
      else if (act === 'home') goTo(0);
      return;
    }
    const ovCard = e.target.closest('.ov-card');
    if (ovCard) { goTo(Number(ovCard.dataset.index)); return; }
    const qnItem = e.target.closest('.qn-item');
    if (qnItem) { goTo(Number(qnItem.dataset.index)); return; }
    // click outside modal content closes overlays
    if (e.target === ovOverview) toggleOverview(false);
    if (e.target === ovHelp) toggleHelp(false);
  });

  // keyboard
  document.addEventListener('keydown', (e) => {
    const key = e.key;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const inButton = e.target && e.target.closest && e.target.closest('button');
    if (key === 'Escape') {
      if (ovOverview && ovOverview.classList.contains('open')) { toggleOverview(false); e.preventDefault(); return; }
      if (ovHelp && ovHelp.classList.contains('open')) { toggleHelp(false); e.preventDefault(); return; }
      if (document.body.classList.contains('notes-open')) { toggleNotes(false); e.preventDefault(); return; }
      if (document.body.classList.contains('quick-open')) { toggleQuick(false); e.preventDefault(); return; }
      return;
    }
    if (e.shiftKey) return;
    const k = key.length === 1 ? key.toLowerCase() : key;
    if (k === 'ArrowRight' || k === 'PageDown' || (k === ' ' && !inButton)) {
      e.preventDefault(); if (ovOverview && ovOverview.classList.contains('open')) return; go(1); return;
    }
    if (k === 'ArrowLeft' || k === 'PageUp' || (k === 'Backspace' && !inButton)) {
      e.preventDefault(); go(-1); return;
    }
    if (k === 'Home') { e.preventDefault(); goTo(0); return; }
    if (k === 'End') { e.preventDefault(); goTo(slideEls.length - 1); return; }
    if (k === 'j') { e.preventDefault(); toggleQuick(); return; }
    if (k === 'o') { e.preventDefault(); toggleOverview(); return; }
    if (k === 'n') { e.preventDefault(); toggleNotes(); return; }
    if (k === 't') { e.preventDefault(); toggleTimerHud(); return; }
    if (k === 'f') { e.preventDefault(); toggleFullscreen(); return; }
    if (k === '?' || k === 'h') { e.preventDefault(); toggleHelp(); return; }
  });

  // swipe navigation on stage for touch screens
  let touchStart = null;
  deck.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse') return;
    touchStart = { x: e.clientX, y: e.clientY, t: Date.now() };
  });
  deck.addEventListener('pointerup', (e) => {
    if (!touchStart || e.pointerType === 'mouse') return;
    const dx = e.clientX - touchStart.x, dy = e.clientY - touchStart.y;
    if (Math.abs(dx) > 56 && Math.abs(dx) > Math.abs(dy) * 1.6 && Date.now() - touchStart.t < 700) {
      go(dx < 0 ? 1 : -1);
    }
    touchStart = null;
  });

  // controls auto-hide
  function wakeUi() {
    document.body.classList.add('ui-hover');
    document.body.classList.remove('ui-idle');
    clearTimeout(uiIdleTimer);
    uiIdleTimer = setTimeout(() => {
      document.body.classList.remove('ui-hover');
      document.body.classList.add('ui-idle');
    }, 2400);
  }
  ['mousemove', 'pointerdown', 'keydown', 'touchstart'].forEach((ev) => window.addEventListener(ev, wakeUi, { passive: true }));
  wakeUi();

  // print handling
  function finalizeForPrint() {
    $$('.count', deck).forEach((el) => { el.textContent = el.dataset.finalText; });
  }
  window.addEventListener('beforeprint', () => {
    document.documentElement.classList.add('still');
    finalizeForPrint();
  });
  window.addEventListener('afterprint', () => {
    if (!STILL) document.documentElement.classList.remove('still');
  });

  /* -------------------------------------------------------------------------
     Boot
     ------------------------------------------------------------------------- */
  function boot() {
    let startIdx = 0;
    const id = (location.hash || '').replace(/^#/, '');
    if (id) {
      const found = slideEls.findIndex((s) => s.id === id);
      if (found >= 0) startIdx = found;
    }
    timerLast = performance.now();
    showSlide(startIdx, { initial: true, noTimerStart: true });
    if (STILL) {
      finalizeForPrint();
      // ensure layout is measured
      fitStage();
    }
    if (!STILL) {
      setTimeout(() => { document.body.classList.add('ui-idle'); document.body.classList.remove('ui-hover'); }, 2600);
    }
  }
  boot();
})();
