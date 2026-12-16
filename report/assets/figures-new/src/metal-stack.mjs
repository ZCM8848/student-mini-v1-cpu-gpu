import {
  C, F, text, rich, rect, line, circle, poly, path, mix, tint, shade, arrow, arrowHead, dot, wrapSvg, esc,
} from './lib.mjs';

export function buildMetalStack(opts) {
  const W = 1800, H = 1125;
  const clean = !!(opts && opts.clean);
  const dy = clean ? 150 : 0;
  const Hc = clean ? 972 : H;
  const ox = 740, oy = 402, s = 34, ky = 0.5, X = 11;
  const P = (x, y, z) => [ox + (x - y) * s, oy + (x + y) * s * ky - z];

  const layers = [
    { id: 'substrate', z0: -104, z1: 0, ymax: 13.6, face: '#DED2BE', right: '#CFC0A8', top: C.substrateTop, stroke: '#3D3A34',
      pattern: (p, ymax, zt) => {
        let g = '';
        // n-well strip on the exposed substrate terrace (x 4.7..10.6, y 12.25..13.45)
        const nw = [p(4.8, 12.36, zt), p(10.55, 12.36, zt), p(10.55, 13.42, zt), p(4.8, 13.42, zt)];
        g += poly(nw, { fill: '#E8DAC1', stroke: C.gold, sw: 1.3, opacity: 0.95 });
        for (let k = 0; k < 7; k++) {
          const xx = 5.05 + k * 0.82;
          g += line(...p(xx, 12.46, zt), ...p(xx + 0.28, 13.30, zt), { stroke: C.gold, sw: 1.2, opacity: 0.55 });
        }
        return g;
      } },
    { id: 'diffusion', z0: 0, z1: 8, ymax: 12.25, face: '#8DB7B2', right: '#75A09B', top: '#D3E4E1', stroke: '#2C6864',
      pattern: (p, ymax, zt) => {
        let g = '';
        const segs = [[0.35, 1.55], [1.9, 3.05], [3.4, 4.55], [5.0, 6.15], [6.55, 7.7], [8.1, 9.25], [9.6, 10.65]];
        segs.forEach(([a, b], i) => {
          g += poly([p(a, 11.02, zt), p(b, 11.02, zt), p(b, 12.08, zt), p(a, 12.08, zt)], { fill: '#A3C9C5', stroke: '#2E7570', sw: 1.1 });
          const cx = (a + b) / 2;
          const c = p(cx, 11.55, zt);
          g += poly([[c[0], c[1] - 4.5], [c[0] + 5, c[1]], [c[0], c[1] + 4.5], [c[0] - 5, c[1]]], { fill: C.contact, stroke: '#1E262C', sw: 0.8 });
          if (i % 2 === 0) g += line(...p(a + 0.12, 11.28, zt), ...p(b - 0.12, 11.28, zt), { stroke: '#F4FAF8', sw: 1.1, opacity: 0.75 });
        });
        return g;
      } },
    { id: 'poly', z0: 8, z1: 24, ymax: 10.9, face: '#C4755F', right: '#A65743', top: '#EFD6CC', stroke: '#7A3222',
      pattern: (p, ymax, zt) => {
        let g = '';
        const fingers = [0.55, 0.83, 2.0, 2.28, 3.45, 3.73, 4.9, 5.18, 6.35, 6.63, 7.8, 8.08, 9.25, 9.53, 10.42];
        fingers.forEach((xx, i) => {
          const w = i === fingers.length - 1 ? 0.09 : 0.115;
          g += poly([p(xx - w, 0.12, zt), p(xx + w, 0.12, zt), p(xx + w, ymax - 0.1, zt), p(xx - w, ymax - 0.1, zt)], { fill: C.rustLight, stroke: '#8E3A27', sw: 0.9 });
        });
        // small gate contact landing on the exposed terrace
        const c = p(4.35, 10.1, zt);
        g += poly([[c[0], c[1] - 5], [c[0] + 5.5, c[1]], [c[0], c[1] + 5], [c[0] - 5.5, c[1]]], { fill: C.contact, stroke: '#241D1B', sw: 0.8 });
        return g;
      } },
    { id: 'li1', z0: 24, z1: 36, ymax: 9.55, face: '#87988C', right: '#708276', top: '#DEE5DF', stroke: '#4C5B50',
      pattern: (p, ymax, zt) => {
        let g = '';
        const seg = (x1, y1, x2, y2, w) => poly([p(x1, y1 - w, zt), p(x2, y1 - w, zt), p(x2, y2 + w, zt), p(x1, y2 + w, zt)], { fill: '#99AA9E', stroke: C.sageDark, sw: 1.0 });
        const segY = (x1, y1, x2, y2, w) => poly([p(x1 - w, y1, zt), p(x1 + w, y1, zt), p(x2 + w, y2, zt), p(x2 - w, y2, zt)], { fill: '#99AA9E', stroke: C.sageDark, sw: 1.0 });
        g += seg(0.6, 8.72, 2.5, 8.72, 0.07);
        g += seg(2.9, 8.98, 4.75, 8.98, 0.07);
        g += seg(5.35, 8.72, 7.35, 8.72, 0.07);
        g += seg(7.9, 9.0, 9.65, 9.0, 0.07);
        g += segY(2.7, 8.35, 2.7, 8.95, 0.065);
        g += segY(5.15, 8.62, 5.15, 9.38, 0.065);
        g += segY(7.65, 8.34, 7.65, 9.1, 0.065);
        g += segY(10.0, 8.7, 10.0, 9.38, 0.065);
        [[0.86, 8.72], [4.45, 8.98], [6.95, 8.72], [5.15, 9.3], [9.4, 9.0]].forEach(([a, b]) => {
          const c = p(a, b, zt);
          g += poly([[c[0], c[1] - 4.2], [c[0] + 4.8, c[1]], [c[0], c[1] + 4.2], [c[0] - 4.8, c[1]]], { fill: C.contact, stroke: '#1E262C', sw: 0.8 });
        });
        return g;
      } },
    { id: 'met1', z0: 36, z1: 54, ymax: 8.2, face: '#B74B33', right: '#973A27', top: '#F0D4CA', stroke: '#782E1E',
      pattern: (p, ymax, zt) => {
        let g = '';
        [[7.14, 0.24, 10.72, 0.07], [7.52, 0.2, 10.8, 0.06], [7.9, 0.25, 10.64, 0.07]].forEach(([yy, xa, xb, w]) => {
          g += poly([p(xa, yy - w, zt), p(xb, yy - w, zt), p(xb, yy + w, zt), p(xa, yy + w, zt)], { fill: '#C26A53', stroke: '#8A3826', sw: 0.9 });
        });
        // short orthogonal jumpers
        [[2.15, 7.02, 7.28], [5.5, 7.4, 7.66], [8.65, 7.6, 7.98]].forEach(([xx, ya, yb]) => {
          g += poly([p(xx - 0.06, ya, zt), p(xx + 0.06, ya, zt), p(xx + 0.06, yb, zt), p(xx - 0.06, yb, zt)], { fill: '#A9432D', stroke: '#7E3120', sw: 0.9 });
        });
        [[1.4, 7.14], [3.65, 7.52], [6.85, 7.9], [9.45, 7.52]].forEach(([a, b]) => {
          const c = p(a, b, zt);
          g += poly([[c[0], c[1] - 4.6], [c[0] + 5.2, c[1]], [c[0], c[1] + 4.6], [c[0] - 5.2, c[1]]], { fill: '#F5E7E1', stroke: '#8A3826', sw: 1.0 });
        });
        return g;
      } },
    { id: 'met2', z0: 54, z1: 72, ymax: 6.85, face: '#405D75', right: '#30485C', top: '#D9E3EA', stroke: '#263C4D',
      pattern: (p, ymax, zt) => {
        let g = '';
        [0.72, 1.92, 3.12, 4.32, 5.52, 6.72, 7.92, 9.12, 10.32].forEach((xx) => {
          g += poly([p(xx - 0.075, 0.12, zt), p(xx + 0.075, 0.12, zt), p(xx + 0.075, 6.5, zt), p(xx - 0.075, 6.5, zt)], { fill: '#5B7A93', stroke: C.blueDark, sw: 0.9 });
        });
        [[1.92, 5.64], [5.52, 5.95], [9.12, 5.72]].forEach(([a, b]) => {
          const c = p(a, b, zt);
          g += poly([[c[0] - 5, c[1] - 3.2], [c[0] + 5, c[1] + 3.2], [c[0] + 5, c[1] - 3.2], [c[0] - 5, c[1] + 3.2]], { fill: '#F2F6F8', stroke: C.blue, sw: 0.9 });
        });
        return g;
      } },
    { id: 'met3', z0: 72, z1: 102, ymax: 5.5, face: '#0F6662', right: '#0B4F4C', top: '#D2E4E1', stroke: '#07413E',
      pattern: (p, ymax, zt) => {
        let g = '';
        [[4.4, 0.25, 10.72, 0.09], [4.82, 0.3, 10.66, 0.075], [5.23, 0.2, 10.78, 0.09]].forEach(([yy, xa, xb, w]) => {
          g += poly([p(xa, yy - w, zt), p(xb, yy - w, zt), p(xb, yy + w, zt), p(xa, yy + w, zt)], { fill: '#2C807B', stroke: C.tealDark, sw: 0.9 });
        });
        [[2.9, 4.31, 4.52], [6.3, 4.72, 4.94], [8.9, 5.12, 5.34]].forEach(([xx, ya, yb]) => {
          g += poly([p(xx - 0.075, ya, zt), p(xx + 0.075, ya, zt), p(xx + 0.075, yb, zt), p(xx - 0.075, yb, zt)], { fill: '#0D5B57', stroke: '#063C39', sw: 0.9 });
        });
        [[4.8, 4.4], [8.4, 4.82], [2.0, 4.82]].forEach(([a, b]) => {
          const c = p(a, b, zt);
          g += poly([[c[0] - 5, c[1] - 3], [c[0] + 5, c[1] + 3], [c[0] + 5, c[1] - 3], [c[0] - 5, c[1] + 3]], { fill: '#EAF4F2', stroke: C.teal, sw: 0.9 });
        });
        return g;
      } },
    { id: 'met4', z0: 102, z1: 132, ymax: 4.15, face: '#7A5F46', right: '#604A35', top: '#EAE0D4', stroke: '#4A3726',
      pattern: (p, ymax, zt) => {
        let g = '';
        [0.98, 2.28, 3.58, 4.88, 6.18, 7.48, 8.78, 10.08].forEach((xx) => {
          g += poly([p(xx - 0.085, 0.12, zt), p(xx + 0.085, 0.12, zt), p(xx + 0.085, 3.86, zt), p(xx - 0.085, 3.86, zt)], { fill: '#96795F', stroke: C.umberDark, sw: 0.9 });
        });
        [[3.58, 2.9], [7.48, 3.0], [10.08, 2.95]].forEach(([a, b]) => {
          const c = p(a, b, zt);
          g += poly([[c[0] - 5.4, c[1] - 3], [c[0] + 5.4, c[1] + 3], [c[0] + 5.4, c[1] - 3], [c[0] - 5.4, c[1] + 3]], { fill: '#F6EFE6', stroke: C.umber, sw: 0.9 });
        });
        return g;
      } },
    { id: 'met5', z0: 132, z1: 178, ymax: 2.8, face: C.gold, right: '#9C7134', top: '#F1E2C8', stroke: '#73501F',
      pattern: (p, ymax, zt) => {
        let g = '';
        const hline = (yy, xa, xb, w, fill, stroke, sw) => poly([p(xa, yy - w, zt), p(xb, yy - w, zt), p(xb, yy + w, zt), p(xa, yy + w, zt)], { fill: fill, stroke: stroke, sw: sw || 1 });
        hline(0.38, 0.65, 8.15, 0.10, '#D4B27C', '#8A652E', 1);
        hline(2.42, 0.35, 6.55, 0.10, '#D4B27C', '#8A652E', 1);
        hline(1.82, 1.25, 9.65, 0.11, '#CFA76B', '#825C27', 1);
        // long upper-metal signal line: hero
        hline(1.05, 3.45, 10.55, 0.13, '#A67330', '#6C4A1D', 1.2);
        // terminal pads
        [[3.45, 1.05], [10.55, 1.05]].forEach(([a, b]) => {
          g += poly([p(a - 0.32, b - 0.32, zt), p(a + 0.32, b - 0.32, zt), p(a + 0.32, b + 0.32, zt), p(a - 0.32, b + 0.32, zt)], { fill: '#B9853F', stroke: '#6C4A1D', sw: 1.2 });
          g += poly([p(a - 0.16, b - 0.16, zt), p(a + 0.16, b - 0.16, zt), p(a + 0.16, b + 0.16, zt), p(a - 0.16, b + 0.16, zt)], { fill: '#8F6129', stroke: '#6C4A1D', sw: 0.8 });
        });
        // highlight along the top of the long line
        g += line(...p(3.8, 0.98, zt), ...p(10.2, 0.98, zt), { stroke: '#E8CB98', sw: 1.7, opacity: 0.9 });
        // small grain ticks on neighbouring lines
        for (let k = 0; k < 9; k++) g += line(...p(4.1 + k * 0.62, 1.82, zt), ...p(4.28 + k * 0.62, 1.82, zt), { stroke: '#F0DCB8', sw: 1.2, opacity: 0.55 });
        return g;
      } },
  ];

  // ---------- defs ----------
  let defs = [
    '<pattern id="plugHatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#37424B"/><line x1="0" y1="0" x2="0" y2="7" stroke="#5C6973" stroke-width="2"/></pattern>',
    '<pattern id="glassHatch" width="13" height="13" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="13" stroke="#FFFFFF" stroke-width="2.2" opacity="0.8"/></pattern>',
    '<pattern id="subHatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="10" stroke="#B8A98F" stroke-width="1.1" opacity="0.55"/></pattern>',
    '<linearGradient id="panelBg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBF7EE"/><stop offset="1" stop-color="#F7F0E4"/></linearGradient>',
  ].join('\n');

  // clip paths for the top face of every layer
  layers.forEach((L) => {
    const A = P(0, 0, L.z1), B = P(X, 0, L.z1), Cc = P(X, L.ymax, L.z1), D = P(0, L.ymax, L.z1);
    const pts = [A, B, Cc, D].map((q) => q[0].toFixed(2) + ',' + q[1].toFixed(2)).join(' ');
    defs += '<clipPath id="clip-' + L.id + '"><polygon points="' + pts + '"/></clipPath>\n';
  });
  // passivation clip
  const pv = { x: 3.55, y: 2.8, z0: 178, z1: 188 };
  {
    const A = P(0, 0, pv.z1), B = P(pv.x, 0, pv.z1), Cc = P(pv.x, pv.y, pv.z1), D = P(0, pv.y, pv.z1);
    const pts = [A, B, Cc, D].map((q) => q[0].toFixed(2) + ',' + q[1].toFixed(2)).join(' ');
    defs += '<clipPath id="clip-pass"><polygon points="' + pts + '"/></clipPath>\n';
  }

  let body = '';
  if (!clean) {
    body += rect(0, 0, W, H, { fill: C.paper });
    body += text(64, 56, '两颗芯片，一种答案 · SKY130HD INTERCONNECT STACK', { size: 21, weight: 700, fill: C.rust, spacing: 2.1, family: F.zh });
    body += text(60, 124, '硅片之上：五层金属的堆叠', { size: 58, weight: 700, fill: C.ink });
    body += text(64, 162, '从 p 衬底到钝化层：五层金属（met1–met5）与一层本地互连（li1），把晶体管接成系统。', { size: 25, fill: C.ink2 });
    body += text(64, 191, '纵向厚度仅作定性示意，不按比例。', { size: 24, fill: C.muted });
  }

  // ---------- isometric terraced stack ----------
  const iso = [];
  layers.forEach((L) => {
    const A = P(0, 0, L.z1), B = P(X, 0, L.z1), Cc = P(X, L.ymax, L.z1), D = P(0, L.ymax, L.z1);
    const Db = P(0, L.ymax, L.z0), Cb = P(X, L.ymax, L.z0), Bb = P(X, 0, L.z0);
    iso.push(poly([Db, Cb, Cc, D], { fill: L.face, stroke: L.stroke, sw: 1.2 }));
    iso.push(poly([Bb, Cb, Cc, B], { fill: L.right, stroke: L.stroke, sw: 1.2 }));
    iso.push(poly([A, D, Cc, B], { fill: L.top, stroke: L.stroke, sw: 1.2 }));
    iso.push('<g clip-path="url(#clip-' + L.id + ')">' + L.pattern(P, L.ymax, L.z1) + '</g>');
    iso.push(poly([A, D, Cc, B], { fill: 'none', stroke: L.stroke, sw: 1.15, opacity: 0.7 }));
    // crisp top edge highlights
    iso.push(line(A[0], A[1], D[0], D[1], { stroke: '#FFFFFF', sw: 1.2, opacity: 0.35, cap: 'butt' }));
    // substrate hatch on the big front face
    if (L.id === 'substrate') {
      const hp = [];
      for (let k = 0; k < 15; k++) {
        const xb = 0.35 + k * 0.76;
        if (xb > X - 0.2) break;
        hp.push(line(...P(xb, L.ymax, -8), ...P(xb - 0.35, L.ymax, -88), { stroke: '#B5A58C', sw: 1.2, opacity: 0.55 }));
      }
      iso.push(hp.join(''));
    }
  });
  // substrate "p-sub / n-well" tiny in-face marker: a dashed line hinting at the well edge on the exposed strip
  {
    const a = P(0.3, 13.02, 0), b = P(0.3, 13.02, 0);
  }
  // passivation patch (cut away except back-left corner)
  {
    const A = P(0, 0, pv.z1), B = P(pv.x, 0, pv.z1), Cc = P(pv.x, pv.y, pv.z1), D = P(0, pv.y, pv.z1);
    const Db = P(0, pv.y, pv.z0), Cb = P(pv.x, pv.y, pv.z0), Bb = P(pv.x, 0, pv.z0);
    iso.push(poly([Db, Cb, Cc, D], { fill: C.glass, stroke: C.glassStroke, sw: 1.4, opacity: 0.8 }));
    iso.push(poly([Bb, Cb, Cc, B], { fill: shade(C.glass, -0.16), stroke: C.glassStroke, sw: 1.4, opacity: 0.82 }));
    iso.push(poly([A, D, Cc, B], { fill: C.glass, stroke: C.glassStroke, sw: 1.4, opacity: 0.55 }));
    iso.push('<g clip-path="url(#clip-pass)" opacity="0.85">' + poly([A, D, Cc, B], { fill: 'url(#glassHatch)', stroke: 'none' }) + '</g>');
    iso.push(poly([A, D, Cc, B], { fill: 'none', stroke: C.glassStroke, sw: 1.5 }));
    // tiny gold corner tick where the passivation opens
    iso.push(line(Cc[0], Cc[1] + 2, Cc[0] - 28, Cc[1] + 2, { stroke: C.goldDark, sw: 1.4, dash: [5, 4], opacity: 0.75 }));
  }
  body += iso.join('\n');

  // Highlight around the hero met5 line start and target ring
  const targetLine = P(7.35, 1.05, 178);
  const targetPatch = P(1.7, 1.2, 188);

  // ---------- left layer labels ----------
  const labelDefs = [
    { id: 'met5', name: '顶层金属', zh: '顶层金属', y: 294.6, x: 644.8, color: C.gold, note: null },
    { id: 'met4', name: '金属 4', zh: '金属 4', y: 355.55, x: 598.9, color: C.umber },
    { id: 'met3', name: '金属 3', zh: '金属 3', y: 408.5, x: 553.0, color: C.teal },
    { id: 'met2', name: '金属 2', zh: '金属 2', y: 455.45, x: 507.1, color: C.blue },
    { id: 'met1', name: '金属 1', zh: '金属 1', y: 496.4, x: 461.2, color: C.rust },
    { id: 'li1', name: '本地互连', zh: '本地互连', y: 534.35, x: 415.3, color: C.sage },
    { id: 'poly', name: '多晶硅栅', zh: '多晶硅栅', y: 571.3, x: 369.4, color: C.rustLight },
    { id: 'diffusion', name: '有源区', zh: '有源区', y: 606.25, x: 323.5, color: C.tealLight },
  ];
  const lab = [];
  labelDefs.forEach((d) => {
    const lx = 262;
    lab.push(line(lx, d.y, d.x - 6, d.y, { stroke: '#8F8778', sw: 1.4 }));
    lab.push(dot(d.x - 3, d.y, 3.2, d.color, C.paper));
    lab.push(rect(54, d.y - 15, 12, 18, { fill: d.color, stroke: shade(d.color, -0.28), sw: 0.8, rx: 2 }));
    lab.push(rich(76, d.y, [
      { t: d.id, family: F.mono, size: 23, weight: 700, fill: C.ink },
      { t: '  ' + d.zh, family: F.zh, size: 23, weight: 600, fill: C.ink2 },
    ], { size: 23 }));
  });
  // substrate two-line label
  const subY = 685.2, subX = 277.6;
  lab.push(line(262, subY, subX - 6, subY, { stroke: '#8F8778', sw: 1.4 }));
  lab.push(dot(subX - 3, subY, 3.2, C.substrateDark, C.paper));
  lab.push(rect(54, subY - 22, 12, 18, { fill: '#D6C7AE', stroke: '#9A8A70', sw: 0.8, rx: 2 }));
  lab.push(rich(76, subY - 6, [
    { t: 'p-sub', family: F.mono, size: 23, weight: 700, fill: C.ink },
    { t: '  硅衬底', family: F.zh, size: 22, weight: 600, fill: C.ink2 },
  ], { size: 22 }));
  lab.push(rich(76, subY + 20, [
    { t: 'n-well', family: F.mono, size: 22, weight: 700, fill: C.ink },
    { t: '  阱区', family: F.zh, size: 22, weight: 600, fill: C.ink2 },
  ], { size: 22 }));
  body += lab.join('\n');

  // ---------- callouts on the iso block ----------
  // passivation
  body += rich(640, 244, [
    { t: 'passivation', family: F.mono, size: 23, weight: 700, fill: C.glassStroke },
    { t: '  钝化层', family: F.zh, size: 23, weight: 600, fill: C.ink2 },
  ], { size: 23, anchor: 'end' });
  body += text(640, 270, '（局部揭开）', { size: 21, fill: C.muted, anchor: 'end' });
  body += path('M 648 252 C 676 250, 682 240, 690 231', { stroke: C.glassStroke, sw: 1.5 });
  body += dot(690, 230, 3.2, C.glassStroke, C.paper);
  // long met5 line callout
  body += text(1118, 262, '长上层金属线 · met5', { size: 26, weight: 700, fill: C.goldDark, anchor: 'end' });
  body += text(1118, 289, '起点连接通孔栈（见右图）', { size: 21, fill: C.ink2, anchor: 'end' });
  body += path('M 900 280 C 910 318, 926 342, 946 362', { stroke: C.goldDark, sw: 1.5 });
  body += dot(946, 362, 3.6, C.goldDark, C.paper);

  // ---------- inset panel ----------
  const px = 1148, py = 196, pw = 596, ph = 816;
  body += rect(px + 2, py + 4, pw, ph, { fill: '#E7DCC9', opacity: 0.35, rx: 12 });
  body += rect(px, py, pw, ph, { fill: 'url(#panelBg)', stroke: C.rule, sw: 1.4, rx: 12 });
  body += text(1172, 228, '通孔栈 · VIA STACK', { size: 21, weight: 700, fill: C.teal, spacing: 1.2 });
  body += text(1720, 228, 'met5 → poly gate（示意）', { size: 18, fill: C.muted, anchor: 'end', family: F.mono });
  body += line(1172, 242, 1720, 242, { stroke: C.rule, sw: 1.2, cap: 'butt' });

  const ins = [];
  // substrate block
  ins.push(rect(1184, 660, 364, 100, { fill: C.substrate, stroke: C.ink, sw: 1.3, rx: 2 }));
  ins.push(rect(1184, 660, 364, 100, { fill: 'url(#subHatch)', stroke: 'none', opacity: 0.4, rx: 2 }));
  ins.push(rect(1184, 660, 364, 100, { fill: 'none', stroke: C.ink, sw: 1.3, rx: 2 }));
  // n+ pockets
  ins.push(rect(1202, 660, 26, 22, { fill: '#A6CBC7', stroke: C.teal, sw: 1.1 }));
  ins.push(rect(1292, 660, 48, 22, { fill: '#A6CBC7', stroke: C.teal, sw: 1.1 }));
  ins.push(line(1228, 661, 1292, 661, { stroke: C.tealDark, sw: 1.8, dash: [4, 3], cap: 'butt' }));
  // gate oxide
  ins.push(rect(1222, 654, 76, 6, { fill: '#D8AE60', stroke: '#7B5625', sw: 0.8 }));
  // poly gate + runner
  ins.push(rect(1228, 628, 216, 26, { fill: '#D49A86', stroke: C.rustDark, sw: 1.3, rx: 2 }));
  ins.push(rect(1228, 628, 64, 26, { fill: '#C98771', stroke: 'none' }));
  ins.push(rect(1228, 628, 216, 26, { fill: 'none', stroke: C.rustDark, sw: 1.3, rx: 2 }));
  ins.push(rect(1219, 644, 10, 10, { fill: '#E9DFD3', stroke: C.faint, sw: 0.8 }));
  ins.push(rect(1292, 644, 10, 10, { fill: '#E9DFD3', stroke: C.faint, sw: 0.8 }));
  ins.push(text(1236, 646, 'G', { size: 16, weight: 700, fill: C.ink, family: F.mono }));
  // licon
  ins.push(rect(1397, 598, 22, 30, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.2, rx: 2 }));
  // li1 pad
  ins.push(rect(1364, 580, 88, 18, { fill: C.sageLight, stroke: C.sageDark, sw: 1.2, rx: 2 }));
  // mcon
  ins.push(rect(1399, 548, 18, 32, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.2, rx: 2 }));
  // met1
  ins.push(rect(1352, 524, 112, 24, { fill: C.rust, stroke: C.rustDark, sw: 1.3, rx: 2 }));
  ins.push(line(1362, 530, 1454, 530, { stroke: '#E4B09F', sw: 1.4, opacity: 0.7 }));
  // via
  ins.push(rect(1396, 481, 24, 43, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.2, rx: 2 }));
  // met2
  ins.push(rect(1356, 457, 104, 24, { fill: C.blue, stroke: C.blueDark, sw: 1.3, rx: 2 }));
  ins.push(line(1366, 463, 1450, 463, { stroke: '#A7BECE', sw: 1.4, opacity: 0.65 }));
  // via2
  ins.push(rect(1396, 414, 24, 43, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.2, rx: 2 }));
  // met3
  ins.push(rect(1344, 389, 128, 25, { fill: C.teal, stroke: C.tealDark, sw: 1.3, rx: 2 }));
  ins.push(line(1354, 395, 1462, 395, { stroke: '#8CC1BC', sw: 1.4, opacity: 0.6 }));
  // via3
  ins.push(rect(1396, 346, 24, 43, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.2, rx: 2 }));
  // met4
  ins.push(rect(1352, 322, 112, 24, { fill: C.umber, stroke: C.umberDark, sw: 1.3, rx: 2 }));
  ins.push(line(1362, 328, 1454, 328, { stroke: '#D5C0A9', sw: 1.4, opacity: 0.55 }));
  // via4
  ins.push(rect(1394, 282, 28, 40, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.2, rx: 2 }));
  // met5 long line
  ins.push(rect(1170, 252, 378, 30, { fill: C.gold, stroke: C.rustDark, sw: 0, rx: 2 }));
  ins.push(rect(1170, 252, 378, 30, { fill: C.gold, stroke: C.goldDark, sw: 1.4, rx: 2 }));
  ins.push(line(1182, 259, 1540, 259, { stroke: '#F0D8AD', sw: 1.6, opacity: 0.8 }));
  ins.push(line(1182, 275, 1540, 275, { stroke: '#8E652B', sw: 1.2, opacity: 0.55 }));
  // landing highlight where via4 meets met5
  ins.push(rect(1388, 274, 40, 5, { fill: '#8E652B', opacity: 0.6, rx: 1 }));
  // labels inside substrate
  ins.push(text(1190, 706, 'n+ S/D', { size: 18, weight: 600, fill: C.tealDark, family: F.mono }));
  ins.push(text(1294, 706, 'n+ S/D', { size: 18, weight: 600, fill: C.tealDark, family: F.mono }));
  ins.push(text(1536, 746, 'p-substrate', { size: 20, weight: 600, fill: C.ink2, anchor: 'end', family: F.mono }));
  ins.push(text(1536, 724, 'channel', { size: 17, fill: C.muted, anchor: 'end', family: F.mono }));
  body += ins.join('\n');

  // inset left via labels
  const leftLabs = [
    ['via4', 302, 1394], ['via3', 367.5, 1396], ['via2', 435.5, 1396],
    ['via', 502.5, 1396], ['mcon', 564, 1399], ['licon', 613, 1397],
  ];
  leftLabs.forEach(([t, yy, xe]) => {
    body += line(1332, yy, xe - 6, yy, { stroke: '#8F8778', sw: 1.3 });
    body += dot(xe - 4, yy, 2.8, C.contact, C.paper);
    body += text(1324, yy + 8, t, { size: 23, weight: 700, fill: C.ink, anchor: 'end', family: F.mono });
  });
  // inset right layer labels
  const rightLabs = [
    ['met5', ' 顶层金属', 274, 1548, 267, C.goldDark],
    ['met4', '', 341, 1464, 334, C.umberDark],
    ['met3', '', 408, 1472, 401, C.tealDark],
    ['met2', '', 476, 1460, 469, C.blueDark],
    ['met1', '', 543, 1464, 536, C.rustDark],
    ['li1', ' 本地互连', 597, 1452, 589, C.sageDark],
    ['poly', ' 多晶硅栅', 650, 1448, 641, C.rustDark],
  ];
  rightLabs.forEach(([id, zh, ty, xe, yy, col]) => {
    body += line(1560, yy, xe + 8, yy, { stroke: '#8F8778', sw: 1.3 });
    body += dot(xe + 5, yy, 2.8, col, C.paper);
    if (zh) {
      body += rich(1574, ty, [
        { t: id, family: F.mono, size: 23, weight: 700, fill: C.ink },
        { t: zh, family: F.zh, size: 22, weight: 600, fill: C.ink2 },
      ], { size: 23 });
    } else {
      body += text(1574, ty, id, { size: 23, weight: 700, fill: C.ink, family: F.mono });
    }
  });
  // substrate right label
  body += line(1560, 732, 1552, 732, { stroke: '#8F8778', sw: 1.3 });
  body += dot(1552, 732, 2.8, C.substrateDark, C.paper);
  body += text(1574, 739, 'p-sub 衬底', { size: 23, weight: 700, fill: C.ink, family: F.mono });
  // gate hint inside the inset
  body += text(1260, 756, '栅极 / 沟道', { size: 17, fill: C.muted, anchor: 'middle' });

  // panel notes
  body += line(1172, 780, 1720, 780, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  body += text(1172, 806, '读法 · HOW TO READ', { size: 19, weight: 700, fill: C.teal, spacing: 1.8 });
  const notes = [
    '· 金属自下而上：met1 → met2 → met3 → met4 → met5。',
    '· via（met1–met2）、via2、via3、via4 连接相邻金属。',
    '· mcon：met1–li1；licon：li1–poly / diffusion。',
    '· 钝化层覆盖表面，只在焊盘开窗；此处局部揭开以露出内部。',
  ];
  notes.forEach((t, i) => { body += text(1172, 836 + i * 28, t, { size: 21, fill: C.ink2 }); });
  body += text(1172, 964, '纵向厚度为定性示意，不按比例。', { size: 22, weight: 600, fill: C.ink });
  body += text(1172, 990, 'Schematic — vertical scale qualitative, not to scale.', { size: 18, fill: C.muted, family: F.mono });

  // ---------- footer ----------
  body += line(56, 1038, 1744, 1038, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  body += text(56, 1066, '读法：本图为结构示意（schematic, not to scale），不对应具体版图或工艺截面。', { size: 20.5, fill: C.ink2 });
  body += text(56, 1092, '术语与层序：SkyWater SKY130 PDK — Layers Reference / Criteria & Assumptions（Process Stack Diagram）；sky130_fd_sc_hd 使用 li1、met1–met5、licon、mcon、via–via4。', { size: 20, fill: C.muted });
  if (!clean) body += text(1744, 1066, 'TECHNICAL PLATE · 01 / 03', { size: 18, weight: 700, fill: C.faint, anchor: 'end', family: F.mono, spacing: 1.2 });

  if (clean) return wrapSvg(W, Hc, defs, rect(0, 0, W, Hc, { fill: C.paper }) + '<g transform="translate(0,-' + dy + ')">' + body + '</g>');
  return wrapSvg(W, H, defs, body);
}

export function buildMetalStackClean() { return buildMetalStack({ clean: true }); }
