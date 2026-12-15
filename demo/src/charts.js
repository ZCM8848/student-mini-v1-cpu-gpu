/* charts.js — small instrument panels, drawn from the real packs */
window.Charts = (function () {
  'use strict';
  const CSS = () => {
    const s = getComputedStyle(document.documentElement);
    const g = k => s.getPropertyValue(k).trim();
    return { ink: g('--ink'), dim: g('--dim'), faint: g('--faint'), line: g('--line2'),
      cpu: g('--cpu'), gpu: g('--gpu'), hot: g('--hot'), mint: g('--mint'), gold: g('--gold'), bg: g('--bg2') };
  };
  const F = (px, mono) => `${(px * 1.4).toFixed(1)}px ${mono ? '"SFMono-Regular","Cascadia Code",monospace' : '"Inter","PingFang SC","Noto Sans CJK SC",sans-serif'}`;
  const dpr = () => Math.min(devicePixelRatio || 1, 2);
  function fit(c) {
    const w = Math.max(80, c.clientWidth), h = Math.max(60, c.clientHeight), d = dpr();
    if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) { c.width = Math.round(w * d); c.height = Math.round(h * d); }
    const x = c.getContext('2d'); x.setTransform(d, 0, 0, d, 0, 0);
    return { x, w, h };
  }
  function rr(ctx, x, y, w, h, r) {
    if (!(w > 0) || !(h > 0)) return;
    r = Math.max(0, Math.min(r, h / 2, w / 2)); ctx.beginPath(); ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function line(ctx, pts, color, w = 1) {
    ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]));
    ctx.strokeStyle = color; ctx.lineWidth = w; ctx.stroke();
  }

  /* ---------------------------------------------------------------- wave */
  function wave(c, time, pal) {
    const { x, w, h } = fit(c);
    x.clearRect(0, 0, w, h);
    const rows = [
      ['cyc_stb', 'STB', 1], ['we', 'WE', 1], ['adr', 'ADDR', 0], ['mosi', 'MOSI', 0],
      ['miso', 'MISO', 0], ['ack', 'ACK', 1]
    ];
    const W = D.trace.wave.wishbone, n = W.length;
    const top = 24, left = 54, right = 8, gap = 2;
    const cw = (w - left - right) / n, rh = (h - top - 8) / rows.length;
    x.font = F(8, true); x.textBaseline = 'middle';
    // header cycles
    for (let i = 0; i < n; i++) {
      x.fillStyle = i === Math.floor(time * 2.4) % n ? pal.cpu : pal.faint;
      x.textAlign = 'center'; x.fillText(String(W[i].cyc), left + cw * (i + .5), 8);
    }
    // row labels & cells
    rows.forEach((r, ri) => {
      const y = top + ri * rh;
      x.fillStyle = pal.faint; x.textAlign = 'left'; x.fillText(r[1], 4, y + rh / 2);
      for (let i = 0; i < n; i++) {
        const cellX = left + i * cw + gap / 2, cellW = cw - gap, cellY = y + 3, cellH = rh - 6;
        const v = W[i][r[0]];
        if (r[2]) {
          x.fillStyle = v ? 'rgba(94,231,255,.16)' : 'rgba(140,170,255,.035)';
          rr(x, cellX, cellY, cellW, cellH, 2); x.fill();
          if (v) { x.fillStyle = pal.cpu; x.fillRect(cellX + 2, cellY + 3, cellW - 4, 1.5); }
        } else {
          const hex = String(v).replace(/^0x0*/, '') || '0';
          x.fillStyle = 'rgba(140,170,255,.05)'; rr(x, cellX, cellY, cellW, cellH, 2); x.fill();
          if (hex !== '0') {
            x.fillStyle = r[0] === 'mosi' ? pal.gpu : (r[0] === 'miso' ? pal.hot : pal.mint);
            x.textAlign = 'center'; x.font = F(5.8, true);
            x.fillText(hex.slice(-4).toUpperCase(), cellX + cellW / 2, cellY + cellH / 2);
            x.font = F(6.4, true);
          }
        }
      }
    });
    // playhead
    const idx = Math.floor(time * 2.4) % n, px = left + idx * cw;
    x.fillStyle = 'rgba(255,255,255,.06)'; x.fillRect(px, 0, cw, h);
    x.strokeStyle = pal.cpu; x.globalAlpha = .7; x.beginPath(); x.moveTo(px, top - 3); x.lineTo(px, h - 2); x.stroke(); x.globalAlpha = 1;
  }

  /* ---------------------------------------------------------------- antenna */
  function ant(c, round, pal) {
    const { x, w, h } = fit(c);
    x.clearRect(0, 0, w, h);
    const cpu = D.ant.cpu.map(d => d.ant_nets), gpu = D.ant.gpu.map(d => d.ant_nets);
    const L = 34, R = 10, T = 16, B = 24, pw = w - L - R, ph = h - T - B;
    const ymax = Math.log1p(1400), Y = v => T + ph - Math.log1p(Math.max(0, v)) / ymax * ph;
    x.strokeStyle = 'rgba(140,170,255,.12)'; x.lineWidth = 1;
    [0, 1, 10, 100, 1000].forEach(v => {
      const y = Y(v); x.beginPath(); x.moveTo(L, y); x.lineTo(w - R, y); x.stroke();
      x.fillStyle = pal.faint; x.font = F(7, true); x.textAlign = 'right'; x.fillText(v, L - 5, y);
    });
    const nMax = Math.max(cpu.length, gpu.length);
    const X = i => L + pw * (i / (nMax - 1));
    const draw = (arr, col, name) => {
      const pts = arr.map((v, i) => [X(Math.min(i, nMax - 1)), Y(v)]);
      x.beginPath(); pts.forEach((p, i) => i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1]));
      const g = x.createLinearGradient(L, 0, w - R, 0); g.addColorStop(0, col); g.addColorStop(1, 'rgba(255,255,255,0)');
      x.strokeStyle = g; x.lineWidth = 1.5; x.stroke();
      pts.forEach((p, i) => {
        const on = i === Math.min(round, arr.length - 1);
        x.fillStyle = on ? '#fff' : col; x.globalAlpha = on ? 1 : .75;
        x.beginPath(); x.arc(p[0], p[1], on ? 2.6 : 1.7, 0, 6.284); x.fill();
        x.globalAlpha = 1;
      });
    };
    draw(cpu, pal.cpu, 'CPU 438→0');
    draw(gpu, pal.gpu, 'GPU 1271→0');
    // legend (top-right, away from the curves)
    x.font = F(7.5, true); x.textAlign = 'right';
    x.fillStyle = pal.gpu; x.fillText('GPU 1271', w - 8, T + 4);
    x.fillStyle = pal.cpu; x.fillText('CPU 438', w - 8, T + 20);
    // round highlight + labels
    const r = Math.min(round, nMax - 1);
    x.fillStyle = 'rgba(255,255,255,.05)'; x.fillRect(X(r) - pw / (nMax - 1) / 2, T, pw / (nMax - 1), ph);
    for (let i = 0; i < nMax; i++) {
      x.fillStyle = i === r ? pal.ink : pal.faint; x.font = F(7, true); x.textAlign = 'center';
      x.fillText('R' + i, X(i), h - 8);
    }
  }

  /* ---------------------------------------------------------------- slack */
  function slack(c, pal) {
    const { x, w, h } = fit(c);
    x.clearRect(0, 0, w, h);
    const v = D.sta.cpu.setupF, n = v.length;
    let lo = Infinity, hi = -Infinity; for (const z of v) { lo = Math.min(lo, z); hi = Math.max(hi, z); }
    lo -= .002; hi += .002;
    const L = 30, R = 8, T = 14, B = 22, pw = w - L - R, ph = h - T - B;
    const bins = 30, hist = new Array(bins).fill(0);
    for (const z of v) hist[Math.min(bins - 1, Math.floor((z - lo) / (hi - lo) * bins))]++;
    const hmax = Math.max(...hist);
    const X = z => L + (z - lo) / (hi - lo) * pw;
    const Y = k => T + ph - k / hmax * ph;
    // rug
    x.globalAlpha = .25; x.fillStyle = pal.cpu;
    for (const z of v) x.fillRect(X(z), h - B + 4, .6, 5);
    x.globalAlpha = 1;
    // bars
    hist.forEach((k, i) => {
      const xx = L + i / bins * pw, bw = pw / bins - 1, yy = Y(k);
      const g = x.createLinearGradient(0, yy, 0, T + ph); g.addColorStop(0, pal.cpu); g.addColorStop(1, 'rgba(94,231,255,.05)');
      x.fillStyle = g; x.fillRect(xx, yy, bw, T + ph - yy);
    });
    // WNS marker
    const wx = X(.3122);
    x.strokeStyle = pal.hot; x.setLineDash([3, 3]); x.beginPath(); x.moveTo(wx, T); x.lineTo(wx, T + ph); x.stroke(); x.setLineDash([]);
    // axes
    x.strokeStyle = 'rgba(140,170,255,.16)'; x.beginPath(); x.moveTo(L, T + ph); x.lineTo(L + pw, T + ph); x.stroke();
    x.fillStyle = pal.faint; x.font = F(7, true); x.textAlign = 'center';
    for (let i = 0; i <= 4; i++) {
      const z = lo + (hi - lo) * i / 4; x.fillText(z.toFixed(3), X(z), h - 7);
    }
  }

  /* ---------------------------------------------------------------- power */
  function power(c, pal) {
    const { x, w, h } = fit(c);
    x.clearRect(0, 0, w, h);
    const cpu = D.power.cpu_windows, gpu = D.power.gpu_windows;
    const L = 34, R = 8, T = 18, B = 22, pw = w - L - R, ph = h - T - B;
    const topH = ph * .52, gap = 16, botH = ph - topH - gap;
    x.fillStyle = pal.faint; x.font = F(7, true); x.textAlign = 'left';
    x.fillText('CPU 30-SAIF · 192–202 mW', L, 9);
    x.fillText('GPU 30-SAIF · 1304.84–1305.08 mW', L, T + topH + gap - 4);
    const stem = (arr, y0, hh, min, max, col) => {
      const n = arr.length, bw = pw / n;
      const Y = v => y0 + hh - (v - min) / (max - min || 1) * hh;
      x.strokeStyle = 'rgba(140,170,255,.12)'; x.beginPath(); x.moveTo(L, y0 + hh); x.lineTo(L + pw, y0 + hh); x.stroke();
      arr.forEach((d, i) => {
        const xx = L + i * bw + bw * .5, yy = Y(d.mw);
        x.strokeStyle = col; x.globalAlpha = .55; x.beginPath(); x.moveTo(xx, y0 + hh); x.lineTo(xx, yy); x.stroke();
        x.globalAlpha = 1; x.fillStyle = col; x.beginPath(); x.arc(xx, yy, 1.5, 0, 6.284); x.fill();
      });
    };
    stem(cpu, T, topH, 190, 203, pal.cpu);
    stem(gpu, T + topH + gap, botH, 1304.7, 1305.25, pal.gpu);
    // means
    const mean = a => a.reduce((s, d) => s + d.mw, 0) / a.length;
    x.setLineDash([2, 3]); x.strokeStyle = pal.cpu; x.globalAlpha = .6;
    x.beginPath(); x.moveTo(L, T + topH - (mean(cpu) - 190) / 13 * topH); x.lineTo(L + pw, T + topH - (mean(cpu) - 190) / 13 * topH); x.stroke();
    x.strokeStyle = pal.gpu; x.beginPath(); x.moveTo(L, T + topH + gap + botH - (mean(gpu) - 1304.7) / .55 * botH); x.lineTo(L + pw, T + topH + gap + botH - (mean(gpu) - 1304.7) / .55 * botH); x.stroke();
    x.globalAlpha = 1; x.setLineDash([]);
    x.fillStyle = pal.faint; x.font = F(7, true); x.textAlign = 'right';
    x.fillText('190', L - 4, T + topH); x.fillText('203', L - 4, T);
    x.fillText('1304.8', L - 4, T + topH + gap + botH); x.fillText('1305.2', L - 4, T + topH + gap);
  }

  /* ---------------------------------------------------------------- parity */
  function parity(c, pal) {
    const { x, w, h } = fit(c);
    x.clearRect(0, 0, w, h);
    const n = D.ops.n, a = D.ops.bcr, b = D.ops.bcg, op = D.ops.op;
    const L = 58, R = 14, T = 16, B = 32, pw = w - L - R, ph = h - T - B;
    let lo = 1e9, hi = 0;
    for (let i = 0; i < n; i++) { lo = Math.min(lo, a[i], b[i]); hi = Math.max(hi, a[i], b[i]); }
    lo = Math.pow(10, Math.floor(Math.log10(lo)) - .1); hi = Math.pow(10, Math.ceil(Math.log10(hi)) + .1);
    const X = v => L + (Math.log10(Math.max(1, v)) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo)) * pw;
    const Y = v => T + ph - (Math.log10(Math.max(1, v)) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo)) * ph;
    const ticks = [1e3, 1e4, 1e5, 1e6].filter(v => v >= lo && v <= hi);
    x.strokeStyle = 'rgba(140,170,220,.16)'; x.font = F(7, true); x.fillStyle = pal.faint;
    ticks.forEach(v => {
      x.beginPath(); x.moveTo(X(v), T); x.lineTo(X(v), T + ph); x.stroke();
      x.beginPath(); x.moveTo(L, Y(v)); x.lineTo(L + pw, Y(v)); x.stroke();
      x.textAlign = 'center'; x.fillText(v >= 1e6 ? '1M' : (v / 1e3) + 'k', X(v), h - 18);
      x.textAlign = 'right'; x.fillText(v >= 1e6 ? '1M' : (v / 1e3) + 'k', L - 5, Y(v) + 3);
    });
    x.strokeStyle = 'rgba(255,255,255,.35)'; x.setLineDash([3, 4]); x.beginPath(); x.moveTo(X(lo), Y(lo)); x.lineTo(X(hi), Y(hi)); x.stroke(); x.setLineDash([]);
    for (let i = 0; i < n; i++) {
      x.fillStyle = op[i] === 2 ? pal.hot : (op[i] === 1 ? pal.gpu : pal.cpu);
      x.globalAlpha = .62; x.beginPath(); x.arc(X(a[i]), Y(b[i]), 1.7, 0, 6.283); x.fill();
    }
    x.globalAlpha = 1;
    x.fillStyle = pal.faint; x.font = F(6.6, true); x.textAlign = 'center';
    x.fillText('RTL cycles / op', L + pw / 2, h - 5);
    x.save(); x.translate(10, T + ph / 2); x.rotate(-Math.PI / 2); x.fillText('Gate cycles / op', 0, 0); x.restore();
  }

  /* ---------------------------------------------------------------- factorial */
  function factorial(c, pal) {
    const { x, w, h } = fit(c);
    x.clearRect(0, 0, w, h);
    const f = D.opsRaw.factorial;
    const L = 16, R = 8, T = 18, B = 20, pw = w - L - R, ph = h - T - B;
    const bw = pw / f.length * .62, gapw = pw / f.length;
    const ymax = 1.7, Y = v => T + ph - (v - .9) / (ymax - .9) * ph;
    f.forEach((d, i) => {
      const xx = L + gapw * i + gapw * .19, hh = T + ph - Y(d.geo), yy = Y(d.geo);
      const col = i === f.length - 1 ? pal.hot : (i % 2 ? pal.gpu : pal.cpu);
      x.fillStyle = col; x.globalAlpha = .8; rr(x, xx, yy, bw, hh, 1.5); x.fill(); x.globalAlpha = 1;
      x.fillStyle = pal.faint; x.font = F(6.5, true); x.textAlign = 'center';
      x.fillText(d.label.replace(/\s*\(.*\)/, ''), xx + bw / 2, h - 8);
    });
    x.strokeStyle = 'rgba(140,170,255,.16)'; x.beginPath(); x.moveTo(L, T + ph); x.lineTo(L + pw, T + ph); x.stroke();
    x.fillStyle = pal.ink; x.font = F(7, true); x.textAlign = 'right';
    x.fillText('A4 1.56×', L + pw, Y(1.559) - 4);
    x.fillStyle = pal.mint; x.textAlign = 'left'; x.fillText('0 mismatch · 8/8', L, T - 7);
  }

  /* ---------------------------------------------------------------- DNA */
  function dna(c, pal) {
    const { x, w, h } = fit(c);
    x.clearRect(0, 0, w, h);
    const A = D.opsRaw.dna.barcode0, B = D.opsRaw.dna.barcode4;
    const n = A.length, L = 18, R = 6, T = 14, rowH = (h - T - 16) / 2;
    const max = Math.max(...A.flat(), ...B.flat());
    for (let r = 0; r < 2; r++) {
      const arr = r ? B : A, col = r ? pal.gpu : pal.cpu;
      x.fillStyle = pal.faint; x.font = F(7, true); x.textAlign = 'left';
      x.fillText(r ? 'A4' : 'A0', 2, T + r * rowH + rowH / 2);
      for (let i = 0; i < n; i++) {
        const v = arr[i].reduce((s, z) => s + z, 0);
        const hh = Math.max(.5, Math.log1p(v) / Math.log1p(max) * (rowH - 4));
        x.fillStyle = col; x.globalAlpha = .35 + .6 * (hh / rowH);
        x.fillRect(L + i / n * (w - L - R), T + r * rowH + rowH - hh - 2, Math.max(1, (w - L - R) / n - 1), hh);
      }
      x.globalAlpha = 1;
    }
    x.fillStyle = pal.faint; x.font = F(6.5, true); x.textAlign = 'right';
    x.fillText('soft-float 71.7% → 10.2%', w - 2, h - 2);
  }


  /* ---------------------------------------------------------------- generic academic charts */
  function cv(id) { return document.getElementById(id); }
  function donut(c, segs, center, sub, pal) {
    if (!c) return; const { x, w, h } = fit(c); x.clearRect(0, 0, w, h);
    const total = segs.reduce((s, d) => s + d.v, 0) || 1;
    const cx = Math.min(w * .30, h * .56 + 12), cy = h * .50;
    const R = Math.min(h * .35, w * .17), r = R * .57;
    let a0 = -Math.PI / 2;
    segs.forEach(d => {
      const span = d.v / total * Math.PI * 2;
      const a1 = a0 + span;
      const gap = Math.min(.02, span * .12);
      if (span > .003) {
        x.beginPath(); x.arc(cx, cy, R, a0 + gap, Math.max(a0 + gap + .0001, a1 - gap));
        x.arc(cx, cy, r, Math.max(a0 + gap + .0001, a1 - gap), a0 + gap, true); x.closePath();
        x.fillStyle = d.c; x.fill();
      }
      a0 = a1;
    });
    x.textAlign = 'center'; x.fillStyle = pal.ink; x.font = F(10.5, true); x.fillText(center, cx, cy + 3);
    x.fillStyle = pal.faint; x.font = F(7, true); x.fillText(sub, cx, cy + 15);
    const lx = cx + R + 14, rowH = Math.min(22, (h - 12) / Math.max(1, segs.length));
    x.textAlign = 'left';
    segs.forEach((d, i) => {
      const y = 10 + i * rowH + rowH * .5;
      x.fillStyle = d.c; x.fillRect(lx, y - 3.5, 6, 6);
      x.fillStyle = pal.ink2; x.font = F(7.4, true); x.fillText(d.l, lx + 10, y);
      x.textAlign = 'right'; x.fillStyle = pal.faint; x.fillText(d.t || String(d.v), w - 7, y); x.textAlign = 'left';
    });
  }
  function hbars(c, rows, pal, opts = {}) {
    if (!c) return; const { x, w, h } = fit(c); x.clearRect(0, 0, w, h);
    const L = opts.L || 120, R = opts.R || 60, T = 8, B = 6, avail = h - T - B, rh = avail / Math.max(1, rows.length);
    const max = opts.log ? Math.max(...rows.map(d => Math.log10(1 + d.v))) : Math.max(...rows.map(d => d.v), 1e-9);
    rows.forEach((d, i) => {
      const y = T + i * rh + rh * .5;
      x.fillStyle = pal.ink2; x.font = F(7.3, true); x.textAlign = 'left';
      x.fillText(d.l.length > 17 ? d.l.slice(0, 16) + '…' : d.l, 2, y);
      const bw = (w - L - R) * (opts.log ? Math.log10(1 + d.v) : d.v) / max;
      x.fillStyle = d.c || pal.cpu; x.globalAlpha = .18; rr(x, L, y - rh * .28, w - L - R, rh * .56, 2); x.fill(); x.globalAlpha = 1;
      x.fillStyle = d.c || pal.cpu; rr(x, L, y - rh * .28, Math.max(1.5, bw), rh * .56, 2); x.fill();
      x.fillStyle = pal.faint; x.textAlign = 'right'; x.font = F(7, true); x.fillText(d.t != null ? d.t : String(d.v), w - 3, y);
    });
  }
  function vbars(c, rows, pal, opts = {}) {
    if (!c) return; const { x, w, h } = fit(c); x.clearRect(0, 0, w, h);
    const L = 30, R = 10, T = 20, B = 26, pw = w - L - R, ph = h - T - B;
    const vals = rows.map(d => d.v), mn = opts.min != null ? opts.min : 0, mx = opts.max != null ? opts.max : Math.max(...vals) * 1.08;
    const Y = v => T + ph - (v - mn) / (mx - mn) * ph;
    x.strokeStyle = 'rgba(140,170,220,.16)'; x.lineWidth = 1;
    for (let k = 0; k <= 2; k++) { const yy = T + ph * k / 2; x.beginPath(); x.moveTo(L, yy); x.lineTo(w - R, yy); x.stroke(); }
    if (opts.line != null) { const yy = Y(opts.line); x.strokeStyle = pal.hot; x.setLineDash([3, 3]); x.beginPath(); x.moveTo(L, yy); x.lineTo(w - R, yy); x.stroke(); x.setLineDash([]); }
    const bw = pw / rows.length * .62;
    rows.forEach((d, i) => {
      const xx = L + (i + .19) * pw / rows.length, yy = Y(Math.max(mn, d.v));
      x.fillStyle = d.c || pal.cpu; x.globalAlpha = .88; rr(x, xx, yy, bw, T + ph - yy, 1.5); x.fill(); x.globalAlpha = 1;
      x.fillStyle = pal.faint; x.font = F(6.6, true); x.textAlign = 'center';
      x.fillText(d.l, xx + bw / 2, h - 5);
      if (opts.labels) { x.fillStyle = pal.ink2; x.fillText(d.t != null ? d.t : String(d.v), xx + bw / 2, yy - 3); }
    });
  }
  function grouped(c, groups, series, pal, opts = {}) {
    if (!c) return; const { x, w, h } = fit(c); x.clearRect(0, 0, w, h);
    const L = opts.L || 38, R = 10, T = 28, B = 24, pw = w - L - R, ph = h - T - B;
    const all = series.flatMap(s => s.vals.slice());
    let mn = Math.min(0, ...all), mx = Math.max(0, ...all);
    if (opts.log) { mn = 0; mx = Math.log10(1 + Math.max(...all)) * 1.08; }
    else { const pad = (mx - mn) * .12 || .1; mn -= pad; mx += pad; }
    const Y = v => T + ph - (v - mn) / (mx - mn || 1) * ph;
    const zeroY = Y(0);
    x.strokeStyle = 'rgba(140,170,220,.18)'; x.beginPath(); x.moveTo(L, zeroY); x.lineTo(w - R, zeroY); x.stroke();
    if (mn < 0) { x.strokeStyle = pal.hot; x.setLineDash([2, 3]); x.beginPath(); x.moveTo(L, zeroY); x.lineTo(w - R, zeroY); x.stroke(); x.setLineDash([]); }
    const gw = pw / groups.length, bw = gw * .68 / series.length;
    groups.forEach((g, gi) => {
      series.forEach((s, si) => {
        const raw = s.vals[gi], val = opts.log ? Math.log10(1 + raw) : raw;
        const xx = L + gi * gw + gw * .16 + si * bw, yy = Y(val);
        const top = Math.min(yy, zeroY), hh = Math.abs(yy - zeroY);
        x.fillStyle = s.c || (si ? pal.gpu : pal.cpu); x.globalAlpha = .9; rr(x, xx, top, bw - 1, Math.max(1, hh), 1.4); x.fill(); x.globalAlpha = 1;
        if (opts.labels) { x.fillStyle = pal.faint; x.font = F(6, true); x.textAlign = 'center'; x.fillText(opts.labels[gi] && si === 0 ? '' : '', xx + bw / 2, yy - 2); }
      });
      x.fillStyle = pal.faint; x.font = F(6.5, true); x.textAlign = 'center'; x.fillText(g, L + gi * gw + gw / 2, h - 5);
    });
    // legend
    let lx = L; series.forEach(s => {
      x.fillStyle = s.c || pal.cpu; x.fillRect(lx, 6, 5, 5);
      x.fillStyle = pal.ink2; x.font = F(6.6, true); x.textAlign = 'left'; x.fillText(s.name, lx + 8, 10.5);
      lx += 14 + x.measureText(s.name).width;
    });
  }
  function scatterChart(c, pts, pal, opts = {}) {
    if (!c) return; const { x, w, h } = fit(c); x.clearRect(0, 0, w, h);
    const L = 36, R = 10, T = 12, B = 26, pw = w - L - R, ph = h - T - B;
    const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
    const mn = Math.min(...xs, ...ys) - .03, mx = Math.max(...xs, ...ys) + .03;
    const X = v => L + (v - mn) / (mx - mn) * pw, Y = v => T + ph - (v - mn) / (mx - mn) * ph;
    x.strokeStyle = 'rgba(140,170,220,.18)'; x.strokeRect(L, T, pw, ph);
    x.strokeStyle = 'rgba(255,255,255,.25)'; x.setLineDash([2, 3]); x.beginPath(); x.moveTo(X(mn), Y(mn)); x.lineTo(X(mx), Y(mx)); x.stroke(); x.setLineDash([]);
    pts.forEach(p => { x.fillStyle = p.c; x.globalAlpha = .75; x.beginPath(); x.arc(X(p.x), Y(p.y), 1.6, 0, 6.283); x.fill(); }); x.globalAlpha = 1;
    x.fillStyle = pal.faint; x.font = F(6.4, true); x.textAlign = 'center';
    x.fillText('OpenSTA slack (ns)', L + pw / 2, h - 4);
    x.save(); x.translate(7, T + ph / 2); x.rotate(-Math.PI / 2); x.fillText('PrimeTime (ns)', 0, 0); x.restore();
  }
  let traceCache = null, gitCache = null;
  function traceData() {
    if (traceCache) return traceCache;
    const sig = D.trace.signals, n = D.trace.n, evM = D.trace.evM, evC = D.trace.evC;
    const lab = { 'DFI CMD': 'DFI 命令', 'DFI ADDR': 'DFI 地址', 'DFI WR': 'DFI 写', 'DFI RD': 'DFI 读', 'UART': 'UART', 'CLK': 'CLK/RST', 'RST': 'CLK/RST', 'TRACE': 'TRACE' };
    const groups = {}, sigCount = new Array(sig.length).fill(0), hist = new Array(24).fill(0);
    const colors = { 'DFI CMD': 'cpu', 'DFI ADDR': 'mint', 'DFI WR': 'gpu', 'DFI RD': 'hot', 'UART': 'mint', 'CLK': 'gold', 'RST': 'gold', 'TRACE': 'dim' };
    for (let i = 0; i < n; i++) {
      const b = Math.min(23, Math.floor(evC[i] / Math.max(1, D.trace.cycles) * 24)); hist[b]++;
      const m = evM[i] & 0x7fffffff;
      for (let si = 0; si < sig.length; si++) if (m & (1 << si)) {
        const k = lab[sig[si].g] || sig[si].g; groups[k] = (groups[k] || 0) + 1; sigCount[si]++;
      }
    }
    const gList = Object.keys(groups).map(k => [k, groups[k]]).sort((a, b) => b[1] - a[1]);
    traceCache = { groups: gList, sigCount, hist, sig, colors };
    return traceCache;
  }
  function gitData() {
    if (gitCache) return gitCache;
    const c = D.git.commits, t0 = Math.min(...c.map(x => x.t)), t1 = Math.max(...c.map(x => x.t));
    const days = Math.max(1, Math.floor((t1 - t0) / 86400) + 1), dayCounts = new Array(days).fill(0);
    c.forEach(x => { dayCounts[Math.min(days - 1, Math.floor((x.t - t0) / 86400))]++; });
    const laneCounts = {}; c.forEach(x => { laneCounts[x.lane] = (laneCounts[x.lane] || 0) + 1; });
    gitCache = { dayCounts, days, t0, laneCounts };
    return gitCache;
  }
  function drawAll(c, pal) {
    // section 1
    if (c.commitCanvas) { const g = gitData(); vbars(c.commitCanvas, g.dayCounts.map((v, i) => ({ v, l: i % 5 === 0 ? String(i + 1) : '', c: pal.cpu })), pal, { max: Math.max(...g.dayCounts) * 1.1 }); }
    donut(c.passCanvas, [{ l: 'CPU 4,000', v: 4000, c: pal.cpu, t: '4,000' }, { l: 'GPU Base 2,000', v: 2000, c: pal.gpu, t: '2,000' }, { l: 'GPU Opt RTL 1,000', v: 1000, c: pal.mint, t: '1,000' }, { l: 'GPU Opt Gate 1,000', v: 1000, c: pal.hot, t: '1,000' }], '8,000', 'checks · 0 mismatch', pal);
    hbars(c.invCanvas, [
      { l: 'commits', v: 91, c: pal.cpu }, { l: 'experiments', v: 19, c: pal.gpu }, { l: 'figures', v: 37, c: pal.mint },
      { l: 'SAIF windows', v: 30, c: pal.hot }, { l: 'Nano sessions', v: 78, c: pal.gold }, { l: 'commercial files', v: 59, c: pal.cpu }
    ], pal, { L: 92, R: 34, log: false });
    // section 2
    if (c.macroCanvas) donut(c.macroCanvas, [{ l: 'CPU SRAM 12', v: 12, c: pal.cpu, t: '12' }, { l: 'CPU ROM 25', v: 25, c: pal.mint, t: '25' }, { l: 'GPU SRAM 37', v: 37, c: pal.gpu, t: '37' }], '74', 'hard macros', pal);
    if (c.areaCanvas) vbars(c.areaCanvas, [{ l: 'CPU', v: 23.92, c: pal.cpu, t: '23.92' }, { l: 'GPU', v: 54.76, c: pal.gpu, t: '54.76' }, { l: 'CPU des.', v: 9.02, c: pal.mint, t: '9.02' }, { l: 'GPU des.', v: 16.29, c: pal.gold, t: '16.29' }], pal, { labels: true, max: 64 });
    if (c.wireCanvas) grouped(c.wireCanvas, ['met1', 'met2', 'met3', 'met4', 'met5'], [
      { name: 'CPU', c: pal.cpu, vals: [3.1708, 2.766, .5225, .2855, .0063] },
      { name: 'GPU', c: pal.gpu, vals: [21.267, 19.297, 6.522, 2.693, .0] }
    ], pal, { log: true });
    // section 3
    if (c.traceDonut) { const t = traceData(); donut(c.traceDonut, t.groups.slice(0, 6).map(([k, v]) => ({ l: k, v, c: pal[t.colors[k] || 'cpu'], t: String(v) })), '20,958', 'change records', pal); }
    if (c.traceHist) { const t = traceData(); vbars(c.traceHist, t.hist.map((v, i) => ({ v, l: i % 4 === 0 ? String(i) : '', c: pal.cpu })), pal, { max: Math.max(...t.hist) * 1.1 }); }
    if (c.traceTop) { const t = traceData(); const rows = t.sig.map((s, i) => ({ l: s.n.replace(/^dfi_p0_/, ''), v: t.sigCount[i], c: pal[s.d === 'O' ? 'gpu' : 'cpu'] })).sort((a, b) => b.v - a.v).slice(0, 8); hbars(c.traceTop, rows, pal, { L: 88, R: 34 }); }
    // section 4
    if (c.wireDonut) donut(c.wireDonut, [
      { l: 'met1 3.171 m', v: 3.1708, c: pal.cpu, t: '47.0%' }, { l: 'met2 2.766 m', v: 2.766, c: pal.mint, t: '41.0%' },
      { l: 'met3 0.523 m', v: .5225, c: pal.gpu, t: '7.7%' }, { l: 'met4 0.285 m', v: .2855, c: pal.gold, t: '4.2%' },
      { l: 'met5 0.006 m', v: .0063, c: pal.hot, t: '0.1%' }], '6.75', 'wire length / m', pal);
    if (c.scaleCanvas) hbars(c.scaleCanvas, [
      { l: 'CPU wire', v: 6.75, c: pal.cpu, t: '6.75 m' }, { l: 'GPU wire', v: 49.86, c: pal.gpu, t: '49.86 m' },
      { l: 'CPU vias', v: 562107, c: pal.cpu, t: '0.56 M' }, { l: 'GPU vias', v: 4225563, c: pal.gpu, t: '4.23 M' },
      { l: 'CPU pins', v: 321, c: pal.cpu, t: '321' }, { l: 'GPU pins', v: 2366, c: pal.gpu, t: '2,366' }
    ], pal, { L: 68, R: 44, log: true });
    // section 5
    if (c.cornerCanvas) { const cs = D.sta.cpu.corners || []; vbars(c.cornerCanvas, cs.map(k => ({ v: k.fmax_mhz, l: k.corner.split('_')[0], c: k.meets_100mhz ? pal.cpu : pal.hot, t: String(k.fmax_mhz) })), pal, { line: 100, labels: true, max: 130 }); }
    if (c.pathDonut) donut(c.pathDonut, [
      { l: 'launch clk 3.26', v: 3.26, c: pal.cpu, t: '3.26 ns' }, { l: 'logic cell 4.26', v: 4.26, c: pal.gpu, t: '4.26 ns' },
      { l: 'buffer 3.57', v: 3.57, c: pal.hot, t: '3.57 ns' }, { l: 'wire 0.80', v: .80, c: pal.mint, t: '0.80 ns' },
      { l: 'clk→Q 0.35', v: .35, c: pal.gold, t: '0.35 ns' }], '12.27', 'ns arrival', pal);
    // section 6
    if (c.moduleCanvas) { const m = D.power.modules || {}; donut(c.moduleCanvas, [
      { l: 'clock tree', v: m.cts_clock_tree ? m.cts_clock_tree.saif_scaled_mw : 176.2, c: pal.cpu, t: '89.9%' },
      { l: 'comb / logic', v: m.comb_and_other_logic ? m.comb_and_other_logic.saif_scaled_mw : 18.1, c: pal.gpu, t: '9.3%' },
      { l: 'periph / DMA', v: .878, c: pal.mint, t: '0.45%' }, { l: 'VexRiscv', v: .712, c: pal.hot, t: '0.36%' }
    ], '195.93', 'mW SAIF', pal); }
    if (c.energyCanvas) vbars(c.energyCanvas, [{ l: 'CPU base', v: D.power.fom.cpu_base_gate.energy_mj, c: pal.cpu, t: '22.11' }, { l: 'CPU v5', v: D.power.fom.cpu_cand_gate.energy_mj, c: pal.mint, t: '19.70' }, { l: 'GPU', v: D.power.fom.gpu_signoff.energy_mj, c: pal.gpu, t: '242.59' }], pal, { labels: true, max: 270 });
    if (c.vectorlessCanvas) grouped(c.vectorlessCanvas, ['CPU base', 'CPU v5', 'GPU'], [
      { name: 'Vectorless', c: pal.cpu, vals: [163.0, 189.0, 1381.48] }, { name: '30-SAIF', c: pal.gpu, vals: [181.704, 195.933, 1304.979] }
    ], pal, { log: true });
    // section 7
    if (c.speedupCanvas) { const a = D.opsRaw.agg.cpu_gate; vbars(c.speedupCanvas, [{ l: 'ALL', v: a.all.geomean_speedup, c: pal.cpu, t: a.all.geomean_speedup.toFixed(3) }, { l: 'P1', v: a.p1.geomean_speedup, c: pal.mint, t: a.p1.geomean_speedup.toFixed(3) }, { l: 'P2', v: a.p2.geomean_speedup, c: pal.gpu, t: a.p2.geomean_speedup.toFixed(3) }, { l: 'P3', v: a.p3.geomean_speedup, c: pal.hot, t: a.p3.geomean_speedup.toFixed(3) }], pal, { labels: true, max: 6.2 }); }
    // section 8
    if (c.dayCanvas) { const g = gitData(); vbars(c.dayCanvas, g.dayCounts.map((v, i) => ({ v, l: i % 5 === 0 ? String(i + 1) : '', c: pal.cpu })), pal, { max: Math.max(...g.dayCounts) * 1.1 }); }
    if (c.branchCanvas) { const g = gitData(); const names = { 0: 'main', 1: 'review', '-1': 'vortex', 2: 'backup' }; const cols = { 0: 'cpu', 1: 'gpu', '-1': 'hot', 2: 'gold' }; donut(c.branchCanvas, Object.keys(g.laneCounts).map(k => ({ l: names[k] || ('lane ' + k), v: g.laneCounts[k], c: pal[cols[k] || 'dim'], t: String(g.laneCounts[k]) })), '91', 'commits', pal); }
    // section 10
    if (c.ptCanvas) { const s = D.commercial.sta; grouped(c.ptCanvas, ['CPU setup', 'CPU hold', 'GPU setup', 'GPU hold'], [
      { name: 'OpenSTA', c: pal.cpu, vals: [s.cpu_open.setup_wns_ns, s.cpu_open.hold_wns_ns, s.gpu_open.setup_wns_ns, s.gpu_open.hold_wns_ns] },
      { name: 'PrimeTime', c: pal.gpu, vals: [s.cpu_pt.setup_wns_ns, s.cpu_pt.hold_wns_ns, s.gpu_pt.setup_wns_ns, s.gpu_pt.hold_wns_ns] }
    ], pal, { labels: [] }); }
    if (c.corrCanvas) { const mp = D.commercial.sta.matched_paths || []; scatterChart(c.corrCanvas, mp.map(p => ({ x: p.opensta_ns, y: p.pt_ns, c: p.chip === 'CPU' ? pal.cpu : pal.gpu })), pal); }
    if (c.lecCanvas) vbars(c.lecCanvas, [{ l: 'Formal.', v: D.commercial.formality.passing_total, c: pal.cpu, t: '17,257' }, { l: 'Conformal', v: D.commercial.conformal.equivalent_total, c: pal.gpu, t: '16,327' }, { l: 'VCS tok', v: 11, c: pal.mint, t: '11/11' }], pal, { labels: true, max: 21000 });
  }


  function lineChart(c, xs, series, pal, opts = {}) {
    if (!c) return; const { x, w, h } = fit(c); x.clearRect(0, 0, w, h);
    const L = 40, R = 12, T = 22, B = 26, pw = w - L - R, ph = h - T - B;
    const all = series.flatMap(s => s.vals);
    const mn = Math.min(...xs), mx = Math.max(...xs), y0 = Math.min(...all) - 2, y1 = Math.max(...all) + 2;
    const X = v => L + (v - mn) / (mx - mn || 1) * pw, Y = v => T + ph - (v - y0) / (y1 - y0 || 1) * ph;
    x.strokeStyle = 'rgba(140,170,220,.18)'; x.strokeRect(L, T, pw, ph);
    [75, 85, 95, 100].forEach(v => { if (v < y0 || v > y1) return; x.strokeStyle = 'rgba(140,170,220,.16)'; x.beginPath(); x.moveTo(L, Y(v)); x.lineTo(L + pw, Y(v)); x.stroke(); x.fillStyle = pal.faint; x.font = F(6.2, true); x.textAlign = 'right'; x.fillText(v + '%', L - 5, Y(v) + 3); });
    series.forEach(s => {
      x.strokeStyle = s.c || pal.cpu; x.lineWidth = 1.6; x.beginPath();
      xs.forEach((v, i) => { const xx = X(v), yy = Y(s.vals[i]); i ? x.lineTo(xx, yy) : x.moveTo(xx, yy); }); x.stroke();
      xs.forEach((v, i) => { x.fillStyle = s.c || pal.cpu; x.beginPath(); x.arc(X(v), Y(s.vals[i]), 2.2, 0, 6.283); x.fill(); });
    });
    x.fillStyle = pal.faint; x.font = F(6.4, true); x.textAlign = 'center';
    x.fillText('D0 (/cm²)', L + pw / 2, h - 5);
    [0, .2, .4].forEach(v => x.fillText(v.toFixed(1), X(v), h - 14));
    x.textAlign = 'left'; series.forEach((s, i) => { x.fillStyle = s.c || pal.cpu; x.fillRect(L + i * 70, 6, 8, 8); x.fillStyle = pal.ink2; x.font = F(6.4, true); x.fillText(s.name, L + 12 + i * 70, 14); });
  }
  function histSpeed(c, pal) {
    if (!c) return; const sp = Array.from(D.ops.sp, v => v / 1000), bins = 20;
    const lo = Math.log(.95), hi = Math.log(10), counts = new Array(bins).fill(0);
    sp.forEach(v => { const k = Math.min(bins - 1, Math.max(0, Math.floor((Math.log(Math.max(.9, v)) - lo) / (hi - lo) * bins))); counts[k]++; });
    vbars(c, counts.map((v, i) => ({ v, l: i % 5 === 0 ? (Math.exp(lo + (hi - lo) * i / bins)).toFixed(1) + '×' : '', c: pal.cpu })), pal, { max: Math.max(...counts) * 1.1 });
  }
  function p3ShareData() {
    const a = D.opsRaw.agg.cpu_gate;
    return [['P1', a.p1.base_total_cycles], ['P2', a.p2.base_total_cycles], ['P3', a.p3.base_total_cycles]];
  }

  const state = { sec: -1, theme: 0 };
  const draw = {
    wave: (t, pal) => wave(document.getElementById('waveCanvas'), t, pal),
    ant: (r, pal) => ant(document.getElementById('antCanvas'), r, pal),
    slack: pal => slack(document.getElementById('slackCanvas'), pal),
    power: pal => power(document.getElementById('powerCanvas'), pal),
    parity: pal => parity(document.getElementById('parityCanvas'), pal),
    factorial: pal => factorial(document.getElementById('factorialCanvas'), pal),
    dna: pal => dna(document.getElementById('dnaCanvas'), pal)
  };
  let palCache = null;
  return {
    palette() { return palCache || (palCache = CSS()); },
    invalidate() { palCache = null; },
    frame(time, sec, opt) {
      if (palCache == null) palCache = CSS();
      const p = palCache, c = id => document.getElementById(id);
      if (sec === 3) draw.wave(time, p);
      if (sec === 4) draw.ant(opt && opt.round != null ? opt.round : 0, p);
      if (sec === 5) draw.slack(p);
      if (sec === 6) draw.power(p);
      if (sec === 7) { draw.parity(p); draw.dna(p); }
      if (sec === 1) {
        const share = p3ShareData(), total = share.reduce((s, x) => s + x[1], 0);
        donut(c('p3ShareCanvas'), share.map(([n, v], i) => ({ l: n + ' ' + (v / 1e6).toFixed(2) + ' M', v, c: [p.gpu, p.hot, p.cpu][i], t: (v / total * 100).toFixed(1) + '%' })), (share[2][1] / total * 100).toFixed(1) + '%', 'P3 share · gate cycles', p);
        const h = D.problem.hotspots.slice(0, 8);
        const nm = { student_mini_execute: 'execute', __mulsf3: '__mulsf3', course_int32_scale_to_q5_11: 'Q5.11 scale', course_q22_requantize_int8: 'Q22 requant', __gtsf2: '__gtsf2', __udivdi3: '__udivdi3', __umoddi3: '__umoddi3', __ltsf2: '__ltsf2' };
        hbars(c('hotspotCanvas'), h.map((d, i) => ({ l: nm[d.name] || d.name, v: d.pct, c: [p.hot, p.gpu, p.cpu, p.mint, p.gold, p.dim][i % 6], t: d.pct.toFixed(2) + '%' })), p, { L: 128, R: 56 });
        const a0 = D.opsRaw.dna.a0, a4 = D.opsRaw.dna.a4, cats = ['soft_fp_lut', 'dot16_mmio', 'stall_bubble', 'int_alu', 'load_store'];
        grouped(c('dnaCompareCanvas'), ['soft fp', 'dot16', 'stall', 'ALU', 'L/S'], [
          { name: 'A0', c: p.gpu, vals: cats.map(k => a0[k]) }, { name: 'A4', c: p.cpu, vals: cats.map(k => a4[k]) }
        ], p);
      } else if (sec === 2) {
        const f = D.opsRaw.factorial;
        vbars(c('factCanvas'), f.map((d, i) => ({ v: d.total / 1e6, l: d.label.replace(/\s*\(.*\)/, ''), c: i === f.length - 1 ? p.hot : (i % 2 ? p.gpu : p.cpu), t: (d.total / 1e6).toFixed(1) })), p, { max: 36, labels: true });
        const pick = ['A0', 'A3', 'A4'].map(k => f.find(d => d.label.startsWith(k))).filter(Boolean);
        vbars(c('ablationCanvas'), pick.map(d => ({ v: d.p3 / 1e6, l: d.label.replace(/\s*\(.*\)/, ''), c: d.label.startsWith('A4') ? p.hot : p.cpu, t: (d.p3 / 1e6).toFixed(2) + 'M' })), p, { max: 27, labels: true });
        donut(c('areaRoiCanvas'), [{ l: 'p3_dot4 79,516', v: 79516, c: p.hot, t: '8.02%' }, { l: 'other logic 911,484', v: 911484, c: p.cpu, t: '91.98%' }], '8.02%', 'of effective logic', p);
      } else if (sec === 3) {
        const a = D.opsRaw.agg.cpu_gate;
        vbars(c('speedupCanvas'), [{ l: 'ALL', v: a.all.geomean_speedup, c: p.cpu, t: a.all.geomean_speedup.toFixed(3) }, { l: 'P1', v: a.p1.geomean_speedup, c: p.mint, t: a.p1.geomean_speedup.toFixed(3) }, { l: 'P2', v: a.p2.geomean_speedup, c: p.gpu, t: a.p2.geomean_speedup.toFixed(3) }, { l: 'P3', v: a.p3.geomean_speedup, c: p.hot, t: a.p3.geomean_speedup.toFixed(3) }], p, { labels: true, max: 6.2 });
        grouped(c('p3CyclesCanvas'), ['ALL', 'P3'], [{ name: 'base', c: p.gpu, vals: [a.all.base_total_cycles / 1e6, a.p3.base_total_cycles / 1e6] }, { name: 'v5', c: p.cpu, vals: [a.all.cand_total_cycles / 1e6, a.p3.cand_total_cycles / 1e6] }], p, { log: false });
        const n = D.problem.nano;
        vbars(c('nanoCanvas'), [{ l: 'E2E geo', v: n.e2e_geomean, c: p.cpu, t: n.e2e_geomean.toFixed(3) }, { l: 'E2E total', v: n.e2e_total, c: p.mint, t: n.e2e_total.toFixed(3) }, { l: 'MoE-FFN', v: n.moe_ffn, c: p.hot, t: n.moe_ffn.toFixed(2) }], p, { labels: true, max: 8 });
      } else if (sec === 4) {
        donut(c('wireDonut'), [{ l: 'met1 3.171 m', v: 3.1708, c: p.cpu, t: '47.0%' }, { l: 'met2 2.766 m', v: 2.766, c: p.mint, t: '41.0%' }, { l: 'met3 0.523 m', v: .5225, c: p.gpu, t: '7.7%' }, { l: 'met4 0.285 m', v: .2855, c: p.gold, t: '4.2%' }, { l: 'met5 0.006 m', v: .0063, c: p.hot, t: '0.1%' }], '6.75', 'wire length / m', p);
        hbars(c('scaleCanvas'), [{ l: 'CPU wire', v: 6.75, c: p.cpu, t: '6.75 m' }, { l: 'GPU wire', v: 49.86, c: p.gpu, t: '49.86 m' }, { l: 'CPU vias', v: 562107, c: p.cpu, t: '0.56 M' }, { l: 'GPU vias', v: 4225563, c: p.gpu, t: '4.23 M' }, { l: 'CPU pins', v: 321, c: p.cpu, t: '321' }, { l: 'GPU pins', v: 2366, c: p.gpu, t: '2,366' }], p, { L: 96, R: 60, log: true });
      } else if (sec === 5) {
        const cs = D.sta.cpu.corners || [];
        vbars(c('cornerCanvas'), cs.map(k => ({ v: k.fmax_mhz, l: k.corner.split('_')[0], c: k.meets_100mhz ? p.cpu : p.hot, t: String(k.fmax_mhz) })), p, { line: 100, labels: true, max: 130 });
        donut(c('pathDonut'), [{ l: 'launch 3.26', v: 3.26, c: p.cpu, t: '3.26 ns' }, { l: 'logic 4.26', v: 4.26, c: p.gpu, t: '4.26 ns' }, { l: 'buffer 3.57', v: 3.57, c: p.hot, t: '3.57 ns' }, { l: 'wire 0.80', v: .80, c: p.mint, t: '0.80 ns' }, { l: 'clk→Q 0.35', v: .35, c: p.gold, t: '0.35 ns' }], '12.27', 'ns arrival', p);
      } else if (sec === 6) {
        donut(c('moduleCanvas'), [{ l: 'clock tree', v: 176.2, c: p.cpu, t: '89.9%' }, { l: 'comb / logic', v: 18.139, c: p.gpu, t: '9.3%' }, { l: 'periph / DMA', v: .878, c: p.mint, t: '0.45%' }, { l: 'VexRiscv', v: .712, c: p.hot, t: '0.36%' }], '195.93', 'mW SAIF', p);
        vbars(c('energyCanvas'), [{ l: 'CPU base', v: D.power.fom.cpu_base_gate.energy_mj, c: p.cpu, t: '22.11' }, { l: 'CPU v5', v: D.power.fom.cpu_cand_gate.energy_mj, c: p.mint, t: '19.70' }, { l: 'GPU', v: D.power.fom.gpu_signoff.energy_mj, c: p.gpu, t: '242.59' }], p, { labels: true, max: 270 });
        grouped(c('vectorlessCanvas'), ['CPU base', 'CPU v5', 'GPU'], [{ name: 'Vectorless', c: p.cpu, vals: [163.0, 189.0, 1381.48] }, { name: '30-SAIF', c: p.gpu, vals: [181.704, 195.933, 1304.979] }], p, { log: true });
      } else if (sec === 7) {
        histSpeed(c('speedHistCanvas'), p);
        donut(c('passCanvas'), [{ l: 'CPU 4,000', v: 4000, c: p.cpu, t: '4,000' }, { l: 'GPU Base 2,000', v: 2000, c: p.gpu, t: '2,000' }, { l: 'GPU Opt RTL 1,000', v: 1000, c: p.mint, t: '1,000' }, { l: 'GPU Opt Gate 1,000', v: 1000, c: p.hot, t: '1,000' }], '8,000', 'checks · 0 mismatch', p);
      } else if (sec === 8) {
        const g = gitData();
        vbars(c('dayCanvas'), g.dayCounts.map((v, i) => ({ v, l: i % 5 === 0 ? String(i + 1) : '', c: p.cpu })), p, { max: Math.max(...g.dayCounts) * 1.1 });
        const names = { 0: 'main', 1: 'review', '-1': 'vortex', 2: 'backup' }, cols = { 0: 'cpu', 1: 'gpu', '-1': 'hot', 2: 'gold' };
        donut(c('branchCanvas'), Object.keys(g.laneCounts).map(k => ({ l: names[k] || ('lane ' + k), v: g.laneCounts[k], c: p[cols[k] || 'dim'], t: String(g.laneCounts[k]) })), '91', 'commits', p);
        const top = [...D.git.commits].sort((a, b) => b.churn - a.churn).slice(0, 8);
        hbars(c('churnCanvas'), top.map(x => ({ l: (x.s || '').replace(/^[a-z]+:\s*/i, '').slice(0, 20), v: x.churn, c: x.lane === 0 ? p.cpu : (x.lane === -1 ? p.hot : p.gpu), t: x.churn >= 1e6 ? (x.churn / 1e6).toFixed(2) + 'M' : (x.churn / 1000).toFixed(1) + 'k' })), p, { L: 168, R: 54 });
      } else if (sec === 10) {
        const s = D.commercial.sta;
        grouped(c('ptCanvas'), ['CPU setup', 'CPU hold', 'GPU setup', 'GPU hold'], [{ name: 'OpenSTA', c: p.cpu, vals: [s.cpu_open.setup_wns_ns, s.cpu_open.hold_wns_ns, s.gpu_open.setup_wns_ns, s.gpu_open.hold_wns_ns] }, { name: 'PrimeTime', c: p.gpu, vals: [s.cpu_pt.setup_wns_ns, s.cpu_pt.hold_wns_ns, s.gpu_pt.setup_wns_ns, s.gpu_pt.hold_wns_ns] }], p);
        const mp = s.matched_paths || [];
        scatterChart(c('corrCanvas'), mp.map(q => ({ x: q.opensta_ns, y: q.pt_ns, c: q.chip === 'CPU' ? p.cpu : p.gpu })), p);
        vbars(c('lecCanvas'), [{ l: 'Formality', v: D.commercial.formality.passing_total, c: p.cpu, t: '17,257' }, { l: 'Conformal', v: D.commercial.conformal.equivalent_total, c: p.gpu, t: '16,327' }], p, { labels: true, max: 20000 });
      } else if (sec === 11) {
        const w = D.cost.wafer;
        vbars(c('waferCanvas'), [{ l: 'CPU G', v: w.cpu_gross_dpw, c: p.cpu, t: String(w.cpu_gross_dpw) }, { l: 'CPU good', v: w.cpu_good_dpw, c: p.mint, t: String(w.cpu_good_dpw) }, { l: 'GPU G', v: w.gpu_gross_dpw, c: p.gpu, t: String(w.gpu_gross_dpw) }, { l: 'GPU good', v: w.gpu_good_dpw, c: p.hot, t: String(w.gpu_good_dpw) }], p, { max: 1250, labels: true });
        const sw = D.cost.sweep;
        lineChart(c('sweepCanvas'), sw.map(q => q.d0), [{ name: 'CPU', c: p.cpu, vals: sw.map(q => q.cpu) }, { name: 'GPU', c: p.gpu, vals: sw.map(q => q.gpu) }], p);
        vbars(c('costCanvas'), [{ l: 'CPU base', v: w.tok_per_s_per_unit_die_cost_cpu_base, c: p.cpu, t: w.tok_per_s_per_unit_die_cost_cpu_base.toFixed(1) }, { l: 'CPU v5', v: w.tok_per_s_per_unit_die_cost_cpu_v5, c: p.mint, t: w.tok_per_s_per_unit_die_cost_cpu_v5.toFixed(1) }, { l: 'GPU', v: w.tok_per_s_per_unit_die_cost_gpu, c: p.gpu, t: w.tok_per_s_per_unit_die_cost_gpu.toFixed(1) }], p, { max: 120, labels: true });
        const b = D.cost.battery, names = ['cr2032', 'watch_300', 'wearable_500'];
        grouped(c('batteryCanvas'), ['CR2032', 'watch 300', 'wearable 500'], [{ name: 'CPU v5', c: p.cpu, vals: names.map(k => b[k].platforms.cpu_cand_gate.total_k_queries) }, { name: 'GPU', c: p.gpu, vals: names.map(k => b[k].platforms.gpu_signoff.total_k_queries) }], p);
      }
      state.sec = sec;
    },
    resize() { palCache = null; }
  };
})();
