// Read-only daily check of the five member repositories.
// Usage (from repository root): node demo/automation/check-members.mjs
// Never pushes, fetches into remotes, or modifies member repositories.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();
const BASE = path.join(ROOT, 'demo', 'automation');
const SNAP = path.join(BASE, 'snapshots');
const REPORTS = path.join(BASE, 'reports');
fs.mkdirSync(SNAP, { recursive: true });
fs.mkdirSync(REPORTS, { recursive: true });

const MEMBERS = [
  { key: 'member-3', name: 'Member 3', url: 'https://example.invalid/member-3/student-mini-v1-cpu-gpu.git' },
  { key: 'member-2', name: 'Member 2', url: 'https://example.invalid/member-2/student-mini-v1-cpu-gpu.git' },
  { key: 'member-5', name: 'Member 5', url: 'https://example.invalid/member-5/student-mini-v1-cpu-gpu.git' },
  { key: 'member-4', name: 'Member 4', url: 'https://example.invalid/member-4/student-mini-v1-cpu-gpu.git' },
  { key: 'member-6', name: 'Member 6', url: 'https://example.invalid/member-6/student-mini-v1-cpu-gpu.git' }
];

function dateKey(d = new Date()) {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(d);
  const get = (t) => parts.find((p) => p.type === t)?.value;
  return `${get('year')}-${get('month')}-${get('day')}`;
}
function nowShanghai() {
  return new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }).format(new Date());
}
function lsRemote(url) {
  const out = execFileSync('git', ['ls-remote', '--heads', url], {
    encoding: 'utf8', timeout: 45000,
    env: { ...process.env, GIT_TERMINAL_PROMPT: '0' },
    stdio: ['ignore', 'pipe', 'pipe']
  });
  const refs = {};
  for (const line of out.split(/\r?\n/)) {
    const m = line.match(/^([0-9a-f]{40})\s+refs\/heads\/(.+)$/);
    if (m) refs[m[2]] = m[1];
  }
  return refs;
}

const today = dateKey();
const todayFile = path.join(SNAP, `${today}.json`);
const existing = fs.readdirSync(SNAP).filter((f) => /^\d{4}-\d{2}-\d{2}\.json$/.test(f)).sort();
const prevCandidates = existing.filter((f) => f.slice(0, 10) < today);
const prevFile = prevCandidates.length ? path.join(SNAP, prevCandidates[prevCandidates.length - 1]) : null;
const prev = prevFile ? JSON.parse(fs.readFileSync(prevFile, 'utf8')) : null;

const current = { date: today, checkedAt: nowShanghai() + ' +08:00', repos: {} };
const errors = [];
for (const m of MEMBERS) {
  try {
    const refs = lsRemote(m.url);
    current.repos[m.key] = { name: m.name, url: m.url, refs };
  } catch (e) {
    errors.push({ key: m.key, name: m.name, error: String(e.stderr || e.message || e).slice(0, 500) });
    current.repos[m.key] = { name: m.name, url: m.url, refs: null, error: String(e.message || e).slice(0, 300) };
  }
}

let changed = false;
const lines = [];
lines.push(`# 组员仓库只读检查报告 · ${today}`);
lines.push('');
lines.push(`- 检查时间：${current.checkedAt}`);
lines.push(`- 基线快照：${prevFile ? path.basename(prevFile) : '无（本次建立基线）'}`);
lines.push(`- 远端操作：仅 git ls-remote --heads（只读，不 clone/fetch/push）`);
lines.push('');
for (const m of MEMBERS) {
  const cur = current.repos[m.key];
  const old = prev?.repos?.[m.key];
  lines.push(`## ${m.name} · ${m.key}`);
  lines.push(`- 仓库：${m.url}`);
  if (!cur.refs) {
    lines.push(`- 状态：ERROR — ${cur.error || 'ls-remote failed'}`);
    lines.push('');
    continue;
  }
  const branches = Object.keys(cur.refs).sort();
  lines.push(`- 当前 heads：${branches.map((b) => `\`${b}\`=${cur.refs[b].slice(0, 12)}`).join(' · ') || '（无）'}`);
  if (!old || !old.refs) {
    lines.push(`- 对比：${prev ? '上一天无可用基线（首次记录或昨日检查失败）' : '基线建立（首次检查）'}`);
  } else {
    const oldBranches = Object.keys(old.refs).sort();
    const added = branches.filter((b) => !(b in old.refs));
    const removed = oldBranches.filter((b) => !(b in cur.refs));
    const moved = branches.filter((b) => b in old.refs && old.refs[b] !== cur.refs[b]);
    if (!added.length && !removed.length && !moved.length) {
      lines.push(`- 对比：无变化`);
    } else {
      changed = true;
      lines.push(`- 对比：**有差异**`);
      if (moved.length) lines.push(`  - 更新分支：` + moved.map((b) => `\`${b}\` ${old.refs[b].slice(0, 10)} → ${cur.refs[b].slice(0, 10)}`).join('；'));
      if (added.length) lines.push(`  - 新增分支：` + added.map((b) => `\`${b}\`=${cur.refs[b].slice(0, 12)}`).join('；'));
      if (removed.length) lines.push(`  - 删除分支：` + removed.map((b) => `\`${b}\``).join('；'));
    }
  }
  lines.push('');
}
if (errors.length) {
  lines.push('## 检查错误');
  for (const e of errors) lines.push(`- ${e.name} (${e.key})：${e.error.replace(/\s+/g, ' ').slice(0, 240)}`);
  lines.push('');
}
lines.push(`**结论：${changed ? '检测到仓库变化，需要观察变更并判断是否更新 PPT。' : (errors.length ? '存在检查错误，其余仓库无变化。' : '相比上一天快照无变化，无需修改 PPT。')}**`);
const reportPath = path.join(REPORTS, `${today}.md`);
fs.writeFileSync(reportPath, lines.join('\n') + '\n', 'utf8');
// Update today's snapshot (overwrite same-day snapshot is safe: it records latest read-only state)
fs.writeFileSync(todayFile, JSON.stringify(current, null, 2), 'utf8');
console.log(lines.join('\n'));
console.log(`\n[check-members] report: ${reportPath}`);
console.log(`[check-members] snapshot: ${todayFile}`);
console.log(`[check-members] changed=${changed} errors=${errors.length}`);
process.exit(0);
