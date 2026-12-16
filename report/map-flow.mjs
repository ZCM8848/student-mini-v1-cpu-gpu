import { readFile, writeFile } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
const here = import.meta.dirname;
const sections = JSON.parse(await readFile(here + '/flow-sections.json','utf8'));
const pdf = process.argv[2] || '.flow1.pdf';
const raw = execFileSync('pdftotext', ['-enc','UTF-8',pdf,'-'], {encoding:'utf8', maxBuffer: 64*1024*1024});
const pages = raw.split('\f');
const norm = (s) => s.replace(/\s+/g,' ').trim();
const tight = (s) => s.replace(/\s+/g,'');
const pageText = pages.map(norm);
const pageTight = pages.map((p) => tight(p).toLowerCase());
const map = {};
const found = [];
for (const sec of sections) {
  let k = tight(sec.kicker).toLowerCase();
  if (!k) continue;
  let idx = pageTight.findIndex((t) => t.includes(k));
  if (idx < 0) { const shortK = k.split(':')[0]; idx = pageTight.findIndex((t) => t.includes(shortK)); }
  if (idx < 0) { const shortK = k.slice(0, Math.max(8, Math.min(24, k.length))); idx = pageTight.findIndex((t) => t.includes(shortK)); }
  if (idx >= 0) { map[sec.old] = idx + 1; found.push([sec.old, idx+1, sec.title]); }
  else { console.log('MISSING', sec.old, JSON.stringify(k)); }
}
await writeFile(here + '/flow-page-map.json', JSON.stringify(map, null, 2));
console.log('pages', pages.length, 'mapped', found.length, 'of', sections.length);
for (const f of found) console.log(f.join('\t'));
