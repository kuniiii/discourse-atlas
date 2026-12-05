// The map's poster (INTENT-AND-PLAN 3.8: first paint): the whole map's first frame as the page draws it, read from its
// own canvas (no screenshot) at 1280 x 800 and cut to the map's square, so the shell can show it before the data is in.
//   node scripts/launch/poster.mjs --url BASE     (BASE serves atlas-v4/; writes atlas-v4/poster.webp)
// Writes atlas-v4/poster.json too: where the image sits, in units of the map's square. The page places the poster over
// the same square (src/poster.js) and fades it out under the first real frame.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { ROOT } from './atlas_node.mjs';
const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const BASE = opt('--url', 'http://localhost:8000/'), S = (process.env.ATLAS_SESSION || 'v4') + '-poster', SIZE = +opt('--size', '720');
const ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 180000 });
const js = (code) => { const j = JSON.parse(execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 180000 })); if (j.success === false) throw new Error(j.error); const r = j.data && 'result' in j.data ? j.data.result : j.data; return typeof r === 'string' ? JSON.parse(r) : r; };
try { ab('close'); } catch (e) { /* none */ }
execFileSync('sleep', ['2']);
for (let k = 0; ; k++) { try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; execFileSync('sleep', ['3']); } }
ab('set', 'viewport', '1280', '800');
ab('open', BASE + 'index.test.html?poster=' + Date.now() + '#in=0');
const r = js(`(async () => { for (let k = 0; k < 400 && !window.atlasReady; k++) await new Promise((res) => setTimeout(res, 50));
  await new Promise((res) => setTimeout(res, 1500));
  const v = atlasApi.view(), glc = document.getElementById('gl'), dpr = glc.width / glc.clientWidth;
  const img = new Image(); img.src = atlasDo.jpg(0.95); await img.decode();
  // the map's square and a margin round it (words reach past the square), as far as the canvas goes
  const sq = { x: v.ox - v.s0 / 2, y: v.oy - v.s0 / 2, w: v.s0 }, m = 0.14 * v.s0;
  const x0 = Math.max(0, sq.x - m), y0 = Math.max(0, sq.y - m), x1 = Math.min(glc.clientWidth, sq.x + sq.w + m), y1 = Math.min(glc.clientHeight, sq.y + sq.w + m);
  const cw = Math.round(${SIZE} * (x1 - x0) / sq.w), ch = Math.round(${SIZE} * (y1 - y0) / sq.w);
  const c = document.createElement('canvas'); c.width = cw; c.height = ch;
  c.getContext('2d').drawImage(img, x0 * dpr, y0 * dpr, (x1 - x0) * dpr, (y1 - y0) * dpr, 0, 0, cw, ch);
  // where the image sits, in units of the map's square from its top left corner
  const at = { x: (x0 - sq.x) / sq.w, y: (y0 - sq.y) / sq.w, w: (x1 - x0) / sq.w, h: (y1 - y0) / sq.w };
  return JSON.stringify({ webp: c.toDataURL('image/webp', 0.8), s0: v.s0, dpr, at }); })()`);
try { ab('close'); } catch (e) { /* gone */ }
const out = path.join(ROOT, 'atlas-v4', 'poster.webp');
fs.writeFileSync(out, Buffer.from(r.webp.split(',')[1], 'base64'));
const round = (x) => Math.round(x * 1e4) / 1e4;
fs.writeFileSync(path.join(ROOT, 'atlas-v4', 'poster.json'), JSON.stringify({ file: 'poster.webp', at: { x: round(r.at.x), y: round(r.at.y), w: round(r.at.w), h: round(r.at.h) }, made: 'scripts/launch/poster.mjs, 1280 x 800, the whole map' }, null, 1) + '\n');
console.log(out, (fs.statSync(out).size / 1e3).toFixed(0) + ' kB', 'from a square of ' + Math.round(r.s0) + ' px at dpr ' + r.dpr, JSON.stringify(r.at));
