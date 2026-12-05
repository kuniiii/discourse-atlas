// First paint, measured (INTENT-AND-PLAN 3.8): a cold visit in Chrome over CDP, as a phone on a slow link (390 x 844,
// dpr 3, CPU 4 times slower, 1.6 Mbps down, 150 ms round trip) and as a laptop (1280 x 800, no throttling).
//   node scripts/launch/perf.mjs --cdp PORT --url BASE [--label NAME]   ->  prints and appends to scripts/launch/perf-log.json
// BASE: a public build served with gzip (scripts/launch/serve.mjs). Reports first contentful paint, largest contentful
// paint and what it was, layout shift, when the map was ready (window.atlasReady) and the bytes on the wire by then.
// The box draws WebGL in software (SwiftShader), so "map ready" is slower here than on a phone's GPU.
import fs from 'node:fs';
import path from 'node:path';
import { connect, sleep } from '../../atlas-v4/checks/cdp.mjs';
const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const B = await connect(opt('--cdp', '9343')), BASE = opt('--url', 'http://127.0.0.1:8740/'), LABEL = opt('--label', 'run');
const OBS = `window.__perf = { cls: 0, shifts: [] };
new PerformanceObserver((l) => { for (const e of l.getEntries()) { if (e.name === 'first-contentful-paint') __perf.fcp = e.startTime; } }).observe({ type: 'paint', buffered: true });
new PerformanceObserver((l) => { for (const e of l.getEntries()) { __perf.lcp = e.startTime; __perf.lcpEl = e.element ? (e.element.id || e.element.tagName) + (e.url ? ' ' + e.url.split('/').pop() : '') : e.url; } }).observe({ type: 'largest-contentful-paint', buffered: true });
new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) { __perf.cls += e.value; __perf.shifts.push([Math.round(e.startTime), e.value.toFixed(4), (e.sources || []).map((s) => s.node && (s.node.id || s.node.className || s.node.nodeName)).join(',')]); } }).observe({ type: 'layout-shift', buffered: true });
let __ready = false; Object.defineProperty(window, 'atlasReady', { configurable: true, get: () => __ready, set: (v) => { __ready = v; if (v && !__perf.ready) __perf.ready = performance.now(); } });`;
async function visit(profile) {
  const { targetId } = await B.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId: S } = await B.send('Target.attachToTarget', { targetId, flatten: true });
  const send = (m, p) => B.send(m, p, S);
  let bytes = 0, readyBytes = null;
  const onMsg = (m) => { if (m.sessionId === S && m.method === 'Network.loadingFinished') bytes += m.params.encodedDataLength; };
  B.on(onMsg);
  await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
  await send('Network.setCacheDisabled', { cacheDisabled: true });
  await send('Emulation.setDeviceMetricsOverride', profile.metrics);
  if (profile.net) await send('Network.emulateNetworkConditions', { offline: false, ...profile.net });
  if (profile.cpu) await send('Emulation.setCPUThrottlingRate', { rate: profile.cpu });
  await send('Page.addScriptToEvaluateOnNewDocument', { source: OBS });
  await send('Page.bringToFront');
  await send('Page.navigate', { url: BASE + '?perf=' + Date.now() });
  const t0 = Date.now();
  let p = null;
  while (Date.now() - t0 < 90000) {
    await sleep(250);
    try { p = (await send('Runtime.evaluate', { expression: 'JSON.stringify(window.__perf || null)', returnByValue: true })).result.value; p = JSON.parse(p); } catch (e) { p = null; }
    if (p && p.ready) { if (readyBytes == null) readyBytes = bytes; break; }
  }
  await sleep(1500);   // shifts after the map is up count too
  try { p = JSON.parse((await send('Runtime.evaluate', { expression: 'JSON.stringify(window.__perf)', returnByValue: true })).result.value); } catch (e) { /* keep */ }
  B.off(onMsg);
  await B.send('Target.closeTarget', { targetId });
  const r = (x) => (x == null ? null : Math.round(x));
  return { profile: profile.name, fcp: r(p && p.fcp), lcp: r(p && p.lcp), lcpEl: p && p.lcpEl, cls: p ? +p.cls.toFixed(4) : null, shifts: p && p.shifts.slice(0, 5), ready: r(p && p.ready), kB: readyBytes == null ? null : Math.round(readyBytes / 1e3) };
}
const PROFILES = [
  { name: 'phone, slow link', metrics: { width: 390, height: 844, deviceScaleFactor: 3, mobile: true }, net: { latency: 150, downloadThroughput: 1.6e6 / 8, uploadThroughput: 750e3 / 8 }, cpu: 4 },
  { name: 'laptop', metrics: { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false } },
];
const out = [];
for (const pr of PROFILES) { const v = await visit(pr); out.push(v); console.log(LABEL.padEnd(14) + pr.name.padEnd(18) + ' FCP ' + v.fcp + ' ms, LCP ' + v.lcp + ' ms (' + v.lcpEl + '), CLS ' + v.cls + ', map ready ' + v.ready + ' ms, ' + v.kB + ' kB by then'); }
const logf = path.join(path.dirname(new URL(import.meta.url).pathname), 'perf-log.json');
const log = fs.existsSync(logf) ? JSON.parse(fs.readFileSync(logf, 'utf8')) : [];
log.push({ at: new Date().toISOString(), label: LABEL, base: BASE, runs: out });
fs.writeFileSync(logf, JSON.stringify(log, null, 1));
process.exit(0);
