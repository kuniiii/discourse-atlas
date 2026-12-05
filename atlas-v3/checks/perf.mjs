// The speed benchmark (4 Dec 2026).
//   node atlas-v3/checks/perf.mjs [--runs 3] [--only v3,v3f] [--dpr 1] [--prof] [--name NAME] [--url URL] [--cdp PORT]
// The page: --url (or the older --v3url), or ATLAS_BASE_URL, or atlas-v3/ served on 127.0.0.1 (checks/base.mjs).
// --cdp PORT uses a Chrome remote-debugging port on 127.0.0.1 instead of a fresh headless Chrome.
// Opens a fresh headless Chrome (agent-browser session p-perf), then for each target and run a fresh tab at 1280 x 800,
// and drives the same scripted input through Chrome's own input pipeline (CDP Input.*): load, pan (60 frames of drag),
// zoom (24 wheel steps in, 24 out, around one point, through the label bands), focus (a click on the region name
// nearest the middle), type (Cmd-K, then "designers" key by key), hover (zoom in 10 steps, then 90 moves over the dots).
// Per phase, from a Chrome trace: frames (one marker per animation frame), the main thread's busy time per frame
// (median, p95), frame interval (median, p95), longest task, frames with more than 16.7 ms of work, dropped frames
// (interval over 25 ms), JS heap at the end. With --prof, one more pass with the V8 sampling profiler: self time by
// function per phase. Raw results: checks/perf/<name>/<target>-<run>.json, profile tops in prof-<target>.json,
// the medians table in summary.txt and summary.json.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { pageBase } from './base.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const has = (k) => process.argv.includes(k);
const CATS = ['toplevel', 'devtools.timeline', 'blink.user_timing', ...(arg('--cats', '') ? arg('--cats', '').split(',') : [])];   // --cats adds categories for a deeper look
const EXP = arg('--exp', '');   // an experiment: code run in the page before its own scripts (e.g. turn one drawing call off)
const RUNS = +arg('--runs', 3), DPR = +arg('--dpr', 1), PROF = has('--prof');
const NAME = arg('--name', 'latest'), ONLY = arg('--only', 'v3,v3f').split(',');
const { base: V3 } = await pageBase(process.argv, process.argv.includes('--v3url') ? '--v3url' : '--url');
const PETER = '#c=7b&w=2025-01.2026-11&l=p%3Avisualization&s=none&b=none&z=1.000,0.5233,0.3845&t=focus&pl=r9&in=0';
const TARGETS = {
  v3: { kind: 'v3', url: V3, hash: '#in=0' },
  v3f: { kind: 'v3', url: V3, hash: PETER },
  // the page as it was before the speed work (checks/perf/v3-before: attempts/page.0-baseline.html, built), for a
  // before and after under the same benchmark
  v3b: { kind: 'v3', url: V3 + 'checks/perf/v3-before/', hash: '#in=0' },
  v3fb: { kind: 'v3', url: V3 + 'checks/perf/v3-before/', hash: PETER },
};
const OUT = path.join(here, 'perf', NAME);
fs.mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/* ---------------- a small CDP client (Node's own WebSocket) ---------------- */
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

/* ---------------- what the page carries for the benchmark (before any page script) ---------------- */
const INIT = `(() => {
  const P = window.__perf = { paint: null, ready: null, longs: [], ctxs: [] };
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) P.longs.push([e.startTime, e.duration]); }).observe({ type: 'longtask', buffered: true }); } catch (e) {}
  const gc = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (t, o) { const c = gc.call(this, t, o); if (t === '2d' && c && !P.ctxs.includes(c)) P.ctxs.push(c); return c; };
  const loop = (now) => {
    console.timeStamp('pf');
    if (P.ready == null && (window.atlasState || window.atlasSelfTest)) P.ready = now;
    if (P.paint == null) for (const c of P.ctxs) { const cv = c.canvas; if (!cv.isConnected || cv.width < 400) continue; try { if (c.getImageData(cv.width >> 1, cv.height >> 1, 1, 1).data[3] > 0) { P.paint = now; break; } } catch (e) {} }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
})();`;

/* ---------------- trace reading ---------------- */
function readTrace(events) {
  // the page's renderer: the process whose main thread carries our frame markers
  const names = new Map();
  for (const e of events) if (e.ph === 'M' && e.name === 'thread_name') names.set(e.pid + ':' + e.tid, e.args.name);
  const marks = events.filter((e) => e.name === 'TimeStamp' && e.args && e.args.data && typeof e.args.data.message === 'string');
  const pf = marks.filter((e) => e.args.data.message === 'pf');
  const counts = new Map();
  for (const e of pf) { const k = e.pid + ':' + e.tid; counts.set(k, (counts.get(k) || 0) + 1); }
  const main = [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0];
  const onMain = (e) => e.pid + ':' + e.tid === main;
  // top-level tasks on that thread, nested ones merged into their parent
  const tasks = events.filter((e) => onMain(e) && e.ph === 'X' && e.dur != null && /toplevel/.test(e.cat)).map((e) => [e.ts, e.ts + e.dur]).sort((a, b) => a[0] - b[0]);
  const top = [];
  for (const t of tasks) { const l = top[top.length - 1]; if (l && t[0] < l[1]) l[1] = Math.max(l[1], t[1]); else top.push([t[0], t[1]]); }
  const frames = pf.filter(onMain).map((e) => e.ts).sort((a, b) => a - b);
  const phase = {};
  for (const e of marks.filter(onMain)) { const m = /^P:(\w+):(start|in|end)$/.exec(e.args.data.message); if (m) (phase[m[1]] = phase[m[1]] || {})[m[2]] = e.ts; }
  // every complete event on the main thread, for the self time by event name per phase
  const xs = events.filter((e) => onMain(e) && e.ph === 'X' && e.dur != null).map((e) => ({ n: e.name === 'FunctionCall' && e.args && e.args.data && e.args.data.functionName ? 'FunctionCall ' + e.args.data.functionName : e.name, a: e.ts, b: e.ts + e.dur })).sort((p, q) => p.a - q.a || q.b - p.b);
  // other threads' top-level busy time (the GPU process and compositors: where a GPU canvas rasterizes)
  const other = new Map();
  for (const ev of events) { if (ev.ph !== 'X' || ev.dur == null || !/toplevel/.test(ev.cat)) continue; const nm = names.get(ev.pid + ':' + ev.tid); if (!nm || !/CrGpuMain|VizCompositor|^Compositor$|CompositorTileWorker|Graphite|GpuMemory/.test(nm)) continue; (other.get(nm) || other.set(nm, []).get(nm)).push([ev.ts, ev.ts + ev.dur]); }
  return { main: names.get(main), top, frames, phase, xs, other };
}
/* busy ms of other threads inside [a, e] (nested events merged) */
function threadBusy(T, a, e) {
  const out = {};
  for (const [nm, iv] of T.other) {
    iv.sort((p, q) => p[0] - q[0]); let busy = 0, end = -1;
    for (const [x0, x1] of iv) { const s0 = Math.max(a, x0, end), s1 = Math.min(e, x1); if (s1 > s0) busy += s1 - s0; end = Math.max(end, x1); }
    out[nm] = Math.round(busy / 100) / 10;
  }
  return out;
}
/* self time by trace event name inside [a, e]: each event's duration less its children's */
function breakdown(T, a, e) {
  const self = new Map(), stack = [];
  const close = (upTo) => { while (stack.length && stack[stack.length - 1].b <= upTo) stack.pop(); };
  for (const x of T.xs) {
    if (x.b < a || x.a > e) continue;
    close(x.a);
    const d = x.b - x.a;
    if (stack.length) { const p = stack[stack.length - 1]; self.set(p.n, (self.get(p.n) || 0) - d); }
    self.set(x.n, (self.get(x.n) || 0) + d);
    stack.push(x);
  }
  return [...self.entries()].sort((p, q) => q[1] - p[1]).slice(0, 14).map(([k, v]) => [k, Math.round(v / 100) / 10]);
}
const q = (a, p) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(p * (s.length - 1) + 0.5))]; };
const r1 = (x) => (x == null ? null : Math.round(x * 10) / 10);
function phaseStats(T, name, P) {
  // frames between the phase's first input and its input end ('in'); tasks from start to end
  const a = P.start, b = name === 'focus' ? P.end : P.in || P.end, e = P.end;
  const fr = T.frames.filter((t) => t >= a && t <= b);
  const ivals = [], work = [];
  let ti = 0;
  for (let k = 1; k < fr.length; k++) {
    const x0 = fr[k - 1], x1 = fr[k];
    ivals.push((x1 - x0) / 1000);
    let w = 0;
    while (ti < T.top.length && T.top[ti][1] < x0) ti++;
    for (let j = ti; j < T.top.length && T.top[j][0] < x1; j++) w += Math.max(0, Math.min(x1, T.top[j][1]) - Math.max(x0, T.top[j][0]));
    work.push(w / 1000);
  }
  const act = work.filter((w) => w >= 1);   // frames that did something (a draw), not the idle ones between inputs
  const inWin = T.top.filter((t) => t[1] > a && t[0] < e);
  const longest = inWin.reduce((m, t) => Math.max(m, (Math.min(e, t[1]) - Math.max(a, t[0])) / 1000), 0);
  const busy = inWin.reduce((s, t) => s + (Math.min(e, t[1]) - Math.max(a, t[0])), 0) / 1000;
  return {
    frames: work.length, workMed: r1(q(work, 0.5)), workP95: r1(q(work, 0.95)), ivalMed: r1(q(ivals, 0.5)), ivalP95: r1(q(ivals, 0.95)),
    activeFrames: act.length, actMed: r1(q(act, 0.5)), actP95: r1(q(act, 0.95)), threads: threadBusy(T, a, e),
    by: breakdown(T, a, e), over16: work.filter((w) => w > 16.7).length, dropped: ivals.filter((x) => x > 25).length, longest: r1(longest), busy: r1(busy), ms: r1((e - a) / 1000),
  };
}

/* ---------------- one run on one target ---------------- */
async function oneRun(B, tgt, run, prof) {
  const { targetId } = await B.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId: S } = await B.send('Target.attachToTarget', { targetId, flatten: true });
  const send = (m, p) => B.send(m, p, S);
  const ev = async (expr) => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(expr.slice(0, 80) + ': ' + JSON.stringify(r.exceptionDetails).slice(0, 400)); return r.result.value; };
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: DPR, mobile: false });
  await send('Emulation.setFocusEmulationEnabled', { enabled: true });
  await send('Page.bringToFront');
  await send('Page.addScriptToEvaluateOnNewDocument', { source: INIT + (EXP ? '\n' + EXP : '') });
  const mark = (s) => ev(`console.timeStamp(${JSON.stringify(s)})`);
  const heap = async () => Math.round((await send('Runtime.getHeapUsage')).usedSize / 1048576 * 10) / 10;
  const mouse = (type, x, y, extra = {}) => send('Input.dispatchMouseEvent', { type, x, y, button: 'none', buttons: 0, pointerType: 'mouse', ...extra });

  // tracing (measured runs) or the sampling profiler (the profile pass)
  let traceEvents = [], traceDone = null;
  const profiles = {};
  if (!prof) {
    traceDone = new Promise((res) => B.on((m) => { if (m.method === 'Tracing.dataCollected') traceEvents.push(...m.params.value); if (m.method === 'Tracing.tracingComplete') res(); }));
    await B.send('Tracing.start', { traceConfig: { recordMode: 'recordAsMuchAsPossible', includedCategories: CATS, excludedCategories: ['*'] }, transferMode: 'ReportEvents' });
  } else { await send('Profiler.enable'); await send('Profiler.setSamplingInterval', { interval: 250 }); }
  const phaseStart = async (n) => { await mark('P:' + n + ':start'); if (prof) await send('Profiler.start'); };
  const phaseEnd = async (n) => { await mark('P:' + n + ':end'); if (prof) profiles[n] = (await send('Profiler.stop')).profile; };
  const res = { target: tgt, run, dpr: DPR, phases: {}, heap: {} };

  // ---- load
  if (prof) await send('Profiler.start');
  const navAt = Date.now();
  await send('Page.navigate', { url: TARGETS[tgt].url + '?perf=' + run + '-' + Date.now() + TARGETS[tgt].hash });
  for (let k = 0; k < 300; k++) { await sleep(100); const ok = await ev('!!(window.__perf && window.__perf.paint != null && window.__perf.ready != null)').catch(() => false); if (ok) break; }
  await sleep(2500);   // quiet, so the interactive time can be read
  if (prof) profiles.load = (await send('Profiler.stop')).profile;
  const L = await ev(`(() => { const P = window.__perf; const longs = P.longs.slice().sort((a, b) => a[0] - b[0]);
    let tti = Math.max(P.paint, P.ready); for (const [s, d] of longs) if (s + d > tti - 1000 && s < tti + 1000) tti = Math.max(tti, s + d);
    // interactive: the end of the last long task that is not followed by a quiet second
    for (let k = 0; k < longs.length; k++) { const end = longs[k][0] + longs[k][1], nx = longs[k + 1]; if (end >= tti && (!nx || nx[0] - end >= 1000)) { tti = Math.max(tti, end); break; } }
    const nav = performance.getEntriesByType('navigation')[0] || {};
    return { firstPaint: P.paint, ready: P.ready, interactive: tti, longest: longs.reduce((m, l) => Math.max(m, l[1]), 0), blocking: longs.reduce((s, l) => s + Math.max(0, l[1] - 50), 0), longTasks: longs.length, domLoaded: nav.domContentLoadedEventEnd, bytes: nav.transferSize || nav.encodedBodySize };
  })()`);
  res.load = Object.fromEntries(Object.entries(L).map(([k, x]) => [k, typeof x === 'number' ? r1(x) : x]));
  res.heap.load = await heap();
  const kind = TARGETS[tgt].kind;
  const C = await ev(`(() => { const cs = [...document.querySelectorAll('canvas')].filter((c) => c.isConnected).sort((a, b) => b.width * b.height - a.width * a.height); const r = cs[0].getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; })()`);
  const cx = Math.round(C.x + C.w / 2), cy = Math.round(C.y + C.h / 2);
  res.canvas = C;
  if (kind === 'v2') await ev(`document.querySelector('#ca-mode [data-mode="pan"]').click()`);   // v2 boxes on drag by default
  await mouse('mouseMoved', cx, cy); await sleep(400);

  // ---- pan: 60 frames of drag, then a pause before the release (no fling)
  await phaseStart('pan');
  await mouse('mousePressed', cx, cy, { button: 'left', buttons: 1, clickCount: 1 });
  // inputs are sent every 16 ms without waiting for Chrome's answer (a steady 60 Hz even over the Mac's tunnel)
  let inflight = [];
  for (let k = 1; k <= 60; k++) { inflight.push(mouse('mouseMoved', cx + k * 4, cy + k * 2, { button: 'left', buttons: 1 })); await sleep(16); }
  await Promise.all(inflight); inflight = [];
  await mark('P:pan:in');
  await sleep(150);
  await mouse('mouseReleased', cx + 240, cy + 120, { button: 'left', buttons: 0, clickCount: 1 });
  await sleep(500); await phaseEnd('pan'); res.heap.pan = await heap();

  // ---- zoom: wheel in 24 steps and out 24 around one point (v2 zooms only with Ctrl held; the factors per step match)
  const zx = cx + 60, zy = cy - 40, mod = kind === 'v2' ? 2 : 0;
  await mouse('mouseMoved', zx, zy); await sleep(300);
  await phaseStart('zoom');
  for (let k = 0; k < 48; k++) { inflight.push(send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: zx, y: zy, deltaX: 0, deltaY: k < 24 ? -50 : 50, modifiers: mod, pointerType: 'mouse' })); await sleep(16); }
  await Promise.all(inflight); inflight = [];
  await mark('P:zoom:in');
  await sleep(700); await phaseEnd('zoom'); res.heap.zoom = await heap();
  // ---- zoom2: the same zoom again (the glyphs and shapes the first one made are now cached)
  await phaseStart('zoom2');
  for (let k = 0; k < 48; k++) { inflight.push(send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: zx, y: zy, deltaX: 0, deltaY: k < 24 ? -50 : 50, modifiers: mod, pointerType: 'mouse' })); await sleep(16); }
  await Promise.all(inflight); inflight = [];
  await mark('P:zoom2:in');
  await sleep(700); await phaseEnd('zoom2'); res.heap.zoom2 = await heap();

  // ---- focus: a click on the region name nearest the middle
  const lab = await ev(kind === 'v3'
    ? `(() => { const b = atlasDo.boxes().filter((q) => q.kind === 'r'); b.sort((p, q) => Math.hypot(p.x - ${cx}, p.y - ${cy}) - Math.hypot(q.x - ${cx}, q.y - ${cy})); return b[0] || null; })()`
    : `(() => { const r = document.querySelector('canvas').getBoundingClientRect(); const b = atlasState().st.labels.filter((q) => q.c.kind === 'r').map((q) => ({ id: q.c.id, x: r.left + q.box.x + q.box.w / 2, y: r.top + q.box.y + q.box.h / 2 })); b.sort((p, q) => Math.hypot(p.x - ${cx}, p.y - ${cy}) - Math.hypot(q.x - ${cx}, q.y - ${cy})); return b[0] || null; })()`);
  res.focusLabel = lab;
  await mouse('mouseMoved', lab ? lab.x : cx, lab ? lab.y : cy); await sleep(300);
  await phaseStart('focus');
  if (lab) { await mouse('mousePressed', lab.x, lab.y, { button: 'left', buttons: 1, clickCount: 1 }); await mouse('mouseReleased', lab.x, lab.y, { button: 'left', buttons: 0, clickCount: 1 }); }
  await mark('P:focus:in');
  await sleep(1500); await phaseEnd('focus'); res.heap.focus = await heap();

  // ---- type: after 4 s without input (a reader pausing; the page may prepare things then), Cmd-K (Ctrl-K here), then
  // "designers" one key every 120 ms, then Escape
  await sleep(4000);
  await phaseStart('type');
  await send('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'k', code: 'KeyK', windowsVirtualKeyCode: 75, modifiers: 2 });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'k', code: 'KeyK', windowsVirtualKeyCode: 75, modifiers: 2 });
  await sleep(200);
  for (const ch of 'designers') {
    const code = 'Key' + ch.toUpperCase(), vk = ch.toUpperCase().charCodeAt(0);
    await send('Input.dispatchKeyEvent', { type: 'keyDown', key: ch, code, text: ch, windowsVirtualKeyCode: vk });
    await send('Input.dispatchKeyEvent', { type: 'keyUp', key: ch, code, windowsVirtualKeyCode: vk });
    await sleep(120);
  }
  await mark('P:type:in');
  await sleep(1000);
  res.typed = await ev(`(document.activeElement && document.activeElement.value) || ''`);
  await send('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await ev(`document.activeElement && document.activeElement.blur && document.activeElement.blur()`);
  await sleep(300); await phaseEnd('type'); res.heap.type = await heap();

  // ---- hover: zoom in 10 steps where the dots show, then 90 moves across the map
  for (let k = 0; k < 10; k++) { await send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: cx, y: cy, deltaX: 0, deltaY: -50, modifiers: mod, pointerType: 'mouse' }); await sleep(16); }
  await sleep(800);
  await phaseStart('hover');
  for (let k = 0; k < 90; k++) {
    const t = k / 89, x = C.x + C.w * (0.15 + 0.7 * t), y = C.y + C.h * (0.5 + 0.3 * Math.sin(t * Math.PI * 4));
    inflight.push(mouse('mouseMoved', Math.round(x), Math.round(y))); await sleep(16);
  }
  await Promise.all(inflight); inflight = [];
  await mark('P:hover:in');
  await sleep(500); await phaseEnd('hover'); res.heap.hover = await heap();
  const m = await send('Performance.getMetrics').catch(() => null);
  res.state = await ev(kind === 'v3' ? `(() => { const s = atlasState(); return { focus: s.focus, k: s.view.k }; })()` : `(() => { const s = atlasState().st; return { tab: s.tab, k: s.view.k }; })()`);
  res.errors = await ev(`(window.__perfErr || []).length`).catch(() => null);

  if (!prof) {
    await B.send('Tracing.end'); await traceDone;
    const T = readTrace(traceEvents);
    for (const n of ['pan', 'zoom', 'zoom2', 'focus', 'type', 'hover']) if (T.phase[n] && T.phase[n].start) res.phases[n] = phaseStats(T, n, T.phase[n]);
    res.traceThread = T.main; res.traceEvents = traceEvents.length;
  } else {
    res.prof = {};
    for (const [n, p] of Object.entries(profiles)) res.prof[n] = selfTimes(p);
  }
  await B.send('Target.closeTarget', { targetId });
  return res;
}

/* self time by function from a V8 CPU profile (ms), top 25 */
function selfTimes(p) {
  const byId = new Map(p.nodes.map((n) => [n.id, n]));
  const dt = p.timeDeltas, self = new Map();
  for (let k = 0; k < p.samples.length; k++) {
    const n = byId.get(p.samples[k]), f = n.callFrame;
    const key = (f.functionName || '(anon)') + (f.url ? ' ' + f.url.replace(/^.*\//, '').replace(/\?.*$/, '') + ':' + (f.lineNumber + 1) : '');
    self.set(key, (self.get(key) || 0) + (dt[k + 1] || 0) / 1000);
  }
  const total = [...self.values()].reduce((s, x) => s + x, 0);
  // the longest busy stretches (samples not idle, back to back): what the long tasks are made of
  const runs = []; let cur = null;
  for (let k = 0; k < p.samples.length; k++) {
    const n = byId.get(p.samples[k]), f = n.callFrame, d = (dt[k + 1] || 0) / 1000, idle = f.functionName === '(idle)';
    if (idle) { if (cur) runs.push(cur); cur = null; continue; }
    if (!cur) cur = { ms: 0, fn: new Map() };
    cur.ms += d; const key = (f.functionName || '(anon)') + (f.url ? ' :' + (f.lineNumber + 1) : '');
    cur.fn.set(key, (cur.fn.get(key) || 0) + d);
  }
  if (cur) runs.push(cur);
  const longRuns = runs.sort((a, b) => b.ms - a.ms).slice(0, 3).map((r) => ({ ms: r1(r.ms), top: [...r.fn.entries()].sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k, x]) => [k, r1(x)]) }));
  return { total: r1(total), longRuns, top: [...self.entries()].filter(([k]) => k !== '(idle)').sort((a, b) => b[1] - a[1]).slice(0, 25).map(([k, x]) => [k, r1(x)]) };
}

/* ---------------- main ---------------- */
const ab = (...a) => execFileSync('agent-browser', ['--session', 'p-perf', ...a], { encoding: 'utf8', timeout: 60000 }).trim();
const CDP = arg('--cdp', '');   // a Chrome remote-debugging port on 127.0.0.1 instead of a fresh headless Chrome
let wsUrl = '';
if (CDP) wsUrl = (await (await fetch('http://127.0.0.1:' + CDP + '/json/version')).json()).webSocketDebuggerUrl;
else {
  try { ab('close'); } catch (e) { /* none open */ }
  await sleep(1500);
  for (let k = 0; k < 5 && !wsUrl.startsWith('ws'); k++) { try { ab('open', 'about:blank'); wsUrl = ab('get', 'cdp-url').split('\n').pop(); } catch (e) { await sleep(2000); } }
}
const B = cdp(wsUrl); await B.ready;
const cpu = CDP ? 'remote Chrome via --cdp ' + CDP : os.cpus()[0].model + ' x' + os.cpus().length;
const load = os.loadavg().map((x) => x.toFixed(2)).join(' ');
const version = (await B.send('Browser.getVersion')).product;
console.log('perf:', NAME, '|', cpu, '| load', load, '|', version, '| dpr', DPR);
const all = [];
for (let run = 1; run <= RUNS; run++) for (const tgt of ONLY) {
  const t0 = Date.now();
  const r = await oneRun(B, tgt, run, false);
  r.cpu = cpu; r.loadavg = os.loadavg(); r.chrome = version;
  fs.writeFileSync(path.join(OUT, `${tgt}-${run}.json`), JSON.stringify(r, null, 1));
  all.push(r);
  console.log(`  ${tgt} run ${run}: ${((Date.now() - t0) / 1000).toFixed(0)} s, paint ${r.load.firstPaint} ms, pan work ${r.phases.pan && r.phases.pan.workMed}/${r.phases.pan && r.phases.pan.workP95}, zoom ${r.phases.zoom && r.phases.zoom.workMed}/${r.phases.zoom && r.phases.zoom.workP95}, typed "${r.typed}"`);
}
if (PROF) for (const tgt of ONLY) {
  const r = await oneRun(B, tgt, 'prof', true);
  fs.writeFileSync(path.join(OUT, `prof-${tgt}.json`), JSON.stringify(r, null, 1));
  console.log(`  ${tgt} profile: ` + Object.entries(r.prof).map(([n, p]) => n + ' ' + p.top.slice(0, 3).map((t) => t[0].split(' ')[0] + ' ' + t[1]).join(', ')).join(' | '));
}
B.close();
if (!CDP) try { ab('close'); } catch (e) { /* closed */ }

// medians over the runs
const med = (xs) => { const a = xs.filter((x) => x != null).sort((p, q) => p - q); return a.length ? a[(a.length - 1) >> 1] : null; };
const summary = { name: NAME, cpu, loadavg: load, chrome: version, dpr: DPR, runs: RUNS, targets: {} };
const lines = [`perf ${NAME}: medians of ${RUNS} runs | ${cpu} | load ${load} | ${version} | 1280x800 dpr ${DPR}`, ''];
for (const tgt of ONLY) {
  const rs = all.filter((r) => r.target === tgt);
  if (!rs.length) continue;
  const S = summary.targets[tgt] = { load: {}, phases: {}, heap: {} };
  for (const k of ['firstPaint', 'ready', 'interactive', 'longest', 'blocking']) S.load[k] = med(rs.map((r) => r.load[k]));
  for (const k of Object.keys(rs[0].heap)) S.heap[k] = med(rs.map((r) => r.heap[k]));
  for (const n of ['pan', 'zoom', 'zoom2', 'focus', 'type', 'hover']) {
    S.phases[n] = {};
    S.phases[n].gpu = med(rs.map((r) => r.phases[n] && r.phases[n].threads && r.phases[n].threads.CrGpuMain));
    S.phases[n].raster = med(rs.map((r) => r.phases[n] && r.phases[n].threads && Object.entries(r.phases[n].threads).filter(([k]) => /TileWorker/.test(k)).reduce((x, [, v]) => x + v, 0)));
    for (const k of ['frames', 'workMed', 'workP95', 'activeFrames', 'actMed', 'actP95', 'ivalMed', 'ivalP95', 'over16', 'dropped', 'longest', 'busy']) S.phases[n][k] = med(rs.map((r) => r.phases[n] && r.phases[n][k]));
  }
  lines.push(`${tgt}  load: first paint ${S.load.firstPaint} ms, ready ${S.load.ready}, interactive ${S.load.interactive}, longest task ${S.load.longest}, blocking ${S.load.blocking}, heap ${S.heap.load} MB`);
  lines.push('  phase   frames  work med  work p95  drawn  draw med  draw p95  ival med  ival p95  >16.7  dropped  longest  busy   heap  gpu-main');
  for (const n of ['pan', 'zoom', 'zoom2', 'focus', 'type', 'hover']) {
    const p = S.phases[n];
    lines.push('  ' + [n.padEnd(6), String(p.frames).padStart(6), String(p.workMed).padStart(9), String(p.workP95).padStart(9), String(p.activeFrames).padStart(6), String(p.actMed).padStart(9), String(p.actP95).padStart(9), String(p.ivalMed).padStart(9), String(p.ivalP95).padStart(9), String(p.over16).padStart(6), String(p.dropped).padStart(8), String(p.longest).padStart(8), String(p.busy).padStart(6), String(S.heap[n]).padStart(6), String(p.gpu).padStart(8)].join(' '));
  }
  lines.push('');
}
fs.writeFileSync(path.join(OUT, 'summary.json'), JSON.stringify(summary, null, 1));
fs.writeFileSync(path.join(OUT, 'summary.txt'), lines.join('\n') + '\n');
console.log(lines.join('\n'));
