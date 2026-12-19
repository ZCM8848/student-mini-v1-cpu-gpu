import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import front from './content-front.mjs';
import c0 from './content-0.mjs';
import c1 from './content-1.mjs';
import c2 from './content-2.mjs';
import c3 from './content-3.mjs';
import c4 from './content-4.mjs';
import c5 from './content-5.mjs';
import enrich from './content-enrich.mjs';
import fillA from './content-fill-a.mjs';
import fillB from './content-fill-b.mjs';
import overrides from './content-override.mjs';
import fillC from './content-fill-c.mjs';
import fillD from './content-fill-d.mjs';

const here = import.meta.dirname;
const pages = [...front, ...c0, ...c1, ...c2, ...c3, ...c4, ...c5];
if (pages.length !== 64) throw new Error('Expected 64 source pages, got ' + pages.length);
for (const [key, html] of Object.entries(overrides)) {
  const idx = Number(key) - 1;
  if (!pages[idx]) throw new Error('Override for missing page ' + key);
  pages[idx] = { ...pages[idx], html };
}
for (const [key, extra] of Object.entries(enrich)) {
  const idx = Number(key) - 1;
  if (!pages[idx]) throw new Error('Enrichment for missing page ' + key);
  pages[idx] = { ...pages[idx], html: pages[idx].html + extra };
}
for (const [label, fill] of [['A', fillA], ['B', fillB], ['C', fillC], ['D', fillD]]) {
  for (const [key, extra] of Object.entries(fill)) {
    const idx = Number(key) - 1;
    if (!pages[idx]) throw new Error('Fill ' + label + ' for missing page ' + key);
    pages[idx] = { ...pages[idx], html: pages[idx].html + extra };
  }
}

let pageMap = {};
try { pageMap = JSON.parse(await readFile(path.join(here, 'flow-page-map.json'), 'utf8')); } catch {}
let imageMap = {};
try { imageMap = JSON.parse(await readFile(path.join(here, 'flow-figure-map.json'), 'utf8')); } catch {}

const stripTags = (s) => s.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
const decode = (s) => s
  .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, ' ')
  .replace(/&#x27;/g, "'").replace(/&mdash;/g, '—').replace(/&ndash;/g, '–');

// Rewrite old page references to the new body page numbers, including lists and ranges.
function remapPageRefs(html) {
  return html.replace(/第\s*(\d{1,2}(?:\s*[、,，–\-—]\s*\d{1,2})*)\s*页/g, (whole, nums) => {
    const parts = nums.split(/(\s*[、,，–\-—]\s*)/);
    const out = parts.map((part) => /^\d+$/.test(part) ? (pageMap[part] ?? part) : part).join('');
    return '第 ' + out + ' 页';
  });
}

// Per-page cleanups needed before wrapping into the continuous document.
for (const p of pages) {
  p.old = pages.indexOf(p) + 1;
  if (p.old === 37) {
    p.html = p.html.replace('class="split" style="margin-top:4mm"', 'class="grid2 setup-hold" style="margin-top:4mm"');
    p.html = p.html.replaceAll('style="border-style:solid;font-size:7pt"', 'style="border-style:solid"');
  }
  if (p.old === 5) {
    // Replace nested poster-main table with a clean CSS grid to prevent border bleed in Vivliostyle.
    p.html = p.html.replace(
      /<table class="poster-main">\s*<tr>\s*<td class="pstats">([\s\S]*?)<\/td>\s*<td class="pclaims">([\s\S]*?)<\/td>\s*<\/tr>\s*<\/table>/,
      '<div class="poster-grid"><div class="pstats">$1</div><div class="pclaims">$2</div></div>'
    );
  }
  if (p.old === 64) {
      p.html = p.html.replace(/<div class="closing-foot">[\s\S]*?<\/div>/, '');
  }
  if (p.old !== 1 && p.old !== 3) p.html = remapPageRefs(p.html);
  if (Object.keys(imageMap).length) {
    p.html = p.html.replace(/<figure\b[^>]*>[\s\S]*?<\/figure>/g, (block) => {
      for (const [oldSrc, info] of Object.entries(imageMap)) {
        if (!block.includes(oldSrc)) continue;
        let out = block.split(oldSrc).join(info.file);
        if (info.alt) out = out.replace(/alt="[^"]*"/, 'alt="' + String(info.alt).replace(/"/g, '&quot;') + '"');
        if (info.fig) {
          out = out.replace(/<div class="cap">[\s\S]*?<\/div>/, '<div class="cap"><span class="n">图 ' + info.fig + '</span>' + info.caption + '</div>');
          out = out.replace(/<div class="src">[\s\S]*?<\/div>/, '<div class="src">' + info.source + '</div>');
        }
        return out;
      }
      return block;
    });
  }
}

// The opening summary has a static chapter page-range strip that is not written as "第 X 页".
// Remap it through the same map so its ranges stay true after paging changes.
function remapPartmap(html) {
  return html.replace(/<em>([^<]*?)·\s*(\d+)\s*[–-]\s*(\d+)\s*<\/em>/g, (whole, label, a, b) => {
    // Chapter 5 now renders as 5.0 -> conclusion -> appendix A -> appendix B.
    const end = a === '60' && b === '64'
      ? Math.max(...[60, 62, 63, 64].map((old) => Number(pageMap[old] ?? old))) + 1
      : (pageMap[b] ?? b);
    return '<em>' + label + '<span class="pm-range">' + (pageMap[a] ?? a) + '–' + end + '</span></em>';
  });
}
for (const p of pages) {
  if (p.old === 2) p.html = remapPartmap(p.html);
}

// The standard-cell routing figure is typeset as the closing plate (page 79),
// so it is removed from the flowing body and its caption is placed on the plate.
for (const p of pages) {
  p.html = p.html.replace(/<figure\b[^>]*>[\s\S]*?std-cell-routing-clean\.png[\s\S]*?<\/figure>/g, '');
}

// Extract the visible kicker for later page-map generation.
function getKicker(p) {
  const m = p.html.match(/<div class="kicker"[^>]*>([\s\S]*?)<\/div>/);
  return m ? decode(stripTags(m[1])) : '';
}

const lateOrder = [60, 64, 62, 63]; // 5.0, conclusion, appendix A, appendix B; old IDs stay stable.
const renderOrder = [
  ...pages.slice(3).filter((p) => p.old < 60),
  ...lateOrder.map((old) => pages.find((p) => p.old === old)).filter(Boolean),
];
const tocOrderRank = (old) => {
  if (old < 60) return old;
  const i = lateOrder.indexOf(old);
  return i >= 0 ? 60 + i : old;
};
const tocEntries = pages
  .filter((p) => p.toc && p.old !== 3 && !p.skip)
  .map((p) => ({ old: p.old, toc: p.toc, group: p.tocGroup || '前置', title: p.title, kicker: getKicker(p) }));
// The overview page was omitted from the old TOC; add it to the new one.
if (!tocEntries.some((e) => e.old === 5)) {
  const p5 = pages[4];
  tocEntries.push({ old: 5, toc: '一页看懂', group: '前置', title: p5.title, kicker: getKicker(p5) });
}
tocEntries.sort((a, b) => tocOrderRank(a.old) - tocOrderRank(b.old));

const tocNum = (old) => String(pageMap[old] ?? '00');
let tocHtml = '';
let lastTocGroup = null;
for (const e of tocEntries) {
  if (e.group !== lastTocGroup) {
    if (e.group !== '前置') tocHtml += '<div class="toc-part">' + e.group + '</div>';
    lastTocGroup = e.group;
  }
  tocHtml += '<div class="toc-row"><span class="toc-title"><a href="#sec' + e.old + '">' + e.toc + '</a></span><span class="toc-page" data-oldpage="' + e.old + '">' + tocNum(e.old) + '</span></div>' + '\n';
}

const tocSection = `
  <section class="toc-section" id="toc">
    <div class="kicker">CONTENTS / 目录</div>
    <h1>目录</h1>
    <p class="deck">设计、验证、性能、代价与边界。页码为正文页码，封面不编号。</p>
    <div class="toc two-col">${tocHtml}</div>
  </section>`;

function chapterHead(group) {
  const m = group.match(/^(\d+)\s*·\s*(.+)$/);
  if (!m) return '';
  return `<div class="chapter-head" data-chapter="第 ${m[1]} 章 · ${m[2]}"><span class="chapter-num">${m[1]}</span><span class="chapter-meta"><span class="chapter-eyebrow">CHAPTER ${m[1]}</span><span class="chapter-title">${m[2]}</span></span></div>\n`;
}

// Mark multi-column wrappers that contain wide tables (3+ header cols) so they stack safely.
function markWideTableGrids(html) {
  // Simple single-pass scanner matching div tags for grid/split containers.
  const openRe = /<div\b([^>]*?)class="([^"]*\b(?:grid2|grid3|grid4|split|split-rev)\b[^"]*)"([^>]*)>/g;
  const edits = [];
  let m;
  while ((m = openRe.exec(html)) !== null) {
    const start = m.index;
    let depth = 1;
    let pos = openRe.lastIndex;
    const tagRe = /<\/?div\b[^>]*>/g;
    tagRe.lastIndex = pos;
    let t;
    while ((t = tagRe.exec(html)) !== null) {
      if (t[0].startsWith('</')) depth--;
      else if (!t[0].endsWith('/>')) depth++;
      if (depth === 0) {
        const inner = html.slice(openRe.lastIndex, t.index);
        const tables = inner.match(/<table\b[\s\S]*?<\/table>/g) || [];
        const hasWide = tables.some((tbl) => {
          const ths = tbl.match(/<th\b/g) || [];
          const firstRow = tbl.match(/<tr\b[\s\S]*?<\/tr>/);
          const tds = firstRow ? (firstRow[0].match(/<td\b/g) || []) : [];
          return Math.max(ths.length, tds.length) >= 3;
        });
        if (hasWide) {
          edits.push({ pos: start, len: m[0].length, rep: `<div${m[1]}class="${m[2]} has-wide-table"${m[3]}>` });
        }
        break;
      }
    }
  }
  let out = html;
  for (let i = edits.length - 1; i >= 0; i--) {
    const e = edits[i];
    out = out.slice(0, e.pos) + e.rep + out.slice(e.pos + e.len);
  }
  return out;
}

function renderSection(p) {
  const extraClasses = [];
  if (p.old === 2) extraClasses.push('abstract-section');
  if (p.old === 4) extraClasses.push('units-section');
  if (p.old === 5) extraClasses.push('poster-section');
  if (p.old === 29) extraClasses.push('le-section');
  if (p.old === 64) extraClasses.push('closing-section');
  if (p.old === 62) extraClasses.push('appendix-section');
  if (p.old === 63) extraClasses.push('appendix-section', 'bib-section');
  const cls = extraClasses.length ? ' ' + extraClasses.join(' ') : '';
  const body = (p.old === 2) ? p.html : markWideTableGrids(p.html);
  return `<section class="flow-section${cls}" id="sec${p.old}" data-oldpage="${p.old}">${body}</section>\n`;
}

// Body order: abstract, TOC, front-matter sections, then chapters.
const bodyParts = [];
bodyParts.push(renderSection(pages[1])); // page 2: abstract
bodyParts.push(tocSection);
let lastGroup = null;
for (const p of renderOrder) {
  if (p.skip) continue;
  const group = p.tocGroup || '前置';
  if (p.old >= 6 && group !== lastGroup && /^(\d+)\s*·\s*/.test(group)) {
    bodyParts.push(chapterHead(group));
  }
  bodyParts.push(renderSection(p));
  lastGroup = group;
}
const bodyInner = bodyParts.join('');

const styles = await readFile(path.join(here, 'styles.css'), 'utf8');
const flowCss = await readFile(path.join(here, 'flow.css'), 'utf8');
const head = (title, css) => `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title>
<style>
${css}
</style>
</head>`;
const bodyHtml = head('两颗芯片，一种答案 — student-mini-v1 CPU + GPU 技术报告', styles + '\n' + flowCss) + '\n<body>\n<main class="flow-doc">\n' + bodyInner + '\n</main>\n</body>\n</html>\n';
const coverInner = pages[0].html;
const coverHtml = head('两颗芯片，一种答案 — student-mini-v1 CPU + GPU 技术报告', styles) + '\n<body>\n<section class="page cover" id="cover">' + coverInner + '</section>\n</body>\n</html>\n';

await writeFile(path.join(here, 'report.html'), bodyHtml);
await writeFile(path.join(here, 'cover.html'), coverHtml);
await writeFile(path.join(here, 'flow-sections.json'), JSON.stringify(tocEntries.map((e) => ({ old: e.old, title: e.title, kicker: e.kicker, toc: e.toc, group: e.group })), null, 2));
console.log('Built flow:', bodyInner.length, 'chars; TOC entries:', tocEntries.length, '; map:', Object.keys(pageMap).length, '; image map:', Object.keys(imageMap).length);
