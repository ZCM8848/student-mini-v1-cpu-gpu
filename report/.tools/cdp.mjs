import { writeFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import path from 'node:path';

const PORT = Number(process.env.CDP_PORT || 9333);
const chromePath = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
async function getJson(url, opts) { const r = await fetch(url, opts); if (!r.ok) throw new Error(url + ' ' + r.status); return r.json(); }

async function ensureChrome(profileDir) {
  try { return await getJson('http://127.0.0.1:' + PORT + '/json/version'); } catch {}
  const args = ['--headless=new', '--disable-gpu', '--no-sandbox', '--no-first-run', '--no-default-browser-check',
    '--remote-debugging-port=' + PORT, '--remote-allow-origins=*', '--user-data-dir=' + profileDir,
    '--allow-file-access-from-files', '--disable-background-networking', 'about:blank'];
  const p = spawn(chromePath, args, { detached: true, stdio: 'ignore' });
  p.unref();
  for (let i = 0; i < 80; i++) { await sleep(500); try { return await getJson('http://127.0.0.1:' + PORT + '/json/version'); } catch {} }
  throw new Error('Chrome did not start on ' + PORT);
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener('open', () => res());
      this.ws.addEventListener('error', () => rej(new Error('ws error')));
    });
    this.ws.addEventListener('message', (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id) {
        const p = this.pending.get(m.id);
        this.pending.delete(m.id);
        if (p) { if (m.error) p.rej(new Error(JSON.stringify(m.error))); else p.res(m.result); }
      }
    });
  }
  async send(method, params = {}) {
    await this.ready;
    const id = ++this.id;
    return new Promise((res, rej) => { this.pending.set(id, { res, rej }); this.ws.send(JSON.stringify({ id, method, params })); });
  }
  close() { this.ws.close(); }
}

async function printOne(htmlPath, pdfPath, mode) {
  const profileDir = path.resolve('.chrome-flow');
  await ensureChrome(profileDir);
  const fileUrl = 'file:///' + path.resolve(htmlPath).replace(/\\/g, '/');
  let target;
  try { target = await getJson('http://127.0.0.1:' + PORT + '/json/new?' + encodeURIComponent(fileUrl), { method: 'PUT' }); }
  catch (e) { target = await getJson('http://127.0.0.1:' + PORT + '/json/new?' + encodeURIComponent(fileUrl)); }
  const cdp = new CDP(target.webSocketDebuggerUrl);
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  // Poll for document and media completion rather than relying on one load event.
  for (let i = 0; i < 120; i++) {
    await sleep(300);
    try {
      const r = await cdp.send('Runtime.evaluate', {
        expression: 'JSON.stringify({ready:document.readyState, fonts: !!document.fonts, images:[...document.images].filter(i=>!i.complete).length})',
        returnByValue: true
      });
      if (r.result && r.result.value) {
        const s = JSON.parse(r.result.value);
        if (s.ready === 'complete' && s.images === 0) break;
      }
    } catch {}
  }
  try {
    await cdp.send('Runtime.evaluate', {
      expression: '(async()=>{ if(document.fonts && document.fonts.ready) await document.fonts.ready; await Promise.all(Array.from(document.images).map(i=>i.complete?Promise.resolve():new Promise(r=>{i.onload=i.onerror=()=>r();}))); return true; })()',
      awaitPromise: true, returnByValue: true
    });
  } catch {}
  await sleep(700);
  const footer = '<div style="width:100%; padding:0 20mm; font-family:Microsoft YaHei,Segoe UI,sans-serif; font-size:8.5px; color:#716b5e; display:flex; justify-content:space-between; align-items:center;"><span>两颗芯片，一种答案 &nbsp;·&nbsp; student-mini-v1 CPU + GPU</span><span><span class="pageNumber"></span></span></div>';
  const cm = process.env.CDP_MARGIN_IN ? Number(process.env.CDP_MARGIN_IN) : (mode === 'plain' ? 0 : 0.866);
  const preferCss = process.env.CDP_PREFER_CSS !== '0';
  const opts = {
    printBackground: true,
    preferCSSPageSize: preferCss,
    displayHeaderFooter: mode !== 'plain',
    headerTemplate: '<span></span>',
    footerTemplate: footer,
    marginTop: mode === 'plain' ? 0 : cm,
    marginBottom: mode === 'plain' ? 0 : cm,
    marginLeft: mode === 'plain' ? 0 : cm,
    marginRight: mode === 'plain' ? 0 : cm,
    paperWidth: 8.27,
    paperHeight: 11.69,
    scale: 1,
    pageRanges: ''
  };
  const res = await cdp.send('Page.printToPDF', opts);
  await writeFile(pdfPath, Buffer.from(res.data, 'base64'));
  cdp.close();
  try { await fetch('http://127.0.0.1:' + PORT + '/json/close/' + target.id); } catch {}
  console.log('printed', pdfPath);
}

const [,, modeArg, input, output] = process.argv;
if (!modeArg || !input || !output) { console.error('Usage: node cdp.mjs pdf|pdf-plain <html> <pdf>'); process.exit(1); }
const mode = modeArg === 'pdf-plain' ? 'plain' : 'footer';
await printOne(input, output, mode).catch(e => { console.error(e); process.exit(1); });
