// Frame intervals for pan, zoom and hover in three focus states, on a laptop's Chrome (attempt 12, the diagnosis).
// Needs a Chrome remote-debugging port on 127.0.0.1 (--cdp PORT). The page: --page URL (a URL that Chrome can reach),
// or ATLAS_BASE_URL, or atlas-v3/ served on 127.0.0.1 here (checks/base.mjs; only reachable by a Chrome on this machine).
//   node atlas-v3/checks/focus-bench.mjs --cdp 9341 [--states none,region,spot] [--ops pan,zoom,hover]
//        [--exps base,nosnap,...] [--reps 2] [--page URL] [--w 1800 --h 1038 --dpr 2] [--name NAME]
// Input goes through Chrome's own pipeline (Input.dispatchMouseEvent), 8 ms apart, as a trackpad sends it.
// Per op: rAF intervals (median, p95, share over 20 ms, over 50 ms) between the first and the last input, and the
// page's own frame log (window.atlasFrames: JS ms and kind of each draw).
import fs from 'node:fs';
import path from 'node:path';
import { pageBase } from './base.mjs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const PORT = arg('--cdp', '9341'), W = +arg('--w', 1800), H = +arg('--h', 1038), DPR = +arg('--dpr', 2), REPS = +arg('--reps', 2);
const { base: BASEURL } = await pageBase(process.argv, '--page');
const PETER = '#c=10c&w=2026-07.2026-09&s=none&b=none&z=2.880,0.6857,0.2292&t=focus&pl=r6&wc=spot&fp=replace&j=%7B%22pal%22%3A%22mauve%22%2C%22r%22%3A0.85%2C%22emph%22%3A1%2C%22smooth%22%3A%22none%22%2C%22lean%22%3Atrue%2C%22lev%22%3A10%2C%22ld%22%3A0.45%2C%22rbox%22%3Atrue%7D&in=0';
const STATES = arg('--states', 'none,region,spot').split(','), OPS = arg('--ops', 'pan,zoom,hover').split(','), EXPS = arg('--exps', 'base').split(',');
const SPOT = arg('--spot', 'collaboration');
const NAME = arg('--name', 'a12');
const here = path.dirname(new URL(import.meta.url).pathname);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// experiments: code run in the page after load (prototype patches; nothing in the page itself changes)
const EXP = {
  base: '',
  nosnap: 'window.atlasNoSnap = true;',
  nobase: 'window.atlasNoBaseCache = true;',
  // the dim: the paper over the rest (fill of a Path2D, evenodd) and DIM_IN inside a spot (fill of a Path2D)
  nodim: `{ const P = CanvasRenderingContext2D.prototype, f = P.fill; P.fill = function (a, b) { if (a instanceof Path2D) return; return f.apply(this, arguments); }; }`,
  // the outline: stroke of a Path2D at alpha 0.9 (contours are stroked at 0.5 and stay)
  nooutline: `{ const P = CanvasRenderingContext2D.prototype, s = P.stroke; P.stroke = function (a) { if (a instanceof Path2D && this.globalAlpha > 0.85) return; return s.apply(this, arguments); }; }`,
  nofocus: `{ const P = CanvasRenderingContext2D.prototype, f = P.fill, s = P.stroke; P.fill = function (a) { if (a instanceof Path2D) return; return f.apply(this, arguments); }; P.stroke = function (a) { if (a instanceof Path2D && this.globalAlpha > 0.85) return; return s.apply(this, arguments); }; }`,
  noground: `{ const P = CanvasRenderingContext2D.prototype, d = P.drawImage; P.drawImage = function (src) { if (src && src.width <= 1300 && src.height <= 1300 && arguments.length === 5) return; return d.apply(this, arguments); }; }`,
  nocontours: `{ const P = CanvasRenderingContext2D.prototype, s = P.stroke; P.stroke = function (a) { if (a instanceof Path2D && this.globalAlpha < 0.6) return; return s.apply(this, arguments); }; }`,
  nodots: `{ const P = CanvasRenderingContext2D.prototype, f = P.fill; P.fill = function () { if (arguments.length === 0) return; return f.apply(this, arguments); }; }`,
  nohalo: `CanvasRenderingContext2D.prototype.strokeText = function () {};`,
  notext: `CanvasRenderingContext2D.prototype.strokeText = function () {}; CanvasRenderingContext2D.prototype.fillText = function () {};`,
  // the titles in place and the other spots' labels are 12 px mark fonts
  notitles: `{ const P = CanvasRenderingContext2D.prototype, st = P.strokeText, ft = P.fillText; P.strokeText = function () { if (/ 12px /.test(this.font)) return; return st.apply(this, arguments); }; P.fillText = function () { if (/ 12px /.test(this.font)) return; return ft.apply(this, arguments); }; }`,
};

function cdp(wsUrl) {
  const ws = new WebSocket(wsUrl);
  let id = 0;
  const pending = new Map(), listeners = [];
  ws.onmessage = (m) => {
    const j = JSON.parse(m.data);
    if (j.id && pending.has(j.id)) { const p = pending.get(j.id); pending.delete(j.id); j.error ? p.rej(new Error(p.method + ': ' + j.error.message)) : p.res(j.result); return; }
    for (const l of listeners) l(j);
  };
  const ready = new Promise((r, e) => { ws.onopen = r; ws.onerror = e; });
  const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const k = ++id; pending.set(k, { res, rej, method }); ws.send(JSON.stringify({ id: k, method, params, sessionId })); });
  return { ready, send, on: (f) => listeners.push(f), close: () => ws.close() };
}

const q = (a, p) => { if (!a.length) return NaN; const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; };
const r1 = (x) => Math.round(x * 10) / 10;

const wsUrl = (await (await fetch('http://127.0.0.1:' + PORT + '/json/version')).json()).webSocketDebuggerUrl;
const B = cdp(wsUrl); await B.ready;
const version = (await B.send('Browser.getVersion')).product;

const REC = `(() => { const R = window.__rf = { t: [], on: true, f0: (window.atlasFrames || []).length }; const loop = (ts) => { R.t.push(ts); if (R.on) requestAnimationFrame(loop); }; requestAnimationFrame(loop); })()`;

async function openPage(state, exp) {
  const { targetId } = await B.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId: S } = await B.send('Target.attachToTarget', { targetId, flatten: true });
  const send = (m, p) => B.send(m, p, S);
  const ev = async (expr) => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(expr.slice(0, 80) + ': ' + JSON.stringify(r.exceptionDetails).slice(0, 300)); return r.result.value; };
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: DPR, mobile: false });
  await send('Emulation.setFocusEmulationEnabled', { enabled: true });
  await send('Page.bringToFront');
  await send('Page.addScriptToEvaluateOnNewDocument', { source: "window.__errs = []; addEventListener('error', (e) => window.__errs.push(String(e.message)));" });
  const hash = state === 'none' ? PETER.replace('&pl=r6', '') : PETER;
  await send('Page.navigate', { url: BASEURL + hash });
  for (let k = 0; k < 100; k++) { await sleep(200); try { if (await ev('!!(window.atlasState && window.atlasDo && window.atlasFrames)')) break; } catch (e) { /* loading */ } }
  await sleep(1500);
  let spot = null;
  if (state === 'spot') { spot = await ev(`atlasDo.clickWord(${JSON.stringify(SPOT)})`); await sleep(2500); }
  if (EXP[exp]) await ev(EXP[exp]);
  if (PROBE) await ev(PROBE_JS);
  await ev('atlasDo.view && null');
  await sleep(1200);
  const info = await ev(`(() => { const s = atlasState(); const c = document.querySelector('canvas'); return { focus: s.focus, k: +s.view.k.toFixed(3), cw: c.width, ch: c.height, titles: (s.drawnKinds || []).join('') }; })()`);
  info.errs = await ev('(window.__errs || []).join(" / ")');
  if (PROBE) info.probeIdle = r1(await ev('window.__probeIdle'));
  return { S, send, ev, targetId, info, spot };
}

const TRACE = !argv.includes('--notrace'), PROBE = argv.includes('--probe');
/* the GPU probe: right after each draw, the map canvas is copied into a WebGL texture and one pixel read back. The read
   waits until the GPU has finished the frame's drawing, so its time is the GPU's cost of that frame (plus a fixed copy
   cost, measured at rest as window.__probeIdle). A headless Chrome does not wait for the GPU between frames, so its
   frame intervals hide GPU time; this makes it visible. WebGL reads do not count as 2D readbacks (the canvas stays on
   the GPU). */
const PROBE_JS = `(() => {
  const map = document.querySelector('canvas'), gc = document.createElement('canvas'), gl = gc.getContext('webgl');
  const tex = gl.createTexture(), fb = gl.createFramebuffer(), px = new Uint8Array(4);
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  const probe = () => { const t = performance.now(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, map); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now() - t; };
  const idle = []; for (let k = 0; k < 12; k++) idle.push(probe()); idle.sort((a, b) => a - b); window.__probeIdle = idle[6];
  const F = window.atlasFrames, push = Array.prototype.push;
  // which frames copied the cached base (a drawImage from the canvas 200 px larger than the view on each side)
  window.__bh = 0; const di = CanvasRenderingContext2D.prototype.drawImage, BW = map.width + 800;
  CanvasRenderingContext2D.prototype.drawImage = function (src) { if (this.canvas === map && src && src.width === BW) window.__bh++; if (this.canvas !== map && this.canvas && this.canvas.width === BW) window.__bb = (window.__bb || 0) + 1; return di.apply(this, arguments); };
  let bh0 = 0, bb0 = 0;
  F.push = function (row) { row.push(+probe().toFixed(2)); if (row[2] === 'full') row[2] = window.__bh > bh0 ? 'full-cached' : 'full-direct'; bh0 = window.__bh; if ((window.__bb || 0) > bb0) row[2] += '+build'; bb0 = window.__bb || 0; return push.call(this, row); };
  return window.__probeIdle;
})()`;
async function traceStart() {
  const evs = [];
  const done = new Promise((res) => B.on((m) => { if (m.method === 'Tracing.dataCollected') evs.push(...m.params.value); if (m.method === 'Tracing.tracingComplete') res(); }));
  await B.send('Tracing.start', { traceConfig: { recordMode: 'recordAsMuchAsPossible', includedCategories: ['toplevel', 'devtools.timeline'], excludedCategories: ['*'] }, transferMode: 'ReportEvents' });
  return async () => { await B.send('Tracing.end'); await done; return evs; };
}
// busy ms of the page's main thread, the GPU process's main thread and the compositor between the two markers
function traceBusy(evs) {
  const names = new Map();
  for (const e of evs) if (e.ph === 'M' && e.name === 'thread_name') names.set(e.pid + ':' + e.tid, e.args.name);
  const mk = evs.filter((e) => e.name === 'TimeStamp' && e.args && e.args.data && /^FB:(start|end)$/.test(e.args.data.message));
  if (mk.length < 2) return null;
  const main = mk[0].pid + ':' + mk[0].tid, a = Math.min(...mk.map((e) => e.ts)), b = Math.max(...mk.map((e) => e.ts));
  const per = new Map();
  for (const e of evs) {
    if (e.ph !== 'X' || e.dur == null || !/toplevel/.test(e.cat)) continue;
    const k = e.pid + ':' + e.tid, nm = k === main ? 'main' : names.get(k);
    if (!nm || !/^main$|CrGpuMain|VizCompositor/.test(nm)) continue;
    (per.get(nm) || per.set(nm, []).get(nm)).push([e.ts, e.ts + e.dur]);
  }
  const out = { span: (b - a) / 1000 };
  for (const [nm, iv] of per) { iv.sort((p, q) => p[0] - q[0]); let busy = 0, end = -1; for (const [x0, x1] of iv) { const s0 = Math.max(a, x0, end), s1 = Math.min(b, x1); if (s1 > s0) busy += s1 - s0; end = Math.max(end, x1); } out[nm] = busy / 1000; }
  return out;
}
async function runOp(P, op) {
  const { send, ev } = P;
  const mouse = (type, x, y, extra = {}) => send('Input.dispatchMouseEvent', { type, x, y, button: 'none', buttons: 0, pointerType: 'mouse', ...extra });
  const cx = Math.round(W * 0.47), cy = Math.round(H * 0.5);
  if (op === 'flickhover') {   // a flick: a quick drag released while moving, so the map glides and stops at part of a pixel
    await mouse('mousePressed', cx, cy, { button: 'left', buttons: 1, clickCount: 1 });
    for (let i = 1; i <= 8; i++) { await mouse('mouseMoved', cx + Math.round(i * 23.3), cy + Math.round(i * 7.7), { button: 'left', buttons: 1 }); await sleep(8); }
    await mouse('mouseReleased', cx + 186, cy + 62, { button: 'left', buttons: 0, clickCount: 1 });
    await sleep(2500);
  }
  await mouse('mouseMoved', 20, H - 20);   // park the pointer off the map's middle
  await sleep(900);
  const stopTrace = TRACE ? await traceStart() : null;
  await ev(REC);
  await sleep(60);
  const t0 = await ev('(console.timeStamp("FB:start"), performance.now())');
  const N = 150;
  if (op === 'pan') {
    await mouse('mousePressed', cx, cy, { button: 'left', buttons: 1, clickCount: 1 });
    for (let i = 1; i <= N; i++) { const a = i / N * 4 * Math.PI; await mouse('mouseMoved', cx + Math.round(300 * Math.sin(a)), cy + Math.round(140 * Math.sin(a / 2)), { button: 'left', buttons: 1 }); await sleep(8); }
    await mouse('mouseReleased', cx, cy, { button: 'left', buttons: 0, clickCount: 1 });
  } else if (op === 'zoom') {
    for (let i = 0; i < N; i++) { const dy = i < N / 2 ? -3 : 3; await send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: cx, y: cy, deltaX: 0, deltaY: dy, modifiers: 2, pointerType: 'mouse' }); await sleep(8); }
  } else if (op === 'hover' || op === 'flickhover') {
    for (let i = 0; i < N; i++) { const a = i / N * 2 * Math.PI; await mouse('mouseMoved', cx + Math.round(260 * Math.cos(a) * (0.4 + 0.6 * i / N)), cy + Math.round(200 * Math.sin(a) * (0.4 + 0.6 * i / N))); await sleep(8); }
  }
  const t1 = await ev('(console.timeStamp("FB:end"), performance.now())');
  await sleep(400);
  const tb = stopTrace ? traceBusy(await stopTrace()) : null;
  const R = await ev(`(() => { const R = window.__rf; R.on = false; return { t: R.t, f: (window.atlasFrames || []).slice(R.f0) }; })()`);
  const ts = R.t.filter((t) => t >= t0 && t <= t1 + 20);
  const iv = []; for (let k = 1; k < ts.length; k++) iv.push(ts[k] - ts[k - 1]);
  const fr = R.f.filter((f) => f[0] >= t0 - 1 && f[0] <= t1 + 20);
  const ms = fr.map((f) => f[1]), gp = fr.filter((f) => f.length > 4).map((f) => f[4]), kinds = {}; for (const f of fr) kinds[f[2]] = (kinds[f[2]] || 0) + 1;
  // the frames after the input stopped (the settle frames): their JS ms
  const after = R.f.filter((f) => f[0] > t1 + 20).map((f) => [f[1], f[2]]);
  return {
    op, dur: r1(t1 - t0), frames: iv.length, med: r1(q(iv, 0.5)), p95: r1(q(iv, 0.95)), max: r1(Math.max(...iv)),
    over20: r1(100 * iv.filter((x) => x > 20).length / Math.max(1, iv.length)), over50: iv.filter((x) => x > 50).length,
    gpuPerFrame: tb && tb.CrGpuMain != null ? r1(tb.CrGpuMain / Math.max(1, iv.length)) : null, mainPerFrame: tb && tb.main != null ? r1(tb.main / Math.max(1, iv.length)) : null,
    gpuBusyPct: tb && tb.CrGpuMain != null ? Math.round(100 * tb.CrGpuMain / tb.span) : null, vizPerFrame: tb && tb.VizCompositor != null ? r1(tb.VizCompositor / Math.max(1, iv.length)) : null,
    gpuSyncMed: gp.length ? r1(q(gp, 0.5)) : null, gpuSyncP95: gp.length ? r1(q(gp, 0.95)) : null, gpuSyncMax: gp.length ? r1(Math.max(...gp)) : null,
    gpuSyncByKind: gp.length ? Object.fromEntries(Object.keys(kinds).map((k) => { const g = fr.filter((f) => f[2] === k && f.length > 4).map((f) => f[4]); return [k, r1(q(g, 0.5))]; })) : null,
    seq: argv.includes('--dump') ? fr.map((f) => [Math.round(f[0] - t0), f[1], f[2], f[3], f[4]]) : undefined,
    jsMed: r1(q(ms, 0.5)), jsP95: r1(q(ms, 0.95)), draws: fr.length, kinds, after: after.slice(0, 4),
  };
}

const OUT = path.join(here, 'perf', NAME); fs.mkdirSync(OUT, { recursive: true });
const all = [];
console.log(`focus-bench ${NAME} | ${version} | ${W}x${H} dpr ${DPR} | reps ${REPS}`);
// what draws the canvas: the WebGL renderer string (a GPU canvas on the Mac: Metal / ANGLE)
{
  const P = await openPage('none', 'base');
  const gl = await P.ev(`(() => { const c = document.createElement('canvas').getContext('webgl'); if (!c) return 'no webgl'; const d = c.getExtension('WEBGL_debug_renderer_info'); return d ? c.getParameter(d.UNMASKED_RENDERER_WEBGL) : c.getParameter(c.RENDERER); })()`);
  const idle = await P.ev(`new Promise((res) => { const t = []; const f = (ts) => { t.push(ts); if (t.length < 61) requestAnimationFrame(f); else { const iv = t.slice(1).map((x, i) => x - t[i]).sort((a, b) => a - b); res(iv[30]); } }; requestAnimationFrame(f); })`);
  console.log('renderer:', gl, '| idle rAF interval median', r1(idle), 'ms');
  all.push({ renderer: gl, idleRaf: idle });
  await B.send('Target.closeTarget', { targetId: P.targetId });
}
for (let rep = 1; rep <= REPS; rep++) for (const state of STATES) for (const exp of EXPS) {
  const P = await openPage(state, exp);
  for (const op of OPS) {
    let r;
    try { r = await runOp(P, op); } catch (e) { r = { op, error: String(e).slice(0, 200) }; }
    const row = { rep, state, exp, ...P.info, spot: P.spot && P.spot.key, ...r };
    all.push(row);
    console.log(`${state.padEnd(6)} ${exp.padEnd(9)} ${op.padEnd(5)} rep${rep}: med ${r.med} p95 ${r.p95} max ${r.max} >20 ${r.over20}% >50 ${r.over50} | js ${r.jsMed}/${r.jsP95} draws ${r.draws} ${JSON.stringify(r.kinds)} | per frame main ${r.mainPerFrame} gpu ${r.gpuPerFrame} viz ${r.vizPerFrame} (gpu busy ${r.gpuBusyPct}%) | probe ${r.gpuSyncMed}/${r.gpuSyncP95}/max ${r.gpuSyncMax} ${JSON.stringify(r.gpuSyncByKind)} | idle probe ${P.info.probeIdle} | errs ${P.info.errs || 0} | focus ${P.info.focus} titles ${P.info.titles} k ${P.info.k} ${P.info.cw}x${P.info.ch}`);
    if (r.seq) console.log(r.seq.map((f) => f.join(':')).join(' '));
    // put the view back for the next op: reload is cleaner
  }
  await B.send('Target.closeTarget', { targetId: P.targetId });
}
fs.writeFileSync(path.join(OUT, 'focus-bench.json'), JSON.stringify(all, null, 1));
B.close();
process.exit(0);
