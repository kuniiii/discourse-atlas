/* picks.js: a few works worth opening from a set of works (a place on the map, a spot, a box), each with its reason in
   plain words. Pure (no DOM): the page calls it live and scripts/launch/build_picks.mjs calls the same code in node.
   Exports: PICKS (prepare, picksFor, fromArrays, RULE, ...).

   The rule (PICKS.RULE says it in words for the Method page). 5 Dec 2026: a blind comparison of seven rules chose
   this one. The rule before it took picks only from the third of a place nearest its middle by text. A reader then
   saw "most cited ..." on a pick while the list under it held a work of the same kind with more, and the lines spoke
   of a middle no reader can check. Now each pick has one job, and its line says only what code can check against the
   works of the place. scripts/launch/build_picks.mjs has the measures.

   0. The on-topic test, for every pick: the work is not in the fifth (MIN_FIT) of the place's works farthest from its
      middle by text, and it carries one of the place's TOPIC top phrases or NEAR_WIDE of its nearest works by text are
      in the place. In a region it must also be out of the farthest fifth of its own cluster (opts.alsoOut).
      One story once: a work whose text is SAME or closer (cosine) to a pick already taken, or that has its title, is
      passed over. A venue paper and its arXiv preprint are one work.
   1. The most counted (views, citations, points; a count of zero is no count). A kind is a source: talk, venue paper,
      arXiv preprint, Hacker News story, YC company, podcast episode. The larger group of the set (Research or Builders,
      by works) gives the most counted work of its kind with the most counted works (COUNTED or more) that passes the
      test. The smaller group gives one too when it holds SMALL_SHARE or more of the set; when none of its counted
      works can be a pick, it gives the work of its largest kind closest to the middle, if that one passes. When the
      smaller group holds less, its turn goes to the next counted kind. A third kind gives one when it has THIRD_KIND
      or more counted works.
      A "most" pick must be among the top TOP_N of its kind in the set by count. Rank 1 reads "Most cited ...". A
      lower rank gives the rank, no more: why the works above it are no picks (the test, one story once) is the
      Method page's to say, not each line's. When the first that passes ranks lower than TOP_N, the pick is the
      kind's most counted work in the third (MIDDLE) nearest the middle, said as "near this place's middle", if that
      one passes; else the next kind takes the turn.
   2. Closest to what the place is about (needs opts.phrases, so one place): of the works that carry two or more of
      the top phrases (one or more when fewer than TWO_MIN works carry two), the one nearest the middle by text.
   3. New and strong: of the works of the last RECENT months that pass the test and whose count beats at least STRONG
      (an area's meta.page.strong, where it has one) of their kind's counted works on the whole map, the one that stands highest on the map. Where there is none: the
      recent work nearest the middle ("New here"). A work is recent by the month it first came out: a venue paper
      with an earlier preprint counts from the preprint's month.
   4. A job that lands on a work that is already a pick adds words to that pick ("Also ..."), no second pick. A set
      with a closest job and fewer than MIN picks takes its 2nd or 3rd closest (DEEP). "Most ..." lines come first.
   Every number in a line is counted here from the works handed in, so a line is true of the list a reader sees. A
   line says the fact a reader can check (a count, a rank, a month), not the rule that chose it.

   The words for the kinds and their counts are the area's (M.A, the data's meta.page; the AI discourse area's are
   atlas-v4/area.json). RULE is written for that area, whose Method page prints it. In an area with no two sides the
   kind with the most counted works takes the first turn and the next kind the second. */
const PICKS = (() => {
  const MIN = 3, MAX = 5, MIN_FIT = 0.2, TOPIC = 14, NN = 15, NEAR_WIDE = 10 / 15, SAME = 0.75, COUNTED = 3, SMALL_SHARE = 0.2, THIRD_KIND = 10, TOP_N = 5, MIDDLE = 1 / 3, TWO_MIN = 5, SHOWN = 8, RECENT = 3, STRONG = 0.5, DEEP = 3;
  const WORD = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
  const PART = { 2: 'half', 3: 'third', 4: 'quarter', 5: 'fifth' };
  const strongOf = (M) => (M.A.strong != null ? M.A.strong : STRONG);   // an area's own bar (areas other than the AI discourse's: the top fifth)
  const part = (x) => PART[Math.round(1 / x)] || Math.round(100 * x) + '%';
  const RULE = [
    'Each place shows ' + WORD[MIN] + ' to ' + WORD[MAX] + ' picks, and each pick has one reason that its line names.',
    'A work can be a pick only if it passes the on-topic test: it is not in the ' + part(MIN_FIT) + ' of the place’s works farthest from its middle by text, and it carries one of the place’s ' + TOPIC + ' top phrases or ' + Math.round(NEAR_WIDE * NN) + ' of its ' + NN + ' nearest works by text are in the place.',
    'In a region a pick must also be out of the farthest ' + part(MIN_FIT) + ' of its own place.',
    'One story once: a work whose text is almost the same as a pick already taken (cosine ' + SAME + ' or more), or that has the same title, is passed over.',
    'The most counted: the larger group of the place (researchers or AI builders) gives its most cited, most viewed or most upvoted work that passes the test; the smaller group gives one too when it holds a ' + part(SMALL_SHARE) + ' or more of the place; a third kind of source gives one when it has ' + THIRD_KIND + ' or more counted works.',
    'A “most” pick must be among the top ' + TOP_N + ' of its kind in the place by count, and its line gives its rank; if none of the top ' + TOP_N + ' passes, the pick is the work of that kind with the highest count in the ' + part(MIDDLE) + ' of the place nearest its middle, or the next kind takes the turn.',
    'Closest to what the place is about: of the works that carry two or more top phrases, the one nearest the place’s middle by text.',
    'New and strong: of the works from the last ' + WORD[RECENT] + ' months that pass the test and whose count beats at least ' + part(STRONG) + ' of their kind on the whole map, the one that stands highest on the map.',
    'Where no recent work is that strong, the pick is the recent work nearest the middle; a place that still has fewer than ' + WORD[MIN] + ' picks takes the 2nd or 3rd closest.'];

  const normTitle = (t) => String(t || '').toLowerCase().replace(/^(show|ask|launch|tell) hn:\s*/, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const intS = (v) => Math.round(v).toLocaleString('en-US');
  const kS = (v) => (v >= 1e6 ? (v / 1e6).toFixed(v >= 1e7 ? 0 : 1).replace(/\.0$/, '') + 'M' : v >= 1e4 ? Math.round(v / 1e3) + 'k' : v >= 1e3 ? (v / 1e3).toFixed(1).replace(/\.0$/, '') + 'k' : String(Math.round(v)));
  const ord = (n) => { const t = n % 100; return n + (t >= 11 && t <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th'); };   // 1st, 2nd, 3rd, 4th, 11th
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const LINE = 140;   // a reason is one line of plain words; a second job ("Also ...") is said only where it fits the line
  const fill = (t, v) => String(t).replace(/\{(\w+)\}/g, (m, k) => (k in v ? v[k] : m));

  /* once per model: each item's source (its kind), its signal group (and the group's name), its rank in the group (the
     echoes and the entry read those), and per kind the counts of every counted work on the map, sorted, for "more
     than 94% of the 4,696 Hacker News stories on this map" (KC), next to how many works the kind has at all (KN) */
  function prepare(M) {
    if (M.picks) return M.picks;
    const D = M.D, N = M.N, SER = D.series, ST = M.A.streams;
    const SRC = ST.map((s) => s.one), KINDS = ST.map((s) => s.many), VERB = ST.map((s) => (s.count ? s.count.verb : ''));
    const EVENT_BY = M.A.group_prefix || [], SIDE_KEY = M.TWO ? ST.map((s) => M.A.sides[M.A.kinds[s.kind].side].key) : ST.map(() => '');
    const ranked = (s, how) => !!ST[s].count && ST[s].count.rank === how;
    const WITH = (s) => ' with ' + ST[s].count.many;   // "of the 25 venue papers with citations here": a count of zero is no count
    const countWords = (s, x) => { const c = ST[s].count; return (c.round ? kS(x) : intS(x)) + ' ' + (x === 1 && c.one ? c.one : c.many); };
    const SRCI = new Uint8Array(N), GRP = new Int32Array(N).fill(-1), RK = new Int32Array(N), RGN = new Int32Array(N);
    const bit = (k) => M.gBit.get(k);
    const SHOWS = M.A.count_groups ? D.groups.map((g) => g.key).filter((k) => k.startsWith(M.A.count_groups)) : [];   // every show area.yaml lists
    const showName = SHOWS.map((k) => (D.groups.find((g) => g.key === k) || {}).label || k);
    const groups = new Map(), first = new Map(), all = new Map();   // all: every item of the group, with a count or not
    for (let i = 0; i < N; i++) {
      const s = SER[M.SE[i]].stream;
      SRCI[i] = s;
      if (M.SG[i] != null && !ST[s].count) M.SG[i] = null;   // a number this kind of work has no words for (area.yaml words.lenses.count): not a count
      let g = null;
      if (ranked(s, 'series')) g = 'se' + M.SE[i];
      else if (ranked(s, 'group')) { const b = SHOWS.findIndex((k) => bit(k) != null && (M.MASK[i] & (1 << bit(k)))); if (b >= 0) g = 'pod' + b; }
      if (g != null) all.set(g, (all.get(g) || 0) + 1);
      if (g == null || M.SG[i] == null) continue;
      if (!groups.has(g)) { groups.set(g, []); first.set(g, i); }
      groups.get(g).push(i);
    }
    const gNames = [], gAll = [];
    for (const [g, list] of groups) {
      const gi = gNames.length, i0 = first.get(g);
      let name = g.startsWith('pod') ? showName[+g.slice(3)] : SER[+g.slice(2)].name;
      for (const [k, pre] of EVENT_BY) if (bit(k) != null && (M.MASK[i0] & (1 << bit(k)))) { name = pre + name; break; }
      gNames.push(name); gAll.push(all.get(g));
      const sigs = list.map((i) => M.SG[i]).sort((a, b) => b - a);
      for (const i of list) {
        let lo = 0, hi = sigs.length;
        while (lo < hi) { const mid = (lo + hi) >> 1; if (sigs[mid] > M.SG[i]) lo = mid + 1; else hi = mid; }
        RK[i] = lo + 1; RGN[i] = list.length; GRP[i] = gi;
      }
    }
    const kc = SRC.map(() => []), KN = SRC.map(() => 0);
    for (let i = 0; i < N; i++) { if (M.TW[i]) continue; KN[SRCI[i]]++; if (M.SG[i] > 0) kc[SRCI[i]].push(M.SG[i]); }
    const KC = kc.map((a) => Float64Array.from(a).sort());
    M.picks = { SRCI, GRP, RK, RGN, gNames, gAll, KC, KN, SRC, KINDS, VERB, SIDE_KEY, WITH, countWords };
    return M.picks;
  }

  /* how many of a place's top phrases (its phrases list: [phrase, count, lift], best first) work v carries, and which;
     a paper with a preprint carries both items' phrases */
  function topicIds(M, phrases, v) {
    const own = M.WPH.get(v) || M.flat.subarray(M.off[v], M.off[v + 1]);
    return phrases.slice(0, TOPIC).map((p) => p[0]).filter((t) => own.includes(t));
  }
  const topicCount = (M, phrases, v) => topicIds(M, phrases, v).length;

  /* picksFor(M, ids, n, opts): up to n picks from the works of ids (item indices; a preprint counts as its paper).
     opts.centre(works) -> Map work -> share of the set closer to its middle by text (0 the nearest). Required.
     opts.near(v, inSet) -> share of v's NN nearest works by text in the set.
     opts.topic(v, M) -> how many of the place's top phrases v carries. With neither near nor topic the second half
     of the on-topic test is not run (a fixture); with one of them, that one decides.
     opts.phrases -> the place's phrases list, best first, when the set lies in one place: the closest job runs, and
     topic comes from it when opts.topic is not given. Without it (a box, a phrase across the map) there is no
     closest job and no fill.
     opts.same(a, b) -> true for two works whose texts are SAME or closer (no opts.same: only titles are compared).
     opts.alsoOut(v) -> true for a work that is out on a second count; a region passes the farthest fifth of the
     work's own cluster.
     opts.share -> the first side's share (research) of the works (default: counted here from the works).
     opts.noun -> what a whole set is called: 'region' gives "in this region" (default 'place'). Words only.
     opts.here -> for a set that is not a whole place (a box, a phrase, works under a sources filter): the words for
     it, as in "Most upvoted Hacker News story in this box". Words only.
     opts.own -> true when centre, near and topic speak of each work's own place, as the page's shipped values do for
     a set across places: the lines then say "its place's middle". Words only.
     Returns [{ i, id, source, side, signal, job, reason, rank, of, centre, near, topic }] in display order; job is
     'most', 'smaller group', 'closest', 'new and strong', 'new here' or 'fill'; rank and of are the work's place
     among the counted works of its kind in the set. */
  function picksFor(M, ids, n = MAX, opts = {}) {
    const P = prepare(M), { SRC, KINDS, VERB, WITH, countWords } = P, [ONE, MANY] = M.A.item, sideOfSrc = (s) => P.SIDE_KEY[s];
    const works = CA.worksOf(M, ids).filter((v) => !M.TW[v]);
    if (!works.length || n <= 0) return [];
    if (typeof opts.centre !== 'function') throw new Error('picksFor needs opts.centre');
    const cmap = opts.centre(works);
    const fit = (v) => (cmap.has(v) ? cmap.get(v) : 1);
    const byFit = (a, b) => fit(a) - fit(b) || a - b;
    const titleOf = (v) => normTitle(M.D.items.t[v]);
    const hasC = (v) => M.SG[v] > 0;
    const memo = (f) => { const m = new Map(); return (v) => { if (!m.has(v)) m.set(v, f(v)); return m.get(v); }; };
    const inSet = new Uint8Array(M.N);
    for (const v of works) inSet[v] = 1;
    const nearOf = opts.near ? memo((v) => opts.near(v, inSet)) : null;
    const topicOf = opts.topic ? memo((v) => opts.topic(v, M)) : opts.phrases ? memo((v) => topicCount(M, opts.phrases, v)) : null;
    // the on-topic test (the cheap halves first: the neighbours of a work are costly to find in the build)
    const passes = memo((v) => fit(v) < 1 - MIN_FIT && !!titleOf(v) && !(opts.alsoOut && opts.alsoOut(v))
      && ((!topicOf && !nearOf) || (!!topicOf && topicOf(v) >= 1) || (!!nearOf && nearOf(v) >= NEAR_WIDE - 1e-9)));
    // the kinds of the set: all their works, the counted ones (most counted first), all by closeness to the middle
    const kinds = new Map();
    for (const v of works) { const s = P.SRCI[v]; if (!kinds.has(s)) kinds.set(s, { s, all: [], cnt: [] }); const k = kinds.get(s); k.all.push(v); if (hasC(v)) k.cnt.push(v); }
    for (const k of kinds.values()) { k.cnt.sort((a, b) => M.SG[b] - M.SG[a] || byFit(a, b)); k.byFit = k.all.slice().sort(byFit); }
    const order = [...kinds.values()].sort((a, b) => b.all.length - a.all.length || a.s - b.s);
    const rank = (v) => 1 + kinds.get(P.SRCI[v]).cnt.filter((w) => M.SG[w] > M.SG[v]).length;
    const share = opts.share != null ? opts.share : works.filter((v) => M.SIDE[v] === 0).length / works.length;
    const [A0, A1] = M.TWO ? M.A.sides.map((s) => s.key) : [null, null], big = share > 0.5 ? A0 : A1, small = big === A0 ? A1 : A0;   // no sides: no group to hold a turn for
    // the words for the set and for its middle
    const NOUN = opts.noun || 'place', here = opts.here || '', own = !!opts.own;
    const IN = here || 'in this ' + NOUN, HERE = here || 'here';
    const MID = own ? 'its place\'s middle' : 'this ' + NOUN + '\'s middle';
    const these = here.endsWith(' these ' + MANY);
    const worksOf = (m) => (!here ? null : 'the ' + (these ? intS(m) + ' of these ' + MANY : intS(m) + ' ' + MANY + ' ' + here));   // "the 15 works in this box", "the 15 of these works"
    const onlyWork = !here ? null : 'the only ' + (these ? 'one of these ' + MANY : ONE + ' ' + here);
    const oneOf = (m) => (!here ? 'one of its ' + intS(m) + ' ' + MANY : these ? 'one of ' + intS(m) + ' of these ' + MANY : 'one of the ' + intS(m) + ' ' + MANY + ' ' + here);   // "one of its 39 works", "one of 39 of these works"
    // the month a line names is the work's own month, the one its row shows. A paper with an earlier preprint is new by
    // the preprint's month (M.MP, never later than its own), so a line counts works "first out since" a month.
    const monthOf = (v) => { const [y, m] = M.D.meta.months[M.MO[v]].split('-'); return MONTHS[+m - 1].slice(0, 3) + ' ' + y; };
    // said only of a work with no count at all: a count of zero shows on its row ("0 citations"), so the line adds nothing
    const anyCount = M.A.streams.some((x) => x.count);   // an area whose items carry no counts at all says nothing of them
    const noCount = (v) => (M.SG[v] != null || !anyCount ? '' : ' No count for ' + (P.KC[P.SRCI[v]].length ? 'this one' : KINDS[P.SRCI[v]]) + '.');

    const picks = [], used = new Set();
    const picked = (v) => picks.find((q) => q.i === v);
    const take = (v, job, why) => { picks.push({ i: v, job, why, tails: [] }); };
    const full = () => picks.length >= n;
    // one story once: v is a pick, or tells what a pick tells (text or title)
    const clash = (v) => picks.some((q) => q.i === v || (!!opts.same && opts.same(q.i, v)) || (titleOf(v) && titleOf(v) === titleOf(q.i)));
    const free = (v) => passes(v) && !clash(v);

    /* "Most upvoted Hacker News story in this place: 1,044 points." or, lower in its kind, "1,033 points, 4th of the
       131 Hacker News stories here." Written last, against all picks. */
    const countLine = (k, v) => {
      const s = k.s, x = M.SG[v], r = rank(v);
      if (r === 1) return (k.cnt.filter((w) => M.SG[w] === x).length > 1 ? 'Joint most ' : 'Most ') + VERB[s] + ' ' + SRC[s] + ' ' + IN + ': ' + countWords(s, x) + '.';
      return countWords(s, x) + ', ' + ord(r) + ' of the ' + intS(k.cnt.length) + ' ' + KINDS[s] + (k.cnt.length < k.all.length ? WITH(s) : '') + ' ' + HERE + '.';
    };
    /* one "most" pick from the first kind of the list that can give one */
    const most = (ks, job) => {
      for (const k of ks) {
        if (full()) return false;
        used.add(k.s);
        const v = k.cnt.find(free);
        if (v == null) continue;
        if (rank(v) <= TOP_N) { take(v, job, () => countLine(k, v)); return true; }
        // none of the kind's top TOP_N can be a pick: its most counted work in the third nearest the middle, "near the middle"
        const third = k.cnt.filter((w) => fit(w) <= MIDDLE), w = third[0];
        if (w != null && third.length >= 2 && free(w)) {
          const s = k.s, some = third.length < k.all.filter((u) => fit(u) <= MIDDLE).length;
          take(w, job, () => (third.filter((u) => M.SG[u] === M.SG[w]).length > 1 ? 'Joint most ' : 'Most ') + VERB[s] + ' of the ' + intS(third.length) + ' ' + KINDS[s] + (some ? WITH(s) : '') + (here ? ' ' + here : '')
            + ' near ' + (own ? 'the middle of their places' : 'this ' + NOUN + '\'s middle') + ': ' + countWords(s, M.SG[w]) + '.');
          return true;
        }
      }
      return false;
    };
    const byCnt = (a, b) => b.cnt.length - a.cnt.length || a.s - b.s;
    const counted = (min, group) => order.filter((k) => k.cnt.length >= min && !used.has(k.s) && (!group || sideOfSrc(k.s) === group)).sort(byCnt);
    most(counted(COUNTED, big), 'most');
    if (M.TWO && Math.min(share, 1 - share) >= SMALL_SHARE) {
      if (!most(counted(1, small), 'smaller group') && !full()) {
        const k = order.find((x) => sideOfSrc(x.s) === small), v = k && k.byFit[0];
        if (v != null && free(v)) {
          take(v, 'smaller group', () => (k.all.length === 1 ? (here ? 'The only ' + SRC[k.s] + ' ' + here : 'This ' + NOUN + '\'s only ' + SRC[k.s])
            : 'The closest to ' + MID + ' of ' + (here ? 'the ' : 'its ') + intS(k.all.length) + ' ' + KINDS[k.s] + (here ? ' ' + here : '')) + '.' + noCount(v));
          used.add(k.s);
        }
      }
    } else most(counted(COUNTED), 'most');
    most(counted(THIRD_KIND), 'most');

    // closest to what the place is about
    let cands = null, closeLine = null;
    if (opts.phrases && topicOf) {
      let two = true;
      cands = works.filter((v) => topicOf(v) >= 2);
      if (cands.length < TWO_MIN) { two = false; cands = works.filter((v) => topicOf(v) >= 1); }
      cands.sort(byFit);
      // the phrases a line names: two the work carries, first those among the place's first SHOWN
      const label = (t) => { const x = M.D.vocab[t]; return Array.isArray(x) ? x[1] || x[0] : String(x); };
      const first = opts.phrases.slice(0, SHOWN).map((p) => label(p[0]));
      const named = (v) => { const nm = topicIds(M, opts.phrases, v).map(label), vis = nm.filter((x) => first.includes(x)); return (vis.length ? vis : nm).slice(0, 2).map((x) => '"' + x + '"'); };
      const m = cands.length;
      // one line: at most LINE characters. Two phrases that would run past it give way to the first, "among them"
      closeLine = (v, pos) => {
        const n = (two ? 'two' : 'one') + ' or more ';
        const head = m === 1 ? 'Closest to what this ' + NOUN + ' is about: ' + (onlyWork || 'the only ' + ONE + ' here') + ' that carries ' + n + 'of its top phrases ('
          : (pos === 1 ? 'Closest' : ord(pos) + ' closest') + ' to this ' + NOUN + '\'s middle of ' + (worksOf(m) || 'the ' + intS(m) + ' ' + MANY + ' here') + ' with ' + n + 'top phrases (';
        const nm = named(v), line = head + (two && nm.length === 1 ? 'among them ' : '') + nm.join(', ') + ').';
        return line.length > LINE && nm.length > 1 ? head + 'among them ' + nm[0] + ').' : line;
      };
      const held = cands.length ? picked(cands[0]) : null;
      // a set cut down by a filter or a phrase: the pick is the closest of those works, not of the whole place
      if (held) held.tails.push(' Also the closest' + (!here ? '' : these ? ' of these ' + MANY : ' ' + here) + ' to what this ' + NOUN + ' is about.');
      else if (!full()) { const v = cands.find(free); if (v != null) { const pos = cands.indexOf(v) + 1; take(v, 'closest', () => closeLine(v, pos)); } }
    }

    // new and strong, or new here
    {
      const from = M.NM - RECENT, recent = works.filter((v) => M.MP[v] >= from);
      const below = memo((v) => { const a = P.KC[P.SRCI[v]]; let lo = 0, hi = a.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (a[mid] < M.SG[v]) lo = mid + 1; else hi = mid; } return lo; });   // counted works of its kind on the map with a smaller count
      const pct = (v) => below(v) / P.KC[P.SRCI[v]].length;
      const strong = recent.filter((v) => hasC(v) && pct(v) >= strongOf(M) && passes(v)).sort((a, b) => pct(b) - pct(a) || byFit(a, b));
      const held = strong.length ? picked(strong[0]) : null;
      if (held) held.tails.push(' Also new and strong (' + monthOf(held.i) + ').');
      else {
        const v = full() ? null : strong.find((w) => !clash(w));
        if (v != null) {
          // "more than X%" must hold strictly: a share of exactly 94% reads "more than 93%"
          const s = P.SRCI[v], all = P.KC[s].length, x = (100 * below(v)) % all === 0 ? 100 * below(v) / all - 1 : Math.floor(100 * below(v) / all);
          take(v, 'new and strong', () => 'New and strong (' + monthOf(v) + '): ' + countWords(s, M.SG[v]) + ', more than ' + x + '% of the ' + intS(all) + ' ' + KINDS[s] + (all < P.KN[s] ? WITH(s) : '') + ' on this map.');
        } else {
          const cand = recent.slice().sort(byFit), h2 = cand.length ? picked(cand[0]) : null;
          if (h2) h2.tails.push(' Also new here (' + monthOf(h2.i) + ').');
          else if (!full()) {
            const w = cand.find(free);
            if (w != null) {
              // the recent work nearest the middle that is free; its line says it is new, and of how many
              const since = MONTHS[+M.D.meta.months[Math.max(0, from)].split('-')[1] - 1];
              take(w, 'new here', () => 'New here (' + monthOf(w) + '): ' + (cand.length === 1 ? onlyWork || 'this ' + NOUN + '\'s only ' + ONE : oneOf(cand.length)) + ' out since ' + since + '.' + noCount(w));
            }
          }
        }
      }
    }
    // a place still under MIN picks takes its 2nd or 3rd closest
    if (cands) while (picks.length < Math.min(n, MIN)) {
      const v = cands.find(free);
      if (v == null) break;
      const pos = cands.indexOf(v) + 1;
      if (pos > DEEP) break;
      take(v, 'fill', () => closeLine(v, pos));
    }
    const out = picks.map((q) => {
      const v = q.i, s = P.SRCI[v];
      return { i: v, id: M.ID[v], source: SRC[s], side: sideOfSrc(s), signal: M.SG[v] ?? null, job: q.job, reason: q.tails.reduce((line, tail) => (line.length + tail.length <= LINE ? line + tail : line), q.why()),
        rank: hasC(v) ? rank(v) : null, of: hasC(v) ? kinds.get(s).cnt.length : null,
        centre: Math.floor(fit(v) * 1000) / 1000, near: nearOf ? Math.round(nearOf(v) * 100) / 100 : null, topic: topicOf ? topicOf(v) : null };
    });
    // "Most ..." lines first, the order otherwise kept
    const lead = (p) => (/^(Joint m|M)ost /.test(p.reason) ? 0 : 1);
    return out.map((p, k) => [p, k]).sort((a, b) => lead(a[0]) - lead(b[0]) || a[1] - b[1]).map((x) => x[0]);
  }

  /* the page's opts when it has per-work values only (picks.v1.json home, homeNear and same): closeness to the middle
     of the work's own cluster (uint16, share of the cluster closer, times 65535), the share of its NN text neighbours in
     that cluster (byte, times 255; filled for the works that are not in their cluster's farthest fifth), the top phrases
     of its own cluster (from the atlas), and the pairs of works in one cluster whose texts are SAME or closer (uint32
     pairs). For a cluster, handed its phrases (opts.phrases), the page then picks exactly what build_picks.mjs picked.
     A set across clusters passes opts.own: every value speaks of the work's own place, and the pairs that cross
     clusters are missed. */
  const fromArrays = (centreU16, nearU8, sameU32) => {
    const same = new Set();
    if (sameU32) for (let k = 0; k + 1 < sameU32.length; k += 2) { same.add(sameU32[k] + ':' + sameU32[k + 1]); same.add(sameU32[k + 1] + ':' + sameU32[k]); }
    return { centre: () => ({ has: () => true, get: (v) => centreU16[v] / 65535 }), near: (v) => nearU8[v] / 255,
      topic: (v, M) => topicCount(M, M.D.clusters[M.C[v]].phrases, v), same: sameU32 ? (a, b) => same.has(a + ':' + b) : null };
  };

  return { prepare, picksFor, fromArrays, topicCount, normTitle, RULE, fill,
    MIN, MAX, MIN_FIT, TOPIC, NN, NEAR_WIDE, SAME, COUNTED, SMALL_SHARE, THIRD_KIND, TOP_N, MIDDLE, TWO_MIN, SHOWN, RECENT, STRONG, DEEP };
})();
