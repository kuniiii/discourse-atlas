/* entry.js: where a visit starts, and the picks of every focus (INTENT-AND-PLAN 3.2, J1: "to get to a link that feels
   curated"). The picks come from picks.js (scripts/launch/build_picks.mjs wrote them for every region and cluster into
   picks.v1.json; any other set, a box, a spot, a phrase, a work's neighbourhood, gets them live by the same rule).
   They are computed once per focus over all months (a sources filter picks again among its works), and then stay still.
   The empty focus opens on one of three entries, picked by the address (#entry=a|b|c) for Peter's comparison:
     a  three findings by code, each one line with three place links and the top pick of the three (the default)
     b  the whole map as before: its count, its sides, its highest-signal works, the compass's examples
     c  six place links by signal, no findings: the six places whose best work stands highest in its own group
   Exports: ENTRY_OK, picksOf, picksSection, entryParts, shortWhy, FINDINGS, SIX. */
const ENTRY_OK = ['a', 'b', 'c'];
st.entry = 'a';
/* a model's grab-bag clusters ("Mixed: ...") are never a door from the entry */
const mixedPlace = (k) => /^Mixed\b/i.test((PK && PK.places[k] && PK.places[k].name) || '');
const PLACE_PICKS = new Map();
if (PK) for (const [k, p] of Object.entries(PK.places)) PLACE_PICKS.set(k, p.picks.map((q) => ({ ...q, i: ID_INDEX.has(q.id) ? ID_INDEX.get(q.id) : -1 })).filter((q) => q.i >= 0));
/* the picks of a focus: a region or a cluster as built; any other set live, by the same rule. Under a sources filter
   every focus (the whole map too) picks live from its works in the filter, by the same rule; the cap per source rises
   when the filter keeps one or two kinds of source (HN only: up to 5 stories, not 2) */
const pickCap = () => { const s = new Set(srcIdx().map((k) => SRC_STREAM[k])); return s.size >= 3 ? PICKS.PER_SOURCE : Math.ceil(5 / s.size); };
function picksOf(f) {
  if (!PK || (isEmpty(f) && !lensOn())) return [];
  return remember('picks|' + focusKey(f) + '|' + lensKey(), () => {
    const wh = f.where, lm = lensMask();
    if (!lm && wh && !f.what && (wh.k === 'r' || wh.k === 'c')) return PLACE_PICKS.get(wh.k + ':' + wh.id) || [];
    const fm = fMask(f), ids = [];
    for (let i = 0; i < N; i++) if ((!fm || fm[i]) && (!lm || lm[i])) ids.push(i);
    return PICKS.picksFor(M, ids, 5, lm ? { ...PICK_OPTS, perSource: pickCap() } : PICK_OPTS);
  });
}
/* the works the map labels for a focus (scene.js's callouts): its picks that the lens and the window keep, so the map
   and the panel name the same works and never label a faded dot; with none left, the panel's first works */
const filtered = () => !!lensMask() || (!weighted() && (st.win[0] !== 0 || st.win[1] !== LASTM));
const calloutWorks = (f) => {
  const lm = lensMask(), P = picksOf(f).filter((p) => (!lm || lm[p.i]) && (weighted() || CA.dotInW(M, p.i, st.win)));
  return P.length ? P.map((p) => p.i) : panelWorks(f).slice(0, TITLE_N);
};
/* the sources a place's picks can come from: its works at the core by the picks rule (central third of their cluster,
   half of their text neighbours there), as a check reads them */
function coreSources(kind, id) {
  const fm = whereMask({ k: kind, id }), s = new Set();
  if (!PICK_OPTS) return { sources: 0, works: 0 };
  const C = PICK_OPTS.centre();
  let n = 0;
  for (let v = 0; v < N; v++) if (fm[v] && !M.TW[v] && C.get(v) < PICKS.CENTRE && PICK_OPTS.near(v) >= PICKS.NEAR && (PICK_OPTS.topic(v, M) > 0 || PICK_OPTS.near(v) >= PICKS.NEAR_STRONG) && PICKS.normTitle(IT.t[v])) { s.add(M.L[v]); n++; }
  return { sources: s.size, works: n };
}
/* a pick's reason in a few words, for the entry: "1,012 points on Hacker News", "14 citations, PACM HCI 2025" */
function shortWhy(i) {
  const P = PICKS.prepare(M), s = P.SRCI[i], g = P.GRP[i] >= 0 ? P.gNames[P.GRP[i]] : '', x = M.SG[i];
  if (x == null || !(x > 0)) return s === 4 ? 'a YC company at its core' : s === 2 ? 'an arXiv preprint at its core' : 'at its core';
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
  /* under a filter, a place with fewer than 3 picks says so plainly */
  let few = null;
  if (lw && P.length < PICKS.MIN) {
    let n = 0; const fm = fMask(f), lm = lensMask(); for (let v = 0; v < N; v++) if ((!fm || fm[v]) && lm[v]) n++;
    few = E('p', { class: 'small', id: 'fx-picks-few', text: !n ? 'No works here from ' + lw + '.' : (P.length ? 'Only ' + P.length + (P.length === 1 ? ' pick' : ' picks') : 'No picks') + ' here from ' + lw + ': ' + int(n) + (n === 1 ? ' work, ' : ' works, ') + (P.length ? 'and no more pass the picks rule.' : 'none passes the picks rule.') });
  }
  return E('section', { class: 'sec picks', id: 'fx-picks' }, E('h3', null, isEmpty(f) ? 'Picks' : 'Picks here', lw || allM ? E('span', { class: 'mono sub', text: (lw ? ' from ' + lw : '') + (allM ? ' over all months' : '') }) : null),
    few, P.length ? E('ul', { class: 'items', id: 'fx-picks-list' }, P.map(pickRow)) : few ? null : E('p', { class: 'empty', text: 'No work here has a count to rank by, and none sits at its core.' }));
}
/* the three findings (picks.v1.json, by the share of research among a place's works), without "Mixed:" places; each
   with the top pick of its first place, the one that fits the finding best (ruling, 5 Dec: the best-standing top pick
   of the three put a 4-citation paper first where the place that fits best leads with a 1,012-point story) */
const FINDINGS = !PK ? [] : PK.findings.map((F) => {
  const places = F.places.filter((p) => !mixedPlace(p.place)).map((p) => ({ ...p, kind: p.place[0], id: +p.place.slice(2), top: (PLACE_PICKS.get(p.place) || [])[0] || null }));
  const first = places.find((p) => p.top);
  const share = (x) => Math.round(100 * x), lo = Math.min(...places.map((p) => share(p.share))), hi = Math.max(...places.map((p) => share(p.share)));
  return { key: F.key, title: F.title, line: F.line, places, top: first ? first.top : null, range: (lo === hi ? lo : lo + '–' + hi) + '% research' };
}).filter((F) => F.places.length);
/* rival c: the six clusters whose best signalled pick stands highest in its own group (ties: the bigger place) */
const SIX = !PK ? [] : [...PLACE_PICKS.entries()].filter(([k, P]) => k[0] === 'c' && P.length && !mixedPlace(k))
  .map(([k, P]) => ({ place: k, kind: 'c', id: +k.slice(2), name: PK.places[k].name, works: PK.places[k].works, share: PK.places[k].share, top: P.slice().sort((a, b) => standing(a.i) - standing(b.i))[0] }))
  .sort((a, b) => standing(a.top.i) - standing(b.top.i) || b.works - a.works || a.id - b.id).slice(0, 6);
/* a place link is a real link (#pl=<code>, as the address names a place; build.py's static start has the same) */
const placeLink = (p, extra) => E('a', { class: 'placelink', href: '#pl=' + p.kind + (p.kind === 'r' ? REG : CL)[p.id].code, dataset: { place: p.place }, title: 'Go to ' + p.name + ' (' + int(p.works) + ' works)', onclick: (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); openPlace(p.kind, p.id, 'entry'); } }, p.name, extra || null);
/* a top pick: its title (long ones clipped; the whole title and the full reason on hover) and its count */
const topLink = (q) => E('span', { class: 'entry-top' }, E('a', { class: 'item-title', href: urlOf(q.i), target: '_blank', rel: 'noopener', title: titleOf(q.i) + '\n' + q.reason, text: CA.clip(titleOf(q.i), 46) }), E('span', { class: 'entry-why', text: ' ' + shortWhy(q.i) }));
function entryParts() {
  const head = E('section', { class: 'sec entry', id: 'entry', dataset: { entry: st.entry } });
  if (st.entry === 'c') {
    head.append(E('p', { class: 'eyebrow', text: 'SIX PLACES TO START' }),
      E('p', { class: 'small', text: 'The places whose best work stands highest in its own group.' }),
      E('ul', { class: 'entry-six' }, SIX.map((p) => E('li', null, placeLink(p), topLink(p.top)))));
  } else {
    head.append(...FINDINGS.map((F) => E('div', { class: 'finding', dataset: { finding: F.key } },
      E('h3', null, F.title, E('span', { class: 'mono sub', title: 'Research papers among each place’s works: ' + F.places.map((p) => p.name + ' ' + fmt.pc(p.share)).join(', '), text: F.range })),
      E('p', { class: 'entry-places' }, ...F.places.flatMap((p, k) => (k ? [E('span', { class: 'sep', 'aria-hidden': 'true', text: ' · ' }), placeLink(p)] : [placeLink(p)]))),
      F.top ? topLink(F.top) : null)));
  }
  head.append(E('p', { class: 'sub', text: st.entry === 'c' ? 'Picks and their standing by code.' : 'Shares and picks by code.' }));
  return [head];
}
