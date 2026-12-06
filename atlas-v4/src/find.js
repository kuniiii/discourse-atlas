/* find.js: the bar. The focus as at most two chips (a where and a what) that read as one sentence, the find field
   (⌘K: places, phrases, currents, sources, works, the compass) and the lenses as chips: time, and the sources
   (sources.js holds their list).
   On a phone the field floats on the map and holds no chip: what is applied stands in a row of chips under the top
   row, one tap on a chip removes it (paintChips), and the field's own X only clears what is typed (backOut).
   Exports: findEl, paintBar, paintNav, paintLenses, setLens, openPop, closePop, openList, choose, shownRows, paintX, paintChips, backOut, xStep. */
const findEl = $('find'), optsEl = $('opts'), popEl = $('f-pop');
/* a finger that lands outside find puts the keyboard down (a drag on the map sends no mouse event that would take the focus) */
document.addEventListener('pointerdown', (e) => { if (e.pointerType === 'touch' && document.activeElement === findEl && !e.target.closest('#fbar, #opts, #f-pop')) findEl.blur(); }, true);
const fchip = (k, label, x, kind) => E('span', { class: 'fchip', dataset: { kind }, title: k + ' ' + label },
  E('span', { class: 'fk', text: k }), E('span', { class: 'fl', text: label }),
  E('button', { type: 'button', 'aria-label': 'Remove ' + label, title: 'Remove ' + label, text: '×', onclick: (e) => { e.stopPropagation(); x(); } }));
function paintBar() {
  const f = st.focus, kids = [];
  if (!phone()) {   // a phone names the focus in its row of chips under the field (paintChips, from paintX)
    if (f.where) kids.push(fchip(f.where.k === 'n' ? 'NEAR' : f.where.k === 's' ? 'AROUND' : 'IN', f.where.k === 'n' ? CA.clip(titleOf(f.where.i), 34) : whereName(f.where), () => setWhere(null), 'where'));
    if (f.what) kids.push(fchip(f.what.k === 'x' ? (f.what.cmp ? 'ASKED' : 'SET') : 'SAYS', whatName(f.what), () => setWhat(null), 'what'));
  }
  $('f-chips').replaceChildren(...kids);
  paintX();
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
    on ? E('button', { type: 'button', class: 'lx', 'aria-label': key === 'time' ? 'Clear the time range' : 'Clear the sources filter', text: '×', onclick: (e) => { e.stopPropagation(); clear(); } }) : null);
  /* board 43: time lives in the strip (its chip shows only while a window is set, to take it off); the sources are
     one chip that opens their list */
  const words = srcWords();
  L.replaceChildren(
    timeOn() ? lc('time', timeLabel(), true, () => { stopPlay(); if (TM.tm !== 'win') setTimeMode('win'); setWindow([0, LASTM]); }, 'Time range: works outside it fade and every count follows it. Same as the strip at the bottom.') : '',
    lc('filter', words ? CA.clip(words.charAt(0).toUpperCase() + words.slice(1), 26) + ' only' : 'Sources', !!words, () => setSources([], 'the chip'), words ? 'Sources: ' + words + ' only. Click to change' : 'Filter the map to any set of sources'));
  paintSrcList(); paintX();
}
/* the older API (the side and one-source lenses), kept for the checks: a side is its preset, a source a data group */
function setLens(k, v) {
  if (k === 'side') setSources(v === 'r' || v === 'b' ? srcFromAddr('', v) : [], 'lens ' + k);
  else setSources(v ? srcFromAddr(v) : [], 'lens ' + k);
}
let popKey = '';
function openPop(key) {
  if (popKey === key && !popEl.hidden) { closePop(); return; }
  popKey = key; closeList();
  popEl.classList.toggle('wide', key === 'filter'); popEl.setAttribute('role', key === 'filter' ? 'dialog' : 'menu'); popEl.setAttribute('aria-label', key === 'filter' ? 'Sources' : 'Time range');
  if (key === 'filter') { popEl.replaceChildren(srcListEl('bar')); popEl.hidden = false; const f = popEl.querySelector('.srcp'); if (f) f.focus({ preventScroll: true }); paintX(); return; }
  const item = (text, on, fn) => E('button', { type: 'button', role: 'menuitemradio', 'aria-pressed': String(!!on), text, onclick: (e) => { e.stopPropagation(); fn(); closePop(); } });
  const kids = [E('div', { class: 'ph', text: 'TIME RANGE' }),
    ...PRESETS.map(([name, w]) => item(name === 'All' ? 'All time' : name, TM.tm === 'win' && st.win[0] === w[0] && st.win[1] === w[1], () => { stopPlay(); if (TM.tm !== 'win') setTimeMode('win'); setWindow(w); })),
    E('div', { class: 'ph', text: 'OR' }), item('Recency: every month, newer weighs more', TM.tm === 'decay', () => setTM('tm', 'decay')), item('Quarters', TM.tm === 'q', () => setTM('tm', 'q'))];
  popEl.replaceChildren(...kids); popEl.hidden = false;
  paintX();
}
function closePop() {
  if (popEl.hidden) return false;
  const k = popKey, inside = popEl.contains(document.activeElement);
  popEl.hidden = true; popKey = '';
  if (inside) { const b = document.querySelector('.lchip[data-lens="' + k + '"] .lv'); if (b) b.focus({ preventScroll: true }); }   // the keyboard returns to its chip
  return true;
}
document.addEventListener('pointerdown', (e) => { if (!popEl.hidden && !popEl.contains(e.target) && !(e.target.closest && e.target.closest('.lchip'))) closePop(); });
/* a tap on the field's own ground starts typing (on a phone the magnifier is part of that ground) */
$('fbar').addEventListener('click', (e) => { if (e.target === $('fbar') || e.target === $('f-chips') || (phone() && !e.target.closest('button, input'))) findEl.focus(); });

/* ---------- the find field ---------- */
const ENTRIES = (() => {
  const out = [];
  REG.forEach((r) => out.push({ lit: 'r:' + r.id, kind: 'Region', n: r.works ?? r.n, label: () => r.name, s: ('region ' + r.code + ' ' + r.label.join(' ') + ' ' + r.name).toLowerCase() }));
  CL.forEach((c) => out.push({ lit: 'c:' + c.id, kind: 'Place', n: c.works ?? c.n, label: () => c.name, s: ('cluster ' + c.code + ' ' + c.label.join(' ') + ' ' + c.name).toLowerCase() }));
  CUR.forEach((k) => out.push({ lit: 'k:' + k.id, kind: 'Theme', n: k.n, label: () => k.name + ' (a theme across places)', s: ('current ' + k.label.join(' ') + ' ' + k.name).toLowerCase() }));
  /* the sources: a kind (Papers, Talks), a split dish (AI Engineer talks) and each source; choosing one filters to it */
  const src = (units, name, extra) => { let n = 0; for (const x of CA.srcWorks(M, units)) n += x; out.push({ lit: 's:' + units.map((k) => SRC.units[k].key).join(','), units, kind: 'Source', n, label: () => name + ' only', s: ('source ' + name + ' ' + (extra || '')).toLowerCase() }); };
  for (const K of SRC_KINDS) {
    if (K.units.length > 1) src(K.units, K.name);
    for (const d of K.dishes) {
      if (d.split && K.dishes.length > 1) src(d.units, d.label);
      for (const k of d.units) src([k], K.units.length === 1 ? K.name : SRC.units[k].label, d.label);
    }
  }
  VOC.forEach((v, t) => out.push({ lit: 'p:' + t, kind: 'Phrase', n: M.pn[t + 1] - M.pn[t], label: () => phDisp(t), s: (v[0] + ' ' + v[1]).toLowerCase(), exact: [v[0].toLowerCase(), v[1].toLowerCase()] }));
  return out;
})();
const KO = { Region: 0, Place: 1, Theme: 2, Source: 3, Phrase: 4 };
const KPL = { Region: 'Regions', Place: 'Places', Theme: 'Themes (phrases that go together, across places)', Source: 'Sources', Phrase: 'Phrases', Work: 'Works', Compass: 'Jev compass' };
/* finding yourself: a work by the words of its title in any order, a company by its name, a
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
  const hits = [], lm = lensMask();   // under a sources filter, only its works
  for (const [i, t, s, g, gn] of workIndex()) {
    if (lm && !lm[i]) continue;
    if (!toks.every((x) => s.includes(' ' + x))) continue;
    const tier = t.startsWith(qn) || gn.includes(' ' + qn + ' ') ? 0 : (' ' + t + ' ').includes(' ' + qn + ' ') || (' ' + t).includes(' ' + qn) ? 1 : toks.every((x) => (' ' + t).includes(' ' + x)) ? 2 : 3;
    hits.push([tier, i, g]);
  }
  hits.sort((a, b) => a[0] - b[0] || byRank(a[1], b[1]));
  return hits.map(([tier, i, g]) => ({ work: i, tier, kind: 'Work', n: 0, group: g, label: () => titleOf(i) }));
}
/* a row's count is works, as in the panel (a paper and its preprint count once; all months); under a sources filter,
   its works from those sources */
function filteredN(e) {
  const lm = lensMask();
  if (!e.lit || e.kind === 'Source') return e.n;
  const F = remember('fn|' + lensKey(), () => {
    const c = new Float64Array(CL.length), r = new Float64Array(REG.length), p = new Uint32Array(VOC.length);
    for (let v = 0; v < N; v++) {
      if (M.TW[v] || (lm && !lm[v])) continue;
      c[M.C[v]]++; r[M.REGOF[M.C[v]]]++;
      const own = M.WPH.get(v) || M.flat.subarray(M.off[v], M.off[v + 1]);
      for (const t of own) p[t]++;
    }
    const k = CUR.map((x, j) => { const seen = new Set(); for (const i of M.curMem[j]) { const v = CA.workOf(M, i); if (!lm || lm[v]) seen.add(v); } return seen.size; });
    return { c, r, p, k };
  });
  const kind = e.lit[0], v = +e.lit.slice(2);
  return kind === 'c' ? F.c[v] : kind === 'r' ? F.r[v] : kind === 'p' ? F.p[v] : kind === 'k' ? F.k[v] : e.n;
}
let shownRows = [], active = -1;
function search(q) {
  const mixed = (e) => (e.kind === 'Theme' && /^mixed\b/i.test(e.label()) ? 1 : 0);   // a leftover theme comes after the named ones
  const toks = q.toLowerCase().split(/\s+/).filter(Boolean), bySize = (a, b) => KO[a.kind] - KO[b.kind] || mixed(a) - mixed(b) || b.n - a.n;
  /* nothing typed: every place and source, then the 30 most common phrases. A phone gets a short list instead, the
     biggest places of the first kind (the regions), so an empty field never covers the whole screen */
  if (!toks.length) return phone() ? ENTRIES.filter((e) => KO[e.kind] === 0).sort(bySize).slice(0, 12) : ENTRIES.filter((e) => e.kind !== 'Phrase').sort(bySize).concat(ENTRIES.filter((e) => e.kind === 'Phrase').sort(bySize).slice(0, 30));
  // each word typed matches the start of a word ("art" finds "art", not "smart"; the panel's counts are works, as here)
  const words = (e) => e.w || (e.w = e.s.split(/[^a-z0-9]+/).filter(Boolean));
  const qq = toks.join(' '), hits = ENTRIES.filter((e) => toks.every((t) => (/[^a-z0-9]/.test(t) ? e.s.includes(t) : words(e).some((w) => w.startsWith(t)))));
  const exact = (e) => (e.exact && e.exact.includes(qq) ? 0 : 1), wordStart = (e) => (toks.every((t) => e.s.split(/[\s,]+/).some((w) => w.startsWith(t))) ? 0 : 1);
  return hits.sort((a, b) => exact(a) - exact(b) || KO[a.kind] - KO[b.kind] || mixed(a) - mixed(b) || wordStart(a) - wordStart(b) || b.n - a.n).slice(0, 80);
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
  const rows = [], headed = new Set();
  shownRows.forEach((e, i) => {
    if (!i || shownRows[i - 1].kind !== e.kind) {
      const again = headed.has(e.kind); headed.add(e.kind);   // an exact phrase comes first and the other phrases later: the second head says "More"
      const total = e.compass || e.work != null || e.more ? 1 : ENTRIES.filter((x) => x.kind === e.kind).length, many = shownRows.filter((x) => x.kind === e.kind).length;
      const head = (again ? 'More ' + KPL[e.kind].charAt(0).toLowerCase() + KPL[e.kind].slice(1) : KPL[e.kind]) + (q || e.compass ? '' : e.kind === 'Phrase' ? ', the ' + many + ' most common of ' + int(total) + ' (type to find the rest)' : many < total ? ', the ' + many + ' biggest of ' + int(total) + ' (type to find the rest)' : ' (' + total + ')') + (lensOn() && e.kind !== 'Source' && !e.compass && !e.more ? ', from ' + srcWords() : '');
      rows.push(E('li', { class: 'opt-h', role: 'presentation' }, E('span', { text: head }), ['Region', 'Place', 'Theme'].includes(e.kind) ? E('span', { class: 'model-tag', text: 'named by a model' }) : null));
    }
    rows.push(E('li', { class: 'opt', role: 'option', id: 'opt-' + i, 'aria-selected': String(i === active), dataset: { i }, onmousedown: (ev) => { ev.preventDefault(); choose(i); } },
      E('span', { class: 'k', text: e.kind }), E('span', { class: 'lab', text: e.label() }), E('span', { class: 'n', text: e.compass || e.more ? '' : e.work != null ? e.group : int(filteredN(e)) })));
  });
  optsEl.replaceChildren(...rows, ...(shownRows.length ? [] : [E('li', { class: 'more', text: 'Nothing matches. Find looks in titles, places, phrases and sources, not in names of authors or speakers.' })]));
  optsEl.scrollTop = 0; optsEl.hidden = false; findEl.setAttribute('aria-expanded', 'true'); fitList();
  if (active >= 0) findEl.setAttribute('aria-activedescendant', 'opt-0');
  paintX();
}
/* a phone: the list ends above the keyboard (the part of the screen still in view), and follows it as the keyboard comes
   and goes; with nothing typed it also ends above the sheet, so the short list never hides the tabs */
function fitList() {
  if (!phone()) { optsEl.style.maxHeight = ''; return; }
  const top = $('fbar').getBoundingClientRect().bottom + 14, vh = window.visualViewport ? visualViewport.height : innerHeight;
  optsEl.style.maxHeight = Math.max(132, Math.min(vh - top, findEl.value.trim() ? 1e9 : innerHeight - sheetH() - top + 6)) + 'px';
}
if (window.visualViewport) visualViewport.addEventListener('resize', fitList);
findEl.addEventListener('focus', fitList);
function closeList() { optsEl.hidden = true; findEl.setAttribute('aria-expanded', 'false'); findEl.removeAttribute('aria-activedescendant'); paintX(); }
document.addEventListener('keydown', (e) => { if ((e.metaKey || e.ctrlKey) && !e.shiftKey && (e.key === 'k' || e.key === 'K')) { e.preventDefault(); dropHover('find opened (Cmd+K)'); findEl.focus(); findEl.select(); openList(); } });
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
  if (touchy()) findEl.blur();   // a finger: the keyboard goes down, what was chosen is under it
  trace('input', 'find pick ' + (e.compass ? 'compass: ' + e.q : e.work != null ? 'work ' + M.ID[e.work] : e.lit), 'typed “' + findEl.value.trim() + '”');
  const typed = findEl.value.trim();
  findEl.value = '';
  if (e.compass) { jevCompassHook(e.q); return; }
  if (e.work != null) { flyTo(clampV({ ...st.view, k: Math.max(st.view.k, 4), cx: M.X[e.work], cy: M.Y[e.work] }), 320); clickWork(e.work, 'find'); focusPin(); return; }
  const kind = e.lit[0], v = e.lit.slice(2);
  /* a place found by name opens whole: a theme or an asked set that was on would cut it to a handful of works (a
     phrase stays, so a place and a phrase can still be put together) */
  if (kind === 'r' || kind === 'c') { if (st.focus.what && st.focus.what.k !== 'p') { const wh = { k: kind, id: +v, how: 'find' }; commit({ where: wh, what: null }, { fly: true }); flyToWhere(wh); } else openPlace(kind, +v, 'find'); return; }
  if (kind === 's') { setSources(e.units, 'find'); return; }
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
findEl.addEventListener('focus', () => { dropHover('find opened'); openList(); });
findEl.addEventListener('blur', () => { paintX(); setTimeout(closeList, 120); });
/* the field's hint: the longest that fits (on a phone the field shares its row with the name, and a cut hint reads as a fault) */
const HINTS = ['Find a place, phrase or work', 'Find a place or phrase', 'Find'];
function fitHint() {
  if (!phone()) { findEl.placeholder = (isEmpty(st.focus) ? HINTS : HINTS.slice(-1))[0]; return; }
  const cs = getComputedStyle(findEl), room = findEl.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 2;
  const c = fitHint.c || (fitHint.c = document.createElement('canvas').getContext('2d'));
  c.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
  findEl.placeholder = HINTS.find((t) => c.measureText(t).width <= room) || HINTS[HINTS.length - 1];
}
/* a phone: the X at the field's right end is the field's own. It shows only while there is something of the field's to
   close, and its label says what: an open menu, what is typed together with the open list (one tap clears the text and
   closes the list), or the open list alone. Everything else that is applied has a chip of its own (paintChips), the
   pinned work its card's X and the Lens its button. A laptop has Esc and each chip's own button, and no X. */
function xStep() {
  if (!popEl.hidden) return ['menu', 'Close the menu'];
  if (findEl.value) return ['text', 'Clear what is typed and close the list'];
  if (!optsEl.hidden || document.activeElement === findEl) return ['list', 'Close the list'];
  return null;
}
function backOut() {
  const s = xStep(); if (!s) return;
  trace('input', 'the X: ' + s[1].toLowerCase(), 'the X in the find field');
  if (s[0] === 'menu') closePop();
  /* one tap clears what is typed and closes the list: that is what an X in a phone's field does (the field's own Esc
     keeps its order, the list first and then the text) */
  else if (s[0] === 'text') { findEl.value = ''; closeList(); findEl.blur(); }
  else { closeList(); findEl.blur(); }
  paintX();
}
function paintX() {
  const b = $('f-x');
  /* the row's own name for a screen reader: on a phone the field holds no chips (they stand in their own row under it) */
  $('fbar').setAttribute('aria-label', phone() ? 'Find a place or phrase' : 'What is open, then the filters');
  if (!st.xOk || !phone()) { b.hidden = true; document.body.classList.remove('find-on'); if (st.xOk) { paintChips(); fitHint(); } return; }
  document.body.classList.toggle('find-on', document.activeElement === findEl);
  const s = xStep();
  b.hidden = !s; if (s) b.setAttribute('aria-label', s[1]);   // the label says what this tap does
  paintChips();
  fitHint();
}
/* a phone: what is applied, as chips in one centred row under the top row: the open place, the phrase or the question,
   the time range, the sources filter. A chip is one button, and a tap removes the thing it names and nothing else, by
   the call a laptop's chip or the Filters tab makes for it. The pinned work keeps its card and the Lens its button: no
   chip for those. The row is built again only when a chip changed; the map then gives it room (view.js: chipsMoved). */
function chipList() {
  if (!phone()) return [];
  const f = st.focus, w = f.where, out = [];
  if (w) out.push(['where', w.k === 's' ? '“' + phDisp(w.t) + '” near ' + spotPlace(w.j) : w.k === 'b' ? 'This box' : w.k === 'n' ? 'Near “' + CA.clip(titleOf(w.i), 34) + '”' : whereName(w), () => setWhere(null)]);
  if (f.what) out.push(['what', f.what.k === 'p' ? '“' + whatName(f.what) + '”' : whatName(f.what), () => setWhat(null)]);
  if (timeOn()) out.push(['time', TM.tm === 'win' ? winShort(st.win) : timeLabel(), () => { stopPlay(); if (TM.tm !== 'win') setTimeMode('win'); setWindow([0, LASTM]); }]);
  if (lensOn()) out.push(['src', srcChip(), () => setSources([], 'its chip')]);
  return out;
}
let chipKey = '';
function paintChips() {
  const row = $('chips'), list = chipList(), key = list.length ? innerWidth + '|' + list.map((c) => c[0] + ':' + c[1]).join('|') : '';   // the width too: a name wraps by it
  if (key === chipKey) return;
  chipKey = key;
  row.replaceChildren(...list.map(([kind, name, off]) => E('button', { class: 'achip', type: 'button', dataset: { chip: kind }, 'aria-label': 'Remove ' + name,
    onclick: () => { trace('input', 'remove ' + name, 'a tap on its chip'); off(); paintX(); } }, E('span', { class: 'an', text: name }), xIcon())));
  row.hidden = !list.length;
  /* a name too long for one line takes two (page.html cuts a third with an ellipsis). A box of wrapped text stays as
     wide as the line it broke on, so the chip is drawn in to its longest line: it stays a chip, centred in the row */
  for (const c of row.children) {
    const n = c.firstChild, lh = parseFloat(getComputedStyle(n).lineHeight) || 17;
    if (n.offsetHeight < lh * 1.5) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    const w = Math.max(...[...r.getClientRects()].map((q) => q.width));
    if (w > 0 && w < n.clientWidth - 1) n.style.width = Math.ceil(w + 1) + 'px';
  }
  /* while chips stand under the top row, the maker's link ends its finger band above them (page.html) */
  document.body.classList.toggle('chips-on', !!list.length);
  chipsMoved();
}
$('f-x').addEventListener('pointerdown', (e) => e.preventDefault());   // the keyboard stays as it is until the step is taken
$('f-x').addEventListener('mousedown', (e) => e.preventDefault());
$('f-x').addEventListener('click', (e) => { e.stopPropagation(); backOut(); });
findEl.addEventListener('focus', paintX);
findEl.addEventListener('input', paintX);
$('combo').addEventListener('focusout', (e) => { if (!e.relatedTarget || !e.currentTarget.contains(e.relatedTarget)) closeList(); });
findEl.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') { e.preventDefault(); if (optsEl.hidden) openList(); else moveActive(1); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); moveActive(-1); }
  else if (e.key === 'Enter') { e.preventDefault(); clearTimeout(pauseT); if (optsEl.hidden) openList(); if (active >= 0) choose(active); }
  /* Esc in the field: the list first, then what was typed, then the latest opened thing, as on the map */
  else if (e.key === 'Escape') { if (!optsEl.hidden) closeList(); else if (findEl.value) findEl.value = ''; else { findEl.blur(); escape(); tip.hide(); } }
  else if (e.key === 'Backspace' && !findEl.value && !isEmpty(st.focus)) { e.preventDefault(); if (st.focus.what) setWhat(null); else setWhere(null); }
});
