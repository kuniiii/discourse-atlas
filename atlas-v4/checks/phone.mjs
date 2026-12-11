// The phone check in a Chrome over CDP: v4 at 390 x 844, dpr 3, touch, with real touch input through
// Chrome's pipeline (CDP Input.dispatchTouchEvent). The first screen (the name alone straight on the map, no byline, no
// bar, there at all times; the About tab's one line and two works with links, also while the data is still loading, and at 360 x 640),
// layout, a one-finger pan and a pinch above the half sheet, a tap that pins a dot's card, the lens from its button (a
// tap moves it, a tap on a title pins), the sheet's three stops (dragged by its head, the handle's tap, a tab's tap), a
// new focus leaving it where it is and marking the Focus tab, its Filters tab, a long press, a shared place link, the
// time strip behind its button, the row of chips under the top row (what is applied; one tap removes one), the X in the
// find field for what is typed, the name as the way back to the start, the browser's Back to the start, a pinned
// work on short screens, a tap that favours the works a place holds, the lens's labels around its circle at 390 and
// 360 wide (each on its dot's side, no crossing leaders, none behind the card or over 180 px, the nearest works named, a
// one-line card), the first lens at the whole map clear of the region names, a tap that never favours a faded work, the
// pinned work's own dot, a tap's follow-up click dropped on its new card, the time icon, and the wide layout on short
// and narrow screens with much applied (nothing of the map's chrome on anything else).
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
// the first screen: the name alone top left, straight on the map (no maker line there: it is in the sheet's foot and in About); the About tab's start in the sheet, with its
// one line (the works count), its how-to and its works with their links. Each fully inside the viewport and the top
// element at its own middle. The name is a button of its own (the way back to the start), so it is the top element at
// its middle like the rest: nothing is drawn over the words.
const FIRST = `(() => {
  const vis = (el) => { if (!el) return null; const r = el.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2), cs = getComputedStyle(el);
    return { y: [Math.round(r.top), Math.round(r.bottom)], x: [Math.round(r.left), Math.round(r.right)], on: r.width > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && cs.visibility === 'visible' && +cs.opacity === 1 && !!t && (t === el || el.contains(t)), text: el.textContent.trim().slice(0, 60), href: el.href || '' }; };
  const sel = document.querySelector('.tab[aria-selected="true"]');
  return { loading: document.body.classList.contains('loading'), name: vis(document.querySelector('.topbar .name')), by: document.querySelectorAll('.topbar .byline').length, maker: [...document.querySelectorAll('body *')].filter((el) => !el.closest('#panel') && !el.children.length && /Peter Kun/.test(el.textContent) && (() => { const r = el.getBoundingClientRect(), cs = getComputedStyle(el); return r.width > 0 && r.bottom > 0 && r.top < 140 && cs.visibility === 'visible' && cs.display !== 'none'; })()).map((el) => el.textContent.trim()), tab: sel ? sel.dataset.tab : '', echoes: document.querySelectorAll('.echo, #entry[data-entry="e"]').length,
    line: vis(document.querySelector('#entry .entry-line')), how: vis(document.querySelector('#entry .start-how')),
    places: [...document.querySelectorAll('#entry .door .placelink')].slice(0, 3).map((a) => vis(a)), rise: vis(document.querySelector('#entry .door .rise-line')),
    links: [...document.querySelectorAll('#entry .door a.item-title')].slice(0, 3).map((a) => vis(a)), sheet: Math.round(document.getElementById('panel').getBoundingClientRect().height), find: parseFloat(getComputedStyle(document.getElementById('find')).fontSize),
    meta: document.querySelector('meta[name=viewport]').content, sw: document.documentElement.scrollWidth }; })()`;
const firstOk = (F, n) => F.name && F.name.on && F.name.text === 'Discourse Atlas' && F.name.x[0] <= 20 && F.name.y[0] <= 16 && F.by === 0 && F.maker.length === 0
  && F.tab === 'about' && F.echoes === 0 && F.line && F.line.on && /^[\d,]+ works by HCI researchers and AI builders, on one map\.$/.test(F.line.text) && F.how && F.how.on
  && F.places.length === 3 && F.places[0].on && /^#pl=c/.test(new URL(F.places[0].href).hash) && F.rise && F.rise.on && F.links[0] && F.links[0].on && F.links[0].y[0] > F.places[0].y[1] && F.links.filter((l) => l.on && /^https?:/.test(l.href)).length >= n;
// while the data is still on its way (its request blocked here): the same list, as plain HTML
await P.send('Network.enable'); await P.send('Network.setBlockedURLs', { urls: ['*atlas.v1*'] });
await P.send('Page.navigate', { url: BASE + Date.now() }); await sleep(3000);
{ const F = await ev(FIRST); ok('while the data loads (its request blocked): the name alone on the map (no byline), the About tab’s one line, its how-to, the first rising place with its line and its work’s link are on the first screen; no echoes', F.loading && firstOk(F, 1), F); }
await P.send('Network.setBlockedURLs', { urls: [] }); errs.length = 0;   // the blocked request's own failure is this check's doing
// a fresh visit, nothing tapped
await P.send('Page.navigate', { url: BASE + Date.now() }); await ready();
{ const F = await ev(FIRST);
  ok('first screen on a fresh visit at 390 x 844: the name alone on the map (no byline, no “Peter Kun” over the map), the sheet at half on its About tab with the one line, the how-to, the first rising place (its link and its line) and its work’s link; no echoes', !F.loading && firstOk(F, 1) && F.sheet >= 300 && F.sheet <= 440 && F.sw <= 390, F);
  ok('the platform floor: the find field at 16 px or more, viewport-fit=cover and no zoom lock in the viewport meta', F.find >= 16 && /viewport-fit=cover/.test(F.meta) && !/maximum-scale|user-scalable/.test(F.meta), [F.find, F.meta]);
  // no header row: the name is written on the map alone, and the find field floats beside it
  { const T = await ev(`(() => { const R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => Math.round(v * 10) / 10); }, cs = (el, ps) => getComputedStyle(el, ps), at = (x, y) => document.elementFromPoint(x, y);
      const run = (el) => { const r = el.getBoundingClientRect(), x = (r.left + r.right) / 2; let a = -1, b = -1; for (let y = 0; y <= 120; y++) { if (at(x, y) === el) { if (a < 0) a = y; b = y; } else if (a >= 0) break; } return [a, b + 1]; };
      const bar = document.querySelector('.topbar'), br = bar.querySelector('.brand'), nm = bar.querySelector('.name'), fb = document.getElementById('fbar'), b = cs(bar), f = cs(fb), q = R(nm), x = document.getElementById('f-x');
      return { bg: b.backgroundColor, img: b.backgroundImage, border: [b.borderTopWidth, b.borderBottomWidth], shadow: b.boxShadow, blur: b.backdropFilter || 'none', brandBg: cs(br).backgroundColor + '|' + cs(nm).backgroundColor, halo: cs(br).textShadow !== 'none',
        name: R(nm), brandKids: [...br.children].map((e) => e.className), font: parseFloat(cs(nm).fontSize), fam: cs(nm).fontFamily,
        /* each one's finger band, read where a finger would land: the rows of the screen at its middle that give that element */
        nameBand: run(nm), nameOwn: (() => { const n = R(nm); for (let x = n[0] + 1; x < n[2]; x += 6) for (let y = n[1] + 1; y < n[3]; y += 3) if (at(x, y) !== nm) return false; return true; })(),
        under: atlasDrawn().filter((L) => (L.kind === 'r' || L.kind === 't') && L.x - L.w / 2 < q[2] && L.x + L.w / 2 > q[0] && L.y - L.h / 2 < q[3] && L.y + L.h / 2 > q[1]).map((L) => L.text),
        fbar: R(fb), fbg: f.backgroundColor, fborder: f.borderTopWidth, fradius: parseFloat(f.borderTopLeftRadius), fshadow: f.boxShadow !== 'none', x: x.hidden || !x.getClientRects().length,
        gl: R(document.getElementById('gl')), attrib: cs(document.getElementById('attrib')).display, corner: at(3, 3) === nm ? 'name' : (at(3, 3) || {}).id || '', bandBg: cs(nm, '::after').backgroundColor }; })()`);
    const clear = (c) => c.split('|').every((v) => v === 'rgba(0, 0, 0, 0)' || v === 'transparent');
    ok('no header row on a phone: no bar, no background, border or shadow behind the name; “Discourse Atlas” alone top left straight on the map with a text halo (no byline under it); the name takes every tap on its own words, with a finger band from the screen’s edge to just under its words, and no name or word of the map stands under it; the find field floats right of the name on the same row (its own surface, a hairline, round ends, a soft shadow; no X while nothing is open); the map runs to the top edge',
      clear(T.bg) && T.img === 'none' && T.border.every((w) => parseFloat(w) === 0) && T.shadow === 'none' && T.blur === 'none' && clear(T.brandBg) && T.halo
      && T.name[0] >= 8 && T.name[0] <= 20 && T.name[1] >= 4 && T.name[1] <= 16 && T.brandKids.join(',') === 'name' && T.font >= 16 && !/Inter/.test(T.fam)
      && T.nameOwn && T.nameBand[0] === 0 && T.nameBand[1] >= T.name[3] && T.nameBand[1] <= T.name[3] + 6 /* the name's band: from the screen's edge to just under its words */ && T.under.length === 0
      && T.fbar[0] >= T.name[2] + 8 && T.fbar[2] <= 390 - 8 && T.fbar[1] < T.name[3] && T.fbar[3] > T.name[1] && T.fbar[3] - T.fbar[1] >= 44 && !clear(T.fbg) && parseFloat(T.fborder) > 0 && parseFloat(T.fborder) <= 1 && T.fradius >= 12 && T.fshadow && T.x
      && T.gl[1] === 0 && (['gl', 'ov'].includes(T.corner) || (T.corner === 'name' && clear(T.bandBg))) /* the screen's corner is the map, or the name's own finger band: clear, nothing drawn */ && T.attrib === 'none', T); }
  await P.send('Emulation.setDeviceMetricsOverride', { width: 360, height: 640, deviceScaleFactor: 3, mobile: true }); await sleep(900);
  const G = await ev(FIRST);
  ok('first screen at 360 x 640: the name alone on the map (no byline), the About tab’s one line, its how-to, the first rising place and its work’s link', firstOk(G, 1) && G.sw <= 360, G);
  await P.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 3, mobile: true }); await sleep(600); }
// the start's picks apart from one another (a pick's label reads with its own title, not with the pick above), and the
// Filters list in three depths with each kind clear of the kind above, as a finger sees them at 390 x 844
/* the intro's corner as drawn: its own box and whatever of it runs past it (the line of keys), and the map's names and
   words that stand on it */
const CORNER = `(() => { const it = document.getElementById('intro'); if (!it.getClientRects().length || getComputedStyle(it).display === 'none') return { shown: false };
  const q = [1e9, 1e9, -1e9, -1e9];   // page px, as atlasDrawn gives the labels
  for (const e of [it, ...it.querySelectorAll('*')]) { const r = e.getBoundingClientRect(); if (r.width && r.height) { q[0] = Math.min(q[0], r.left); q[1] = Math.min(q[1], r.top); q[2] = Math.max(q[2], r.right); q[3] = Math.max(q[3], r.bottom); } }
  return { shown: true, box: q.map(Math.round), on: atlasDrawn().filter((L) => (L.kind === 'r' || L.kind === 't') && L.x - L.w / 2 < q[2] && L.x + L.w / 2 > q[0] && L.y - L.h / 2 < q[3] && L.y + L.h / 2 > q[1]).map((L) => L.text) }; })()`;
{ const S1 = await ev(`atlasDo.sepAudit()`), C1 = await ev(CORNER);
  await ev(`document.getElementById('tab-sources').click(); 1`); await sleep(700); const S2 = await ev(`atlasDo.sepAudit()`), C2 = await ev(CORNER);
  ok('the intro’s corner on a phone, the About tab and the Filters tab open: no region name or word of the map on the intro, its line of keys included',
    C1.shown && C2.shown && !C1.on.length && !C2.on.length, { about: C1, filters: C2 });
  await ev(`document.getElementById('tab-about').click(); 1`); await sleep(500);
  ok('the start’s picks on a phone: the picks stand apart (each gap between two picks over 8 px more than any gap inside a pick), so each label sits with its own title',
    !!S1.doors && S1.doors.ok && S1.doors.between.length >= 1, S1.doors);
  ok('the Filters list on a phone in three depths from the data: kinds as heads, their sources one step in, AI Engineer’s events a step further (each step 12 px or more), every checkbox of a depth in one column, children under their parent, the counts in one column, each row 44 px tall or more, each kind well clear of the kind above it',
    !!S2.list && S2.list.ok && S2.list.sepOk && S2.list.levels[2] > 0 && S2.list.minRowH >= 44, S2.list); }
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
// the maker line on a phone: not over the map (no byline under the name, no corner line beside the buttons); it is in
// the sheet's foot (checked with the foot below) and in About's part on code, data and contact
{ const A = await ev(`(() => { const m = document.getElementById('about-maker'), a = m && m.querySelector('a');
    return { by: document.querySelectorAll('.byline').length, attrib: getComputedStyle(document.getElementById('attrib')).display,
      onMap: [...document.querySelectorAll('body *')].filter((el) => !el.closest('#panel') && !el.children.length && /Peter Kun/.test(el.textContent) && el.getClientRects().length && getComputedStyle(el).visibility === 'visible').map((el) => el.textContent.trim()),
      about: m ? m.textContent.replace(/\\s+/g, ' ').trim() : '', href: a ? a.href : '' }; })()`);
  ok('the maker line on a phone: no byline and no “Peter Kun” anywhere over the map, no maker line beside the map buttons; About says “Made by Peter Kun and his agent buddies.” with the name linked to peterkun.com',
    A.by === 0 && A.onMap.length === 0 && A.attrib === 'none' && A.about === 'Made by Peter Kun and his agent buddies.' && /^https:\/\/peterkun\.com\/?$/.test(A.href), A); }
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
// a new focus leaves the sheet where it is. From its peek, a tap on a place, a region name or a word opens it on the map, marks the
// Focus tab (its count in ink, a rule drawn under it once; no dot) and puts a chip under the top row; the tab's own tap is what brings the sheet up
const picks = async () => { await settled(); return ev(`(() => { const s = atlasState(), p = document.getElementById('panel').getBoundingClientRect(); const n = [...document.querySelectorAll('#scroll a.item-title')].filter((el) => { const r = el.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return r.width > 0 && r.top >= 0 && r.bottom <= innerHeight && !!t && (t === el || el.contains(t)); }).length;
  return { focus: s.focus, stop: s.sheet, h: Math.round(p.height), title: (document.getElementById('fx-title') || {}).textContent || '', picks: n, list: !!document.getElementById('fx-picks') }; })()`); };
const toPeek = async () => { await ev(`document.getElementById('card-close') && document.getElementById('card-close').click(); atlasApi.setFocus('|'); 1`); await sleep(250); if ((await st()).sheet !== 0) await tapOn('#grab'); };
// what is applied, as the page shows it: the row of chips under the top row (each chip's kind, words, label and box),
// the find field's own X, the Focus tab's mark, the sheet, and the map's buttons and labels around the row
const chips = () => ev(`(() => { const R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => Math.round(v * 10) / 10); }, top = (el) => { const r = el.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return !!t && (t === el || el.contains(t)); };
  const row = document.getElementById('chips'), on = !row.hidden && getComputedStyle(row).visibility === 'visible' && row.getClientRects().length === 1, t = document.getElementById('tab-focus'), x = document.getElementById('f-x'), xOff = x.hidden && !x.getClientRects().length, s = atlasState(), f = document.getElementById('find'),
    nm = document.querySelector('.topbar .name'), by = document.querySelector('.byline'), num = t.querySelector('.num'), mk = getComputedStyle(num, '::after'), dot = getComputedStyle(num, '::before'), c = document.getElementById('card'), q = on ? R(row) : null, z = document.getElementById('zoomctl');
  const ink = (() => { const e = document.createElement('i'); e.style.color = 'var(--ink)'; document.body.append(e); const v = getComputedStyle(e).color; e.remove(); return v; })();
  return { row: q, kids: row.children.length,
    chips: on ? [...row.children].map((e) => { const n = e.querySelector('.an'), r = R(e), cx = (r[0] + r[2]) / 2, cy = (r[1] + r[3]) / 2, own = (y) => { const h = document.elementFromPoint(cx, y); return !!h && (h === e || e.contains(h)); };
      /* the finger band, as a finger finds it: walked px by px up and down from the chip's middle while the chip still takes the tap */
      let up = 0, dn = 0; while (up < 30 && own(cy - up - 1)) up++; while (dn < 30 && own(cy + dn + 1)) dn++;
      /* a tap anywhere on a chip is that chip's: its four corners (3 px in) and its top edge (1 px in, every 4 px), where the
         finger band of the maker's link under the name could reach over it. The points that give another element are counted */
      const b = e.getBoundingClientRect(), mine = (x, y) => { const h = document.elementFromPoint(x, y); return !!h && (h === e || e.contains(h)); }, pts = [[b.left + 3, b.top + 3], [b.right - 3, b.top + 3], [b.left + 3, b.bottom - 3], [b.right - 3, b.bottom - 3]];
      for (let x = b.left + 3; x <= b.right - 3; x += 4) pts.push([x, b.top + 1]);
      const cs = getComputedStyle(n), lh = parseFloat(cs.lineHeight) || 17;
      return { kind: e.dataset.chip, text: e.textContent.trim(), label: e.getAttribute('aria-label'), tag: e.tagName, r, whole: n.scrollWidth <= n.clientWidth + 0.5 && n.scrollHeight <= n.clientHeight + 0.5, lines: Math.round(n.clientHeight / lh), top: top(e), icon: e.querySelectorAll('svg').length, hit: up + dn + 1, edge: pts.filter((q) => !mine(q[0], q[1])).length }; }) : [],
    /* what the map drew under the row: anything at all whose box meets a chip, and any name or title (all but the small words, which the map
       may draw beside a chip) whose box reaches into the row's band from edge to edge */
    under: on ? atlasDrawn().filter((L) => { const m = (b) => L.y - L.h / 2 < b[3] - 0.5 && L.y + L.h / 2 > b[1] + 0.5 && L.x - L.w / 2 < b[2] - 0.5 && L.x + L.w / 2 > b[0] + 0.5; return [...row.children].some((e) => m(R(e))) || (L.kind !== 't' && L.kind !== 'm' && m(q)); }).map((L) => [L.kind, L.text, Math.round(L.x), Math.round(L.y)]) : [],
    inField: document.querySelectorAll('#fbar .fchip, #fbar .fq, #fbar .achip, #fbar .lchip, #f-chips, #f-lenses').length, fx: xOff ? '' : x.getAttribute('aria-label') || '?', fbarLabel: document.getElementById('fbar').getAttribute('aria-label'), fxr: xOff ? null : R(x), fxTop: !xOff && top(x), fxIcon: x.querySelectorAll('svg').length, fxWords: x.innerText.trim(),
/* the Focus tab's mark: its count in ink and a medium weight, one rule under it (2 px or less, as wide as the count), and no dot */
    mark: t.classList.contains('is-new'), markDot: dot.content !== 'none' && dot.content !== 'normal', markInk: getComputedStyle(num).color === ink && getComputedStyle(num).fontWeight === '500', markRule: mk.content !== 'none' && mk.content !== 'normal' && parseFloat(mk.height) > 0 && parseFloat(mk.height) <= 2 && Math.abs(parseFloat(mk.width) - num.getBoundingClientRect().width) < 1, markAnim: [mk.animationName, mk.animationDuration, mk.animationIterationCount].join(' '), tabText: t.textContent.replace(/\\s+/g, ' ').trim(),
    name: nm.getClientRects().length, by: by ? by.getClientRects().length : 0, nameR: R(nm),
    /* the name still takes a tap at its own words */
    wordsHit: (() => { const at = (el) => { const g = document.createRange(); g.selectNodeContents(el); const b = g.getBoundingClientRect(), t = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2); return !!t && (t === el || el.contains(t)); }; return at(nm); })(), fbar: R(document.getElementById('fbar')), zoom: R(z), zoomOn: getComputedStyle(z).visibility === 'visible', panel: R(document.getElementById('panel')), card: c && !c.hidden && c.getClientRects().length ? R(c) : null,
    sheet: s.sheet, mapTag: s.tag, focus: s.focus, title: s.title, src: s.src.join(','), range: document.getElementById('win-text').textContent, picked: s.picked >= 0, val: f.value, typing: document.activeElement === f, list: !document.getElementById('opts').hidden, w: innerWidth, sw: document.documentElement.scrollWidth }; })()`);
const kinds = (q) => q.chips.map((c) => c.kind).join(',');
// the Focus tab's mark, whole: the class, the count in ink at a medium weight, the rule under it, and no dot
const marked = (q) => q.mark && q.markInk && q.markRule && !q.markDot;
// the row's lines of chips, top to bottom
const lines = (q) => { const m = new Map(); for (const c of q.chips) { const k = Math.round(c.r[1]); m.set(k, [...(m.get(k) || []), c]); } return [...m.values()]; };
// the row as it has to stand at a screen W wide: under the top row (under the field and the name; no byline anywhere), each line centred within 2 px, every chip one labelled button at least 40 px tall (44 px with its finger band) and
// 44 px wide, on top at its middle, at its four corners and all along its top edge (nothing of the top row reaches into it), at least
// 8 px from each edge, its name on one line or two; nothing the map drew under a chip, no name or title in the row's band, the map's buttons under it
// (while they show: they give way to a pinned card that leaves them no room), a pinned card under it too
const rowOk = (q, W) => !!q.row && q.chips.length > 0 && q.row[1] >= q.fbar[3] && q.row[1] >= q.nameR[3] + 8 && q.by === 0 && q.wordsHit && q.sw <= W && q.inField === 0
  && lines(q).every((l) => Math.abs((l[0].r[0] + l[l.length - 1].r[2]) / 2 - W / 2) <= 2)
  && q.chips.every((c) => c.tag === 'BUTTON' && c.r[3] - c.r[1] >= 39.95 && c.hit >= 44 && c.r[2] - c.r[0] >= 43.95 && c.r[0] >= 7.95 && c.r[2] <= W - 7.95 && c.top && c.edge === 0 && c.lines >= 1 && c.lines <= 2 && c.icon === 1 && c.label === 'Remove ' + c.text)
  && (!q.zoomOn || q.zoom[1] >= q.row[3]) && (!q.card || q.card[1] >= q.row[3]) && q.under.length === 0;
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
    const a = await picks(); if (/^c\d+\|$/.test(a.focus)) { got = { at: [x, y], clear: d, before, ...a, c: await chips() }; break; }
  }
  const up = got ? (await tapOn('.tab[data-tab="focus"]'), { ...(await picks()), mark: (await chips()).mark }) : null;
  ok('one tap on a place on the map, the sheet at its lowest stop: the sheet stays there (one row, 48 px), the Focus tab carries the count and its mark, and the place stands as a chip under the top row; a tap on the Focus tab then brings the sheet to half with a pick link on screen, and the mark goes',
    got && got.before === 0 && got.stop === 0 && Math.abs(got.h - 48) < 1.5 && marked(got.c) && /^Focus [\d,]+$/.test(got.c.tabText) && kinds(got.c) === 'where' && got.c.chips[0].text === got.c.title && rowOk(got.c, 390)
    && up.stop === 1 && up.h >= 300 && up.list && up.picks >= 1 && !up.mark, { tries, got, up });
  await toPeek(); await ev(`atlasDo.view(1, 0.5, 0.5); 1`); await sleep(500);
  const r = await ev(`(() => { const L = atlasDrawn().filter((q) => q.kind === 'r' && q.x > 60 && q.x < 320 && q.y > 120 && q.y < 640)[0]; return L && { x: L.x, y: L.y, text: L.text }; })()`);
  if (r) { await tap(Math.round(r.x), Math.round(r.y)); await sleep(700); }
  const b = await picks(), bc = await chips();
  // the mark's rule is drawn in once, left to right (no bounce, no loop); where motion is reduced it stands still
  await P.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] }); await sleep(150); const still = await chips();
  await P.send('Emulation.setEmulatedMedia', { features: [] }); await sleep(150);
  ok('one tap on a region name, the sheet at its lowest stop: the sheet stays there and the region stands as a chip; the Focus tab is marked by its count in ink at a medium weight and a rule drawn under it once in 0.3 s (no loop, no dot), and nothing moves where motion is reduced',
    r && /^r\d+\|$/.test(b.focus) && b.stop === 0 && Math.abs(b.h - 48) < 1.5 && marked(bc) && /^Focus [\d,]+$/.test(bc.tabText) && bc.markAnim === 'tab-new 0.3s 1' && marked(still) && /^none /.test(still.markAnim) && kinds(bc) === 'where' && bc.chips[0].text === r.text && rowOk(bc, 390),
    { r, b, mark: [bc.mark, bc.markInk, bc.markRule, bc.markDot, bc.markAnim, still.markAnim, bc.tabText], chips: bc.chips }); }
// the region names ride with the land: a pan of 200 px each way at zoom 1 and 1.3, the sheet at its lowest stop; every
// name drawn before and after moved by exactly the map's move (±0.5 px), none slid along the edge or jumped to dodge
{ await toPeek(); const P = await ev(`atlasDo.regPan()`);
  ok('on a phone the region names ride with the land: panned 200 px each way at zoom 1 and 1.3, every name drawn before and after moved by exactly the map’s move (±0.5 px)', !P.bad.length && P.compared >= 8 && P.cases.every((c) => !/map 0,0 /.test(c)), P); }
// a region name on a touch screen: no box, so a finger box of 44 x 44 px or more round the letters (the name is drawn no
// bigger); a tap in it just off the letters opens the region. At the whole map no name stands under the top row, the
// buttons, a chip or the sheet
{ await toPeek(); await ev(`atlasDo.view(1, 0.5, 0.5); 1`); await sleep(600);
  const g = await ev(`(() => { const R = (el) => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }, D = atlasDrawn().filter((q) => q.kind === 'r');
    const ob = [document.querySelector('.topbar .name'), document.getElementById('fbar'), document.getElementById('zoomctl'), document.getElementById('panel'), ...document.querySelectorAll('#chips > *')].filter((el) => el && el.getClientRects().length).map(R);
    const under = D.filter((q) => ob.some((o) => q.x - q.w / 2 < o[2] && o[0] < q.x + q.w / 2 && q.y - q.h / 2 < o[3] && o[1] < q.y + q.h / 2)).map((q) => q.text);
    const L = D.find((q) => q.th >= q.h + 8) || D[0];
    return { all: D.map((q) => [q.text.slice(0, 12), Math.round(q.tw), Math.round(q.th), Math.round(q.h)]), under, L: L && { x: L.x, y: L.y, h: L.h, th: L.th, text: L.text } }; })()`);
  let f = '';
  if (g.L) { const y = g.L.th >= g.L.h + 8 ? g.L.y + (g.L.h + g.L.th) / 4 : g.L.y; await tap(Math.round(g.L.x), Math.round(y)); await sleep(700); f = await ev(`atlasState().focus`); }
  ok('a region name on a touch screen: a finger box of 44 x 44 px or more round its letters, and a tap in it just off the letters opens the region; at the whole map no name under the name, the find field, the buttons, a chip or the sheet',
    g.all.length > 0 && g.all.every((q) => q[1] >= 44 && q[2] >= 44) && /^r\d+\|$/.test(f) && !g.under.length, { g, f });
}
// a word tap opens its spot, again from the peek
await toPeek(); await ev(`atlasDo.view(1, 0.5, 0.5); 1`); await sleep(500);
const w = await ev(`(() => { const r = document.getElementById('gl').getBoundingClientRect(); const L = atlasDrawn().filter((q) => q.kind === 't' && q.x > 40 && q.x < 350 && q.y > 120 && q.y < 600)[0]; return L && { x: L.x, y: L.y, text: L.text }; })()`);
if (w) { await tap(Math.round(w.x), Math.round(w.y)); await sleep(500); }
const f1 = await ev(`atlasState().focus`), wc = await chips();
ok('a tap on a word opens its spot: its chip stands in the row under the top row, not in the find field (the field holds no chip and shows no X); the name stays where it is, the field beside it, and no byline shows',
  w && /^s\d+\|$/.test(f1) && wc.name === 1 && wc.by === 0 && wc.fbar[0] >= wc.nameR[2] + 8 && kinds(wc) === 'where' && rowOk(wc, 390) && wc.inField === 0 && wc.fx === '', [w && w.text, f1, wc.chips]);
await settled();
{ const low = await sheet(); await tapOn('.tab[data-tab="focus"]'); await settled();
  const sh = await rect('#panel'), title = await ev(`(document.getElementById('fx-title') || {}).textContent || ''`);
  ok('and the sheet stayed at its lowest stop with the Focus tab marked; the tab’s own tap then brings it to half with the focus in it', low.stop === 0 && Math.abs(low.h - 48) < 1.5 && marked(wc) && (await st()).sheet === 1 && sh.h >= 300 && sh.h <= 440 && Math.abs(sh.b - 844) < 1 && title.length > 3, [low, wc.mark, sh.h, title]); }
await shot('5-sheet');
// the sources list in the sheet: the Filters tab (a funnel and the word), a tap on a source filters to it, All clears it
{ const t = await rect('.tab[data-tab="sources"]');
  await tap(Math.round(t.x + t.w / 2), Math.round(t.y + t.h / 2)); await sleep(300);
  const rowAt = (re) => ev(`(() => { const r = [...document.querySelectorAll('#scroll .srcl-row')].find((x) => ${re}.test(x.querySelector('.lab').textContent)); if (!r) return null; r.scrollIntoView({ block: 'center' }); const b = r.getBoundingClientRect(); return { x: b.left + 30, y: b.top + b.height / 2, h: b.height, n: r.querySelector('.n').textContent }; })()`);
  const hn = await rowAt('/^Hacker News$/'); await sleep(150);
  const hn2 = await rowAt('/^Hacker News$/');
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
  await tapOn('#tool-lens'); const s2 = await sheet(), l2 = await ev(`atlasDo.lens()`);
  ok('closing the Lens by its own button leaves the sheet at its lowest stop: nothing raises it again by itself', !l2.on && s2.stop === 0 && Math.abs(s2.h - 48) < 1.5, { lens: l2.on, sheet: s2 }); }
// (a tab of its own from here on: in the first tab, after the long press, this Chrome stops handing touch events to the
// page's own listeners, though taps still click. Cause not found; a fresh tab behaves like a fresh visit.)
await P.close().catch(() => {}); P = await phoneTab();
await P.send('Page.navigate', { url: BASE + Date.now() + '#in=0' }); await ready();
// nothing open, nothing filtered: no X in the find field and no row of chips
{ const x = await chips();
  ok('a fresh visit: the find field has no X (nothing typed, no list open), no chip stands under the top row (nothing is applied), and the name stands beside the field', x.fx === '' && x.name === 1 && x.row === null && x.kids === 0 && x.inField === 0, { fx: x.fx, name: x.name, row: x.row, kids: x.kids, inField: x.inField }); }
// the time strip waits behind its button on the map: hidden at half and at the peek until the button is tapped
const T = async () => ev(`(() => { ${RR} const b = document.getElementById('win-all'), s = document.getElementById('time'), o = document.getElementById('time-open'), w = document.getElementById('win-text'), lab = document.getElementById('win-lab'), x = document.getElementById('time-x'), p = document.getElementById('play'), row = s.querySelector('.ts-row'), shown = getComputedStyle(s).display !== 'none', after = getComputedStyle(o, '::after');
  return { text: w.textContent, strip: getComputedStyle(s).display, r: R(s), panel: R(document.getElementById('panel')), all: b.hidden || !shown ? null : R(b), allTop: shown && !b.hidden && top(b), allLook: getComputedStyle(b).borderTopWidth + ' ' + getComputedStyle(b).backgroundColor + ' ' + getComputedStyle(b).boxShadow,
    play: R(p), playTop: shown && top(p), playLabel: p.getAttribute('aria-label') || '', playWords: shown ? p.innerText.trim() : '', playIcon: p.querySelectorAll('svg').length, x: R(x), xTop: shown && top(x), xLabel: x.getAttribute('aria-label') || '', xIcon: x.querySelectorAll('svg').length,
    btn: R(o), btnTop: top(o), expanded: o.getAttribute('aria-expanded'), pressed: o.hasAttribute('aria-pressed'), held: getComputedStyle(o).backgroundColor, label: o.getAttribute('aria-label') || '', icon: o.querySelectorAll('svg').length, words: o.innerText.trim(), dot: o.dataset.on, dotDrawn: after.content !== 'none' && after.display !== 'none' && parseFloat(after.width) >= 6,
    lab: R(lab), row: R(row), clip: getComputedStyle(w).overflow + ' ' + getComputedStyle(w).textOverflow + ' ' + getComputedStyle(lab).overflow + ' ' + getComputedStyle(lab).textOverflow, sheet: atlasState().sheet, fx: document.getElementById('f-x').hidden ? '' : document.getElementById('f-x').getAttribute('aria-label'), chip: (() => { const r = document.getElementById('chips'), c = r.querySelector('[data-chip="time"]'); return c && !r.hidden && c.getClientRects().length ? c.textContent.trim() : ''; })() }; })()`);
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
  ok('the strip’s X closes it and keeps the range: the button is no longer expanded or held, carries a dot and says the range, the range stands as a chip under the top row (the find field shows no X for it), and the sheet stays at its lowest stop; the button opens the strip again and a second tap closes it',
    c1.strip === 'none' && c1.text === t3.text && c1.expanded === 'false' && c1.held === p0.held && c1.dot === '1' && c1.dotDrawn && c1.label === 'Time range, now ' + t3.text && c1.fx === '' && c1.chip === t3.text && c1.sheet === 0 && c3.sheet === 0
    && c2.strip !== 'none' && c2.expanded === 'true' && c2.held === t0.held && !c2.dotDrawn && c2.text === t3.text && c2.all && c3.strip === 'none' && c3.expanded === 'false' && c3.dot === '1' && c3.dotDrawn && c3.text === t3.text,
    { closed: [c1.strip, c1.text, c1.expanded, c1.dot, c1.dotDrawn, c1.label, c1.fx, c1.chip, c1.sheet], again: [c2.strip, c2.expanded, c2.dotDrawn], shut: [c3.strip, c3.expanded, c3.dot] });
  // at half the strip is away: the sheet names the range first, with its own button
  await tapOn('#grab'); const s1 = await sheet();
  const H = await ev(`(() => { ${RR} const l = document.getElementById('range-line'), b = document.getElementById('range-all'); return { first: !!l && document.getElementById('scroll').firstElementChild === l, text: l ? l.firstElementChild.textContent : '', look: b ? getComputedStyle(b).borderTopWidth + ' ' + getComputedStyle(b).backgroundColor + ' ' + getComputedStyle(b).boxShadow + ' ' + getComputedStyle(b).textDecorationLine : '', b: R(b), bTop: !!b && top(b), strip: getComputedStyle(document.getElementById('time')).display }; })()`);
  if (H.b) await tapOn('#range-all'); const t4 = await T();
  ok('with a range on and the sheet at half, the sheet starts with the range in the same short words as the strip and a 44 px “All time” button, quiet like the strip’s (no border, no fill, no shadow, underlined); a tap on it brings the whole span back and the range’s chip goes', s1.stop === 1 && H.strip === 'none' && H.first && H.text === t3.text && /^0px rgba\(0, 0, 0, 0\) none underline$/.test(H.look) && H.b && f44(H.b) /* 43.95: the rects are rounded to 0.1 px, and 537.3 - 493.3 reads 43.99999 */ && H.bTop && t4.text === t0.text && !(await ev(`!!document.getElementById('range-line')`)) && t4.dot === '0' && !t4.dotDrawn && t4.fx === '' && t4.chip === '', { H, back: t4.text, dot: t4.dot, dotDrawn: t4.dotDrawn, fx: t4.fx, stop: s1.stop, whole: t0.text });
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
// what is applied stands as chips in one centred row under the top row: the place, the phrase, the time range and the
// sources filter. One tap on a chip removes that one thing and nothing else. The X in the find field is only for what
// is typed and its list; a pinned work keeps its card and the card's own X. The name stands beside the field through
// all of it but the typing.
{ await P.send('Page.navigate', { url: BASE + Date.now() + '#pl=c3a' }); await ready();
  const c0 = await chips(), place = c0.focus, placeName = c0.title;
  // a time range, then a sources filter, then a pinned work, then text in the field
  await ev(`atlasDo.window(-6); 1`); await sleep(300);
  await tapOn('.tab[data-tab="sources"]');
  const row = async () => ev(`(() => { const r = [...document.querySelectorAll('#scroll .srcl-row')].find((x) => /^Hacker News$/.test(x.querySelector('.lab').textContent)); if (!r) return null; r.scrollIntoView({ block: 'center' }); const b = r.getBoundingClientRect(); return { x: b.left + 30, y: b.top + b.height / 2 }; })()`);
  await row(); await sleep(200); { const r = await row(); if (r) await tap(Math.round(r.x), Math.round(r.y)); }
  await tapOn('.tab[data-tab="focus"]'); await sleep(400); await settled();
  const half = await chips();   // the place, the range and the sources filter on, the sheet at half
  const wt = await ev(`(() => { const p = document.getElementById('panel').getBoundingClientRect(), z = document.getElementById('zoomctl').getBoundingClientRect(); const L = atlasDrawn().filter((q) => q.kind === 'wt' && q.y > 70 && q.y < p.top - 30 && !(q.x > z.left - 10 && q.y > z.top - 10 && q.y < z.bottom + 10))[0]; return L && { x: Math.round(L.x), y: Math.round(L.y), text: L.text }; })()`);
  if (wt) { await tap(wt.x, wt.y); await sleep(500); } await settled();
  const pinned = await chips();
  await tapOn('#find'); await P.send('Input.insertText', { text: 'voice' }); await sleep(900);
  const typed = await chips();
  if (typed.fxr) { await tap(Math.round((typed.fxr[0] + typed.fxr[2]) / 2), Math.round((typed.fxr[1] + typed.fxr[3]) / 2)); await sleep(500); }
  const cleared = await chips();
  ok('the X in the find field (an icon, 44 px, labelled with what its tap does: “Clear what is typed and close the list”; the field’s row is named “Find a place or phrase”) is only for what is typed and its list: with a place, a time range, a sources filter and a pinned work all on it is away; it shows while “voice” is typed, when the field takes the whole row and the chips are away; one tap clears the text, closes the list, puts the keyboard down and hides the X, and touches nothing that is applied',
    wt && pinned.fx === '' && pinned.picked && pinned.name === 1 && typed.fx === 'Clear what is typed and close the list' && typed.fbarLabel === 'Find a place or phrase' && pinned.fbarLabel === 'Find a place or phrase' && typed.fxIcon === 1 && typed.fxWords === '' && f44(typed.fxr) && typed.fxTop && typed.fxr[2] <= 390 && typed.fxr[0] >= typed.fbar[0] && typed.fxr[2] <= typed.fbar[2] + 0.5
    && typed.val === 'voice' && typed.typing && typed.list && typed.row === null && typed.name === 0 && typed.picked && typed.focus === place && /^c\d+\|$/.test(place) && typed.src === 'news' && typed.range !== 'All time'
    && cleared.val === '' && !cleared.typing && !cleared.list && cleared.fx === '' && cleared.name === 1 && cleared.picked && cleared.focus === place && cleared.src === 'news' && cleared.range === typed.range && kinds(cleared) === 'where,time,src',
    { wt, pinned: [pinned.fx, pinned.picked], typed: [typed.fx, typed.fxr, typed.val, typed.typing, typed.list, typed.row, typed.name], cleared: [cleared.fx, cleared.val, cleared.typing, cleared.list, cleared.picked, cleared.focus, cleared.src, cleared.range, kinds(cleared)] });
  ok('what is applied stands as chips in one row under the top row, on the map: each chip one button (the name, then a drawn x), 40 px tall or more with a 44 px finger band, 44 px wide or more, whole (nothing cut), labelled “Remove” with its name; each line of the row centred (its middle within 2 px of the screen’s), no chip nearer than 8 px to an edge, no sideways scroll; no map label under the row, and Lens, Fit and the time button under it; nothing of it in the find field. With the sheet at half, and with a work pinned from there: the sheet stays at half, the card stands whole between the row and the sheet, and the map’s buttons, which have no room over the card, give way to it',
    kinds(half) === 'where,time,src' && half.sheet === 1 && rowOk(half, 390) && half.chips.every((c) => c.whole) && half.chips[0].text === placeName && half.chips[1].text === half.range && /^[A-Z][a-z]{2}( 20\d\d)? to [A-Z][a-z]{2} 20\d\d$/.test(half.range) && half.chips[2].text === 'Hacker News only'
    && half.zoomOn && kinds(pinned) === 'where,time,src' && pinned.sheet === 1 && !!pinned.card && pinned.card[1] >= pinned.row[3] + 4 && pinned.card[3] <= pinned.panel[1] + 0.5 && !pinned.zoomOn && rowOk(pinned, 390) && rowOk(cleared, 390),
    { half: [half.row, half.chips, half.zoom, half.under], pinned: [pinned.sheet, pinned.row, pinned.chips.map((c) => c.r), pinned.zoomOn, pinned.card, pinned.panel, pinned.under] });
  // the place's name stands in its chip, so the map's tag for the open place carries the count alone
  ok('with its chip in the row, the open place’s tag on the map carries only the count (“445 works”; with a time range and a sources filter on, “61 of 172”), not the name a second time',
    !!c0.mapTag && c0.mapTag[0] === '' && /^[\d,]+ works?$/.test(c0.mapTag[1]) && !!half.mapTag && half.mapTag[0] === '' && /^[\d,]+ of [\d,]+$/.test(half.mapTag[1]) && c0.chips[0].text === placeName, { place: placeName, tag: c0.mapTag, filtered: half.mapTag });
  // with a card pinned the map's buttons give way where they have no room, and stand where they have it (a shorter
  // row of chips leaves room): either way they never sit on the card or the chips
  const apart = (a, b) => a[2] <= b[0] || b[2] <= a[0] || a[3] <= b[1] || b[3] <= a[1];
  await tapOn('#chips [data-chip="time"]'); const r1 = await chips();
  await tapOn('#chips [data-chip="src"]'); const r2 = await chips();
  await tapOn('#card-close'); await settled(); const r3 = await chips();
  await tapOn('#chips [data-chip="where"]'); const r4 = await chips();
  ok('one tap on a chip removes that one thing and nothing else: the range’s chip brings all time back (the place, the sources filter and the pinned work stay), the sources chip shows all sources again (the place and the pinned work stay), the pinned work goes by its card’s own X (there is no chip for it; the place stays), and the place’s chip clears the place and the row goes; the map’s buttons are back when the card closes; the sheet does not move through any of it (it stays at half), the find field shows no X, and the name stands beside the field',
    r1.range === 'All time' && r1.src === 'news' && r1.focus === place && r1.picked && kinds(r1) === 'where,src' && rowOk(r1, 390)
    && r2.src === '' && r2.range === 'All time' && r2.focus === place && r2.picked && kinds(r2) === 'where' && rowOk(r2, 390)
    && !r3.picked && r3.focus === place && kinds(r3) === 'where' && r4.focus === '|' && r4.src === '' && r4.range === 'All time' && r4.row === null && r4.kids === 0
    && [r1, r2].every((q) => !q.zoomOn || (!!q.card && apart(q.zoom, q.card) && (!q.row || apart(q.zoom, q.row)))) && r3.zoomOn && r4.zoomOn && cleared.sheet === 1 && [r1, r2, r3, r4].every((q) => q.sheet === cleared.sheet && q.name === 1 && q.by === 0 && q.fbar[0] >= 140 && q.fx === '' && q.inField === 0),
    [cleared, r1, r2, r3, r4].map((q) => [kinds(q), q.focus, q.src, q.range, q.picked, q.sheet, q.name, q.zoomOn]));
  // the other order of the two filters (the sources first, the range later), then a phrase beside a place
  await tapOn('.tab[data-tab="sources"]'); await row(); await sleep(200); { const r = await row(); if (r) await tap(Math.round(r.x), Math.round(r.y)); }
  await ev(`atlasDo.window(-6); 1`); await sleep(400); const u0 = await chips();
  await tapOn('#chips [data-chip="src"]'); const u1 = await chips();
  await tapOn('#chips [data-chip="time"]'); const u2 = await chips();
  await ev(`atlasDo.find('designers', 'p:designer')`); await sleep(700); const ph = (await chips()).focus, both = place.replace('|', '') + ph;
  await ev(`atlasApi.setFocus(${JSON.stringify(both)}); 1`); await sleep(900); const v0 = await chips();
  await tapOn('#chips [data-chip="what"]'); await sleep(300); const v1 = await chips();
  await ev(`atlasApi.setFocus(${JSON.stringify(both)}); 1`); await sleep(900);
  await tapOn('#chips [data-chip="where"]'); await sleep(300); const v2 = await chips();
  await tapOn('#chips [data-chip="what"]'); await sleep(300); const v3 = await chips();
  ok('the row keeps one order whatever was set last (the place, the phrase, the time range, the sources filter): with the sources filtered first and the range set later the range still stands before the sources, and each goes alone, the other staying; with a place and a phrase both on, each chip removes only its own: the phrase alone (the place stays), then the place alone (the phrase stays)',
    kinds(u0) === 'time,src' && u0.src === 'news' && u0.range !== 'All time' && rowOk(u0, 390) && kinds(u1) === 'time' && u1.src === '' && u1.range === u0.range && u2.row === null && u2.range === 'All time' && u2.src === ''
    && /^\|p\d+$/.test(ph) && v0.focus === both && kinds(v0) === 'where,what' && rowOk(v0, 390) && v0.chips[0].text === placeName && /^“.+”$/.test(v0.chips[1].text)
    && v1.focus === place && kinds(v1) === 'where' && v2.focus === ph && kinds(v2) === 'what' && v3.focus === '|' && v3.row === null && [u0, u1, u2, v0, v1, v2, v3].every((q) => q.sheet === u0.sheet && q.name === 1 && q.fx === ''),
    [u0, u1, u2, v0, v1, v2, v3].map((q) => [kinds(q), q.focus, q.src, q.range, q.sheet]));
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
  // and the chip that removes that place, the last thing open, returns there too
  if (door) { const d2 = await ev(`(() => { const l = document.querySelector('#entry .door .placelink'); if (!l) return null; const r = l.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`); if (d2) await tap(Math.round(d2.x), Math.round(d2.y)); await sleep(1200); }
  const a4 = await where(); await tapOn('#chips [data-chip="where"]'); await sleep(600); const a5 = await where();
  ok('a place opened from the start’s own link: the browser’s Back returns to the start on the About tab (not to “The whole map” on Focus), Forward opens the place on Focus again; the place’s chip, tapped, returns to the start too; the sheet stays where it was through all of it',
    a0.tab === 'about' && a0.entry === 'start' && a0.focus === '|' && !!door && /^[cr]\d+\|$/.test(a1.focus) && a1.tab === 'focus' && a1.stop >= 1
    && a2.focus === '|' && a2.tab === 'about' && a2.tabSel === 'about' && a2.entry === 'start' && a3.focus === a1.focus && a3.tab === 'focus' && a3.tabSel === 'focus' && a3.entry === ''
    && a4.focus === a1.focus && a5.focus === '|' && a5.tab === 'about' && a5.entry === 'start' && a2.stop === a1.stop && a3.stop === a1.stop && a4.stop === a1.stop && a5.stop === a1.stop,
    { door, start: [a0.tab, a0.entry], place: [a1.focus, a1.tab], back: [a2.focus, a2.tab, a2.entry], forward: [a3.focus, a3.tab, a3.entry], x: [a4.focus, a5.focus, a5.tab, a5.entry] });
  // each door's place link has a band of its own, 40 px or more, that no title link takes
  const D = await ev(`(() => { const out = []; for (const l of document.querySelectorAll('#entry .door .placelink')) { l.scrollIntoView({ block: 'center' }); const r = l.getClientRects()[0] /* a name that wraps: its first line */, x = r.left + r.width / 2; let n = 0, other = 0; for (let y = Math.round(r.top) - 30; y <= Math.round(r.bottom) + 30; y++) { const t = document.elementFromPoint(x, y); if (t === l || (t && l.contains(t))) n++; else if (t && t.closest('a.item-title') && y > r.top && y < r.bottom) other++; } const t = l.closest('.door').querySelector('a.item-title'), q = t.getBoundingClientRect(), tt = document.elementFromPoint(q.left + 8, q.top + q.height / 2); out.push({ band: n, other, title: !!tt && (tt === t || t.contains(tt)) }); } document.getElementById('scroll').scrollTop = 0; return out; })()`);
  ok('the start’s doors: each place link takes its own band of 40 px or more, and the title link over it keeps its own middle', D.length >= 2 && D.every((d) => d.band >= 40 && d.other === 0 && d.title), D);
  // the name is the way back to the start: a tap on it clears what is open and fits the map; the page stays (it is no link)
  const home = a0.view;
  await fresh('#pl=c3a'); const n0 = await where();
  { const g = await rect('.topbar .name'); await tap(Math.round(g.x + g.w / 2), Math.round(g.y + g.h / 2)); } await sleep(1300); const n1 = await where();
  { const g = await rect('.topbar .name'); await tap(Math.round(g.x + 6), Math.round(g.y + g.h - 2)); } await sleep(700); const n2 = await where();   // its lower edge: still the name
  const near = (a, b) => Math.abs(a[0] - b[0]) / b[0] < 0.02 && Math.abs(a[1] - b[1]) < 0.02 * Math.max(1, Math.abs(b[1])) + 2 && Math.abs(a[2] - b[2]) < 0.02 * Math.max(1, Math.abs(b[2])) + 2;
  ok('a tap on the name “Discourse Atlas” goes back to the start: the place is cleared, the About tab with the start at half, the map fitted as on a fresh visit; the page does not leave (the name is no link out)',
    /^c\d+\|$/.test(n0.focus) && n0.name === 1 && n1.focus === '|' && n1.tab === 'about' && n1.entry === 'start' && n1.stop === 1 && near(n1.view, home) && n1.page === 'index.test.html' && n1.name === 1 && n2.page === 'index.test.html' && n2.focus === '|' && n2.tab === 'about',
    { before: [n0.focus, n0.tab], after: [n1.focus, n1.tab, n1.entry, n1.stop, n1.page], view: n1.view, home }); }
// nothing raises the sheet by itself: at its lowest stop a chip's tap, the browser's Back and Forward and a find result all leave it there.
// The Focus tab's mark is for what the visitor just chose (a find result here): a chip's tap, Back and Forward leave no mark
{ await fresh('#pl=c3a'); const g0 = await chips();   // an address that carries a place, on its first load: the sheet at half
  await tapOn('#grab'); await settled(); const g1 = await chips();
  await tapOn('#chips [data-chip="where"]'); await sleep(600); const g2 = await chips();
  await ev(`history.back(); 1`); await sleep(1200); const g3 = await chips();
  await ev(`history.forward(); 1`); await sleep(1200); const g4 = await chips();
  await tapOn('#find'); await P.send('Input.insertText', { text: 'voice' }); await sleep(900);
  { const o = await rect('#opts .opt'); if (o) await tap(Math.round(o.x + o.w / 2), Math.round(o.y + o.h / 2)); } await sleep(900); const g5 = await chips();
  // a place beside the phrase (set as an address would), then the phrase's chip tapped: a part taken away is nothing new
  const both = g0.focus.replace('|', '') + g5.focus;
  await ev(`atlasApi.setFocus(${JSON.stringify(both)}); 1`); await sleep(900); const g6 = await chips();
  await tapOn('#chips [data-chip="what"]'); await sleep(600); const g7 = await chips();
  const low = (q) => q.sheet === 0 && Math.abs(q.panel[3] - q.panel[1] - 48) < 1.5;
  ok('with the sheet lowered to its lowest stop, nothing brings it up by itself: the place’s chip removes the place, the browser’s Back opens the place again (the address raises the sheet only on its first load), Forward clears it, and a find result opens what was chosen; the sheet stays one row, 48 px, through all of it',
    g0.sheet === 1 && /^c\d+\|$/.test(g0.focus) && low(g1) && low(g2) && g2.focus === '|' && g2.row === null && low(g3) && g3.focus === g0.focus && kinds(g3) === 'where' && low(g4) && g4.focus === '|' && g4.row === null
    && low(g5) && g5.focus !== '|' && !g5.typing && !g5.list && g5.chips.length === 1 && /^Focus [\d,]+$/.test(g5.tabText) && low(g6) && low(g7),
    [g0, g1, g2, g3, g4, g5, g6, g7].map((q) => [q.focus, q.sheet, Math.round(q.panel[3] - q.panel[1]), kinds(q), q.tabText]));
  ok('the Focus tab’s mark is only for something the visitor just chose while the sheet is down: a find result marks it, and so does a place added beside the phrase; a chip’s tap (the place removed, the phrase removed with the place left open), the browser’s Back (the place open again) and Forward leave it unmarked',
    !g1.mark && !g2.mark && g3.focus === g0.focus && !g3.mark && !g4.mark && marked(g5) && g6.focus === both && kinds(g6) === 'where,what' && marked(g6) && g7.focus === g0.focus && kinds(g7) === 'where' && !g7.mark && /^Focus [\d,]+$/.test(g7.tabText),
    [g1, g2, g3, g4, g5, g6, g7].map((q) => [q.focus, q.mark, q.markInk, q.markRule, q.markDot, q.tabText])); }
// the row of chips at the sheet's full stop: away (the sheet covers the map the chips speak of), and back at half
{ await fresh('#pl=c3a'); const h0 = await chips(), vis = () => ev(`(() => { const r = document.getElementById('chips'); return { kids: r.children.length, vis: getComputedStyle(r).visibility, hidden: r.hidden }; })()`);
  await headDrag('#grab', 90, 200); await settled(); const h1 = await chips(), v1 = await vis();
  await headDrag('#grab', 470, 200); await settled(); const h2 = await chips(), v2 = await vis();   // a slow drag down to near the half stop
  ok('with the sheet drawn up to its full stop the row of chips is away (the place stays open and its chip is kept, not shown); drawn back to half, the row is back with the same chip in the same place',
    h0.sheet === 1 && kinds(h0) === 'where' && rowOk(h0, 390) && h1.sheet === 2 && h1.row === null && v1.kids === 1 && !v1.hidden && v1.vis === 'hidden' && h1.focus === h0.focus
    && h2.sheet === 1 && v2.vis === 'visible' && kinds(h2) === 'where' && rowOk(h2, 390) && h2.focus === h0.focus && h2.chips[0].text === h0.chips[0].text && JSON.stringify(h2.chips[0].r) === JSON.stringify(h0.chips[0].r),
    { half: [h0.sheet, h0.row, h0.chips.map((c) => [c.text, c.r])], full: [h1.sheet, h1.row, v1], back: [h2.sheet, h2.row, h2.chips.map((c) => [c.text, c.r]), v2] }); }
// the phone turned on its side and back: the wide layout shows the same chips in its own row over the open map (under the
// bar, centred between the screen's left edge and the panel), the field holds none, and nothing that is applied is lost
{ await fresh('#pl=c3a'); await ev(`atlasDo.window(-6); 1`); await sleep(500); await settled(); const t0 = await chips();
  await P.send('Emulation.setDeviceMetricsOverride', { width: 844, height: 390, deviceScaleFactor: 3, mobile: true }); await sleep(1000);
  const t1 = await ev(`(() => { const r = document.getElementById('chips'), s = atlasState(), R = (el) => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }, p = R(document.getElementById('panel')), bar = R(document.querySelector('.topbar'));
    const kids = [...r.children], lines = new Map(); for (const c of kids) { const b = R(c), k = Math.round(b[1]); lines.set(k, [...(lines.get(k) || []), b]); }
    return { focus: s.focus, title: s.title, tag: s.tag, range: document.getElementById('win-text').textContent, kinds: kids.map((c) => c.dataset.chip).join(','), texts: kids.map((c) => c.textContent), shown: r.getClientRects().length,
      off: [...lines.values()].map((l) => Math.round(((l[0][0] + l[l.length - 1][2]) / 2 - p[0] / 2) * 10) / 10), under: kids.every((c) => R(c)[1] >= bar[3] + 4), tall: kids.every((c) => R(c)[3] - R(c)[1] >= 39.5), inField: document.querySelectorAll('#fbar .achip, #fbar .lchip, #fbar .fchip').length, w: innerWidth, sw: document.documentElement.scrollWidth }; })()`);
  await metrics(390, 844); await settled(); await sleep(300); const t2 = await chips();
  ok('the phone turned on its side (844 x 390: the wide layout; the place and the time range stand as chips in its own row under the bar, each line centred over the open map within 2 px, 40 px tall for the finger; the field holds none; the map’s tag carries the place’s name there) and back to 390 x 844: the same place and the same time range are open through it, and the same chips stand in the row again, in the same places',
    kinds(t0) === 'where,time' && rowOk(t0, 390) && t0.range !== 'All time' && t1.w === 844 && t1.focus === t0.focus && t1.range !== 'All time' && t1.kinds === 'where,time' && t1.shown > 0 && t1.texts[0] === t0.chips[0].text && t1.texts[1] === t0.chips[1].text
    && t1.off.every((d) => Math.abs(d) <= 2) && t1.under && t1.tall && t1.inField === 0 && t1.sw <= 844 && !!t1.tag && t1.tag[0] === t0.title
    && t2.focus === t0.focus && t2.range === t0.range && t2.sheet === t0.sheet && kinds(t2) === 'where,time' && rowOk(t2, 390) && JSON.stringify(t2.chips.map((c) => [c.text, c.r])) === JSON.stringify(t0.chips.map((c) => [c.text, c.r])) && !!t2.mapTag && t2.mapTag[0] === '',
    { before: [t0.focus, t0.range, t0.sheet, t0.chips.map((c) => [c.text, c.r])], side: t1, back: [t2.focus, t2.range, t2.sheet, t2.chips.map((c) => [c.text, c.r]), t2.mapTag] }); }
// the Lens has its own button and a phrase its own chip: the find field shows no X for either
{ await fresh('#in=0');
  await tapOn('#tool-lens'); await sleep(500); const l1 = await where(), lc = await chips();
  await tapOn('#tool-lens'); await sleep(500); const l2 = await where(), lc2 = await chips();
  await ev(`atlasDo.find('designers', 'p:designer')`); await sleep(900); const p1 = await where(), pc = await chips();
  if (pc.chips.length) await tapOn('#chips [data-chip="what"]'); await sleep(600); const p2 = await where(), pc2 = await chips();
  ok('the Lens on: no chip stands for it and the find field shows no X; one tap on the Lens button itself puts the tool back to moving the map and the sheet stays down; a phrase open: it stands as a chip named by the phrase and labelled “Remove” with it, and one tap on the chip clears the phrase and the row goes',
    l1.lens && l1.tool === 'lens' && lc.fx === '' && lc.row === null && lc.sheet === 0 && !l2.lens && l2.tool === 'pan' && lc2.sheet === 0 && lc2.fx === ''
    && /^\|p\d+$|^\|.+/.test(p1.focus) && kinds(pc) === 'what' && rowOk(pc, 390) && /^“.+”$/.test(pc.chips[0].text) && pc.chips[0].label === 'Remove ' + pc.chips[0].text && pc.fx === '' && p2.focus === '|' && pc2.row === null && pc2.kids === 0 && pc2.fx === '' && p2.name === 1,
    { lens: [l1.tool, lc.fx, lc.sheet, l2.tool, lc2.sheet], phrase: [p1.focus, pc.chips, p2.focus, pc2.row] }); }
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
// the time range's chip says the range whole in the centred row, and the name stays beside the field
{ await fresh('#in=0'); const C = [];
  for (const w of [[2, 4], [8, 16], [1, 22]]) { await ev(`atlasDo.window(${w[0]}, ${w[1]}); 1`); await sleep(400);
    const q = await chips(), c = q.chips[0]; C.push({ ok: rowOk(q, 390), n: q.chips.length, kind: c && c.kind, text: c ? c.text : '', range: q.range, whole: !!c && c.whole, chip: c ? c.r : [0, 0, 0, 0], name: q.name, by: q.by, gap: q.fbar[0] - q.nameR[2], fbar: q.fbar, inField: q.inField, fx: q.fx }); }
  await ev(`atlasDo.window(0, null); 1`); await sleep(300);
  ok('a time range stands whole as one chip in the centred row under the top row (a range in one year, across two years, and the longest one): not cut, its middle within 2 px of the screen’s, nothing of it in the find field and no X there, the name still beside the field and the byline away while the chip shows',
    C.length === 3 && C.every((c) => c.ok && c.n === 1 && c.kind === 'time' && c.text === c.range && c.whole && c.name === 1 && c.by === 0 && c.gap >= 8 && c.chip[1] >= c.fbar[3] && Math.abs((c.chip[0] + c.chip[2]) / 2 - 195) <= 2 && c.inField === 0 && c.fx === '') && /^[A-Z][a-z]{2} to [A-Z][a-z]{2} 20\d\d$/.test(C[0].text) && /^[A-Z][a-z]{2} 20\d\d to [A-Z][a-z]{2} 20\d\d$/.test(C[2].text), C);
  // the field tapped with nothing typed: a short list (the regions), ending above the sheet; the X closes it
  await tapOn('#find'); await sleep(700);
  const L0 = await ev(`(() => { ${RR} const o = document.getElementById('opts'); return { open: !o.hidden, n: o.querySelectorAll('.opt').length, heads: [...o.querySelectorAll('.opt-h')].map((h) => h.firstElementChild.textContent.slice(0, 60)), list: R(o), panel: R(document.getElementById('panel')), typing: document.activeElement === document.getElementById('find'), name: document.querySelector('.topbar .name').getClientRects().length }; })()`), e0 = await fx();
  await tapOn('#f-x'); await sleep(500);
  const L1 = await ev(`({ open: !document.getElementById('opts').hidden, typing: document.activeElement === document.getElementById('find'), name: document.querySelector('.topbar .name').getClientRects().length })`);
  ok('the find field tapped with nothing typed opens a short list (12 rows at most, the regions), ending above the sheet, not over the whole screen; one tap of the X closes it and puts the keyboard down, and the name is back',
    L0.open && L0.typing && L0.n >= 3 && L0.n <= 12 && L0.heads.length === 1 && /^Regions/.test(L0.heads[0]) && L0.list[3] <= L0.panel[1] + 6.5 && e0 === 'Close the list' && !L1.open && !L1.typing && L1.name === 1, { L0, e0, L1 }); }
// a work pinned from the half stop. The sheet stays at half wherever the card has room between the chips and the sheet; the map's buttons,
// where they have no room over the card, give way to it and are back when it closes. Only where the card itself cannot fit does the sheet go
// down to its lowest stop, and it stays there when the work is unpinned. The room is counted here from the page's own boxes: the screen less
// the half sheet (47% of the height, 300 px at least, 440 at most), 12 px over it, and 8 px under the row of chips
await P.close().catch(() => {}); P = await phoneTab();   // a fresh tab for the last part: the test browser's memory is capped, and a tab that has loaded the page many times is killed
{ const halfH = (h) => Math.max(300, Math.min(0.47 * h, 440)), R = [];
  /* each case in a fresh tab, after asking the browser to drop what it can: the test browser's memory is capped and
     frees a closed tab late, and these four cases come at the end of a long run */
  const pinAt = async (w, h, hash, prep) => { await P.close().catch(() => {}); P = await phoneTab(); await P.send('Memory.simulatePressureNotification', { level: 'critical' }).catch(() => {}); await sleep(500);
    await metrics(w, h); await fresh(hash); if (prep) { await ev(prep); await sleep(500); } await settled();
    const q0 = await chips();
    // a title on the strip of map between the chips and the sheet takes the tap; where that strip shows none, the place's first pick is pinned as its dot's tap would
    const wt = await ev(`(() => { const p = document.getElementById('panel').getBoundingClientRect(), ze = document.getElementById('zoomctl'), z = ze.getBoundingClientRect(), zo = getComputedStyle(ze).visibility === 'visible', row = document.getElementById('chips').getBoundingClientRect(); const L = atlasDrawn().filter((q) => q.kind === 'wt' && q.y > row.bottom + 14 && q.y < p.top - 30 && !(zo && q.x + q.w / 2 > z.left - 10 && q.y > z.top - 10 && q.y < z.bottom + 10))[0]; return L && { x: Math.round(L.x), y: Math.round(L.y), text: L.text }; })()`);
    let how = 'a tap on a title';
    if (wt) { await tap(wt.x, wt.y); await sleep(700); }
    if (!((await st()).picked >= 0)) { how = 'the first pick'; await ev(`(() => { const p = atlasApi.picks(atlasState().focus)[0]; if (p) atlasApi.pick(p.id); return 1; })()`); await sleep(900); }
    await settled(); const q1 = await chips();
    if (q1.picked) await tapOn('#card-close'); await settled(); const q2 = await chips();
    const ch = q1.card ? q1.card[3] - q1.card[1] : 0, room = q0.row ? h - halfH(h) - 12 - (q0.row[3] + 8) : 0, zh = q1.zoom[3] - q1.zoom[1];
    const r = { size: [w, h], how, lines: lines(q0).length, cardH: Math.round(ch * 10) / 10, room: Math.round(room * 10) / 10, q0, q1, q2 };
    /* what must hold whatever the sheet did: the work pinned, its card whole between the row and the sheet and on the screen, the row still good;
       the buttons either under the row and over the card, or away because they truly had no room there (and back, when they have room, after the card closes);
       the sheet at half when the card has room there and at its lowest stop when it has none (within 1.5 px of the limit either is taken);
       unpinned: the sheet where the pin left it, the place and its chips untouched */
    const over = (q, card) => h - (q.sheet === 1 ? halfH(h) : 48) - 26 - zh - card - (q.row[3] + 8);   // the room left over the buttons: under 0, they cannot stand
    r.ok = q0.sheet === 1 && !!q0.row && q1.picked && !!q1.card && q1.card[1] >= q1.row[3] + 4 && q1.card[3] <= q1.panel[1] + 0.5 && q1.card[0] >= 0 && q1.card[2] <= w && rowOk(q1, w)
      && (ch <= room - 1.5 ? q1.sheet === 1 : ch >= room + 1.5 ? q1.sheet === 0 : q1.sheet <= 1)
      && (q1.zoomOn ? q1.zoom[1] >= q1.row[3] + 4 && q1.zoom[3] <= q1.card[1] + 0.5 && over(q1, ch + 8) >= -1 : over(q1, ch + 8) < 1)
      && !q2.picked && !q2.card && q2.sheet === q1.sheet && q2.focus === q0.focus && kinds(q2) === kinds(q0) && rowOk(q2, w)
      && (q2.zoomOn ? q2.zoom[1] >= q2.row[3] + 4 && q2.zoom[3] <= q2.panel[1] : over(q2, 0) < 1);
    r.says = (q1.sheet === 1 ? 'the sheet stays at half' : 'the sheet goes down to its lowest stop') + ' (the card ' + r.cardH + ' px tall, ' + r.room + ' px of room at half), the buttons ' + (q1.zoomOn ? 'stand over the card' : 'give way to the card') + ' and ' + (q2.zoomOn ? 'are there' : 'stay away') + ' after its X';
    r.brief = { size: r.size, how, lines: r.lines, cardH: r.cardH, room: r.room, before: [q0.sheet, q0.row, q0.zoomOn], pinned: [q1.sheet, q1.card, q1.zoomOn, q1.zoom, q1.panel[1]], unpinned: [q2.sheet, q2.zoomOn, q2.zoom, q2.focus, kinds(q2)], rows: [q0, q1, q2].map((q) => [rowOk(q, w), q.under, q.chips]) };
    R.push(r); return r; };
  const a = await pinAt(390, 844, '#pl=c3a');
  ok('a work pinned in a place from the half stop at 390 x 844, one line of chips: the sheet stays at half and the card stands whole between the place’s chip and the sheet; the Lens, Fit and time buttons, which have no room over the card, give way while the work is pinned; the card’s own X unpins it, the buttons are back, the sheet is still at half, the place and its chip untouched',
    a.ok && a.lines === 1 && a.q1.sheet === 1 && !a.q1.zoomOn && a.q2.sheet === 1 && a.q2.zoomOn && /^c\d+\|$/.test(a.q2.focus) && kinds(a.q2) === 'where', a.brief);
  const b = await pinAt(390, 664, '#pl=c3a');
  ok('the same at 390 x 664, one line of chips: ' + b.says + '; the card whole under the chip, nothing of the buttons under the chip or off the screen', b.ok && b.lines === 1, b.brief);
  const c = await pinAt(360, 640, '#pl=c3a');
  ok('a pin from half at 360 x 640 with one chip: ' + c.says + '. The sheet stays at half only while the card fits its ' + c.room + ' px there; a taller card (a longer title) lowers the sheet', c.ok && c.lines === 1, c.brief);
  const d = await pinAt(360, 640, '#pl=c14a', `atlasDo.window(14, 16); 1`);
  ok('a pin from half at 360 x 640 with two lines of chips (a long place name over a time range), where no card has room at half: the sheet goes down to its lowest stop for the card and the buttons stand over it; unpinned by the card’s X, the sheet stays where the pin put it (one row, 48 px) with the place and the range untouched',
    d.ok && d.lines === 2 && d.cardH > d.room + 1.5 && d.q1.sheet === 0 && d.q1.zoomOn && d.q2.sheet === 0 && Math.abs(d.q2.panel[3] - d.q2.panel[1] - 48) < 1.5 && kinds(d.q2) === 'where,time', d.brief);
  await metrics(390, 844); }
// 360 wide: a long place name takes two lines in its chip (never three), and beside two filters the row wraps to a second centred line
{ await metrics(360, 640); await fresh('#pl=c14a'); await ev(`atlasDo.window(14, 16); 1`); await sleep(300);
  const row = async () => ev(`(() => { const r = [...document.querySelectorAll('#scroll .srcl-row')].find((x) => /^Hacker News$/.test(x.querySelector('.lab').textContent)); if (!r) return null; r.scrollIntoView({ block: 'center' }); const b = r.getBoundingClientRect(); return { x: b.left + 30, y: b.top + b.height / 2 }; })()`);
  await tapOn('.tab[data-tab="sources"]'); await row(); await sleep(200); { const r = await row(); if (r) await tap(Math.round(r.x), Math.round(r.y)); }
  await tapOn('.tab[data-tab="focus"]'); await sleep(500); await settled();
  const q = await chips(), ln = lines(q), wh = q.chips[0] || { r: [0, 0, 0, 0] };
  // a name too long even for two lines (the place's own, three times over, put into the chip for this reading only): two lines and no more
  const cut = await ev(`(() => { const n = document.querySelector('#chips [data-chip="where"] .an'); if (!n) return null; const was = n.textContent, w = n.style.width; n.style.width = ''; n.textContent = (was + ' ').repeat(3); const cs = getComputedStyle(n), lh = parseFloat(cs.lineHeight), b = n.parentElement.getBoundingClientRect(); const o = { lines: Math.round(n.clientHeight / lh), more: n.scrollHeight > n.clientHeight + 1, clamp: cs.webkitLineClamp, l: b.left, r: b.right, h: Math.round(b.height) }; n.textContent = was; n.style.width = w; return o; })()`);
  ok('at 360 wide, a long place name beside two filters: the name stands whole on two lines in its chip (the chip no wider than its longer line needs, its label the whole name), the chips wrap to a second line, each line centred (its middle within 2 px of the screen’s), every chip whole on the screen with 8 px or more to each edge, and the page does not scroll sideways; a name too long for two lines is cut after the second, never a third; the map’s buttons and labels stand under the row',
    kinds(q) === 'where,time,src' && ln.length === 2 && rowOk(q, 360) && q.sw <= 360 && q.title.length > 50 && wh.text === q.title && wh.whole && wh.lines === 2 && wh.r[2] - wh.r[0] < 343.5 && wh.label === 'Remove ' + q.title && q.chips[1].whole && q.chips[1].lines === 1 && q.chips[2].whole && q.chips[2].lines === 1 && q.chips[1].text === q.range && q.chips[2].text === 'Hacker News only'
    && !!cut && cut.lines === 2 && cut.more && cut.clamp === '2' && cut.l >= 7.95 && cut.r <= 352.05,
    { title: q.title, lines: ln.map((l) => l.map((c) => [c.kind, c.text, c.r, c.whole, c.lines])), row: q.row, zoom: q.zoom, under: q.under, sw: q.sw, cut });
  // all four kinds at once: a place, a phrase, a time range and a sources filter
  const place = q.focus;
  await ev(`atlasDo.find('designers', 'p:designer')`); await sleep(700); const ph = (await chips()).focus, both = place.replace('|', '') + ph;
  await ev(`atlasApi.setFocus(${JSON.stringify(both)}); 1`); await sleep(900); await settled();
  const q4 = await chips(), l4 = lines(q4);
  ok('at 360 wide, a place, a phrase, a time range and a sources filter all on: four chips in that order on ' + l4.length + ' centred lines, each chip whole, 8 px or more from each edge, a button of its own; the row ends above the sheet, no map label stands under it, and the map’s buttons ' + (q4.zoomOn ? 'stand under it' : 'give way (at 360 x 640 with the sheet at half they have no room under three lines of chips)'),
    q4.focus === both && /^\|p\d+$/.test(ph) && kinds(q4) === 'where,what,time,src' && (l4.length === 2 || l4.length === 3) && rowOk(q4, 360) && q4.sw <= 360 && q4.chips.every((c) => c.whole) && q4.row[3] + 8 <= q4.panel[1] && q4.src === 'news' && q4.range === q.range
    && (q4.zoomOn || 640 - (q4.panel[3] - q4.panel[1]) - 26 - (q4.zoom[3] - q4.zoom[1]) < q4.row[3] + 8),
    { lines: l4.map((l) => l.map((c) => [c.kind, c.text, c.r, c.lines])), row: q4.row, zoomOn: q4.zoomOn, zoom: q4.zoom, panel: q4.panel, under: q4.under });
  await metrics(390, 844); }
// ---- the tap favours the selection; the lens around its circle, naming what is nearest its centre, its one-line card; the time button's icon ----
await P.close().catch(() => {}); P = await phoneTab(); await metrics(390, 844);
const pickedId = async () => ev(`(() => { const s = atlasState(); return s.picked >= 0 ? atlasApi.idOf(s.picked) : null; })()`);
const unpin = async () => { await ev(`document.getElementById('card-close') && document.getElementById('card-close').click(); 1`); await sleep(300); };
{ // a place open, zoomed in on its works (each tried in turn as the view's middle until a pair stands in the open map)
  await fresh('#pl=c3a'); const p = await ev(`atlasDo.tapPair(6)`); await sleep(400);
  const cost = await ev(`atlasDo.tapCost(3000)`);
  let a = null, b = null;
  if (p && p.pair) { await tap(p.pair.x, p.pair.y); await sleep(300); a = await pickedId(); await unpin(); }
  if (p && p.lone) { await tap(p.lone.x, p.lone.y); await sleep(300); b = await pickedId(); await unpin(); }
  ok('a tap favours the works the open place holds: 3 px from a work it does not hold and 9 to 20 px from one it holds (no other dot within 6 px), the tap opens the one it holds while a mouse there still gets the nearer one; a tap right on a work it does not hold, with none it holds within 30 px, opens that work; the hit test takes under 1 ms a tap (3,000 taps over the open map)',
    !!p && !!p.pair && !!p.lone && a === p.pair.sel && p.pair.mouse === p.pair.un && b === p.lone.id && cost.mean < 1 && cost.max < 4,
    { pair: p && p.pair, lone: p && p.lone, got: [a, b], cost }); }
// the lens on a phone, at several places in the open map: the audit is the lens as drawn
const lensBad = (A) => { const ov = (a, b) => !!a && !!b && a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3], bad = [];
  for (const h of A.hits) {
    for (const [k, q] of [['buttons', A.ctl], ['card', A.card], ['find', A.find], ['pinned card', A.pin], ['time strip', A.time], ['the place’s tag', A.tag], ...A.chips.map((c) => ['chip', c])]) if (ov(h.box, q)) bad.push(h.id + ' under ' + k);
    // its leader: never behind the card (sampled every 1% of each straight part, strictly inside the card), never longer than 180 px
    if (A.card && h.lead.some((q, k) => k && Array.from({ length: 101 }, (_, t) => [h.lead[k - 1][0] + (q[0] - h.lead[k - 1][0]) * t / 100, h.lead[k - 1][1] + (q[1] - h.lead[k - 1][1]) * t / 100]).some(([x, y]) => x > A.card[0] && x < A.card[2] && y > A.card[1] && y < A.card[3]))) bad.push(h.id + '’s leader behind the card');
    const len = h.lead.reduce((a, q, k) => a + (k ? Math.hypot(q[0] - h.lead[k - 1][0], q[1] - h.lead[k - 1][1]) : 0), 0); if (len > 180) bad.push(h.id + '’s leader ' + Math.round(len) + ' px');
    if (A.sheet && h.box[3] > A.sheet[1] + 0.5) bad.push(h.id + ' under the sheet'); if (h.box[1] < A.top - 0.5) bad.push(h.id + ' over the top row'); if (h.box[0] < -0.5 || h.box[2] > A.W + 0.5) bad.push(h.id + ' off the screen');
  }
  for (let a = 0; a < A.hits.length; a++) for (let b = a + 1; b < A.hits.length; b++) if (ov(A.hits[a].box, A.hits[b].box)) bad.push(A.hits[a].id + ' on ' + A.hits[b].id);
  if (A.card && (ov(A.card, A.ctl) || (A.sheet && A.card[3] > A.sheet[1] + 0.5))) bad.push('the card under the buttons or the sheet');
  return bad; };
const lensOk = (A) => A.crossings === 0 && !lensBad(A).length && A.nearer === 0 && (A.unnamedInDrawn === 0 || A.stats.line.endsWith(' · ' + A.named + ' nearest the centre listed')) && A.ringsMatch && A.ringed === A.named && Math.abs(A.Rd - A.R) < 0.01
  && !!A.card && A.card[3] - A.card[1] <= 30 && /^[\d,]+ works?( · (\d+% researchers|all researchers|all AI builders))?( · \d+ nearest the centre listed)?$/.test(A.stats.line) && A.card[2] - A.card[0] <= A.cardNeed + 0.5
  && ((A.card[1] >= A.y + A.Rd && A.card[1] - (A.y + A.Rd) <= 12) || (A.card[3] <= A.y - A.Rd && (A.y - A.Rd) - A.card[3] <= 12));
const lensBrief = (A) => ({ at: [Math.round(A.x), Math.round(A.y)], R: A.R, Rd: Math.round(A.Rd * 10) / 10, n: A.n, inCircle: A.inDrawn, named: A.named, unnamedInCircle: A.unnamedInDrawn, nearer: A.nearer, ringed: [A.ringed, A.ringsMatch], line: A.stats.line, card: A.card && A.card.map(Math.round),
  sides: [A.hits.filter((h) => h.side < 0).length, A.hits.filter((h) => h.side > 0).length], ownSide: A.hits.filter((h) => h.side === h.dotSide).length, crossings: A.crossings, bad: lensBad(A),
  maxLead: Math.round(Math.max(0, ...A.hits.map((h) => h.lead.reduce((a, q, k) => a + (k ? Math.hypot(q[0] - h.lead[k - 1][0], q[1] - h.lead[k - 1][1]) : 0), 0)))) });
for (const [w, h] of [[390, 844], [360, 640]]) {
  await metrics(w, h); await fresh('#pl=c3a'); await ev(`atlasDo.zoomFocus(); 1`); await sleep(1400); await ev(`(() => { const s = atlasState(); atlasDo.view(Math.max(4, s.view.k * 2)); return 1; })()`); await sleep(400);
  await tapOn('#tool-lens'); await sleep(2000);   // the Lens button: the sheet goes to its peek; the hint has gone
  const g = await ev(`atlasDo.lensAudit()`), top = g.top, low = g.sheet[1] - 30, mid = (top + low) / 2, at = async (x, y) => ev(`(atlasDo.lensAt(${x}, ${y}), atlasDo.lensAudit())`);
  const C = await at(w / 2, mid), E = await at(w - 48, mid), T = await at(w * 0.45, top + 30), Bt = await at(w * 0.3, low - 30);
  ok(`the lens on a phone at ${w} x ${h}, in the middle of a place: the labels stand on both sides, each on its own dot’s side; no two leaders cross; no label under the buttons, the chips, the find field, the place’s tag, the card or the sheet; no leader behind the card or longer than 180 px; the works nearest the centre are named, and their dots, only theirs, are ringed (the card says “N nearest the centre listed” when fewer than are inside); the circle keeps its size wherever it goes; the card is one line, at most 30 px tall, no wider than its words, just under or over the rim`,
    lensOk(C) && C.named >= 6 && C.hits.some((q) => q.side < 0) && C.hits.some((q) => q.side > 0) && C.hits.every((q) => q.side === q.dotSide) && [C, E, T, Bt].every((A) => Math.abs(A.Rd - C.Rd) < 0.01), lensBrief(C));
  ok(`the lens on a phone at ${w} x ${h}, near the right edge, near the top and near the bottom: the same rules hold (a side without room hands its labels to the other; leaders never cross, never run behind the card and are 180 px at most; nothing under the buttons, the chips, the tag, the card or the sheet); the circle stays inside the open map, under the chips and over the sheet`,
    [E, T, Bt].every(lensOk) && [E, T, Bt].every((A) => A.named >= 3 && A.y - A.Rd >= A.top - 0.5 && (!A.sheet || A.y + A.Rd <= A.sheet[1])) && E.hits.every((q) => q.side < 0), [E, T, Bt].map(lensBrief));
  await tapOn('#tool-lens');
}
// a finger at the whole map, where the dots are not drawn yet: the words and names win. A word tapped in its middle
// opens it, one tapped a little outside its box (no dot right there) still does, and only a tap right on a drawn dot
// opens the dot. A phrase alone whose word is not on the map has no tag floating over it (its chip names it)
{ await metrics(390, 844); await fresh(); await ev(`(() => { const v = atlasApi.data.vocab, t = v.findIndex((q) => q[0] === 'multiplayer agent' || q[0] === 'multiplayer agents'); atlasApi.setFocus('|p' + t); return 1; })()`); await sleep(1500);
  const W = await ev(`atlasDo.wordTaps()`), tg = await ev(`JSON.stringify(atlasState().tag)`);
  ok('a finger at the whole map with a phrase open: the words and names win (in the middle of a word, and a little outside its box), a dot only right on it; the phrase, its word not on the map, has no tag floating over the map',
    W.hidden && W.words >= 10 && W.wordWins === W.words && W.near >= 5 && W.nearWins === W.near && W.dots >= 3 && W.dotWins === W.dots && tg === 'null', { ...W, tag: tg }); }
// the region names stand on their own land: at 390 x 844 and 360 x 640, on a fresh visit (the sheet as it opens) and with
// the sheet at its lowest stop, at the whole map and at zoom 1.3, intro open and folded, every name drawn has the middle
// of its box inside its own region's outline and over the land, never in the empty paper round the map
{ const L = [];
  for (const [w, h] of [[390, 844], [360, 640]]) { await metrics(w, h); await fresh(); const a = await ev(`atlasDo.regLand()`); await toPeek(); const b = await ev(`atlasDo.regLand()`); L.push({ at: w + ' x ' + h, a, b }); }
  ok('on a phone the region names stand on their own land: at 390 x 844 and 360 x 640, the sheet as it opens and at its lowest stop, at the whole map and at zoom 1.3, intro open and folded, every name drawn has the middle of its box inside its own region’s outline and over the land',
    L.every((q) => !q.a.bad.length && !q.b.bad.length && q.b.n >= 8 && q.b.views === 4), L.map((q) => ({ at: q.at, first: q.a.n, lowest: q.b.n, bad: q.a.bad.concat(q.b.bad).slice(0, 6), rows: q.b.rows.slice(0, 4) }))); }
// the first lens a visitor sees: a fresh visit, the Lens button, the whole map. The map's region names keep out from
// under its circle, its labels and its card (a name it covers is left out while it is there, at its own place: the names
// are fixed to the map and never move to dodge), and its own rules hold. The names stand on their own land, which the
// first lens and its labels cover in the map's middle, so none need stay beside it; 3 or more must be at the whole map
// once it closes, and it must have covered one or more
for (const [w, h] of [[390, 844], [360, 640]]) {
  await metrics(w, h); await fresh(); await tapOn('#tool-lens'); await sleep(2000);
  const A = await ev(`atlasDo.lensAudit()`), ov = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
  const circle = [A.x - A.Rd, A.y - A.Rd, A.x + A.Rd, A.y + A.Rd], covers = (r) => ov(r, circle) || (A.card && ov(r, A.card)) || A.hits.some((q) => ov(r, q.box)), under = A.regions.filter(covers).length;
  await tapOn('#tool-lens'); await sleep(1200); const B = (await ev(`atlasDo.lensAudit()`)).regions, back = B.length;
  const same = (a, b) => a.every((x, k) => Math.abs(x - b[k]) <= 0.5), stayed = A.regions.every((a) => B.some((b) => same(a, b)));
  const gone = B.filter((b) => !A.regions.some((a) => same(a, b))), goneUncovered = gone.filter((b) => !covers(b)).length;
  ok(`the first lens at ${w} x ${h} (a fresh visit, the Lens button, the whole map): no region name under its circle, its labels or its card; the names it does not cover stay where they were and every name it leaves out (one or more) is one it covers; its labels, leaders and card keep the phone lens’s rules; closing it brings the names it covered back at the same places, 3 or more at the whole map`,
    back >= 3 && under === 0 && stayed && goneUncovered === 0 && lensOk(A) && A.named >= 3 && back > A.regions.length, { regions: A.regions.length, under, back, stayed, goneUncovered, lens: lensBrief(A) });
}
await metrics(390, 844);
// the Lens button with a place open: the lens opens on the densest part of the place as it shows (not the map's
// middle), and the place's titles in place make way for the lens's own while it is on, then come back
{ await fresh(); const d = await ev(`(() => { const l = document.querySelector('#entry .door .placelink'); if (!l) return null; const r = l.getBoundingClientRect(); return [Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2)]; })()`);
  if (d) { await tap(d[0], d[1]); await sleep(1500); }
  const t0 = (await ev(`atlasDo.lensFocus()`)).titles; await tapOn('#tool-lens'); await sleep(1500);
  const L = await ev(`atlasDo.lensFocus()`), A = await ev(`atlasDo.lensAudit()`); await tapOn('#tool-lens'); await sleep(1200);
  const t1 = (await ev(`atlasDo.lensFocus()`)).titles;
  ok('the Lens button with a place open: the lens opens on the place (at least as many of its works within reach as at the map’s middle, and some), the place’s titles in place step aside while it is on and come back after; the phone lens’s rules hold',
    !!d && L.atLens > 0 && L.atLens >= L.atMiddle && t0 > 0 && L.titles === 0 && t1 > 0 && lensOk(A), { door: !!d, ...L, titlesBefore: t0, titlesAfter: t1, lens: lensBrief(A) }); }
// a tap never goes to a faded work over one drawn in full: with a time range on, 2 px from a faded work and 8 to 14 px
// from one in the range, the finger opens the one in the range (a mouse there still gets the nearer faded one)
{ await fresh(); await ev(`atlasDo.window(-3); atlasDo.view(10); 1`); await sleep(1200);
  const f = await ev(`atlasDo.fadePair()`); let got = null;
  if (f) { await tap(Math.round(f.x * 10) / 10, Math.round(f.y * 10) / 10); await sleep(300); got = await pickedId(); await unpin(); }
  ok('with a time range on, a tap 2 px from a faded work and 8 to 14 px from a work in the range opens the one in the range; a mouse there gets the faded one',
    !!f && got === f.shown && f.mouse === f.faded, { pair: f, got }); }
// the pinned work wins its own dot: a place open, a work outside it pinned with a work of the place 8 to 14 px away; a
// tap right on the pinned dot keeps it pinned
{ await fresh('#pl=c3a'); await ev(`atlasDo.zoomFocus(); 1`); await sleep(1400); await ev(`(() => { const s = atlasState(); atlasDo.view(Math.max(4, s.view.k)); return 1; })()`); await sleep(500);
  const q = await ev(`atlasDo.pinPair()`); await sleep(400); let after = null;
  if (q) { await tap(Math.round(q.x), Math.round(q.y)); await sleep(300); after = await pickedId(); await unpin(); }
  ok('a work pinned beside a work of the open place (8 to 14 px apart): a tap right on the pinned dot keeps it pinned, the place’s work does not take the tap',
    !!q && after === q.pinned, { pair: q, after }); }
// a tap whose work's card docks under the finger: the tap's own click lands on the card and is dropped, so the place
// link or button under the finger does nothing (the focus stays, the work stays pinned)
{ await fresh(); await ev(`atlasDo.view(6); 1`); await sleep(1200);
  const cands = await ev(`(() => { const p = document.getElementById('panel').getBoundingClientRect(); return atlasDot(400).filter((d) => d.pageY > p.top - 150 && d.pageY < p.top - 40).slice(0, 10); })()`);
  let res = null;
  for (const d of cands) {
    const f0 = (await st()).focus; await tap(Math.round(d.pageX), Math.round(d.pageY)); await sleep(500);
    const r = await ev(`(() => { const e = document.elementFromPoint(${Math.round(d.pageX)}, ${Math.round(d.pageY)}), c = document.getElementById('card'), a = e && e.closest('a, button'); return { onCard: !!c && !c.hidden && c.contains(e), link: !!a && !!c && c.contains(a) ? a.tagName + ' ' + (a.textContent || '').trim().slice(0, 30) : '', focus: atlasState().focus, picked: atlasState().picked >= 0 ? atlasApi.idOf(atlasState().picked) : null }; })()`);
    if (r.onCard && r.link) { res = { dot: d.id, f0, ...r }; break; }
    await unpin();
  }
  ok('a tap on a dot whose card docks under the finger: the tap’s follow-up click on the card (here on a link or button) is dropped: the work is pinned and the focus has not changed',
    // the work the tap pins may be a work of the open place beside the dot (the tap favours the selection; its own checks
    // are above): what matters here is that the click on the card that docked under the finger did nothing
    !!res && !!res.picked && res.focus === res.f0, res || { tried: cands.length }); }
await metrics(390, 844);
// the time button's icon: a small histogram on a baseline (the strip's own picture), drawn in 1.5 px round strokes at 18 px, not a clock
{ const I = await ev(`(() => { const s = document.querySelector('#time-open svg'), p = s && s.querySelector('path'), cs = s && getComputedStyle(s), r = s && s.getBoundingClientRect();
    const d = p ? p.getAttribute('d') : '', bars = [...d.matchAll(/M([\\d.]+) ([\\d.]+)V([\\d.]+)/g)].map((m) => [+m[1], +m[2], +m[3]]), base = d.match(/M([\\d.]+) ([\\d.]+)h([\\d.]+)|M([\\d.]+) ([\\d.]+)H([\\d.]+)/);
    return { circles: s ? s.querySelectorAll('circle').length : -1, bars, base: !!base, baseY: base ? +(base[2] || base[5]) : null, w: r ? r.width : 0, h: r ? r.height : 0, sw: cs ? cs.strokeWidth : '', cap: cs ? cs.strokeLinecap : '', fill: cs ? cs.fill : '', label: document.getElementById('time-open').getAttribute('aria-label') }; })()`);
  const hs = I.bars.map((b) => Math.abs(b[2] - b[1]));
  ok('the time button’s icon is a small histogram on a baseline, not a clock: no circle, a baseline under three or more upright bars of different heights standing on one line, 18 px, 1.5 px round strokes, no fill',
    I.circles === 0 && I.base && I.bars.length >= 3 && new Set(hs.map((x) => x.toFixed(2))).size >= 3 && I.bars.every((b) => b[1] === I.bars[0][1] && b[1] < I.baseY) && Math.abs(I.w - 18) < 0.5 && Math.abs(I.h - 18) < 0.5 && I.sw === '1.5px' && I.cap === 'round' && I.fill === 'none' && I.label === 'Time range', I); }
// the wide layout at a tablet's width (1024 x 768, 900 x 700) with a mouse: the find field only finds (no chip, no Sources
// pill); a place, a time range and a sources filter stand as chips in one row under the bar, each line centred over the
// open map (left of the panel), clear of the intro, the legend, the panel, the time strip, the map's buttons and the maker
// line, no map name under a chip; a click on a chip removes exactly its thing; the panel's Filters tab opens the sources list
const WIDE = `(() => { const R = (el) => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }, meets = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3], s = atlasState();
  const row = document.getElementById('chips'), kids = [...row.children], p = R(document.getElementById('panel')), bar = R(document.querySelector('.topbar'));
  const lines = new Map(); for (const c of kids) { const b = R(c), k = Math.round(b[1]); lines.set(k, [...(lines.get(k) || []), b]); }
  const shows = (el) => el && el.getClientRects().length && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden';
  const hits = []; for (const c of kids) for (const id of ['intro', 'legend', 'panel', 'time', 'zoomctl', 'attrib']) { const el = document.getElementById(id); if (shows(el) && meets(R(c), R(el))) hits.push(c.dataset.chip + ' on ' + id); }
  const under = atlasDrawn().filter((L) => kids.some((c) => { const b = R(c); return L.y - L.h / 2 < b[3] && L.y + L.h / 2 > b[1] && L.x - L.w / 2 < b[2] && L.x + L.w / 2 > b[0]; })).map((L) => L.kind + ' ' + L.text);
  const tb = document.getElementById('tab-sources'), sel = document.querySelector('.tab[aria-selected="true"]'), hn = document.querySelector('#scroll .srcl-row input');
  return { kinds: kids.map((c) => c.dataset.chip).join(','), texts: kids.map((c) => c.textContent), labels: kids.every((c) => c.tagName === 'BUTTON' && c.getAttribute('aria-label') === 'Remove ' + c.textContent),
    off: [...lines.values()].map((l) => Math.round(((l[0][0] + l[l.length - 1][2]) / 2 - p[0] / 2) * 10) / 10), inside: kids.every((c) => R(c)[0] >= 17.5 && R(c)[2] <= p[0] - 17.5 && R(c)[1] >= bar[3] + 4), hits, under,
    field: [...document.getElementById('fbar').children].filter((e) => e.getClientRects().length).map((e) => e.tagName + (e.className ? '.' + e.className : '')).join(' '), pill: document.querySelectorAll('.topbar .lchip, .topbar .fchip, .topbar .achip, #f-lenses, #f-chips').length,
    hidden: row.hidden, focus: s.focus, src: s.src.join(','), range: document.getElementById('win-text').textContent, tab: sel ? sel.dataset.tab : '', tabShown: shows(tb), funnel: shows(tb.querySelector('svg')), dot: getComputedStyle(tb.querySelector('.num')).display !== 'none',
    list: document.querySelectorAll('#scroll .srcl .srcl-row').length, sw: document.documentElement.scrollWidth, w: innerWidth }; })()`;
for (const [w, h] of [[1024, 768], [900, 700]]) {
  await P.close().catch(() => {}); P = await openTab(B, 'about:blank', { W: w, H: h, DPR: 1, errors: errs });
  await fresh('#pl=c3a'); await ev(`atlasDo.window(-6); 1`); await sleep(400);
  await ev(`(location.hash = location.hash.replace(/&?src=[^&]*/, '') + '&src=news', 1)`); await sleep(1500);
  const click = async (sel) => { const r = await ev(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null; const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; })()`); if (!r) return false;
    for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await P.send('Input.dispatchMouseEvent', { type, x: r[0], y: r[1], button: type === 'mouseMoved' ? 'none' : 'left', clickCount: 1 }); await sleep(500); return true; };
  const a = await ev(WIDE);
  ok(`the wide layout at ${w} x ${h}: the find field only finds (the input and its key hint, no chip, no Sources pill); the place, the time range and the sources filter stand as chips under the bar, each line centred over the open map within 2 px; none meets the intro, the legend, the panel, the time strip, the map’s buttons or the maker line, and no map name is drawn under one`,
    a.field === 'INPUT SPAN.kbd' && a.pill === 0 && a.kinds === 'where,time,src' && a.labels && a.texts[2] === 'Hacker News only' && /^[A-Z][a-z]{2}( 20\d\d)? to [A-Z][a-z]{2} 20\d\d$/.test(a.texts[1]) && a.off.every((d) => Math.abs(d) <= 2) && a.inside && !a.hits.length && !a.under.length && a.sw <= w,
    { field: a.field, pill: a.pill, texts: a.texts, off: a.off, inside: a.inside, hits: a.hits, under: a.under });
  const c1 = await click('#chips [data-chip="time"]'), b1 = await ev(WIDE);
  const c2 = await click('#tab-sources'), b2 = await ev(WIDE);
  const c3 = await click('#chips [data-chip="src"]'), b3 = await ev(WIDE);
  const c4 = await click('#chips [data-chip="where"]'), b4 = await ev(WIDE);
  ok(`the wide layout at ${w} x ${h}, with a mouse: a click on the time chip takes off the range only (the place and the filter stay); the Filters tab (with its funnel and its dot) opens the sources list; a click on the sources chip takes off the filter only (the tab’s dot goes); a click on the place chip closes the place, and the row is away`,
    c1 && c2 && c3 && c4 && b1.kinds === 'where,src' && b1.focus === a.focus && b1.src === 'news'
    && b2.tab === 'sources' && b2.tabShown && b2.funnel && b2.dot && b2.list > 5 && b3.kinds === 'where' && b3.src === '' && !b3.dot && b3.focus === a.focus && b4.focus === '|' && b4.hidden && b4.kinds === '',
    [[c1, c2, c3, c4], b1.kinds, b1.range, b1.src, [b2.tab, b2.funnel, b2.dot, b2.list], [b3.kinds, b3.src, b3.dot], [b4.focus, b4.hidden]]);
}
// the wide layout when it is short or narrow (a phone on its side, a tablet) with much applied: the intro, the legend,
// the focus's tag, the time strip and the map's buttons never sit on one another, nor on a chip (the intro folds to its
// line, the legend to its key of dots or away, a tag too wide for the open map drops the range its chip names)
for (const [w, h, touch, hash, why] of [[844, 390, true, '#pl=c3a&l=p:designer', 'a place, a phrase, a time range and a filter'], [900, 700, false, '#pl=c3a&l=p:designer', 'a place, a phrase, a time range and a filter'], [1024, 768, false, '#pl=c3a', 'a place, a time range and a filter']]) {
  await P.close().catch(() => {}); P = await openTab(B, 'about:blank', { W: w, H: h, DPR: 1, errors: errs });
  if (touch) { await P.send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: true }); await P.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 }); }
  await fresh(hash); await ev(`atlasDo.window(-6); 1`); await sleep(400);
  await ev(`(location.hash = location.hash.replace(/&?src=[^&]*/, '') + '&src=news', 1)`); await sleep(1500);
  const c = await ev(`atlasDo.chrome()`), meets = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3], keys = Object.keys(c).filter((k) => k !== 'chips'), bad = [];
  for (let a = 0; a < keys.length; a++) for (let b = a + 1; b < keys.length; b++) if (meets(c[keys[a]], c[keys[b]])) bad.push(keys[a] + '/' + keys[b]);
  for (const q of c.chips) for (const k of keys) if (meets(q, c[k])) bad.push('chip/' + k);
  ok(`the wide layout at ${w} x ${h} with ${why}: the intro, the legend, the place’s tag, the time strip, the map’s buttons and the chips do not meet one another; the tag, the strip and the buttons all show`,
    !bad.length && !!c.tag && !!c.time && !!c.zoomctl && c.chips.length >= 3, { shown: keys, chips: c.chips.length, bad });
}
// the legend at the top right keeps clear of the panel's tab at the screen's edge (the panel closed) and of the open
// panel, at laptop widths and on a tablet
{ const L = [];
  for (const [w, h] of [[1024, 768], [1280, 800], [1600, 900], [900, 700]]) {
    await P.close().catch(() => {}); P = await openTab(B, 'about:blank', { W: w, H: h, DPR: 1, errors: errs }); await fresh('');
    const read = () => ev(`(() => { const R = (el) => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }, shown = (el) => el.getClientRects().length > 0 && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden';
      const lg = document.getElementById('legend'), parts = [...lg.querySelectorAll('.lg')].filter(shown), box = parts.length ? parts.map(R).reduce((a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])]) : null;
      const tab = document.getElementById('panel-tab'), pn = document.getElementById('panel');
      return { legend: shown(lg) ? box : null, fold: lg.dataset.fold || '0', tab: shown(tab) ? R(tab) : null, panel: shown(pn) && document.body.classList.contains('panel-on') ? R(pn) : null }; })()`);
    const open = await read();
    await ev(`document.getElementById('panel-close').click(); 1`); await sleep(700);
    const closed = await read();
    await ev(`document.getElementById('panel-tab').click(); 1`); await sleep(700);
    const again = await read();
    const apart = (a, b) => !a || !b || a[2] + 4 <= b[0] || b[2] + 4 <= a[0] || a[3] + 4 <= b[1] || b[3] + 4 <= a[1];
    L.push({ w, h, ok: !!closed.legend && !!closed.tab && apart(closed.legend, closed.tab) && !!open.panel && apart(open.legend, open.panel) && !!again.panel && apart(again.legend, again.panel) && (w < 1200 || (!!open.legend && open.fold === '0')),
      closed: { legend: closed.legend && closed.legend.map(Math.round), fold: closed.fold, tab: closed.tab && closed.tab.map(Math.round) }, open: { legend: open.legend && open.legend.map(Math.round), fold: open.fold, panel: open.panel && open.panel.map(Math.round) } });
  }
  ok('the legend keeps 4 px or more clear of the panel’s tab when the panel is closed (the legend shows then) and of the open panel, at 1024 x 768, 1280 x 800, 1600 x 900 and 900 x 700; at 1280 and wider it shows whole with the panel open', L.every((q) => q.ok), L); }
const res = { passed: out.filter((o) => o.pass).length, steps: out, errors: errs };
fs.writeFileSync(path.join(here, 'phone.json'), JSON.stringify(res, null, 1));
console.log(`phone: ${res.passed} of ${out.length} pass; page errors: ${errs.length}`);
await P.close().catch(() => {}); B.close(); process.exit(res.passed === out.length && !errs.length ? 0 : 1);
