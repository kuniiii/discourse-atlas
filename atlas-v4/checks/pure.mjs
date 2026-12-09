// Runs v4's model (atlas-v4/src/model.js, pure: no DOM) on atlas-v4/atlas.v1.json and prints what it computes for v3's
// fixed cases (atlas-v3/checks/cases.json), the sections the v4 page shows, and the sources filter's counts.
// atlas-v4/checks/recompute.py compares.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), v4 = path.resolve(here, '..');
const block = fs.readFileSync(path.join(v4, 'src', 'model.js'), 'utf8');
if (/document\.|window\.|getComputedStyle/.test(block)) throw new Error('the model touches the DOM');
const CA = new Function(block + '\nreturn CA;')();
const D = JSON.parse(fs.readFileSync(path.join(v4, 'atlas.v1.json'), 'utf8'));
if (D.version !== 'atlas.v1') throw new Error('not atlas.v1');
D.meta.page ||= JSON.parse(fs.readFileSync(path.join(v4, 'area.json'), 'utf8'));
const cases = JSON.parse(fs.readFileSync(path.join(v4, '..', 'atlas-v3', 'checks', 'cases.json'), 'utf8'));
const t0 = Date.now(), M = CA.model(D), r9 = (x) => Math.round(x * 1e9) / 1e9, byRank = CA.byRank(M);
const out = { boxes: [], ranks: {}, months: {}, order: {}, decay: [], finding: [] };
const opt = { prior: D.meta.cells.prior, minIn: D.meta.cells.min_in, z: D.meta.cells.z, k: 10 };
for (const w of cases.windows) for (const B of cases.boxes) {
  const S = CA.boxStats(M, B, w), ph = CA.distinctPhrases(M, S.works, w, opt).map((p) => [D.vocab[p.t][0], p.c, r9(p.z)]);
  const ids = S.inside.map((i) => M.ID[i]).sort();
  const tops = [0, 1, 2, 3, 4, 5].map((j) => { const l = S.inside.filter((i) => M.STR[i] === j && !M.TW[i]).sort(byRank); return l.length ? M.ID[l[0]] : null; });
  const lists = [0, 1, 2, 3, 4, 5].map((j) => S.inside.filter((i) => M.STR[i] === j).sort(byRank).slice(0, 5).map((i) => M.ID[i]));
  out.boxes.push({ w, B, n: Array.from(S.n), stTot: Array.from(S.stTot), total: S.total, nItems: S.nItems, phrases: ph, tops, lists, idsHash: ids.length + ':' + ids.slice(0, 3).join(',') + ':' + ids.slice(-3).join(',') });
}
out.months.all = CA.monthWorks(M);
const litKey = (l) => (l.startsWith('p:') ? 'p:' + D.vocab.findIndex((v) => v[0] === l.slice(2)) : l);
for (const l of cases.lit) out.months[l] = CA.monthWorks(M, CA.litSet(M, litKey(l)));
for (const id of cases.rank_ids) { const i = M.ID.indexOf(id); out.ranks[id] = [M.RK[i], M.RGN[i]]; }
for (const [name, j] of [['podcasts', 5], ['arxiv', 2], ['talks', 0]]) { const l = []; for (let i = 0; i < M.N; i++) if (M.STR[i] === j) l.push(i); out.order[name] = l.sort(byRank).slice(0, 8).map((i) => M.ID[i]); }
for (const h of [6, 3]) for (const B of cases.boxes) {
  const mw = CA.decayWeights(M.NM, h), S = CA.boxStats(M, B, [0, M.NM - 1], mw);
  out.decay.push({ h, B, n: Array.from(S.n).map(r9), stTot: Array.from(S.stTot).map(r9), total: r9(S.total), nWorks: S.nWorks });
}
for (const w of cases.windows) for (const B of cases.boxes) {
  const S = CA.boxStats(M, B, w), terms = CA.distinctPhrases(M, S.works, w, opt), F = CA.boxFinding(M, S, B, w, null, terms);
  out.finding.push({ w, B, boxShare: r9(F.boxShare), over: F.over ? [F.over.j, r9(F.over.ratio)] : null, under: F.under ? [F.under.j, r9(F.under.ratio)] : null,
    s25: r9(F.yr.s25), s26: r9(F.yr.s26), phrase: F.phrase ? [D.vocab[F.phrase.t][0], F.phrase.c, F.phrase.out, F.phrase.nb, F.phrase.nout] : null, mainReg: F.mainReg,
    bridge: F.bridge ? [D.vocab[F.bridge.t][0], F.bridge.r, F.bridge.n, F.bridge.tot, r9(F.bridge.lift)] : null });
}
// the sources filter: works per source in each window, and a two-source filter (CHI and UIST) on each box
const U = CA.sourceUnits(M), two = CA.srcWorks(M, ['chi', 'uist'].map((k) => U.byKey.get(k)));
out.src = { units: [], two: [] };
for (const w of cases.windows) { const n = CA.srcCounts(M, w); out.src.units.push({ w, n: Object.fromEntries(U.units.map((u, k) => [u.label, n[k]])) }); }
for (const w of cases.windows) for (const B of cases.boxes) {
  const S = CA.focusCount(M, CA.focusWorks(M, CA.whereItems(M, { k: 'b', B }), null), w, null, two);
  out.src.two.push({ w, B, n: S.n, r: S.r, nAll: S.nAll, mapN: S.mapN });
}
out.ms = Date.now() - t0;
process.stdout.write(JSON.stringify(out));
