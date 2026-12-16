import {
  C, F, text, rich, rect, line, circle, poly, path, mix, tint, shade, arrow, arrowHead, dot, wrapSvg, esc,
} from './lib.mjs';

function charge(cx, cy, r) {
  r = r || 13;
  let g = circle(cx, cy, r, { fill: C.paper, stroke: C.gold, sw: 2.3 });
  g += line(cx - r * 0.42, cy, cx + r * 0.42, cy, { stroke: C.rust, sw: 2.6 });
  g += line(cx, cy - r * 0.42, cx, cy + r * 0.42, { stroke: C.rust, sw: 2.6 });
  return g;
}

function bolt(x, yTop, yBot, color, sw) {
  const mid = (yTop + yBot) / 2;
  return path('M ' + (x - 2) + ' ' + yTop + ' L ' + (x + 4) + ' ' + (mid - 2) + ' L ' + (x - 3) + ' ' + mid + ' L ' + (x + 2) + ' ' + yBot, { stroke: color, sw: sw || 2.4, cap: 'butt', join: 'miter' });
}

function rays(cx, cy, inner, outer, angles, color, sw) {
  return angles.map(function (a) {
    const r = a * Math.PI / 180;
    return line(cx + Math.cos(r) * inner, cy + Math.sin(r) * inner, cx + Math.cos(r) * outer, cy + Math.sin(r) * outer, { stroke: color, sw: sw || 2.2 });
  }).join('');
}

function ground(x, y, color, s) {
  s = s || 1;
  return line(x - 22 * s, y, x + 22 * s, y, { stroke: color, sw: 3 * s, cap: 'butt' }) +
    line(x - 14 * s, y + 9 * s, x + 14 * s, y + 9 * s, { stroke: color, sw: 3 * s, cap: 'butt' }) +
    line(x - 6 * s, y + 18 * s, x + 6 * s, y + 18 * s, { stroke: color, sw: 3 * s, cap: 'butt' });
}

function panelTag(x, y, letter, fill) {
  return circle(x, y, 20, { fill: fill }) + text(x, y + 10, letter, { size: 27, weight: 700, fill: C.paper, anchor: 'middle', family: F.en });
}

export function buildAntennaEffect(opts) {
  const W = 1800, H = 1125;
  const clean = !!(opts && opts.clean);
  const dy = clean ? 166 : 0;
  const Hc = clean ? 956 : H;
  const defs = [
    '<pattern id="plugHatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#37424B"/><line x1="0" y1="0" x2="0" y2="7" stroke="#5C6973" stroke-width="2"/></pattern>',
    '<pattern id="subHatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="10" stroke="#B8A98F" stroke-width="1.1" opacity="0.5"/></pattern>',
    '<linearGradient id="cardBg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FCF8F0"/><stop offset="1" stop-color="#F7F0E4"/></linearGradient>',
  ].join('\n');

  let body = '';
  if (!clean) {
    body += rect(0, 0, W, H, { fill: C.paper });
    body += text(64, 56, 'CMOS MANUFACTURING · ANTENNA EFFECT', { size: 21, weight: 700, fill: C.rust, spacing: 2.1, family: F.en });
    body += text(60, 122, '天线效应：被等离子体充电的栅极', { size: 56, weight: 700, fill: C.ink });
    body += text(64, 160, '等离子体刻蚀在长金属线上收集电荷；若栅极没有到衬底的泄放通路，电荷只能压向薄栅氧。', { size: 25, fill: C.ink2 });
    body += text(64, 190, '左：无放电通路。右：就近插入天线二极管，并可选地把长线跳到上层金属。两图均为机制示意。', { size: 24, fill: C.muted });
  }

  const cardY = 206, cardH = 810, cardBottom = cardY + cardH;
  function card(x0, w, tag, tagFill, title, subtitle) {
    let g = '';
    g += rect(x0 + 3, cardY + 5, w, cardH, { fill: '#E5D9C5', opacity: 0.35, rx: 14 });
    g += rect(x0, cardY, w, cardH, { fill: 'url(#cardBg)', stroke: C.rule, sw: 1.4, rx: 14 });
    g += panelTag(x0 + 48, 246, tag, tagFill);
    g += text(x0 + 82, 254, title, { size: 32, weight: 700, fill: C.ink });
    g += text(x0 + 82, 283, subtitle, { size: 16.5, weight: 600, fill: C.muted, spacing: 1.25, family: F.en });
    g += line(x0 + 32, 298, x0 + w - 32, 298, { stroke: C.rule, sw: 1.2, cap: 'butt' });
    return g;
  }

  // ============================================================
  // PANEL A
  // ============================================================
  body += card(56, 828, 'A', C.ink, '无保护：电荷堆积在栅极', 'NO DISCHARGE PATH — CHARGE ACCUMULATES ON THE GATE');

  let A = '';
  // plasma label + dotted arrows
  A += text(100, 338, '等离子体刻蚀 · plasma', { size: 22, weight: 700, fill: C.goldDark });
  [214, 420, 568].forEach(function (x) { A += arrow(x, 356, x, 392, { stroke: C.gold, sw: 2.4, head: 10, dash: [2, 6] }); });

  // substrate
  A += rect(118, 772, 708, 86, { fill: C.substrate, stroke: C.ink, sw: 1.4, rx: 3 });
  A += rect(118, 772, 708, 86, { fill: 'url(#subHatch)', stroke: 'none', rx: 3, opacity: 0.5 });
  A += rect(118, 772, 708, 86, { fill: 'none', stroke: C.ink, sw: 1.4, rx: 3 });
  // S/D pockets
  A += rect(536, 772, 48, 26, { fill: '#A6CBC7', stroke: C.teal, sw: 1.2 });
  A += rect(710, 772, 54, 26, { fill: '#A6CBC7', stroke: C.teal, sw: 1.2 });
  A += line(584, 773, 710, 773, { stroke: C.tealDark, sw: 1.8, dash: [4, 3], cap: 'butt' });
  A += text(560, 792, 'S/D', { size: 20, weight: 700, fill: C.tealDark, anchor: 'middle', family: F.mono });
  A += text(737, 792, 'S/D', { size: 20, weight: 700, fill: C.tealDark, anchor: 'middle', family: F.mono });
  // gate oxide and gate
  A += rect(584, 766, 126, 6, { fill: '#D8AE60', stroke: '#7B5625', sw: 0.8 });
  A += rect(592, 704, 110, 62, { fill: '#D49A86', stroke: C.rustDark, sw: 1.4, rx: 3 });
  A += line(604, 711, 690, 711, { stroke: '#EBC2B2', sw: 1.6, opacity: 0.75 });
  A += text(647, 742, 'poly 栅极', { size: 23, weight: 600, fill: C.ink, anchor: 'middle' });
  // substrate labels
  A += text(134, 850, 'p 衬底', { size: 22, weight: 600, fill: C.ink2 });
  A += text(134, 826, 'p-substrate', { size: 16.5, fill: C.muted, family: F.mono });
  A += text(647, 820, '沟道', { size: 20, weight: 600, fill: C.tealDark, anchor: 'middle' });

  // no discharge path marker (left of gate)
  A += path('M 588 736 H 552 V 758', { stroke: C.rust, sw: 2.2, dash: [5, 5] });
  A += circle(552, 766, 11, { fill: C.paper, stroke: C.rust, sw: 2.4 });
  A += line(547, 761, 557, 771, { stroke: C.rust, sw: 2.6 });
  A += line(557, 761, 547, 771, { stroke: C.rust, sw: 2.6 });
  A += text(526, 706, '无衬底泄放通路', { size: 23, weight: 700, fill: C.rust, anchor: 'end' });
  A += path('M 528 714 C 540 724, 548 738, 549 754', { stroke: C.rust, sw: 1.5 });
  A += dot(549, 753, 3, C.rust, C.paper);

  // vertical connection
  A += rect(636, 506, 24, 198, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.3, rx: 3 });
  A += line(638, 566, 658, 566, { stroke: '#76828B', sw: 2.2, cap: 'butt' });
  A += line(638, 636, 658, 636, { stroke: '#76828B', sw: 2.2, cap: 'butt' });
  A += line(668, 598, 662, 598, { stroke: '#8F8778', sw: 1.4 });
  A += text(674, 592, '接触孔 + 通孔', { size: 24, weight: 700, fill: C.ink });
  A += text(674, 618, '通向栅极的唯一连接', { size: 20.5, fill: C.muted });

  // long metal runner (rust) + charge icons
  const runnerA = 'M 136 500 H 288 L 322 466 H 492 L 526 500 H 648';
  A += path(runnerA, { stroke: C.rustDark, sw: 27, join: 'round', cap: 'round' });
  A += path(runnerA, { stroke: C.rust, sw: 22, join: 'round', cap: 'round' });
  A += line(150, 494, 268, 494, { stroke: '#E1A694', sw: 3.4, opacity: 0.7 });
  A += line(340, 460, 478, 460, { stroke: '#E1A694', sw: 3.4, opacity: 0.7 });
  A += line(544, 494, 620, 494, { stroke: '#E1A694', sw: 3.4, opacity: 0.7 });
  A += text(136, 418, '长金属走线（天线）', { size: 25, weight: 700, fill: C.rust });
  A += path('M 178 428 C 176 448, 180 470, 190 488', { stroke: C.rust, sw: 1.5 });
  A += dot(190, 487, 3.2, C.rust, C.paper);
  [[190, 500], [252, 500], [322, 466], [386, 466], [450, 466], [492, 468], [564, 500], [614, 500]].forEach(function (p) { A += charge(p[0], p[1], 13); });

  // gate oxide stress
  A += burstAt(586, 769, 1);
  A += burstAt(708, 769, 1);
  A += bolt(610, 754, 784, C.rust, 2.4);
  A += bolt(684, 754, 784, C.rust, 2.4);
  A += rect(686, 646, 166, 72, { fill: C.paper, stroke: C.rust, sw: 1.3, rx: 9, opacity: 0.96 });
  A += text(700, 676, '薄栅氧承压', { size: 25, weight: 700, fill: C.rust });
  A += text(700, 702, '隧穿 / 击穿风险', { size: 21, weight: 600, fill: C.ink2 });
  A += path('M 706 720 C 704 736, 704 748, 704 758', { stroke: C.rust, sw: 1.6 });
  A += dot(704, 758, 3.2, C.rust, C.paper);

  // note A
  A += line(88, 898, 852, 898, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  A += text(88, 930, '没有放电通路：电荷只能压向栅氧', { size: 28, weight: 700, fill: C.rust });
  A += text(88, 955, '长金属线收集等离子体电荷；没有到衬底的泄放通路时，', { size: 22, fill: C.ink2 });
  A += text(88, 978, '栅氧两端电压升高，带来隧穿、电荷俘获乃至击穿风险。', { size: 22, fill: C.ink2 });
  A += text(88, 1001, '天线比常见简化定义：金属面积 ÷ 栅极面积；实际规则按层别定义。', { size: 19.5, fill: C.muted });
  body += A;

  // ============================================================
  // PANEL B
  // ============================================================
  body += card(916, 828, 'B', C.teal, '有保护：二极管 + 上层跳线', 'ANTENNA DIODE CLAMP + OPTIONAL UPPER-METAL JUMPER');

  let B = '';
  // plasma label + dotted arrows
  B += text(960, 338, '等离子体刻蚀 · plasma', { size: 22, weight: 700, fill: C.goldDark });
  [1046, 1140, 1232, 1362].forEach(function (x) { B += arrow(x, 352, x, 390, { stroke: C.gold, sw: 2.4, head: 10, dash: [2, 6] }); });

  // substrate
  B += rect(974, 772, 708, 86, { fill: C.substrate, stroke: C.ink, sw: 1.4, rx: 3 });
  B += rect(974, 772, 708, 86, { fill: 'url(#subHatch)', stroke: 'none', rx: 3, opacity: 0.5 });
  B += rect(974, 772, 708, 86, { fill: 'none', stroke: C.ink, sw: 1.4, rx: 3 });
  // S/D pockets
  B += rect(1392, 772, 48, 26, { fill: '#A6CBC7', stroke: C.teal, sw: 1.2 });
  B += rect(1566, 772, 54, 26, { fill: '#A6CBC7', stroke: C.teal, sw: 1.2 });
  B += line(1440, 773, 1566, 773, { stroke: C.tealDark, sw: 1.8, dash: [4, 3], cap: 'butt' });
  B += text(1416, 792, 'S/D', { size: 20, weight: 700, fill: C.tealDark, anchor: 'middle', family: F.mono });
  B += text(1593, 792, 'S/D', { size: 20, weight: 700, fill: C.tealDark, anchor: 'middle', family: F.mono });
  // gate oxide and gate
  B += rect(1440, 766, 126, 6, { fill: '#D8AE60', stroke: '#7B5625', sw: 0.8 });
  B += rect(1448, 704, 110, 62, { fill: '#D49A86', stroke: C.rustDark, sw: 1.4, rx: 3 });
  B += line(1460, 711, 1546, 711, { stroke: '#EBC2B2', sw: 1.6, opacity: 0.75 });
  B += text(1503, 742, 'poly 栅极', { size: 23, weight: 600, fill: C.ink, anchor: 'middle' });
  B += text(1503, 820, '沟道', { size: 20, weight: 600, fill: C.tealDark, anchor: 'middle' });
  B += text(1544, 850, 'p 衬底', { size: 22, weight: 600, fill: C.ink2 });
  B += text(1544, 818, 'p-substrate', { size: 16.5, fill: C.muted, family: F.mono });

  // antenna diode in substrate: p+ tap, n+ pocket, ground
  B += rect(1040, 772, 60, 28, { fill: '#E8D3AD', stroke: C.goldDark, sw: 1.2 });
  B += rect(1160, 772, 76, 28, { fill: '#A6CBC7', stroke: C.teal, sw: 1.3 });
  B += text(1070, 824, 'p+ tap', { size: 20, weight: 700, fill: C.goldDark, anchor: 'middle', family: F.mono });
  B += text(1198, 824, 'n+ 扩散', { size: 20, weight: 700, fill: C.tealDark, anchor: 'middle' });
  B += line(1070, 800, 1070, 866, { stroke: C.ink, sw: 3 });
  B += ground(1070, 866, C.ink, 1);
  B += text(1102, 884, 'GND / p-sub', { size: 21, weight: 700, fill: C.ink, family: F.mono });

  // diode contact plug
  B += rect(1186, 522, 24, 250, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.3, rx: 3 });
  B += line(1188, 592, 1208, 592, { stroke: '#76828B', sw: 2.2, cap: 'butt' });
  B += line(1188, 672, 1208, 672, { stroke: '#76828B', sw: 2.2, cap: 'butt' });

  // gate contact plug
  B += rect(1491, 522, 24, 182, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.3, rx: 3 });
  B += line(1493, 586, 1513, 586, { stroke: '#76828B', sw: 2.2, cap: 'butt' });
  B += line(1493, 644, 1513, 644, { stroke: '#76828B', sw: 2.2, cap: 'butt' });

  // short met1 stub (rust)
  B += rect(1178, 500, 342, 22, { fill: C.rust, stroke: C.rustDark, sw: 1.3, rx: 4 });
  B += line(1190, 506, 1508, 506, { stroke: '#E1A694', sw: 3, opacity: 0.65 });

  // via column up to upper metal (blue)
  B += rect(1448, 430, 24, 70, { fill: 'url(#plugHatch)', stroke: C.ink, sw: 1.3, rx: 3 });
  B += line(1450, 465, 1470, 465, { stroke: '#76828B', sw: 2.2, cap: 'butt' });
  B += text(1436, 486, 'via 上跳', { size: 20.5, weight: 700, fill: C.teal, anchor: 'end' });
  B += line(1438, 478, 1450, 472, { stroke: '#8F8778', sw: 1.4 });
  B += dot(1450, 472, 2.8, C.contact, C.paper);

  // long upper-metal jumper (blue)
  const runnerB = 'M 1004 430 H 1280 L 1312 398 H 1410 L 1442 430 H 1460';
  B += path(runnerB, { stroke: C.blueDark, sw: 27, join: 'round', cap: 'round' });
  B += path(runnerB, { stroke: C.blue, sw: 22, join: 'round', cap: 'round' });
  B += line(1018, 424, 1260, 424, { stroke: '#A9BECE', sw: 3.2, opacity: 0.65 });
  B += line(1330, 392, 1392, 392, { stroke: '#A9BECE', sw: 3.2, opacity: 0.65 });

  // upper-metal jumper label (top right)
  B += text(1700, 344, '上层金属跳线（可选）', { size: 27, weight: 700, fill: C.blue, anchor: 'end' });
  B += text(1700, 372, 'met2 / met3：把长线移到上层', { size: 21.5, fill: C.ink2, anchor: 'end' });
  B += path('M 1466 380 C 1458 390, 1450 396, 1440 402', { stroke: C.blue, sw: 1.5 });
  B += dot(1440, 402, 3.4, C.blue, C.paper);

  // charge icons along blue runner
  [[1042, 430], [1096, 430], [1150, 430], [1204, 430], [1258, 430], [1332, 395], [1384, 395], [1430, 419]].forEach(function (p) { B += charge(p[0], p[1], 13); });

  // short met1 stub label
  B += text(1280, 566, '短 met1 引线', { size: 25, weight: 700, fill: C.rust });
  B += text(1280, 592, '低层刻蚀时只留短段', { size: 20.5, fill: C.muted });
  B += path('M 1288 558 C 1280 544, 1272 530, 1264 516', { stroke: C.rust, sw: 1.5 });
  B += dot(1264, 516, 3.2, C.rust, C.paper);

  // diode inset circuit box
  B += rect(962, 548, 158, 166, { fill: C.paper, stroke: C.ruleStrong, sw: 1.2, rx: 9 });
  B += text(976, 574, '天线二极管', { size: 21, weight: 700, fill: C.teal });
  B += line(1058, 592, 1058, 612, { stroke: C.ink, sw: 2.2 });
  B += line(1040, 612, 1076, 612, { stroke: C.ink, sw: 2.8, cap: 'butt' });
  B += poly([[1058, 612], [1040, 642], [1076, 642]], { fill: 'none', stroke: C.teal, sw: 2.6 });
  B += line(1058, 642, 1058, 662, { stroke: C.ink, sw: 2.2 });
  B += line(1044, 662, 1072, 662, { stroke: C.ink, sw: 2.8, cap: 'butt' });
  B += line(1050, 669, 1066, 669, { stroke: C.ink, sw: 2.8, cap: 'butt' });
  B += line(1055, 676, 1061, 676, { stroke: C.ink, sw: 2.8, cap: 'butt' });
  B += text(1084, 614, 'K', { size: 18, weight: 700, fill: C.tealDark, family: F.mono });
  B += text(1084, 646, 'A', { size: 18, weight: 700, fill: C.goldDark, family: F.mono });
  B += text(1084, 676, 'GND', { size: 16.5, weight: 700, fill: C.ink2, family: F.mono });
  B += text(976, 702, '反偏 · 接在栅极节点', { size: 17.5, fill: C.ink2 });

  // discharge path arrow
  B += path('M 1232 540 C 1232 646, 1232 720, 1232 752 C 1232 780, 1204 790, 1164 790 L 1122 790', { stroke: C.teal, sw: 4.2 });
  B += arrowHead(1112, 790, 180, 15, C.teal);
  B += text(1248, 646, '放电通路', { size: 25, weight: 700, fill: C.teal });
  B += text(1248, 672, '电荷 → 衬底 / GND', { size: 20.5, weight: 600, fill: C.tealDark });

  // gate protection box
  B += rect(1552, 638, 152, 70, { fill: C.paper, stroke: C.teal, sw: 1.3, rx: 9, opacity: 0.96 });
  B += text(1566, 668, '栅氧受保护', { size: 25, weight: 700, fill: C.teal });
  B += text(1566, 694, '应力被旁路', { size: 21, weight: 600, fill: C.ink2 });
  B += path('M 1598 710 C 1592 730, 1578 750, 1570 760', { stroke: C.teal, sw: 1.6 });
  B += dot(1570, 760, 3.2, C.teal, C.paper);

  // note B
  B += line(948, 898, 1712, 898, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  B += text(948, 930, '保护：二极管泄放 + 可选上层跳线', { size: 28, weight: 700, fill: C.teal });
  B += text(948, 955, '天线二极管就近把电荷泄放到衬底 / GND。', { size: 22, fill: C.ink2 });
  B += text(948, 978, '上层跳线让长线在低层刻蚀时尚未接到栅极，降低低层天线比。', { size: 22, fill: C.ink2 });
  B += text(948, 1001, '机制示意：不表示本项目版图一定插入二极管或跳线。', { size: 19.5, weight: 600, fill: C.rust });
  body += B;

  // footer
  body += line(56, 1044, 1744, 1044, { stroke: C.rule, sw: 1.2, cap: 'butt' });
  body += text(56, 1072, '机制示意（schematic, not to scale）：不表示本项目版图一定插入天线二极管或上层跳线，也不对应具体工艺截面。', { size: 20.5, fill: C.ink2 });
  body += text(56, 1097, '来源：SkyWater SKY130 PDK — Antenna Rules 与 sky130_fd_sc_hd__diode；Watanabe & Yoshida, Solid State Technol. 26(4), 1984；Shin, King & Hu, IRPS 1992。', { size: 19.5, fill: C.muted });
  if (!clean) body += text(1744, 1072, 'TECHNICAL PLATE · 02 / 03', { size: 18, weight: 700, fill: C.faint, anchor: 'end', family: F.mono, spacing: 1.2 });

  if (clean) return wrapSvg(W, Hc, defs, rect(0, 0, W, Hc, { fill: C.paper }) + '<g transform="translate(0,-' + dy + ')">' + body + '</g>');
  return wrapSvg(W, H, defs, body);
}

export function buildAntennaEffectClean() { return buildAntennaEffect({ clean: true }); }

function burstAt(cx, cy, sc) {
  const angs = [-150, -115, -80, -45, 0, 35, 80, 120, 160, 200, 240, 300];
  return rays(cx, cy, 9 * sc, 17 * sc, angs, C.rust, 2.2);
}
