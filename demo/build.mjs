// Build the single-file, offline deck: demo/index.html
// Usage: node demo/build.mjs
import { readFile, writeFile } from 'node:fs/promises';

const read = (name) => readFile(new URL(name, import.meta.url), 'utf8');
const [css, mainSlides, appendixSlides, js] = await Promise.all([
  read('./src/style.css'),
  read('./src/slides-main.html'),
  read('./src/slides-appendix.html'),
  read('./src/app.js'),
]);
const slides = mainSlides.trim() + '\n\n' + appendixSlides.trim() + '\n';

const html = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="两颗芯片，一种答案 — student-mini-v1 CPU + GPU 团队答辩演示文稿（5 分钟陈述 + 5 分钟问答；后端动态演示 + 商业 EDA 交叉验证）">
<title>两颗芯片，一种答案 · 团队答辩演示</title>
<style>
${css}
</style>
</head>
<body>
<div id="viewport">
  <div id="stage">
    <div id="deck">
${slides}
    </div>
  </div>
</div>

<div class="progress" aria-hidden="true"><div class="progress-bar" id="progressBar"></div></div>

<div class="timer-hud" id="timerHud" role="status" aria-live="off">
  <i></i><b id="timerText">00:00</b><span>/ 05:00</span>
  <button type="button" data-act="timer-reset" title="重置计时">重置</button>
</div>

<div class="controls" role="toolbar" aria-label="演示控制">
  <button type="button" data-act="prev" title="上一页 (←)" aria-label="上一页">←</button>
  <span class="ctrl-pos" id="ctrlPos">01 / 20</span>
  <button type="button" data-act="next" title="下一页 (→ / 空格)" aria-label="下一页">→</button>
  <span class="ctrl-sep"></span>
  <button type="button" data-act="quick" title="快速跳转栏 (J)">跳转</button>
  <button type="button" data-act="overview" title="幻灯片总览 (O)">总览</button>
  <button type="button" data-act="notes" title="讲稿与提示 (N)">讲稿</button>
  <button type="button" data-act="timer" title="计时器 (T)">计时</button>
  <button type="button" data-act="fullscreen" title="全屏 (F)">全屏</button>
  <button type="button" data-act="help" title="帮助 (?)" aria-label="帮助">?</button>
</div>

<button type="button" class="quick-handle" id="quickToggle" data-act="quick" title="展开快速跳转栏 (J)" aria-label="展开快速跳转栏，快捷键 J">
  <span class="qh-bars" aria-hidden="true"><i></i><i></i><i></i></span>
  <span class="qh-txt">快速跳转</span>
</button>

<aside class="quick-nav" id="quickNav" aria-hidden="true" aria-label="快速跳转栏">
  <div class="qn-head">
    <div><b>快速跳转</b><span>QUICK NAV · 按 J 折叠</span></div>
    <button type="button" class="qn-close" data-act="close-quick" aria-label="折叠快速跳转栏">×</button>
  </div>
  <div class="qn-body" id="qnBody"></div>
  <div class="qn-foot"><kbd>J</kbd> 折叠 / 展开 · <kbd>O</kbd> 总览 · <kbd>N</kbd> 讲稿 · <kbd>Esc</kbd> 关闭</div>
</aside>

<aside class="notes" id="notes" aria-hidden="true" aria-label="讲稿与提示">
  <div class="notes-top">
    <div class="nt-k">PRESENTER NOTES / 讲稿提示</div>
    <button type="button" class="nt-close" data-act="close-notes" aria-label="关闭讲稿">×</button>
  </div>
  <div class="notes-body" id="notesBody"></div>
</aside>

<div class="overlay" id="overview" role="dialog" aria-modal="true" aria-label="幻灯片总览">
  <div class="overlay-head">
    <div>
      <h2>幻灯片总览</h2>
      <p>主陈述 <strong>21 页</strong>，约 <strong>4 分 45 秒</strong>，含团队工作总览、3 页物理版图/后端动态演示与商业 EDA 交叉验证；A1–A13 为问答备用与团队贡献档案（A12–A13）。点击任意卡片跳转，按 Esc 或 O 关闭。</p>
    </div>
    <button type="button" class="overlay-close" data-act="close-overview" aria-label="关闭总览">×</button>
  </div>
  <div class="ov-section">主陈述 · 约 4 分 45 秒 · 21 页</div>
  <div class="ov-grid" id="ovMain"></div>
  <div class="ov-section">问答备用与团队贡献档案 · 不计入 5 分钟主陈述 · A1–A13</div>
  <div class="ov-grid" id="ovAppendix"></div>
</div>

<div class="overlay" id="help" role="dialog" aria-modal="true" aria-label="操作帮助">
  <div class="help-box">
    <button type="button" class="help-close" data-act="close-help" aria-label="关闭帮助">×</button>
    <h2>操作与快捷键</h2>
    <p>建议按 <kbd>F</kbd> 全屏演示。鼠标移到屏幕底部显示控制条；按 <kbd>J</kbd> 展开/折叠左侧<strong>快速跳转栏</strong>，<kbd>O</kbd> 打开总览，<kbd>N</kbd> 打开讲稿，<kbd>T</kbd> 显示计时器；<kbd>Ctrl</kbd>+<kbd>P</kbd> 可导出每页 16:9 的 PDF。</p>
    <div class="help-keys">
      <div class="help-row"><span>下一页 / 上一页</span><span><kbd>空格</kbd> <kbd>→</kbd> <kbd>PgDn</kbd> / <kbd>←</kbd> <kbd>PgUp</kbd></span></div>
      <div class="help-row"><span>首页 / 末页</span><span><kbd>Home</kbd> / <kbd>End</kbd></span></div>
      <div class="help-row"><span>快速跳转栏（可折叠）</span><span><kbd>J</kbd> 或鼠标贴左边缘滑出标签</span></div>
      <div class="help-row"><span>幻灯片总览</span><span><kbd>O</kbd></span></div>
      <div class="help-row"><span>讲稿与提示</span><span><kbd>N</kbd></span></div>
      <div class="help-row"><span>计时器显示 / 重置</span><span><kbd>T</kbd> / 点击计时条“重置”</span></div>
      <div class="help-row"><span>全屏 / 帮助</span><span><kbd>F</kbd> / <kbd>?</kbd></span></div>
      <div class="help-row"><span>关闭浮层</span><span><kbd>Esc</kbd></span></div>
      <div class="help-row"><span>导出 PDF / 打印</span><span><kbd>Ctrl</kbd>+<kbd>P</kbd>（横向，每页一张）</span></div>
    </div>
    <p style="margin:10px 0 0"><strong>时间与节奏：</strong>主陈述 21 页约 4:45；计时条到 5:00 变红。第 02 页是团队工作总览（六位成员与四个方向）；物理版图/后端动态演示在第 05 页（单元行爆炸图）、第 16 页（天线消除折线图）、第 17 页（天线二极管放电过程）；商业 EDA 交叉验证在第 18 页。备用页 A1–A13 覆盖验证明细、模型与消融、芯片内部图版、速答卡、证据索引与团队贡献档案（A12–A13）。</p>
  </div>
</div>

<script>
${js}
</script>
</body>
</html>
`;

await writeFile(new URL('./index.html', import.meta.url), html, 'utf8');
console.log('Built demo/index.html:', (html.length / 1024).toFixed(1) + ' KB', '· slides:', (slides.match(/<section\b/g) || []).length);
