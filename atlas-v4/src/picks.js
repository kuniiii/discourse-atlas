/* picks.js: a few works worth opening from a set of works (a place on the map, a spot, a box), each with its reason in
   plain words. Pure (no DOM): the page calls it live and scripts/launch/build_picks.mjs calls the same code in node.
   Exports: PICKS (prepare, picksFor, fromArrays, RULE, ...).

   The rule (PICKS.RULE says it in words for the Method page):
   1. On topic first. Only works at the core of the place count: the third of its works closest to its centre by text
      (cosine to the mean of their text embeddings), with at least half of their nearest works by text in the place
      (a short, generic text sits near any centre; its neighbours show where it belongs). The caller supplies both:
      opts.centre(works) -> Map work -> share of the set closer to the centre (0 the most central), and
      opts.near(v, inSet) -> share of v's nearest works by text in the set. build_picks.mjs computes them from the
      embedding; the page, which has no embedding, uses each work's values within its own cluster, which
      build_picks.mjs ships (fromArrays).
      And about what the place is about: a work carrying none of the place's TOPIC top phrases (the phrases its name
      was written from) needs NEAR_STRONG of its text neighbours in the place, not half. opts.topic(v, M) -> how many
      of the place's top phrases v carries (no opts.topic: not tested).
   1b. Not the same story twice: a work whose text is SAME or closer (cosine) to a work already picked is passed over.
      opts.same(a, b) -> true for two works that close (no opts.same: not tested).
   2. Signal within its own group: views within a talk event, citations within a venue and year, points on Hacker News,
      views within a podcast show. A work with a count of zero is not signalled.
   3. Best of each source first, ordered by how high each sits in its own group; then the second best of each source,
      the side (research or builders) with fewer picks first.
      At most 2 per source. One per normalised title. A venue paper and its arXiv preprint are one work.
   4. Works with no count at all (YC companies, arXiv preprints, some talks and episodes) fill one slot, or more while
      there are fewer than MIN picks: the most central, from a source the picks lack (an arXiv preprint when no
      research is picked yet, else a YC company).
   5. The reason gives the count and the work's standing among the place's central works of its own group, and its
      share of the whole group only in the top tenth ("first of 17" in a group under 30). A paper with fewer than
      LOW citations gets no "most": its count is too small to rank on. Tied picks sit next to each other.
   6. A place with fewer than MIN picks after all that (a small place, or one whose core has no count) is filled with
      its most central works that have a count, from the whole place, each saying so ("wide").
   A region passes no coreOf (launch review F2): its reasons speak of its own core, never a cluster's, so a region and
   one of its clusters never both claim "most upvoted" for different works at what reads as the same core. */
const PICKS = (() => {
  const SRC = ['talk', 'venue paper', 'arXiv preprint', 'Hacker News story', 'YC company', 'podcast episode'];
  const EVENT_BY = [['aie', 'AI Engineer '], ['config', 'Figma '], ['hatch', '']];
  const CENTRE = 1 / 3, NEAR = 0.5, TOPIC = 14, NEAR_STRONG = 0.8, SAME = 0.75, TOP_TENTH = 0.1, MIN = 3, PER_SOURCE = 2, LOW = 3, SMALL_GROUP = 30;
  const RULE = [
    'Only works at the core of a place count: the third of its works closest to its centre by text (cosine to the mean of their text embeddings), and of those only works with at least half of their 15 nearest works by text in the same place.',
    'A work that carries none of the place’s ' + TOPIC + ' top phrases (the phrases its name was written from) needs ' + Math.round(NEAR_STRONG * 100) + '% of those 15 neighbours in the place, not half. A work whose text is almost the same as a pick’s (cosine ' + SAME + ' or more) is passed over: one story once.',
    'Signal is ranked within the work’s own group: views within a talk event, citations within a venue and year, points on Hacker News, views within a podcast show. A count of zero does not count.',
    'The best of each source comes first, then the second best, from the side (research or builders) with fewer picks first. At most 2 per source, one per title, a paper and its preprint once.',
    'Works with no count at all (YC companies, arXiv preprints) fill one slot, or more while a place has fewer than ' + MIN + ' picks: the most central one.',
    'Each reason gives the count and where the work stands among the central works of its group in this place. A share of the whole group is given only in its top tenth. A paper with fewer than ' + LOW + ' citations is not called the most cited.',
    'A place with fewer than ' + MIN + ' picks by these rules gets its most central works that have a count, from the whole place, and says so.'];

  const normTitle = (t) => String(t || '').toLowerCase().replace(/^(show|ask|launch|tell) hn:\s*/, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const intS = (v) => Math.round(v).toLocaleString('en-US');
  const kS = (v) => (v >= 1e6 ? (v / 1e6).toFixed(v >= 1e7 ? 0 : 1).replace(/\.0$/, '') + 'M' : v >= 1e4 ? Math.round(v / 1e3) + 'k' : v >= 1e3 ? (v / 1e3).toFixed(1).replace(/\.0$/, '') + 'k' : String(Math.round(v)));
  const ORD = ['', 'Most', 'Second most', 'Third most'], NTH = ['', 'first', 'second', 'third'];
  const ordinal = (k) => ORD[k] || k + 'th most';   // 'Most viewed', 'Second most central'

  /* once per model: each item's source, its signal group (and the group's name), its rank in the group */
  function prepare(M) {
    if (M.picks) return M.picks;
    const D = M.D, N = M.N, SER = D.series;
    const SRCI = new Uint8Array(N), GRP = new Int32Array(N).fill(-1), RK = new Int32Array(N), RGN = new Int32Array(N);
    const bit = (k) => M.gBit.get(k);
    const SHOWS = D.groups.map((g) => g.key).filter((k) => k.startsWith('pod_'));   // every show area.yaml lists
    const showName = SHOWS.map((k) => (D.groups.find((g) => g.key === k) || {}).label || k);
    const groups = new Map(), first = new Map();
    for (let i = 0; i < N; i++) {
      const s = SER[M.SE[i]].stream;
      SRCI[i] = s;
      let g = null;
      if (s === 0 || s === 1 || s === 3) g = 'se' + M.SE[i];
      else if (s === 5) { const b = SHOWS.findIndex((k) => bit(k) != null && (M.MASK[i] & (1 << bit(k)))); if (b >= 0) g = 'pod' + b; }
      if (g == null || M.SG[i] == null) continue;
      if (!groups.has(g)) { groups.set(g, []); first.set(g, i); }
      groups.get(g).push(i);
    }
    const gNames = [];
    for (const [g, list] of groups) {
      const gi = gNames.length, i0 = first.get(g);
      let name = g.startsWith('pod') ? showName[+g.slice(3)] : SER[+g.slice(2)].name;
      if (SRCI[i0] === 0) for (const [k, pre] of EVENT_BY) if (bit(k) != null && (M.MASK[i0] & (1 << bit(k)))) { name = pre + name; break; }
      gNames.push(name);
      const sigs = list.map((i) => M.SG[i]).sort((a, b) => b - a);
      for (const i of list) {
        let lo = 0, hi = sigs.length;
        while (lo < hi) { const mid = (lo + hi) >> 1; if (sigs[mid] > M.SG[i]) lo = mid + 1; else hi = mid; }
        RK[i] = lo + 1; RGN[i] = list.length; GRP[i] = gi;
      }
    }
    M.picks = { SRCI, GRP, RK, RGN, gNames };
    return M.picks;
  }

  const sideOfSrc = (s) => (s === 1 || s === 2 ? 'research' : 'builders');
  const share = (P, v) => (P.RK[v] - 1) / P.RGN[v];

  /* "Most upvoted Hacker News story at its core: 1,012 points, top 5% of all 4,696 stories" */
  const UNIT = ['talks', 'papers', '', 'stories', '', 'episodes'];
  function reasonOf(M, P, v, k, core, joint) {
    const s = P.SRCI[v], g = P.gNames[P.GRP[v]], x = M.SG[v];
    const count = s === 1 ? intS(x) + (x === 1 ? ' citation' : ' citations') : s === 3 ? intS(x) + ' points' : kS(x) + ' views';
    const what = s === 0 ? 'talk at ' + g : s === 1 ? g + ' paper' : s === 3 ? 'Hacker News story' : g + ' episode';
    const verb = s === 1 ? 'cited' : s === 3 ? 'upvoted' : 'viewed';
    if (s === 1 && x < LOW) return what[0].toUpperCase() + what.slice(1) + ' at ' + (core ? 'the core of ' + core : 'its core') + ': ' + count + ' so far';
    let r = (joint ? 'Joint ' + ordinal(k).toLowerCase() : ordinal(k)) + ' ' + verb + ' ' + what + ' at ' + (core ? 'the core of ' + core : 'its core') + ': ' + count;
    if (P.RK[v] / P.RGN[v] <= TOP_TENTH) r += P.RGN[v] < SMALL_GROUP && NTH[P.RK[v]] ? ', ' + NTH[P.RK[v]] + ' of all ' + intS(P.RGN[v]) + ' ' + UNIT[s]
      : ', top ' + Math.max(1, Math.ceil(100 * P.RK[v] / P.RGN[v])) + '% of all ' + intS(P.RGN[v]) + ' ' + UNIT[s];
    return r;
  }
  function looseReason(P, v, k, core) {
    const s = P.SRCI[v];
    const why = s === 4 ? 'YC companies have no public count' : s === 2 ? 'preprints have no citation count here' : 'no public count for this one';
    return (k === 1 ? 'Nearest the middle of ' : 'Near the middle of ') + (core || 'this place') + ' (' + why + ')';
  }
  /* a pick from outside the core, for a place with too few: its count in plain words */
  function wideReason(M, P, v) {
    const s = P.SRCI[v], g = P.gNames[P.GRP[v]], x = M.SG[v];
    const count = s === 1 ? intS(x) + (x === 1 ? ' citation, ' : ' citations, ') + g : s === 3 ? intS(x) + ' points on Hacker News' : kS(x) + ' views, ' + g;
    return 'Among the works nearest the middle of this place: ' + count;
  }

  /* picksFor(M, ids, n, opts): up to n picks from the works of ids (item indices; a preprint counts as its paper).
     opts.centre(works) -> Map work -> share of the set closer to its centre by text (0 the most central). Required.
     opts.coreOf(v) -> the name of the part a pick is central in, or null for the set itself (the default); a region
     passes the work's cluster name, with opts.centre giving closeness within each cluster.
     opts.near(v, inSet) -> share of v's nearest works by text in the set; without it the neighbour test is skipped.
     opts.perSource -> at most this many from one source (default PER_SOURCE; the page's sources filter raises it when
     the filter keeps one or two sources, where the cap would leave every place under MIN).
     Returns [{ i, id, source, side, signal, reason, rank, of, group, centre, near, loose? }] in display order. */
  function picksFor(M, ids, n = 5, opts = {}) {
    const P = prepare(M), CAP = Math.max(PER_SOURCE, opts.perSource || 0);
    const works = CA.worksOf(M, ids).filter((v) => !M.TW[v]);
    if (!works.length || n <= 0) return [];
    if (typeof opts.centre !== 'function') throw new Error('picksFor needs opts.centre');
    const cmap = opts.centre(works);
    const centreOf = (v) => (cmap.has(v) ? cmap.get(v) : 1);
    const coreOf = opts.coreOf || (() => null);
    const titleOf = (v) => M.D.items.t[v] || '';
    // and at least half of its nearest works by text in the set: opts.near(v, inSet) -> share (no opts.near: not tested)
    const inSet = new Uint8Array(M.N);
    for (const v of works) inSet[v] = 1;
    const nearMemo = new Map();
    const nearOf = (v) => { if (!opts.near) return null; if (!nearMemo.has(v)) nearMemo.set(v, opts.near(v, inSet)); return nearMemo.get(v); };
    // and, carrying none of the place's top phrases, NEAR_STRONG of its neighbours (opts.topic; without it not tested)
    const topicMemo = new Map();
    const topicOf = (v) => { if (!opts.topic) return null; if (!topicMemo.has(v)) topicMemo.set(v, opts.topic(v, M)); return topicMemo.get(v); };
    const onTopic = (v) => {
      const x = nearOf(v), t = topicOf(v);
      if (x != null && x < NEAR) return false;
      return t == null || t > 0 || (x != null && x >= NEAR_STRONG);
    };
    // one story once: nothing almost the same by text as a pick already taken (opts.same; without it not tested)
    const repeats = (v) => !!opts.same && out.some((p) => opts.same(p.i, v));
    const central = works.filter((v) => centreOf(v) < CENTRE && normTitle(titleOf(v)));
    // the standing of a pick among the central works of its group in the same core
    const peers = new Map();
    for (const v of central) if (P.GRP[v] >= 0) { const key = P.GRP[v] + '|' + coreOf(v); if (!peers.has(key)) peers.set(key, []); peers.get(key).push(v); }
    const standing = (v) => 1 + peers.get(P.GRP[v] + '|' + coreOf(v)).filter((w) => M.SG[w] > M.SG[v] && onTopic(w)).length;
    // candidates: signalled ones by source, best in their group first; works with no count, most central first
    const bySrc = new Map(), loose = [];
    for (const v of central) {
      if (P.RK[v] > 0 && M.SG[v] > 0) { const s = P.SRCI[v]; if (!bySrc.has(s)) bySrc.set(s, []); bySrc.get(s).push(v); }
      else if (M.SG[v] == null) loose.push(v);
    }
    const better = (a, b) => share(P, a) - share(P, b) || M.SG[b] - M.SG[a] || centreOf(a) - centreOf(b) || (M.ID[a] < M.ID[b] ? -1 : 1);
    for (const list of bySrc.values()) list.sort(better);
    loose.sort((a, b) => centreOf(a) - centreOf(b) || (M.ID[a] < M.ID[b] ? -1 : 1));

    const out = [], titles = new Set(), perSrc = new Map();
    const take = (v, reason, extra) => {
      titles.add(normTitle(titleOf(v)));
      const s = P.SRCI[v];
      perSrc.set(s, (perSrc.get(s) || 0) + 1);   // at most CAP
      out.push({ i: v, id: M.ID[v], source: SRC[s], side: sideOfSrc(s), signal: M.SG[v] ?? null, reason,
        rank: P.RK[v] || null, of: P.RGN[v] || null, group: P.GRP[v] >= 0 ? P.gNames[P.GRP[v]] : null,
        centre: Math.round(centreOf(v) * 1000) / 1000, near: nearOf(v) == null ? null : Math.round(nearOf(v) * 100) / 100, ...extra });
    };
    const cursor = new Map();
    const nextOf = (s) => {
      const list = bySrc.get(s);
      for (let k = cursor.get(s) || 0; k < list.length; k++) if (!titles.has(normTitle(titleOf(list[k]))) && onTopic(list[k]) && !repeats(list[k])) { cursor.set(s, k + 1); return list[k]; }
      cursor.set(s, list.length);
      return -1;
    };
    const pickLoose = () => {
      const sides = new Set(out.map((p) => p.side));
      const prefer = (v) => { const s = P.SRCI[v]; return (perSrc.get(s) ? 4 : 0) + (sides.has(sideOfSrc(s)) ? 2 : 0) + (s === 4 ? 0 : 1); };
      let best = -1;
      for (const v of loose) if (!titles.has(normTitle(titleOf(v))) && (perSrc.get(P.SRCI[v]) || 0) < CAP && (best < 0 || prefer(v) < prefer(best)) && onTopic(v) && !repeats(v)) best = v;   // loose is most central first
      if (best < 0) return false;
      const key = P.SRCI[best] + '|' + coreOf(best), k = 1 + out.filter((p) => p.loose && P.SRCI[p.i] + '|' + coreOf(p.i) === key).length;
      take(best, looseReason(P, best, k, coreOf(best)), { loose: true });
      return true;
    };
    // round 1: the best of each signalled source, one slot kept for a work with no count; round 2: the second best
    // (and on to round CAP when a filter keeps few sources)
    for (let round = 0; round < CAP && out.length < n; round++) {
      const heads = [];
      for (const s of bySrc.keys()) if ((perSrc.get(s) || 0) === round) { const v = nextOf(s); if (v >= 0) heads.push(v); }
      const onSide = (v) => out.filter((p) => p.side === sideOfSrc(P.SRCI[v])).length;
      heads.sort(round === 0 ? better : (a, b) => onSide(a) - onSide(b) || better(a, b));   // round 2: the side with fewer picks first
      const room = round === 0 && loose.length ? n - 1 : n;
      for (const v of heads) {
        if (out.length >= room) break;
        const k = standing(v), key = P.GRP[v] + '|' + coreOf(v) + '|' + k, tie = out.find((p) => p.tieKey === key);
        take(v, reasonOf(M, P, v, k, coreOf(v), !!tie), { tieKey: key, joint: !!tie });
        if (tie && !tie.joint) { tie.reason = reasonOf(M, P, tie.i, k, coreOf(tie.i), true); tie.joint = true; }
      }
      if (round === 0 && out.length < n) pickLoose();
    }
    while (out.length < Math.min(n, MIN) && pickLoose()) { /* fill to MIN with works with no count */ }
    if (out.length < Math.min(n, MIN)) {   // 6. still too few: the most central works with a count, from the whole place
      const wide = works.filter((v) => P.RK[v] > 0 && M.SG[v] > 0 && normTitle(titleOf(v)) && !out.some((p) => p.i === v))
        .sort((a, b) => centreOf(a) - centreOf(b) || (M.ID[a] < M.ID[b] ? -1 : 1));
      for (const v of wide) {
        if (out.length >= Math.min(n, MIN)) break;
        if (titles.has(normTitle(titleOf(v))) || (perSrc.get(P.SRCI[v]) || 0) >= CAP || repeats(v)) continue;
        take(v, wideReason(M, P, v), { wide: true });
      }
    }
    // tied picks next to each other ("Joint most cited ..." twice in a row), the order otherwise kept
    const at = new Map();
    out.forEach((p, k) => { if (p.tieKey && !at.has(p.tieKey)) at.set(p.tieKey, k); });
    return out.map((p, k) => [p, p.joint && p.tieKey ? at.get(p.tieKey) + k / 1e3 : k]).sort((a, b) => a[1] - b[1]).map((x) => x[0]);
  }

  /* how many of a place's top phrases (its phrases list: [phrase, count, lift], best first) work v carries; a paper
     with a preprint carries both items' phrases */
  function topicCount(M, phrases, v) {
    const top = phrases.slice(0, TOPIC).map((p) => p[0]);
    const own = M.WPH.get(v) || M.flat.subarray(M.off[v], M.off[v + 1]);
    let n = 0;
    for (const t of top) if (own.includes(t)) n++;
    return n;
  }

  /* the page's opts when it has per-work values only (picks.v1.json home, homeNear and same): closeness to the centre
     of the work's own cluster (uint16, share of the cluster closer, times 65535), the share of its 15 text neighbours in
     that cluster (byte, times 255), the top phrases of its own cluster (from the atlas), and the pairs of works in one
     cluster whose texts are SAME or closer (uint32 pairs). For a cluster the page then picks exactly what
     build_picks.mjs picked; a set across clusters misses the pairs that cross them. */
  const fromArrays = (centreU16, nearU8, sameU32) => {
    const same = new Set();
    if (sameU32) for (let k = 0; k + 1 < sameU32.length; k += 2) { same.add(sameU32[k] + ':' + sameU32[k + 1]); same.add(sameU32[k + 1] + ':' + sameU32[k]); }
    return { centre: () => ({ has: () => true, get: (v) => centreU16[v] / 65535 }), near: (v) => nearU8[v] / 255,
      topic: (v, M) => topicCount(M, M.D.clusters[M.C[v]].phrases, v), same: sameU32 ? (a, b) => same.has(a + ':' + b) : null };
  };

  return { prepare, picksFor, fromArrays, topicCount, normTitle, RULE, CENTRE, NEAR, TOPIC, NEAR_STRONG, SAME, TOP_TENTH, MIN, PER_SOURCE, LOW, SRC };
})();
