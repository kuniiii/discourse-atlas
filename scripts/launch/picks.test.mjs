// Tests for atlas-v4/src/picks.js and atlas-v4/picks.v1.json.   node --test scripts/launch/
// 1. A small fixed fixture: the rule, case by case.  2. The built file against the atlas: links, reasons, caps, parity.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
import { ROOT, loadModules, loadAtlas, placeItems } from './atlas_node.mjs';

/* ---------- 1. the fixture ---------- */
const b64 = (typed) => Buffer.from(typed.buffer).toString('base64');
const OLD = new Set(['H1', 'T1']);                       // from the first month; every other work is from the last
const PHR = { T1: [0, 1], T2: [0, 1], T3: [0], T4: [0, 1], V1: [0, 1], V2: [0, 1], V3: [0, 1], A1: [2], H1: [0], H2: [0], H3: [0, 1], Y2: [0, 1] };   // the top phrases a work carries
const PHRASES = [[0, 9, 2], [1, 8, 2], [2, 1, 2]];       // the place's phrase list, as a cluster of the atlas has it
function fixture() {
  // [id, stream, series, title, signal, closeness to the set's centre, share of text neighbours in the set]
  const rows = [
    ['T1', 0, 0, 'Talk one', 100, 0.10, 1], ['T2', 0, 0, 'Talk two', 90, 0.20, 1], ['T3', 0, 0, 'Talk three', 80, 0.30, 1],
    ['T4', 0, 0, 'Talk far away', 5000, 0.90, 1],                                       // most viewed, in the farthest fifth
    ['V1', 1, 1, 'Paper one', 10, 0.05, 1], ['V2', 1, 1, 'Paper two', 10, 0.06, 1], ['V3', 1, 1, 'Paper zero', 0, 0.01, 1],
    ['A1', 2, 2, 'Preprint one', null, 0.02, 1], ['A2', 2, 2, '', null, 0.06, 1],        // A2 is the preprint of V2
    ['H1', 3, 3, 'Show HN: Same thing', 900, 0.15, 1], ['H2', 3, 3, 'Same thing', 800, 0.16, 1],   // one title twice
    ['H3', 3, 3, 'Story three', 700, 0.25, 1], ['H4', 3, 3, 'Generic story', 950, 0.12, 0.2],    // most upvoted, no top phrase and its neighbours are elsewhere
    ['Y1', 4, 4, 'Generic co: AI for all', null, 0.00, 0.1], ['Y2', 4, 4, 'Voice co: voice data', null, 0.03, 0.8],
  ];
  // 30 filler stories with small counts, none of them carrying a top phrase
  for (let k = 0; k < 30; k++) rows.push(['F' + k, 3, 3, 'Filler ' + k, 160 + k, 0.5 + k / 100, 1]);
  const N = rows.length, col = (f) => rows.map(f);
  const off = new Uint32Array(N + 1), flat = [];
  rows.forEach((r, i) => { for (const t of PHR[r[0]] || []) flat.push(t); off[i + 1] = flat.length; });
  const D = {
    version: 'atlas.v1', meta: { months: ['2025-09', '2025-10', '2025-11', '2025-12', '2026-01'], weights: [0, 1, 0.2753, 0.3194] },
    groups: [{ key: 'aie' }, { key: 'research' }],
    series: [{ stream: 0, name: 'Europe 2026' }, { stream: 1, name: 'CHI 2025' }, { stream: 2, name: 'arXiv cs.HC' }, { stream: 3, name: 'Hacker News' }, { stream: 4, name: 'YC W26' }],
    clusters: [{ region: 0 }], regions: [{}], vocab: [['voice agent', 'voice agents', 0], ['speech', 'speech', 0], ['latency', 'latency', 0]], currents: [],
    twins: [[8, 5]],
    url_prefixes: ['https://example.org/'],
    items: { id: col((r) => r[0]), x: col(() => 5000), y: col(() => 5000), c: col(() => 0),
      l: col((r) => [0, 1, 1, 2, 3][r[1]]), m: col((r) => (r[1] === 0 ? 1 : r[1] <= 2 ? 2 : 0)), t: col((r) => r[3]), p: col(() => 0),
      u: col((r) => r[0]), d: col((r) => (OLD.has(r[0]) ? '2025-09' : '2026-01')), s: col(() => 0), sg: col((r) => r[4]), w: col((r) => (r[1] === 1 ? 1 : 2)),
      mo: col((r) => (OLD.has(r[0]) ? 0 : 4)), se: col((r) => r[2]) },
    ph: { off: b64(off), flat: b64(Uint16Array.from(flat)) },
  };
  const { CA, PICKS } = loadModules();
  const M = CA.model(D);
  const centre = () => new Map(rows.map((r, i) => [i, r[5]]));
  const near = (v) => rows[v][6];
  const idx = (id) => rows.findIndex((r) => r[0] === id);
  const set = (...ids) => ids.map(idx);
  return { D, M, CA, PICKS, centre, near, idx, set, all: rows.map((_, i) => i) };
}
const NEW_H3 = 'New and strong (Jan 2026): 700 points, more than 88% of the 34 Hacker News stories on this map.';
const lines = (p) => Object.fromEntries(p.map((x) => [x.id, x.reason]));

test('fixture: a "most" pick passes the on-topic test, and its line gives its rank, not the rule', () => {
  const { M, PICKS, centre, near, all } = fixture();
  const p = PICKS.picksFor(M, all, 5, { centre, near }), r = lines(p);
  assert.deepEqual(p.map((x) => x.id), ['H1', 'T1', 'H3']);
  assert.deepEqual(p.map((x) => x.job), ['most', 'most', 'new and strong']);
  // H4 has more points and T4 more views: neither passes the test, and the lines give the rank only
  assert.equal(r.H1, '900 points, 2nd of the 34 Hacker News stories here.');
  assert.equal(r.T1, '100 views, 2nd of the 4 talks here.');
  // H2 stands higher on the map than H3, and has the title of a pick: one story once
  assert.equal(r.H3, NEW_H3);
  assert.deepEqual([p[0].rank, p[0].of, p[0].signal], [2, 34, 900]);
  // Research holds 4 of the 44 works, under a fifth, and has fewer than COUNTED counted works: no pick of its own
  assert.ok(p.every((x) => x.side === 'builders'));
  assert.ok(p.every((x) => x.centre < 1 - PICKS.MIN_FIT && x.near >= PICKS.NEAR_WIDE));
});

test('fixture: both groups when the smaller one holds a fifth or more; "Most" lines first; a tie is said', () => {
  const { M, PICKS, centre, near, set } = fixture();
  const ids = set('V1', 'V2', 'V3', 'A1', 'T1', 'T2', 'T3', 'H3');
  const p = PICKS.picksFor(M, ids, 5, { centre, near }), r = lines(p);
  assert.deepEqual(p.map((x) => x.id + ' ' + x.job), ['T1 most', 'V1 smaller group', 'H3 new and strong']);
  assert.equal(r.T1, 'Most viewed talk in this place: 100 views.');
  assert.equal(r.V1, 'Joint most cited venue paper in this place: 10 citations.');   // V2 has 10 too; V3 has none
  assert.equal(r.H3, NEW_H3);
  // the words for a set that is not a whole place
  const box = lines(PICKS.picksFor(M, ids, 5, { centre, near, here: 'in this box', own: true }));
  assert.equal(box.T1, 'Most viewed talk in this box: 100 views.');
  assert.equal(box.V1, 'Joint most cited venue paper in this box: 10 citations.');
});

test('fixture: the smaller group with no count gives its closest work; a job on a pick adds words to it', () => {
  const { M, PICKS, centre, near, set } = fixture();
  const ids = set('A1', 'T1', 'T2', 'T3');
  const r = lines(PICKS.picksFor(M, ids, 5, { centre, near }));
  assert.deepEqual(Object.keys(r), ['T1', 'A1']);
  assert.equal(r.A1, 'This place\'s only arXiv preprint. No count for arXiv preprints. Also new here (Jan 2026).');
  const live = lines(PICKS.picksFor(M, ids, 5, { centre, near, here: 'among these works', own: true }));
  assert.equal(live.T1, 'Most viewed talk among these works: 100 views.');
  assert.equal(live.A1, 'The only arXiv preprint among these works. No count for arXiv preprints. Also new here (Jan 2026).');
  // a count of zero shows on the work's row ("0 citations"), so its line does not say it has no count
  const z = lines(PICKS.picksFor(M, set('V3', 'T1', 'T2', 'T3'), 5, { centre, near }));
  assert.equal(z.V3, 'This place\'s only venue paper. Also new here (Jan 2026).');
  // a place cut down by a filter: a pick is the closest of those works, not of the whole place
  const cut = lines(PICKS.picksFor(M, set('T1', 'T2', 'T3'), 5, { centre, near, phrases: PHRASES, here: 'among these works' }));
  assert.equal(cut.T1, 'Most viewed talk among these works: 100 views. Also the closest of these works to what this place is about.');
  assert.equal(cut.T2, 'New here (Jan 2026): one of 2 of these works out since November.');
});

test('fixture: an area with a higher bar (meta.page.strong) calls a work new and strong only above it', () => {
  const { M, PICKS, centre, near, all } = fixture();
  M.A.strong = 0.9;   // H3's 700 points beat 88% of the stories
  const p = PICKS.picksFor(M, all, 5, { centre, near });
  assert.ok(!p.some((x) => /strong/.test(x.job + x.reason)), JSON.stringify(lines(p)));
});

test('fixture: closest to what the place is about; a top phrase or the neighbours pass the test; one story once', () => {
  const { M, PICKS, centre, near, all, idx } = fixture();
  const CLOSE = 'losest to this place\'s middle ', OF = 'of the 8 works here with two or more top phrases ("voice agents", "speech").';
  const p = PICKS.picksFor(M, all, 5, { centre, near, phrases: PHRASES }), r = lines(p);
  assert.deepEqual(p.map((x) => x.id + ' ' + x.job), ['H1 most', 'T1 most', 'V3 closest', 'H3 new and strong']);
  assert.equal(r.V3, 'C' + CLOSE + OF);
  const v3 = p.find((x) => x.id === 'V3');
  assert.deepEqual([v3.signal, v3.rank, v3.of, v3.topic], [0, null, null, 2], 'a count of zero is no count');
  // V3 almost the same text as the pick H1: the next closest takes the job, and its line gives its place
  const same = (a, b) => (a === idx('H1') && b === idx('V3')) || (a === idx('V3') && b === idx('H1'));
  const q = PICKS.picksFor(M, all, 5, { centre, near, phrases: PHRASES, same }), rq = lines(q);
  assert.deepEqual(q.map((x) => x.id), ['H1', 'T1', 'Y2', 'H3']);
  assert.equal(rq.Y2, '2nd c' + CLOSE + OF);
  // H4 carries no top phrase: out while its neighbours lie elsewhere, the most upvoted once they are in the place
  const near1 = (v) => (v === idx('H4') ? 1 : near(v));
  const w = lines(PICKS.picksFor(M, all, 5, { centre, near: near1, phrases: PHRASES }));
  assert.equal(w.H4, 'Most upvoted Hacker News story in this place: 950 points. Also new and strong (Jan 2026).');
  assert.ok(!('H1' in w), 'H1 and H3 are not the most upvoted any more: ' + Object.keys(w).join(','));
  // phrases alone decide when there is no neighbour measure: the fillers carry none
  const t = PICKS.picksFor(M, all, 5, { centre, phrases: PHRASES });
  assert.ok(t.every((x) => x.topic >= 1) && !t.some((x) => /^F/.test(x.id)));
  assert.ok(PICKS.TOPIC > 0 && PICKS.NEAR_WIDE > 0.5 && PICKS.SAME < 1 && PICKS.MIN_FIT > 0);
});

test('fixture: when none of a kind\'s top TOP_N passes, its most counted work in the third nearest the middle', () => {
  const { M, PICKS, centre, near, all, idx } = fixture();
  const far = new Set([0, 1, 2, 3, 4].map((k) => idx('F' + k)));
  for (const v of far) M.SG[v] += 2000;                                   // five stories with the most points, all in the farthest fifth
  const centre2 = () => { const m = centre(); for (const v of far) m.set(v, 0.85); return m; };
  const near1 = (v) => (v === idx('H4') ? 1 : near(v));
  const p = PICKS.picksFor(M, all, 5, { centre: centre2, near: near1 }), r = lines(p);
  assert.deepEqual(p.map((x) => x.id), ['H4', 'T1']);
  assert.equal(p[0].rank, PICKS.TOP_N + 1);
  assert.equal(r.H4, 'Most upvoted of the 4 Hacker News stories near this place\'s middle: 950 points. Also new and strong (Jan 2026).');
});

test('fixture: a preprint given in place of its paper, one citation, the cap, empty sets', () => {
  const { M, PICKS, centre, near, all, idx, set } = fixture();
  const p = PICKS.picksFor(M, set('A2', 'T2'), 5, { centre, near });
  assert.deepEqual(p.map((x) => x.id), ['V2']);
  assert.equal(p[0].reason, 'Most cited venue paper in this place: 10 citations. Also new here (Jan 2026).');
  assert.equal(PICKS.picksFor(M, [], 5, { centre, near }).length, 0);
  assert.deepEqual(PICKS.picksFor(M, all, 2, { centre, near, phrases: PHRASES }).map((x) => x.id), ['H1', 'T1']);
  assert.throws(() => PICKS.picksFor(M, [idx('T1')], 5, {}), /opts.centre/);
  const f = fixture();
  f.M.SG[f.idx('V1')] = 1; f.M.SG[f.idx('V2')] = 0;
  const r = lines(f.PICKS.picksFor(f.M, f.set('V1', 'T1', 'T2', 'T3'), 5, { centre: f.centre, near: f.near }));
  assert.equal(r.V1, 'Most cited venue paper in this place: 1 citation. Also new here (Jan 2026).');
});

/* ---------- 2. the built file ---------- */
const PF = path.join(ROOT, 'atlas-v4', 'picks.v1.json');
const PJ = JSON.parse(fs.readFileSync(PF, 'utf8'));
const A = loadAtlas();
// what the page gets with the file: each work's closeness to the middle of its own cluster, the share of its nearest
// works by text in that cluster, and the pairs of works that tell one story
const HOME = new Uint16Array(Buffer.from(PJ.home, 'base64').buffer.slice(0));
const NEAR = new Uint8Array(Buffer.from(PJ.homeNear, 'base64'));
const SAME32 = new Uint32Array(Buffer.from(PJ.same, 'base64').buffer.slice(0));
const SAMESET = new Set(); for (let k = 0; k + 1 < SAME32.length; k += 2) { SAMESET.add(SAME32[k] + ':' + SAME32[k + 1]); SAMESET.add(SAME32[k + 1] + ':' + SAME32[k]); }
const IDX = new Map(A.D.items.id.map((x, i) => [x, i]));
const KIND = ['talk', 'venue paper', 'arXiv preprint', 'Hacker News story', 'YC company', 'podcast episode'];
const KINDS = ['talks', 'venue papers', 'arXiv preprints', 'Hacker News stories', 'YC companies', 'podcast episodes'];
const kindOf = (v) => A.D.series[A.M.SE[v]].stream;
const counted = (v) => A.M.SG[v] > 0;
const worksIn = (key) => { const [k, id] = key.split(':'); return A.CA.worksOf(A.M, placeItems(A.M, k, +id)).filter((v) => !A.M.TW[v]); };
const carried = (c, v) => { const own = A.M.WPH.get(v) || Array.from(A.M.flat.subarray(A.M.off[v], A.M.off[v + 1])); return c.phrases.slice(0, A.PICKS.TOPIC).filter((x) => own.includes(x[0])).length; };
const fitOf = (v) => HOME[v] / 65535;
// the on-topic test of a cluster, written here apart from picks.js
const onTopic = (c, v) => fitOf(v) < 1 - A.PICKS.MIN_FIT && !!A.PICKS.normTitle(A.D.items.t[v]) && (carried(c, v) >= 1 || NEAR[v] / 255 >= A.PICKS.NEAR_WIDE - 1e-9);
const num = (s) => { const m = /^([\d,.]+)([kM]?)/.exec(s); return parseFloat(m[1].replace(/,/g, '')) * (m[2] === 'k' ? 1e3 : m[2] === 'M' ? 1e6 : 1); };
// every form a reason line may take
const COUNT = '[\\d,.]+[kM]? (?:views|points|citations?)', N_ = '[\\d,]+', ORD = '\\d+(?:st|nd|rd|th)', MON = '[A-Z][a-z]{2} \\d{4}', PL = '(?:place|region)';
const K1 = '(?:' + KIND.join('|') + ')', KS = '(?:' + KINDS.join('|') + ')', NOC = '(?: No count for (?:this one|' + KS + ')\\.)?';
const FORMS = {
  most: '(Joint m|M)ost (?:viewed|cited|upvoted) ' + K1 + ' in this ' + PL + ': ' + COUNT + '\\.',
  rank: COUNT + ', (' + ORD + ') of the (' + N_ + ') ' + KS + '( with (?:citations|points|views))? here\\.',
  third: '(Joint m|M)ost (?:viewed|cited|upvoted) of the (' + N_ + ') ' + KS + '( with (?:citations|points|views))? near this ' + PL + '\'s middle: ' + COUNT + '\\.',
  kind: '(?:This ' + PL + '\'s only ' + K1 + '|The closest to this ' + PL + '\'s middle of its (' + N_ + ') ' + KS + ')\\.' + NOC,
  closest: '(?:C|(' + ORD + ') c)losest to (?:what this ' + PL + ' is about: the only work here that carries|this ' + PL + '\'s middle of the (' + N_ + ') works here with) (two|one) or more (?:of its )?top phrases \\((?:among them )?"[^"]+"(?:, "[^"]+")?\\)\\.',
  strong: 'New and strong \\(' + MON + '\\): (' + COUNT + '), more than (\\d+)% of the (' + N_ + ') ' + KS + '( with (?:citations|points|views))? on this map\\.',
  fresh: 'New here \\(' + MON + '\\): (?:this ' + PL + '\'s only work|one of its (' + N_ + ') works) out since [A-Z][a-z]+\\.' + NOC,
};
const TAILS = '( Also the closest to what this ' + PL + ' is about\\.)?( Also new and strong \\(' + MON + '\\)\\.)?( Also new here \\(' + MON + '\\)\\.)?';
const formOf = (reason) => { for (const [name, re] of Object.entries(FORMS)) { const m = new RegExp('^' + re + TAILS + '$').exec(reason); if (m) return { name, m }; } return null; };

test('picks.v1.json: every place, links, one story once, every pick passes the on-topic test', () => {
  assert.equal(PJ.version, 'picks.v1');
  assert.equal(Object.keys(PJ.places).length, A.D.clusters.length + A.D.regions.length);
  assert.equal(HOME.length, A.M.N); assert.equal(NEAR.length, A.M.N);
  let n = 0;
  for (const [key, p] of Object.entries(PJ.places)) {
    assert.ok(p.picks.length <= PJ.n && PJ.n === A.PICKS.MAX, key);
    assert.ok(p.picks.length >= Math.min(A.PICKS.MIN, p.works), key + ' ' + p.name + ' has ' + p.picks.length + ' picks');
    const titles = p.picks.map((x) => A.PICKS.normTitle(x.title));
    assert.equal(new Set(titles).size, titles.length, key + ' holds a title twice');
    for (const a of p.picks) for (const b of p.picks) assert.ok(!SAMESET.has(IDX.get(a.id) + ':' + IDX.get(b.id)), key + ' tells one story twice: ' + a.id + ' ' + b.id);
    for (const job of ['closest', 'new and strong', 'new here']) assert.ok(p.picks.filter((x) => x.job === job).length <= 1, key + ' has two picks for the job ' + job);
    const lead = p.picks.map((x) => (/^(Joint m|M)ost /.test(x.reason) ? 0 : 1));
    assert.deepEqual(lead, lead.slice().sort(), key + ': a "Most" line stands under another line');
    for (const x of p.picks) {
      n++;
      assert.match(x.url, /^https?:\/\//, key + ' ' + x.id);
      assert.ok(IDX.has(x.id), x.id + ' is not in the atlas');
      const i = IDX.get(x.id);
      assert.equal(x.url, A.urlOf(i));
      assert.equal(x.title, A.D.items.t[i]);
      assert.ok(!A.M.TW[i], x.id + ' is a preprint sitting on its paper');
      assert.equal(x.source, KIND[kindOf(i)]);
      assert.ok(['most', 'smaller group', 'closest', 'new and strong', 'new here', 'fill'].includes(x.job), key + ' ' + x.id + ' has the job ' + x.job);
      // the test as the file states it for the pick, and for a cluster as the shipped values give it
      assert.ok(x.centre < 1 - A.PICKS.MIN_FIT && (x.topic >= 1 || x.near >= A.PICKS.NEAR_WIDE - 0.005), key + ' ' + x.id + ' does not pass the on-topic test');
      assert.ok(fitOf(i) < 1 - A.PICKS.MIN_FIT, key + ' ' + x.id + ' is in the farthest fifth of its own place');
      if (p.kind === 'cluster') assert.ok(onTopic(A.D.clusters[p.id], i), key + ' ' + x.id + ' does not pass the test by the shipped values');
      assert.equal(x.signal != null && x.signal > 0, x.rank != null, key + ' ' + x.id + ': a rank needs a count above zero');
    }
  }
  assert.ok(n > 300, 'only ' + n + ' picks');
});

test('picks.v1.json: every reason line has a known form and speaks of its own place', () => {
  const seen = {};
  for (const [key, p] of Object.entries(PJ.places)) for (const x of p.picks) {
    const f = formOf(x.reason);
    assert.ok(f, key + ' ' + x.id + ': ' + x.reason);
    seen[f.name] = (seen[f.name] || 0) + 1;
    assert.ok(!/\bcluster\b|\bspot\b|\bside\b|\u2014/.test(x.reason), key + ': ' + x.reason);
    // a region is called a region and a place a place
    assert.ok(!new RegExp('this ' + (p.kind === 'region' ? 'place' : 'region') + '\\b').test(x.reason), key + ': ' + x.reason);
    assert.equal(/^(Joint m|M)ost /.test(x.reason) || f.name === 'rank', ['most', 'smaller group'].includes(x.job) && f.name !== 'kind', key + ' ' + x.id + ' [' + x.job + ']: ' + x.reason);
    if (/No count for/.test(x.reason)) assert.ok(x.signal == null, key + ' ' + x.id + ' shows a count on its row');
    // a line says the fact, not the rule that chose it: the test, the middle by text and the story count are the Method page's
    assert.ok(!/on-topic|did not pass|by text|own place|same story|in this data/.test(x.reason), key + ' ' + x.id + ' speaks of the rule: ' + x.reason);
  }
  for (const name of ['most', 'rank', 'closest', 'strong', 'fresh']) assert.ok(seen[name] > 0, 'no line of the form ' + name);
});

test('picks.v1.json: no "most" line is outdone by a work of its own kind in the place', () => {
  let most = 0, lower = 0, third = 0;
  for (const [key, p] of Object.entries(PJ.places)) {
    const works = worksIn(key), c = p.kind === 'cluster' ? A.D.clusters[p.id] : null;
    assert.equal(works.length, p.works, key);
    const pickIdx = p.picks.map((x) => IDX.get(x.id));
    const told = (w) => pickIdx.some((q) => SAMESET.has(q + ':' + w) || A.PICKS.normTitle(A.D.items.t[q]) === A.PICKS.normTitle(A.D.items.t[w]));
    for (const x of p.picks) {
      const v = IDX.get(x.id), f = formOf(x.reason), kind = works.filter((w) => kindOf(w) === kindOf(v)), kc = kind.filter(counted), sg = A.M.SG[v];
      const above = kc.filter((w) => A.M.SG[w] > sg), msg = key + ' ' + x.id + ': ' + x.reason;
      if (x.rank != null) { assert.equal(x.rank, above.length + 1, msg); assert.equal(x.of, kc.length, msg); }
      if (f.name === 'most') {
        most++;
        assert.equal(above.length, 0, msg + ' <- ' + above.length + ' of its kind in the place have more');
        assert.equal(f.m[1] === 'Joint m', kc.filter((w) => A.M.SG[w] === sg).length > 1, msg);
        assert.equal(num(x.reason.split(': ')[1]) > 0, true, msg);
      } else if (f.name === 'rank') {
        lower++;
        const r = parseInt(f.m[1], 10);
        assert.ok(r >= 2 && r <= A.PICKS.TOP_N && r === above.length + 1, msg);
        assert.equal(num(f.m[2]), kc.length, msg);
        assert.equal(!!f.m[3], kc.length < kind.length, msg);
        // every work above it is a pick, did not pass the test, or tells the story of a pick (the line gives the rank only;
        // the Method page says why a work above it is no pick). In a cluster, by the shipped values
        const open = above.filter((w) => !pickIdx.includes(w));
        if (c) for (const w of open) assert.ok(!onTopic(c, w) || told(w), msg + ' <- passed over though it passes the test and tells its own story: ' + A.D.items.t[w]);
      } else if (f.name === 'third') {
        third++;
        assert.ok(above.length >= A.PICKS.TOP_N, msg + ' <- it ranks in the top ' + A.PICKS.TOP_N + ' of its kind');
        if (c) {   // the third nearest the middle, by the shipped values: its counted works of the kind, none with more
          const near3 = kind.filter((w) => fitOf(w) <= A.PICKS.MIDDLE), cnt3 = near3.filter(counted);
          assert.ok(cnt3.includes(v) && !cnt3.some((w) => A.M.SG[w] > sg), msg);
          assert.equal(num(f.m[2]), cnt3.length, msg);
          assert.equal(!!f.m[3], cnt3.length < near3.length, msg);
        }
      }
    }
  }
  assert.ok(most > 50 && lower > 10, most + ' "most" lines, ' + lower + ' lines with a rank, ' + third + ' of the middle third');
});

test('picks.v1.json: the closest and the new lines count what the place holds', () => {
  const NM = A.M.NM, from = NM - A.PICKS.RECENT, P = A.PICKS.prepare(A.M);
  for (const [key, p] of Object.entries(PJ.places)) {
    const works = worksIn(key), c = p.kind === 'cluster' ? A.D.clusters[p.id] : null, recent = works.filter((w) => A.M.MP[w] >= from);
    const pickIdx = p.picks.map((x) => IDX.get(x.id));
    const told = (w) => pickIdx.some((q) => SAMESET.has(q + ':' + w) || A.PICKS.normTitle(A.D.items.t[q]) === A.PICKS.normTitle(A.D.items.t[w]));
    for (const x of p.picks) {
      const v = IDX.get(x.id), f = formOf(x.reason), msg = key + ' ' + x.id + ': ' + x.reason;
      // the month a line names is the month the work's row shows
      for (const m of x.reason.matchAll(/ew (?:here|and strong) \(([A-Z][a-z]{2}) (\d{4})\)/g)) assert.equal(m[2] + '-' + String('JanFebMarAprMayJunJulAugSepOctNovDec'.indexOf(m[1]) / 3 + 1).padStart(2, '0'), A.D.meta.months[A.M.MO[v]], msg + ' <- not the month on its row');
      if (f.name === 'strong' || / Also new and strong /.test(x.reason)) {
        assert.ok(A.M.MP[v] >= from && counted(v), msg + ' <- not recent, or no count');
        const all = []; for (let w = 0; w < A.M.N; w++) if (!A.M.TW[w] && kindOf(w) === kindOf(v) && counted(w)) all.push(A.M.SG[w]);
        const below = all.filter((s) => s < A.M.SG[v]).length;
        assert.ok(below / all.length >= A.PICKS.STRONG, msg);
        if (f.name === 'strong') { assert.equal(num(f.m[3]), all.length, msg); assert.ok(100 * below / all.length > +f.m[2], msg); assert.equal(num(f.m[1]) > 0, true, msg); assert.equal(!!f.m[4], all.length < P.KN[kindOf(v)], msg); }
      }
      if (f.name === 'fresh' || / Also new here /.test(x.reason)) {
        assert.ok(A.M.MP[v] >= from, msg + ' <- not recent');
        if (f.name === 'fresh') assert.equal(f.m[1] ? num(f.m[1]) : 1, recent.length, msg);
        // the recent work nearest the middle: a line "New here" names the first of the recent works that is free, and a
        // tail "Also new here" goes only to the nearest one
        if (c && f.name === 'fresh') for (const w of recent.filter((u) => fitOf(u) < fitOf(v))) assert.ok(pickIdx.includes(w) || !onTopic(c, w) || told(w), msg + ' <- a nearer recent work was passed over: ' + A.D.items.t[w]);
        if (c && f.name !== 'fresh') assert.equal(recent.filter((w) => fitOf(w) < fitOf(v)).length + 1, 1, msg);
      }
      if (c && (f.name === 'closest' || / Also the closest /.test(x.reason))) {
        let min = 2, set = works.filter((w) => carried(c, w) >= 2);
        if (set.length < A.PICKS.TWO_MIN) { min = 1; set = works.filter((w) => carried(c, w) >= 1); }
        assert.ok(carried(c, v) >= min, msg);
        const pos = set.filter((w) => fitOf(w) < fitOf(v)).length + 1;
        if (f.name === 'closest') { assert.equal(pos, parseInt(f.m[1] || '1', 10), msg); if (f.m[2]) assert.equal(num(f.m[2]), set.length, msg); assert.equal(f.m[3], min === 2 ? 'two' : 'one', msg); }
        else assert.equal(pos, 1, msg);
      }
      if (f.name === 'kind' && f.m[1]) { const kind = works.filter((w) => kindOf(w) === kindOf(v)); assert.equal(num(f.m[1]), kind.length, msg); if (c) assert.ok(!kind.some((w) => fitOf(w) < fitOf(v)), msg); }
    }
  }
});

test('picks.v1.json: the works the old rule got wrong stay out, and the one it missed is in', () => {
  const place = (re) => Object.values(PJ.places).find((p) => p.kind === 'cluster' && re.test(p.name));
  const voice = place(/^Voice agents/), eeg = place(/^EEG/);
  assert.ok(voice && eeg);
  const has = (p, re) => p.picks.some((x) => re.test(x.title));
  for (const re of [/Kagi Translate/, /Neural networks are clean/, /breaks Enigma/]) {
    assert.ok(A.D.items.t.some((t) => re.test(t || '')), 'the atlas has no work titled ' + re);
    for (const p of Object.values(PJ.places)) assert.ok(!has(p, re), re + ' is a pick in ' + p.name);
  }
  assert.ok(has(voice, /^FFmpeg 8\.0 adds Whisper support$/), 'FFmpeg 8.0 adds Whisper support is no pick in ' + voice.name);
});

test('picks.v1.json: built from this atlas; three findings of three places', () => {
  assert.equal(PJ.atlas.sha256, crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, 'atlas-v4', 'atlas.v1.json'))).digest('hex').slice(0, 16));
  assert.equal(PJ.findings.length, 3);
  for (const f of PJ.findings) { assert.equal(f.places.length, 3); for (const p of f.places) assert.ok(PJ.places[p.place]); }
  const meet = PJ.findings.find((f) => f.key === 'meet').places.map((p) => Math.abs(p.share - 0.5));
  const others = Object.values(PJ.places).filter((p) => p.kind === 'cluster' && p.works >= A.D.meta.few).map((p) => Math.abs(p.share - 0.5));
  assert.ok(Math.max(...meet) <= others.sort((a, b) => a - b)[2] + 1e-9);
  assert.deepEqual(PJ.rule, A.PICKS.RULE);
});

test('the page, live with the shipped per-work values, picks what the build picked for every cluster', () => {
  assert.ok(SAME32.length > 0 && SAME32.length % 2 === 0);
  const opts = A.PICKS.fromArrays(HOME, NEAR, SAME32);
  for (const c of A.D.clusters) {
    // as the page calls it for a whole place: the place's phrases with the per-work values
    const live = A.PICKS.picksFor(A.M, placeItems(A.M, 'c', c.id), PJ.n, { ...opts, phrases: c.phrases });
    assert.deepEqual(live.map((x) => x.id + ' ' + x.reason), PJ.places['c:' + c.id].picks.map((x) => x.id + ' ' + x.reason), 'c:' + c.id);
  }
});

test('picks.v1.json: the echoes (the start): recent work and older work from the other group, real links, the rule’s floors', async () => {
  const { FRESH } = await import('./build_picks.mjs');
  const F = PJ.fresh, M = A.M, idIndex = new Map(A.D.items.id.map((x, i) => [x, i]));
  assert.ok(F && F.pairs.length >= F.rule.SHOW, 'fewer than ' + F.rule.SHOW + ' echoes');
  assert.deepEqual(F.rule, FRESH);
  assert.equal(F.to, A.D.meta.months[M.NM - 1]);
  const research = (i) => M.L[i] === 1, seen = new Set();
  let last = Infinity;
  for (const p of F.pairs) {
    const i = idIndex.get(p.now.id), j = idIndex.get(p.then.id);
    assert.ok(i >= 0 && j >= 0, p.now.id + ' ' + p.then.id);
    for (const [w, k] of [[p.now, i], [p.then, j]]) { assert.equal(w.url, A.urlOf(k)); assert.equal(w.title, A.D.items.t[k]); assert.ok(!M.TW[k]); assert.ok(!seen.has(w.id), w.id + ' in two pairs'); seen.add(w.id); }
    assert.ok(M.MP[i] >= M.NM - F.rule.RECENT, p.now.id + ' is not recent');
    assert.equal(M.MP[i] - M.MP[j], p.gap); assert.ok(p.gap >= F.rule.GAP);
    assert.notEqual(research(i), research(j), 'a pair from one group');
    assert.equal(p.dir, research(i) ? 'lag' : 'echo');
    assert.ok(p.cos >= F.rule.PAIR_COS && p.tcos >= F.rule.TITLE_COS);
    if (!p.lifted) { assert.ok(p.cos + p.tcos <= last + 2e-3, 'not ranked by the two cosines'); last = p.cos + p.tcos; }
    assert.equal(p.then.lead, (research(j) ? 'Researchers' : 'AI builders') + ', ' + p.gap + ' months earlier:');
    if (M.D.series[M.SE[j]].stream === 3) assert.match(p.then.what, /^[\d,]+ points on Hacker News$/);
  }
  // the first screen: a Builders-led pair (an echo) among the first SHOW; a pair moved up for that is the best echo, in the last shown place
  const echo = (p) => p.dir === 'echo', shown = F.pairs.slice(0, F.rule.SHOW), up = F.pairs.filter((p) => p.lifted);
  if (F.pairs.some(echo)) assert.ok(shown.some(echo), 'no Builders-led pair among the first ' + F.rule.SHOW);
  assert.ok(up.length <= 1);
  if (up.length) {
    assert.equal(F.pairs.indexOf(up[0]), F.rule.SHOW - 1); assert.ok(echo(up[0]));
    assert.equal(shown.filter(echo).length, 1, 'a pair was moved up though an echo ranked among the first already');
    for (const p of F.pairs.filter(echo)) assert.ok(p.cos + p.tcos <= up[0].cos + up[0].tcos + 2e-3, 'not the best-ranked echo');
  }
  assert.match(F.rule.ORDER, /AI builders/); assert.ok(F.rule.ORDER.includes('first ' + F.rule.SHOW));
});

test('orderPairs: the ranking, each work once, and one Builders-led pair on the first screen', async () => {
  const { FRESH, orderPairs } = await import('./build_picks.mjs');
  const mk = (dirs) => dirs.split('').map((d, k) => ({ dir: d === 'e' ? 'echo' : 'lag', now: 'n' + k, then: 't' + k, rank: k }));
  const ranks = (ps) => ps.map((p) => p.rank + (p.lifted ? '^' : '')).join(' ');
  assert.equal(FRESH.SHOW, 3); assert.equal(FRESH.N_PAIRS, 8);
  assert.equal(ranks(orderPairs(mk('lllelell'))), '0 1 3^ 2 4 5 6 7', 'the best echo takes third place, the rest keep their order');
  assert.equal(ranks(orderPairs(mk('lleellll'))), '0 1 2 3 4 5 6 7', 'an echo is third already');
  assert.equal(ranks(orderPairs(mk('ellllllll'))), '0 1 2 3 4 5 6 7', 'eight at most');
  assert.equal(ranks(orderPairs(mk('llllllllll'))), '0 1 2 3 4 5 6 7', 'no echo to show: the ranking stands');
  assert.equal(ranks(orderPairs(mk('lllllllllle'))), '0 1 10^ 2 3 4 5 6', 'an echo ranked below the eight still comes up');
  const shared = mk('llllel'); shared[4].then = 't0';                    // the best echo shares its older work with the first pair
  assert.equal(ranks(orderPairs(shared)), '0 1 2 3 5', 'a work is in one pair only, also when moving up');
  const next = mk('llllele'); next[4].then = 't0';
  assert.equal(ranks(orderPairs(next)), '0 1 6^ 2 3 5', 'then the next echo that is free');
  const twice = mk('llel'); twice[3].now = 'n0';
  assert.equal(ranks(orderPairs(twice)), '0 1 2');
});

/* ---------- the start: rising places (build_picks.mjs's risingRank, riseLine, releaseRule) ---------- */
test('risingRank: the rise is counted source by source, so a conference month lifts no place', async () => {
  const { risingRank } = await import('./build_picks.mjs');
  // months 0..14: 0..11 before, 12..14 now (NM 15, RECENT 3, BEFORE 12). Source "conf" meets once in each window;
  // source "news" runs every month. Place "fab" is 30% of "conf" and 2% of "news" in both windows, but "conf" is a
  // larger part of the new works than of the works before: counted over all works at once "fab" doubles.
  const W = [], put = (place, source, month, n) => { for (let k = 0; k < n; k++) W.push({ place, source, month }); };
  put('fab', 'conf', 2, 30); put('other', 'conf', 2, 70);                   // conf before: 100 works, fab 30%
  put('fab', 'conf', 13, 30); put('other', 'conf', 13, 70);                 // conf now: 100 works, fab 30%
  for (let m = 0; m < 12; m++) { put('fab', 'news', m, 2); put('up', 'news', m, 4); put('other', 'news', m, 94); }   // news before: 1,200
  for (let m = 12; m < 15; m++) { put('fab', 'news', m, 2); put('up', 'news', m, 12); put('other', 'news', m, 86); } // news now: 300; "up" 4% to 12%
  put('fab', 'news', -1, 50);                                               // month -1: before the 12 months, not counted
  put('gone', 'chi', 5, 40);                                                // a source with no new works is not counted
  const o = { NM: 15, RECENT: 3, BEFORE: 12, MIN_NOW: 20, MIN_BEFORE: 40, N: 3, ok: () => true, region: (p) => p };
  const R = risingRank(W, o), by = Object.fromEntries(R.ranked.map((r) => [r.place, r]));
  assert.equal(R.sources, 2); assert.equal(R.now, 400);
  assert.ok(by.fab.naive > 1.8, 'over all works at once the conference place looks risen: ' + by.fab.naive);
  assert.ok(Math.abs(by.fab.rise - 1) < 1e-9, 'source by source it did not rise: ' + by.fab.rise);
  assert.equal(R.ranked[0].place, 'up'); assert.ok(Math.abs(by.up.rise - 3) < 1e-9);
  // the share before is the sources' shares before, weighted by their new works: fab (100 x 30% + 300 x 2%) / 400
  assert.ok(Math.abs(by.fab.before - (100 * 0.3 + 300 * (24 / 1200)) / 400) < 1e-12);
  assert.ok(!by.gone);
});

test('risingRank: the floors, the places never shown, and one place per region', async () => {
  const { risingRank } = await import('./build_picks.mjs');
  const W = [], put = (place, month, n) => { for (let k = 0; k < n; k++) W.push({ place, source: 'news', month }); };
  for (let m = 0; m < 12; m++) { put('a1', m, 4); put('a2', m, 4); put('b', m, 4); put('c', m, 4); put('tiny', m, 1); put('mixed', m, 4); put('short', m, 3); put('rest', m, 300); }
  for (let m = 12; m < 15; m++) { put('a1', m, 12); put('a2', m, 11); put('b', m, 9); put('c', m, 7); put('tiny', m, 9); put('mixed', m, 20); put('short', m, 6); put('rest', m, 100); }
  const region = (p) => ({ a1: 'A', a2: 'A', b: 'B', c: 'C' })[p] || p;
  const R = risingRank(W, { NM: 15, RECENT: 3, BEFORE: 12, MIN_NOW: 20, MIN_BEFORE: 40, N: 3, ok: (p) => p !== 'mixed', region });
  const ids = R.ranked.map((r) => r.place);
  assert.ok(!ids.includes('tiny'), 'tiny has 27 new works but only 12 before: under MIN_BEFORE');
  assert.ok(!ids.includes('short'), 'short has 36 before: under MIN_BEFORE');
  assert.ok(!ids.includes('mixed'), 'a place the page never shows takes no turn');
  assert.deepEqual(R.chosen.map((r) => r.place), ['a1', 'b', 'c'], 'a2 rose more than b, but its region is taken');
  assert.deepEqual(R.passed.map((r) => [r.place, r.why]), [['a2', 'region']]);
  const few = risingRank(W, { NM: 15, RECENT: 3, BEFORE: 12, MIN_NOW: 30, MIN_BEFORE: 40, N: 3, ok: () => true, region });
  assert.ok(few.ranked.every((r) => r.now >= 30), 'MIN_NOW');
});

test('risingRank: a place rises in each of the last months or gives its turn, and its month line ends at its rise with no conference hump', async () => {
  const { risingRank } = await import('./build_picks.mjs');
  // "news" runs every month, 100 works a month. "burst" is 4 a month, then 30 in one new month and 2 in the next two:
  // it rose most over the three months, but in one month only. "steady" is 4 a month, then 8 in each new month, and it
  // is 30 of the 100 works of "conf", which meets in month 6 and again in month 13.
  const W = [], put = (place, source, month, n) => { for (let k = 0; k < n; k++) W.push({ place, source, month }); };
  for (let m = 0; m < 15; m++) {
    const b = m < 12 ? 4 : m === 12 ? 30 : 2, s = m < 12 ? 4 : 8;
    put('burst', 'news', m, b); put('steady', 'news', m, s); put('rest', 'news', m, 100 - b - s);
  }
  for (const m of [6, 13]) { put('steady', 'conf', m, 30); put('rest', 'conf', m, 70); }
  const R = risingRank(W, { NM: 15, RECENT: 3, BEFORE: 12, MIN_NOW: 20, MIN_BEFORE: 40, N: 1, ok: (p) => p !== 'rest', region: (p) => p });
  const by = Object.fromEntries(R.ranked.map((r) => [r.place, r]));
  assert.ok(Math.abs(by.burst.rise - 34 / 12) < 1e-9 && by.burst.held === 1, 'burst: rise ' + by.burst.rise + ', held ' + by.burst.held);
  assert.ok(Math.abs(by.steady.rise - 54 / 42) < 1e-9 && by.steady.held === 3, 'steady: rise ' + by.steady.rise + ', held ' + by.steady.held);
  assert.deepEqual(R.passed.map((r) => [r.place, r.why]), [['burst', 'hold']]);
  assert.deepEqual(R.chosen.map((r) => r.place), ['steady']);
  // the month line: windows of 3 months ending in months 2 to 14, each against the same 12 months before
  const line = R.chosen[0].series;
  assert.equal(line.length, 13);
  assert.ok(Math.abs(line[12] - R.chosen[0].rise) < 1e-12, 'the line ends at the rise');
  for (let k = 0; k < 10; k++) assert.ok(Math.abs(line[k] - 1) < 1e-12, 'the year before reads 1, also the windows with the conference in them: ' + line.map((x) => x.toFixed(3)).join(' '));
  assert.ok(Math.abs(line[10] - 16 / 12) < 1e-12 && Math.abs(line[11] - 50 / 42) < 1e-12, line.slice(10).join(' '));
  assert.ok(!('series' in by.burst), 'only the places shown carry a line');
});

test('risingRank: an area passes over a place whose plain count fell, and a line names what it counts', async () => {
  const { risingRank, riseMany, RISE, RISE_AREA } = await import('./build_picks.mjs');
  // two blogs: "old" wrote a lot the year before and little now, "new" the other way round. "streets" holds its share of
  // "new" and gains in "old": source by source it rises, but of all the works counted it has a smaller share than before
  const W = [], put = (place, source, month, n) => { for (let k = 0; k < n; k++) W.push({ place, source, month }); };
  for (let m = 0; m < 12; m++) { put('streets', 'old', m, 20); put('rest', 'old', m, 80); put('streets', 'new', m, 1); put('rest', 'new', m, 19); put('bikes', 'new', m, 4); }
  for (let m = 12; m < 15; m++) { put('streets', 'old', m, 9); put('rest', 'old', m, 11); put('streets', 'new', m, 6); put('rest', 'new', m, 114); put('bikes', 'new', m, 40); }
  const o = { NM: 15, ok: (p) => p !== 'rest', region: (p) => p }, own = risingRank(W, { ...RISE, ...o }), area = risingRank(W, { ...RISE_AREA, ...o });
  const s = own.ranked.find((r) => r.place === 'streets');
  assert.ok(s.rise > 1 && s.plain < 1, 'rise ' + s.rise + ', plain ' + s.plain);
  assert.ok(own.chosen.some((r) => r.place === 'streets'), 'the AI discourse area counts source by source');
  assert.ok(!area.chosen.some((r) => r.place === 'streets') && area.passed.some((r) => r.place === 'streets' && r.why === 'plain'));
  assert.ok(area.ranked.every((r) => r.now >= 30));
  const A = { item: ['work', 'works'], streams: [{ many: 'papers' }, { many: 'Hacker News stories' }, { many: 'posts' }] };
  assert.equal(riseMany(A, new Set([1]), new Set([0, 1])), 'Hacker News stories');
  assert.equal(riseMany(A, new Set([0, 1]), new Set([0, 1])), 'works');
  assert.equal(riseMany(A, new Set([2, 1]), new Set([0, 1, 2])), 'Hacker News stories and posts');
});

test('riseLine: one in so many, never the same number twice', async () => {
  const { riseLine } = await import('./build_picks.mjs');
  assert.equal(riseLine(78 / 2350, 43.84 / 2350), '1 in 30 new works, up from 1 in 54');
  assert.equal(riseLine(0.0100, 0.00999), '1.000% of new works, up from 0.999%', 'both round to 1 in 100: said in percent, as fine as it takes');
  assert.equal(riseLine(0.012, 0.008), '1 in 83 new works, up from 1 in 125');
});

test('releaseRule: a title that only announces a model or a version is release news; news about the makers is not', async () => {
  const { releaseRule } = await import('./build_picks.mjs');
  const map = ['GPT-6 Astra', 'GPT-6 Sol and Luna', 'Claude Opus 5.5', 'Claude Haiku 5.5', 'Gemini 4 Argon', 'Gemini 4 Neon', 'Qwen4-Max', 'Qwen 3.8 Omni Flash',
    'Anthropic S-1', 'Stockfish 19', 'OpenAI Withdraws 3 Math Papers', 'AI 2027', 'AI 2040: Plan A', 'The Illustrated DeepSeek-R1', 'The Kimi K3 Moment'];
  const rel = releaseRule(map);
  for (const t of ['GPT-6 Astra', 'Claude Fable 5.1 and Claude Mythos 5.1', 'Gemini 3.8 Flash and 3.8 Flash Cyber', 'Qwen4-Max', 'GPT 6.1 Sol: Near-Astra intelligence for a fifth of the price'])
    assert.equal(rel(t), 'series', t);
  for (const t of ['Introducing System One Models and Jev', 'We\'re releasing the weights of Mistral Large 4', 'Genie 4 is now available', 'Kimi K3.1 Pro model weights are out', 'Baidu released ERNIE 5.5 Flash Base'])
    assert.equal(rel(t), 'words', t);
  assert.equal(rel('Kolibri: A Sovereign Open-Weight Model'), 'model line');
  for (const t of ['Anthropic S-1', 'Stockfish 19', 'OpenAI Withdraws 3 Math Papers', 'AI 2027', 'The Illustrated DeepSeek-R1', 'Jensen Huang resigns', 'Astra can read and write weights to improve Qwen',
    '87% of the Anthropic power will come from gas and 11% from coal in 2028', 'Claude Code VS Code extension with backdoor released on Cursor marketplace', 'All AI-generated code should be Open Source',
    'Real-SWE: Benchmarking AI models on private, real-world, enterprise codebases', 'Show HN: An e-ink frame that hears birds and draws them as 1800s illustrations'])
    assert.equal(rel(t), '', t);
});

test('picks.v1.json: the rising places (the start), by the rule, from this atlas', async () => {
  const { RISE, risingRank, releaseRule, riseLine } = await import('./build_picks.mjs');
  const R = PJ.rising, M = A.M, D = A.D, idIndex = new Map(D.items.id.map((x, i) => [x, i]));
  assert.ok(R && R.places.length === RISE.N, 'not ' + RISE.N + ' rising places');
  assert.deepEqual({ ...R.rule }, { ...RISE, MIN_WORKS: D.meta.few });
  assert.equal(R.to, D.meta.months[M.NM - 1]); assert.equal(R.from, D.meta.months[M.NM - RISE.RECENT]);
  const U = A.CA.sourceUnits(M), works = [];
  for (let v = 0; v < M.N; v++) if (!M.TW[v]) works.push({ place: 'c:' + M.C[v], source: U.UI[v], month: M.MP[v] });
  const ok = (k) => D.clusters[+k.slice(2)].works >= D.meta.few && !/^Mixed\b/i.test(D.clusters[+k.slice(2)].name);
  const again = risingRank(works, { NM: M.NM, ...RISE, ok, region: (k) => D.clusters[+k.slice(2)].region });
  assert.deepEqual(R.places.map((p) => p.place), again.chosen.map((r) => r.place));
  assert.equal(new Set(R.places.map((p) => p.region)).size, R.places.length, 'two rising places in one region');
  assert.deepEqual(R.passed.map((p) => [p.place, p.why]), again.passed.map((r) => [r.place, r.why]));
  for (const p of R.passed) assert.ok(p.why === 'region' || (p.why === 'hold' && p.held < RISE.RECENT), p.name);
  const rel = releaseRule(D.items.t.filter((t, v) => !M.TW[v] && PICKS_SRC(v) === 3));
  function PICKS_SRC(v) { return A.PICKS.prepare(M).SRCI[v]; }
  for (const p of R.places) {
    const r = again.chosen.find((x) => x.place === p.place);
    assert.equal(p.line, riseLine(r.share, r.before));
    assert.ok(p.now >= RISE.MIN_NOW && p.was >= RISE.MIN_BEFORE && p.works >= D.meta.few && p.rise > 1);
    assert.equal(p.held, RISE.RECENT, p.name + ' did not rise in each of the last months');
    assert.equal(p.months.rise.length, RISE.BEFORE + 1); assert.ok(Math.abs(p.months.rise[RISE.BEFORE] - r.rise) < 1e-4, p.name + ': the month line does not end at the rise');
    assert.deepEqual(p.months.rise, r.series.map((x) => Math.round(x * 1e4) / 1e4));
    assert.equal(p.months.from, D.meta.months[M.NM - RISE.BEFORE - 1]); assert.equal(p.months.to, D.meta.months[M.NM - 1]);
    assert.ok(p.top, p.name + ' has no work');
    const i = idIndex.get(p.top.id);
    assert.ok(i >= 0 && !M.TW[i] && M.C[i] === +p.place.slice(2) && M.MP[i] >= M.NM - RISE.RECENT, p.top.id + ' is no new work of ' + p.name);
    assert.equal(p.top.url, A.urlOf(i)); assert.equal(p.top.title, D.items.t[i]);
    if (PICKS_SRC(i) === 3) assert.equal(rel(D.items.t[i]), '', p.top.title + ' is release news');
    // ranked within its own source: every new work of the place ranked above it fails the on-topic test or is release news
    const byRank = A.CA.byRank(M), c = D.clusters[+p.place.slice(2)], O = A.PICKS.fromArrays(HOME, NEAR, SAME32);
    const passes = (v) => O.centre().get(v) < 1 - A.PICKS.MIN_FIT && !!A.PICKS.normTitle(D.items.t[v]) && (O.topic(v, M) >= 1 || O.near(v) >= A.PICKS.NEAR_WIDE - 1e-9);
    assert.ok(passes(i), p.top.title + ' fails the on-topic test');
    const above = []; for (let v = 0; v < M.N; v++) if (!M.TW[v] && M.C[v] === c.id && M.MP[v] >= M.NM - RISE.RECENT && byRank(v, i) < 0) above.push(v);
    for (const v of above) assert.ok(!passes(v) || (PICKS_SRC(v) === 3 && rel(D.items.t[v])), D.items.t[v] + ' ranks above ' + p.top.title + ' and passes');
    assert.equal(p.skipped.length, above.filter((v) => passes(v)).length);
  }
});
