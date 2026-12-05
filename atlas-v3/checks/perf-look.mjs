// Does the map still look the same? (4 Dec 2026)
// The page: --url, or ATLAS_BASE_URL, or atlas-v3/ served on 127.0.0.1 (checks/base.mjs).
//   node atlas-v3/checks/perf-look.mjs --save NAME        read the canvas at 6 fixed views into checks/perf/look/NAME/
//   node atlas-v3/checks/perf-look.mjs --compare NAME     read them again and compare with NAME, pixel by pixel
// A fresh headless Chrome at 1280 x 800 (agent-browser session p-look), one fresh load per view, the canvas read with
// toDataURL (no screenshot budget). The compare counts pixels that differ by more than 8 levels in any channel and
// by more than 40, the mean difference, and writes diff-<view>.png (differing pixels in red on a faded map).
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { pageBase } from './base.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const SAVE = arg('--save', ''), CMP = arg('--compare', '');
const { base: BASE } = await pageBase();
const PETER = '#c=7b&w=2025-01.2026-11&l=p%3Avisualization&s=none&b=none&z=1.000,0.5233,0.3845&t=focus&pl=r9&in=0';
const VIEWS = [
  { id: '1-whole', hash: '#in=0' },
  { id: '2-k2.5', hash: '#in=0', do: 'atlasDo.view(2.5, 0.5, 0.42)' },
  { id: '3-k7-dots', hash: '#in=0', do: 'atlasDo.view(7, 0.45, 0.5)' },
  { id: '4-peter', hash: PETER },
  { id: '5-peter-k3', hash: PETER, do: 'atlasDo.view(3, 0.52, 0.39)' },
  { id: '6-region-k4', hash: '#in=0&pl=r1', do: 'atlasDo.view(4, 0.5, 0.5)' },
];
const S = 'p-look';
const ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 });
const js = (code) => { const j = JSON.parse(execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 })); if (j.success === false) throw new Error(j.error); const r = j.data && 'result' in j.data ? j.data.result : j.data; return typeof r === 'string' && r[0] === '{' ? JSON.parse(r) : r; };
try { ab('close'); } catch (e) { /* none */ }
for (let k = 0; ; k++) { execFileSync('sleep', ['1.5']); try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; } }
ab('set', 'viewport', '1280', '800');
const dir = path.join(here, 'perf', 'look', SAVE || CMP + '-now');
fs.mkdirSync(dir, { recursive: true });
const rows = [];
for (const v of VIEWS) {
  ab('open', BASE + '?look=' + v.id + '-' + Date.now() + v.hash);
  const png = js(`(async () => { for (let k = 0; k < 100 && !window.atlasDo; k++) await new Promise((r) => setTimeout(r, 100));
    await document.fonts.ready; await new Promise((r) => setTimeout(r, 900)); ${v.do || ''}; await new Promise((r) => setTimeout(r, 900));
    atlasDo.view(atlasState().view.k); await new Promise((r) => setTimeout(r, 300));
    const cv = [...document.querySelectorAll('canvas')].sort((a, b) => b.width * b.height - a.width * a.height)[0]; return cv.toDataURL('image/png'); })()`);
  fs.writeFileSync(path.join(dir, v.id + '.png'), Buffer.from(png.split(',')[1], 'base64'));
  if (CMP) {
    const ref = 'data:image/png;base64,' + fs.readFileSync(path.join(here, 'perf', 'look', CMP, v.id + '.png')).toString('base64');
    const r = js(`(async () => { const load = (u) => new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.src = u; });
      const [a, b] = await Promise.all([load(${JSON.stringify(ref)}), load(${JSON.stringify(png)})]);
      const W = a.width, H = a.height, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const c = cv.getContext('2d', { willReadFrequently: true });
      c.drawImage(a, 0, 0); const A = c.getImageData(0, 0, W, H).data; c.clearRect(0, 0, W, H); c.drawImage(b, 0, 0); const B = c.getImageData(0, 0, W, H).data;
      const out = c.createImageData(W, H), O = out.data; let n8 = 0, n40 = 0, sum = 0, mx = 0;
      for (let i = 0; i < A.length; i += 4) { const d = Math.max(Math.abs(A[i] - B[i]), Math.abs(A[i + 1] - B[i + 1]), Math.abs(A[i + 2] - B[i + 2])); sum += d; if (d > mx) mx = d; if (d > 8) n8++; if (d > 40) n40++;
        const g = 255 - (255 - (A[i] + A[i + 1] + A[i + 2]) / 3) * 0.25; if (d > 8) { O[i] = 220; O[i + 1] = d > 40 ? 0 : 140; O[i + 2] = d > 40 ? 0 : 140; } else { O[i] = O[i + 1] = O[i + 2] = g; } O[i + 3] = 255; }
      c.putImageData(out, 0, 0);
      return JSON.stringify({ px: W * H, over8: n8, over40: n40, mean: +(sum / (W * H)).toFixed(4), max: mx, diff: cv.toDataURL('image/png') }); })()`);
    fs.writeFileSync(path.join(dir, 'diff-' + v.id + '.png'), Buffer.from(r.diff.split(',')[1], 'base64'));
    rows.push(`${v.id.padEnd(14)} over 8: ${String(r.over8).padStart(6)} (${(100 * r.over8 / r.px).toFixed(3)}%)  over 40: ${String(r.over40).padStart(6)} (${(100 * r.over40 / r.px).toFixed(3)}%)  mean ${r.mean}  max ${r.max}`);
  } else rows.push(v.id + ' saved');
}
try { ab('close'); } catch (e) { /* closed */ }
const txt = (CMP ? `look: now against ${CMP}\n` : `look: saved ${SAVE}\n`) + rows.join('\n') + '\n';
fs.writeFileSync(path.join(dir, 'look.txt'), txt);
console.log(txt + dir);
