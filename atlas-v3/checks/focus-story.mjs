// The one-focus story of design boards 37 to 41 (design/round-4/data_v10.json, computed by render_v10.py) run through the
// page's own pure block (whereItems, focusWorks, lensWorks, focusCount, distinctPhrases) on atlas-v3/data.json.
//   node atlas-v3/checks/focus-story.mjs           prints every count next to the board's, exit 1 on a difference
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const atlas = path.resolve(here, '..');
const src = fs.readFileSync(path.join(atlas, 'src', 'page.html'), 'utf8');
const a = src.indexOf('/* ==== PURE START'), b = src.indexOf('/* ==== PURE END');
const block = src.slice(src.indexOf('\n', a) + 1, b);
const CA = new Function(block + '\nreturn CA;')();
const D = JSON.parse(fs.readFileSync(path.join(atlas, 'data.json'), 'utf8'));
const V10 = JSON.parse(fs.readFileSync(path.join(atlas, '..', 'design', 'round-4', 'data_v10.json'), 'utf8'));
const M = CA.model(D), NM = M.NM, ALL = [0, NM - 1], LAST6 = [NM - 6, NM - 1];
const T = D.vocab.findIndex((v) => v[0] === 'designer');
const REGION = { k: 'r', id: 0 }, BOX = { k: 'b', B: V10.box };
const PH = CA.litSet(M, 'p:' + T);
const fw = (wh, what) => CA.focusWorks(M, CA.whereItems(M, wh), what);
const rows = [];
let fails = 0;
const check = (name, mine, board) => { const ok = mine === board; if (!ok) fails++; rows.push([name, mine, board, ok ? 'same' : 'DIFFERENT']); };
const S = V10.stats;
const cases = [
  ['the whole map', null, null, ALL, 'map'], ['region', REGION, null, ALL, 'region'], ['designers, whole map', null, PH, ALL, 'phrase'],
  ['designers in the region', REGION, PH, ALL, 'both'], ['the box', BOX, null, ALL, 'box'], ['designers in the box', BOX, PH, ALL, 'box_phrase'],
  ['region, Jun to Nov 2026', REGION, null, LAST6, 'region_w6'], ['designers, Jun to Nov 2026', null, PH, LAST6, 'phrase_w6'],
  ['designers in the region, Jun to Nov 2026', REGION, PH, LAST6, 'both_w6'], ['the whole map, Jun to Nov 2026', null, null, LAST6, 'map_w6'],
];
for (const [name, wh, what, w, key] of cases) {
  const f = wh || what ? fw(wh, what) : null, c = CA.focusCount(M, f, w, null, null);
  check(name + ': works', c.n, S[key].n);
  check(name + ': research', c.r, S[key].research);
  check(name + ': map in the window', c.mapN, S[key].map_n);
}
// the phrases that set the region apart (the board skips "designers" itself for the region too)
const reg = fw(REGION, null), works = [];
for (let v = 0; v < M.N; v++) if (reg[v]) works.push(v);
const ph = CA.distinctPhrases(M, works, ALL, { prior: D.meta.cells.prior, minIn: D.meta.cells.min_in, z: D.meta.cells.z, k: 7 }, null).filter((p) => p.t !== T).slice(0, 6);
check('region phrases', ph.map((p) => D.vocab[p.t][1] || D.vocab[p.t][0]).join(', '), S.region.phrases.map((p) => p.label).join(', '));
// where else "designers" sits, by region (the work's own cluster)
const both = fw(REGION, PH), all = fw(null, PH), by = new Map();
for (let v = 0; v < M.N; v++) if (all[v] && !both[v]) { const r = M.REGOF[M.C[v]]; by.set(r, (by.get(r) || 0) + 1); }
const top = [...by.entries()].sort((x, y) => y[1] - x[1]).slice(0, 3).map(([r, n]) => D.regions[r].name + ' ' + n).join(', ');
const vtop = Object.entries(V10.phrase_by_region).filter(([k]) => k !== V10.region.name).slice(0, 3).map(([k, n]) => k + ' ' + n).join(', ');
check('designers elsewhere, top 3 regions', top, vtop);
for (const r of rows) console.log(r.map(String).join(' | '));
console.log(fails ? fails + ' different' : 'all ' + rows.length + ' the same as the boards');
process.exit(fails ? 1 : 0);
