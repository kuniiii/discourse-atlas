// The phone check in a Chrome over CDP: v4 at 390 x 844, dpr 3, touch, with real touch input through
// Chrome's pipeline (CDP Input.dispatchTouchEvent). The first screen (the name, the one line and two recent works with
// links, also while the data is still loading, and at 360 x 640), layout, a one-finger pan and a pinch above the half
// sheet, a tap that pins a dot's card, the lens from its button (a tap moves it, a tap on a title pins), the sheet's
// three stops (dragged by its head, the handle's tap, a tab's tap), a new focus raising it, its Sources tab, a long
// press, a shared place link.
//   node atlas-v4/checks/phone.mjs --cdp PORT [--url BASE] [--no-shots]   ->  checks/phone.json, checks/shots/phone-*.png
// --no-shots: the checks without pictures (when a session's screenshot budget is spent)
// PORT: a Chrome started with --remote-debugging-port. BASE: the atlas-v4 folder over http (ATLAS_URL; default
// http://localhost:8000/); it opens index.test.html.
import fs from 'node:fs';
import path from 'node:path';
import { connect, openTab, sleep } from './cdp.mjs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const here = path.dirname(new URL(import.meta.url).pathname), OUT = path.join(here, 'shots');
fs.mkdirSync(OUT, { recursive: true });
const B = await connect(arg('--cdp', '9343')), errs = [];
const phoneTab = async () => { const t = await openTab(B, 'about:blank', { W: 390, H: 844, DPR: 3, errors: errs });
  await t.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 3, mobile: true });
  await t.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 }); return t; };
let P = await phoneTab();
const BASE = arg('--url', process.env.ATLAS_URL || 'http://localhost:8000/') + 'index.test.html?p=';
const ev = (x) => P.ev(x), out = [], ok = (name, pass, detail) => { out.push({ name, pass: !!pass, detail }); console.log((pass ? 'pass ' : 'FAIL ') + name + ' ' + String(JSON.stringify(detail) || '').slice(0, 200)); };
const ready = async () => { for (let k = 0; k < 150; k++) { await sleep(200); try { if (await P.ev('!!window.atlasReady')) break; } catch (e) { /* loading */ } } await sleep(1500); };
// the first screen: the name, the one line with the works count, and the recent works of the first echoes with their
// links, each fully inside the viewport and the top element at its own middle
const FIRST = `(() => { const vis = (el) => { if (!el) return null; const r = el.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
    return { y: [Math.round(r.top), Math.round(r.bottom)], on: r.width > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && !!t && (t === el || el.contains(t)), text: el.textContent.trim().slice(0, 60), href: el.href || '' }; };
  return { loading: document.body.classList.contains('loading'), name: vis(document.querySelector('.topbar .name')), line: vis(document.querySelector('#entry .entry-line')),
    links: [...document.querySelectorAll('#entry .echo-now a.item-title')].slice(0, 3).map(vis), sheet: Math.round(document.getElementById('panel').getBoundingClientRect().height), find: parseFloat(getComputedStyle(document.getElementById('find')).fontSize),
    meta: document.querySelector('meta[name=viewport]').content, sw: document.documentElement.scrollWidth }; })()`;
const firstOk = (F, n) => F.name && F.name.on && F.name.text === 'Discourse Atlas' && F.line && F.line.on && /^[\d,]+ works from HCI research and AI builders, on one map\.$/.test(F.line.text) && F.links.filter((l) => l.on && /^https?:/.test(l.href)).length >= n;
// while the data is still on its way (its request blocked here): the same list, as plain HTML
await P.send('Network.enable'); await P.send('Network.setBlockedURLs', { urls: ['*atlas.v1*'] });
await P.send('Page.navigate', { url: BASE + Date.now() }); await sleep(3000);
{ const F = await ev(FIRST); ok('while the data loads (its request blocked): the name, the one line and two recent works with links are on the first screen', F.loading && firstOk(F, 2), F); }
await P.send('Network.setBlockedURLs', { urls: [] }); errs.length = 0;   // the blocked request's own failure is this check's doing
// a fresh visit, nothing tapped
await P.send('Page.navigate', { url: BASE + Date.now() }); await ready();
{ const F = await ev(FIRST);
  ok('first screen on a fresh visit at 390 x 844: the name, the one line and two recent works with links, the sheet at half', !F.loading && firstOk(F, 2) && F.sheet >= 300 && F.sheet <= 440 && F.sw <= 390, F);
  ok('the platform floor: the find field at 16 px or more, viewport-fit=cover and no zoom lock in the viewport meta', F.find >= 16 && /viewport-fit=cover/.test(F.meta) && !/maximum-scale|user-scalable/.test(F.meta), [F.find, F.meta]);
  await P.send('Emulation.setDeviceMetricsOverride', { width: 360, height: 640, deviceScaleFactor: 3, mobile: true }); await sleep(900);
  const G = await ev(FIRST);
  ok('first screen at 360 x 640: the name, the one line and one recent work with its link', firstOk(G, 1) && G.sw <= 360, G);
  await P.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 3, mobile: true }); await sleep(600); }
await P.send('Page.navigate', { url: BASE + Date.now() + '#in=0' }); await ready();
const touch = (type, pts) => P.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id, radiusX: 4, radiusY: 4, force: 1 })) });
const shot = argv.includes('--no-shots') ? async () => {} : async (name) => { const s = await P.send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(path.join(OUT, 'phone-' + name + '.png'), Buffer.from(s.data, 'base64')); };
async function tap(x, y, hold) { await touch('touchStart', [[x, y]]); await sleep(hold || 60); await touch('touchEnd', []); await sleep(250); }
async function drag(x0, y0, x1, y1, n) { await touch('touchStart', [[x0, y0]]); for (let i = 1; i <= n; i++) { await touch('touchMove', [[x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n]]); await sleep(16); } await touch('touchEnd', []); await sleep(300); }
const st = () => ev('atlasState()'), rect = (sel) => ev(`(() => { const r = document.querySelector(${JSON.stringify(sel)}).getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height, r: r.right, b: r.bottom }; })()`);
await shot('1-default');
// first paint: the poster, placed by CSS before any script, sat where the map drew its first frame
{ const p = await ev('atlasPoster()'), near = (r) => r && p.want && Math.abs(r.left - p.want.left) < 1.5 && Math.abs(r.top - p.want.top) < 1.5 && Math.abs(r.width - p.want.width) < 1.5;
  ok('first paint on a phone: the poster sat where the map drew its first frame, by CSS alone and after poster.js', near(p.css) && near(p.js), p); }
// layout
const L = await ev(`(() => { const de = document.documentElement, p = document.getElementById('panel').getBoundingClientRect(), g = document.getElementById('gl').getBoundingClientRect(), t = document.getElementById('time').getBoundingClientRect(), z = document.getElementById('zoomctl').getBoundingClientRect(), f = document.getElementById('fbar').getBoundingClientRect();
  return { sw: de.scrollWidth, sh: de.scrollHeight, iw: innerWidth, ih: innerHeight, panel: [p.left, p.top, p.right, p.bottom], gl: [g.left, g.top, g.right, g.bottom], time: [t.left, t.right, t.bottom], zoom: [z.left, z.right, z.bottom], fbar: [f.left, f.right], jig: getComputedStyle(document.getElementById('jig')).display, dpr: atlasState().dpr, cw: atlasState().cw }; })()`);
ok('layout at 390 x 844: no page scroll, the map fills the stage, the panel a sheet at its half stop at the bottom, the strip and zoom above it, the jig closed',
  L.sw <= 390 && L.sh <= 844 && L.gl[0] === 0 && Math.abs(L.gl[2] - 390) < 1 && L.panel[0] === 0 && Math.abs(L.panel[2] - 390) < 1 && Math.abs(L.panel[3] - 844) < 1 && L.panel[3] - L.panel[1] >= 300 && L.panel[3] - L.panel[1] <= 440 && L.time[0] >= 0 && L.time[1] <= 390 && L.time[2] <= L.panel[1] && L.zoom[1] <= 390 && L.zoom[2] <= L.panel[1] && L.fbar[1] <= 390 && L.jig === 'none', L);
// the maker line: the name alone, linked, left of the zoom buttons and above the strip, off the sheet and its handle
{ const A = await ev(`(() => { const at = document.getElementById('attrib'), a = at.querySelector('a'), R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, r = R(at), ar = R(a);
    const hit = (q) => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1];
    return { text: at.innerText.replace(/\\s+/g, ' ').trim(), href: a.href, r, time: R(document.getElementById('time')), panel: R(document.getElementById('panel')), zoom: R(document.getElementById('zoomctl')),
      touches: ['time', 'zoomctl', 'panel', 'grab', 'panel-tab'].filter((id) => hit(R(document.getElementById(id)))), top: document.elementFromPoint((ar[0] + ar[2]) / 2, (ar[1] + ar[3]) / 2) === a }; })()`);
  ok('the maker line on a phone: the name alone, linked to peterkun.com, left of the zoom buttons and above the sheet, off the sheet and its handle',
    A.text === 'Peter Kun' && /^https:\/\/peterkun\.com\/?$/.test(A.href) && A.r[0] >= 0 && A.r[2] <= A.zoom[0] && A.r[3] <= A.panel[1] && !A.touches.length && A.top, A); }
// one-finger pan, on the map above the half sheet
let s0 = await st();
await drag(200, 200, 260, 250, 12);
let s1 = await st();
const dx = (s0.view.cx - s1.view.cx) * s0.view.s0 * s0.view.k, dy = (s0.view.cy - s1.view.cy) * s0.view.s0 * s0.view.k;
ok('with the sheet at half, a one-finger drag on the map pans it by the drag', s1.sheet === 1 && Math.abs(dx - 60) < 3 && Math.abs(dy - 50) < 3, [dx.toFixed(1), dy.toFixed(1), s1.sheet]);
await sleep(600);
// pinch
s0 = await st();
await touch('touchStart', [[195, 200], [195, 300]]);
for (let i = 1; i <= 12; i++) { await touch('touchMove', [[195, 200 - 50 * i / 12], [195, 300 + 50 * i / 12]]); await sleep(16); }
await touch('touchEnd', []); await sleep(400);
s1 = await st();
{ const vv = await ev('visualViewport.scale');
  ok('with the sheet at half, a pinch zooms the map (two fingers 100 px apart to 200 px: zoom times 2), not the page', s1.sheet === 1 && Math.abs(s1.view.k / s0.view.k - 2) < 0.08 && vv === 1, [s0.view.k.toFixed(2), s1.view.k.toFixed(2), vv]); }
await shot('2-pinched');
// tap a dot: its card pinned
await ev(`atlasDo.view(4); 1`); await sleep(500);
const d = await ev(`(() => { const d = atlasDo.dot(); const r = document.getElementById('gl').getBoundingClientRect(); return d && { id: d.id, x: d.x + r.left, y: d.y + r.top }; })()`);
await tap(Math.round(d.x), Math.round(d.y));
const PIN = `(() => { const R = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => Math.round(v * 10) / 10); };
  const c = document.getElementById('card'), s = atlasState(), a = c && c.querySelector('a.item-title'), x = document.getElementById('card-close'), xr = R(x);
  return { picked: s.picked >= 0 ? atlasApi.idOf(s.picked) : null, card: !!c && !c.hidden, r: R(c), panel: R(document.getElementById('panel')), time: R(document.getElementById('time')), zoom: R(document.getElementById('zoomctl')), href: a ? a.href : '', font: a ? parseFloat(getComputedStyle(a).fontSize) : 0,
    x: xr, xTop: !!x && document.elementFromPoint((xr[0] + xr[2]) / 2, (xr[1] + xr[3]) / 2) === x, small: c ? [...c.querySelectorAll('a, button')].map((e) => R(e)).filter((q) => q[3] - q[1] < 43.95).length : -1,   /* rects are rounded to 0.1 px: 44 can read 43.99999 */ focus: s.focus, stop: s.sheet }; })()`;
const pk = await ev(PIN);
ok('a tap on a dot pins its work in a card docked over the sheet (8 px from each side, its lower edge over the sheet\u2019s top), with a title link at 15 px or more, a 44 px close button, every link 44 px tall, and Fit and Lens above it',
  pk.picked === d.id && pk.card && pk.r[0] === 8 && pk.r[2] === 382 && pk.r[3] <= pk.panel[1] - 8 && pk.r[3] >= pk.panel[1] - 30 && /^https?:/.test(pk.href) && pk.font >= 15 && pk.x[2] - pk.x[0] >= 43.95 && pk.x[3] - pk.x[1] >= 43.95 && pk.xTop && pk.small === 0 && pk.zoom[3] <= pk.r[1], { dot: d, pk });
await shot('3-pinned');
// the card stays where it is while the map moves, and a tap on the open map closes it (and does nothing else)
{ await ev(`atlasDo.view(1); 1`); await sleep(500); const a = await ev(PIN);
  await tap(376, 70); const b = await ev(`(() => { const s = atlasState(); return { card: !!document.getElementById('card'), picked: s.picked, focus: s.focus }; })()`);
  ok('the docked card stays in place when the map moves, and a tap on the open map closes it', a.card && a.r[1] === pk.r[1] && a.r[3] === pk.r[3] && !b.card && b.picked < 0 && b.focus === a.focus, { moved: a.r, was: pk.r, after: b });
  await ev(`atlasDo.view(4); 1`); await sleep(500); }
// the lens by its button
const lb = await rect('#tool-lens');
await tap(Math.round(lb.x + lb.w / 2), Math.round(lb.y + lb.h / 2));
let ls = await ev(`atlasDo.lens()`);
ok('the Lens button opens a held lens with its works listed', ls.on && ls.held && ls.stats && ls.stats.n > 0 && ls.hits.length > 0, ls.stats);
await tap(150, 300); ls = await ev(`atlasDo.lens()`);
ok('a tap moves the lens there', ls.on && Math.abs(ls.x - 150) < 2 && Math.abs(ls.y - (300 - 52)) < 3, [ls.x, ls.y]);
await shot('4-lens');
if (ls.hits.length) {
  const top = (await rect('#gl')).y, b = ls.hits[0].box;
  await tap(Math.round(b.x + Math.min(30, b.w / 2)), Math.round(top + b.y + b.h / 2));
  const p2 = await ev(`(() => { const s = atlasState(); return s.picked >= 0 ? atlasApi.idOf(s.picked) : null; })()`);
  ok('a tap on a lens title pins that work', p2 === ls.hits[0].id, [p2, ls.hits[0].id]);
}
// (the button lowered the sheet to its peek when it opened the lens, so it stands lower now; the sheet goes back to half for what follows)
{ const q = await rect('#tool-lens'), stop = (await st()).sheet; await tap(Math.round(q.x + q.w / 2), Math.round(q.y + q.h / 2));
  await ev(`document.getElementById('card-close') && document.getElementById('card-close').click(); 1`); await sleep(200);
  ok('the Lens button lowered the sheet to its peek when it opened the lens, and closes the lens', stop === 0 && !(await ev(`atlasDo.lens()`)).on, { stop });
  const g = await rect('#grab'); await tap(Math.round(g.x + g.w / 2), Math.round(g.y + g.h / 2)); await sleep(500); }
// the sheet: three stops (peek, half, full). The whole head drags it and a release snaps; the handle's tap toggles
// (peek to half, half to peek, full to half); a tab's tap still switches the tab
// (read once the snap has ended: on a slow machine its 200 ms can take a few frames longer)
const settled = async () => { for (let k = 0; k < 40; k++) { if (await ev(`(() => { const p = document.getElementById('panel'); return !p.style.height && !p.getAnimations().length; })()`)) return; await sleep(100); } };
const sheet = async () => { await settled(); const r = await rect('#panel'), q = await st(); return { stop: q.sheet, h: Math.round(r.h * 10) / 10, b: r.b, tab: q.tab }; };
const headDrag = async (sel, to, rest, n = 16) => { const g = await rect(sel), x = Math.round(g.x + g.w / 2), y = Math.round(g.y + g.h / 2); await touch('touchStart', [[x, y]]); for (let i = 1; i <= n; i++) { await touch('touchMove', [[x, y + (to - y) * i / n]]); await sleep(16); } await sleep(rest || 0); await touch('touchEnd', []); await sleep(500); };
const tapOn = async (sel) => { const g = await rect(sel); await tap(Math.round(g.x + g.w / 2), Math.round(g.y + g.h / 2)); await sleep(350); };
await ev(`atlasApi.setFocus('|'); atlasDo.view(1, 0.5, 0.5); 1`); await sleep(500);
{ const a0 = await sheet(), v0 = (await st()).view;
  await headDrag('#grab', 90, 200); const a1 = await sheet();          // a slow drag far up: full
  await headDrag('#grab', 800, 200); const a2 = await sheet(), v2 = (await st()).view;   // far down: peek
  await headDrag('.tab[data-tab="about"]', 480, 200); const a3 = await sheet();   // by the tab row, to near the half stop: half, and no tab switched
  await headDrag('#grab', Math.round((await rect('#grab')).y) + 22 - 60, 0, 4); const a4 = await sheet();   // a short quick flick up from half (60 px): full
  await headDrag('#grab', Math.round((await rect('#grab')).y) + 22 + 60, 0, 4); const a5 = await sheet();   // a short quick flick down from full (60 px): half
  ok('real touches drag the sheet by its head to all three stops and it snaps to each (a slow drag to the nearest stop, a flick one stop on); a drag on a tab moves the sheet, not the tab',
    a0.stop === 1 && a1.stop === 2 && Math.abs(a1.h - (844 - 52 - 8)) < 1.5 && a2.stop === 0 && Math.abs(a2.h - 67) < 1.5 && a3.stop === 1 && a3.h >= 300 && a3.h <= 440 && a3.tab === 'focus' && a4.stop === 2 && a5.stop === 1 && [a1, a2, a3, a4, a5].every((q) => Math.abs(q.b - 844) < 1),
    [a0, a1, a2, a3, a4, a5].map((q) => q.stop + ':' + q.h));
  ok('a map nobody moved is fitted again in the open area when the sheet changes its stop', v0.k === 1 && v2.k === 1 && v2.cx === 0.5 && v2.s0 > v0.s0 + 20 /* 20, not 40: at half the strip is hidden now, so the map there is larger than it was */, [v0.s0.toFixed(1), v2.s0.toFixed(1)]);
  await tapOn('#grab'); const t1 = await sheet();   // half to peek
  await tapOn('#grab'); const t2 = await sheet();   // peek to half
  await headDrag('#grab', 90, 200); await tapOn('#grab'); const t3 = await sheet();   // full to half
  await tapOn('.tab[data-tab="about"]'); const t4 = await sheet();
  await tapOn('.tab[data-tab="focus"]'); const t5 = await sheet();
  ok('a tap on the handle toggles the sheet (half to peek, peek to half, full to half) and a tap on a tab still switches the tab',
    t1.stop === 0 && t2.stop === 1 && t3.stop === 1 && t4.tab === 'about' && t4.stop === 1 && t5.tab === 'focus', [t1, t2, t3, t4, t5].map((q) => q.stop + ':' + q.tab));
  const O = await ev(`(() => { const R = (id) => { const r = document.getElementById(id).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }; return { panel: R('panel'), time: R('time'), zoom: R('zoomctl'), attrib: R('attrib'), x: getComputedStyle(document.getElementById('panel-close')).display, tab: getComputedStyle(document.getElementById('panel-tab')).display, z: [...document.querySelectorAll('#zoomctl button')].filter((b) => b.offsetWidth).length }; })()`);
  O.td = await ev(`getComputedStyle(document.getElementById('time')).display`);
  ok('at half the time strip is hidden; Fit, Lens and the maker line stand over the sheet, clear of the handle\u2019s 24 px finger band; no close x, no dock tab, no plus and minus on a phone',
    O.td === 'none' && O.zoom[3] <= O.panel[1] - 24 && O.attrib[3] <= O.panel[1] - 24 && O.x === 'none' && O.tab === 'none' && O.z === 2, O); }
// a new focus raises the sheet from its peek to half, with a pick on screen and no second tap: a place, a region name, a phrase
const picks = async () => { await settled(); return ev(`(() => { const s = atlasState(), p = document.getElementById('panel').getBoundingClientRect(); const n = [...document.querySelectorAll('#scroll a.item-title')].filter((el) => { const r = el.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return r.width > 0 && r.top >= 0 && r.bottom <= innerHeight && !!t && (t === el || el.contains(t)); }).length;
  return { focus: s.focus, stop: s.sheet, h: Math.round(p.height), title: (document.getElementById('fx-title') || {}).textContent || '', picks: n, list: !!document.getElementById('fx-picks') }; })()`); };
const toPeek = async () => { await ev(`document.getElementById('card-close') && document.getElementById('card-close').click(); atlasApi.setFocus('|'); 1`); await sleep(250); if ((await st()).sheet !== 0) await tapOn('#grab'); };
{ // a place: at this zoom a tap on open map (no word, no dot under the finger) opens the place there. The points tried
  // are the ones farthest from any dot and word; each try is one tap from a fresh peek.
  await toPeek(); await ev(`atlasDo.view(3, 0.5, 0.5); 1`); await sleep(600);
  const pts = await ev(`(() => { const dots = atlasDot(30000), labs = atlasDrawn(), all = [];
    for (let y = 120; y < 560; y += 10) for (let x = 70; x < 300; x += 10) { let d = 1e9; for (const q of dots) d = Math.min(d, Math.hypot(q.pageX - x, q.pageY - y)); for (const L of labs) if (Math.abs(L.y - y) < 18 && Math.abs(L.x - x) < 100) d = 0; all.push([x, y, Math.round(d)]); }
    all.sort((a, b) => b[2] - a[2]); const out = []; for (const p of all) { if (out.every((q) => Math.hypot(q[0] - p[0], q[1] - p[1]) > 60)) out.push(p); if (out.length >= 4) break; } return out; })()`);
  let got = null, tries = 0;
  for (const [x, y, d] of pts) {
    if (tries) { await toPeek(); await ev(`atlasDo.view(3, 0.5, 0.5); 1`); await sleep(500); }
    tries++;
    const before = (await st()).sheet; await tap(x, y); await sleep(700);
    const a = await picks(); if (/^c\d+\|$/.test(a.focus)) { got = { at: [x, y], clear: d, before, ...a }; break; }
  }
  ok('one tap on a place on the map, the sheet at its peek: the sheet rises to half with a pick link on screen', got && got.before === 0 && got.stop >= 1 && got.h >= 300 && got.list && got.picks >= 1, { tries, got });
  await toPeek(); await ev(`atlasDo.view(1, 0.5, 0.5); 1`); await sleep(500);
  const r = await ev(`(() => { const L = atlasDrawn().filter((q) => q.kind === 'r' && q.x > 60 && q.x < 320 && q.y > 120 && q.y < 640)[0]; return L && { x: L.x, y: L.y, text: L.text }; })()`);
  if (r) { await tap(Math.round(r.x), Math.round(r.y)); await sleep(700); }
  const b = await picks();
  ok('one tap on a region name, the sheet at its peek: the sheet rises to half with a pick link on screen', r && /^r\d+\|$/.test(b.focus) && b.stop >= 1 && b.h >= 300 && b.picks >= 1, { r, b }); }
// a word tap opens its spot, again from the peek
await toPeek(); await ev(`atlasDo.view(1, 0.5, 0.5); 1`); await sleep(500);
const w = await ev(`(() => { const r = document.getElementById('gl').getBoundingClientRect(); const L = atlasDrawn().filter((q) => q.kind === 't' && q.x > 40 && q.x < 350 && q.y > 120 && q.y < 600)[0]; return L && { x: L.x, y: L.y, text: L.text }; })()`);
if (w) { await tap(Math.round(w.x), Math.round(w.y)); await sleep(500); }
const f1 = await ev(`atlasState().focus`);
ok('a tap on a word opens its spot (the chip in the bar, the name out of its way)', w && /^s\d+\|$/.test(f1) && await ev(`getComputedStyle(document.querySelector('.topbar .name')).display === 'none' && !!document.querySelector('#f-chips .fchip')`), [w && w.text, f1]);
await settled();
const sh = await rect('#panel'), title = await ev(`(document.getElementById('fx-title') || {}).textContent || ''`);
ok('and the sheet rose to half by itself with the focus in it', (await st()).sheet === 1 && sh.h >= 300 && sh.h <= 440 && Math.abs(sh.b - 844) < 1 && title.length > 3, [sh.h, title]);
await shot('5-sheet');
// the sources list in the sheet: the Sources tab, a tap on a source filters to it, All clears it
{ const t = await rect('.tab[data-tab="sources"]');
  await tap(Math.round(t.x + t.w / 2), Math.round(t.y + t.h / 2)); await sleep(300);
  const rowAt = (re) => ev(`(() => { const r = [...document.querySelectorAll('#scroll .srcl-row')].find((x) => ${re}.test(x.querySelector('.lab').textContent)); if (!r) return null; r.scrollIntoView({ block: 'center' }); const b = r.getBoundingClientRect(); return { x: b.left + 30, y: b.top + b.height / 2, h: b.height, n: r.querySelector('.n').textContent }; })()`);
  const hn = await rowAt('/^HACKER NEWS$/'); await sleep(150);
  const hn2 = await rowAt('/^HACKER NEWS$/');
  if (hn2) await tap(Math.round(hn2.x), Math.round(hn2.y));
  const a = await ev(`({ src: atlasState().src.join(','), n: atlasState().n, tab: document.getElementById('tab-src-n').textContent, rows: document.querySelectorAll('#scroll .srcl-row').length })`);
  const all = await ev(`(() => { const b = document.querySelector('#scroll .srcp[data-preset="all"]'); b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  await tap(Math.round(all.x), Math.round(all.y));
  const z = await ev(`atlasState().src.length`);
  ok('the sheet’s Sources tab: the same list, rows a finger tall; a tap on Hacker News filters to it, All clears it', hn && hn.h >= 30 && a.src === 'news' && a.tab === '1' && a.rows > 15 && z === 0, { hn, a, z });
  await shot('5b-sources');
  const f = await rect('.tab[data-tab="focus"]'); await tap(Math.round(f.x + f.w / 2), Math.round(f.y + f.h / 2)); await sleep(200); }
await tapOn('#grab');
{ const q = await sheet(); ok('the handle lowers it to its peek: the handle row and the tab row', q.stop === 0 && Math.abs(q.h - 67) < 1.5, q); }
// a long press opens a held lens where the finger is
await ev(`atlasApi.setFocus('|'); atlasDo.view(3); 1`); await sleep(400);
await tap(200, 300, 700);
ls = await ev(`atlasDo.lens()`);
ok('a long press opens a held lens at the finger', ls.on && ls.held && Math.abs(ls.x - 200) < 2, [ls.x, ls.y]);
await shot('6-longpress');
// a shared place link, on load: the place's picks are on screen
await P.send('Page.navigate', { url: BASE + Date.now() + '#pl=c3a' }); await ready();
{ const a = await picks(); ok('a shared place link (#pl=c3a) lands with the sheet at half and the place\u2019s picks on screen', /^c\d+\|$/.test(a.focus) && a.stop >= 1 && a.h >= 300 && a.list && a.picks >= 1 && a.title.length > 3, a); }
// ---- fingers, find, time, words and the foot (5 Dec 2026)
await P.send('Page.navigate', { url: BASE + Date.now() + '#in=0' }); await ready();
const RR = `const R = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => Math.round(v * 10) / 10); }, top = (el) => { const r = el.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return !!t && (t === el || el.contains(t)); };`;
// the foot: the sheet's content ends with the places as text, the method and the maker line
{ await ev(`document.getElementById('scroll').scrollTop = 1e6; 1`); await sleep(300);
  const F = await ev(`(() => { ${RR} const sc = document.getElementById('scroll'), ft = document.getElementById('sheet-foot'), m = ft && ft.querySelector('.foot-maker'), a = m && m.querySelector('a'), pl = document.getElementById('foot-places'), me = document.getElementById('foot-method');
    return { last: !!ft && sc.lastElementChild === ft, maker: m ? m.textContent : '', href: a ? a.href : '', name: a ? a.textContent : '', a: R(a), places: pl ? [pl.getAttribute('href'), pl.textContent, R(pl), top(pl)] : null, method: me ? [me.textContent, R(me), top(me)] : null }; })()`);
  await tapOn('#foot-method'); const q = await sheet();
  const how = await ev(`(() => { const h = document.getElementById('how-h'), s = document.getElementById('scroll').getBoundingClientRect(); return h ? Math.round(h.getBoundingClientRect().top - s.top) : null; })()`);
  ok('the sheet ends with the foot: Every place, as text (the p/ index), Method (here the About tab’s part on it) and “Made by Peter Kun and his agent buddies” with the name linked to peterkun.com; each 44 px tall',
    F.last && F.maker === 'Made by Peter Kun and his agent buddies' && F.name === 'Peter Kun' && /^https:\/\/peterkun\.com\/?$/.test(F.href) && F.a[3] - F.a[1] >= 44 && F.places && F.places[0] === 'p/' && F.places[2][3] - F.places[2][1] >= 44 && F.places[3] && F.method && F.method[1][3] - F.method[1][1] >= 44 && q.tab === 'about' && how != null && how >= 0 && how < 200, { F, tab: q.tab, how });
  await tapOn('.tab[data-tab="focus"]'); }
// the words: nothing a visitor reads or hears on a phone names a mouse or a key
{ const scan = `(() => { const bad = /\\b(click|clicks|clicked|clicking|scroll|scrolls|scrolling|hover|hovers|wheel|shift|esc|escape|ctrl|cmd|key(?! points)|keys|keyboard)\\b/i, out = [];
    for (const el of document.querySelectorAll('body *')) { if (el.closest('#jig, .dbg-log, script, style, noscript, template') || !el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') continue;
      for (const n of el.childNodes) if (n.nodeType === 3 && bad.test(n.textContent)) out.push(n.textContent.trim().slice(0, 70));
      for (const k of ['title', 'aria-label', 'placeholder']) { const v = el.getAttribute(k); if (v && bad.test(v)) out.push(k + ': ' + v.slice(0, 70)); } }
    return out; })()`;
  const W = { start: await ev(scan) };
  await tapOn('.tab[data-tab="about"]'); W.about = await ev(scan);
  await tapOn('.tab[data-tab="sources"]'); W.sources = await ev(scan);
  await tapOn('.tab[data-tab="focus"]'); await ev(`atlasApi.setFocus('c11|'); 1`); await sleep(600); W.place = await ev(scan);
  await ev(`atlasApi.setFocus('|'); 1`); await sleep(400);
  W.keys = await ev(`document.getElementById('keys').textContent`);
  ok('no text, title or label on the phone layout says click, scroll, hover, wheel or a key (the start, About, Sources, a place); the map’s description names drag, pinch, tap, press and hold',
    !W.start.length && !W.about.length && !W.sources.length && !W.place.length && /drag/.test(W.keys) && /pinch/.test(W.keys) && /tap/.test(W.keys) && /press and hold/.test(W.keys), W); }
// two quick taps zoom the map one step
{ await ev(`atlasApi.setFocus('|'); atlasDo.view(1); 1`); await sleep(500);
  await touch('touchStart', [[376, 70]]); await sleep(40); await touch('touchEnd', []); await sleep(90); await touch('touchStart', [[376, 70]]); await sleep(40); await touch('touchEnd', []); await sleep(900);
  const q = await st(); ok('two quick taps on the open map zoom it in one step (times 2) and open nothing', Math.abs(q.view.k - 2) < 0.05 && q.focus === '|' && q.picked < 0, [q.view.k, q.focus]);
  await ev(`atlasDo.view(1); 1`); await sleep(400); }
// the Lens button lowers the sheet to its peek, then opens the lens in the middle of the map
{ const s0 = await sheet(); await tapOn('#tool-lens'); const s1 = await sheet(), l = await ev(`atlasDo.lens()`), g = await rect('#gl'), t = await rect('#time');
  ok('from half, the Lens button lowers the sheet to its peek and opens the lens in the middle of the open map', s0.stop === 1 && s1.stop === 0 && l.on && Math.abs(l.x - 195) < 30 && g.y + l.y > 52 && g.y + l.y < t.y, { from: s0.stop, to: s1.stop, lens: [l.x, l.y], strip: t.y });
  await tapOn('#tool-lens'); }
// (a tab of its own from here on: in the first tab, after the long press, this Chrome stops handing touch events to the
// page's own listeners, though taps still click. Cause not found; a fresh tab behaves like a fresh visit.)
await P.close().catch(() => {}); P = await phoneTab();
await P.send('Page.navigate', { url: BASE + Date.now() + '#in=0' }); await ready();
{ const g = await rect('#grab'); await tap(Math.round(g.x + g.w / 2), Math.round(g.y + g.h / 2)); await sleep(500); }
// the time strip, at the peek: a touch that does not travel changes nothing; a sideways drag sets a range; one button brings the whole span back
{ const T = async () => ev(`(() => { ${RR} const b = document.getElementById('win-all'), s = document.getElementById('time'); return { text: document.getElementById('win-text').textContent, strip: getComputedStyle(s).display, r: R(s), panel: R(document.getElementById('panel')), all: b.hidden ? null : R(b), allTop: !b.hidden && top(b), play: R(document.getElementById('play')) }; })()`);
  const t0 = await T(), g = await rect('#tl'), y = Math.round(g.y + g.h / 2);
  await tap(Math.round(g.x + g.w * 0.5), y, 120); const t1 = await T();
  await drag(Math.round(g.x + g.w * 0.5), y, Math.round(g.x + g.w * 0.5) + 4, y, 2); const t2 = await T();
  await drag(Math.round(g.x + g.w * 0.5), y, Math.round(g.x + g.w * 0.5) + 2, y - 40, 6); const t2b = await T();
  await drag(Math.round(g.x + g.w * 0.45), y, Math.round(g.x + g.w * 0.8), y, 10); const t3 = await T();
  ok('at the peek the time strip is back, 24 px or more over the sheet; a touch down and up on it, a 4 px wobble and an upward drag leave the range alone; a sideways drag sets a range and shows a 44 px “All time” button',
    t0.strip !== 'none' && t0.r[3] <= t0.panel[1] - 24 && !t0.all && t1.text === t0.text && t2.text === t0.text && t2b.text === t0.text && t3.text !== t0.text && t3.all && t3.all[2] - t3.all[0] >= 44 && t3.all[3] - t3.all[1] >= 44 && t3.allTop && t3.play[3] - t3.play[1] >= 44,
    { whole: t0.text, tap: t1.text, wobble: t2.text, up: t2b.text, dragged: t3.text, all: t3.all, strip: t0.r, panel: t0.panel });
  // at half the strip is away: the sheet names the range first, with its own button
  await tapOn('#grab'); const s1 = await sheet();
  const H = await ev(`(() => { ${RR} const l = document.getElementById('range-line'), b = document.getElementById('range-all'); return { first: !!l && document.getElementById('scroll').firstElementChild === l, text: l ? l.firstElementChild.textContent : '', b: R(b), bTop: !!b && top(b), strip: getComputedStyle(document.getElementById('time')).display }; })()`);
  if (H.b) await tapOn('#range-all'); const t4 = await T();
  ok('with a range on and the sheet at half, the sheet starts with the range and a 44 px “All time” button; a tap on it brings the whole span back', s1.stop === 1 && H.strip === 'none' && H.first && H.text.length > 3 && H.b && H.b[3] - H.b[1] >= 44 && H.b[2] - H.b[0] >= 44 && H.bTop && t4.text === t0.text && !(await ev(`!!document.getElementById('range-line')`)), { H, back: t4.text }); }
// find: rows a finger tall, the list above the keyboard line, and a choice puts the keyboard down and the place in the sheet
{ await tapOn('#find'); await P.send('Input.insertText', { text: 'voice' }); await sleep(900);
  const L = await ev(`(() => { ${RR} const o = document.getElementById('opts') || document.querySelector('.opts'), rows = [...o.querySelectorAll('.opt')].map((e) => R(e)); return { focused: document.activeElement === document.getElementById('find'), open: !o.hidden, list: R(o), n: rows.length, minH: Math.min(...rows.map((q) => q[3] - q[1])), vv: Math.round(visualViewport.height), first: rows[0], label: (o.querySelector('.opt .lab') || {}).textContent || '' }; })()`);
  await tap(Math.round((L.first[0] + L.first[2]) / 2), Math.round((L.first[1] + L.first[3]) / 2)); await sleep(900); const a = await picks();
  const A = await ev(`({ blurred: document.activeElement !== document.getElementById('find'), shut: (document.getElementById('opts') || document.querySelector('.opts')).hidden, card: !!document.getElementById('card') && !document.getElementById('card').hidden })`);
  ok('find on a phone: with “voice” typed the rows are 44 px or taller and the list ends above the bottom of the visible screen; a tap on the first row puts the keyboard down (the field blurs) and shows that place, phrase or work',
    L.focused && L.open && L.n >= 2 && L.minH >= 44 && L.list[3] <= L.vv && A.blurred && A.shut && ((a.focus !== '|' && a.stop >= 1 && a.title.length > 2) || A.card), { rows: L.n, minH: L.minH, list: L.list, vv: L.vv, chose: L.label, after: a, A }); }
const res = { passed: out.filter((o) => o.pass).length, steps: out, errors: errs };
fs.writeFileSync(path.join(here, 'phone.json'), JSON.stringify(res, null, 1));
console.log(`phone: ${res.passed} of ${out.length} pass; page errors: ${errs.length}`);
await P.close().catch(() => {}); B.close(); process.exit(res.passed === out.length && !errs.length ? 0 : 1);
