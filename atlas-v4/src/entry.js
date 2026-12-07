/* entry.js: where a visit starts, and the picks of every focus: a short way to a link worth opening.
   The picks come from picks.js (scripts/launch/build_picks.mjs wrote them for every region and cluster into
   picks.v1.json; any other set, a box, a spot, a phrase, a work's neighbourhood, gets them live by the same rule).
   They are computed once per focus over all months (a sources filter picks again among its works), and then stay still.
   A visit starts on the About tab (startParts: the places rising in the last months). The Focus tab with no focus shows one of four entries, b unless a
   tools build's address picks another (#entry=e|a|b|c), kept to compare them:
     e  echoes: recent works, each with the nearest older work by text from the other
        group (researchers or AI builders) (build_picks.mjs's buildFresh has the rule and the reader panel behind it)
     a  three findings by code, each one line with three place links and the top pick of the three
     b  the whole map as before: its count, its groups, its highest-signal works, the compass's examples
     c  six place links by signal, no findings: the six places whose best work stands highest in its own group
   Exports: ENTRY_OK, ENTRY_DEF, ECHOES, pairBox, picksOf, picksSection, entryParts, startParts, shortWhy, FINDINGS, SIX, RISING, sparkSvg, SPARK_MX. */
const ENTRY_OK = ['e', 'a', 'b', 'c'], ENTRY_DEF = 'b';   // b: the Focus tab with no focus is the whole map's panel; the others (the echoes among them) open by address in a tools build
st.entry = ENTRY_DEF;
/* a model's grab-bag clusters ("Mixed: ...") are never a door from the entry */
const mixedPlace = (k) => /^Mixed\b/i.test((PK && PK.places[k] && PK.places[k].name) || '');
const PLACE_PICKS = new Map();
if (PK) for (const [k, p] of Object.entries(PK.places)) PLACE_PICKS.set(k, p.picks.map((q) => ({ ...q, i: ID_INDEX.has(q.id) ? ID_INDEX.get(q.id) : -1 })).filter((q) => q.i >= 0));
/* the picks of a focus: a region or a cluster as built; any other set live, by the same rule. Under a sources filter
   every focus (the whole map too) picks live from its works in the filter, by the same rule: one pick per job, so a
   filter that keeps one kind of source gets its most counted work, a new one and, in a place, the closest ones */
function picksOf(f) {
  if (!PK || (isEmpty(f) && !lensOn())) return [];
  return remember('picks|' + focusKey(f) + '|' + lensKey(), () => {
    const wh = f.where, lm = lensMask();
    if (!lm && wh && !f.what && (wh.k === 'r' || wh.k === 'c')) return PLACE_PICKS.get(wh.k + ':' + wh.id) || [];
    const fm = fMask(f), ids = [];
    for (let i = 0; i < N; i++) if ((!fm || fm[i]) && (!lm || lm[i])) ids.push(i);
    /* a set that is not one whole place says so in its reasons ("most cited ... in this box"), never "in this place":
       a phrase, a theme or an asked set cuts any place, box or the map down to the works that carry it, and a sources
       filter can keep part of a kind (CHI and UIST of the venue papers), so its lines count "among these works".
       The page's closeness, neighbours and phrases are those of each work's own place: inside one place its lines
       speak of that place's middle and phrases (and the closest job runs), across places of "its own place". */
    const one = !!wh && wh.k === 'c';
    const here = f.what || lm || !wh ? 'among these works' : wh.k === 'b' ? 'in this box' : 'among these works';
    return PICKS.picksFor(M, ids, PICKS.MAX, { ...PICK_OPTS, here, own: !one, ...(one ? { phrases: CL[wh.id].phrases } : null) });
  });
}
/* the works the map labels for a focus (scene.js's callouts): its picks that the sources filter and the time range
   keep, so the map and the panel name the same works and never label a faded dot; with none left, the panel's first
   works. The box around an echo (its pin, or its shared link) labels the two works of the pair first. */
const calloutWorks = (f) => {
  const lm = lensMask(), keeps = (i) => (!lm || lm[i]) && (weighted() || CA.dotInW(M, i, st.win));
  const P = picksOf(f).map((p) => p.i).filter(keeps), wh = f.where;
  const bk = (B) => B.map((x) => Math.round(x * 1e4)).join();   // as the address writes a box: a shared link carries it rounded
  const e = wh && wh.k === 'b' && !f.what ? ECHOES.find((p) => bk(pairBox(p)) === bk(wh.B)) : null;
  if (e) { const two = [CA.workOf(M, e.i), CA.workOf(M, e.j)].filter(keeps); if (two.length) return [...two, ...P.filter((i) => !two.includes(i))]; }
  return P.length ? P : panelWorks(f).slice(0, TITLE_N);
};
/* the sources a place's picks can come from: its works that pass the on-topic test of the pick rule (not in the
   farthest fifth of their cluster by text, and a top phrase of it or most of their text neighbours there), as a check
   reads them */
function coreSources(kind, id) {
  const fm = whereMask({ k: kind, id }), s = new Set();
  if (!PICK_OPTS) return { sources: 0, works: 0 };
  const C = PICK_OPTS.centre();
  let n = 0;
  for (let v = 0; v < N; v++) if (fm[v] && !M.TW[v] && C.get(v) < 1 - PICKS.MIN_FIT && (PICK_OPTS.topic(v, M) > 0 || PICK_OPTS.near(v) >= PICKS.NEAR_WIDE - 1e-9) && PICKS.normTitle(IT.t[v])) { s.add(M.L[v]); n++; }
  return { sources: s.size, works: n };
}
/* a pick's reason in a few words, for the entry: "1,012 points on Hacker News", "14 citations, PACM HCI 2025"; a
   work with no count is named by its kind, no more (the full reason is on hover and in the place) */
function shortWhy(i) {
  const P = PICKS.prepare(M), s = P.SRCI[i], g = P.GRP[i] >= 0 ? P.gNames[P.GRP[i]] : '', x = M.SG[i];
  if (x == null || !(x > 0)) return (s === 2 ? 'an ' : 'a ') + PICKS.SRC[s];
  if (s === 3) return int(x) + ' points on Hacker News';
  if (s === 1) return int(x) + (x === 1 ? ' citation, ' : ' citations, ') + g;
  return fmt.k(x) + ' views, ' + g;
}
/* how high a pick stands in its own group: the share of the group above it (0 the top); no count: 1 */
const standing = (i) => { const P = PICKS.prepare(M); return P.RK[i] > 0 && M.SG[i] > 0 ? (P.RK[i] - 1) / P.RGN[i] : 1; };
function pickRow(p) {
  return E('li', { class: 'item pick', dataset: { id: M.ID[p.i] } },
    E('span', { class: 'side-dot', style: { background: COL.side[sideOf(p.i)] }, title: SIDE_NAME[sideOf(p.i)] }),
    E('a', { class: 'item-title', href: urlOf(p.i), target: '_blank', rel: 'noopener', text: titleOf(p.i) }),
    E('div', { class: 'pick-why', text: p.reason }));
}
function picksSection(f) {
  if (!PK) return null;
  const P = picksOf(f), lw = lensOn() ? srcWords() : '', allM = !weighted() && (st.win[0] !== 0 || st.win[1] !== LASTM);
  /* under a filter, a place with fewer than 3 picks says so plainly: the count, not the rule (the Method page has it) */
  let few = null;
  if (lw && P.length < PICKS.MIN) {
    let n = 0; const fm = fMask(f), lm = lensMask(); for (let v = 0; v < N; v++) if ((!fm || fm[v]) && lm[v]) n++;
    few = E('p', { class: 'small', id: 'fx-picks-few', text: (!n ? 'No works' : P.length ? 'Only ' + P.length + (P.length === 1 ? ' pick' : ' picks') : 'No picks') + ' here from ' + lw + '.' });
  }
  return E('section', { class: 'sec picks', id: 'fx-picks' }, E('h3', null, isEmpty(f) ? 'Picks' : 'Picks here', lw || allM ? E('span', { class: 'mono sub', text: (lw ? ' from ' + lw : '') + (allM ? (lw ? ',' : '') + ' of any month' : '') }) : null),
    few, P.length ? E('ul', { class: 'items', id: 'fx-picks-list' }, P.map(pickRow)) : few ? null : E('p', { class: 'empty', text: 'No picks here.' }));
}
/* the three findings (picks.v1.json, by the share of research among a place's works), without "Mixed:" places; each
   with the top pick of its first place, the one that fits the finding best (the best-standing top pick of the three
   put a 4-citation paper first where the place that fits best leads with a 1,012-point story) */
const FINDINGS = !PK ? [] : PK.findings.map((F) => {
  const places = F.places.filter((p) => !mixedPlace(p.place)).map((p) => ({ ...p, kind: p.place[0], id: +p.place.slice(2), top: (PLACE_PICKS.get(p.place) || [])[0] || null }));
  const first = places.find((p) => p.top);
  const share = (x) => Math.round(100 * x), lo = Math.min(...places.map((p) => share(p.share))), hi = Math.max(...places.map((p) => share(p.share)));
  return { key: F.key, title: F.title, line: F.line, places, top: first ? first.top : null, range: (lo === hi ? lo : lo + '–' + hi) + '% by researchers' };
}).filter((F) => F.places.length);
/* rival c: the six clusters whose best signalled pick stands highest in its own group (ties: the bigger place) */
const SIX = !PK ? [] : [...PLACE_PICKS.entries()].filter(([k, P]) => k[0] === 'c' && P.length && !mixedPlace(k))
  .map(([k, P]) => ({ place: k, kind: 'c', id: +k.slice(2), name: PK.places[k].name, works: PK.places[k].works, share: PK.places[k].share, top: P.slice().sort((a, b) => standing(a.i) - standing(b.i))[0] }))
  .sort((a, b) => standing(a.top.i) - standing(b.top.i) || b.works - a.works || a.id - b.id).slice(0, 6);
/* a place link is a real link (#pl=<code>, as the address names a place; build.py's static start has the same) */
const placeLink = (p, extra) => E('a', { class: 'placelink', href: '#pl=' + p.kind + (p.kind === 'r' ? REG : CL)[p.id].code, dataset: { place: p.place }, title: 'Go to ' + p.name + ' (' + int(p.works) + ' works)', onclick: (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); openPlace(p.kind, p.id, 'entry'); } }, p.name, extra || null);
/* a top pick: its title (long ones clipped; the whole title and the full reason on hover) and its count */
const topLink = (q) => E('span', { class: 'entry-top' }, E('a', { class: 'item-title', href: urlOf(q.i), target: '_blank', rel: 'noopener', title: titleOf(q.i) + '\n' + q.reason, text: CA.clip(titleOf(q.i), 46) }), E('span', { class: 'entry-why', text: ' ' + shortWhy(q.i) }));
/* the echoes: picks.v1.json's fresh pairs whose two works are in the data, the first SHOW on screen and the rest behind
   one button. Each row: the recent work (title, where from, month), then the older one from the other group and how many
   months earlier; the words are the data's (build.py's static start prints the same). The pin frames both works on the
   map (a box around the two). */
const ECHO_NOW = 120, ECHO_THEN = 120;   // whole titles that wrap: an early ellipsis cut the useful part
const ECHOES = !(PK && PK.fresh) ? [] : PK.fresh.pairs.filter((p) => ID_INDEX.has(p.now.id) && ID_INDEX.has(p.then.id))
  .map((p) => ({ ...p, i: ID_INDEX.get(p.now.id), j: ID_INDEX.get(p.then.id) }));
const ECHO_SHOW = PK && PK.fresh ? PK.fresh.rule.SHOW : 0;
const monthLong = (m) => ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m.slice(5) - 1] + ' ' + m.slice(0, 4);
const ECHO_HEAD = !(PK && PK.fresh) ? null : { kick: 'Echoes, ' + monthLong(PK.fresh.from).slice(0, 3) + ' to ' + monthLong(PK.fresh.to),
  lede: 'An echo pairs a recent work with the older work nearest to it in text from the other group, researchers or AI builders. Near in text does not mean one led to the other.', foot: 'Pairs are found by code, not picked by hand. The data starts in ' + monthLong(PK.fresh.start) + '.' };
/* the box around a pair, padded, at least a few percent of the map wide */
function pairBox(p) {
  const x0 = Math.min(M.X[p.i], M.X[p.j]), x1 = Math.max(M.X[p.i], M.X[p.j]), y0 = Math.min(M.Y[p.i], M.Y[p.j]), y1 = Math.max(M.Y[p.i], M.Y[p.j]);
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, hw = Math.max(0.02, (x1 - x0) / 2 + 0.01), hh = Math.max(0.02, (y1 - y0) / 2 + 0.01);
  return [cx - hw, cy - hh, cx + hw, cy + hh].map((v) => Math.round(Math.min(1, Math.max(0, v)) * 1e4) / 1e4);
}
const PIN_SVG = '<svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="3.2" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M6 0v2.4M6 9.6V12M0 6h2.4M9.6 6H12" stroke="currentColor" stroke-width="1.4"/></svg>';
function echoRow(p, k) {
  const pin = E('a', { class: 'echo-map', href: '#pl=b' + pairBox(p).map((v) => Math.round(v * 1e4)).join(','), title: 'Show the two on the map', 'aria-label': 'Show the two on the map', onclick: (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); setWhere({ k: 'b', B: pairBox(p), how: 'entry' }, { fly: true }); } });
  pin.innerHTML = PIN_SVG;
  return E('li', { class: 'echo', hidden: k >= ECHO_SHOW, dataset: { dir: p.dir, now: p.now.id, then: p.then.id }, title: 'How near the two are in text (cosine similarity, 1 is the same text): ' + p.cos.toFixed(3) + ' by text, ' + p.tcos.toFixed(3) + ' by title' },
    E('span', { class: 'echo-now' }, E('a', { class: 'item-title', href: p.now.url, target: '_blank', rel: 'noopener', title: p.now.title, text: CA.clip(p.now.title, ECHO_NOW) }), E('span', { class: 'entry-why', text: ' ' + p.now.what + ', ' + p.now.month })),
    E('span', { class: 'echo-then' }, E('span', { class: 'echo-lead', text: p.then.lead + ' ' }), E('a', { class: 'item-title', href: p.then.url, target: '_blank', rel: 'noopener', title: p.then.title, text: CA.clip(p.then.title, ECHO_THEN) }), E('span', { class: 'entry-why', text: ' ' + p.then.what + ' ' }), pin));
}
function echoParts(head) {
  const list = E('ol', { class: 'entry-echoes' }, ECHOES.map(echoRow)), more = ECHOES.length - ECHO_SHOW;
  /* the pairs do not follow a time range (each spans months by design): with one set, one line says so */
  const out = !weighted() && timeOn() ? E('p', { class: 'small', id: 'entry-time', text: 'The time range is ' + timeLabel() + '. An echo pairs a recent work with an older one, so one of the two can lie outside it.' }) : null;
  head.append(...[E('p', { class: 'entry-line', text: int(MT.works) + ' works by HCI researchers and AI builders, on one map.' }), E('p', { class: 'eyebrow', text: ECHO_HEAD.kick }), E('p', { class: 'small entry-lede', text: ECHO_HEAD.lede }), out, list,
    E('p', { class: 'sub entry-foot' }, more > 0 ? E('button', { class: 'echo-more', type: 'button', text: 'Show ' + more + ' more', onclick: (e) => { for (const li of list.children) li.hidden = false; e.currentTarget.remove(); } }) : null, ECHO_HEAD.foot)].filter(Boolean));
}
/* the start, first on the About tab: what this is in one line, how to use it, then the places rising in the last
   months (picks.v1.json rising: build_picks.mjs's rule counts each place's share of new works source by source, so a
   conference month lifts no place). Each: its name, a link that opens it; how its share of new works moved, with a
   month line of that share; and its strongest new work, ranked within its own source, with why it stands there.
   build.py's static start prints the same words, so the first paint has the links before the data is in. */
const START_HOW = 'Each dot is one work and links to its source. Works with similar text sit close together.';
const START_CLIP = 64;
const RISING = !(PK && PK.rising) ? [] : PK.rising.places.filter((p) => p.top && ID_INDEX.has(p.top.id) && !mixedPlace(p.place))
  .map((p) => ({ ...p, kind: 'c', id: +p.place.slice(2), i: ID_INDEX.get(p.top.id) }));
const RISE_HEAD = !(PK && PK.rising) ? '' : 'Rising in the last ' + PK.rising.rule.RECENT + ' months, against the ' + (PK.rising.rule.BEFORE === 12 ? 'year' : PK.rising.rule.BEFORE + ' months') + ' before';
/* a month line: the place's rise over 3 months at a time (the RECENT months up to each month), counted as the line
   beside it counts it, so it ends at the number in the words and a conference month makes no hump. The hairline across
   is the year before (a rise of 1); the windows that end in the last months are in ink, with a dot at the end. One
   scale for the places shown (mx: the highest value of them all), so their lines compare. Numbers only: build.py draws
   the same markup (static_entry's spark) */
function sparkSvg(rise, recent, mx) {
  const W = 56, Hh = 16, n = rise.length;
  const y = (v) => (Hh - 1.5 - (Hh - 4) * v / mx).toFixed(1);
  const pt = (k) => (1 + k * (W - 2) / (n - 1)).toFixed(1) + ' ' + y(rise[k]);
  const path = (a, b) => { let d = ''; for (let k = a; k <= b; k++) d += (k === a ? 'M' : ' L') + pt(k); return d; };
  const [lx, ly] = pt(n - 1).split(' ');
  return '<svg viewBox="0 0 ' + W + ' ' + Hh + '" width="' + W + '" height="' + Hh + '" aria-hidden="true">'
    + '<path class="sp-base" d="M1 ' + y(1) + ' L' + (W - 1) + ' ' + y(1) + '"/>'
    + '<path class="sp-was" d="' + path(0, n - recent) + '"/><path class="sp-now" d="' + path(n - recent - 1, n - 1) + '"/>'
    + '<circle class="sp-end" cx="' + lx + '" cy="' + ly + '" r="1.6"/></svg>';
}
const SPARK_MX = Math.max(1, ...RISING.flatMap((p) => p.months.rise));
const monthShort = (m) => ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m.slice(5) - 1] + ' ' + m.slice(0, 4);
function riseRow(p) {
  const R = PK.rising, sp = E('span', { class: 'spark', role: 'img', 'aria-label': 'Its rise, ' + R.rule.RECENT + ' months at a time, ' + monthShort(p.months.from) + ' to ' + monthShort(p.months.to) + '. The line across is the year before.' });
  sp.innerHTML = sparkSvg(p.months.rise, R.rule.RECENT, SPARK_MX);
  // the place is the parent; its line and its work sit under it, indented on a hairline, one level down
  return E('li', { class: 'door rise', dataset: { place: p.place } },
    placeLink(p),
    E('div', { class: 'rise-body' },
    E('p', { class: 'rise-line', title: 'Counted source by source: its share of each source’s new works, against that source’s works in the ' + R.rule.BEFORE + ' months before, weighted by the new works. It rose in each of the last ' + R.rule.RECENT + ' months.' }, sp, E('span', { text: p.line })),
    E('a', { class: 'item-title', href: urlOf(p.i), target: '_blank', rel: 'noopener', title: titleOf(p.i), text: CA.clip(titleOf(p.i), START_CLIP) }),
    E('p', { class: 'door-why', text: shortWhy(p.i) })));
}
function startParts() {
  return E('section', { class: 'sec start', id: 'entry', dataset: { entry: 'start' } },
    E('p', { class: 'entry-line', text: int(MT.works) + ' works by HCI researchers and AI builders, on one map.' }),
    E('p', { class: 'small start-how', text: START_HOW }),
    RISING.length ? E('h3', { class: 'rise-head', text: RISE_HEAD }) : null,
    RISING.length ? E('ul', { class: 'start-doors' }, RISING.map(riseRow)) : null);
}
function entryParts() {
  const head = E('section', { class: 'sec entry', id: 'entry', dataset: { entry: st.entry } });
  if (st.entry === 'e' && ECHOES.length) { echoParts(head); return [head]; }
  if (st.entry === 'c') {
    head.append(E('p', { class: 'eyebrow', text: 'Six places to start' }),
      E('p', { class: 'small', text: 'The places whose best work stands highest in its own group.' }),
      E('ul', { class: 'entry-six' }, SIX.map((p) => E('li', null, placeLink(p), topLink(p.top)))));
  } else {
    head.append(...FINDINGS.map((F) => E('div', { class: 'finding', dataset: { finding: F.key } },
      E('h3', null, F.title, E('span', { class: 'mono sub', title: 'Works by researchers among each place’s works: ' + F.places.map((p) => p.name + ' ' + fmt.pc(p.share)).join(', '), text: F.range })),
      E('p', { class: 'entry-places' }, ...F.places.flatMap((p, k) => (k ? [E('span', { class: 'sep', 'aria-hidden': 'true', text: ' · ' }), placeLink(p)] : [placeLink(p)]))),
      F.top ? topLink(F.top) : null)));
  }
  head.append(E('p', { class: 'sub', text: st.entry === 'c' ? 'Picks and their standing by code.' : 'Shares and picks by code.' }));
  return [head];
}
