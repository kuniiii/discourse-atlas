// Boots a built page without a browser and walks it: every tab, every place, themes, spots, boxes, the sources filter,
// the time ranges, find; on a map with a graph what things are connected to, and in an area with previews the Preview tab.
// It fails on a script error, a missing file, a request to another host, or "undefined" or "NaN"
// on the page. The map's drawing is stubbed (no WebGL here), so it says nothing about how the map looks.
//
//   JSDOM_AT=DIR node atlas-v4/checks/boot.mjs SITE_DIR [--phone] [--out FILE]
//   JSDOM_AT=DIR node atlas-v4/checks/boot.mjs SITE_DIR --same OTHER_DIR      do two builds show the same words?
//
// JSDOM_AT is any folder whose node_modules holds jsdom (it is not a dependency of this repository).
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const args = process.argv.slice(2), opt = (k) => (args.includes(k) ? args[args.indexOf(k) + 1] : null);
let jsdom;
try { jsdom = createRequire(path.join(path.resolve(process.env.JSDOM_AT || '.'), 'package.json'))('jsdom'); }
catch (e) { console.error('boot.mjs needs jsdom: JSDOM_AT=<a folder whose node_modules has it>'); process.exit(2); }
const { JSDOM, VirtualConsole } = jsdom, sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function boot(dir, { W = 1280, H = 800, coarse = false, hash = '' } = {}) {
  const errors = [], fetched = [], vc = new VirtualConsole();
  process.on('unhandledRejection', (e) => errors.push(String((e && e.stack) || e)));
  vc.on('jsdomError', (e) => { if (!/Not implemented|Could not parse CSS/.test(String(e.message))) errors.push(String((e.detail && e.detail.stack) || e.message)); });
  const text2d = (t) => ({ width: String(t).length * 6, actualBoundingBoxAscent: 8, actualBoundingBoxDescent: 2, actualBoundingBoxLeft: 0, actualBoundingBoxRight: String(t).length * 6, fontBoundingBoxAscent: 9, fontBoundingBoxDescent: 3 });
  const pixels = (w, h) => ({ data: new Uint8ClampedArray(4 * w * h), width: w, height: h });
  const any = (own, rest) => new Proxy(own, { get: (t, k) => (k in t ? t[k] : typeof k === 'string' ? rest(k) : undefined), set: (t, k, v) => { t[k] = v; return true; } });
  const c2d = () => any({ measureText: text2d, getImageData: (x, y, w, h) => pixels(w, h), createImageData: pixels, createLinearGradient: () => ({ addColorStop() {} }) }, () => () => {});
  const gl = () => any({ getShaderParameter: () => true, getProgramParameter: (p, k) => (k === 'ACTIVE_UNIFORMS' ? 0 : true), getExtension: () => null, getParameter: () => 8192, getAttribLocation: () => 0, isContextLost: () => false }, (k) => (/^[A-Z0-9_]+$/.test(k) ? k : () => ({})));
  const dom = new JSDOM(fs.readFileSync(path.join(dir, 'index.html'), 'utf8'), { url: 'http://page.test/some/deep/folder/index.html' + hash, runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc, beforeParse(w) {
    Object.assign(w, { innerWidth: W, innerHeight: H, devicePixelRatio: 1, Path2D: class { moveTo() {} lineTo() {} closePath() {} arc() {} rect() {} }, ResizeObserver: class { observe() {} unobserve() {} disconnect() {} }, PointerEvent: w.PointerEvent || w.MouseEvent });
    w.HTMLCanvasElement.prototype.getContext = function (k) { return /webgl/.test(k) ? (this._gl ||= gl()) : (this._2d ||= c2d()); };
    w.HTMLElement.prototype.scrollIntoView = () => {};
    w.fetch = async (u) => { fetched.push(String(u)); const f = path.join(dir, String(u).split('?')[0]); if (/^([a-z]+:|\/)/i.test(u) || !fs.existsSync(f)) return { ok: false, status: 404, json: async () => { throw new Error('404'); } }; return { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(f, 'utf8')) }; };
    w.matchMedia = (q) => ({ matches: /max-width: (\d+)px/.test(q) ? W <= +q.match(/max-width: (\d+)px/)[1] : /reduced-motion/.test(q) ? true : /pointer: coarse/.test(q) ? coarse : false, addEventListener() {}, removeEventListener() {} });
    Object.defineProperty(w.document, 'fonts', { value: { load: async () => [], ready: Promise.resolve() } });
    const size = (el) => (['map', 'gl', 'ov'].includes(el.id) || /^(BODY|HTML)$/.test(el.tagName) ? [W, H - 56] : { panel: [372, 600], time: [500, 64], tl: [500, 40] }[el.id] || [100, 24]);
    for (const [k, j] of [['offsetWidth', 0], ['clientWidth', 0], ['scrollWidth', 0], ['offsetHeight', 1], ['clientHeight', 1], ['scrollHeight', 1]]) Object.defineProperty(w.HTMLElement.prototype, k, { get() { return size(this)[j]; }, configurable: true });
    w.Element.prototype.getBoundingClientRect = function () { const [a, b] = size(this), x = this.id === 'panel' ? W - 384 : 0, y = ['map', 'gl'].includes(this.id) ? 56 : 0; return { left: x, top: y, width: a, height: b, right: x + a, bottom: y + b, x, y }; };
  } });
  const t0 = Date.now();
  while (!dom.window.atlasReady && !errors.length && Date.now() - t0 < 60000) await sleep(50);
  dirs.set(dom.window, dir); dom.window.__first = fetched.slice(); { const t = dom.window.document.querySelector('.tab[aria-selected="true"]'); dom.window.__start = t && t.dataset.tab; }
  return { w: dom.window, errors, fetched, ready: !!dom.window.atlasReady };
}

async function walk(dir, o) {
  const P = await boot(dir, o), out = [], { w } = P;
  if (!P.ready) return { ...P, out };
  const $ = (s) => w.document.querySelector(s), api = w.atlasApi, D = api.data;
  /* the page's parts as they stand: the panel, the chips, the key, the intro, the strip, the card (the line at the bottom follows the map's flights, so it is left out) */
  const snap = async (name, ms = 40) => { await sleep(ms); out.push([name, ...['#panel', '#chips', '#legend', '#intro', '#time', '.pin-card', '.tip'].map((s) => ($(s) || {}).outerHTML || '')]); };
  out.push(['title', w.document.title, $('#attrib').outerHTML]);
  out.push(['start', $('#entry') ? $('#entry').textContent : '']);
  for (const t of ['about', 'focus', 'sources']) { api.openTab(t); await snap('tab ' + t); }
  for (const c of D.clusters) { api.openPlace('c', c.id); await snap('place ' + c.id, c.id % 20 ? 5 : 400); if (c.id % 8 === 0 && $('#fx-all')) { $('#fx-all').click(); await snap('all of place ' + c.id); } }
  for (const r of D.regions) { api.openPlace('r', r.id); await snap('region ' + r.id, 5); }
  for (const k of D.currents) { api.setFocus('|k' + k.id); await snap('theme ' + k.id, 5); }
  for (let j = 0; j < D.terms.length; j += Math.ceil(D.terms.length / 25)) { api.setFocus('s' + j + '|'); await snap('spot ' + j, 5); api.setFocus('|p' + D.terms[j][0]); await snap('phrase ' + j, 5); }
  for (const B of [[0.3, 0.3, 0.6, 0.6], [0, 0, 1, 1], [0.95, 0, 1, 0.05]]) { api.setBox(B); await snap('box ' + B); }
  for (let i = 0; i < D.items.id.length; i += Math.ceil(D.items.id.length / 25)) { api.pick(D.items.id[i]); await snap('work ' + i, 5); }
  api.setFocus('c0|'); for (const b of [...w.document.querySelectorAll('#presets button')]) { b.click(); await snap('time ' + b.textContent); }
  w.document.querySelector('#presets button').click(); api.setFocus('|'); api.openTab('sources');
  for (let k = 1; k < w.document.querySelectorAll('.srcp').length; k++) { w.document.querySelectorAll('.srcp')[k].click(); await snap('preset ' + k); }
  for (let k = 0; k < Math.min(12, w.document.querySelectorAll('.srcl input').length); k++) { w.document.querySelector('.srcp').click(); w.document.querySelectorAll('.srcl input')[k].click(); api.openTab('focus'); await snap('source ' + k); api.openTab('sources'); }
  for (const q of ['', 'a', 'the', D.clusters[0].name.slice(0, 5)]) out.push(['find ' + q, JSON.stringify(api.find(q))]);
  w.document.querySelector('.srcp') && w.document.querySelector('.srcp').click(); api.pick(-1);
  const bad = [...(await graphWalk(P, snap)), ...(await previewWalk(P, snap, o))];
  return { ...P, out, bad };
}

/* a map with a graph (src/graph.js): nothing drawn until something is picked; a phrase and a named thing open with what
   they are connected to; a work has its links; the switch; the find field */
async function graphWalk({ w, fetched }, snap) {
  const $ = (s) => w.document.querySelector(s), $$ = (s) => [...w.document.querySelectorAll(s)], api = w.atlasApi, bad = [], ok = (is, what) => { if (!is) bad.push('graph: ' + what); };
  const built = /const BUILD = \{[^\n]*"graph":true/.test(fs.readFileSync(path.join(dirOf(w), 'index.html'), 'utf8'));   // a page made without one leaves the file beside it alone
  if (!api.graph || !built || !fs.existsSync(path.join(dirOf(w), 'graph.v1.json'))) { ok(!fetched.includes('graph.v1.json'), 'no graph file, yet the page asks for one'); return bad; }
  const G = JSON.parse(fs.readFileSync(path.join(dirOf(w), 'graph.v1.json'))), H = G.nodes, deg = H.id.map(() => 0), seen = new Set();
  H.id = H.id.map((x, k) => x || 'p:' + H.p[k]);
  for (const [a, b] of G.e) { deg[a]++; deg[b]++; }
  let lined = 0;
  ok(w.__first && !w.__first.includes('graph.v1.json'), 'the first visit fetched the graph');
  ok(await api.graph.ready(), 'the graph did not load');
  ok(api.graph.ids().length === H.id.length, 'it has ' + api.graph.ids().length + ' names, the file ' + H.id.length);
  api.setFocus('|'); await snap('graph: nothing picked'); ok(!api.graph.lines().length, 'lines with nothing picked');
  const most = (f) => H.id.map((_, k) => k).filter(f).sort((a, b) => deg[b] - deg[a]).slice(0, 8);
  for (const k of [...most((x) => H.p[x] >= 0), ...most((x) => H.p[x] < 0)]) {
    api.graph.open(H.id[k]); await snap('graph: ' + H.name[k], 60);
    ok(api.focus().key === (H.p[k] >= 0 ? '|p' + H.p[k] : '|e' + H.id[k]), H.name[k] + ' did not open: ' + api.focus().key);
    if (H.p[k] < 0) { const m = new Set(); G.m.forEach((xs, i) => { if (xs && xs.includes(k)) m.add(i); }); ok(api.focus().n > 0 && api.focus().n <= m.size, H.name[k] + ': ' + api.focus().n + ' works lit, its mentions hold ' + m.size); }
    if (!deg[k]) continue;
    ok($('#fx-links') && $$('#fx-links-list li').length, H.name[k] + ': no list of what it is connected to');
    lined += api.graph.lines().length > 0 ? 1 : 0;   // none where all it goes with sits at its own place
    seen.add(k);
  }
  ok(lined >= 0.5 * seen.size, 'lines for only ' + lined + ' of ' + seen.size);
  if (seen.size) {
    const b = $('#fx-links .lines-btn'); b.click(); await snap('graph: lines hidden', 60); ok(!api.graph.lines().length && /Show/.test(b.textContent), 'the switch did not hide the lines');
    b.click(); await snap('graph: lines back', 60); ok(api.graph.lines().length, 'the switch did not bring the lines back');
    const to = $('#fx-links-list .vp-name'), was = api.focus().key; to.click(); await snap('graph: a connection opened', 60); ok(api.focus().key !== was, 'a connection did not open');
  }
  const thing = H.id.map((_, k) => k).filter((k) => H.p[k] < 0).sort((a, b) => H.n[b] - H.n[a])[0];
  if (thing != null) { const r = api.find(H.name[thing]); ok(r.some((x) => x.lit === 'e:' + H.id[thing]), 'the find field does not find ' + H.name[thing]); ok(!api.find('').some((x) => x.kind === 'Thing'), 'the empty find field lists every thing'); }
  api.setFocus('|');
  let lw = 0; const D = api.data, linked = [...new Set(G.r.map((x) => x[0]))].slice(0, 12);
  for (const i of linked) { api.flyToWorks([D.items.id[i]]); api.pick(D.items.id[i]); await snap('graph: work ' + i, 60); lw += api.graph.lines().length > 0 ? 1 : 0; ok($('#card .rr-grp') || $('#fx-pin-refs .rr-grp') || $('#pv-refs'), 'work ' + D.items.id[i] + ' does not say what it is linked with'); }
  ok(lw >= 0.8 * linked.length, 'lines for only ' + lw + ' of ' + linked.length + ' works with links');
  const named = G.m.findIndex((x) => x && x.length); if (named >= 0) { api.pick(D.items.id[named]); await snap('graph: names'); ok($$('#card-names .nm').length || $$('.names .chip').length, 'a work that names things has no names line'); }
  api.pick(-1); api.setFocus('|'); await snap('graph: let go'); ok(!api.graph.lines().length, 'lines stay when all is let go');
  if (thing != null) { w.location.hash = '#l=' + encodeURIComponent('e:' + H.id[thing]) + '&t=focus'; await snap('graph: an address', 200); ok(api.focus().key === '|e' + H.id[thing], 'an address with a named thing does not open it'); api.setFocus('|'); }
  return bad;
}

/* an area with previews (src/preview.js): the tab is first and open; a work shows its text, as text; next and previous;
   what was read keeps its place */
async function previewWalk({ w, fetched }, snap, o) {
  const $ = (s) => w.document.querySelector(s), $$ = (s) => [...w.document.querySelectorAll(s)], api = w.atlasApi, D = api.data, bad = [], ok = (is, what) => { if (!is) bad.push('preview: ' + what); };
  if (!D.meta.page || !D.meta.page.preview) { ok(!$('#tab-preview'), 'a Preview tab where none was asked for'); return bad; }
  const dir = dirOf(w), K = D.meta.page.preview, text = (i) => { const f = path.join(dir, 'preview', Math.floor(i / K.per) + '.json'); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f))[D.items.id[i]] : null; };
  ok($$('.tab').map((x) => x.textContent.trim().split(' ')[0]).join() === 'Preview,Focus,About,Filters', 'the tabs are ' + $$('.tab').map((x) => x.textContent.trim()));
  ok(w.__start === 'preview', 'a visit starts on ' + w.__start);
  ok(!w.__first.some((x) => x.startsWith('preview/')), 'the first visit fetched previews');
  api.openTab('preview'); await snap('preview: newest'); ok($$('.pv-new button').length > 0, 'no newest list');
  $('.pv-new button').click(); await snap('preview: the first', 120); const first = $('.pv').dataset.id; ok($('#pv-next') && !$('.pin-card'), 'no bar, or a card on the map as well');
  $('#pv-next').click(); await snap('preview: next', 60); ok($('.pv').dataset.id !== first, 'next did not move');
  const sc = $('#scroll'); sc.scrollTop = 240; sc.dispatchEvent(new w.Event('scroll')); const here = $('.pv').dataset.id;
  w.document.body.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true })); await snap('preview: left', 60); ok($('.pv').dataset.id === first && sc.scrollTop === 0, 'the left arrow did not go back to the start of the first');
  w.document.body.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true })); await snap('preview: right', 60); ok($('.pv').dataset.id === here && sc.scrollTop === 240, 'the place in the text was not kept: ' + sc.scrollTop);
  let n = 0;
  for (let i = 0; i < D.items.id.length && n < 14; i += Math.ceil(D.items.id.length / 40)) {
    const P = text(i); api.pick(D.items.id[i]); await snap('preview: work ' + i, 60); n++;
    const el = $('.pv-text'); ok(el && $('#tab-preview').getAttribute('aria-selected') === 'true', 'work ' + i + ' is not on the Preview tab');
    ok(!P || el.textContent.trim().length > 0, 'work ' + i + ' has a text and shows none');
    ok(!el.querySelector('script, img, iframe, style, object, embed, form, input') && ![...$('.pv').querySelectorAll('*')].some((x) => [...x.attributes].some((a) => /^on/i.test(a.name) || /^\s*javascript:/i.test(a.value))), 'work ' + i + ': something in its text came out as markup');
    ok($$('#pv-near li').length > 0, 'work ' + i + ' has no nearest');
  }
  if (!o.coarse) {   // pointing at a dot: shown, not kept
    api.pick(-1); await snap('preview: let go'); const v = api.view(), i = D.items.x.findIndex((x, k) => { const X = v.ox + (x / 1e4 - v.cx) * v.s0 * v.k, Y = v.oy + (D.items.y[k] / 1e4 - v.cy) * v.s0 * v.k; return X > v.ins.l + 300 && X < v.W - v.ins.r - 300 && Y > v.ins.t + 100 && Y < v.H - v.ins.b - 100; });
    api.flyToWorks([D.items.id[i]]); await sleep(500); const u = api.view(), e = new w.MouseEvent('pointermove', { bubbles: true, clientX: u.ox + (D.items.x[i] / 1e4 - u.cx) * u.s0 * u.k, clientY: 56 + u.oy + (D.items.y[i] / 1e4 - u.cy) * u.s0 * u.k });
    Object.defineProperty(e, 'pointerType', { value: 'mouse' }); $('#gl').dispatchEvent(e); await snap('preview: pointed at', 400);
    ok($('.pv') && !new w.URLSearchParams(w.location.hash.slice(1)).get('it'), 'pointing at a dot does not show it');
    const keep = $('.pv') && $('.pv').dataset.id; api.openTab('focus'); await snap('preview: another tab'); api.openTab('preview'); await snap('preview: and back'); ok($('.pv') && $('.pv').dataset.id === keep, 'another tab lost the work');
    w.document.body.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await snap('preview: Esc'); ok($$('.pv-new button').length > 0, 'Esc does not go back to the newest');
  }
  const t = D.terms[0]; api.setFocus('|p' + t[0]); await snap('preview: a phrase'); ok($('#tab-focus').getAttribute('aria-selected') === 'true', 'a phrase does not open the Focus tab');
  api.setFocus('|'); await snap('preview: and left'); ok($('#tab-preview').getAttribute('aria-selected') === 'true', 'leaving a focus does not come back to Preview');
  ok(!fetched.some((u) => /^preview\//.test(u) && !fs.existsSync(path.join(dir, u))), 'it asked for a preview file that is not there');
  return bad;
}
const dirs = new Map(), dirOf = (w) => dirs.get(w);

const dir = args[0], o = args.includes('--phone') ? { W: 390, H: 844, coarse: true } : {}, other = opt('--same');
if (!dir) { console.error('boot.mjs SITE_DIR'); process.exit(2); }
const R = await walk(dir, o), bad = R.errors.slice(0, 5);
if (!R.ready) bad.push('the page did not start');
bad.push(...(R.bad || []));
for (const s of R.out) for (const t of s.slice(1)) { const seen = t.replace(/<div class="pv-text">[\s\S]*?<\/div><\/article>/g, ' ').replace(/<div class="pv-text">[\s\S]*?<\/article>/g, ' ').replace(/<[^>]+>/g, ' '), m = /\b(undefined|NaN|\[object \w+\])\b/.exec(seen) || /\{(works|from|to|side|Side|a|b|count|group|series|title)\}/.exec(seen); if (m) bad.push(`${s[0]} says ${m[0]}: ...${seen.slice(Math.max(0, m.index - 40), m.index + 40)}...`); }
for (const u of R.fetched) if (/^([a-z]+:|\/)/i.test(u)) bad.push('asks another address: ' + u);
if (opt('--out')) fs.writeFileSync(opt('--out'), JSON.stringify(R.out));
if (other) {
  const Q = await walk(other, o);
  let n = Q.out.length !== R.out.length ? 1 : 0;
  R.out.forEach((s, i) => s.forEach((t, j) => { if (Q.out[i] && t !== Q.out[i][j] && n++ < 5) { let k = 0; while (t[k] === Q.out[i][j][k]) k++; bad.push(`${s[0]}: ${JSON.stringify(t.slice(Math.max(0, k - 40), k + 80))} against ${JSON.stringify(Q.out[i][j].slice(Math.max(0, k - 40), k + 80))}`); } }));
}
console.log(`${dir}: ${R.out.length} steps${other ? ', the same as ' + other : ''}; asked for ${R.fetched.join(', ')}; ${bad.length ? bad.length + ' problems' : 'no problems'}`);
for (const b of bad) console.log('  ' + b);
process.exit(bad.length ? 1 : 0);
