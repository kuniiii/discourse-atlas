// Boots a built page without a browser and walks it: every tab, every place, themes, spots, boxes, the sources filter,
// the time ranges, find. It fails on a script error, a missing file, a request to another host, or "undefined" or "NaN"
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
  return { ...P, out };
}

const dir = args[0], o = args.includes('--phone') ? { W: 390, H: 844, coarse: true } : {}, other = opt('--same');
if (!dir) { console.error('boot.mjs SITE_DIR'); process.exit(2); }
const R = await walk(dir, o), bad = R.errors.slice(0, 5);
if (!R.ready) bad.push('the page did not start');
for (const s of R.out) for (const t of s.slice(1)) { const seen = t.replace(/<[^>]+>/g, ' '), m = /\b(undefined|NaN|\[object \w+\])\b/.exec(seen) || /\{(works|from|to|side|Side|a|b|count|group|series|title)\}/.exec(seen); if (m) bad.push(`${s[0]} says ${m[0]}: ...${seen.slice(Math.max(0, m.index - 40), m.index + 40)}...`); }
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
