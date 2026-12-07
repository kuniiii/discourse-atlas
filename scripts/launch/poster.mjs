// The map's poster (for the first paint): the whole map's first frame as the page draws it, read from its
// own canvas (no screenshot) at 1280 x 800 and cut to the map's square, so the shell can show it before the data is in.
//   node scripts/launch/poster.mjs --url BASE [--cdp PORT]   (BASE serves atlas-v4/; writes atlas-v4/poster.webp)
// With --cdp it uses the Chrome at that debugging port at 2 px per px (sharper words on the share card), else an
// agent-browser session at the browser's own scale.
// Writes atlas-v4/poster.json too: where the image sits, in units of the map's square. The page places the poster over
// the same square (src/poster.js) and fades it out under the first real frame.
// From the same frame, atlas-v4/og-map.webp: the map cut to what it draws on (the paper round it trimmed), at 2 px per
// px, for the home share card (scripts/launch/og.py sets the title beside it).
// poster.json records a hash of each input of the first frame and of the two pictures: scripts/launch/check_poster.mjs
// fails when an input changed after the pictures were taken. Run build.py after this, so the page has the new poster.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { ROOT } from './atlas_node.mjs';
import { INPUTS, PICTURES, hashes } from './check_poster.mjs';
const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const BASE = opt('--url', 'http://localhost:8000/'), S = (process.env.ATLAS_SESSION || 'v4') + '-poster', SIZE = +opt('--size', '720');
const CDP = opt('--cdp', '');
const ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 180000 });
const js = (code) => { const j = JSON.parse(execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 180000 })); if (j.success === false) throw new Error(j.error); const r = j.data && 'result' in j.data ? j.data.result : j.data; return typeof r === 'string' ? JSON.parse(r) : r; };
const URL_ = BASE + 'index.test.html?poster=' + Date.now() + '#in=0';
let tab = null, B = null;
if (CDP) {
  const { connect, openTab } = await import('../../atlas-v4/checks/cdp.mjs');
  B = await connect(+CDP); tab = await openTab(B, URL_, { W: 1280, H: 800, DPR: 2 });
} else {
  try { ab('close'); } catch (e) { /* none */ }
  execFileSync('sleep', ['2']);
  for (let k = 0; ; k++) { try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; execFileSync('sleep', ['3']); } }
  ab('set', 'viewport', '1280', '800');
  ab('open', URL_);
}
const run = async (code) => (tab ? JSON.parse(await tab.ev(code)) : js(code));
let r;
try { r = await run(`(async () => { for (let k = 0; k < 400 && !window.atlasReady; k++) await new Promise((res) => setTimeout(res, 50));
  await new Promise((res) => setTimeout(res, 1500));
  const v = atlasApi.view(), glc = document.getElementById('gl'), dpr = glc.width / glc.clientWidth;
  const img = new Image(); img.src = atlasDo.jpg(1); await img.decode();
  // the map's square and a margin round it (words reach past the square), as far as the canvas goes
  const sq = { x: v.ox - v.s0 / 2, y: v.oy - v.s0 / 2, w: v.s0 }, m = 0.14 * v.s0;
  const x0 = Math.max(0, sq.x - m), y0 = Math.max(0, sq.y - m), x1 = Math.min(glc.clientWidth, sq.x + sq.w + m), y1 = Math.min(glc.clientHeight, sq.y + sq.w + m);
  const cw = Math.round(${SIZE} * (x1 - x0) / sq.w), ch = Math.round(${SIZE} * (y1 - y0) / sq.w);
  const c = document.createElement('canvas'); c.width = cw; c.height = ch;
  c.getContext('2d').drawImage(img, x0 * dpr, y0 * dpr, (x1 - x0) * dpr, (y1 - y0) * dpr, 0, 0, cw, ch);
  // where the image sits, in units of the map's square from its top left corner
  const at = { x: (x0 - sq.x) / sq.w, y: (y0 - sq.y) / sq.w, w: (x1 - x0) / sq.w, h: (y1 - y0) / sq.w };
  // the share card's map: the whole frame trimmed to what differs from the paper (contours, fog, words), plus a margin
  const F = document.createElement('canvas'); F.width = img.width; F.height = img.height;
  const fx = F.getContext('2d', { willReadFrequently: true }); fx.drawImage(img, 0, 0);
  const px = fx.getImageData(0, 0, F.width, F.height).data, pa = [0xEE, 0xEA, 0xE0];
  let bx0 = F.width, by0 = F.height, bx1 = -1, by1 = -1;
  for (let y = 0; y < F.height; y += 2) for (let x = 0; x < F.width; x += 2) {
    const o = 4 * (y * F.width + x);
    if (Math.abs(px[o] - pa[0]) + Math.abs(px[o + 1] - pa[1]) + Math.abs(px[o + 2] - pa[2]) > 24) { if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y; }
  }
  const mg = Math.round(10 * dpr);
  bx0 = Math.max(0, bx0 - mg); by0 = Math.max(0, by0 - mg); bx1 = Math.min(F.width, bx1 + mg); by1 = Math.min(F.height, by1 + mg);
  const o = document.createElement('canvas'); o.width = bx1 - bx0; o.height = by1 - by0;
  o.getContext('2d').drawImage(F, bx0, by0, o.width, o.height, 0, 0, o.width, o.height);
  return JSON.stringify({ webp: c.toDataURL('image/webp', 0.8), og: o.toDataURL('image/webp', 0.92), ogSize: [o.width, o.height], s0: v.s0, dpr, at }); })()`);
} finally { if (tab) { await tab.close(); B.close(); } else { try { ab('close'); } catch (e) { /* gone */ } } }
const out = path.join(ROOT, 'atlas-v4', 'poster.webp');
fs.writeFileSync(out, Buffer.from(r.webp.split(',')[1], 'base64'));
const ogOut = path.join(ROOT, 'atlas-v4', 'og-map.webp');
fs.writeFileSync(ogOut, Buffer.from(r.og.split(',')[1], 'base64'));
const round = (x) => Math.round(x * 1e4) / 1e4;
fs.writeFileSync(path.join(ROOT, 'atlas-v4', 'poster.json'), JSON.stringify({ file: 'poster.webp', at: { x: round(r.at.x), y: round(r.at.y), w: round(r.at.w), h: round(r.at.h) }, made: 'scripts/launch/poster.mjs, 1280 x 800, the whole map',
  og: { file: 'og-map.webp', px: r.ogSize, dpr: r.dpr }, inputs: hashes(INPUTS), pictures: hashes(PICTURES) }, null, 1) + '\n');
console.log(out, (fs.statSync(out).size / 1e3).toFixed(0) + ' kB', 'from a square of ' + Math.round(r.s0) + ' px at dpr ' + r.dpr, JSON.stringify(r.at));
console.log(ogOut, (fs.statSync(ogOut).size / 1e3).toFixed(0) + ' kB', r.ogSize.join(' x '));
