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
function fixture() {
  // [id, stream, series, title, signal, closeness to the set's centre, share of text neighbours in the set]
  const rows = [
    ['T1', 0, 0, 'Talk one', 100, 0.10, 1], ['T2', 0, 0, 'Talk two', 90, 0.20, 1], ['T3', 0, 0, 'Talk three', 80, 0.30, 1],
    ['T4', 0, 0, 'Talk far away', 5000, 0.90, 1],                                       // most viewed, off centre
    ['V1', 1, 1, 'Paper one', 10, 0.05, 1], ['V2', 1, 1, 'Paper two', 10, 0.06, 1], ['V3', 1, 1, 'Paper zero', 0, 0.01, 1],
    ['A1', 2, 2, 'Preprint one', null, 0.02, 1], ['A2', 2, 2, '', null, 0.06, 1],        // A2 is the preprint of V2
    ['H1', 3, 3, 'Show HN: Same thing', 900, 0.15, 1], ['H2', 3, 3, 'Same thing', 800, 0.16, 1],   // one title twice
    ['H3', 3, 3, 'Story three', 700, 0.25, 1], ['H4', 3, 3, 'Generic story', 950, 0.12, 0.2],    // central but its neighbours are elsewhere
    ['Y1', 4, 4, 'Generic co: AI for all', null, 0.00, 0.1], ['Y2', 4, 4, 'Voice co: voice data', null, 0.03, 0.8],
  ];
  // 30 filler works off centre so the set is big enough for the top tenth to mean something
  for (let k = 0; k < 30; k++) rows.push(['F' + k, 3, 3, 'Filler ' + k, 160 + k, 0.5 + k / 100, 1]);
  const N = rows.length, col = (f) => rows.map(f);
  const D = {
    version: 'atlas.v1', meta: { months: ['2026-01'], weights: [0, 1, 0.2753, 0.3194] },
    groups: [{ key: 'aie' }, { key: 'research' }],
    series: [{ stream: 0, name: 'Europe 2026' }, { stream: 1, name: 'CHI 2025' }, { stream: 2, name: 'arXiv cs.HC' }, { stream: 3, name: 'Hacker News' }, { stream: 4, name: 'YC W26' }],
    clusters: [{ region: 0 }], regions: [{}], vocab: [['x', 'x', 0]], currents: [],
    twins: [[8, 5]],
    url_prefixes: ['https://example.org/'],
    items: { id: col((r) => r[0]), x: col(() => 5000), y: col(() => 5000), c: col(() => 0),
      l: col((r) => [0, 1, 1, 2, 3][r[1]]), m: col((r) => (r[1] === 0 ? 1 : r[1] <= 2 ? 2 : 0)), t: col((r) => r[3]), p: col(() => 0),
      u: col((r) => r[0]), d: col(() => '2026-01'), s: col(() => 0), sg: col((r) => r[4]), w: col((r) => (r[1] === 1 ? 1 : 2)), mo: col(() => 0), se: col((r) => r[2]) },
    ph: { off: b64(new Uint32Array(N + 1)), flat: b64(new Uint16Array(0)) },
  };
  const { CA, PICKS } = loadModules();
  const M = CA.model(D);
  const centre = () => new Map(rows.map((r, i) => [i, r[5]]));
  const near = (v) => rows[v][6];
  const idx = (id) => rows.findIndex((r) => r[0] === id);
  return { D, M, CA, PICKS, centre, near, idx, all: rows.map((_, i) => i) };
}

test('fixture: on topic first, then signal; caps, titles, twins, the loose slot', () => {
  const { M, PICKS, centre, near, all } = fixture();
  const p = PICKS.picksFor(M, all, 5, { centre, near });
  const ids = p.map((x) => x.id);
  assert.deepEqual(ids, ['V1', 'V2', 'H1', 'T1', 'Y2']);   // best share of its own group first; round 2 from the group with fewer; a tie next to its pair
  assert.ok(!ids.includes('T4'), 'the most viewed talk is off centre');
  assert.ok(!ids.includes('H4') && !ids.includes('Y1'), 'central works whose text neighbours lie elsewhere are out');
  assert.ok(!ids.includes('H2'), 'one per normalised title ("Show HN:" dropped)');
  assert.ok(!ids.includes('A2'), 'a preprint is its paper');
  assert.ok(!ids.includes('V3'), 'a count of zero is no signal');
  for (const s of new Set(p.map((x) => x.source))) assert.ok(p.filter((x) => x.source === s).length <= 2);
  assert.ok(p.every((x) => x.centre < PICKS.CENTRE && x.near >= PICKS.NEAR));
});

test('fixture: a work with none of the place\'s top phrases needs NEAR_STRONG of its neighbours; one story once', () => {
  const { M, PICKS, centre, near, all, idx } = fixture();
  // H1 carries no top phrase: with all its neighbours in the place it stays, with 0.7 of them it goes (H2, next best, comes in)
  const topic = (v) => (v === idx('H1') ? 0 : 1);
  const keep = PICKS.picksFor(M, all, 5, { centre, near, topic }).map((x) => x.id);
  assert.ok(keep.includes('H1'));
  const near7 = (v) => (v === idx('H1') ? 0.7 : near(v));
  const drop = PICKS.picksFor(M, all, 5, { centre, near: near7, topic }).map((x) => x.id);
  assert.ok(!drop.includes('H1') && drop.includes('H2'), drop.join(','));
  // V2 almost the same text as V1: passed over
  const same = (a, b) => (a === idx('V1') && b === idx('V2')) || (a === idx('V2') && b === idx('V1'));
  const one = PICKS.picksFor(M, all, 5, { centre, near, same }).map((x) => x.id);
  assert.ok(one.includes('V1') && !one.includes('V2'), one.join(','));
  assert.ok(PICKS.TOPIC > 0 && PICKS.NEAR_STRONG > PICKS.NEAR && PICKS.SAME < 1);
});

test('fixture: reasons in words, ranks only in the top tenth, ties said', () => {
  const { M, PICKS, centre, near, all } = fixture();
  const r = Object.fromEntries(PICKS.picksFor(M, all, 5, { centre, near }).map((x) => [x.id, x.reason]));
  assert.equal(r.H1, 'Hacker News story near the middle of this place: 900 points, top 6% of the 34 stories on this map');
  assert.equal(r.T1, 'Most viewed talk at AI Engineer Europe 2026 near the middle of this place: 100 views');   // #2 of 4: no share said
  assert.equal(r.V1, 'Joint most cited CHI 2025 paper in this place: 10 citations');
  assert.equal(r.V2, 'Joint most cited CHI 2025 paper in this place: 10 citations');
  assert.equal(r.Y2, 'A YC W26 company near the middle of this place (the data has no count for YC companies)');
});

test('fixture: a preprint given in place of its paper, small n, empty sets', () => {
  const { M, PICKS, centre, near, idx } = fixture();
  const p = PICKS.picksFor(M, [idx('A2'), idx('T2')], 5, { centre, near });
  assert.deepEqual(p.map((x) => x.id).sort(), ['T2', 'V2']);
  assert.equal(PICKS.picksFor(M, [], 5, { centre, near }).length, 0);
  assert.equal(PICKS.picksFor(M, [idx('T1'), idx('H1'), idx('V1')], 2, { centre, near }).length, 2);
  assert.throws(() => PICKS.picksFor(M, [idx('T1')], 5, {}), /opts.centre/);
});

/* ---------- 2. the built file ---------- */
const PF = path.join(ROOT, 'atlas-v4', 'picks.v1.json');
const PJ = JSON.parse(fs.readFileSync(PF, 'utf8'));
const A = loadAtlas();

test('picks.v1.json: every place, links, reasons, caps, one title once', () => {
  assert.equal(PJ.version, 'picks.v1');
  assert.equal(Object.keys(PJ.places).length, A.D.clusters.length + A.D.regions.length);
  const idIndex = new Map(A.D.items.id.map((x, i) => [x, i]));
  let n = 0;
  for (const [key, p] of Object.entries(PJ.places)) {
    assert.ok(p.picks.length <= PJ.n, key);
    const titles = p.picks.map((x) => A.PICKS.normTitle(x.title));
    assert.equal(new Set(titles).size, titles.length, key + ' holds a title twice');
    for (const s of new Set(p.picks.map((x) => x.source))) assert.ok(p.picks.filter((x) => x.source === s).length <= 2, key + ' ' + s);
    for (const x of p.picks) {
      n++;
      assert.match(x.url, /^https?:\/\//, key + ' ' + x.id);
      assert.ok(x.reason && x.reason.length > 20, key + ' ' + x.id + ' has no reason');
      assert.ok(idIndex.has(x.id), x.id + ' is not in the atlas');
      const i = idIndex.get(x.id);
      assert.equal(x.url, A.urlOf(i));
      assert.equal(x.title, A.D.items.t[i]);
      assert.ok(!A.M.TW[i], x.id + ' is a preprint sitting on its paper');
      if (!x.wide) assert.ok(x.centre < A.PICKS.CENTRE && x.near >= A.PICKS.NEAR, key + ' ' + x.id + ' is not at the core');
      else assert.ok(p.picks.filter((q) => !q.wide).length < A.PICKS.MIN && /^Among the works nearest the middle/.test(x.reason), key + ' ' + x.id + ' is wide in a place with enough picks');
      if (x.source === 'venue paper' && x.signal != null && x.signal < A.PICKS.LOW) assert.ok(!/\bmost\b/i.test(x.reason), key + ' calls ' + x.signal + ' citations the most: ' + x.reason);
      if (x.signal != null && !x.loose) assert.ok(x.signal > 0);
    }
  }
  assert.ok(n > 300, 'only ' + n + ' picks');
});

test('picks.v1.json: a region never names one of its clusters as the core, and every shareable place has 3 picks', () => {
  for (const [key, p] of Object.entries(PJ.places)) {
    if (p.kind === 'region') for (const x of p.picks) assert.ok(!/at the core of /.test(x.reason) && !/middle of (?!this (place|region))/.test(x.reason), key + ': ' + x.reason);
    assert.ok(p.picks.length >= Math.min(A.PICKS.MIN, p.works), key + ' ' + p.name + ' has ' + p.picks.length + ' picks');
  }
});

test('fixture: a 1-citation paper is not "most cited"; a small group says "first of N"', () => {
  const { M, PICKS, centre, near, idx } = fixture();
  M.SG[idx('V1')] = 1; M.SG[idx('V2')] = 0;
  const p = PICKS.picksFor(M, [idx('V1'), idx('T1'), idx('H1')], 5, { centre, near });
  const r = Object.fromEntries(p.map((x) => [x.id, x.reason]));
  assert.equal(r.V1, 'CHI 2025 paper near the middle of this place: 1 citation so far');
  assert.equal(r.T1, 'Most viewed talk at AI Engineer Europe 2026 in this place: 100 views');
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
  const home = new Uint16Array(Buffer.from(PJ.home, 'base64').buffer.slice(0));
  const nearU8 = new Uint8Array(Buffer.from(PJ.homeNear, 'base64'));
  assert.equal(home.length, A.M.N);
  assert.equal(nearU8.length, A.M.N);
  const sameU32 = new Uint32Array(Buffer.from(PJ.same, 'base64').buffer.slice(0));
  assert.ok(sameU32.length > 0 && sameU32.length % 2 === 0);
  const opts = A.PICKS.fromArrays(home, nearU8, sameU32);
  for (const c of A.D.clusters) {
    const live = A.PICKS.picksFor(A.M, placeItems(A.M, 'c', c.id), PJ.n, opts);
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
