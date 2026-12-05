// Picks for every place on the map, and three findings, by the page's own code (atlas-v4/src/picks.js and model.js).
//
//   node scripts/launch/build_picks.mjs [--corpus DIR] [--show c:11,r:2]
//
// Reads atlas-v4/atlas.v1.json and the text embedding named in corpus/map.json (corpus/work/*.npy, read only;
// corpus/work is not in git, so in a fresh worktree pass --corpus DIR, a corpus folder that has it). Writes
// atlas-v4/picks.v1.json:
//   places   "c:ID" (64 clusters) and "r:ID" (14 regions): name, works, research share, picks (id, title, url, source,
//            side, date, signal, job, reason, rank, of, centre, near, topic)
//   findings three, three places each, by the share of research among a place's works (as the page counts it)
//   home     base64 of a little-endian uint16 per item: its closeness to its own cluster's centre by text (share of
//            the cluster closer to the centre, times 65535); homeNear: a byte per item, the share of its 15 nearest
//            works by text in its own cluster (times 255; 0 for the fifth of the cluster farthest from its centre,
//            which the on-topic test drops anyway). With them the page runs picksFor live on any set
//            (PICKS.fromArrays), and gets the same picks for a cluster as this build.
//   same     base64 of little-endian uint32 pairs (a, b): two works of one cluster whose texts are PICKS.SAME or closer
//            (cosine), so the page passes over the second as the build does (one story once)
//   rule     PICKS.RULE, the words for the Method page
// Run it inside the memory cap: the embedding is 52 MB and is held as float32.
//
// One pick per job (5 Dec 2026, the rule now; atlas-v4/src/picks.js says it in full). Ten test readers went through
// the page under the rule described further down. They found the picks weaker than the list under them: a pick read
// "most cited ..." while the list of the same place held a work of the same kind with more, because the rule looked
// only at the third of the place nearest its middle and the line did not say so. A blind comparison of seven rules
// followed: 14 packets (a place, its works, the picks of two rules side by side, unnamed), two judges. The rule here
// scored 3.54 of 5 against 2.54 for the rule before it and was the better one in 12 of the 14 packets. What changed:
//   - the gate is wider: a pick must be out of the fifth of the place farthest from its middle by text (before: inside
//     the third nearest it) and carry a top phrase or have 10 of its 15 text neighbours in the place. So "most cited"
//     can be the place's most cited work, and when it is not, the line gives the rank and counts the works above it.
//   - each pick has one job (most counted per group, closest to what the place is about, new and strong), so five picks
//     are not five works that are alike.
//   - every reason line is made of counts over the works of the place, so a reader can check it against the list.
//   The variant kept is the one where every pick, also the new one, passes the on-topic test. The four works that the
//   tests below were written for still come out as they should (scripts/launch/picks.test.mjs holds them): the Kagi
//   Translate story is no pick in Voice, the two off-topic stories are no picks in EEG, the Whisper story is a pick.
//   Not measured: the judges did not read this last variant, only the one before the on-topic test covered every pick.
//
// The history of the on-topic test. First, "at the core of a place" by text and not another test (5 Dec 2026, place
// "Voice agents, speech and audio" and "EEG, brain-computer interfaces and emotion"; see the commit that added this file):
//   - no test: the highest-signal story in Voice was "Kagi Translate now supports LinkedIn Speak"; in EEG, "Neural
//     networks are clean" and "OpenAI GPT-6 Astra breaks Enigma message".
//   - map neighbours (half of a work's 12 nearest dots in the place): those EEG stories sit among EEG dots and passed.
//   - the place's own phrases in the work: rejected them, but also "FFmpeg 8.0 adds Whisper support" and "Voxtral
//     Transcribe 2", whose short titles carry no phrase.
//   - text neighbours (half of the 15 nearest by text in the place): Kagi passed at 8 of 15.
//   - closeness to the place's centre by text, the central third: rejects all four, keeps Whisper, Voxtral, Kitten TTS.
//     But in the reader test (scripts/launch/reader_sample.mjs, seed 20261205) 3 of 10 places still had an off-topic
//     pick: short, generic texts (YC one-liners, a podcast with no description) sit near any place's centre.
//   - both, the central third AND half of the 15 text neighbours in the place (the rule until the change above): 9 of 10 clean on that
//     sample, 9 of 10 on a held-out one (seed 20261206). A region uses each work's closeness to its own cluster's
//     centre (so picks span the region's clusters), and only inside the half of the region closest to its centre
//     (without that, "AI-native insurance" brokers and offshore wind datacenters led Health and Design).
// The place's top phrases and one story once (5 Dec 2026, the three-reader judgement of all 78 places: 27 off-topic
// picks and 4 repeats among 348). Measured on those picks, flagged against unflagged (static, before rebuild):
//   - a text-fit floor (cosine to the place's centre against the place's median): below 0.6 of the way from median
//     to the 90th percentile drops 10 of 27 off-topic and 88 of 317 good picks; no floor separates them.
//   - more text neighbours in the place (15 nearest): under 70% drops 9 of 27 and 57 of 317; 30 nearest under 60%,
//     11 and 49. Nearest other cluster centre: 1 of 27. The text space agrees with the cluster about these picks.
//   - short or title-only texts (2 phrases or fewer): 10 of 27 and 68 of 317.
//   - none of the place's 14 top phrases (the phrases its name was written from): 14 of 27 and 72 of 317.
//   - none of the top phrases AND under 80% of the 15 neighbours in the place (the rule until the change above): 7 of 27, 20 of 317,
//     about four times as likely to drop a flagged pick as a good one, the best ratio of those tried.
//   - one story once, cosine 0.75 or more to a pick already taken: 2 of the 4 repeats and 2 of 317 (0.8: 1 and 0).
//   Rebuilt with both: 7 of 27 off-topic and 3 of 4 repeats drop, 23 of 317 unflagged picks change. What is left is
//   mostly a name that covers part of its place (c:28 "Supply chains" holds GPU compute markets; c:45 "GPUs" holds
//   Gemini and Gemma releases, both among its top phrases): a naming fix, not a picks rule.
// Takes some minutes: the text neighbours are found by brute force for every work the on-topic test can pass (four
// fifths of each cluster). The log line says how long that step took.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { ROOT, loadAtlas, loadSpace, placeItems } from './atlas_node.mjs';

const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const corpus = opt('--corpus', path.join(ROOT, 'corpus'));
const N_PICKS = 5;

export function buildPicks({ D, M, CA, PICKS, urlOf }, space) {
  const NM = M.NM, all = [0, NM - 1];
  const P = PICKS.prepare(M);
  // the share of a work's 15 nearest works by text inside the set
  const near = (v, inSet) => { const nn = space.neighbours(v); return nn.filter((w) => inSet[CA.workOf(M, w)]).length / nn.length; };
  // closeness of every work to its own cluster's centre by text
  const home = new Uint16Array(M.N).fill(65535), H = 65535;
  const worksOfCluster = D.clusters.map((c) => CA.worksOf(M, placeItems(M, 'c', c.id)).filter((v) => !M.TW[v]));
  for (const ws of worksOfCluster) for (const [v, s] of space.centre(ws)) home[v] = Math.floor(s * H);   // floor keeps "< 1/3" exact
  // the share of a work's text neighbours in its own cluster, for every work the on-topic test can pass (else 0)
  const homeNear = new Uint8Array(M.N), tNear = Date.now();
  for (const ws of worksOfCluster) {
    const inC = new Uint8Array(M.N); for (const v of ws) inC[v] = 1;
    for (const v of ws) if (home[v] / H < 1 - PICKS.MIN_FIT) homeNear[v] = Math.round(255 * near(v, inC));
  }
  const nearSeconds = (Date.now() - tNear) / 1000;
  for (const [t, v] of D.twins) { home[t] = home[v]; homeNear[t] = homeNear[v]; }
  // one story once: two works whose texts are PICKS.SAME or closer (cosine); the page gets the pairs inside each cluster
  const Dm = space.dim, cos = (a, b) => { const x = space.vec(a), y = space.vec(b); let s = 0; for (let d = 0; d < Dm; d++) s += x[d] * y[d]; return s; };
  const sameMemo = new Map();
  const same = (a, b) => { const k = a < b ? a + ':' + b : b + ':' + a; if (!sameMemo.has(k)) sameMemo.set(k, cos(a, b) >= PICKS.SAME); return sameMemo.get(k); };
  const pairs = [];
  for (const ws of worksOfCluster) for (let x = 0; x < ws.length; x++) for (let y = x + 1; y < ws.length; y++) if (same(ws[x], ws[y])) pairs.push(Math.min(ws[x], ws[y]), Math.max(ws[x], ws[y]));
  const sameU32 = new Uint32Array(pairs);
  const pick = (p) => ({ id: p.id, title: D.items.t[p.i], url: urlOf(p.i), source: p.source, side: p.side, date: D.items.d[p.i],
    signal: p.signal, job: p.job, reason: p.reason, rank: p.rank, of: p.of, centre: p.centre, near: p.near, topic: p.topic });
  const places = {};
  const shareOf = (kind, id) => {
    const fm = new Uint8Array(M.N);
    for (const i of placeItems(M, kind, id)) fm[i] = 1;
    const S = CA.focusCount(M, fm, all, null, null);
    return { works: S.n, research: S.r, share: S.share };
  };
  for (const c of D.clusters) {
    const p = PICKS.picksFor(M, placeItems(M, 'c', c.id), N_PICKS, { centre: space.centre, near, same, phrases: c.phrases });
    places['c:' + c.id] = { kind: 'cluster', id: c.id, code: c.code, name: c.name, region: c.region, ...shareOf('c', c.id), picks: p.map(pick) };
  }
  for (const r of D.regions) {
    // a region's lines speak of the region's middle, phrases and works. One more test: a pick is also out of the
    // farthest fifth of its own cluster, so a work at the rim of a small cluster does not stand for a whole region
    const p = PICKS.picksFor(M, placeItems(M, 'r', r.id), N_PICKS, { centre: space.centre, near, same, noun: 'region', phrases: r.phrases, alsoOut: (v) => home[v] / H >= 1 - PICKS.MIN_FIT });
    places['r:' + r.id] = { kind: 'region', id: r.id, code: r.code, name: r.name, ...shareOf('r', r.id), picks: p.map(pick) };
  }
  // three findings by the research share of each cluster with at least meta.few works (the page's "few" line)
  const big = D.clusters.filter((c) => places['c:' + c.id].works >= D.meta.few).map((c) => ({ key: 'c:' + c.id, ...places['c:' + c.id] }));
  const by = (f) => big.slice().sort((a, b) => f(a) - f(b) || b.works - a.works || a.id - b.id).slice(0, 3);
  const F = (key, title, line, list) => ({ key, title, line, places: list.map((p) => ({ place: p.key, name: p.name, works: p.works, share: Math.round(p.share * 1000) / 1000, top: places[p.key].picks[0] || null })) });
  const pc = (x) => Math.round(100 * x) + '%';
  const meet = by((p) => Math.abs(p.share - 0.5)), lb = by((p) => p.share), lr = by((p) => -p.share);
  const findings = [
    F('meet', 'Where research and builders meet', 'Places where research papers are ' + pc(Math.min(...meet.map((p) => p.share))) + ' to ' + pc(Math.max(...meet.map((p) => p.share))) + ' of the works.', meet),
    F('builders', 'Where builders lead', 'Places where research papers are ' + pc(Math.min(...lb.map((p) => p.share))) + ' to ' + pc(Math.max(...lb.map((p) => p.share))) + ' of the works.', lb),
    F('research', 'Where research leads', 'Places where research papers are ' + pc(Math.min(...lr.map((p) => p.share))) + ' to ' + pc(Math.max(...lr.map((p) => p.share))) + ' of the works.', lr)];
  const counts = { clusters: D.clusters.length, regions: D.regions.length, big: big.length,
    mid: big.filter((p) => p.share >= 0.4 && p.share <= 0.6).length, research80: big.filter((p) => p.share >= 0.8).length, builders80: big.filter((p) => p.share <= 0.2).length,
    allMid: D.clusters.filter((c) => { const s = places['c:' + c.id].share; return s >= 0.4 && s <= 0.6; }).length,
    allR80: D.clusters.filter((c) => places['c:' + c.id].share >= 0.8).length, allB80: D.clusters.filter((c) => places['c:' + c.id].share <= 0.2).length,
    signalled: { talks: 0, research: 0, yc: 0, news: 0, podcasts: 0 } };
  for (let v = 0; v < M.N; v++) { if (M.TW[v]) continue; const k = ['talks', 'research', 'news', 'yc', 'podcasts'][M.L[v]]; if (M.SG[v] != null) counts.signalled[k]++; }
  return { places, findings, home, homeNear, sameU32, counts, P, nearSeconds };
}

/* ---------- the start: echoes, recent works and their nearest older work from the other group (5 Dec 2026) ----------
   The findings start counts works of every age, so it told a first-time reader little that was new or recent. Three
   designs from recent works were put to three reader personas (an HN regular, an HCI
   academic, a founder) next to the findings: these pairs ("echoes"), the words rising in the last three months, and the
   most signalled works of the last month. All three ranked the pairs first; all three called some pairs loose, and
   "who got there first" a priority claim that nearness of text cannot carry. So the start says "nearest by text", and
   the pair rule was chosen on blind labels: two windows (Sep to Nov 2026 and Jun to Aug 2026), a judge rating each
   candidate pair 2 (same specific thing), 1 (same topic) or 0 (loose). Top three shown, now and held-out window:
     by cosine in the map's text space (full text): 1,1,1 and 2,1,2
     by cosine plus its gap to the next candidate: 1,2,2 and 2,2,0;  by that gap alone: 1,2,2 and 2,0,2
     by how far above its 50 nearest it stands (z): 1,2,1 and 2,0,0;  by cosine, gap 0.05 or more: 1,1,2 and 2,1,2
     shared phrases: no help (a Hacker News title carries about one phrase)
     by the two text spaces together (the rule now): the map's (full text) and a second model's on titles
     (bge-base-en-v1.5, short text): 2,2,2 and 2,2,2. Labelled 2 pairs average 0.45 in the title space, 1s 0.28, 0s 0.23;
     two models that read different text agree on a pair about the same thing, and disagree on a pair about a topic.
   The pair rule:
   - recent: the last RECENT months of the data, by each work's first public month (a paper with an earlier preprint
     counts at the preprint)
   - echo: a recent Builders hit (top tenth of its own group: points on Hacker News, views within a talk event or a show)
     and the nearest venue paper (CHI, UIST, DIS, IUI, CSCW, C&C) by the map's text space, published GAP or more months
     before it
   - lag: a recent research work (a venue paper or an arXiv preprint) and the nearest Builders hit (top quarter of its
     group) by the map's text space, published GAP or more months before it
   - a pair needs cosine PAIR_COS or more in the map's space and TITLE_COS or more in the title space; ranked by the sum
     of the two; each work in one pair only. A work the title space lacks (added after it was made) pairs with nothing.
   - the first screen: at least one of the SHOW pairs shown first is an echo (it starts from a recent Builders work).
     orderPairs below has the reason and the step; ORDER says it in words for the page.
   Each pair carries its display text, so the page and build.py's static start print the same words. */
export const FRESH = { RECENT: 3, GAP: 6, PAIR_COS: 0.5, TITLE_COS: 0.35, HIT: 0.1, THEN_HIT: 0.25, N_PAIRS: 8, SHOW: 3, TITLE_SPACE: 'emb-bge-base-en-v1.5-short.npy' };
FRESH.ORDER = `Pairs are ranked by how close their texts are, their texts and their titles together. At least one of the first ${FRESH.SHOW} starts from a recent Builders work: when the ranking alone gives none, the best-ranked such pair moves up to number ${FRESH.SHOW}.`;
/* The order on screen. Ranked pairs first: each work in one pair only, N_PAIRS at most. Then the first screen. A pair
   that starts from a paper tends to score higher (an abstract gives both text spaces more to agree on than a Hacker
   News title), so the SHOW pairs a visitor sees first can all start from research, and the start then reads as one
   group's news. So at least one of them is an echo: when the ranking alone gives none, the best-ranked echo that shares
   no work with the pairs above it takes the last shown place, and every other pair keeps its rank.
   cands: [{dir, now, then, ...}], best first. Returns the kept pairs in order; a pair moved up carries lifted: true. */
export function orderPairs(cands) {
  const pick = (first) => { const used = new Set(), keep = [];
    for (const p of first.concat(cands)) { if (used.has(p.then) || used.has(p.now) || keep.length >= FRESH.N_PAIRS) continue; used.add(p.then); used.add(p.now); keep.push(p); }
    return keep; };
  const keep = pick([]), top = keep.slice(0, FRESH.SHOW - 1);
  if (keep.slice(0, FRESH.SHOW).some((p) => p.dir === 'echo')) return keep;
  const taken = new Set(top.flatMap((p) => [p.now, p.then]));
  const up = cands.find((p) => p.dir === 'echo' && !taken.has(p.now) && !taken.has(p.then));
  return up ? pick([...top, { ...up, lifted: true }]) : keep;
}
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
/* the title space: corpus/work/emb-bge-base-en-v1.5-short.npy (rows in corpus/work/emb-ids.json order), centred by lens
   over its rows and unit length, as scripts/corpus/map_cap_check.py reads it. cos(a, b) -> null for a work it lacks. */
export function loadTitleSpace(D, corpus) {
  const W = path.join(corpus, 'work'), ids = JSON.parse(fs.readFileSync(path.join(W, 'emb-ids.json'), 'utf8'));
  const buf = fs.readFileSync(path.join(W, FRESH.TITLE_SPACE)), hlen = buf.readUInt16LE(8), header = buf.slice(10, 10 + hlen).toString('latin1');
  if (!/'descr': '<f4'/.test(header) || /'fortran_order': True/.test(header)) throw new Error('unexpected npy ' + header);
  const [R, Dm] = header.match(/'shape': \((\d+), (\d+)\)/).slice(1).map(Number);
  if (R !== ids.length) throw new Error('title space rows ' + R + ' but ' + ids.length + ' ids');
  const raw = new Float32Array(buf.buffer.slice(buf.byteOffset + 10 + hlen, buf.byteOffset + 10 + hlen + R * Dm * 4));
  const lensOf = new Map(D.items.id.map((id, i) => [id, D.items.l[i]]));
  const lens = ids.map((id) => (lensOf.has(id) ? lensOf.get(id) : -1));
  const S = new Float64Array(R * Dm); for (let k = 0; k < R * Dm; k++) S[k] = raw[k];
  for (const L of new Set(lens)) {
    const mean = new Float64Array(Dm); let c = 0;
    for (let r = 0; r < R; r++) if (lens[r] === L) { c++; for (let d = 0; d < Dm; d++) mean[d] += S[r * Dm + d]; }
    for (let r = 0; r < R; r++) if (lens[r] === L) for (let d = 0; d < Dm; d++) S[r * Dm + d] -= mean[d] / c;
  }
  for (let r = 0; r < R; r++) { let q = 0; for (let d = 0; d < Dm; d++) q += S[r * Dm + d] ** 2; q = Math.sqrt(q) || 1; for (let d = 0; d < Dm; d++) S[r * Dm + d] /= q; }
  const row = new Map(ids.map((id, r) => [id, r])), byItem = D.items.id.map((id) => (row.has(id) ? row.get(id) : -1));
  return { cos: (a, b) => { const x = byItem[a], y = byItem[b]; if (x < 0 || y < 0) return null; let s = 0; for (let d = 0; d < Dm; d++) s += S[x * Dm + d] * S[y * Dm + d]; return s; }, made: FRESH.TITLE_SPACE + ', centred by lens' };
}
export function buildFresh({ D, M, CA, PICKS, urlOf }, space, titles, NM = M.NM) {   // NM: months up to (a check can end the data earlier)
  const P = PICKS.prepare(M), R0 = NM - FRESH.RECENT, S = P.SRCI;
  const research = (v) => S[v] === 1 || S[v] === 2;
  const stand = (v) => (P.RK[v] > 0 && M.SG[v] > 0 ? (P.RK[v] - 1) / P.RGN[v] : 1);
  const works = []; for (let v = 0; v < M.N; v++) if (!M.TW[v]) works.push(v);
  const Dm = space.dim, cos = (a, b) => { const x = space.vec(a), y = space.vec(b); let s = 0; for (let d = 0; d < Dm; d++) s += x[d] * y[d]; return s; };
  const nearest = (v, pool) => { let b1 = -2, w1 = -1; for (const w of pool) { const s = cos(v, w); if (s > b1 || (s === b1 && w < w1)) { b1 = s; w1 = w; } } return [b1, w1]; };
  const cands = [];
  const venue = works.filter((v) => S[v] === 1), hitsThen = works.filter((v) => !research(v) && stand(v) < FRESH.THEN_HIT);
  const tryPair = (dir, v, pool) => {
    const [c, w] = nearest(v, pool.filter((x) => M.MP[x] <= M.MP[v] - FRESH.GAP));
    const t = w >= 0 && c >= FRESH.PAIR_COS ? titles.cos(v, w) : null;
    if (t != null && t >= FRESH.TITLE_COS) cands.push({ dir, now: v, then: w, cos: c, tcos: t, gap: M.MP[v] - M.MP[w] });
  };
  for (const v of works) if (M.MP[v] >= R0 && M.MP[v] < NM) { if (!research(v) && stand(v) < FRESH.HIT) tryPair('echo', v, venue); else if (research(v)) tryPair('lag', v, hitsThen); }
  cands.sort((a, b) => (b.cos + b.tcos) - (a.cos + a.tcos) || a.now - b.now);
  const keep = orderPairs(cands);
  const month = (v) => { const [y, m] = D.meta.months[M.MP[v]].split('-'); return MON[+m - 1] + ' ' + y; };
  const kS = (x) => (x >= 1e6 ? (x / 1e6).toFixed(x >= 1e7 ? 0 : 1).replace(/\.0$/, '') + 'M' : x >= 1e4 ? Math.round(x / 1e3) + 'k' : x >= 1e3 ? (x / 1e3).toFixed(1).replace(/\.0$/, '') + 'k' : String(Math.round(x)));
  // where a work comes from, with its count where the count means something: "1,293 points on Hacker News", "CHI 2026"
  const what = (v) => { const s = S[v], x = M.SG[v], g = P.GRP[v] >= 0 ? P.gNames[P.GRP[v]] : D.series[M.SE[v]].name;
    if (s === 3) return x.toLocaleString('en-US') + ' points on Hacker News';
    if (s === 0 || s === 5) return (x > 0 ? kS(x) + ' views, ' : '') + g;
    if (s === 2) return 'arXiv preprint';
    return D.series[M.SE[v]].name; };
  const work = (v) => ({ id: M.ID[v], title: D.items.t[v], url: urlOf(v), what: what(v), month: month(v), side: research(v) ? 'research' : 'builders' });
  const pairs = keep.map((p) => ({ dir: p.dir, cos: Math.round(p.cos * 1000) / 1000, tcos: Math.round(p.tcos * 1000) / 1000, gap: p.gap,
    now: work(p.now), then: { ...work(p.then), lead: (research(p.then) ? 'Research' : 'Builders') + ', ' + p.gap + ' months earlier:' }, ...(p.lifted ? { lifted: true } : {}) }));
  return { from: D.meta.months[R0], to: D.meta.months[NM - 1], start: D.meta.months[0], candidates: cands.length, rule: { ...FRESH }, pairs };
}

if (import.meta.url === 'file://' + process.argv[1]) {
  const A = loadAtlas();
  const space = loadSpace(A.D, corpus);
  const t0 = Date.now();
  const { places, findings, home, homeNear, sameU32, counts, nearSeconds } = buildPicks(A, space);
  const fresh = buildFresh(A, space, loadTitleSpace(A.D, corpus));
  const atlasFile = path.join(ROOT, 'atlas-v4', 'atlas.v1.json');
  const out = {
    version: 'picks.v1',
    made: 'scripts/launch/build_picks.mjs with atlas-v4/src/picks.js; closeness by text: ' + space.made,
    atlas: { version: A.D.version, sha256: crypto.createHash('sha256').update(fs.readFileSync(atlasFile)).digest('hex').slice(0, 16) },
    n: N_PICKS, rule: A.PICKS.RULE, counts, findings, fresh, places, home: Buffer.from(home.buffer).toString('base64'), homeNear: Buffer.from(homeNear).toString('base64'),
    same: Buffer.from(sameU32.buffer).toString('base64') };
  const file = path.join(ROOT, 'atlas-v4', 'picks.v1.json');
  fs.writeFileSync(file, JSON.stringify(out));
  const np = Object.values(places).map((p) => p.picks.length);
  console.log(`${file} ${(fs.statSync(file).size / 1e3).toFixed(0)} kB in ${Date.now() - t0} ms: ${np.length} places, picks per place ${Math.min(...np)} to ${Math.max(...np)}, ${np.filter((x) => x < 3).length} under 3`);
  console.log(`text neighbours for homeNear: ${nearSeconds.toFixed(1)} s; peak memory ${(process.resourceUsage().maxRSS / 1024).toFixed(0)} MB`);
  for (const f of findings) console.log(`${f.title}: ${f.places.map((p) => p.name + ' ' + Math.round(100 * p.share) + '%').join('; ')}`);
  console.log('counts', JSON.stringify(counts));
  console.log(`echoes ${fresh.from} to ${fresh.to}: ${fresh.candidates} candidate pairs, ${fresh.pairs.length} kept`);
  for (const p of fresh.pairs) console.log(`  ${p.dir}${p.lifted ? ' (moved up)' : ''} ${p.cos} ${p.tcos} ${p.now.title} (${p.now.what}, ${p.now.month})\n     ${p.then.lead} ${p.then.title} (${p.then.what})`);
  for (const key of (opt('--show', '') || '').split(',').filter(Boolean)) {
    const p = places[key];
    console.log(`\n== ${key} ${p.name} (${p.works} works, ${Math.round(100 * p.share)}% research)`);
    for (const x of p.picks) console.log(`  [${x.source}] ${x.title}\n     ${x.reason}\n     ${x.url}  centre ${x.centre}`);
  }
}
