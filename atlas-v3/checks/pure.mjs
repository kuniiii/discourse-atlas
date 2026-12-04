// Runs the page's pure block (between PURE START and PURE END in atlas-v3/src/page.html) on the real atlas-v3/data.json and
// prints what it computes for the fixed cases in atlas-v3/checks/cases.json. atlas-v3/checks/recompute.py compares this
// with its own computation from corpus/.
//   node atlas-v3/checks/pure.mjs > out.json
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const atlas = path.resolve(here, '..');
const src = fs.readFileSync(path.join(atlas, 'src', 'page.html'), 'utf8');
const a = src.indexOf('/* ==== PURE START'), b = src.indexOf('/* ==== PURE END');
if (a < 0 || b < 0) throw new Error('no pure block');
const block = src.slice(src.indexOf('\n', a) + 1, b);
if (/document\.|window\.|getComputedStyle/.test(block)) throw new Error('the pure block touches the DOM');
const CA = new Function(block + '\nreturn CA;')();
const D = JSON.parse(fs.readFileSync(path.join(atlas, 'data.json'), 'utf8'));
const cases = JSON.parse(fs.readFileSync(path.join(here, 'cases.json'), 'utf8'));

const t0 = Date.now();
const M = CA.model(D);
const code = new Map(D.clusters.map((c) => [c.code, c.id]));
const r9 = (x) => Math.round(x * 1e9) / 1e9;
const out = { boxes: [], change: [], compare: [], clusters: [], dishes: [], ranks: {}, mix: [], months: {}, lit: [], order: {} };
const byRank = CA.byRank(M);

for (const w of cases.windows) {
  for (const B of cases.boxes) {
    const S = CA.boxStats(M, B, w);
    const lift = CA.overRep(S.lift, D.meta.lift_min, D.meta.lift_floor).map((r) => [D.clusters[r.id].code, r.obs, r9(r.lift)]);
    const ph = CA.distinctPhrases(M, S.works, w, { prior: D.meta.cells.prior, minIn: D.meta.cells.min_in, z: D.meta.cells.z, k: 10 })
      .map((p) => [D.vocab[p.t][0], p.c, r9(p.z)]);
    const ids = S.inside.map((i) => M.ID[i]).sort();
    // top item per stream by rank (the order the page uses: CA.byRank)
    const tops = [0, 1, 2, 3, 4, 5].map((j) => { const l = S.inside.filter((i) => M.STR[i] === j && !M.TW[i]).sort(byRank); return l.length ? M.ID[l[0]] : null; });
    // the first five of each stream's list in the box, in the page's order
    const lists = [0, 1, 2, 3, 4, 5].map((j) => S.inside.filter((i) => M.STR[i] === j).sort(byRank).slice(0, 5).map((i) => M.ID[i]));
    out.boxes.push({ w, B, n: Array.from(S.n), stTot: Array.from(S.stTot), total: S.total, nItems: S.nItems, lift, phrases: ph, tops, lists,
      months: CA.monthlyByLens(M, S.works), idsHash: ids.length + ':' + ids.slice(0, 3).join(',') + ':' + ids.slice(-3).join(',') });
    out.dishes.push({ w, B, uist: (({ n, nb }) => ({ n, nb }))(CA.dishSource(M, 'uist', w, B)), news: (({ n, nb }) => ({ n, nb }))(CA.dishSource(M, 'news', w, B)) });
  }
}
for (const w of cases.change_windows) {
  for (const key of cases.change_keys) {
    const c = CA.change(M, key, w);
    out.change.push({ w, key, base: CA.baseWindow(w), lr: c ? Array.from(c.lr).map(r9) : null, thin: c ? Array.from(c.thin) : null, empty: c ? c.empty : null });
  }
}
for (const w of cases.windows) {
  const c = CA.compareSides(CA.sideStats(M, 'research', w), CA.sideStats(M, 'builders', w));
  out.compare.push({ w, lr: Array.from(c.lr).map(r9), wtotA: r9(c.A.wtotal), wtotB: r9(c.B.wtotal) });
}
for (const cc of cases.clusters) {
  const cid = code.get(cc), set = new Uint8Array(M.N);
  for (let i = 0; i < M.N; i++) if (M.C[i] === cid) set[i] = 1;
  const ser = CA.seriesShares(M, set).map((s) => ({ name: D.series[s.k].name, pts: s.pts.map((p) => [r9(p.x), p.n, p.N]) }));
  const top = D.clusters[cid].phrases.slice(0, 8).map((p) => p[0]);
  const q = CA.quarterShares(M, set, top);
  out.clusters.push({ code: cc, series: ser, quarters: top.map((t, j) => [D.vocab[t][0], q.n[j]]), quarterN: q.N });
  for (const w of cases.windows.concat(cases.change_windows)) {
    const m = CA.clusterMix(M, cid, w);
    out.mix.push({ code: cc, w, n: Array.from(m.n), tot: Array.from(m.tot), lw: Array.from(m.lw).map(r9) });
  }
}
// the timeline under the map: works per lens per month at first appearance; and lit sets
out.months.all = CA.monthWorks(M);
const litKey = (l) => (l.startsWith('p:') ? 'p:' + D.vocab.findIndex((v) => v[0] === l.slice(2)) : l);
for (const l of cases.lit) {
  const lm = CA.litSet(M, litKey(l));
  out.months[l] = CA.monthWorks(M, lm);
  for (const w of cases.windows.concat(cases.change_windows)) {
    const r = CA.litWorks(M, lm, w);
    out.lit.push({ l, w, n: r.n, all: r.all, cnt: Array.from(r.cnt) });
  }
  // a lit set's phrase lines (a current's core phrases), shares per quarter
  if (l.startsWith('k:')) {
    const core = D.currents[+l.slice(2)].core.slice(0, 10), q = CA.quarterShares(M, lm, core);
    out.lit.push({ l, core: core.map((t, j) => [D.vocab[t][0], q.n[j]]), N: q.N });
  }
}
for (const q of [0, 4, 7]) {
  for (const side of ['builders', 'research']) {
    const r = CA.dishQuarter(M, side, q, cases.boxes[0]);
    out.dishes.push({ q, side, n: r.n, nb: r.nb, tot: r9(r.tot), totB: r9(r.totB), hexes: r.hex.size });
  }
}
// ranks for a few items
for (const id of cases.rank_ids) { const i = M.ID.indexOf(id); out.ranks[id] = [M.RK[i], M.RGN[i]]; }
// list order across a whole stream: the first 8 podcasts and the first 8 arXiv preprints in the page's order
for (const [name, j] of [['podcasts', 5], ['arxiv', 2], ['talks', 0]]) {
  const l = []; for (let i = 0; i < M.N; i++) if (M.STR[i] === j) l.push(i);
  out.order[name] = l.sort(byRank).slice(0, 8).map((i) => M.ID[i]);
}
// atlas-v2: recency decay on the box summary, the quarter grid, the box finding
out.decay = []; out.qs = []; out.finding = [];
for (const h of [6, 3]) for (const B of cases.boxes) {
  const mw = CA.decayWeights(M.NM, h), S = CA.boxStats(M, B, [0, M.NM - 1], mw);
  out.decay.push({ h, B, n: Array.from(S.n).map(r9), stTot: Array.from(S.stTot).map(r9), total: r9(S.total), nWorks: S.nWorks });
}
for (const cc of cases.clusters) {
  const cid = code.get(cc), set = new Uint8Array(M.N);
  for (let i = 0; i < M.N; i++) if (M.C[i] === cid) set[i] = 1;
  const q = CA.quarterStreams(M, set); out.qs.push({ code: cc, n: q.n, N: q.N });
}
for (const w of cases.windows) for (const B of cases.boxes) {
  const S = CA.boxStats(M, B, w), terms = CA.distinctPhrases(M, S.works, w, { prior: D.meta.cells.prior, minIn: D.meta.cells.min_in, z: D.meta.cells.z, k: 10 });
  const F = CA.boxFinding(M, S, B, w, null, terms);
  out.finding.push({ w, B, boxShare: r9(F.boxShare), over: F.over ? [F.over.j, r9(F.over.ratio)] : null, under: F.under ? [F.under.j, r9(F.under.ratio)] : null,
    s25: r9(F.yr.s25), s26: r9(F.yr.s26), phrase: F.phrase ? [D.vocab[F.phrase.t][0], F.phrase.c, F.phrase.out, F.phrase.nb, F.phrase.nout] : null, mainReg: F.mainReg,
    bridge: F.bridge ? [D.vocab[F.bridge.t][0], F.bridge.r, F.bridge.n, F.bridge.tot, r9(F.bridge.lift)] : null });
}
out.ms = Date.now() - t0;
process.stdout.write(JSON.stringify(out));
