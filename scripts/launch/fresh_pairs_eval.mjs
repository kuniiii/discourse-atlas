// The echo pairs with the features a quality rule could use, for a blind label (exploration, 5 Dec 2026).
//   node scripts/launch/fresh_pairs_eval.mjs --out FILE
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, loadAtlas, loadSpace } from './atlas_node.mjs';
const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const A = loadAtlas(), { D, M, PICKS, urlOf } = A, space = loadSpace(D, opt('--corpus', path.join(ROOT, 'corpus')));
const P = PICKS.prepare(M), S = P.SRCI, NM = M.NM, SHIFT = +opt('--shift', 0), R0 = NM - 3 - SHIFT, R1 = NM - SHIFT, Dm = space.dim;
const inWin = (v) => M.MP[v] >= R0 && M.MP[v] < R1;
const cos = (a, b) => { const x = space.vec(a), y = space.vec(b); let s = 0; for (let d = 0; d < Dm; d++) s += x[d] * y[d]; return s; };
const stand = (v) => (P.RK[v] > 0 && M.SG[v] > 0 ? (P.RK[v] - 1) / P.RGN[v] : 1);
const works = []; for (let v = 0; v < M.N; v++) if (!M.TW[v]) works.push(v);
const venue = works.filter((v) => S[v] === 1);
const hitsNow = works.filter((v) => inWin(v) && !(S[v] === 1 || S[v] === 2) && stand(v) < 0.1);
const phr = (i) => (M.WPH.get(i) || Array.from(M.flat.subarray(M.off[i], M.off[i + 1])));
const out = [];
for (const v of hitsNow) {
  const pool = venue.filter((w) => M.MP[w] <= M.MP[v] - 6).map((w) => [cos(v, w), w]).sort((a, b) => b[0] - a[0]);
  const [c1, w] = pool[0], c2 = pool[1][0], top50 = pool.slice(0, 50).map((x) => x[0]);
  const mean = top50.reduce((a, b) => a + b, 0) / 50, sd = Math.sqrt(top50.reduce((a, b) => a + (b - mean) ** 2, 0) / 50);
  if (c1 < 0.4) continue;
  // reciprocal: is v the nearest of all recent builder hits to the paper?
  const back = hitsNow.map((h) => [cos(w, h), h]).sort((a, b) => b[0] - a[0]);
  const nnAll = space.neighbours(v, 15), nnP = space.neighbours(w, 15);
  const pa = phr(v), pb = phr(w);
  out.push({ hit: D.items.t[v], hitSrc: ['talk', 'venue', 'arXiv', 'Hacker News', 'YC', 'podcast'][S[v]], hitMonth: D.meta.months[M.MP[v]], paper: D.items.t[w], paperVenue: D.series[M.SE[w]].name, paperMonth: D.meta.months[M.MP[w]],
    cos: +c1.toFixed(3), margin: +(c1 - c2).toFixed(3), z: +((c1 - mean) / sd).toFixed(2), recip: back[0][1] === v, backRank: back.findIndex((x) => x[1] === v), rankAll: nnAll.indexOf(w), rankFromPaper: nnP.indexOf(v),
    sameCluster: M.C[v] === M.C[w], shared: pa.filter((t) => pb.includes(t)).map((t) => D.vocab[t][0]), hitId: M.ID[v], paperId: M.ID[w] });
}
for (const o of out) o.dir = 'echo';
// lag: a recent research work -> the nearest builder hit (top quarter of its group) 6+ months older
const hitsThen = works.filter((v) => !(S[v] === 1 || S[v] === 2) && stand(v) < 0.25);
const recentR = works.filter((v) => inWin(v) && (S[v] === 1 || S[v] === 2));
const lag = [];
for (const v of recentR) {
  const pool = hitsThen.filter((w) => M.MP[w] <= M.MP[v] - 6).map((w) => [cos(v, w), w]).sort((a, b) => b[0] - a[0]);
  const [c1, w] = pool[0]; if (c1 < 0.5) continue;
  const top50 = pool.slice(0, 50).map((x) => x[0]), mean = top50.reduce((a, b) => a + b, 0) / 50, sd = Math.sqrt(top50.reduce((a, b) => a + (b - mean) ** 2, 0) / 50);
  const back = recentR.map((h) => [cos(w, h), h]).sort((a, b) => b[0] - a[0]);
  const nnAll = space.neighbours(v, 15), nnP = space.neighbours(w, 15), pa = phr(v), pb = phr(w);
  lag.push({ dir: 'lag', hit: D.items.t[w], hitSrc: ['talk', 'venue', 'arXiv', 'Hacker News', 'YC', 'podcast'][S[w]], hitMonth: D.meta.months[M.MP[w]], hitSignal: M.SG[w], paper: D.items.t[v], paperVenue: D.series[M.SE[v]].name, paperMonth: D.meta.months[M.MP[v]],
    cos: +c1.toFixed(3), margin: +(c1 - pool[1][0]).toFixed(3), z: +((c1 - mean) / sd).toFixed(2), recip: back[0][1] === v, backRank: back.findIndex((x) => x[1] === v), rankAll: nnAll.indexOf(w), rankFromPaper: nnP.indexOf(v),
    sameCluster: M.C[v] === M.C[w], shared: pa.filter((t) => pb.includes(t)).map((t) => D.vocab[t][0]), hitId: M.ID[w], paperId: M.ID[v] });
}
lag.sort((a, b) => b.cos - a.cos);
out.push(...lag.slice(0, +opt('--lagn', 40)));
fs.writeFileSync(opt('--out', 'pairs-eval.json'), JSON.stringify(out, null, 1));
for (const [k, o] of out.entries()) console.log(k, o.dir, o.cos, o.margin, o.z, +o.recip, o.backRank, o.rankAll, o.rankFromPaper, +o.sameCluster, '|', o.hit.slice(0, 55), '<-', o.paper.slice(0, 60));
