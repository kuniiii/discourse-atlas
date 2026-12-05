/* find.js: the bar. The focus as at most two chips (a where and a what) that read as one sentence, the find field
   (⌘K: places, phrases, currents, sources, works, the compass) and the lenses (time, side, source) as chips.
   Exports: findEl, paintBar, paintNav, paintLenses, setLens, openPop, closePop, openList, choose, shownRows. */
const findEl = $('find'), optsEl = $('opts'), popEl = $('f-pop');
const fchip = (k, label, x, kind) => E('span', { class: 'fchip', dataset: { kind }, title: k + ' ' + label },
  E('span', { class: 'fk', text: k }), E('span', { class: 'fl', text: label }),
  E('button', { type: 'button', 'aria-label': 'Remove ' + label, title: 'Remove this ' + kind, text: '×', onclick: (e) => { e.stopPropagation(); x(); } }));
function paintBar() {
  const f = st.focus, kids = [];
  if (f.where) kids.push(fchip(f.where.k === 'n' ? 'NEAR' : f.where.k === 's' ? 'SPOT' : 'IN', f.where.k === 'n' ? CA.clip(titleOf(f.where.i), 34) : whereName(f.where), () => setWhere(null), 'where'));
  if (f.what) kids.push(fchip(f.what.k === 'x' ? (f.what.cmp ? 'ASKED' : 'SET') : 'SAYS', whatName(f.what), () => setWhat(null), 'what'));
  $('f-chips').replaceChildren(...kids);
  findEl.placeholder = isEmpty(f) ? 'Find a place, phrase or work' : 'Find';
  $('find-tag').hidden = true;   // board 43: the model tag moves to the panel and the legend
  paintNav();
}
function paintNav() {
  $('f-back').disabled = hist.at <= 0; $('f-fwd').disabled = hist.at >= hist.top;
  const b = $('fx-back'), f = $('fx-fwd'); if (b) b.disabled = hist.at <= 0; if (f) f.disabled = hist.at >= hist.top;
}
$('f-back').addEventListener('click', () => goHist(-1));
$('f-fwd').addEventListener('click', () => goHist(1));
const PRESETS = [['All', [0, LASTM]], ['2025', [0, 11]], ['2026', [12, LASTM]], ['Last 6 mo', [LASTM - 5, LASTM]], ['Last 3 mo', [LASTM - 2, LASTM]]];
function paintLenses() {
  const L = $('f-lenses');
  const lc = (key, label, on, clear, title) => E('span', { class: 'lchip', dataset: { lens: key, on: on ? '1' : '0' } },
    E('button', { type: 'button', class: 'lv', 'aria-haspopup': 'menu', title, text: label, onclick: (e) => { e.stopPropagation(); openPop(key); } }),
    on ? E('button', { type: 'button', class: 'lx', 'aria-label': 'Remove the ' + key + ' lens', text: '×', onclick: (e) => { e.stopPropagation(); clear(); } }) : null);
  /* board 43: time lives in the strip (its chip shows only while a window is set, to take it off); side and source
     are one Filter chip */
  const side = st.lens.side === 'r' ? 'Research only' : st.lens.side === 'b' ? 'Industry only' : '', src = st.lens.src ? CA.clip(gByKey.get(st.lens.src).label, 24) + ' only' : '';
  L.replaceChildren(
    timeOn() ? lc('time', timeLabel(), true, () => { stopPlay(); if (TM.tm !== 'win') setTimeMode('win'); setWindow([0, LASTM]); }, 'The time lens (the strip at the bottom says the same): it fades works outside it and every count follows it') : '',
    lc('filter', src || side || 'Filter', !!(side || src), () => { setLens('side', 'all'); setLens('src', ''); }, 'Filter the map: one side (research, or industry and builders) or one source'));
}
function setLens(k, v) {
  if (k === 'side') st.lens.side = ['all', 'r', 'b'].includes(v) ? v : 'all';
  else st.lens.src = v && gByKey.has(v) && !SIDE_GROUP[v] ? v : '';
  trace('state', 'lens ' + k + ' = ' + (k === 'side' ? st.lens.side : st.lens.src || 'all'), 'lens chip or find');
  closePop(); paintWindow(); paintLegend(); paintTabs(); renderPanel(true); countsChanged(); scheduleHash();
  $('live').textContent = 'Lens: ' + (st.lens.side === 'all' ? 'both sides' : st.lens.side === 'r' ? 'research only' : 'industry only') + (st.lens.src ? ', ' + gByKey.get(st.lens.src).label : '') + '. ' + fmtW(fStats().n) + ' works in the focus.';
}
let popKey = '';
function openPop(key) {
  if (popKey === key && !popEl.hidden) { closePop(); return; }
  popKey = key; closeList();
  const item = (text, on, fn) => E('button', { type: 'button', role: 'menuitemradio', 'aria-pressed': String(!!on), text, onclick: (e) => { e.stopPropagation(); fn(); closePop(); } });
  let kids = [];
  if (key === 'time') kids = [E('div', { class: 'ph', text: 'WINDOW (THE STRIP SAYS THE SAME)' }),
    ...PRESETS.map(([name, w]) => item(name === 'All' ? 'All time' : name, TM.tm === 'win' && st.win[0] === w[0] && st.win[1] === w[1], () => { stopPlay(); if (TM.tm !== 'win') setTimeMode('win'); setWindow(w); })),
    E('div', { class: 'ph', text: 'OR' }), item('Recency: every month, newer weighs more', TM.tm === 'decay', () => setTM('tm', 'decay')), item('Quarters', TM.tm === 'q', () => setTM('tm', 'q'))];
  else kids = [E('div', { class: 'ph', text: 'SIDE' }), ...[['all', 'Both sides'], ['r', 'Research only (papers, arXiv)'], ['b', 'Industry and builders only']].map(([v, t]) => item(t, st.lens.side === v, () => setLens('side', v))),
    E('div', { class: 'ph', text: 'SOURCE' }), item('All sources', !st.lens.src, () => setLens('src', '')), ...GR.filter((g) => !SIDE_GROUP[g.key]).map((g) => item(g.label, st.lens.src === g.key, () => setLens('src', g.key)))];
  popEl.replaceChildren(...kids); popEl.hidden = false;
}
function closePop() { if (popEl.hidden) return false; popEl.hidden = true; popKey = ''; return true; }
document.addEventListener('pointerdown', (e) => { if (!popEl.hidden && !popEl.contains(e.target) && !(e.target.closest && e.target.closest('.lchip'))) closePop(); });
$('fbar').addEventListener('click', (e) => { if (e.target === $('fbar') || e.target === $('f-chips')) findEl.focus(); });

/* ---------- the find field ---------- */
const ENTRIES = (() => {
  const out = [];
  REG.forEach((r) => out.push({ lit: 'r:' + r.id, kind: 'Region', n: r.works ?? r.n, label: () => r.name, s: ('region ' + r.code + ' ' + r.label.join(' ') + ' ' + r.name).toLowerCase() }));
  CL.forEach((c) => out.push({ lit: 'c:' + c.id, kind: 'Place', n: c.works ?? c.n, label: () => c.name, s: ('cluster ' + c.code + ' ' + c.label.join(' ') + ' ' + c.name).toLowerCase() }));
  CUR.forEach((k) => out.push({ lit: 'k:' + k.id, kind: 'Theme', n: k.n, label: () => k.name + ' (a theme across places)', s: ('current ' + k.label.join(' ') + ' ' + k.name).toLowerCase() }));
  GR.forEach((g) => { if (!SIDE_GROUP[g.key]) out.push({ lit: 's:' + g.key, kind: 'Source', n: g.n, label: () => g.label + ' (a lens)', s: ('source ' + g.label + ' ' + g.og).toLowerCase() }); });
  VOC.forEach((v, t) => out.push({ lit: 'p:' + t, kind: 'Phrase', n: M.pn[t + 1] - M.pn[t], label: () => phDisp(t), s: (v[0] + ' ' + v[1]).toLowerCase(), exact: [v[0].toLowerCase(), v[1].toLowerCase()] }));
  return out;
})();
const KO = { Region: 0, Place: 1, Theme: 2, Source: 3, Phrase: 4 };
const KPL = { Region: 'Regions', Place: 'Places', Theme: 'Themes (phrases that go together, across places)', Source: 'Sources', Phrase: 'Phrases', Work: 'Works', Compass: 'Jev compass' };
/* finding yourself (INTENT-AND-PLAN 3.10): a work by the words of its title in any order, a company by its name, a
   paper by its venue and year ("CHI 2026"), a talk by its event. Each word typed must start a word of the title or of
   its group (venue and year, event, show, YC batch). Titles that start with what was typed, and works whose group is
   what was typed ("CHI 2026"), come first, then those
   that hold it as one run of words, then the rest; within each, the highest signal in its own group first. */
const normQ = (s) => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
const WORK_ROWS = 8;
let WSEARCH = null;
function workIndex() {
  if (WSEARCH) return WSEARCH;
  const P = PICKS.prepare(M);
  WSEARCH = ORDER.map((i) => { const t = normQ(titleOf(i)), g = P.GRP[i] >= 0 ? P.gNames[P.GRP[i]] : SER[M.SE[i]].name, gn = normQ(g + ' ' + (D.sources[IT.s[i]] || '')); return [i, t, ' ' + t + ' ' + gn + ' ', CA.clip(g, 26), ' ' + gn + ' ']; });
  return WSEARCH;
}
function searchWorks(q) {
  const qn = normQ(q), toks = qn.split(' ').filter((t) => t.length > 1 || /\d/.test(t));
  if (!toks.length || q.trim().length < 3) return [];
  const hits = [];
  for (const [i, t, s, g, gn] of workIndex()) {
    if (!toks.every((x) => s.includes(' ' + x))) continue;
    const tier = t.startsWith(qn) || gn.includes(' ' + qn + ' ') ? 0 : (' ' + t + ' ').includes(' ' + qn + ' ') || (' ' + t).includes(' ' + qn) ? 1 : toks.every((x) => (' ' + t).includes(' ' + x)) ? 2 : 3;
    hits.push([tier, i, g]);
  }
  hits.sort((a, b) => a[0] - b[0] || byRank(a[1], b[1]));
  return hits.map(([tier, i, g]) => ({ work: i, tier, kind: 'Work', n: 0, group: g, label: () => titleOf(i) }));
}
let shownRows = [], active = -1;
function search(q) {
  const toks = q.toLowerCase().split(/\s+/).filter(Boolean), bySize = (a, b) => KO[a.kind] - KO[b.kind] || b.n - a.n;
  if (!toks.length) return ENTRIES.filter((e) => e.kind !== 'Phrase').sort(bySize).concat(ENTRIES.filter((e) => e.kind === 'Phrase').sort(bySize).slice(0, 30));
  // each word typed matches the start of a word ("art" finds "art", not "smart"; the panel's counts are works, as here)
  const words = (e) => e.w || (e.w = e.s.split(/[^a-z0-9]+/).filter(Boolean));
  const qq = toks.join(' '), hits = ENTRIES.filter((e) => toks.every((t) => (/[^a-z0-9]/.test(t) ? e.s.includes(t) : words(e).some((w) => w.startsWith(t)))));
  const exact = (e) => (e.exact && e.exact.includes(qq) ? 0 : 1), wordStart = (e) => (toks.every((t) => e.s.split(/[\s,]+/).some((w) => w.startsWith(t))) ? 0 : 1);
  return hits.sort((a, b) => exact(a) - exact(b) || KO[a.kind] - KO[b.kind] || wordStart(a) - wordStart(b) || b.n - a.n).slice(0, 80);
}
let workMore = WORK_ROWS, lastQ = '';
function openList() {
  const q = findEl.value.trim();
  if (q !== lastQ) { workMore = WORK_ROWS; lastQ = q; }
  shownRows = search(q);
  let sentence = false;
  if (q && core) {   // the compass's typo-tolerant phrase matches join the phrase rows
    const res = core.resolve(q), have = new Set(shownRows.filter((e) => e.kind === 'Phrase').map((e) => e.lit));
    cx.lastRes = res;
    let added = 0;
    for (const m of res.matches) {
      if (added >= 6) break;
      if (m.kind !== 'phrase' || m.qcov < 0.5) continue;
      const t = tOfK(m.id);
      if (t < 0 || have.has('p:' + t)) continue;
      have.add('p:' + t); added++;
      shownRows.push({ lit: 'p:' + t, kind: 'Phrase', n: M.pn[t + 1] - M.pn[t], label: () => phDisp(t), fuzzy: true });
    }
    sentence = !res.confident && (res.words.length >= 2 || res.chips.length > 0);
  }
  /* works: 8, then a row for the rest (8 more each time it is chosen); a title that starts with what was typed puts the
     works first, ahead of places and phrases */
  const works = q ? searchWorks(q) : [], shownW = works.slice(0, workMore), rest = works.length - shownW.length;
  const titleFirst = works.length && works[0].tier <= 1 && normQ(q).split(' ').length >= 2;
  if (titleFirst) shownRows.unshift(...shownW); else shownRows.push(...shownW);
  if (rest > 0) shownRows.splice(titleFirst ? shownW.length : shownRows.length, 0, { kind: 'Work', more: rest, n: 0, label: () => int(rest) + ' more ' + (rest === 1 ? 'work matches' : 'works match') + ': show ' + Math.min(WORK_ROWS, rest) + ' more' });
  if (q && COMPASS) { const row = { kind: 'Compass', compass: true, q, n: 0, label: () => 'Ask the Jev compass: “' + q + '”' + (sentence ? ', live' : '') }; if ((sentence && !titleFirst) || !shownRows.length) shownRows.unshift(row); else shownRows.push(row); }
  active = shownRows.length ? 0 : -1;
  const rows = [];
  shownRows.forEach((e, i) => {
    if (!i || shownRows[i - 1].kind !== e.kind) {
      const total = e.compass || e.work != null || e.more ? 1 : ENTRIES.filter((x) => x.kind === e.kind).length, many = shownRows.filter((x) => x.kind === e.kind).length;
      const head = KPL[e.kind] + (q || e.compass ? '' : e.kind === 'Phrase' ? ', the ' + many + ' most common of ' + int(total) + ' (type to find the rest)' : ' (' + total + ')');
      rows.push(E('li', { class: 'opt-h', role: 'presentation' }, E('span', { text: head }), ['Region', 'Place', 'Theme'].includes(e.kind) ? E('span', { class: 'model-tag', text: 'named by a model' }) : null));
    }
    rows.push(E('li', { class: 'opt', role: 'option', id: 'opt-' + i, 'aria-selected': String(i === active), dataset: { i }, onmousedown: (ev) => { ev.preventDefault(); choose(i); } },
      E('span', { class: 'k', text: e.kind }), E('span', { class: 'lab', text: e.label() }), E('span', { class: 'n', text: e.compass || e.more ? '' : e.work != null ? e.group : int(e.n) })));
  });
  optsEl.replaceChildren(...rows, ...(shownRows.length ? [] : [E('li', { class: 'more', text: 'Nothing matches.' })]));
  optsEl.scrollTop = 0; optsEl.hidden = false; findEl.setAttribute('aria-expanded', 'true');
  if (active >= 0) findEl.setAttribute('aria-activedescendant', 'opt-0');
}
function closeList() { optsEl.hidden = true; findEl.setAttribute('aria-expanded', 'false'); findEl.removeAttribute('aria-activedescendant'); }
document.addEventListener('keydown', (e) => { if ((e.metaKey || e.ctrlKey) && !e.shiftKey && (e.key === 'k' || e.key === 'K')) { e.preventDefault(); findEl.focus(); findEl.select(); openList(); } });
function moveActive(d) {
  if (!shownRows.length) return;
  active = (active + d + shownRows.length) % shownRows.length;
  for (const li of optsEl.querySelectorAll('.opt')) li.setAttribute('aria-selected', String(+li.dataset.i === active));
  const el = $('opt-' + active); if (el) { findEl.setAttribute('aria-activedescendant', el.id); el.scrollIntoView({ block: 'nearest' }); }
}
/* a row chosen: a region or cluster is a where, a phrase or current a what (a phrase opens the compass on it), a
   source is a lens, a work follows the jig's "clicking a work" */
function choose(i) {
  const e = shownRows[i]; if (!e) return;
  if (e.more) { workMore += WORK_ROWS; openList(); moveActive(0); return; }
  closeList();
  trace('input', 'find pick ' + (e.compass ? 'compass: ' + e.q : e.work != null ? 'work ' + M.ID[e.work] : e.lit), 'typed “' + findEl.value.trim() + '”');
  const typed = findEl.value.trim();
  findEl.value = '';
  if (e.compass) { jevCompassHook(e.q); return; }
  if (e.work != null) { flyTo(clampV({ ...st.view, k: Math.max(st.view.k, 4), cx: M.X[e.work], cy: M.Y[e.work] }), 320); clickWork(e.work, 'find'); return; }
  const kind = e.lit[0], v = e.lit.slice(2);
  if (kind === 'r' || kind === 'c') { openPlace(kind, +v, 'find'); return; }
  if (kind === 's') { setLens('src', v); return; }
  if (kind === 'k') { setWhat({ k: 'k', id: +v, how: 'find' }); return; }
  if (kind === 'p' && core && kOfT(+v) >= 0) {
    const k = kOfT(+v), chips = (cx.lastRes && cx.lastRes.chips) || [];
    ++askSeq; core.trail.length = 0; cx.q = typed; cx.chips = chips;
    showCompass(core.hop(k, { chips }), { how: 'find' });
    return;
  }
  if (kind === 'p') setWhat({ k: 'p', t: +v, how: 'find' });
}
findEl.addEventListener('input', openList);
if (COMPASS) findEl.addEventListener('input', () => { clearTimeout(pauseT); pauseT = setTimeout(compassPause, 420); });
/* the compass (when the build has it) loads the first time the find field is used, and never before */
if (COMPASS) findEl.addEventListener('focus', () => { compassCore().then(() => { if (!optsEl.hidden && document.activeElement === findEl) openList(); }).catch(() => {}); });
findEl.addEventListener('focus', openList);
findEl.addEventListener('blur', () => setTimeout(closeList, 120));
$('combo').addEventListener('focusout', (e) => { if (!e.relatedTarget || !e.currentTarget.contains(e.relatedTarget)) closeList(); });
findEl.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); if (optsEl.hidden) openList(); else moveActive(1); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); moveActive(-1); }
  else if (e.key === 'Enter') { e.preventDefault(); clearTimeout(pauseT); if (optsEl.hidden) openList(); if (active >= 0) choose(active); }
  else if (e.key === 'Escape') closeList();
  else if (e.key === 'Backspace' && !findEl.value && !isEmpty(st.focus)) { e.preventDefault(); if (st.focus.what) setWhat(null); else setWhere(null); }
});
