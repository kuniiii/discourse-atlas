// v3 against the spike, on Peter's Mac: pan, zoom and hover, with no focus and with a region open.
//   LAPTOP_BROWSER_NAME=v4spike laptop-browser open about:blank   (port in ~/.local/state/laptop-browser.json)
//   node atlas-v4-spike/checks/bench.mjs --cdp 9343 [--reps 2] [--targets v3,v4] [--states none,region] [--ops pan,zoom,hover] [--name NAME]
// The input and the GPU probe follow atlas-v3/checks/focus-bench.mjs (attempt 12, the diagnosis): input goes through
// Chrome's own pipeline 8 ms apart; after every frame the page draws, its canvas is copied into a WebGL texture and one
// pixel read back, which waits for the GPU to finish that frame. A headless Chrome does not wait for the GPU between
// frames, so frame intervals alone hide the GPU's cost.
//   gpu-incl ms of a frame = the frame's own JS ms + (probe ms - the probe's ms at rest)
// v3: the probe copies its one map canvas. The spike: one pixel read from its own WebGL context (waits for its draw)
// and a copy of the label canvas. Both also get the Chrome trace: busy ms per frame of the page's main thread and of
// the GPU process's main thread (where the compositor's work for the CSS-moved label layer also lands).
import fs from 'node:fs';
import path from 'node:path';
import { connect, openTab, sleep } from './cdp.mjs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const W = 1800, H = 1038, DPR = 2, REPS = +arg('--reps', 2), NAME = arg('--name', 'bench');
const SHELF = 'https://private-shelf.invalid/pages/';
const PETER = '#c=10c&w=2026-07.2026-09&s=none&b=none&z=2.880,0.6857,0.2292&t=focus&pl=r6&wc=spot&fp=replace&j=%7B%22pal%22%3A%22mauve%22%2C%22r%22%3A0.85%2C%22emph%22%3A1%2C%22smooth%22%3A%22none%22%2C%22lean%22%3Atrue%2C%22lev%22%3A10%2C%22ld%22%3A0.45%2C%22rbox%22%3Atrue%7D&in=0';
const EXP = arg('--ex', ''), LMARG = arg('--lm', ''), BUST = '?b=' + Date.now(), PROBE_GL_ONLY = argv.includes('--probe-gl');
const TARGETS = arg('--targets', 'v3,v4').split(','), STATES = arg('--states', 'none,region').split(','), OPS = arg('--ops', 'pan,zoom,hover').split(',');
const here = path.dirname(new URL(import.meta.url).pathname);
const q = (a, p) => { if (!a.length) return NaN; const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; };
const r1 = (x) => (x == null || Number.isNaN(x) ? null : Math.round(x * 10) / 10);

const B = await connect(arg('--cdp', '9343'));
const version = (await B.send('Browser.getVersion')).product;

const PROBE_V3 = `(() => {
  const map = document.querySelector('canvas'), gc = document.createElement('canvas'), gl = gc.getContext('webgl');
  const tex = gl.createTexture(), fb = gl.createFramebuffer(), px = new Uint8Array(4);
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  return () => { const t = performance.now(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, map); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now() - t; };
})()`;
const PROBE_V4 = `(() => {
  const own = document.getElementById('gl').getContext('webgl2'), lab = document.getElementById('labels'), gc = document.createElement('canvas'), gl = gc.getContext('webgl');
  const tex = gl.createTexture(), fb = gl.createFramebuffer(), px = new Uint8Array(4);
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  return () => { const t = performance.now(); own.readPixels(0, 0, 1, 1, own.RGBA, own.UNSIGNED_BYTE, px); if (lab && !window.__probeGlOnly) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, lab); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); } return performance.now() - t; };
})()`;
const HOOK = (probe) => `(() => {
  const probe = ${probe};
  const idle = []; for (let k = 0; k < 12; k++) idle.push(probe()); idle.sort((a, b) => a - b); window.__probeIdle = idle[6];
  const F = window.atlasFrames, push = Array.prototype.push;
  F.push = function (row) { row.push(+probe().toFixed(2)); return push.call(this, row); };
  return window.__probeIdle;
})()`;
const REC = `(() => { const R = window.__rf = { t: [], on: true, f0: window.atlasFrames.length }; const loop = (ts) => { R.t.push(ts); if (R.on) requestAnimationFrame(loop); }; requestAnimationFrame(loop); })()`;

let v3view = null;
async function open(target, state) {
  const hash = state === 'none' ? PETER.replace('&pl=r6', '') : PETER;
  let url;
  if (target === 'v3') url = SHELF + 'canon-atlas-v3/' + BUST + hash;
  else url = SHELF + 'canon-atlas-v4-spike/' + BUST + hash + '&sv=' + [v3view.s0, v3view.ox, v3view.oy].join(',') + ((target === 'v4c' ? 'c2d' + (EXP ? '.' : '') : '') + EXP ? '&ex=' + (target === 'v4c' ? 'c2d' + (EXP ? '.' : '') : '') + EXP : '') + (LMARG ? '&lm=' + LMARG : '');
  const P = await openTab(B, url, { W, H, DPR, ready: target === 'v3' ? 'window.atlasState && window.atlasDo && window.atlasFrames' : 'window.spikeReady' });
  await sleep(target === 'v3' ? 2500 : 1500);
  const info = target === 'v3'
    ? await P.ev(`(() => { const s = atlasState(), c = document.querySelector('canvas'); return { view: s.view, focus: s.focus, cw: c.width, ch: c.height }; })()`)
    : await P.ev(`(() => { const s = spike.state(); return { view: s.view, focus: s.focus, cw: s.cw, ch: s.ch, labels: s.labels, ex: s.ex, lmode: s.lmode }; })()`);
  if (PROBE_GL_ONLY) await P.ev('window.__probeGlOnly = true');
  info.probeIdle = r1(await P.ev(HOOK(target === 'v3' ? PROBE_V3 : PROBE_V4)));
  await sleep(600);
  return { ...P, info };
}
async function traceStart() {
  const evs = [];
  let res; const done = new Promise((r) => { res = r; });
  const f = (m) => { if (m.method === 'Tracing.dataCollected') evs.push(...m.params.value); if (m.method === 'Tracing.tracingComplete') res(); };
  B.on(f);
  await B.send('Tracing.start', { traceConfig: { recordMode: 'recordAsMuchAsPossible', includedCategories: ['toplevel', 'devtools.timeline'], excludedCategories: ['*'] }, transferMode: 'ReportEvents' });
  return async () => { await B.send('Tracing.end'); await done; B.off(f); return evs; };
}
function traceBusy(evs) {   // busy ms of the page's main thread and the GPU process's main thread between the markers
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
  for (const [nm, iv] of per) { iv.sort((p, q2) => p[0] - q2[0]); let busy = 0, end = -1; for (const [x0, x1] of iv) { const s0 = Math.max(a, x0, end), s1 = Math.min(b, x1); if (s1 > s0) busy += s1 - s0; end = Math.max(end, x1); } out[nm] = busy / 1000; }
  return out;
}
async function runOp(P, op) {
  const { send, ev } = P;
  const mouse = (type, x, y, extra = {}) => send('Input.dispatchMouseEvent', { type, x, y, button: 'none', buttons: 0, pointerType: 'mouse', ...extra });
  const cx = Math.round(W * 0.47), cy = Math.round(H * 0.5);
  await mouse('mouseMoved', 20, H - 20);
  await sleep(900);
  const stopTrace = await traceStart();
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
  } else if (op === 'hover') {
    for (let i = 0; i < N; i++) { const a = i / N * 2 * Math.PI; await mouse('mouseMoved', cx + Math.round(260 * Math.cos(a) * (0.4 + 0.6 * i / N)), cy + Math.round(200 * Math.sin(a) * (0.4 + 0.6 * i / N))); await sleep(8); }
  }
  const t1 = await ev('(console.timeStamp("FB:end"), performance.now())');
  await sleep(600);   // the settle frames (v3's full frame after a zoom, the spike's label redraw)
  const tb = traceBusy(await stopTrace());
  const R = await ev(`(() => { const R = window.__rf; R.on = false; return { t: R.t, f: window.atlasFrames.slice(), ls: window.spike ? spike.state().lstats : null }; })()`);
  const ts = R.t.filter((t) => t >= t0 && t <= t1 + 20), iv = [];
  for (let k = 1; k < ts.length; k++) iv.push(ts[k] - ts[k - 1]);
  const idle = P.info.probeIdle || 0, gi = (f) => f[1] + Math.max(0, (f[4] || 0) - idle);
  const fr = R.f.filter((f) => f[0] >= t0 - 1 && f[0] <= t1 + 20), after = R.f.filter((f) => f[0] > t1 + 20);
  const kinds = {}; for (const f of fr) kinds[f[2]] = (kinds[f[2]] || 0) + 1;
  const g = fr.map(gi), ga = after.map(gi);
  return {
    op, frames: iv.length, rafMed: r1(q(iv, 0.5)), rafP95: r1(q(iv, 0.95)), draws: fr.length, kinds,
    gpuInclMed: r1(q(g, 0.5)), gpuInclP95: r1(q(g, 0.95)), gpuInclMax: r1(Math.max(...g, 0)),
    jsMed: r1(q(fr.map((f) => f[1]), 0.5)), probeMed: r1(q(fr.map((f) => f[4] || 0), 0.5)),
    mainPerFrame: tb && tb.main != null ? r1(tb.main / Math.max(1, iv.length)) : null,
    gpuProcPerFrame: tb && tb.CrGpuMain != null ? r1(tb.CrGpuMain / Math.max(1, iv.length)) : null,
    byKind: Object.fromEntries(Object.keys(kinds).map((k) => { const a = fr.filter((f) => f[2] === k).map(gi); return [k, [a.length, r1(q(a, 0.5)), r1(q(a, 0.95))]]; })),
    lstats: R.ls,
    settle: after.map((f, k) => [f[2], r1(ga[k])]).slice(0, 4), settleMax: r1(Math.max(...ga, 0)),
  };
}

const OUT = path.join(here, 'perf', NAME); fs.mkdirSync(OUT, { recursive: true });
const all = [];
// v3's view in Peter's state (jig and panel open): the spike takes the same s0, ox, oy, so both show the same map
{ const P = await open('v3', 'region'); v3view = P.info.view; await P.close(); }
const gl = await (async () => { const P = await openTab(B, 'about:blank', { W, H, DPR }); const r = await P.ev(`(() => { const c = document.createElement('canvas').getContext('webgl2'); const d = c.getExtension('WEBGL_debug_renderer_info'); return d ? c.getParameter(d.UNMASKED_RENDERER_WEBGL) : c.getParameter(c.RENDERER); })()`); await P.close(); return r; })();
console.log(`bench ${NAME} | ${version} | ${gl} | ${W}x${H} dpr ${DPR} | reps ${REPS} | v3 view s0 ${v3view.s0} ox ${v3view.ox} oy ${v3view.oy} k ${v3view.k}`);
all.push({ version, renderer: gl, v3view });
for (let rep = 1; rep <= REPS; rep++) for (const state of STATES) for (const target of TARGETS) {
  const P = await open(target, state);
  for (const op of OPS) {
    let r;
    try { r = await runOp(P, op); } catch (e) { r = { op, error: String(e).slice(0, 300) }; }
    const row = { rep, target, state, focus: P.info.focus, cw: P.info.cw, ch: P.info.ch, probeIdle: P.info.probeIdle, ...r };
    all.push(row);
    if (rep === 1 && op === OPS[0]) console.log(JSON.stringify(P.info).slice(0, 300));
    console.log(`${target} ${state.padEnd(6)} ${op.padEnd(5)} rep${rep}: gpu-incl ${r.gpuInclMed}/${r.gpuInclP95} max ${r.gpuInclMax} | js ${r.jsMed} probe ${r.probeMed} (idle ${P.info.probeIdle}) | rAF ${r.rafMed}/${r.rafP95} | main/frame ${r.mainPerFrame} gpu-proc/frame ${r.gpuProcPerFrame} | by kind [n, med, p95] ${JSON.stringify(r.byKind)} | settle ${JSON.stringify(r.settle)} ${r.error || ''}`);
  }
  await P.close().catch(() => {});
}
fs.writeFileSync(path.join(OUT, 'bench.json'), JSON.stringify(all, null, 1));
B.close();
process.exit(0);
