// Candidate first screens from recent works (exploration for the fresh entry, 5 Dec 2026). Prints what each design
// would show today and writes the full candidates as JSON.
//
//   node scripts/launch/fresh_candidates.mjs [--corpus DIR] [--out FILE] [--recent 3]
//
// Designs: echoes (a recent builder hit and the older research paper nearest it by text), lag (a recent paper and the
// older builder hit nearest it), rising (spots whose share of works jumped in the recent months against the year before,
// by source mix), landed (the most signalled works of the recent months), newground (recent hits with no close older
// work). Every number is computed here from atlas-v4/atlas.v1.json and the text embedding.
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, loadAtlas, loadSpace } from './atlas_node.mjs';

const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const corpus = opt('--corpus', path.join(ROOT, 'corpus'));
const RECENT = +opt('--recent', 3);
const A = loadAtlas();
const { D, M, PICKS, urlOf } = A;
const space = loadSpace(D, corpus);
const P = PICKS.prepare(M);
const NM = M.NM, MONTHS = D.meta.months, R0 = NM - RECENT;
const SRC = ['talk', 'venue paper', 'arXiv preprint', 'HN story', 'YC company', 'podcast'];
const side = (v) => (P.SRCI[v] === 1 || P.SRCI[v] === 2 ? 'research' : 'builders');
const month = (v) => MONTHS[M.MP[v]];
const stand = (v) => (P.RK[v] > 0 && M.SG[v] > 0 ? (P.RK[v] - 1) / P.RGN[v] : 1);
const sig = (v) => { const s = P.SRCI[v], x = M.SG[v]; if (!(x > 0)) return 'no count'; return s === 3 ? x + ' points' : s === 1 ? x + ' citations, ' + P.gNames[P.GRP[v]] : x + ' views, ' + P.gNames[P.GRP[v]]; };
const work = (v) => ({ i: v, id: M.ID[v], title: D.items.t[v], url: urlOf(v), src: SRC[P.SRCI[v]], month: month(v), signal: M.SG[v], sig: sig(v), standing: +stand(v).toFixed(4), cluster: D.clusters[M.C[v]].name, region: D.regions[M.REGOF[M.C[v]]].name });
const Dm = space.dim, cos = (a, b) => { const x = space.vec(a), y = space.vec(b); let s = 0; for (let d = 0; d < Dm; d++) s += x[d] * y[d]; return s; };
const works = []; for (let v = 0; v < M.N; v++) if (!M.TW[v]) works.push(v);
// nearest K among a candidate list, by cosine
function nearestIn(v, list, K = 3) {
  const best = [];
  for (const w of list) { if (w === v) continue; const s = cos(v, w); if (best.length < K || s > best[best.length - 1][0]) { best.push([s, w]); best.sort((a, b) => b[0] - a[0]); if (best.length > K) best.pop(); } }
  return best;
}
const recent = works.filter((v) => M.MP[v] >= R0);
const hits = (pred) => recent.filter(pred).filter((v) => M.SG[v] > 0).sort((a, b) => stand(a) - stand(b) || M.SG[b] - M.SG[a]);
console.log(`recent window ${MONTHS[R0]}..${MONTHS[NM - 1]}: ${recent.length} works`);

/* 1. echoes: recent builder hits (HN, talks, podcasts with a count) -> nearest research work at least 6 months older */
const GAP = 6;
const research = works.filter((v) => side(v) === 'research');
const venue = research.filter((v) => P.SRCI[v] === 1);
const bHits = hits((v) => side(v) === 'builders').slice(0, 120);
const echoes = bHits.map((v) => {
  const older = research.filter((w) => M.MP[w] <= M.MP[v] - GAP);
  const nn = nearestIn(v, older, 3);
  const nnAll = nearestIn(v, works, 15);   // where it sits among everything
  return { work: work(v), paper: nn[0] ? { ...work(nn[0][1]), cos: +nn[0][0].toFixed(3) } : null, second: nn[1] ? +nn[1][0].toFixed(3) : null,
    paperRankAll: nn[0] ? nnAll.findIndex((x) => x[1] === nn[0][1]) : -1, monthsBefore: nn[0] ? M.MP[v] - M.MP[nn[0][1]] : null };
}).filter((e) => e.paper);
echoes.sort((a, b) => b.paper.cos - a.paper.cos);

/* 2. lag: recent research works -> the nearest builder hit at least 6 months older (builders got there first) */
const bOld = works.filter((v) => side(v) === 'builders' && M.SG[v] > 0 && stand(v) < 0.25);
const rRecent = recent.filter((v) => side(v) === 'research');
const lag = rRecent.map((v) => { const nn = nearestIn(v, bOld.filter((w) => M.MP[w] <= M.MP[v] - GAP), 1); return nn[0] ? { work: work(v), hit: { ...work(nn[0][1]), cos: +nn[0][0].toFixed(3) }, monthsBefore: M.MP[v] - M.MP[nn[0][1]] } : null; }).filter(Boolean);
lag.sort((a, b) => b.hit.cos - a.hit.cos);

/* 3. rising: spots (a word mark: its phrase's works within the word's radius) whose recent count beats what the year
   before predicts for the recent source mix: expected = sum over streams of (prior share in stream x recent stream total) */
const TERMS = D.terms, termR = (j) => (D.term_levels ? D.term_levels[TERMS[j][7] || 0][0] : D.term_r);
const VOC = D.vocab, phDisp = (t) => VOC[t][1] || VOC[t][0];
// a work's family for the expected count: a venue (UIST 2025 and UIST 2026 are one family), a talk event (AI Engineer,
// Config, Hatch), else its stream. A venue lands once a year, so its recent works compare with its own last year.
const fam = (() => { const F = new Int32Array(M.N), keys = new Map(); const SER = D.series;
  for (let v = 0; v < M.N; v++) { const s = P.SRCI[v]; let k = 's' + s;
    if (s === 1) k = 'v' + SER[M.SE[v]].name.replace(/\s*\d{4}$/, '');
    else if (s === 0) { for (const g of ['aie', 'config', 'hatch']) { const b = M.gBit.get(g); if (b != null && (M.MASK[v] & (1 << b))) { k = 't' + g; break; } } }
    if (!keys.has(k)) keys.set(k, keys.size); F[v] = keys.get(k); }
  return { F, n: keys.size, names: [...keys.keys()] }; })();
const STR = (v) => fam.F[v], NF = fam.n;
const P0 = NM - RECENT - 12, P1 = NM - RECENT;   // prior year
const totR = new Array(NF).fill(0), totP = new Array(NF).fill(0);
for (const v of works) { if (M.MP[v] >= R0) totR[STR(v)]++; else if (M.MP[v] >= P0 && M.MP[v] < P1) totP[STR(v)]++; }
const spotRegion = (ids) => { const by = new Map(); for (const v of ids) by.set(M.C[v], (by.get(M.C[v]) || 0) + 1); let best = -1, bn = 0; for (const [c, n] of by) if (n > bn || (n === bn && c < best)) { best = c; bn = n; } return best; };
const spots = TERMS.map((q, j) => {
  const ids = A.CA.spotWorks(M, q[0], q[1], q[2], termR(j)).filter((v) => !M.TW[v]);
  const r = new Array(NF).fill(0), p = new Array(NF).fill(0);
  for (const v of ids) { if (M.MP[v] >= R0) r[STR(v)]++; else if (M.MP[v] >= P0 && M.MP[v] < P1) p[STR(v)]++; }
  const nR = r.reduce((a, b) => a + b, 0), nP = p.reduce((a, b) => a + b, 0);
  let exp = 0, unseen = 0; for (let s = 0; s < NF; s++) { if (totP[s]) exp += (p[s] / totP[s]) * totR[s]; else unseen += r[s]; }
  const c = spotRegion(ids);
  return { j, phrase: phDisp(q[0]), t: q[0], n: ids.length, nR, nP, unseen, exp: +exp.toFixed(1), lift: +((nR - unseen + 1) / (exp + 1)).toFixed(2), cluster: c >= 0 ? D.clusters[c].name : '', region: c >= 0 ? D.regions[M.REGOF[c]].name : '', ids };
});
console.log("families", fam.names.join(" "));
const rising = spots.filter((s) => s.nR >= 8).sort((a, b) => b.lift - a.lift).slice(0, 25).map((s) => {
  const rec = s.ids.filter((v) => M.MP[v] >= R0).sort((a, b) => stand(a) - stand(b) || (M.SG[b] || 0) - (M.SG[a] || 0));
  const srcs = new Set(rec.map((v) => side(v)));
  return { ...s, ids: undefined, sides: [...srcs], top: rec.slice(0, 4).map(work) };
});

/* 4. landed: the best-standing recent works, per source, last month and last three */
const landed = {};
for (const s of [0, 1, 3, 5]) landed[SRC[s]] = hits((v) => P.SRCI[v] === s).slice(0, 6).map(work);

/* 5. new ground: recent builder hits whose nearest older work (any side, before the recent window) is far */
const old = works.filter((v) => M.MP[v] < R0);
const newground = bHits.slice(0, 80).map((v) => { const nn = nearestIn(v, old, 1); return { work: work(v), nearestOld: nn[0] ? { ...work(nn[0][1]), cos: +nn[0][0].toFixed(3) } : null }; }).sort((a, b) => a.nearestOld.cos - b.nearestOld.cos);

const out = { window: [MONTHS[R0], MONTHS[NM - 1]], totR, totP, echoes, lag: lag.slice(0, 60), rising, landed, newground };
const file = opt('--out', path.join(ROOT, 'scripts', 'launch', 'fresh-candidates.json'));
fs.writeFileSync(file, JSON.stringify(out, null, 1));
const line = (w) => `[${w.src} ${w.month} ${w.sig}] ${w.title.slice(0, 80)}`;
console.log('\n== ECHOES (top 15 by cosine)');
for (const e of echoes.slice(0, 15)) console.log(e.paper.cos, line(e.work), '\n     <- ' + line(e.paper), e.monthsBefore + 'mo, rankAll ' + e.paperRankAll);
console.log('\n== ECHOES by standing of the hit (cos >= 0.5)');
for (const e of echoes.filter((e) => e.paper.cos >= 0.5).sort((a, b) => a.work.standing - b.work.standing).slice(0, 12)) console.log(e.paper.cos, line(e.work), '\n     <- ' + line(e.paper), e.monthsBefore + 'mo');
console.log('\n== LAG (top 12)');
for (const e of lag.slice(0, 12)) console.log(e.hit.cos, line(e.work), '\n     <- ' + line(e.hit), e.monthsBefore + 'mo');
console.log('\n== RISING');
for (const s of rising.slice(0, 15)) console.log(`${s.lift}x ${s.phrase} near ${s.region} (${s.cluster}): ${s.nR} recent vs ${s.exp} expected (${s.nP} prior yr) sides ${s.sides}\n     ` + s.top.slice(0, 2).map(line).join('\n     '));
console.log('\n== LANDED');
for (const [k, L] of Object.entries(landed)) { console.log(k); for (const w of L.slice(0, 4)) console.log('   ' + line(w) + ' | ' + w.cluster); }
console.log('\n== NEW GROUND (farthest from anything older)');
for (const e of newground.slice(0, 10)) console.log(e.nearestOld.cos, line(e.work), '\n     ~ ' + line(e.nearestOld));

/* ---------- the three designs as a reader would see them today ---------- */
const TOP = 0.1, MINCOS = 0.5;
const nn15 = new Map(); const in15 = (v, w) => { if (!nn15.has(v)) nn15.set(v, space.neighbours(v, 15)); return nn15.get(v).includes(w); };
const pairs = [];
for (const v of recent.filter((v) => side(v) === 'builders' && stand(v) < TOP)) {
  const nn = nearestIn(v, venue.filter((w) => M.MP[w] <= M.MP[v] - GAP), 1)[0];
  if (nn && nn[0] >= MINCOS && in15(v, nn[1])) pairs.push({ dir: 'echo', now: v, then: nn[1], cos: nn[0] });
}
const bTop = works.filter((v) => side(v) === 'builders' && stand(v) < 0.25);
for (const v of recent.filter((v) => side(v) === 'research')) {
  const nn = nearestIn(v, bTop.filter((w) => M.MP[w] <= M.MP[v] - GAP), 1)[0];
  if (nn && nn[0] >= MINCOS && in15(v, nn[1])) pairs.push({ dir: 'lag', now: v, then: nn[1], cos: nn[0] });
}
for (const p of pairs) { p.mutual = in15(p.then, p.now); p.rank = nn15.get(p.now).indexOf(p.then); }
pairs.sort((a, b) => b.cos - a.cos);
const usedThen = new Set(), picked = { echo: [], lag: [] };
for (const p of pairs) { if (usedThen.has(p.then) || picked[p.dir].length >= 6) continue; usedThen.add(p.then); picked[p.dir].push(p); }
const mname = (v) => { const [y, m] = month(v).split('-'); return ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m - 1] + ' ' + y; };
const srcLong = (v) => { const s = P.SRCI[v]; return s === 3 ? 'Hacker News' : s === 2 ? 'arXiv' : s === 5 ? P.gNames[P.GRP[v]] || 'podcast' : s === 4 ? 'YC' : (P.GRP[v] >= 0 ? P.gNames[P.GRP[v]] : D.series[M.SE[v]].name); };
const cnt = (v) => { const s = P.SRCI[v], x = M.SG[v]; if (!(x > 0)) return ''; return s === 3 ? x.toLocaleString('en-US') + ' points' : s === 1 ? x + (x === 1 ? ' citation' : ' citations') : PICKS_k(x) + ' views'; };
function PICKS_k(v) { return v >= 1e6 ? (v / 1e6).toFixed(1).replace(/\.0$/, '') + 'M' : v >= 1e4 ? Math.round(v / 1e3) + 'k' : v >= 1e3 ? (v / 1e3).toFixed(1).replace(/\.0$/, '') + 'k' : String(v); }
const meta = (v) => [srcLong(v), cnt(v), mname(v)].filter(Boolean).join(', ');
console.log('\n######## DESIGN B: echoes both ways (' + pairs.length + ' pairs pass)');
for (const dir of ['echo', 'lag']) { console.log('-- ' + dir); for (const p of picked[dir]) console.log(`  ${p.cos.toFixed(3)} m${+p.mutual} r${p.rank} ${D.items.t[p.now]} (${meta(p.now)}) ${urlOf(p.now)}\n      ${M.MP[p.now] - M.MP[p.then]} months earlier: ${D.items.t[p.then]} (${meta(p.then)}) ${urlOf(p.then)}`); }
console.log('\n######## DESIGN C: rising spots');
for (const s of rising.slice(0, 6)) console.log(`  ${s.phrase} near ${s.region}: ${s.nR} works in ${MONTHS[R0]}..${MONTHS[NM - 1]}, the year before predicts ${s.exp}\n      top: ${s.top[0].title} (${meta(s.top[0].i)}) ${s.top[0].url}`);
console.log('\n######## DESIGN D: just landed (last month)');
const last = recent.filter((v) => M.MP[v] === NM - 1 && M.SG[v] > 0);
for (const s of [3, 0, 1, 5]) for (const v of last.filter((v) => P.SRCI[v] === s).sort((a, b) => stand(a) - stand(b)).slice(0, 2)) console.log(`  ${D.items.t[v]} (${meta(v)}; top ${Math.max(1, Math.ceil(100 * P.RK[v] / P.RGN[v]))}% of ${P.RGN[v]}) in ${D.clusters[M.C[v]].name} ${urlOf(v)}`);
