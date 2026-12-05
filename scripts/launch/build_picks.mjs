// Picks for every place on the map, and three findings, by the page's own code (atlas-v4/src/picks.js and model.js).
//
//   node scripts/launch/build_picks.mjs [--corpus DIR] [--show c:11,r:2]
//
// Reads atlas-v4/atlas.v1.json and the text embedding named in corpus/map.json (corpus/work/*.npy, read only; in a
// worktree pass --corpus /home/pk/Development/ai-canon-atlas/corpus). Writes atlas-v4/picks.v1.json:
//   places   "c:ID" (64 clusters) and "r:ID" (14 regions): name, works, research share, picks (id, title, url, source,
//            side, date, signal, reason, centre, near, loose)
//   findings three, three places each, by the share of research among a place's works (as the page counts it)
//   home     base64 of a little-endian uint16 per item: its closeness to its own cluster's centre by text (share of
//            the cluster closer to the centre, times 65535); homeNear: a byte per item, the share of its 15 nearest
//            works by text in its own cluster (times 255; 0 outside the cluster's central third). With them the page
//            runs picksFor live on any set (PICKS.fromArrays), and gets the same picks for a cluster as this build.
//   same     base64 of little-endian uint32 pairs (a, b): two works of one cluster whose texts are PICKS.SAME or closer
//            (cosine), so the page passes over the second as the build does (one story once)
//   rule     PICKS.RULE, the words for the Method page
// Run it inside the memory cap: the embedding is 52 MB and is held as float32.
//
// Why "at the core of a place" by text, and not another on-topic test (5 Dec 2026, place "Voice agents, speech and
// audio" and "EEG, brain-computer interfaces and emotion"; see the commit that added this file):
//   - no test: the highest-signal story in Voice was "Kagi Translate now supports LinkedIn Speak"; in EEG, "Neural
//     networks are clean" and "OpenAI GPT-6 Astra breaks Enigma message".
//   - map neighbours (half of a work's 12 nearest dots in the place): those EEG stories sit among EEG dots and passed.
//   - the place's own phrases in the work: rejected them, but also "FFmpeg 8.0 adds Whisper support" and "Voxtral
//     Transcribe 2", whose short titles carry no phrase.
//   - text neighbours (half of the 15 nearest by text in the place): Kagi passed at 8 of 15.
//   - closeness to the place's centre by text, the central third: rejects all four, keeps Whisper, Voxtral, Kitten TTS.
//     But in the reader test (scripts/launch/reader_sample.mjs, seed 20261205) 3 of 10 places still had an off-topic
//     pick: short, generic texts (YC one-liners, a podcast with no description) sit near any place's centre.
//   - both, the central third AND half of the 15 text neighbours in the place (the rule now): 9 of 10 clean on that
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
//   - none of the top phrases AND under 80% of the 15 neighbours in the place (the rule now): 7 of 27, 20 of 317,
//     about four times as likely to drop a flagged pick as a good one, the best ratio of those tried.
//   - one story once, cosine 0.75 or more to a pick already taken: 2 of the 4 repeats and 2 of 317 (0.8: 1 and 0).
//   Rebuilt with both: 7 of 27 off-topic and 3 of 4 repeats drop, 23 of 317 unflagged picks change. What is left is
//   mostly a name that covers part of its place (c:28 "Supply chains" holds GPU compute markets; c:45 "GPUs" holds
//   Gemini and Gemma releases, both among its top phrases): a naming fix, not a picks rule.
// Takes about 2 minutes: the text neighbours are found by brute force for the works the rule looks at.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { ROOT, loadAtlas, loadSpace, placeItems } from './atlas_node.mjs';

const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const corpus = opt('--corpus', path.join(ROOT, 'corpus'));
const N_PICKS = 5, REGION_HALF = 0.5;

export function buildPicks({ D, M, CA, PICKS, urlOf }, space) {
  const NM = M.NM, all = [0, NM - 1];
  const P = PICKS.prepare(M);
  // the share of a work's 15 nearest works by text inside the set
  const near = (v, inSet) => { const nn = space.neighbours(v); return nn.filter((w) => inSet[CA.workOf(M, w)]).length / nn.length; };
  // closeness of every work to its own cluster's centre by text
  const home = new Uint16Array(M.N).fill(65535), H = 65535;
  const worksOfCluster = D.clusters.map((c) => CA.worksOf(M, placeItems(M, 'c', c.id)).filter((v) => !M.TW[v]));
  for (const ws of worksOfCluster) for (const [v, s] of space.centre(ws)) home[v] = Math.floor(s * H);   // floor keeps "< 1/3" exact
  // the share of a work's text neighbours in its own cluster, for the works in their cluster's central third (else 0)
  const homeNear = new Uint8Array(M.N);
  for (const ws of worksOfCluster) {
    const inC = new Uint8Array(M.N); for (const v of ws) inC[v] = 1;
    for (const v of ws) if (home[v] / H < PICKS.CENTRE) homeNear[v] = Math.round(255 * near(v, inC));
  }
  for (const [t, v] of D.twins) { home[t] = home[v]; homeNear[t] = homeNear[v]; }
  // one story once: two works whose texts are PICKS.SAME or closer (cosine); the page gets the pairs inside each cluster
  const Dm = space.dim, cos = (a, b) => { const x = space.vec(a), y = space.vec(b); let s = 0; for (let d = 0; d < Dm; d++) s += x[d] * y[d]; return s; };
  const sameMemo = new Map();
  const same = (a, b) => { const k = a < b ? a + ':' + b : b + ':' + a; if (!sameMemo.has(k)) sameMemo.set(k, cos(a, b) >= PICKS.SAME); return sameMemo.get(k); };
  const pairs = [];
  for (const ws of worksOfCluster) for (let x = 0; x < ws.length; x++) for (let y = x + 1; y < ws.length; y++) if (same(ws[x], ws[y])) pairs.push(Math.min(ws[x], ws[y]), Math.max(ws[x], ws[y]));
  const sameU32 = new Uint32Array(pairs);
  // a region: central in its own cluster, and in the half of the region closest to the region's centre (else 1, out)
  const regionCentre = (works) => { const rc = space.centre(works); return new Map(works.map((v) => [v, rc.get(v) < REGION_HALF ? home[v] / H : 1])); };
  const pick = (p) => ({ id: p.id, title: D.items.t[p.i], url: urlOf(p.i), source: p.source, side: p.side, date: D.items.d[p.i],
    signal: p.signal, reason: p.reason, centre: p.centre, near: p.near, ...(p.loose ? { loose: true } : {}), ...(p.wide ? { wide: true } : {}) });
  const places = {};
  const shareOf = (kind, id) => {
    const fm = new Uint8Array(M.N);
    for (const i of placeItems(M, kind, id)) fm[i] = 1;
    const S = CA.focusCount(M, fm, all, null, null);
    return { works: S.n, research: S.r, share: S.share };
  };
  for (const c of D.clusters) {
    const p = PICKS.picksFor(M, placeItems(M, 'c', c.id), N_PICKS, { centre: space.centre, near, same, topic: (v) => PICKS.topicCount(M, c.phrases, v) });
    places['c:' + c.id] = { kind: 'cluster', id: c.id, code: c.code, name: c.name, region: c.region, ...shareOf('c', c.id), picks: p.map(pick) };
  }
  for (const r of D.regions) {
    // no coreOf (launch review F2): a region's reasons speak of its own core, never one of its clusters'
    const p = PICKS.picksFor(M, placeItems(M, 'r', r.id), N_PICKS, { centre: regionCentre, near, same, topic: (v) => PICKS.topicCount(M, r.phrases, v) });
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
  return { places, findings, home, homeNear, sameU32, counts, P };
}

/* ---------- the fresh start: recent works (5 Dec 2026, Peter: "it should be more recent stuff") ----------
   The last RECENT months of the data, by each work's first public month (a venue paper with an earlier preprint counts
   at the preprint). Two things a first screen can show, both by code:
   pairs   a recent work and the nearest work by text from the other side (research or builders), published GAP or more
           months before it. echo: a recent builder hit (top tenth of its own group: points on Hacker News, views within
           a talk event or a show) and the nearest venue paper (CHI, UIST, DIS, IUI, CSCW, C&C). lag: a recent research
           work and the nearest builder hit (top quarter of its group). A pair counts only at cosine PAIR_COS or more and
           when the older work is among the recent work's 15 nearest works of all, so it is a real neighbour, not the best
           of a poor lot. One pair per work, best cosine first.
   rising  the words on the map (a phrase where its works crowd) with more works in the recent months than the year
           before predicts for the same mix of sources: each source family (a venue, a talk event, else a stream) gives
           expected = its works under the word in the year before / all its works that year * all its works now. */
export const FRESH = { RECENT: 3, GAP: 6, PAIR_COS: 0.5, HIT: 0.1, THEN_HIT: 0.25, K: 15, MIN_RISING: 8, N_PAIRS: 6, N_RISING: 8 };
export function buildFresh({ D, M, CA, PICKS }, space) {
  const P = PICKS.prepare(M), NM = M.NM, R0 = NM - FRESH.RECENT, S = P.SRCI;
  const research = (v) => S[v] === 1 || S[v] === 2;
  const stand = (v) => (P.RK[v] > 0 && M.SG[v] > 0 ? (P.RK[v] - 1) / P.RGN[v] : 1);
  const works = []; for (let v = 0; v < M.N; v++) if (!M.TW[v]) works.push(v);
  const recent = works.filter((v) => M.MP[v] >= R0);
  const Dm = space.dim, cos = (a, b) => { const x = space.vec(a), y = space.vec(b); let s = 0; for (let d = 0; d < Dm; d++) s += x[d] * y[d]; return s; };
  const nearest = (v, list) => { let best = -2, bw = -1; for (const w of list) { const s = cos(v, w); if (s > best || (s === best && w < bw)) { best = s; bw = w; } } return [best, bw]; };
  const pairs = [];
  const venue = works.filter((v) => S[v] === 1), hitsThen = works.filter((v) => !research(v) && stand(v) < FRESH.THEN_HIT);
  const tryPair = (dir, v, pool) => {
    const [c, w] = nearest(v, pool.filter((x) => M.MP[x] <= M.MP[v] - FRESH.GAP));
    if (w >= 0 && c >= FRESH.PAIR_COS && space.neighbours(v, FRESH.K).includes(w)) pairs.push({ dir, now: v, then: w, cos: c, gap: M.MP[v] - M.MP[w] });
  };
  for (const v of recent) if (!research(v) && stand(v) < FRESH.HIT) tryPair('echo', v, venue);
  for (const v of recent) if (research(v)) tryPair('lag', v, hitsThen);
  pairs.sort((a, b) => b.cos - a.cos || a.now - b.now);
  const used = new Set(), keep = { echo: [], lag: [] };
  for (const p of pairs) { if (used.has(p.then) || used.has(p.now) || keep[p.dir].length >= FRESH.N_PAIRS) continue; used.add(p.then); used.add(p.now); keep[p.dir].push(p); }
  const pairOut = (p) => ({ dir: p.dir, now: M.ID[p.now], then: M.ID[p.then], cos: Math.round(p.cos * 1000) / 1000, gap: p.gap });
  // rising words
  const famKey = (v) => { const s = S[v]; if (s === 1) return 'v' + D.series[M.SE[v]].name.replace(/\s*\d{4}$/, '');
    if (s === 0) for (const g of ['aie', 'config', 'hatch']) { const b = M.gBit.get(g); if (b != null && (M.MASK[v] & (1 << b))) return 't' + g; }
    return 's' + s; };
  const fk = new Map(), FAM = new Int32Array(M.N); for (const v of works) { const k = famKey(v); if (!fk.has(k)) fk.set(k, fk.size); FAM[v] = fk.get(k); }
  const NF = fk.size, P0 = R0 - 12, totR = new Array(NF).fill(0), totP = new Array(NF).fill(0);
  for (const v of works) { if (M.MP[v] >= R0) totR[FAM[v]]++; else if (M.MP[v] >= P0) totP[FAM[v]]++; }
  const termR = (j) => (D.term_levels ? D.term_levels[D.terms[j][7] || 0][0] : D.term_r);
  const rising = D.terms.map((q, j) => {
    const ids = CA.spotWorks(M, q[0], q[1], q[2], termR(j)), r = new Array(NF).fill(0), p = new Array(NF).fill(0);
    for (const v of ids) { if (M.MP[v] >= R0) r[FAM[v]]++; else if (M.MP[v] >= P0) p[FAM[v]]++; }
    let n = 0, prior = 0, exp = 0;
    for (let f = 0; f < NF; f++) { prior += p[f]; if (totP[f]) { n += r[f]; exp += (p[f] / totP[f]) * totR[f]; } }   // a family new in the window has no expectation: left out of both
    const top = ids.filter((v) => M.MP[v] >= R0).sort((a, b) => stand(a) - stand(b) || (M.SG[b] || 0) - (M.SG[a] || 0) || a - b);
    return { j, phrase: q[0], n, exp: Math.round(exp * 10) / 10, prior, lift: (n + 1) / (exp + 1), top: top.slice(0, 3).map((v) => M.ID[v]) };
  }).filter((x) => x.n >= FRESH.MIN_RISING).sort((a, b) => b.lift - a.lift || b.n - a.n || a.j - b.j);
  const seenPh = new Set(), risingOut = [];
  for (const x of rising) { if (seenPh.has(x.phrase) || risingOut.length >= FRESH.N_RISING) continue; seenPh.add(x.phrase); risingOut.push({ ...x, lift: Math.round(x.lift * 100) / 100 }); }
  return { from: D.meta.months[R0], to: D.meta.months[NM - 1], prior: [D.meta.months[P0], D.meta.months[R0 - 1]], rule: { ...FRESH },
    pairs: [...keep.echo, ...keep.lag].map(pairOut), rising: risingOut };
}

if (import.meta.url === 'file://' + process.argv[1]) {
  const A = loadAtlas();
  const space = loadSpace(A.D, corpus);
  const t0 = Date.now();
  const { places, findings, home, homeNear, sameU32, counts } = buildPicks(A, space);
  const fresh = buildFresh(A, space);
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
  for (const f of findings) console.log(`${f.title}: ${f.places.map((p) => p.name + ' ' + Math.round(100 * p.share) + '%').join('; ')}`);
  console.log('counts', JSON.stringify(counts));
  console.log('fresh', fresh.from, 'to', fresh.to, JSON.stringify(fresh.pairs), JSON.stringify(fresh.rising.map((x) => [A.D.vocab[x.phrase][0], x.n, x.exp])));
  for (const key of (opt('--show', '') || '').split(',').filter(Boolean)) {
    const p = places[key];
    console.log(`\n== ${key} ${p.name} (${p.works} works, ${Math.round(100 * p.share)}% research)`);
    for (const x of p.picks) console.log(`  [${x.source}] ${x.title}\n     ${x.reason}\n     ${x.url}  centre ${x.centre}`);
  }
}
