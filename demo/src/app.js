/* app.js — orchestration, theme, scroll, trace controls, DOM instrumentation */
(function () {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const clamp = U.clamp;
  try { if ('scrollRestoration' in history) history.scrollRestoration = 'manual'; } catch (e) { }
  const secs = $$('.sec');
  const rail = $('#rail');
  const hudSec = $('#hudSec'), hudName = $('#hudName'), hudCoord = $('#hudCoord');
  const HUD = ['P3 优化 × 双芯片签核', 'P3 占 78.7% · soft-float 71.7%', 'p3_dot4 13,892 gates · 79,516 µm²',
    '1.8515× · P3 5.558× · 0 失配', '438 → 0 · 1271 → 0', '+0.3122 / +0.0459 ns', '195.93 / 1304.98 mW',
    '8,000 checks · 0 mismatch', '91 commits · 24.8 days', '5200 × 4600 µm',
    'PT CPU +0.385 / GPU −0.102 ns', '1,127 / 483 DPW · 95.35% yield'];
  let sec = 0, prog = 0, theme = 'dark', lastSec = -1;
  let zeroStart = -1, zeroDone = false;
  let chartAcc = 0;

  /* ---------------------------------------------------------------- boot */
  GL.setTheme(true);
  let glOK = false;
  try { glOK = GL.init(); } catch (e) { console.error(e); }
  if (glOK) { Scenes.init(); }
  const boot = $('#boot');
  const bootOff = () => { if (boot && !boot.classList.contains('done')) { boot.classList.add('done'); setTimeout(() => boot.remove(), 1000); } };
  setTimeout(bootOff, U.reduced ? 100 : 650);

  /* ---------------------------------------------------------------- theme */
  try { theme = localStorage.getItem('meridian-theme') || 'dark'; } catch (e) { }
  function applyTheme(t, persist) {
    theme = t;
    document.documentElement.dataset.theme = t;
    const light = t === 'light';
    Scenes.setTheme(light);
    if (glOK) GL.setTheme(light);
    Charts.invalidate();
    const meta = document.querySelector('meta[name=theme-color]');
    if (meta) meta.setAttribute('content', light ? '#eef2fb' : '#04050d');
    const btn = $('#themeBtn'); if (btn) btn.setAttribute('aria-pressed', String(light));
    if (persist) { try { localStorage.setItem('meridian-theme', t); } catch (e) { } }
    paintTheme();
  }
  function paintTheme() { /* canvas redraw happens next frame; chart cache invalidated */ }
  applyTheme(theme, false);
  $('#themeBtn').addEventListener('click', () => applyTheme(theme === 'dark' ? 'light' : 'dark', true));

  /* ---------------------------------------------------------------- reveal */
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(es => {
      for (const e of es) if (e.isIntersecting) e.target.classList.add('in');
    }, { rootMargin: '-8% 0px -18%' });
    secs.forEach(s => io.observe(s));
  } else secs.forEach(s => s.classList.add('in'));
  secs[0].classList.add('in');

  /* ---------------------------------------------------------------- rail & HUD */
  const railLinks = $$('#rail a');
  function setUI(n) {
    if (n === lastSec) return;
    lastSec = n;
    railLinks.forEach(a => a.classList.toggle('on', a.dataset.sec === 's' + n));
    const s = secs[n];
    hudSec.textContent = String(n).padStart(2, '0');
    hudName.textContent = s.dataset.name || '';
    hudCoord.textContent = HUD[n] || '';
    document.getElementById('hud').classList.toggle('off', [3, 4, 5, 6, 8, 10, 11].includes(n));
    if (n === 4) { Scenes.antInfo().start = -1; }
    if (n === 7) { zeroStart = -1; zeroDone = false; $('#zeroCount').textContent = '0'; }
  }
  function scrollToSec(n) {
    const el = secs[n]; if (!el) return;
    window.scrollTo({ top: el.offsetTop + 2, behavior: U.reduced ? 'auto' : 'smooth' });
  }
  railLinks.forEach(a => a.addEventListener('click', e => {
    e.preventDefault(); scrollToSec(+a.dataset.sec.slice(1));
  }));
  $('#brand') && $('#brand').addEventListener('click', e => { e.preventDefault(); scrollToSec(0); });
  document.querySelector('.brand').addEventListener('click', e => { e.preventDefault(); scrollToSec(0); });

  function computeScroll() {
    const y = window.scrollY + innerHeight * .48;
    let n = 0;
    for (let i = 0; i < secs.length; i++) {
      const r = secs[i].getBoundingClientRect();
      const top = r.top + window.scrollY;
      if (top <= y + innerHeight * .12) n = i;
    }
    const r = secs[n];
    const top = r.offsetTop;
    prog = clamp((y - top) / Math.max(1, r.offsetHeight), 0, 1);
    sec = n;
    setUI(n);
  }
  function progressBar() {
    const max = document.documentElement.scrollHeight - innerHeight;
    $('#progressBar').style.width = (max > 0 ? clamp(scrollY / max, 0, 1) * 100 : 0) + '%';
  }
  window.addEventListener('scroll', () => { computeScroll(); progressBar(); }, { passive: true });
  progressBar(); computeScroll();

  /* ---------------------------------------------------------------- keyboard */
  window.addEventListener('keydown', e => {
    if (e.target.matches && e.target.matches('input,textarea')) return;
    if (e.key === 't' || e.key === 'T') { applyTheme(theme === 'dark' ? 'light' : 'dark', true); }
    else if (e.key === 'ArrowDown' || e.key === 'PageDown') { e.preventDefault(); scrollToSec(Math.min(11, sec + 1)); }
    else if (e.key === 'ArrowUp' || e.key === 'PageUp') { e.preventDefault(); scrollToSec(Math.max(0, sec - 1)); }
    else if (e.key === 'Home') { e.preventDefault(); scrollToSec(0); }
    else if (e.key === 'End') { e.preventDefault(); scrollToSec(11); }
    else if (e.key === 'Escape') { closeLightbox(); guide.classList.remove('open'); }
    else if (e.key === ' ' && sec === 3) { e.preventDefault(); const p = Scenes.togglePlay(); playBtn.classList.toggle('on', p); }
  });

  /* ---------------------------------------------------------------- cursor */
  const cursor = $('#cursor');
  if (matchMedia('(pointer:fine)').matches) {
    document.documentElement.classList.add('has-cursor');
    let cx = innerWidth / 2, cy = innerHeight / 2, tx = cx, ty = cy;
    addEventListener('mousemove', e => {
      tx = e.clientX; ty = e.clientY;
      GL.setMouse((e.clientX / innerWidth - .5) * 2, (e.clientY / innerHeight - .5) * 2);
      const hot = e.target.closest && e.target.closest('a,button,.shot,.mode,.speed button,#themeBtn');
      cursor.classList.toggle('hot', !!hot);
    }, { passive: true });
    (function loopCursor() {
      cx += (tx - cx) * .28; cy += (ty - cy) * .28;
      cursor.style.transform = `translate(${cx}px,${cy}px) translate(-50%,-50%)`;
      requestAnimationFrame(loopCursor);
    })();
    document.addEventListener('mouseleave', () => cursor.classList.add('hide'));
    document.addEventListener('mouseenter', () => cursor.classList.remove('hide'));
  }

  /* ---------------------------------------------------------------- drag */
  const cv = GL.canvas;
  let dragging = false, px = 0, py = 0, dragX = 0, dragY = 0;
  cv.addEventListener('pointerdown', e => {
    if (e.pointerType === 'touch') return;
    dragging = true; px = e.clientX; py = e.clientY;
    cv.setPointerCapture && cv.setPointerCapture(e.pointerId);
    cv.style.cursor = 'grabbing';
  });
  cv.addEventListener('pointermove', e => {
    if (!dragging) return;
    dragX = clamp(dragX + (e.clientX - px) * .0032, -1.15, 1.15);
    dragY = clamp(dragY + (e.clientY - py) * .0022, -.55, .55);
    px = e.clientX; py = e.clientY;
    Scenes.setDrag(dragX, dragY);
  });
  const endDrag = () => { dragging = false; cv.style.cursor = ''; };
  cv.addEventListener('pointerup', endDrag); cv.addEventListener('pointercancel', endDrag);
  cv.addEventListener('dblclick', () => { dragX = dragY = 0; Scenes.setDrag(0, 0); });
  // touch: horizontal drag only, let vertical scroll pass
  let touch = null;
  cv.addEventListener('pointerdown', e => { if (e.pointerType === 'touch') touch = { x: e.clientX, y: e.clientY, dx: 0, dy: 0 }; });
  cv.addEventListener('pointermove', e => {
    if (!touch || e.pointerType !== 'touch') return;
    touch.dx = e.clientX - touch.x; touch.dy = e.clientY - touch.y;
    if (Math.abs(touch.dx) > 12 && Math.abs(touch.dx) > Math.abs(touch.dy)) {
      Scenes.setDrag(clamp(dragX + touch.dx * .004, -1, 1), dragY);
    }
  }, { passive: true });
  cv.addEventListener('pointerup', e => {
    if (touch && Math.abs(touch.dx) > 12 && Math.abs(touch.dx) > Math.abs(touch.dy)) {
      dragX = clamp(dragX + touch.dx * .004, -1, 1);
    }
    touch = null;
  });

  /* ---------------------------------------------------------------- dual / power controls */
  $$('.dual-modes .mode').forEach(b => b.addEventListener('click', () => {
    $$('.dual-modes .mode').forEach(x => x.classList.toggle('on', x === b));
    const m = +b.dataset.mode; Scenes.setMode(m);
    $('#dualCaption').textContent = ['结构 · 真实宏单元位置', '金属层 · 按真实层线长抽样', '密度 · 布线密度热图'][m];
  }));
  $$('.power-mode button').forEach(b => b.addEventListener('click', () => {
    $$('.power-mode button').forEach(x => x.classList.toggle('on', x === b));
    Scenes.setField(+b.dataset.field);
  }));

  /* ---------------------------------------------------------------- trace UI */
  const traceCycle = $('#traceCycle'), traceEvent = $('#traceEvent'), playBtn = $('#tracePlay');
  const traceFill = $('#traceFill');
  playBtn.addEventListener('click', () => { const p = Scenes.togglePlay(); playBtn.classList.toggle('on', p); });
  $$('.speed button').forEach(b => b.addEventListener('click', () => {
    $$('.speed button').forEach(x => x.classList.toggle('on', x === b));
    Scenes.setSpeed(+b.dataset.speed);
  }));
  $('.scrub').addEventListener('click', e => {
    const r = e.currentTarget.getBoundingClientRect();
    const f = clamp((e.clientX - r.left) / r.width, 0, 1);
    Scenes.seekTrace(f);
  });
  Scenes.onTrace = TR => {
    traceCycle.textContent = U.pad(TR.cycle);
    traceEvent.textContent = TR.idx;
    traceFill.style.width = (TR.pos * 100).toFixed(2) + '%';
    playBtn.classList.toggle('on', TR.playing);
  };
  // wave playhead footer
  function waveFooter(time) {
    const W = D.trace.wave.wishbone, n = W.length, i = Math.floor(time * 2.4) % n;
    $('#waveTag').textContent = W[i].tag;
    $('#waveCycle').textContent = 'CYC ' + W[i].cyc;
  }

  /* ---------------------------------------------------------------- ant UI */
  const antCpu = $('#antCpu'), antGpu = $('#antGpu'), antRound = $('#antRound'), antStage = $('#antStage');
  Scenes.onAnt = A => {
    antCpu.textContent = A.cpu; antGpu.textContent = A.gpu;
    antRound.textContent = 'R' + A.round;
    antStage.textContent = A.cpuStage || A.gpuStage;
    S_antRound = A.round;
  };
  let S_antRound = 0;

  // critical path decomposition (real stage increments)
  (() => {
    const sum = D.sta.cpu.summary || {};
    const rows = [
      ['launch clk', sum.launch_clock_ns], ['clk → Q', sum.clk_to_q_ns],
      ['logic cell', sum.logic_cell_ns], ['buffer', sum.buffer_cell_ns], ['wire net', sum.wire_net_ns]
    ].filter(r => r[1] != null);
    const max = Math.max(...rows.map(r => r[1]), .001);
    const host = document.getElementById('pathBars');
    rows.forEach(([k, v]) => {
      const el = document.createElement('div'); el.className = 'pb';
      el.innerHTML = `<span>${k}</span><i style="--w:${Math.max(3, v / max * 100)}%"></i><b>${v.toFixed(2)} ns</b>`;
      host.appendChild(el);
    });
  })();

  /* ---------------------------------------------------------------- zero counter */
  const zeroEl = $('#zeroCount');
  function zeroAnim(now, dt) {
    if (sec !== 7) return;
    if (zeroStart < 0) { zeroStart = now; zeroDone = false; }
    const t = clamp((now - zeroStart) / 2.8, 0, 1);
    const e = 1 - Math.pow(1 - t, 3);
    zeroEl.textContent = U.int(178531625 * e);
    if (t >= 1) zeroDone = true;
  }

  /* ---------------------------------------------------------------- git hover */
  const tip = $('#gitTip'), tB = tip.querySelector('b'), tS = tip.querySelector('span'), tI = tip.querySelector('i');
  addEventListener('mousemove', e => {
    if (sec !== 8) { tip.classList.remove('on'); return; }
    const n = Scenes.gitPick(e.clientX, e.clientY);
    if (!n) { tip.classList.remove('on'); return; }
    tip.classList.add('on');
    const d = new Date(n.t * 1000);
    tB.textContent = n.h.slice(0, 8);
    tS.textContent = n.s;
    tI.textContent = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} · ${n.churn.toLocaleString('en-US')} lines changed · lane ${n.lane}`;
    const w = 340;
    tip.style.transform = `translate(${Math.min(innerWidth - w, e.clientX + 16)}px,${Math.max(80, e.clientY - 40)}px)`;
  }, { passive: true });

  /* ---------------------------------------------------------------- lightbox + guide */
  const lb = $('#lightbox'), lbImg = $('#lbImg'), lbCap = $('#lbCap'), lbNote = $('#lbNote');
  const NOTES = {
    cpu_die: 'CPU v5 全芯片 · DEF + GDS 实渲染 · 学术插图调色',
    cpu_core: 'CPU 核心走廊 · 5 µm/px · 版图密度',
    gpu_3d: 'Vortex GPU GDS 叠层 · 1 px = 1 µm · z 轴夸张',
    gpu_met2: 'GPU MET2 局部走线 · 600 × 600 µm · 0.1 µm/px',
    fig36: '第一性原理手算物理模型 vs EDA 签核仿真 · exp17 (B1 & B3)',
    fig37: 'GPU P3 纯软件优化、9 变体消融与双平台 A+D 满分对照 · exp18'
  };
  function openLightbox(key, cap) {
    const shot = document.querySelector('.shot[data-img="' + key + '"] img');
    if (!shot) return;
    lbImg.src = shot.src; lbImg.alt = cap || key;
    lbCap.textContent = cap || key; lbNote.textContent = NOTES[key] || 'evidence';
    lb.classList.add('open'); document.body.classList.add('lock');
  }
  function closeLightbox() { lb.classList.remove('open'); document.body.classList.remove('lock'); }
  $$('.shot').forEach(b => b.addEventListener('click', () => openLightbox(b.dataset.img, b.dataset.cap)));
  lb.addEventListener('click', e => { if (e.target === lb || e.target.classList.contains('lb-close')) closeLightbox(); });
  const guide = $('#guide');
  $('#guideBtn').addEventListener('click', () => guide.classList.toggle('open'));
  $('#guideClose').addEventListener('click', () => guide.classList.remove('open'));

  /* ---------------------------------------------------------------- resize + loop */
  let rw = 0;
  addEventListener('resize', () => {
    clearTimeout(rw);
    rw = setTimeout(() => { if (glOK) GL.resize(); Charts.resize(); computeScroll(); }, 120);
  });
  document.addEventListener('visibilitychange', () => { last = performance.now(); });

  let time = 0, last = performance.now(), lastChart = 0;
  function loop(now) {
    const dt = Math.min(.05, Math.max(0, (now - last) / 1000)); last = now; time += dt;
    if (glOK) {
      Scenes.update(dt, time, sec, prog);
      GL.render(dt, time);
    }
    if (now - lastChart > 48) {
      Charts.frame(time, sec, { round: S_antRound });
      waveFooter(time);
      lastChart = now;
    }
    zeroAnim(now, dt);
    if (sec === 4) { /* chart uses callback round */ }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);

  // opening from a deep link
  if (location.hash && /^#s\d{1,2}$/.test(location.hash)) {
    const n = +location.hash.slice(2);
    setTimeout(() => scrollToSec(n), 120);
  }
  // debug handle (harmless, useful for QA)
  window.__MERIDIAN = { Scenes, GL, Charts, setSec: scrollToSec, state: () => ({ sec, prog, theme }) };
})();
