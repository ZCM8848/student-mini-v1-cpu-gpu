// Shared palette and SVG helpers for the figures-new plate set.
export const C = {
  paper: '#FCF9F2',
  paperDeep: '#F6EFE3',
  paperWarm: '#F1E8D9',
  panel: '#FAF5EA',
  panelAlt: '#F7F0E4',
  ink: '#20242A',
  ink2: '#444C53',
  muted: '#73736B',
  faint: '#9A968B',
  rule: '#D8CEBC',
  ruleStrong: '#BEB29E',
  rust: '#B74B33',
  rustDark: '#8A3826',
  rustLight: '#D9A08C',
  rustPale: '#F1D9CF',
  teal: '#0F6662',
  tealDark: '#0B4A47',
  tealLight: '#8FB9B4',
  tealPale: '#D9E8E5',
  gold: '#BD8B45',
  goldDark: '#87602A',
  goldLight: '#E2C694',
  goldPale: '#F3E7D1',
  blue: '#405D75',
  blueDark: '#2F475B',
  blueLight: '#9FB5C6',
  bluePale: '#DDE5EB',
  umber: '#7A5F46',
  umberDark: '#56412E',
  umberLight: '#BBA68E',
  umberPale: '#EBE1D5',
  sage: '#7C8B80',
  sageDark: '#5C6B60',
  sageLight: '#B7C3B9',
  sagePale: '#E4E9E3',
  slate: '#46545F',
  slateDark: '#2F3A43',
  contact: '#39434B',
  substrate: '#E6DBC8',
  substrateTop: '#EFE6D7',
  substrateDark: '#CDBEA6',
  glass: '#DCE7E4',
  glassStroke: '#8CA19E',
};

export const F = {
  zh: "'HarmonyOS Sans SC','Noto Sans SC','Microsoft YaHei',sans-serif",
  en: "'Segoe UI','HarmonyOS Sans SC',sans-serif",
  mono: "'Consolas','Cascadia Mono','HarmonyOS Sans SC',monospace",
};

export function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function hexToRgb(hex) {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map(function (c) { return c + c; }).join('') : h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function rgbToHex(r, g, b) {
  const f = function (v) { return Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0'); };
  return '#' + f(r) + f(g) + f(b);
}
export function mix(hexA, hexB, t) {
  const a = hexToRgb(hexA), b = hexToRgb(hexB);
  return rgbToHex(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t);
}
export function tint(hex, t) { return mix(hex, C.paper, t); }
export function shade(hex, amt) { return amt >= 0 ? mix(hex, '#FFFFFF', amt) : mix(hex, '#101418', -amt); }

export function text(x, y, s, o) {
  o = o || {};
  const size = o.size === undefined ? 24 : o.size;
  const fill = o.fill || C.ink;
  const weight = o.weight || 400;
  const anchor = o.anchor || 'start';
  const family = o.family || F.zh;
  const spacing = o.spacing || 0;
  const opacity = o.opacity === undefined ? 1 : o.opacity;
  const style = o.style || '';
  const extra = o.extra || '';
  const ls = spacing ? ' letter-spacing="' + spacing + '"' : '';
  const st = style ? ' font-style="' + style + '"' : '';
  const op = opacity !== 1 ? ' opacity="' + opacity + '"' : '';
  return '<text x="' + x + '" y="' + y + '" font-family="' + family + '" font-size="' + size + '" font-weight="' + weight + '" fill="' + fill + '" text-anchor="' + anchor + '"' + ls + st + op + (extra ? ' ' + extra : '') + '>' + esc(s) + '</text>';
}

export function rich(x, y, parts, o) {
  o = o || {};
  const size = o.size === undefined ? 24 : o.size;
  const weight = o.weight || 400;
  const anchor = o.anchor || 'start';
  const family = o.family || F.zh;
  const fill = o.fill || C.ink;
  const spacing = o.spacing || 0;
  const opacity = o.opacity === undefined ? 1 : o.opacity;
  const inner = parts.map(function (p) {
    if (typeof p === 'string') return esc(p);
    const attrs = [
      p.fill ? 'fill="' + p.fill + '"' : '',
      p.weight ? 'font-weight="' + p.weight + '"' : '',
      p.family ? 'font-family="' + p.family + '"' : '',
      p.size ? 'font-size="' + p.size + '"' : '',
      p.spacing ? 'letter-spacing="' + p.spacing + '"' : '',
      p.dx ? 'dx="' + p.dx + '"' : '',
      p.opacity ? 'opacity="' + p.opacity + '"' : '',
    ].filter(Boolean).join(' ');
    return '<tspan' + (attrs ? ' ' + attrs : '') + '>' + esc(p.t || '') + '</tspan>';
  }).join('');
  const ls = spacing ? ' letter-spacing="' + spacing + '"' : '';
  const op = opacity !== 1 ? ' opacity="' + opacity + '"' : '';
  return '<text x="' + x + '" y="' + y + '" font-family="' + family + '" font-size="' + size + '" font-weight="' + weight + '" fill="' + fill + '" text-anchor="' + anchor + '"' + ls + op + '>' + inner + '</text>';
}

export function rect(x, y, w, h, o) {
  o = o || {};
  const fill = o.fill || 'none';
  const sw = o.sw === undefined ? 1 : o.sw;
  const rx = o.rx || 0;
  const st = o.stroke ? ' stroke="' + o.stroke + '" stroke-width="' + sw + '"' : '';
  const op = o.opacity !== undefined ? ' opacity="' + o.opacity + '"' : '';
  return '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '"' + (rx ? ' rx="' + rx + '"' : '') + ' fill="' + fill + '"' + st + op + (o.extra ? ' ' + o.extra : '') + '/>';
}

export function line(x1, y1, x2, y2, o) {
  o = o || {};
  const stroke = o.stroke || C.ink;
  const sw = o.sw === undefined ? 1.4 : o.sw;
  const cap = o.cap || 'round';
  const d = o.dash ? ' stroke-dasharray="' + (Array.isArray(o.dash) ? o.dash.join(' ') : o.dash) + '"' : '';
  const op = o.opacity !== undefined ? ' opacity="' + o.opacity + '"' : '';
  return '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + stroke + '" stroke-width="' + sw + '" stroke-linecap="' + cap + '"' + d + op + (o.extra ? ' ' + o.extra : '') + '/>';
}

export function circle(cx, cy, r, o) {
  o = o || {};
  const fill = o.fill || 'none';
  const sw = o.sw === undefined ? 1.3 : o.sw;
  const st = o.stroke ? ' stroke="' + o.stroke + '" stroke-width="' + sw + '"' : '';
  const op = o.opacity !== undefined ? ' opacity="' + o.opacity + '"' : '';
  return '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + fill + '"' + st + op + (o.extra ? ' ' + o.extra : '') + '/>';
}

export function poly(points, o) {
  o = o || {};
  const fill = o.fill || 'none';
  const sw = o.sw === undefined ? 1.2 : o.sw;
  const opacity = o.opacity;
  const join = o.join || 'round';
  const pts = points.map(function (p) { return p[0].toFixed(2) + ',' + p[1].toFixed(2); }).join(' ');
  const tag = o.close === false ? 'polyline' : 'polygon';
  const st = o.stroke ? ' stroke="' + o.stroke + '" stroke-width="' + sw + '" stroke-linejoin="' + join + '" stroke-linecap="round"' : '';
  const op = opacity !== undefined ? ' opacity="' + opacity + '"' : '';
  return '<' + tag + ' points="' + pts + '" fill="' + fill + '"' + st + op + (o.extra ? ' ' + o.extra : '') + '/>';
}

export function path(d, o) {
  o = o || {};
  const fill = o.fill || 'none';
  const sw = o.sw === undefined ? 1.4 : o.sw;
  const cap = o.cap || 'round';
  const join = o.join || 'round';
  const st = o.stroke ? ' stroke="' + o.stroke + '" stroke-width="' + sw + '" stroke-linecap="' + cap + '" stroke-linejoin="' + join + '"' : '';
  const dsh = o.dash ? ' stroke-dasharray="' + (Array.isArray(o.dash) ? o.dash.join(' ') : o.dash) + '"' : '';
  const op = o.opacity !== undefined ? ' opacity="' + o.opacity + '"' : '';
  return '<path d="' + d + '" fill="' + fill + '"' + st + dsh + op + (o.extra ? ' ' + o.extra : '') + '/>';
}

export function arrowHead(x, y, angleDeg, size, color) {
  const a = (angleDeg * Math.PI) / 180;
  const a1 = a + Math.PI * 0.82, a2 = a - Math.PI * 0.82;
  const p1 = [x + Math.cos(a1) * size, y + Math.sin(a1) * size];
  const p2 = [x + Math.cos(a2) * size, y + Math.sin(a2) * size];
  return poly([[x, y], p1, p2], { fill: color, stroke: color, sw: 0.6 });
}

export function arrow(x1, y1, x2, y2, o) {
  o = o || {};
  const stroke = o.stroke || C.ink;
  const sw = o.sw === undefined ? 2.2 : o.sw;
  const head = o.head === undefined ? 11 : o.head;
  const ang = Math.atan2(y2 - y1, x2 - x1) * 180 / Math.PI;
  const sx = x2 - Math.cos(ang * Math.PI / 180) * head * 0.85;
  const sy = y2 - Math.sin(ang * Math.PI / 180) * head * 0.85;
  return line(x1, y1, sx, sy, { stroke: stroke, sw: sw, dash: o.dash, opacity: o.opacity }) + arrowHead(x2, y2, ang, head, stroke);
}

export function dot(x, y, r, fill, stroke) {
  return circle(x, y, r, { fill: fill, stroke: stroke || C.paper, sw: stroke ? 1.2 : 2 });
}

export function wrapSvg(w, h, defs, body) {
  return '<svg xmlns="http://www.w3.org/2000/svg" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '">\n<defs>\n' + defs + '\n</defs>\n' + body + '\n</svg>\n';
}
