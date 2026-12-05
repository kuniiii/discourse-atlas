// Where one frame's canvas time goes, by drawing call (4 Dec 2026). The page: --url, or ATLAS_BASE_URL, or atlas-v3/
// served on 127.0.0.1 (checks/base.mjs).
//   node atlas-v3/checks/perf-ops.mjs [--url URL] [--hash HASH] [--dpr 1]
// Opens the page in a fresh headless Chrome at 1280 x 800, sets a few zoom levels with atlasDo.view, and draws each
// frame twice: once plain (draw() then a 1-pixel read, which makes Chrome rasterize the recorded frame), and once with
// every drawing call wrapped so that it is followed by a 1-pixel read: the time of each call including its raster, by
// call and by the style it used (a gradient or a colour). The read's own cost (measured on an empty call) is taken off.
import { execFileSync } from 'node:child_process';
import { pageBase } from './base.mjs';
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const { base: URL } = await pageBase();
const HASH = arg('--hash', '#in=0'), DPR = +arg('--dpr', 1);
const ab = (...a) => execFileSync('agent-browser', ['--session', 'p-ops', ...a], { encoding: 'utf8', timeout: 60000 }).trim();
try { ab('close'); } catch (e) { /* none */ }
let ws = '';
for (let k = 0; k < 5 && !ws.startsWith('ws'); k++) { await new Promise((r) => setTimeout(r, 1500)); try { ab('open', 'about:blank'); ws = ab('get', 'cdp-url').split('\n').pop(); } catch (e) { /* the daemon is still closing */ } }
const sock = new WebSocket(ws); await new Promise((r) => (sock.onopen = r));
let id = 0; const pend = new Map();
sock.onmessage = (m) => { const j = JSON.parse(m.data); if (j.id && pend.has(j.id)) { pend.get(j.id)(j); pend.delete(j.id); } };
const send = (method, params = {}, sessionId) => new Promise((r) => { const k = ++id; pend.set(k, r); sock.send(JSON.stringify({ id: k, method, params, sessionId })); });
const { result: { targetId } } = await send('Target.createTarget', { url: 'about:blank' });
const { result: { sessionId: S } } = await send('Target.attachToTarget', { targetId, flatten: true });
await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: DPR, mobile: false }, S);
await send('Page.navigate', { url: URL + '?ops=' + Date.now() + HASH }, S);
const ev = async (e) => { const r = await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }, S); if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails).slice(0, 500)); return r.result.result.value; };
for (let k = 0; k < 100; k++) { await new Promise((r) => setTimeout(r, 200)); if (await ev('!!window.atlasDo')) break; }
await new Promise((r) => setTimeout(r, 1500));
const out = await ev(`(async () => {
  const cv = [...document.querySelectorAll('canvas')].sort((a, b) => b.width * b.height - a.width * a.height)[0], c = cv.getContext('2d');
  const flush = () => c.getImageData(0, 0, 1, 1);
  const s0 = atlasState().view, res = [];
  const names = ['drawImage', 'strokeText', 'fillText', 'stroke', 'fill', 'fillRect', 'arc', 'strokeRect', 'putImageData'];
  for (const k of [1, 1.6, 2.5, 4, 7, 12, 20]) {
    atlasDo.view(k, 0.5, 0.42); await new Promise((r) => setTimeout(r, 400));
    // plain: draw and rasterize, 5 times
    const plain = [];
    for (let n = 0; n < 5; n++) { flush(); const t0 = performance.now(); atlasDo.view(k, 0.5, 0.42); const t1 = performance.now(); flush(); plain.push([t1 - t0, performance.now() - t1]); }
    plain.sort((a, b) => a[0] + a[1] - b[0] - b[1]);
    // the read's own cost
    let t = performance.now(); for (let n = 0; n < 50; n++) flush(); const fl = (performance.now() - t) / 50;
    // wrapped
    const orig = {}, by = {};
    for (const m of names) { orig[m] = c[m]; c[m] = function (...a) {
      const st = m === 'strokeText' || m === 'stroke' || m === 'strokeRect' ? c.strokeStyle : c.fillStyle, kind = m + (typeof st === 'object' ? ' (gradient)' : '');
      const t0 = performance.now(); const r = orig[m].apply(this, a); flush(); const d = performance.now() - t0 - fl;
      const b = by[kind] || (by[kind] = { n: 0, ms: 0 }); b.n++; b.ms += d; return r; }; }
    const t2 = performance.now(); atlasDo.view(k, 0.5, 0.42); const wrapped = performance.now() - t2;
    for (const m of names) delete c[m];
    res.push({ k, jsMs: +plain[2][0].toFixed(2), rasterMs: +plain[2][1].toFixed(2), wrappedMs: +wrapped.toFixed(1), readMs: +fl.toFixed(3),
      by: Object.entries(by).sort((a, b) => b[1].ms - a[1].ms).map(([n, b]) => n + ' x' + b.n + ' ' + b.ms.toFixed(1) + ' ms') });
  }
  return res;
})()`);
for (const r of out) console.log(`k ${r.k}: js ${r.jsMs} ms + raster ${r.rasterMs} ms | wrapped ${r.wrappedMs} (read ${r.readMs})\n   ` + r.by.join('\n   '));
await send('Target.closeTarget', { targetId });
sock.close(); try { ab('close'); } catch (e) { /* closed */ }
