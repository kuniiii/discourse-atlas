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

test('fixture: a "most" pick passes the on-topic test, and its line says what stood above it', () => {
  const { M, PICKS, centre, near, all } = fixture();
  const p = PICKS.picksFor(M, all, 5, { centre, near }), r = lines(p);
  assert.deepEqual(p.map((x) => x.id), ['H1', 'T1', 'H3']);
  assert.deepEqual(p.map((x) => x.job), ['most', 'most', 'new and strong']);
  // H4 has more points and T4 more views: neither passes the test, and each line says so
  assert.equal(r.H1, '900 points, 2nd of the 34 Hacker News stories here. The one above it did not pass the on-topic test.');
  assert.equal(r.T1, '100 views, 2nd of the 4 talks here. The one above it did not pass the on-topic test.');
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
  assert.equal(r.A1, 'This place\'s only arXiv preprint. No count in this data for arXiv preprints. Also new here (Jan 2026).');
  const live = lines(PICKS.picksFor(M, ids, 5, { centre, near, here: 'among these works', own: true }));
  assert.equal(live.T1, 'Most viewed talk among these works: 100 views.');
  assert.equal(live.A1, 'The only arXiv preprint among these works. No count in this data for arXiv preprints. Also new here (Jan 2026).');
  // a count of zero shows on the work's row ("0 citations"), so its line does not say it has no count
  const z = lines(PICKS.picksFor(M, set('V3', 'T1', 'T2', 'T3'), 5, { centre, near }));
  assert.equal(z.V3, 'This place\'s only venue paper. Also new here (Jan 2026).');
  // a place cut down by a filter: a pick is the closest of those works, not of the whole place
  const cut = lines(PICKS.picksFor(M, set('T1', 'T2', 'T3'), 5, { centre, near, phrases: PHRASES, here: 'among these works' }));
  assert.equal(cut.T1, 'Most viewed talk among these works: 100 views. Also the closest of these works to what this place is about.');
  assert.equal(cut.T2, 'New here (Jan 2026): nearest this place\'s middle by text of the 2 of these works first out since November.');
});

test('fixture: closest to what the place is about; a top phrase or the neighbours pass the test; one story once', () => {
  const { M, PICKS, centre, near, all, idx } = fixture();
  const CLOSE = 'losest to what this place is about: ', OF = 'nearest its middle by text of the 8 works here that carry two or more of its top phrases ("voice agents", "speech").';
  const p = PICKS.picksFor(M, all, 5, { centre, near, phrases: PHRASES }), r = lines(p);
  assert.deepEqual(p.map((x) => x.id + ' ' + x.job), ['H1 most', 'T1 most', 'V3 closest', 'H3 new and strong']);
  assert.equal(r.V3, 'C' + CLOSE + OF);
  const v3 = p.find((x) => x.id === 'V3');
  assert.deepEqual([v3.signal, v3.rank, v3.of, v3.topic], [0, null, null, 2], 'a count of zero is no count');
  // V3 almost the same text as the pick H1: the next closest takes the job, and its line gives its place
  const same = (a, b) => (a === idx('H1') && b === idx('V3')) || (a === idx('V3') && b === idx('H1'));
  const q = PICKS.picksFor(M, all, 5, { centre, near, phrases: PHRASES, same }), rq = lines(q);
  assert.deepEqual(q.map((x) => x.id), ['H1', 'T1', 'Y2', 'H3']);
  assert.equal(rq.Y2, '2nd c' + CLOSE + '2nd ' + OF);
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
  assert.equal(r.H4, 'Most upvoted of the 4 Hacker News stories in the third of this place nearest its middle by text: 950 points. Also new and strong (Jan 2026).');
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
const K1 = '(?:' + KIND.join('|') + ')', KS = '(?:' + KINDS.join('|') + ')', NOC = '(?: No count in this data for (?:this one|' + KS + ')\\.)?';
const FORMS = {
  most: '(Joint m|M)ost (?:viewed|cited|upvoted) ' + K1 + ' in this ' + PL + ': ' + COUNT + '\\.',
  rank: COUNT + ', (' + ORD + ') of the (' + N_ + ') ' + KS + '( with a count)? here\\.(?: (The one above it|The \\d+ above it|\\d+ of those above it) did not pass the on-topic test\\.)?(?: (\\d+) above it tells? the same story as another pick\\.)?',
  third: '(Joint m|M)ost (?:viewed|cited|upvoted) of the (' + N_ + ') ' + KS + '( with a count)? in the third of this ' + PL + ' nearest its middle by text: ' + COUNT + '\\.',
  kind: '(?:This ' + PL + '\'s only ' + K1 + '|The closest to this ' + PL + '\'s middle by text of its (' + N_ + ') ' + KS + ')\\.' + NOC,
  closest: '(?:C|(' + ORD + ') c)losest to what this ' + PL + ' is about: (?:the only work here that carries|(?:' + ORD + ' )?nearest its middle by text of the (' + N_ + ') works here that carry) (two|one) or more of its top phrases \\((?:among them )?"[^"]+"(?:, "[^"]+")?\\)\\.',
  strong: 'New and strong \\(' + MON + '\\): (' + COUNT + '), more than (\\d+)% of the (' + N_ + ') ' + KS + '( with a count)? on this map\\.',
  fresh: 'New here \\(' + MON + '\\): (?:this ' + PL + '\'s only work|(?:(' + ORD + ') )?nearest this ' + PL + '\'s middle by text of its (' + N_ + ') works) first out since [A-Z][a-z]+\\.' + NOC,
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
    if (/No count in this data/.test(x.reason)) assert.ok(x.signal == null, key + ' ' + x.id + ' shows a count on its row');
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
        // every work above it is a pick, or the line says why it is none: it did not pass the test, or a pick tells its story
        const open = above.filter((w) => !pickIdx.includes(w));
        const saidOff = !f.m[4] ? 0 : f.m[4] === 'The one above it' ? 1 : parseInt(/\d+/.exec(f.m[4])[0], 10), saidDup = f.m[5] ? +f.m[5] : 0;
        assert.equal(saidOff + saidDup, open.length, msg + ' <- ' + open.length + ' above it are not picks');
        if (f.m[4] && /^The /.test(f.m[4])) assert.equal(saidOff, above.length, msg);
        if (c) {
          const off = open.filter((w) => !onTopic(c, w));
          assert.equal(saidOff, off.length, msg + ' <- ' + off.length + ' above it do not pass the test');
          for (const w of open) if (onTopic(c, w)) assert.ok(told(w), msg + ' <- passed over without a word: ' + A.D.items.t[w]);
        }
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
        if (f.name === 'fresh' && f.m[2]) assert.equal(num(f.m[2]), recent.length, msg);
        if (c) assert.equal(recent.filter((w) => fitOf(w) < fitOf(v)).length + 1, f.name === 'fresh' ? parseInt(f.m[1] || '1', 10) : 1, msg);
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
    assert.equal(p.then.lead, (research(j) ? 'Research' : 'Builders') + ', ' + p.gap + ' months earlier:');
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
  assert.match(F.rule.ORDER, /Builders/); assert.ok(F.rule.ORDER.includes('first ' + F.rule.SHOW));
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
