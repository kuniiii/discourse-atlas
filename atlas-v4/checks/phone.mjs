// The phone check in a Chrome over CDP: v4 at 390 x 844, dpr 3, touch, with real touch input through
// Chrome's pipeline (CDP Input.dispatchTouchEvent). Layout, a one-finger pan, a pinch, a tap that pins a dot's card,
// the lens from its button (a tap moves it, a tap on a title pins), the panel's sheet (fold and open), its Sources tab,
// a long press.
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
const P = await openTab(B, 'about:blank', { W: 390, H: 844, DPR: 3, errors: errs });
await P.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 3, mobile: true });
await P.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
await P.send('Page.navigate', { url: arg('--url', process.env.ATLAS_URL || 'http://localhost:8000/') + 'index.test.html?p=' + Date.now() + '#in=0' });
for (let k = 0; k < 150; k++) { await sleep(200); try { if (await P.ev('!!window.atlasReady')) break; } catch (e) { /* loading */ } }
await sleep(1500);
const ev = P.ev, out = [], ok = (name, pass, detail) => { out.push({ name, pass: !!pass, detail }); console.log((pass ? 'pass ' : 'FAIL ') + name + ' ' + String(JSON.stringify(detail) || '').slice(0, 200)); };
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
ok('layout at 390 x 844: no page scroll, the map fills the stage, the panel a folded sheet at the bottom, the strip and zoom on screen, the jig closed',
  L.sw <= 390 && L.sh <= 844 && L.gl[0] === 0 && Math.abs(L.gl[2] - 390) < 1 && L.panel[0] === 0 && Math.abs(L.panel[2] - 390) < 1 && Math.abs(L.panel[3] - 844) < 1 && L.panel[3] - L.panel[1] <= 46 && L.time[0] >= 0 && L.time[1] <= 390 && L.time[2] <= L.panel[1] && L.zoom[1] <= 390 && L.zoom[2] <= L.panel[1] && L.fbar[1] <= 390 && L.jig === 'none', L);
// the maker line: the name alone, linked, left of the zoom buttons and above the strip, off the sheet and its handle
{ const A = await ev(`(() => { const at = document.getElementById('attrib'), a = at.querySelector('a'), R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, r = R(at), ar = R(a);
    const hit = (q) => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1];
    return { text: at.innerText.replace(/\\s+/g, ' ').trim(), href: a.href, r, time: R(document.getElementById('time')), zoom: R(document.getElementById('zoomctl')),
      touches: ['time', 'zoomctl', 'panel', 'grab', 'panel-tab'].filter((id) => hit(R(document.getElementById(id)))), top: document.elementFromPoint((ar[0] + ar[2]) / 2, (ar[1] + ar[3]) / 2) === a }; })()`);
  ok('the maker line on a phone: the name alone, linked to peterkun.com, left of the zoom buttons and above the strip, off the sheet and its handle',
    A.text === 'Peter Kun' && /^https:\/\/peterkun\.com\/?$/.test(A.href) && A.r[0] >= 0 && A.r[2] <= A.zoom[0] && A.r[3] <= A.time[1] && !A.touches.length && A.top, A); }
// one-finger pan
let s0 = await st();
await drag(200, 420, 260, 470, 12);
let s1 = await st();
const dx = (s0.view.cx - s1.view.cx) * s0.view.s0 * s0.view.k, dy = (s0.view.cy - s1.view.cy) * s0.view.s0 * s0.view.k;
ok('a one-finger drag pans the map by the drag', Math.abs(dx - 60) < 3 && Math.abs(dy - 50) < 3, [dx.toFixed(1), dy.toFixed(1)]);
await sleep(600);
// pinch
s0 = await st();
await touch('touchStart', [[195, 380], [195, 480]]);
for (let i = 1; i <= 12; i++) { await touch('touchMove', [[195, 380 - 50 * i / 12], [195, 480 + 50 * i / 12]]); await sleep(16); }
await touch('touchEnd', []); await sleep(400);
s1 = await st();
ok('a pinch zooms (two fingers 100 px apart to 200 px: zoom times 2)', Math.abs(s1.view.k / s0.view.k - 2) < 0.08, [s0.view.k.toFixed(2), s1.view.k.toFixed(2)]);
await shot('2-pinched');
// tap a dot: its card pinned
await ev(`atlasDo.view(4); 1`); await sleep(500);
const d = await ev(`(() => { const d = atlasDo.dot(); const r = document.getElementById('gl').getBoundingClientRect(); return d && { id: d.id, x: d.x + r.left, y: d.y + r.top }; })()`);
await tap(Math.round(d.x), Math.round(d.y));
const pk = await ev(`(() => { const c = document.getElementById('card'), s = atlasState(); return { picked: s.picked >= 0 ? atlasApi.idOf(s.picked) : null, card: !!c && !c.hidden, r: c ? [c.getBoundingClientRect().left, c.getBoundingClientRect().top, c.getBoundingClientRect().right, c.getBoundingClientRect().bottom] : null }; })()`);
ok('a tap on a dot pins its card, on screen and off its dot', pk.picked === d.id && pk.card && pk.r[0] >= 0 && pk.r[2] <= 390 && !(d.y >= pk.r[1] && d.y <= pk.r[3] && d.x >= pk.r[0] && d.x <= pk.r[2]), { dot: d, pk });
await shot('3-pinned');
await ev(`document.getElementById('card-close').click(); 1`); await sleep(300);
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
await tap(Math.round(lb.x + lb.w / 2), Math.round(lb.y + lb.h / 2));
await ev(`document.getElementById('card-close') && document.getElementById('card-close').click(); 1`); await sleep(200);
ok('the Lens button closes it', !(await ev(`atlasDo.lens()`)).on);
// a word tap opens its spot; the sheet then opens from its handle
await ev(`atlasDo.view(1, 0.5, 0.5); 1`); await sleep(500);
const w = await ev(`(() => { const r = document.getElementById('gl').getBoundingClientRect(); const L = atlasDrawn().filter((q) => q.kind === 't' && q.x > 40 && q.x < 350 && q.y > 120 && q.y < 600)[0]; return L && { x: L.x, y: L.y, text: L.text }; })()`);
if (w) { await tap(Math.round(w.x), Math.round(w.y)); }
const f1 = await ev(`atlasState().focus`);
ok('a tap on a word opens its spot (the chip in the bar)', w && /^s\d+\|$/.test(f1), [w && w.text, f1]);
const g = await rect('#grab');
await tap(Math.round(g.x + g.w / 2), Math.round(g.y + g.h / 2)); await sleep(400);
const sh = await rect('#panel'), title = await ev(`(document.getElementById('fx-title') || {}).textContent || ''`);
ok('the handle opens the sheet (about half the height) with the focus in it', sh.h > 300 && sh.h < 480 && Math.abs(sh.b - 844) < 1 && title.length > 3, [sh.h, title]);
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
await tap(Math.round(g.x + g.w / 2), Math.round(sh.y + g.h / 2)); await sleep(400);
ok('the handle folds it again', (await rect('#panel')).h <= 46);
// a long press opens a held lens where the finger is
await ev(`atlasApi.setFocus('|'); atlasDo.view(3); 1`); await sleep(400);
await tap(200, 420, 700);
ls = await ev(`atlasDo.lens()`);
ok('a long press opens a held lens at the finger', ls.on && ls.held && Math.abs(ls.x - 200) < 2, [ls.x, ls.y]);
await shot('6-longpress');
const res = { passed: out.filter((o) => o.pass).length, steps: out, errors: errs };
fs.writeFileSync(path.join(here, 'phone.json'), JSON.stringify(res, null, 1));
console.log(`phone: ${res.passed} of ${out.length} pass; page errors: ${errs.length}`);
await P.close().catch(() => {}); B.close(); process.exit(res.passed === out.length && !errs.length ? 0 : 1);
