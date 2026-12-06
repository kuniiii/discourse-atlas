// The phone check in a Chrome over CDP: v4 at 390 x 844, dpr 3, touch, with real touch input through
// Chrome's pipeline (CDP Input.dispatchTouchEvent). The first screen (the name and the byline straight on the map, no
// bar, there at all times; the About tab's one line and two works with links, also while the data is still loading, and at 360 x 640),
// layout, a one-finger pan and a pinch above the half sheet, a tap that pins a dot's card, the lens from its button (a
// tap moves it, a tap on a title pins), the sheet's three stops (dragged by its head, the handle's tap, a tab's tap), a
// new focus raising it, its Filters tab, a long press, a shared place link, the time strip behind its button, the
// X in the find field that backs out one step at a time, the name as the way back to the start, the browser's Back to
// the start, and a pinned work on short screens.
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
// the first screen: the name and the byline top left, straight on the map; the About tab's start in the sheet, with its
// one line (the works count), its how-to and its works with their links. Each fully inside the viewport and the top
// element at its own middle. The name is a button of its own (the way back to the start), so it is the top element at
// its middle like the rest: nothing is drawn over the words.
const FIRST = `(() => {
  const vis = (el) => { if (!el) return null; const r = el.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2), cs = getComputedStyle(el);
    return { y: [Math.round(r.top), Math.round(r.bottom)], x: [Math.round(r.left), Math.round(r.right)], on: r.width > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && cs.visibility === 'visible' && +cs.opacity === 1 && !!t && (t === el || el.contains(t)), text: el.textContent.trim().slice(0, 60), href: el.href || '' }; };
  const sel = document.querySelector('.tab[aria-selected="true"]');
  return { loading: document.body.classList.contains('loading'), name: vis(document.querySelector('.topbar .name')), by: vis(document.querySelector('.topbar .byline')), tab: sel ? sel.dataset.tab : '', echoes: document.querySelectorAll('.echo, #entry[data-entry="e"]').length,
    line: vis(document.querySelector('#entry .entry-line')), how: vis(document.querySelector('#entry .start-how')),
    links: [...document.querySelectorAll('#entry .door a.item-title')].slice(0, 3).map((a) => vis(a)), sheet: Math.round(document.getElementById('panel').getBoundingClientRect().height), find: parseFloat(getComputedStyle(document.getElementById('find')).fontSize),
    meta: document.querySelector('meta[name=viewport]').content, sw: document.documentElement.scrollWidth }; })()`;
const firstOk = (F, n) => F.name && F.name.on && F.name.text === 'Discourse Atlas' && F.name.x[0] <= 20 && F.name.y[0] <= 16 && F.by && F.by.on && F.by.text === 'by Peter Kun' && /^https:\/\/peterkun\.com\/?$/.test(F.by.href) && F.by.x[0] === F.name.x[0] && F.by.y[0] >= F.name.y[1] - 1
  && F.tab === 'about' && F.echoes === 0 && F.line && F.line.on && /^[\d,]+ works from HCI research and AI builders, on one map\.$/.test(F.line.text) && F.how && F.how.on && F.links.filter((l) => l.on && /^https?:/.test(l.href)).length >= n;
// while the data is still on its way (its request blocked here): the same list, as plain HTML
await P.send('Network.enable'); await P.send('Network.setBlockedURLs', { urls: ['*atlas.v1*'] });
await P.send('Page.navigate', { url: BASE + Date.now() }); await sleep(3000);
{ const F = await ev(FIRST); ok('while the data loads (its request blocked): the name and the byline on the map, the About tab’s one line, its how-to and two works with links are on the first screen; no echoes', F.loading && firstOk(F, 2), F); }
await P.send('Network.setBlockedURLs', { urls: [] }); errs.length = 0;   // the blocked request's own failure is this check's doing
// a fresh visit, nothing tapped
await P.send('Page.navigate', { url: BASE + Date.now() }); await ready();
{ const F = await ev(FIRST);
  ok('first screen on a fresh visit at 390 x 844: the name and the byline on the map, the sheet at half on its About tab with the one line, the how-to and two works with links; no echoes', !F.loading && firstOk(F, 2) && F.sheet >= 300 && F.sheet <= 440 && F.sw <= 390, F);
  ok('the platform floor: the find field at 16 px or more, viewport-fit=cover and no zoom lock in the viewport meta', F.find >= 16 && /viewport-fit=cover/.test(F.meta) && !/maximum-scale|user-scalable/.test(F.meta), [F.find, F.meta]);
  // no header row: the name and the byline are written on the map, and the find field floats beside them
  { const T = await ev(`(() => { const R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => Math.round(v * 10) / 10); }, cs = (el, ps) => getComputedStyle(el, ps), at = (x, y) => document.elementFromPoint(x, y);
      const run = (el) => { const r = el.getBoundingClientRect(), x = (r.left + r.right) / 2; let a = -1, b = -1; for (let y = 0; y <= 120; y++) { if (at(x, y) === el) { if (a < 0) a = y; b = y; } else if (a >= 0) break; } return [a, b + 1]; };
      const bar = document.querySelector('.topbar'), br = bar.querySelector('.brand'), nm = bar.querySelector('.name'), by = bar.querySelector('.byline'), fb = document.getElementById('fbar'), b = cs(bar), f = cs(fb), q = R(by), x = document.getElementById('f-x');
      return { bg: b.backgroundColor, img: b.backgroundImage, border: [b.borderTopWidth, b.borderBottomWidth], shadow: b.boxShadow, blur: b.backdropFilter || 'none', brandBg: cs(br).backgroundColor + '|' + cs(nm).backgroundColor + '|' + cs(by).backgroundColor, halo: cs(br).textShadow !== 'none',
        name: R(nm), by: q, rel: by.rel, target: by.target, href: by.href, font: [parseFloat(cs(nm).fontSize), parseFloat(cs(by).fontSize)], fam: cs(nm).fontFamily + '|' + cs(by).fontFamily,
        /* each one's finger band, read where a finger would land: the rows of the screen at its middle that give that element */
        nameBand: run(nm), byBand: run(by), nameOwn: (() => { const n = R(nm); for (let x = n[0] + 1; x < n[2]; x += 6) for (let y = n[1] + 1; y < n[3]; y += 3) if (at(x, y) !== nm) return false; return true; })(),
        under: atlasDrawn().filter((L) => (L.kind === 'r' || L.kind === 't') && L.x - L.w / 2 < q[2] && L.x + L.w / 2 > q[0] && L.y - L.h / 2 < q[3] && L.y + L.h / 2 > q[1]).map((L) => L.text),
        fbar: R(fb), fbg: f.backgroundColor, fborder: f.borderTopWidth, fradius: parseFloat(f.borderTopLeftRadius), fshadow: f.boxShadow !== 'none', x: x.hidden || !x.getClientRects().length,
        gl: R(document.getElementById('gl')), attrib: cs(document.getElementById('attrib')).display, corner: at(3, 3) === nm ? 'name' : (at(3, 3) || {}).id || '', bandBg: cs(nm, '::after').backgroundColor }; })()`);
    const clear = (c) => c.split('|').every((v) => v === 'rgba(0, 0, 0, 0)' || v === 'transparent');
    ok('no header row on a phone: no bar, no background, border or shadow behind the name; “Discourse Atlas” top left straight on the map with a text halo, “by Peter Kun” under it in smaller type, linked to peterkun.com in a new tab; the name takes every tap on its own words, with a finger band up to the screen’s edge; the link’s 44 px band starts under the name and runs down, so the two never overlap, and no name or word of the map stands under it; the find field floats right of the name on the same row (its own surface, a hairline, round ends, a soft shadow; no X while nothing is open); the map runs to the top edge',
      clear(T.bg) && T.img === 'none' && T.border.every((w) => parseFloat(w) === 0) && T.shadow === 'none' && T.blur === 'none' && clear(T.brandBg) && T.halo
      && T.name[0] >= 8 && T.name[0] <= 20 && T.name[1] >= 4 && T.name[1] <= 16 && T.by[0] === T.name[0] && T.by[1] >= T.name[3] - 0.5 && T.font[1] < T.font[0] && T.font[1] >= 12 && !/Inter/.test(T.fam)
      && /^https:\/\/peterkun\.com\/?$/.test(T.href) && /\bauthor\b/.test(T.rel) && /\bnoopener\b/.test(T.rel) && T.target === '_blank' && T.nameOwn && T.nameBand[0] === 0 && T.nameBand[1] >= T.name[3] && T.nameBand[1] <= T.byBand[0] /* the name's band ends where the link's begins */
      && T.byBand[0] >= T.name[3] - 0.5 && T.byBand[1] - T.byBand[0] >= 44 && T.byBand[1] <= 84 && T.by[2] <= T.fbar[0] && T.under.length === 0 /* the link's band runs down over the map's corner: the map's names keep out of it */
      && T.fbar[0] >= T.name[2] + 8 && T.fbar[2] <= 390 - 8 && T.fbar[1] < T.by[3] && T.fbar[3] > T.name[1] && T.fbar[3] - T.fbar[1] >= 44 && !clear(T.fbg) && parseFloat(T.fborder) > 0 && parseFloat(T.fborder) <= 1 && T.fradius >= 12 && T.fshadow && T.x
      && T.gl[1] === 0 && (['gl', 'ov'].includes(T.corner) || (T.corner === 'name' && clear(T.bandBg))) /* the screen's corner is the map, or the name's own finger band: clear, nothing drawn */ && T.attrib === 'none', T); }
  await P.send('Emulation.setDeviceMetricsOverride', { width: 360, height: 640, deviceScaleFactor: 3, mobile: true }); await sleep(900);
  const G = await ev(FIRST);
  ok('first screen at 360 x 640: the name and the byline on the map, the About tab’s one line, its how-to and one work with its link', firstOk(G, 1) && G.sw <= 360, G);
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
const L = await ev(`(() => { const de = document.documentElement, p = document.getElementById('panel').getBoundingClientRect(), g = document.getElementById('gl').getBoundingClientRect(), z = document.getElementById('zoomctl').getBoundingClientRect(), f = document.getElementById('fbar').getBoundingClientRect();
  return { sw: de.scrollWidth, sh: de.scrollHeight, iw: innerWidth, ih: innerHeight, panel: [p.left, p.top, p.right, p.bottom], gl: [g.left, g.top, g.right, g.bottom], time: getComputedStyle(document.getElementById('time')).display, zoom: [z.left, z.right, z.bottom, z.top], zn: [...document.querySelectorAll('#zoomctl button')].filter((b) => b.offsetWidth).map((b) => b.id || b.dataset.z).join(','), fbar: [f.left, f.right], jig: getComputedStyle(document.getElementById('jig')).display, dpr: atlasState().dpr, cw: atlasState().cw }; })()`);
ok('layout at 390 x 844: no page scroll, the map fills the stage from the top edge, the panel a sheet at its half stop at the bottom, the time strip away until asked for, the three map buttons (Lens, Fit, time) under the top row and above the sheet, the jig closed',
  L.sw <= 390 && L.sh <= 844 && L.gl[0] === 0 && L.gl[1] === 0 && Math.abs(L.gl[2] - 390) < 1 && L.panel[0] === 0 && Math.abs(L.panel[2] - 390) < 1 && Math.abs(L.panel[3] - 844) < 1 && L.panel[3] - L.panel[1] >= 300 && L.panel[3] - L.panel[1] <= 440 && L.time === 'none' && L.zn === 'tool-lens,fit,time-open' && L.zoom[0] >= 0 && L.zoom[1] <= 390 && L.zoom[3] >= 54 && L.zoom[2] <= L.panel[1] && L.fbar[0] >= 0 && L.fbar[1] <= 390 && L.jig === 'none', L);
// the maker line: the byline under the name, linked, off the find field, the map buttons, the sheet and its handle;
// the corner line that stood beside the buttons is not drawn on a phone (the sheet's foot keeps the full line)
{ const A = await ev(`(() => { const by = document.querySelector('.topbar .byline'), R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, r = R(by);
    const hit = (q) => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1];
    return { text: by.innerText.replace(/\\s+/g, ' ').trim(), href: by.href, r, attrib: getComputedStyle(document.getElementById('attrib')).display, panel: R(document.getElementById('panel')), zoom: R(document.getElementById('zoomctl')),
      touches: ['fbar', 'zoomctl', 'panel', 'grab', 'panel-tab'].filter((id) => hit(R(document.getElementById(id)))), top: document.elementFromPoint((r[0] + r[2]) / 2, (r[1] + r[3]) / 2) === by }; })()`);
  ok('the maker line on a phone: “by Peter Kun” under the name, linked to peterkun.com, off the find field, the map buttons, the sheet and its handle; no maker line beside the map buttons',
    A.text === 'by Peter Kun' && /^https:\/\/peterkun\.com\/?$/.test(A.href) && A.r[0] >= 0 && A.r[2] <= A.zoom[0] && A.r[3] <= A.zoom[1] && A.r[3] <= A.panel[1] && !A.touches.length && A.top && A.attrib === 'none', A); }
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
    x: xr, xTop: !!x && (document.elementFromPoint((xr[0] + xr[2]) / 2, (xr[1] + xr[3]) / 2) === x || x.contains(document.elementFromPoint((xr[0] + xr[2]) / 2, (xr[1] + xr[3]) / 2))), xIcon: !!x && x.querySelectorAll('svg').length === 1 && getComputedStyle(x.querySelector('svg')).display !== 'none' && x.innerText.trim() === '', small: c ? [...c.querySelectorAll('a, button')].map((e) => R(e)).filter((q) => q[3] - q[1] < 43.95).length : -1,   /* rects are rounded to 0.1 px: 44 can read 43.99999 */ focus: s.focus, stop: s.sheet }; })()`;
const pk = await ev(PIN);
ok('a tap on a dot pins its work in a card docked over the sheet (8 px from each side, its lower edge over the sheet\u2019s top), with a title link at 15 px or more, a 44 px close button (the drawn X, no letter), every link 44 px tall, and Fit and Lens above it and under the top row',
  pk.picked === d.id && pk.card && pk.r[0] === 8 && pk.r[2] === 382 && pk.r[3] <= pk.panel[1] - 8 && pk.r[3] >= pk.panel[1] - 30 && /^https?:/.test(pk.href) && pk.font >= 15 && pk.x[2] - pk.x[0] >= 43.95 && pk.x[3] - pk.x[1] >= 43.95 && pk.xTop && pk.small === 0 && pk.zoom[3] <= pk.r[1] && pk.zoom[1] >= 54 + 4 /* and they stay under the top row */ && pk.xIcon, { dot: d, pk });
await shot('3-pinned');
// the card stays where it is while the map moves, and a tap on the open map closes it (and does nothing else)
{ await ev(`atlasDo.view(1); 1`); await sleep(500); const a = await ev(PIN);
  await tap(376, 70); const b = await ev(`(() => { const s = atlasState(); return { card: !!document.getElementById('card'), picked: s.picked, focus: s.focus }; })()`);
  ok('the docked card stays in place when the map moves, and a tap on the open map closes it', a.card && a.r[1] === pk.r[1] && a.r[3] === pk.r[3] && !b.card && b.picked < 0 && b.focus === a.focus, { moved: a.r, was: pk.r, after: b });
  await ev(`atlasDo.view(4); 1`); await sleep(500); }
// the lens by its button
const glTop = (await rect('#gl')).y;   // the map's own top: the lens reports its place inside the map
const lb = await rect('#tool-lens');
await tap(Math.round(lb.x + lb.w / 2), Math.round(lb.y + lb.h / 2));
let ls = await ev(`atlasDo.lens()`);
ok('the Lens button opens a held lens with its works listed', ls.on && ls.held && ls.stats && ls.stats.n > 0 && ls.hits.length > 0, ls.stats);
await tap(150, 300); ls = await ev(`atlasDo.lens()`);
ok('a tap moves the lens there', ls.on && Math.abs(ls.x - 150) < 2 && Math.abs(ls.y - (300 - glTop)) < 3, [ls.x, ls.y, glTop]);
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
    a0.stop === 1 && a1.stop === 2 && Math.abs(a1.h - (844 - 54 - 8)) < 1.5 /* full: 8 px under the floating top row, which ends at 54 */ && a2.stop === 0 && Math.abs(a2.h - 48) < 1.5 /* the peek: one 48 px row */ && a3.stop === 1 && a3.h >= 300 && a3.h <= 440 && a3.tab === 'focus' && a4.stop === 2 && a5.stop === 1 && [a1, a2, a3, a4, a5].every((q) => Math.abs(q.b - 844) < 1),
    [a0, a1, a2, a3, a4, a5].map((q) => q.stop + ':' + q.h));
  ok('a map nobody moved is fitted again in the open area when the sheet changes its stop', v0.k === 1 && v2.k === 1 && v2.cx === 0.5 && v2.s0 > v0.s0 + 20 /* 20, not 40: at half the strip is hidden now, so the map there is larger than it was */, [v0.s0.toFixed(1), v2.s0.toFixed(1)]);
  await tapOn('#grab'); const t1 = await sheet();   // half to peek
  await tapOn('#grab'); const t2 = await sheet();   // peek to half
  await headDrag('#grab', 90, 200); await tapOn('#grab'); const t3 = await sheet();   // full to half
  await tapOn('.tab[data-tab="about"]'); const t4 = await sheet();
  await tapOn('.tab[data-tab="focus"]'); const t5 = await sheet();
  ok('a tap on the handle toggles the sheet (half to peek, peek to half, full to half) and a tap on a tab still switches the tab',
    t1.stop === 0 && t2.stop === 1 && t3.stop === 1 && t4.tab === 'about' && t4.stop === 1 && t5.tab === 'focus', [t1, t2, t3, t4, t5].map((q) => q.stop + ':' + q.tab));
  const O = await ev(`(() => { const R = (id) => { const r = document.getElementById(id).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }; return { panel: R('panel'), time: R('time'), zoom: R('zoomctl'), attrib: getComputedStyle(document.getElementById('attrib')).display, x: getComputedStyle(document.getElementById('panel-close')).display, tab: getComputedStyle(document.getElementById('panel-tab')).display, z: [...document.querySelectorAll('#zoomctl button')].filter((b) => b.offsetWidth).length }; })()`);
  O.td = await ev(`getComputedStyle(document.getElementById('time')).display`);
  ok('at half the time strip is hidden; Lens, Fit and the time button stand over the sheet, clear of the handle’s 24 px finger band; no maker line beside them, no close x, no dock tab, no plus and minus on a phone',
    O.td === 'none' && O.zoom[3] <= O.panel[1] - 24 && O.attrib === 'none' && O.x === 'none' && O.tab === 'none' && O.z === 3, O); }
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
ok('a tap on a word opens its spot (the chip in the find field with the X beside it; the name and the byline stay where they are, the field beside them)', w && /^s\d+\|$/.test(f1) && await ev(`document.querySelector('.topbar .name').getClientRects().length === 1 && document.querySelector('.topbar .byline').getClientRects().length === 1 && document.getElementById('fbar').getBoundingClientRect().left >= document.querySelector('.topbar .name').getBoundingClientRect().right + 8 && !!document.querySelector('#f-chips .fchip') && !document.getElementById('f-x').hidden && document.getElementById('f-x').getClientRects().length === 1`), [w && w.text, f1]);
await settled();
const sh = await rect('#panel'), title = await ev(`(document.getElementById('fx-title') || {}).textContent || ''`);
ok('and the sheet rose to half by itself with the focus in it', (await st()).sheet === 1 && sh.h >= 300 && sh.h <= 440 && Math.abs(sh.b - 844) < 1 && title.length > 3, [sh.h, title]);
await shot('5-sheet');
// the sources list in the sheet: the Filters tab (a funnel and the word), a tap on a source filters to it, All clears it
{ const t = await rect('.tab[data-tab="sources"]');
  await tap(Math.round(t.x + t.w / 2), Math.round(t.y + t.h / 2)); await sleep(300);
  const rowAt = (re) => ev(`(() => { const r = [...document.querySelectorAll('#scroll .srcl-row')].find((x) => ${re}.test(x.querySelector('.lab').textContent)); if (!r) return null; r.scrollIntoView({ block: 'center' }); const b = r.getBoundingClientRect(); return { x: b.left + 30, y: b.top + b.height / 2, h: b.height, n: r.querySelector('.n').textContent }; })()`);
  const hn = await rowAt('/^HACKER NEWS$/'); await sleep(150);
  const hn2 = await rowAt('/^HACKER NEWS$/');
  if (hn2) await tap(Math.round(hn2.x), Math.round(hn2.y));
  const a = await ev(`({ src: atlasState().src.join(','), n: atlasState().n, tab: document.getElementById('tab-src-n').textContent, dot: getComputedStyle(document.getElementById('tab-src-n')).display !== 'none' && document.getElementById('tab-src-n').getBoundingClientRect().width >= 6, on: document.getElementById('tab-sources').dataset.on, label: document.getElementById('tab-sources').getAttribute('aria-label'), rows: document.querySelectorAll('#scroll .srcl-row').length, word: document.getElementById('tab-sources').textContent.replace(/\\s+/g, ' ').trim(), icon: document.getElementById('tab-sources').firstElementChild.tagName.toLowerCase(), sel: document.getElementById('tab-sources').getAttribute('aria-selected') })`);
  const all = await ev(`(() => { const b = document.querySelector('#scroll .srcp[data-preset="all"]'); b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  await tap(Math.round(all.x), Math.round(all.y));
  const z = await ev(`atlasState().src.length`), word0 = await ev(`document.getElementById('tab-sources').textContent.replace(/\\s+/g, ' ').trim()`), dot0 = await ev(`getComputedStyle(document.getElementById('tab-src-n')).display !== 'none'`);
  ok('the sheet’s Filters tab (a funnel icon, then the word “Filters”, then a plain dot while a sources filter is on, never a number): the same list, rows a finger tall; a tap on Hacker News filters to it, All clears it and the dot', hn && hn.h >= 30 && a.src === 'news' && a.tab === '' && a.dot && a.on === '1' && /filter is on/.test(a.label) && a.word === 'Filters' && a.icon === 'svg' && a.sel === 'true' && word0 === 'Filters' && !dot0 && a.rows > 15 && z === 0, { hn, a, z, word0, dot0 });
  await shot('5b-sources');
  const f = await rect('.tab[data-tab="focus"]'); await tap(Math.round(f.x + f.w / 2), Math.round(f.y + f.h / 2)); await sleep(200); }
await tapOn('#grab');
{ const q = await sheet(); ok('the handle lowers it to its peek: one row, the handle and the tabs side by side', q.stop === 0 && Math.abs(q.h - 48) < 1.5, q);
  const K = await ev(`(() => { const R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => Math.round(v * 10) / 10); }, top = (el) => { const r = el.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return !!t && (t === el || el.contains(t)); };
    const tabs = [...document.querySelectorAll('#panel .tab')].filter((t) => t.offsetWidth), g = document.getElementById('grab');
    return { panel: R(document.getElementById('panel')), grab: R(g), grabTop: top(g), tabs: tabs.map((t) => [t.dataset.tab, t.textContent.replace(/\\s+/g, ' ').trim(), ...R(t), top(t)]), vv: Math.round(visualViewport.height * 10) / 10, ih: innerHeight,
      mirror: getComputedStyle(document.documentElement).getPropertyValue('--peek').trim() + ' / ' + getComputedStyle(document.body).getPropertyValue('--peek').trim() }; })()`);
  const hit = (a, b) => a[0] < b[2] - 0.5 && a[2] > b[0] + 0.5 && a[1] < b[3] - 0.5 && a[3] > b[1] + 0.5;
  ok('the lowest stop of the sheet: one row 48 px tall, all of it inside the visible screen; the handle and the three tabs (Focus, About, Filters) side by side, each 44 px wide and 40 px tall or more, none cut, none under another',
    Math.abs((K.panel[3] - K.panel[1]) - 48) < 1.5 && K.panel[3] <= K.vv + 0.5 && Math.abs(K.panel[3] - 844) < 1 && K.grabTop && K.grab[2] - K.grab[0] >= 44 && K.grab[3] - K.grab[1] >= 40 && K.grab[1] >= K.panel[1] - 0.5 && K.grab[3] <= K.vv + 0.5 && K.grab[0] >= 0 && K.grab[2] <= 390
    && /^focus:Focus( [\d,]+)?\|about:About\|sources:Filters$/.test(K.tabs.map((t) => t[0] + ':' + t[1]).join('|')) && K.tabs.every((t) => t[4] - t[2] >= 44 && t[5] - t[3] >= 40 && t[2] >= 0 && t[4] <= 390 && t[3] >= K.panel[1] - 0.5 && t[5] <= K.vv + 0.5 && t[6] && !hit(t.slice(2, 6), K.grab))
    && K.tabs.every((t, i) => !i || t[2] >= K.tabs[i - 1][4] - 0.5), K); }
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
  // About: its parts are closed until asked for, so each is opened first and every word of the tab is read
  await tapOn('.tab[data-tab="about"]'); W.parts = await ev(`(() => { const d = [...document.querySelectorAll('#scroll details')]; d.forEach((x) => { x.open = true; }); return d.length; })()`); await sleep(200); W.about = await ev(scan);
  await tapOn('.tab[data-tab="sources"]'); W.sources = await ev(scan);
  await tapOn('.tab[data-tab="focus"]'); await ev(`atlasApi.setFocus('c11|'); 1`); await sleep(600); W.place = await ev(scan);
  await ev(`atlasApi.setFocus('|'); 1`); await sleep(400);
  W.keys = await ev(`document.getElementById('keys').textContent`);
  ok('no text, title or label on the phone layout says click, scroll, hover, wheel or a key (the start, About with every part open, Filters, a place); the map’s description names drag, pinch, tap, press and hold',
    !W.start.length && W.parts >= 4 && !W.about.length && !W.sources.length && !W.place.length && /drag/.test(W.keys) && /pinch/.test(W.keys) && /tap/.test(W.keys) && /press and hold/.test(W.keys), W); }
// two quick taps zoom the map one step
{ await ev(`atlasApi.setFocus('|'); atlasDo.view(1); 1`); await sleep(500);
  await touch('touchStart', [[376, 70]]); await sleep(40); await touch('touchEnd', []); await sleep(90); await touch('touchStart', [[376, 70]]); await sleep(40); await touch('touchEnd', []); await sleep(900);
  const q = await st(); ok('two quick taps on the open map zoom it in one step (times 2) and open nothing', Math.abs(q.view.k - 2) < 0.05 && q.focus === '|' && q.picked < 0, [q.view.k, q.focus]);
  await ev(`atlasDo.view(1); 1`); await sleep(400); }
// the Lens button lowers the sheet to its peek, then opens the lens in the middle of the map
{ const s0 = await sheet(); await tapOn('#tool-lens'); const s1 = await sheet(), l = await ev(`atlasDo.lens()`), g = await rect('#gl'), t = await rect('#panel');
  ok('from half, the Lens button lowers the sheet to its peek and opens the lens in the middle of the open map (under the top row, over the sheet)', s0.stop === 1 && s1.stop === 0 && l.on && Math.abs(l.x - 195) < 30 && g.y + l.y > 54 && g.y + l.y < t.y && Math.abs((g.y + l.y) - (54 + t.y) / 2) < 60, { from: s0.stop, to: s1.stop, lens: [l.x, l.y], sheetTop: t.y });
  await tapOn('#tool-lens'); }
// (a tab of its own from here on: in the first tab, after the long press, this Chrome stops handing touch events to the
// page's own listeners, though taps still click. Cause not found; a fresh tab behaves like a fresh visit.)
await P.close().catch(() => {}); P = await phoneTab();
await P.send('Page.navigate', { url: BASE + Date.now() + '#in=0' }); await ready();
// nothing open, nothing filtered: no X in the find field
{ const x = await ev(`(() => { const b = document.getElementById('f-x'); return { hidden: b.hidden, drawn: b.getClientRects().length, name: document.querySelector('.topbar .name').getClientRects().length, chips: document.querySelectorAll('#f-chips .fchip, #f-filt .fq').length }; })()`);
  ok('a fresh visit: the find field has no X (nothing to back out of), and the name stands beside it', x.hidden && !x.drawn && x.name === 1 && x.chips === 0, x); }
// the time strip waits behind its button on the map: hidden at half and at the peek until the button is tapped
const T = async () => ev(`(() => { ${RR} const b = document.getElementById('win-all'), s = document.getElementById('time'), o = document.getElementById('time-open'), w = document.getElementById('win-text'), lab = document.getElementById('win-lab'), x = document.getElementById('time-x'), p = document.getElementById('play'), row = s.querySelector('.ts-row'), shown = getComputedStyle(s).display !== 'none', after = getComputedStyle(o, '::after');
  return { text: w.textContent, strip: getComputedStyle(s).display, r: R(s), panel: R(document.getElementById('panel')), all: b.hidden || !shown ? null : R(b), allTop: shown && !b.hidden && top(b), allLook: getComputedStyle(b).borderTopWidth + ' ' + getComputedStyle(b).backgroundColor + ' ' + getComputedStyle(b).boxShadow,
    play: R(p), playTop: shown && top(p), playLabel: p.getAttribute('aria-label') || '', playWords: shown ? p.innerText.trim() : '', playIcon: p.querySelectorAll('svg').length, x: R(x), xTop: shown && top(x), xLabel: x.getAttribute('aria-label') || '', xIcon: x.querySelectorAll('svg').length,
    btn: R(o), btnTop: top(o), expanded: o.getAttribute('aria-expanded'), pressed: o.hasAttribute('aria-pressed'), held: getComputedStyle(o).backgroundColor, label: o.getAttribute('aria-label') || '', icon: o.querySelectorAll('svg').length, words: o.innerText.trim(), dot: o.dataset.on, dotDrawn: after.content !== 'none' && after.display !== 'none' && parseFloat(after.width) >= 6,
    lab: R(lab), row: R(row), clip: getComputedStyle(w).overflow + ' ' + getComputedStyle(w).textOverflow + ' ' + getComputedStyle(lab).overflow + ' ' + getComputedStyle(lab).textOverflow, sheet: atlasState().sheet, fx: document.getElementById('f-x').hidden ? '' : document.getElementById('f-x').getAttribute('aria-label') }; })()`);
const size = (q) => q ? [q[2] - q[0], q[3] - q[1]] : [0, 0], f44 = (q) => size(q)[0] >= 43.95 && size(q)[1] >= 43.95;
await tapOn('.tab[data-tab="focus"]');   // a visit opens on About now; the range line this part reads is the Focus tab's
{ const h0 = await T();   // at half
  await tapOn('#grab'); await settled(); const p0 = await T();   // at the peek
  await tapOn('#time-open'); await settled(); const t0 = await T();
  ok('the time strip is away at half and at the peek; its button on the map (an icon, 44 px, labelled “Time range”, not expanded) opens it: the button reads expanded (one state: no pressed state beside it) and looks held, the strip stands 24 px or more over the sheet and under the button',
    h0.strip === 'none' && h0.sheet === 1 && p0.strip === 'none' && p0.sheet === 0 && f44(p0.btn) && p0.btnTop && p0.icon === 1 && p0.words === '' && p0.label === 'Time range' && p0.expanded === 'false' && !p0.pressed && p0.dot === '0' && !p0.dotDrawn
    && t0.strip !== 'none' && t0.sheet === 0 && t0.expanded === 'true' && !t0.pressed && t0.held !== p0.held && t0.label === 'Close the time range' && t0.r[0] >= 0 && t0.r[2] <= 390 && t0.r[3] <= t0.panel[1] - 24 && t0.btn[3] <= t0.r[1] && t0.btnTop && t0.btn[1] >= 54,
    { half: [h0.strip, h0.sheet], peek: [p0.strip, p0.sheet, p0.btn, p0.label, p0.held], open: [t0.strip, t0.sheet, t0.expanded, t0.pressed, t0.held, t0.r, t0.panel, t0.btn] });
  const g = await rect('#tl'), y = Math.round(g.y + g.h / 2);
  await tap(Math.round(g.x + g.w * 0.5), y, 120); const t1 = await T();
  await drag(Math.round(g.x + g.w * 0.5), y, Math.round(g.x + g.w * 0.5) + 4, y, 2); const t2 = await T();
  await drag(Math.round(g.x + g.w * 0.5), y, Math.round(g.x + g.w * 0.5) + 2, y - 40, 6); const t2b = await T();
  await drag(Math.round(g.x + g.w * 0.45), y, Math.round(g.x + g.w * 0.8), y, 10); const t3 = await T();
  ok('the open time strip, 24 px or more over the sheet: a touch down and up on it, a 4 px wobble and an upward drag leave the range alone; a sideways drag sets a range and shows a 44 px “All time” button; Play is 44 px',
    t0.strip !== 'none' && t0.r[3] <= t0.panel[1] - 24 && !t0.all && t1.text === t0.text && t2.text === t0.text && t2b.text === t0.text && t3.text !== t0.text && t3.all && t3.all[2] - t3.all[0] >= 44 && t3.all[3] - t3.all[1] >= 44 && t3.allTop && t3.play[3] - t3.play[1] >= 44,
    { whole: t0.text, tap: t1.text, wobble: t2.text, up: t2b.text, dragged: t3.text, all: t3.all, strip: t0.r, panel: t0.panel });
  const inRow = (q, t) => q[0] >= t.r[0] - 0.5 && q[2] <= t.r[2] + 0.5 && q[1] >= t.r[1] - 0.5 && q[3] <= t.r[3] + 0.5;
  ok('the strip’s controls: the range in short words, whole (no ellipsis, nothing clipped, clear of the buttons); “All time” a quiet text button (no border, no fill, no shadow) only while a range is on; Play an icon button with a label and no words; an X that closes the strip; each 44 px and inside the strip',
    /^[A-Z][a-z]{2}( 20\d\d)? to [A-Z][a-z]{2} 20\d\d$|^[A-Z][a-z]{2} 20\d\d$/.test(t3.text) && t3.clip === 'visible clip visible clip' && inRow(t3.lab, t3) && t3.lab[2] <= t3.all[0] + 0.5 && t3.lab[3] - t3.lab[1] <= 40
    && !t0.all && /^0px rgba\(0, 0, 0, 0\) none$/.test(t3.allLook) && t3.all[2] <= t3.play[0] + 0.5 && t3.play[2] <= t3.x[0] + 0.5
    && f44(t3.play) && t3.playTop && t3.playIcon === 2 && t3.playWords === '' && /^Play/.test(t3.playLabel) && f44(t3.x) && t3.xTop && t3.xIcon === 1 && t3.xLabel === 'Close the time range' && inRow(t3.play, t3) && inRow(t3.x, t3) && inRow(t3.all, t3),
    { text: t3.text, clip: t3.clip, lab: t3.lab, all: t3.all, allLook: t3.allLook, play: [t3.play, t3.playLabel, t3.playWords, t3.playIcon], x: [t3.x, t3.xLabel], strip: t3.r });
  // the X closes the strip and keeps the range: the button carries a dot and says the range; it opens the strip again
  await tapOn('#time-x'); await settled(); const c1 = await T();
  await tapOn('#time-open'); await settled(); const c2 = await T();
  await tapOn('#time-open'); await settled(); const c3 = await T();
  ok('the strip’s X closes it and keeps the range: the button is no longer expanded or held, carries a dot and says the range, and the find field’s X offers “show all time”; the button opens the strip again and a second tap closes it',
    c1.strip === 'none' && c1.text === t3.text && c1.expanded === 'false' && c1.held === p0.held && c1.dot === '1' && c1.dotDrawn && c1.label === 'Time range, now ' + t3.text && c1.fx === 'Back out one step: show all time'
    && c2.strip !== 'none' && c2.expanded === 'true' && c2.held === t0.held && !c2.dotDrawn && c2.text === t3.text && c2.all && c3.strip === 'none' && c3.expanded === 'false' && c3.dot === '1' && c3.dotDrawn && c3.text === t3.text,
    { closed: [c1.strip, c1.text, c1.expanded, c1.dot, c1.dotDrawn, c1.label, c1.fx], again: [c2.strip, c2.expanded, c2.dotDrawn], shut: [c3.strip, c3.expanded, c3.dot] });
  // at half the strip is away: the sheet names the range first, with its own button
  await tapOn('#grab'); const s1 = await sheet();
  const H = await ev(`(() => { ${RR} const l = document.getElementById('range-line'), b = document.getElementById('range-all'); return { first: !!l && document.getElementById('scroll').firstElementChild === l, text: l ? l.firstElementChild.textContent : '', look: b ? getComputedStyle(b).borderTopWidth + ' ' + getComputedStyle(b).backgroundColor + ' ' + getComputedStyle(b).boxShadow + ' ' + getComputedStyle(b).textDecorationLine : '', b: R(b), bTop: !!b && top(b), strip: getComputedStyle(document.getElementById('time')).display }; })()`);
  if (H.b) await tapOn('#range-all'); const t4 = await T();
  ok('with a range on and the sheet at half, the sheet starts with the range in the same short words as the strip and a 44 px “All time” button, quiet like the strip’s (no border, no fill, no shadow, underlined); a tap on it brings the whole span back', s1.stop === 1 && H.strip === 'none' && H.first && H.text === t3.text && /^0px rgba\(0, 0, 0, 0\) none underline$/.test(H.look) && H.b && f44(H.b) /* 43.95: the rects are rounded to 0.1 px, and 537.3 - 493.3 reads 43.99999 */ && H.bTop && t4.text === t0.text && !(await ev(`!!document.getElementById('range-line')`)) && t4.dot === '0' && !t4.dotDrawn && t4.fx === '', { H, back: t4.text, dot: t4.dot, dotDrawn: t4.dotDrawn, fx: t4.fx, stop: s1.stop, whole: t0.text });
  // opened from half, the button lowers the sheet itself; the strip's own "All time" brings the whole span back and goes; a raised sheet closes the strip
  await tapOn('#time-open'); await settled(); const o1 = await T();
  { const g2 = await rect('#tl'), y2 = Math.round(g2.y + g2.h / 2); await drag(Math.round(g2.x + g2.w * 0.45), y2, Math.round(g2.x + g2.w * 0.8), y2, 10); }
  const o2 = await T(); if (o2.all) await tapOn('#win-all'); const o3 = await T();
  await tapOn('#grab'); const s2 = await sheet(), o4 = await T();
  ok('from half, the time button lowers the sheet to its peek and opens the strip; the strip’s “All time” brings the whole span back and goes away; raising the sheet closes the strip and the button is no longer expanded or held',
    o1.sheet === 0 && o1.strip !== 'none' && o1.expanded === 'true' && o2.text !== t0.text && !!o2.all && o3.text === t0.text && !o3.all && o3.strip !== 'none' && s2.stop === 1 && o4.strip === 'none' && o4.expanded === 'false' && o4.held === p0.held && o4.dot === '0',
    { opened: [o1.sheet, o1.strip], ranged: o2.text, back: [o3.text, o3.all], raised: [s2.stop, o4.strip, o4.expanded] }); }
// find: rows a finger tall, the list above the keyboard line, and a choice puts the keyboard down and the place in the sheet
{ await tapOn('#find'); await P.send('Input.insertText', { text: 'voice' }); await sleep(900);
  const L = await ev(`(() => { ${RR} const o = document.getElementById('opts') || document.querySelector('.opts'), rows = [...o.querySelectorAll('.opt')].map((e) => R(e)); return { focused: document.activeElement === document.getElementById('find'), open: !o.hidden, list: R(o), n: rows.length, minH: Math.min(...rows.map((q) => q[3] - q[1])), vv: Math.round(visualViewport.height), first: rows[0], label: (o.querySelector('.opt .lab') || {}).textContent || '' }; })()`);
  await tap(Math.round((L.first[0] + L.first[2]) / 2), Math.round((L.first[1] + L.first[3]) / 2)); await sleep(900); const a = await picks();
  const A = await ev(`({ blurred: document.activeElement !== document.getElementById('find'), shut: (document.getElementById('opts') || document.querySelector('.opts')).hidden, card: !!document.getElementById('card') && !document.getElementById('card').hidden })`);
  ok('find on a phone: with “voice” typed the rows are 44 px or taller and the list ends above the bottom of the visible screen; a tap on the first row puts the keyboard down (the field blurs) and shows that place, phrase or work',
    L.focused && L.open && L.n >= 2 && L.minH >= 44 && L.list[3] <= L.vv && A.blurred && A.shut && ((a.focus !== '|' && a.stop >= 1 && a.title.length > 2) || A.card), { rows: L.n, minH: L.minH, list: L.list, vv: L.vv, chose: L.label, after: a, A }); }
// the X in the find field backs out one step at a time, the latest thing first: what is typed together with its list
// (one tap, as an X in a phone's field does; the field's own Esc keeps its order), a pinned work, the place; then the
// filters, the later one first; then it is gone. The name stands beside the field through all of it but the typing.
{ await P.send('Page.navigate', { url: BASE + Date.now() + '#pl=c3a' }); await ready();
  const X = () => ev(`(() => { ${RR} const b = document.getElementById('f-x'), s = atlasState(), f = document.getElementById('find'), o = document.getElementById('opts');
    return { shown: !b.hidden && b.getClientRects().length === 1, label: b.hidden ? '' : b.getAttribute('aria-label'), r: b.hidden ? null : R(b), top: !b.hidden && top(b), icon: b.querySelectorAll('svg').length, words: b.innerText.trim(), val: f.value, typing: document.activeElement === f, list: !o.hidden, picked: s.picked >= 0, focus: s.focus, src: s.src.join(','), range: document.getElementById('win-text').textContent,
      chips: [...document.querySelectorAll('#f-chips .fchip, #f-filt .fq')].map((c) => c.textContent.trim().slice(0, 40)), name: document.querySelector('.topbar .name').getClientRects().length, fbar: R(document.getElementById('fbar')) }; })()`);
  const place = (await X()).focus, placeName = await ev(`atlasState().title`);
  // a time range first, then a sources filter (the later of the two), then a pinned work, then text in the field
  await ev(`atlasDo.window(-6); 1`); await sleep(300);
  await tapOn('.tab[data-tab="sources"]');
  const row = async () => ev(`(() => { const r = [...document.querySelectorAll('#scroll .srcl-row')].find((x) => /^HACKER NEWS$/.test(x.querySelector('.lab').textContent)); if (!r) return null; r.scrollIntoView({ block: 'center' }); const b = r.getBoundingClientRect(); return { x: b.left + 30, y: b.top + b.height / 2 }; })()`);
  await row(); await sleep(200); { const r = await row(); if (r) await tap(Math.round(r.x), Math.round(r.y)); }
  await tapOn('.tab[data-tab="focus"]'); await sleep(400);
  const wt = await ev(`(() => { const p = document.getElementById('panel').getBoundingClientRect(), z = document.getElementById('zoomctl').getBoundingClientRect(); const L = atlasDrawn().filter((q) => q.kind === 'wt' && q.y > 70 && q.y < p.top - 30 && !(q.x > z.left - 10 && q.y > z.top - 10 && q.y < z.bottom + 10))[0]; return L && { x: Math.round(L.x), y: Math.round(L.y), text: L.text }; })()`);
  if (wt) { await tap(wt.x, wt.y); await sleep(500); }
  await tapOn('#find'); await P.send('Input.insertText', { text: 'voice' }); await sleep(900);
  const steps = [await X()];
  for (let k = 0; k < 8 && steps[steps.length - 1].shown; k++) { const q = steps[steps.length - 1].r; await tap(Math.round((q[0] + q[2]) / 2), Math.round((q[1] + q[3]) / 2)); await sleep(500); steps.push(await X()); }
  const s = steps, lab = (k) => (s[k] || {}).label || '', B = 'Back out one step: ';
  ok('the X in the find field (an icon, 44 px, labelled with the step it takes) shows while anything is open or filtered: a place, a time range, a sources filter, a pinned work and typed text are all on', wt && s[0].shown && s[0].icon === 1 && s[0].words === '' && s.slice(0, -1).every((q) => f44(q.r) && q.top && q.r[2] <= 390 && q.r[0] >= q.fbar[0] && q.r[2] <= q.fbar[2] + 0.5)
    && s[0].val === 'voice' && s[0].typing && s[0].list && s[0].picked && s[0].focus === place && /^c\d+\|$/.test(place) && s[0].src === 'news' && s[0].range !== 'All time', { wt, first: s[0] });
  ok('one tap of the X backs out one step, the latest first: the typed text and its list together (the keyboard goes down), the pinned work, the place, then the filters, the later one first (sources, then the time range); then the X is gone; the name stands beside the field on every step but the typing',
    s.length === 6
    && lab(0) === B + 'clear what is typed and close the list' && s[1].val === '' && !s[1].typing && !s[1].list && s[1].picked && s[1].focus === place
    && lab(1) === B + 'unpin the work' && !s[2].picked && s[2].focus === place && s[2].src === 'news' && s[2].range === s[0].range
    && lab(2) === B + 'remove ' + placeName && s[3].focus === '|' && s[3].src === 'news' && s[3].range === s[0].range && s[3].chips.length === 2
    && lab(3) === B + 'show all sources' && s[4].src === '' && s[4].range === s[0].range && s[4].focus === '|' && s[4].chips.length === 1
    && lab(4) === B + 'show all time' && s[5].range === 'All time' && s[5].src === '' && s[5].focus === '|' && !s[5].picked
    && !s[5].shown && s[5].label === '' && s[5].chips.length === 0 && s[0].name === 0 && s.slice(1).every((q) => q.name === 1 && q.fbar[0] >= 140),
    s.map((q) => [q.label.replace(B, ''), q.val, q.typing, q.list, q.picked, q.focus, q.src, q.range, q.chips.join(' + ')]));
  // the other order of the two filters: the sources first, the time range later, so the range goes first
  await tapOn('.tab[data-tab="sources"]'); await row(); await sleep(200); { const r = await row(); if (r) await tap(Math.round(r.x), Math.round(r.y)); }
  await ev(`atlasDo.window(-6); 1`); await sleep(400);
  const u = [await X()];
  for (let k = 0; k < 4 && u[u.length - 1].shown; k++) { const q = u[u.length - 1].r; await tap(Math.round((q[0] + q[2]) / 2), Math.round((q[1] + q[3]) / 2)); await sleep(500); u.push(await X()); }
  ok('with the sources filtered first and the time range set later, the X lifts the range first, then the sources, and hides; the filters that are on are named in the field, the one the X lifts next standing last',
    u.length === 3 && u[0].src === 'news' && u[0].range !== 'All time' && u[0].chips.length === 2 && u[0].chips[1] === u[0].range && u[0].label === B + 'show all time' && u[1].range === 'All time' && u[1].src === 'news' && u[1].chips.length === 1 && u[1].label === B + 'show all sources' && u[2].src === '' && u[2].range === 'All time' && !u[2].shown && u[2].name === 1,
    u.map((q) => [q.label.replace(B, ''), q.src, q.range, q.chips.join(' + ')]));
  await tapOn('.tab[data-tab="focus"]'); }
// ---- the ways back, and the short screens ----
await P.close().catch(() => {}); P = await phoneTab();
const metrics = async (w, h) => { await P.send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 3, mobile: true }); await sleep(800); };
const fresh = async (hash) => { await P.send('Page.navigate', { url: BASE + Date.now() + (hash || '') }); await ready(); };
const where = () => ev(`(() => { const s = atlasState(), e = document.getElementById('entry'), n = document.querySelector('.topbar .name'); return { tab: s.tab, focus: s.focus, title: s.title, stop: s.sheet, entry: e ? e.dataset.entry : '', view: [s.view.k, s.view.cx, s.view.cy], picked: s.picked, tool: s.tool, lens: s.lens.on, name: n.getClientRects().length, page: location.pathname.split('/').pop(), tabSel: (document.querySelector('.tab[aria-selected="true"]') || {}).dataset ? document.querySelector('.tab[aria-selected="true"]').dataset.tab : '' }; })()`);
const fx = () => ev(`(() => { const b = document.getElementById('f-x'); return b.hidden ? '' : b.getAttribute('aria-label'); })()`);
// a place opened from the start: the browser's Back returns to the start on About, not to an empty Focus tab; Forward opens the place again
{ await fresh('');
  const a0 = await where();
  const door = await ev(`(() => { const l = document.querySelector('#entry .door .placelink'); if (!l) return null; const r = l.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, place: l.dataset.place, text: l.textContent.trim() }; })()`);
  if (door) await tap(Math.round(door.x), Math.round(door.y)); await sleep(1200); const a1 = await where();
  await ev(`history.back(); 1`); await sleep(1200); const a2 = await where();
  await ev(`history.forward(); 1`); await sleep(1200); const a3 = await where();
  await ev(`history.back(); 1`); await sleep(900);
  // and the X that removes that place, the last thing open, returns there too
  if (door) { const d2 = await ev(`(() => { const l = document.querySelector('#entry .door .placelink'); if (!l) return null; const r = l.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`); if (d2) await tap(Math.round(d2.x), Math.round(d2.y)); await sleep(1200); }
  const a4 = await where(); await tapOn('#f-x'); await sleep(600); const a5 = await where();
  ok('a place opened from the start’s own link: the browser’s Back returns to the start on the About tab (not to “The whole map” on Focus), Forward opens the place on Focus again; the X that removes the place returns to the start too',
    a0.tab === 'about' && a0.entry === 'start' && a0.focus === '|' && !!door && /^[cr]\d+\|$/.test(a1.focus) && a1.tab === 'focus' && a1.stop >= 1
    && a2.focus === '|' && a2.tab === 'about' && a2.tabSel === 'about' && a2.entry === 'start' && a3.focus === a1.focus && a3.tab === 'focus' && a3.tabSel === 'focus' && a3.entry === ''
    && a4.focus === a1.focus && a5.focus === '|' && a5.tab === 'about' && a5.entry === 'start',
    { door, start: [a0.tab, a0.entry], place: [a1.focus, a1.tab], back: [a2.focus, a2.tab, a2.entry], forward: [a3.focus, a3.tab, a3.entry], x: [a4.focus, a5.focus, a5.tab, a5.entry] });
  // each door's place link has a band of its own, 40 px or more, that no title link takes
  const D = await ev(`(() => { const out = []; for (const l of document.querySelectorAll('#entry .door .placelink')) { l.scrollIntoView({ block: 'center' }); const r = l.getClientRects()[0] /* a name that wraps: its first line */, x = r.left + r.width / 2; let n = 0, other = 0; for (let y = Math.round(r.top) - 30; y <= Math.round(r.bottom) + 30; y++) { const t = document.elementFromPoint(x, y); if (t === l || (t && l.contains(t))) n++; else if (t && t.closest('a.item-title') && y > r.top && y < r.bottom) other++; } const t = l.closest('.door').querySelector('a.item-title'), q = t.getBoundingClientRect(), tt = document.elementFromPoint(q.left + 8, q.top + q.height / 2); out.push({ band: n, other, title: !!tt && (tt === t || t.contains(tt)) }); } document.getElementById('scroll').scrollTop = 0; return out; })()`);
  ok('the start’s doors: each place link takes its own band of 40 px or more, and the title link over it keeps its own middle', D.length >= 2 && D.every((d) => d.band >= 40 && d.other === 0 && d.title), D);
  // the name is the way back to the start: a tap on it clears what is open and fits the map; the page stays (it is no link)
  const home = a0.view;
  await fresh('#pl=c3a'); const n0 = await where();
  { const g = await rect('.topbar .name'); await tap(Math.round(g.x + g.w / 2), Math.round(g.y + g.h / 2)); } await sleep(1300); const n1 = await where();
  { const g = await rect('.topbar .name'); await tap(Math.round(g.x + 6), Math.round(g.y + g.h - 2)); } await sleep(700); const n2 = await where();   // its lower edge, next to the byline: still the name
  const near = (a, b) => Math.abs(a[0] - b[0]) / b[0] < 0.02 && Math.abs(a[1] - b[1]) < 0.02 * Math.max(1, Math.abs(b[1])) + 2 && Math.abs(a[2] - b[2]) < 0.02 * Math.max(1, Math.abs(b[2])) + 2;
  ok('a tap on the name “Discourse Atlas” goes back to the start: the place is cleared, the About tab with the start at half, the map fitted as on a fresh visit; the page does not leave (the name never opens the byline’s link)',
    /^c\d+\|$/.test(n0.focus) && n0.name === 1 && n1.focus === '|' && n1.tab === 'about' && n1.entry === 'start' && n1.stop === 1 && near(n1.view, home) && n1.page === 'index.test.html' && n1.name === 1 && n2.page === 'index.test.html' && n2.focus === '|' && n2.tab === 'about',
    { before: [n0.focus, n0.tab], after: [n1.focus, n1.tab, n1.entry, n1.stop, n1.page], view: n1.view, home }); }
// the Lens: the X closes it; a phrase: the X removes it
{ await fresh('#in=0');
  await tapOn('#tool-lens'); await sleep(500); const l1 = await where(), lx = await fx();
  await tapOn('#f-x'); await sleep(500); const l2 = await where(), lx2 = await fx();
  await ev(`atlasDo.find('designers', 'p:designer')`); await sleep(900); const p1 = await where(), px = await fx();
  const chip = await ev(`[...document.querySelectorAll('#f-chips .fchip')].map((c) => c.textContent.trim().slice(0, 40))`);
  await tapOn('#f-x'); await sleep(600); const p2 = await where(), px2 = await fx();
  ok('the Lens on: the X says “close the Lens” and one tap puts the tool back to moving the map; a phrase open: the X says “remove” with the phrase, and one tap clears it and the X goes',
    l1.lens && l1.tool === 'lens' && lx === 'Back out one step: close the Lens' && !l2.lens && l2.tool === 'pan' && lx2 === ''
    && /^\|p\d+$|^\|.+/.test(p1.focus) && /^Back out one step: remove /.test(px) && chip.length === 1 && p2.focus === '|' && px2 === '' && p2.name === 1,
    { lens: [l1.tool, lx, l2.tool, lx2], phrase: [p1.focus, px, chip, p2.focus, px2] }); }
// Play turns into Pause and back; closing the strip stops the play
{ await fresh('#in=0'); await tapOn('.tab[data-tab="focus"]');
  const play = () => ev(`(() => { const p = document.getElementById('play'), d = (c) => getComputedStyle(p.querySelector(c)).display !== 'none'; return { label: p.getAttribute('aria-label'), pressed: p.getAttribute('aria-pressed'), icon: d('.ic-play') ? (d('.ic-pause') ? 'both' : 'play') : d('.ic-pause') ? 'pause' : 'none', strip: getComputedStyle(document.getElementById('time')).display, text: document.getElementById('win-text').textContent }; })()`);
  await tapOn('#time-open'); await settled(); const q0 = await play();
  await tapOn('#play'); await sleep(300); const q1 = await play();
  await sleep(1500); const q1b = await play();
  await tapOn('#play'); await sleep(300); const q2 = await play();
  await tapOn('#play'); await sleep(300); const q3 = await play();
  await tapOn('#time-x'); await settled(); const q4 = await play(); await sleep(1600); const q5 = await play();
  ok('Play on a phone: a tap turns the button into Pause (its label and its icon), the range moves; a second tap turns it back to Play; closing the strip while it plays stops it (the range stands still after)',
    q0.strip !== 'none' && q0.label === 'Play' && q0.icon === 'play' && q0.pressed === 'false' && q1.label === 'Pause' && q1.icon === 'pause' && q1.pressed === 'true' && q1b.text !== q0.text
    && q2.label === 'Play' && q2.icon === 'play' && q2.pressed === 'false' && q3.label === 'Pause' && q4.strip === 'none' && q4.label === 'Play' && q4.pressed === 'false' && q5.text === q4.text,
    { q0, q1, moved: q1b.text, q2, q3: q3.label, closed: [q4.strip, q4.label, q4.text], after: q5.text });
  await ev(`atlasDo.window(0, null); 1`); }
// the filters named in the field use the room there is before they are cut, and the name stays beside them
{ await fresh('#in=0'); const C = [];
  for (const w of [[2, 4], [8, 16], [1, 22]]) { await ev(`atlasDo.window(${w[0]}, ${w[1]}); 1`); await sleep(400);
    C.push(await ev(`(() => { ${RR} const c = document.querySelector('#f-filt .fq'), n = document.querySelector('.topbar .name'), f = document.getElementById('fbar'), x = document.getElementById('f-x'); return { text: c ? c.textContent.trim() : '', range: document.getElementById('win-text').textContent, whole: !!c && c.scrollWidth <= c.clientWidth + 0.5, chip: R(c), x: R(x), name: n.getClientRects().length, gap: f.getBoundingClientRect().left - n.getBoundingClientRect().right, fbar: R(f) }; })()`)); }
  await ev(`atlasDo.window(0, null); 1`); await sleep(300);
  ok('a time range named in the find field stands whole beside the name (a range in one year, across two years, and the longest one): not cut, left of the X, the name and the byline still there',
    C.length === 3 && C.every((c) => c.text === c.range && c.whole && c.name === 1 && c.gap >= 8 && c.chip[0] >= c.fbar[0] && c.chip[2] <= c.x[0] + 0.5) && /^[A-Z][a-z]{2} to [A-Z][a-z]{2} 20\d\d$/.test(C[0].text) && /^[A-Z][a-z]{2} 20\d\d to [A-Z][a-z]{2} 20\d\d$/.test(C[2].text), C);
  // the field tapped with nothing typed: a short list (the regions), ending above the sheet; the X closes it
  await tapOn('#find'); await sleep(700);
  const L0 = await ev(`(() => { ${RR} const o = document.getElementById('opts'); return { open: !o.hidden, n: o.querySelectorAll('.opt').length, heads: [...o.querySelectorAll('.opt-h')].map((h) => h.firstElementChild.textContent.slice(0, 60)), list: R(o), panel: R(document.getElementById('panel')), typing: document.activeElement === document.getElementById('find'), name: document.querySelector('.topbar .name').getClientRects().length }; })()`), e0 = await fx();
  await tapOn('#f-x'); await sleep(500);
  const L1 = await ev(`({ open: !document.getElementById('opts').hidden, typing: document.activeElement === document.getElementById('find'), name: document.querySelector('.topbar .name').getClientRects().length })`);
  ok('the find field tapped with nothing typed opens a short list (12 rows at most, the regions), ending above the sheet, not over the whole screen; one tap of the X closes it and puts the keyboard down, and the name is back',
    L0.open && L0.typing && L0.n >= 3 && L0.n <= 12 && L0.heads.length === 1 && /^Regions/.test(L0.heads[0]) && L0.list[3] <= L0.panel[1] + 6.5 && e0 === 'Back out one step: close the list' && !L1.open && !L1.typing && L1.name === 1, { L0, e0, L1 }); }
// a work pinned on a short screen: the buttons on the map stay under the top row, on the screen and over the card
{ const Z = [];
  for (const [w, h] of [[390, 664], [360, 640]]) { await metrics(w, h); await fresh('#pl=c3a');
    const wt = await ev(`(() => { const p = document.getElementById('panel').getBoundingClientRect(), z = document.getElementById('zoomctl').getBoundingClientRect(); const L = atlasDrawn().filter((q) => q.kind === 'wt' && q.y > 70 && q.y < p.top - 30 && !(q.x > z.left - 10 && q.y > z.top - 10 && q.y < z.bottom + 10))[0]; return L && { x: Math.round(L.x), y: Math.round(L.y), text: L.text }; })()`);
    if (wt) { await tap(wt.x, wt.y); await sleep(700); } await settled();
    const read = () => ev(`(() => { ${RR} const z = document.getElementById('zoomctl'), c = document.getElementById('card'), s = atlasState(); return { picked: s.picked >= 0, stop: s.sheet, zoom: R(z), fbar: R(document.getElementById('fbar')), card: c && !c.hidden && c.getClientRects().length ? R(c) : null, panel: R(document.getElementById('panel')), tops: [...z.querySelectorAll('button')].filter((b) => b.getClientRects().length).map((b) => top(b)), w: innerWidth, h: innerHeight }; })()`);
    const z1 = await read(); await tapOn('#grab'); await settled(); const z2 = await read();
    Z.push({ size: [w, h], wt: !!wt, pinned: z1, raised: z2 }); }
  await metrics(390, 844);
  const good = (q) => q.picked && q.zoom[1] >= q.fbar[3] + 4 && q.zoom[3] <= q.h && q.zoom[0] >= 0 && q.zoom[2] <= q.w && q.tops.length >= 3 && q.tops.every(Boolean) && q.zoom[3] <= (q.card ? q.card[1] : q.panel[1]);
  ok('a work pinned at 390 x 664 and at 360 x 640: the Lens, Fit and time buttons stay under the top row, on the screen, over the card and reachable; the card is shown; with the sheet raised again the buttons still stand under the top row',
    Z.length === 2 && Z.every((q) => q.wt && good(q.pinned) && !!q.pinned.card && q.pinned.card[3] <= q.pinned.panel[1] + 0.5 && good(q.raised)), Z); }
const res = { passed: out.filter((o) => o.pass).length, steps: out, errors: errs };
fs.writeFileSync(path.join(here, 'phone.json'), JSON.stringify(res, null, 1));
console.log(`phone: ${res.passed} of ${out.length} pass; page errors: ${errs.length}`);
await P.close().catch(() => {}); B.close(); process.exit(res.passed === out.length && !errs.length ? 0 : 1);
