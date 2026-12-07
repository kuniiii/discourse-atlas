/* sources.js: the Sources filter: any set of sources, not only Research against Builders. Any set of the data's sources (model.js: sourceUnits reads them from the data): CHI and UIST, Hacker
   News, the AI Engineer talks, two podcasts. The list is the panel's Filters tab at every width (on a phone, the
   sheet's); while a filter is on, its chip in the row of chips over the map takes it off. The list: three presets (All,
   Research and Builders), then each kind with its sources, every one with its works in the time range and a
   checkbox. Nothing checked is every source. The filter fades the dots outside it, and every count, the panel, the
   picks, find and the address (#src=chi,uist) follow it.
   Exports: SRC_KINDS, SRC_PRESETS, srcIdx, setSources, toggleUnits, srcWords, srcChip, srcFromAddr, srcToAddr, srcListEl,
   paintSrcList, srcN. */
const SRC_STREAM = (() => { const s = new Int8Array(SRC.units.length).fill(-1); for (let i = 0; i < N; i++) if (s[SRC.UI[i]] < 0) s[SRC.UI[i]] = M.STR[i]; return s; })();
/* the kinds in their order (papers first), each with its dishes; a kind of one source shows as one row */
const SRC_KINDS = KIND_ORDER.map((k) => ({ kind: k, name: KIND_NAME[k], dishes: SRC.dishes.filter((d) => d.kind === k) }))
  .filter((K) => K.dishes.length).map((K) => ({ ...K, units: K.dishes.flatMap((d) => d.units) }));
const SRC_ORDER = SRC_KINDS.flatMap((K) => K.units);   // units in the list's order
const unitsWhere = (f) => SRC.units.map((u, k) => k).filter((k) => f(SRC.units[k], k));
/* named sets: every source, Research and Builders (the buttons over the list: top), then sets the list holds as rows
   (venue papers, arXiv, talks, ...), named here so a filter says them in words; a set no data fills is left out */
const SRC_PRESETS = [
  { key: 'all', name: 'All', words: '', units: [], top: true },
  { key: 'research', name: 'Researchers', words: 'researchers', units: unitsWhere((u) => u.kind === 1), title: 'HCI researchers: venue papers and arXiv cs.HC preprints', top: true },
  { key: 'builders', name: 'AI builders', words: 'AI builders', units: unitsWhere((u) => u.kind !== 1), title: 'AI builders: talks, Hacker News stories, YC companies, podcast episodes', top: true },
  { key: 'venues', name: 'Venues', words: 'venue papers', units: unitsWhere((u, k) => SRC_STREAM[k] === 1), title: 'Venue papers, without arXiv preprints' },
  { key: 'arxiv', name: 'arXiv', words: 'arXiv', units: unitsWhere((u, k) => SRC_STREAM[k] === 2) },
  { key: 'talks', name: 'Talks', words: 'talks', units: unitsWhere((u) => u.kind === 0) },
  { key: 'hn', name: 'Hacker News', words: 'Hacker News', units: unitsWhere((u) => u.kind === 2) },
  { key: 'podcasts', name: 'Podcasts', words: 'podcasts', units: unitsWhere((u) => u.kind === 4) },
].filter((p) => p.key === 'all' || p.units.length);
/* a set of units, in the data's order; every source is the same as none (no filter) */
const normUnits = (idx) => { const a = [...new Set(idx.filter((k) => k >= 0 && k < SRC.units.length))].sort((x, y) => x - y); return a.length === SRC.units.length ? [] : a; };
const srcIdx = () => st.lens.src.map((k) => SRC.byKey.get(k));
const sameSet = (a, b) => a.length === b.length && a.every((x, k) => x === b[k]);
/* names: a source alone in its kind goes by the kind (Hacker News, YC); talks drop the word under the Talks head */
const kindOf = (k) => SRC_KINDS.find((K) => K.kind === SRC.units[k].kind);
const unitName = (k) => (kindOf(k).units.length === 1 ? kindOf(k).name : SRC.units[k].label);
const rowName = (k) => unitName(k).replace(/\s+talks$/i, '');
const andList = (a) => (a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]);
/* the filter in a few words: a preset's words, else whole kinds, whole split dishes and sources, at most three named */
function srcWords(idx) {
  idx = normUnits(idx || srcIdx());
  if (!idx.length) return '';
  const p = SRC_PRESETS.find((q) => q.key !== 'all' && sameSet(normUnits(q.units), idx));
  if (p) return p.words;
  const left = new Set(idx), parts = [], has = (k) => left.has(k);
  for (const K of SRC_KINDS) if (K.units.length > 1 && K.units.every(has)) { parts.push(K.name); K.units.forEach((k) => left.delete(k)); }
  for (const d of SRC.dishes) if (d.split && d.units.length > 1 && d.units.every(has) && kindOf(d.units[0]).dishes.length > 1) { parts.push(d.label); d.units.forEach((k) => left.delete(k)); }
  for (const k of SRC_ORDER) if (left.has(k)) parts.push(unitName(k));
  return parts.length <= 3 ? andList(parts) : parts.slice(0, 2).join(', ') + ' and ' + (parts.length - 2) + ' more';
}
/* the filter as a phone's chip says it, as short as it can be said: Researchers or AI builders alone, one preset or one
   source with "only" (Hacker News only), any other set by its count (3 sources) */
function srcChip() {
  const idx = normUnits(srcIdx()), p = SRC_PRESETS.find((q) => q.key !== 'all' && sameSet(normUnits(q.units), idx));
  if (p) return p.key === 'research' || p.key === 'builders' ? p.name : p.name + ' only';
  return idx.length === 1 ? unitName(idx[0]) + ' only' : idx.length + ' sources';
}
/* ---------- the address: #src=chi,uist; a data group's key stands for its sources when all of them are in ---------- */
const SRC_GROUPS = GR.map((g) => ({ key: g.key, units: CA.unitsOfGroup(M, g.key) })).filter((g) => g.units.length > 1 && !SRC.byKey.has(g.key))
  .sort((a, b) => b.units.length - a.units.length);
function srcToAddr(idx) {
  const left = new Set(normUnits(idx)), out = [];
  for (const g of SRC_GROUPS) if (g.units.every((k) => left.has(k))) { out.push(g.key); g.units.forEach((k) => left.delete(k)); }
  for (const k of SRC_ORDER) if (left.has(k)) out.push(SRC.units[k].key);
  return out.join(',');
}
/* a source's key, a group's key (research, aie, podcasts, ...; an older address's one-source lens), or an older
   address's side (sd=r, sd=b), which narrows whatever src holds */
function srcFromAddr(src, sd) {
  const want = [];
  for (const t of String(src || '').split(',').map((x) => x.trim()).filter(Boolean)) {
    if (SRC.byKey.has(t)) want.push(SRC.byKey.get(t));
    else if (M.gBit.has(t)) want.push(...CA.unitsOfGroup(M, t));
  }
  let idx = normUnits(want);
  if (sd === 'r' || sd === 'b') {
    const p = SRC_PRESETS.find((q) => q.key === (sd === 'r' ? 'research' : 'builders'));   // not there when the data has no source of that group: then sd narrows nothing
    if (p) { const side = p.units; idx = idx.length ? idx.filter((k) => side.includes(k)) : side.slice(); if (!idx.length) idx = side.slice(); }
  }
  return normUnits(idx);
}
/* ---------- counts in the window (decay: weighted), per source and per group of sources ---------- */
const srcCountsNow = () => remember('srcc|' + wkey(), () => CA.srcCounts(M, st.win, MW()));
function srcN(idx) {
  if (idx.length === 1) return srcCountsNow()[idx[0]];
  return remember('srcn|' + wkey() + '|' + idx.join(','), () => {
    const m = CA.srcWorks(M, idx), mw = MW(); let n = 0;
    for (let v = 0; v < N; v++) if (m[v]) n += mw ? mw[M.MP[v]] : CA.dotInW(M, v, st.win) ? 1 : 0;
    return n;
  });
}
/* ---------- the change ---------- */
function setSources(idx, how) {
  idx = normUnits(idx);
  const keys = idx.map((k) => SRC.units[k].key);
  if (keys.join(',') !== st.lens.src.join(',')) {
    st.lens.src = keys;
    trace('state', 'sources = ' + (keys.join(',') || 'all'), how || 'the sources list');
    /* the Filters tab's own list is painted in place below (a box that was clicked keeps the keyboard's focus); every
       other tab is drawn again with the new counts */
    paintWindow(); paintLegend(); paintTabs(); if (st.tab !== 'sources') renderPanel(true); countsChanged(); scheduleHash();
    $('live').textContent = 'Sources: ' + (srcWords(idx) || 'all') + '. ' + fmtW(fStats().n) + ' works in the focus.';
  }
  paintSrcList();
}
/* a source, a split dish or a kind: all of it in takes it out, else puts all of it in */
function toggleUnits(idx, how) {
  const cur = new Set(srcIdx()), allIn = idx.every((k) => cur.has(k));
  for (const k of idx) { if (allIn) cur.delete(k); else cur.add(k); }
  setSources([...cur], how);
}
/* ---------- the list, as the panel's Filters tab shows it ---------- */
function srcListEl(where) {
  const box = (units, cls, name, dot) => E('label', { class: 'srcl-row ' + cls, dataset: { units: units.join(',') } },
    E('input', { type: 'checkbox', onchange: () => toggleUnits(units, where) }),
    E('span', { class: 'lab' }, dot != null ? E('i', { class: 'srcl-dot', style: { background: COL.side[dot] }, title: SIDE_NAME[dot] }) : null, name), E('span', { class: 'n' }));
  /* three depths: the kind (level 1, its group's colour dot); its sources (level 2); the events of a source that is
     split by event, such as AI Engineer's (level 3). A kind of one source (Hacker News, YC) is its one row. A kind
     whose sources come in more than one stream (papers: the venues and arXiv) has a named set of a stream as a source
     of its own (Venues), with its venues under it */
  const streamSets = (K) => { const by = new Map(); for (const k of K.units) { const s = SRC_STREAM[k]; if (!by.has(s)) by.set(s, []); by.get(s).push(k); }
    return by.size < 2 || K.dishes.some((d) => d.split) ? null : [...by.values()].map((us) => ({ us, p: us.length > 1 ? SRC_PRESETS.find((q) => !q.top && sameSet(normUnits(q.units), normUnits(us))) : null })); };
  const block = (K) => {
    const rows = [box(K.units, 'srcl-h srcl-l1', K.name, K.kind === 1 ? 0 : 1)], ss = K.units.length > 1 ? streamSets(K) : null;
    if (ss) for (const { us, p } of ss) {
      if (p) { rows.push(box(us, 'srcl-d srcl-l2', p.name)); for (const k of us) rows.push(box([k], 'srcl-u srcl-l3', rowName(k))); }
      else for (const k of us) rows.push(box([k], 'srcl-u srcl-l2', rowName(k)));
    }
    else if (K.units.length > 1) for (const d of K.dishes) {
      if (d.split && K.dishes.length > 1) { rows.push(box(d.units, 'srcl-d srcl-l2', d.label.replace(/\s+talks$/i, ''))); for (const k of d.units) rows.push(box([k], 'srcl-u srcl-l3', rowName(k))); }
      else for (const k of d.units) rows.push(box([k], 'srcl-u srcl-l2', rowName(k)));
    }
    return E('div', { class: 'srcl-kind', dataset: { kind: String(K.kind) } }, rows);
  };
  const cols = [SRC_KINDS.filter((K) => K.kind === 1), SRC_KINDS.filter((K) => K.kind !== 1)].filter((c) => c.length);
  const el = E('div', { class: 'srcl', dataset: { where } },
    E('div', { class: 'srcl-pre', role: 'group', 'aria-label': 'Presets' }, SRC_PRESETS.filter((p) => p.top).map((p) => E('button', { type: 'button', class: 'srcp', dataset: { preset: p.key }, title: p.title || null, text: p.name, onclick: (e) => { e.stopPropagation(); setSources(p.units, 'preset ' + p.key); } }))),
    E('div', { class: 'srcl-cols' }, cols.map((c) => E('div', { class: 'srcl-col' }, c.map(block)))),
    E('p', { class: 'srcl-note' }));
  paintSrcList(el);
  return el;
}
/* the checkboxes, the presets and the counts, in place (the list keeps its focus and its scroll) */
function paintSrcList(only) {
  const cur = new Set(srcIdx()), idx = normUnits([...cur]);
  for (const el of only ? [only] : document.querySelectorAll('.srcl')) {
    for (const r of el.querySelectorAll('.srcl-row')) {
      const units = r.dataset.units.split(',').map(Number), on = units.filter((k) => cur.has(k)).length, cb = r.querySelector('input'), n = srcN(units);
      cb.checked = on === units.length; cb.indeterminate = on > 0 && on < units.length;
      r.querySelector('.n').textContent = fmtW(n); r.dataset.zero = n ? '0' : '1';
    }
    for (const b of el.querySelectorAll('.srcp')) b.setAttribute('aria-pressed', String(sameSet(normUnits(SRC_PRESETS.find((p) => p.key === b.dataset.preset).units), idx)));
    el.querySelector('.srcl-note').textContent = (weighted() ? 'Works, newer weigh more.' : 'Works in ' + winShort(st.win) + '.') + ' None checked: every source. A paper and its preprint count under both.';
  }
  /* the Filters tab: a plain dot while a sources filter is on (a number there reads as a count of filters) */
  const tb = $('tab-sources'); if (tb) { tb.dataset.on = idx.length ? '1' : '0'; tb.setAttribute('aria-label', idx.length ? 'Filters, a sources filter is on' : 'Filters'); }
}
