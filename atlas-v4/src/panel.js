/* panel.js: the panel island (a bottom sheet on a phone): tabs Focus, About and Filters (the sources list), and Compass in a build that has it. The Focus tab is one template
   for any focus: the trail with Back and Forward, how it was made, the sentence, the count, Research and Builders with a
   mark for the whole map, the finding by code, its buttons, the compass's rings when the what came from the compass,
   the phrases that set it apart, and its works ranked within their own group.
   Exports: renderPanel, viewSoon, setTab, paintTabs, setPanelOpen, setSheet, sheetMark, relayout, timeOn, timeLabel, winShort, lensWords, showAbout. */
const panelEl = $('panel'), scrollEl = $('scroll');
function setTab(t, quiet) {
  t = ['focus', 'about', 'sources'].concat(COMPASS ? ['compass'] : [], AREA.preview ? ['preview'] : []).includes(t) ? t : 'focus';
  st.tab = t;
  for (const b of document.querySelectorAll('.tab')) b.setAttribute('aria-selected', String(b.dataset.tab === t));
  if (!quiet) { if (!st.panel) setPanelOpen(true); renderPanel(); scheduleHash(); if (t === 'focus') graphWant(); }
}
/* a phone: a tap on a tab while the sheet stands at its lowest stop brings it up. Only the visitor's own tap on the
   sheet does that: a tab that changes for another reason (a focus opened on the map, a question asked) leaves the sheet where it is */
for (const b of document.querySelectorAll('.tab')) b.addEventListener('click', () => { if (st.sheetMin) setSheet(1); setTab(b.dataset.tab); scrollEl.scrollTop = b.dataset.tab === 'preview' ? HOOK.scroll() : 0; });
function paintTabs() { $('tab-focus-n').textContent = isEmpty(st.focus) ? '' : fmtW(fStats().n); }
function renderPanel(keepScroll) {
  const scroll = scrollEl.scrollTop, parts = [];
  paintTabs();
  if (st.tab === 'compass') parts.push(renderCompass());
  else if (st.tab === 'about') parts.push(...aboutParts());
  else if (st.tab === 'preview') parts.push(...HOOK.parts());
  else if (st.tab === 'sources') parts.push(E('section', { class: 'sec', id: 'src-sec' }, srcListEl('panel')));   // the Filters tab: the sources list
  else { const R = refsSection(); if (R) parts.push(R); parts.push(...renderFocus()); }
  if (phone()) {
    /* a phone: a time range that is on is named first, in the strip's short words, with the same quiet button that lifts
       it (the strip is closed while the sheet is up); and the sheet ends with the links the bar has no room for, and the maker line */
    if (st.tab === 'focus' && timeOn() && TM.tm === 'win') parts.unshift(E('div', { class: 'sec range-line', id: 'range-line' }, E('span', { text: winShort(st.win) }), E('button', { class: 'quiet', type: 'button', id: 'range-all', text: 'All time', onclick: () => { stopPlay(); setWindow([0, LASTM]); } })));
    if (st.tab === 'focus') { const L = pinListSection(); if (L) parts.unshift(L); }   // a pinned work's list first (graph.js): the sheet is a phone's list
    parts.push(E('div', { class: 'sec sheet-foot', id: 'sheet-foot' },
      PLACE_PAGES ? E('a', { class: 'foot-link', id: 'foot-places', href: 'p/', text: 'Every place, as text' }) : null,
      METHOD_PAGE ? E('a', { class: 'foot-link', id: 'foot-method', href: METHOD_PAGE, text: 'Methodology' })
        : E('a', { class: 'foot-link', id: 'foot-method', href: '#', text: 'Methodology', onclick: (ev) => { ev.preventDefault(); showAbout('how-h'); } }),   // a build without the method page: the About tab's part on it
      /*{maker*/AREA.maker ? E('p', { class: 'foot-maker' }, 'Made by ', E('a', { href: 'https://peterkun.com', target: '_blank', rel: 'author noopener', text: 'Peter Kun' }), ' and his agent buddies') : /*maker}*/AREA.made_by ? E('p', { class: 'foot-maker', text: 'Made by ' + AREA.made_by }) : null));
  }
  scrollEl.replaceChildren(...parts);
  if (st.tab === 'preview') scrollEl.scrollTop = HOOK.scroll();
  else if (keepScroll) scrollEl.scrollTop = scroll;
  paintX();
  const pc = $('fx-count');
  trace('panel', st.tab + (st.picked >= 0 ? ' + card ' + M.ID[st.picked] : '') + ': ' + ($('fx-title') ? $('fx-title').textContent + ', ' : '') + (pc ? pc.textContent.replace(/\s+/g, ' ').trim() : ''), 'renderPanel');
}
/* the panel and the jig open and close; the map keeps its scale and the point in the middle */
function relayout() { sizeCanvas(); renderTimeline(); redraw(); scheduleHash(); }
function setPanelOpen(on) { if (st.panel === !!on) return; st.panel = !!on; document.body.classList.toggle('panel-on', st.panel); relayout(); }
/* on a phone the panel is a bottom sheet with three stops (st.sheet: 0 peek, the handle and the tabs; 1 half; 2 full).
   The map and the overlays are laid out once, at once, for the stop it goes to, so a flight that follows uses the new
   open area; then only the height moves (200 ms, or at once with reduced motion). A map nobody moved is fitted again
   above the sheet; a moved one keeps its scale and the point in its middle (sizeCanvas). */
function sheetMark() {
  st.sheetMin = st.sheet === 0;
  document.body.classList.toggle('sheet-min', st.sheet === 0); document.body.classList.toggle('sheet-full', st.sheet === 2);
  $('grab').setAttribute('aria-expanded', String(st.sheet > 0));
  if (st.sheet > 0) $('tab-focus').classList.remove('is-new');   // the sheet is up: what the Focus tab's mark pointed at is on screen
}
function setSheet(n, fromPx) {
  n = Math.max(0, Math.min(2, n | 0));
  const el = $('panel'), from = fromPx != null ? fromPx : el.offsetHeight, was = st.sheet, v = st.view;
  const home = v && Math.abs(v.k - 1) < 1e-3 && Math.abs(v.cx - 0.5) < 1e-3 && Math.abs(v.cy - 0.5) < 1e-3;
  /* a phone's time strip stands over the peek only: a sheet that comes up closes it (the range stays) */
  if (n > 0 && st.timeOpen) { st.timeOpen = false; document.body.classList.remove('time-open'); stopPlay(); paintTimeBtn(); }
  st.sheet = n; sheetMark(); placePin();
  clearTimeout(setSheet.t); el.classList.remove('snap'); el.style.height = '';
  if (Math.min(was, 1) !== Math.min(n, 1)) { relayout(); if (home) { st.view = homeView(st.view.W, st.view.H); redraw(); } }
  const to = el.offsetHeight;
  if (!phone() || REDUCED.matches || Math.abs(to - from) < 1) return;
  el.style.height = from + 'px'; void el.offsetHeight; el.classList.add('snap'); el.style.height = to + 'px';
  setSheet.t = setTimeout(() => { el.classList.remove('snap'); el.style.height = ''; }, 260);
}
$('panel-close').addEventListener('click', () => setPanelOpen(false));
$('panel-tab').addEventListener('click', () => setPanelOpen(true));
$('grab').addEventListener('click', () => setSheet(st.sheet === 1 ? 0 : 1));   // peek to half, half to peek, full to half
/* the whole head (the handle and the tab row) drags the sheet. Under 8 px of travel it stays a tap: a tab, or the
   handle's toggle. Past it only the height follows the finger (no map work), and the release snaps: a flick (over
   0.5 px a ms) goes to the next stop that way, else the nearest stop. */
{
  const head = document.querySelector('.side-head'), el = $('panel');
  let d = null, dragAt = -1e9;
  /* one finger owns the drag: a second one on the head does not take it over. A new touch is a new gesture, so its click is real. */
  head.addEventListener('pointerdown', (e) => { if (phone() && !e.button && e.isPrimary !== false && !(d && d.on)) { dragAt = -1e9; d = { id: e.pointerId, y: e.clientY, h: el.offsetHeight, on: false, s: [[e.timeStamp, e.clientY]] }; } });
  head.addEventListener('pointermove', (e) => {
    if (!d || e.pointerId !== d.id) return;
    if (!d.on) {
      if (Math.abs(e.clientY - d.y) < 8) return;
      d.on = true; d.h = el.offsetHeight; d.y = e.clientY;
      placePin.drag = true; placePin();   // the docked card is away while the sheet moves
      clearTimeout(setSheet.t); el.classList.remove('snap');
      try { head.setPointerCapture(d.id); } catch (er) { /* the pointer is gone: the release below still ends it */ }
    }
    const S = sheetStops();
    el.style.height = Math.max(S[0], Math.min(S[2], d.h + d.y - e.clientY)) + 'px';
    d.s.push([e.timeStamp, e.clientY]); if (d.s.length > 5) d.s.shift();
  });
  const end = (e) => {
    if (!d || e.pointerId !== d.id) return;
    const q = d; d = null;
    if (!q.on) return;
    placePin.drag = false;
    dragAt = performance.now();   // one clock for the release and the click (event stamps of a touch and its click can differ)
    const S = sheetStops(), h = el.offsetHeight, a = q.s[0], b = q.s[q.s.length - 1];
    /* the speed over the last few moves, up is positive; a finger that rested before it lifted has none */
    const vel = e.type !== 'pointerup' || b[0] <= a[0] || e.timeStamp - b[0] > 80 ? 0 : (a[1] - b[1]) / (b[0] - a[0]);
    let n = 0;
    for (let i = 1; i < 3; i++) if (Math.abs(S[i] - h) < Math.abs(S[n] - h)) n = i;
    if (vel > 0.5) { n = 2; for (let i = 2; i >= 0; i--) if (S[i] > h + 1) n = i; }
    else if (vel < -0.5) { n = 0; for (let i = 0; i < 3; i++) if (S[i] < h - 1) n = i; }
    setSheet(n, h);
  };
  head.addEventListener('pointerup', end); head.addEventListener('pointercancel', end);
  /* a release that never arrives (the capture is taken away, the app goes to the background) still ends at a stop */
  head.addEventListener('lostpointercapture', (e) => { if (e.target === head) end(e); });   // the head's own capture, not the one a child loses when the head takes over
  document.addEventListener('visibilitychange', () => { if (!d) return; const on = d.on; d = null; if (on) setSheet(st.sheet, el.offsetHeight); });
  /* the click a browser sends after a drag must not switch a tab or toggle the sheet */
  head.addEventListener('click', (e) => { if (performance.now() - dragAt < 400) { e.stopPropagation(); e.preventDefault(); } }, true);
}

const timeOn = () => TM.tm !== 'win' || st.win[0] > 0 || st.win[1] < LASTM;
const winShort = (w) => { const a = monthName(w[0]), b = monthName(w[1]); return w[0] === w[1] ? a : a.slice(-4) === b.slice(-4) ? a.slice(0, 3) + ' to ' + b : a + ' to ' + b; };
/* the focus tag's count: with a time range on, how many of the focus's works fall in it, so a place or spot whose works
   are all at other times says so instead of a bare 0 */
const tagCount = (S, short) => {
  const w = (n) => (n === 1 ? ' work' : ' works');
  if (!timeOn() || weighted() || !S.nAll || S.n === S.nAll) return fmtW(S.n) + w(S.n);
  /* a phone's tag is short ("630 of 1,982"), and so is one too wide for the open map beside the buttons: the range is
     named in its chip */
  return (S.n ? fmtW(S.n) + ' of ' + int(S.nAll) : 'None of ' + int(S.nAll)) + (phone() || short ? '' : w(S.nAll) + ' in ' + winShort(st.win));
};
const timeLabel = () => (TM.tm === 'decay' ? 'Recency, ' + TM.hl + ' mo half-life' : TM.tm === 'q' ? qName(qOf(st.win[0])) : timeOn() ? winText(st.win) : 'All time');
const lensWords = () => (lensOn() ? srcWords() + ' only' : '');
/* the filters that are on, in a visitor's words ("this time range and these sources"); '' with none */
const filtWords = () => [timeOn() ? 'this time range' : '', lensOn() ? 'these sources' : ''].filter(Boolean).join(' and ');
const wTag = () => (weighted() ? E('span', { class: 'wtag', title: 'Each work weighs 2^(−age / ' + TM.hl + ' months)', text: 'newer weighs more' }) : null);
/* the lean: within 5 points of the whole map in the same window is "about as common" */
function leanText(S) {
  const r = S.share, m = S.mapShare;
  if (!S.n || !TWO) return '';
  if (Math.abs(r - m) < 0.05) return fill(AREA.lean_same, { side: SIDE_WORDS[0], Side: SIDE_NAME[0], a: fmt.pc(r), b: fmt.pc(m) });   // kept short: a place's first screen has a word budget (checks/j1.mjs)
  const res = r > m, a = res ? r : 1 - r, b = res ? m : 1 - m;
  /* "lean", not "lead": the share is set against the whole map's, so the group that leans here can still be the
     fewer (a time range or a source filter can move the map's share far from half) */
  return fill(AREA.lean, { side: SIDE_WORDS[res ? 0 : 1], Side: SIDE_NAME[res ? 0 : 1], a: fmt.pc(a), b: fmt.pc(b) });
}
/* the what's works outside the where, by region, under the filters */
function elsewhere(f) {
  return remember('else|' + focusKey(f) + '|' + lensKey() + '|' + wkey(), () => {
    const all = fMask({ where: null, what: f.what }), here = fMask(f), lm = lensMask(), mw = MW(), by = new Float64Array(REG.length);
    let n = 0;
    for (let v = 0; v < N; v++) {
      if (!all[v] || here[v] || (lm && !lm[v])) continue;
      const a = mw ? mw[M.MP[v]] : CA.dotInW(M, v, st.win) ? 1 : 0;
      if (!a) continue;
      n += a; by[M.REGOF[M.C[v]]] += a;
    }
    return { n, top: [...by.keys()].filter((r) => by[r]).sort((p, q) => by[q] - by[p] || p - q).slice(0, 3).map((r) => [r, by[r]]) };
  });
}
function sidesBar(S) {
  if (!TWO) return '';   // one side: nothing to compare
  const r = S.share, m = S.mapShare;
  /* a sources filter that keeps one group: a 100 to 0 bar says nothing, one line names what the filter keeps */
  if (lensOn() && S.mapN && (m === 0 || m === 1)) return E('p', { class: 'small', id: 'fx-sides', text: 'The sources filter keeps ' + lensWords() + '.' });
  /* what the bar and its mark mean, for a screen reader and on hover: the header numbers and the lean sentence carry it on screen */
  const by = AREA.by + ' ' + SIDE_WORDS[0], barWords = by.charAt(0).toUpperCase() + by.slice(1) + ' ' + fmt.pc(r) + ' of these works; the mark is the whole map' + (timeOn() ? ' in the same time range' : '') + ', ' + fmt.pc(m) + ' ' + by;
  return E('div', { class: 'fx-sides', id: 'fx-sides' },
    E('div', { class: 'rw' }, E('span', null, E('b', { text: SIDE_NAME[0] + ' ' + fmt.pc(r) }), ' ', E('span', { class: 'mono', text: fmtW(S.r) })), E('span', null, E('b', { text: SIDE_NAME[1] + ' ' + fmt.pc(1 - r) }), ' ', E('span', { class: 'mono', text: fmtW(S.b) }))),
    E('div', { class: 'fx-bar', role: 'img', 'aria-label': barWords, title: barWords },
      E('span', { style: { width: (100 * r).toFixed(2) + '%', background: COL.side[0] } }), E('span', { style: { flex: '1', background: COL.side[1] } }), E('i', { style: { left: (100 * m).toFixed(2) + '%' } })));
}
function trail() {
  const f = st.focus, sep = () => E('span', { 'aria-hidden': 'true', text: '›' }), crumbs = [];
  crumbs.push(isEmpty(f) ? E('span', { class: 'now', text: 'Map' }) : E('button', { type: 'button', text: 'Map', title: 'Back to the whole map (a new step)', onclick: () => commit({ where: null, what: null }, {}) }));
  if (f.where) crumbs.push(sep(), f.what ? E('button', { type: 'button', text: whereName(f.where, 20), title: 'Back to all of ' + whereName(f.where, 20), onclick: () => setWhat(null) }) : E('span', { class: 'now', text: whereName(f.where, 26) }));
  if (f.what) crumbs.push(sep(), E('span', { class: 'now', text: whatName(f.what, 24) }));
  /* Back and Forward live in the bar (board 43: one of each); the crumbs only when there is a step to drop (a where
     and a what), else the title says it all */
  if (!(f.where && f.what)) return null;
  return E('div', { class: 'fx-trail' }, E('nav', { class: 'fx-crumbs', 'aria-label': 'The focus' }, crumbs));
}
const KIND = { r: 'Region', c: 'Place', b: 'Box', n: 'A work and its ' + NEIGH_K + ' nearest', s: 'Works around a phrase' };
/* what kind of focus this is, in sentence case; a time range is not repeated here (its chip and the count line say it) */
function kicker(f) {
  const wh = f.where, wt = f.what;
  if (isEmpty(f)) return 'The whole map';
  const whatK = wt ? (wt.k === 'e' ? cap1(kindWord(gNodeOf(f) || {})) : wt.k === 'k' ? 'Theme' : wt.k === 'x' ? (wt.cmp ? 'Asked' : 'Set') : wt.cmp ? 'Compass term' : 'Phrase') : '';
  if (wh && wt) return (wh.k === 'b' ? 'Box' : wh.k === 'n' ? 'Near a work' : wh.k === 'r' ? 'Region' : 'Place') + ' and ' + (whatK === 'Phrase' || whatK === 'Compass term' ? 'phrase' : whatK.toLowerCase());
  return wh ? KIND[wh.k] : whatK;   // how the focus was made stays in the trace (atlasWhy), not on the page
}
function countLine(f, S) {
  const wh = f.where, wt = f.what, win = timeOn(), lw = lensWords(), b = (x) => E('b', { text: fmtW(x) });
  const unit = (x) => (x === 1 ? ' work' : ' works'), inWin = win ? (TM.tm === 'decay' ? ', newer weighs more' : ' in ' + winShort(st.win)) : '';
  const kids = [b(S.n), unit(S.n) + inWin];
  if (isEmpty(f)) { if (!win) kids.push(', ' + winText([0, LASTM])); }
  else if (win && S.nAll) kids.push(' (of ' + int(S.nAll) + ')');
  else if (wh && wt) kids.push(wh.k === 'b' ? ' (the box holds ' + fmtW(fCount({ where: wh, what: null }).n) + ')' : ' (of ' + fmtW(fCount({ where: null, what: wt }).n) + ' on the whole map)');
  else kids.push(' · ' + fmt.one(100 * S.n / Math.max(1, S.mapN)) + '% of the map');
  if (lw) kids.push(', ' + lw);
  return E('p', { class: 'fx-count', id: 'fx-count' }, ...kids, ' ', wTag());
}
/* a spot's line: how many of the phrase's works are here, and the other spots to hop to (biggest first) */
function spotLine(wh) {
  const os = otherSpots(wh), all = fCount({ where: null, what: { k: 'p', t: wh.t } }).nAll, here = fCount({ where: wh, what: null }).nAll;   // both over all months, under the sources filter
  const chip = (j) => { const o = spotWhere(j), c = spotCluster(j); return E('button', { class: 'chip', type: 'button', dataset: { j: String(j) }, title: 'Open the works around the phrase there: ' + int(o.ids.length) + (o.ids.length === 1 ? ' work' : ' works') + (c >= 0 ? ', most in ' + clusterName(c) : ''), onclick: () => openSpot(j, 'spot') }, 'near ' + CA.clip(spotPlace(j), 34), E('b', { text: int(o.ids.length) })); };
  return E('div', { class: 'fx-spots', id: 'fx-spots' },
    E('p', { class: 'small', text: int(here) + ' of the ' + int(all) + (all === 1 ? ' work that says “' : ' works that say “') + phDisp(wh.t) + '” ' + (here === 1 ? 'is' : 'are') + ' here.' + (os.length ? ' It also comes up near:' : '') }),
    os.length ? E('div', { class: 'chips' }, os.map(chip)) : null);
}
function findingParts(f, S) {
  const wh = f.where, wt = f.what, out = [], acts = [];
  const btn = (text, id, fn, on) => E('button', { class: 'btn', type: 'button', id, text, 'aria-pressed': on ? 'true' : null, onclick: fn });
  if (!S.n) out.push('No works here' + (timeOn() && !weighted() ? ' in ' + timeLabel() : '') + (lensOn() ? ' from ' + srcWords() : '') + '.');
  if (wh && wt && S.nAll) {
    const el = elsewhere(f), q = said(wt, 30), say = wt.k === 'e' ? 'name ' : 'say ';
    if (wh.k === 'b') out.push(fmtW(S.n) + ' of the box’s ' + fmtW(fCount({ where: wh, what: null }).n) + ' works ' + say + q + '; ' + fmtW(el.n) + ' more ' + say + 'it elsewhere.');
    else if (el.n) out.push(fmtW(el.n) + ' more ' + say + q + ' elsewhere (' + el.top.map(([r, n]) => CA.clip(REG[r].name, 17) + ' ' + fmtW(n)).join(', ') + ').');
    else out.push('No other work ' + say.slice(0, -1) + 's ' + q + (filtWords() ? ' with ' + filtWords() : '') + '.');
  }
  if (timeOn() && !weighted() && !isEmpty(f) && S.nAll) out.push(int(S.n) + ' of the ' + int(S.nAll) + ' appeared in ' + winText(st.win) + '.');
  if (!isEmpty(f) && !(lensOn() && (S.mapShare === 0 || S.mapShare === 1))) out.push(leanText(S));
  if (wh && wh.k === 'b' && !wt && !lensOn() && TM.f === 'on') out.push(...boxFindingSents(wh.B));
  if (wh && wt) {
    acts.push(btn('Whole map (' + fmtW(fCount({ where: null, what: wt }).n) + ')', 'fx-wholemap', () => setWhere(null)));
    acts.push(btn((wh.k === 'b' ? 'Whole box' : wh.k === 'n' ? 'All ' + (NEIGH_K + 1) : 'All of ' + whereName(wh, 18)) + ' (' + fmtW(fCount({ where: wh, what: null }).n) + ')', 'fx-wholewhere', () => setWhat(null)));
  }
  if (st.offer && !wh && wt && fCount({ where: st.offer, what: wt }).n > 0) acts.push(btn('Only in ' + whereName(st.offer, 22) + ' (' + fmtW(fCount({ where: st.offer, what: wt }).n) + ')', 'fx-onlyin', onlyIn, true));
  if (wh && wh.k === 's' && !wt) acts.push(btn('Every work that says it (' + fmtW(fCount({ where: null, what: { k: 'p', t: wh.t } }).n) + ')', 'fx-allsay', () => commit({ where: null, what: { k: 'p', t: wh.t, how: 'panel' } }, {})));
  if (wh) acts.push(btn('Zoom into it', 'fx-zoom', () => flyToWhere(wh)));
  return { out: out.filter(Boolean), acts };
}
/* the box finding (by code, no model), for a box with no what and no sources filter */
function boxFindingSents(B) {
  const S = remember('bstats|' + B.join(',') + '|' + wkey(), () => CA.boxStats(M, B, st.win, MW()));
  const terms = remember('terms|' + B.join(',') + '|' + wkey(), () => CA.distinctPhrases(M, S.works, st.win, { prior: MT.cells.prior, minIn: MT.cells.min_in, z: MT.cells.z, k: 10 }, MW()));
  const F = remember('find|' + B.join(',') + '|' + wkey(), () => CA.boxFinding(M, S, B, st.win, MW(), terms));
  const x = (r) => (r >= 10 ? r.toFixed(0) : r.toFixed(1)), out = [], cap = (s) => (/^arXiv/.test(s) ? s : s.charAt(0).toUpperCase() + s.slice(1));
  if (S.nItems === 0) return out;
  if (F.over && F.over.ratio >= 1.25) out.push(cap(SUNIT[F.over.j]) + ' are ' + x(F.over.ratio) + ' times as common here as across the map' + (F.under && F.under.ratio <= 0.8 ? ', ' + SUNIT[F.under.j] + ' ' + x(1 / F.under.ratio) + ' times less.' : '.'));
  const y = F.yr, r = y.s25 ? y.s26 / y.s25 : 0;
  if (y.s25 && y.s26) out.push(r >= 1.1 ? 'Its share of the map rose from ' + fmt.pct(y.s25) + ' in ' + y.y1 + ' to ' + fmt.pct(y.s26) + ' in ' + y.y2 + '.' : r <= 1 / 1.1 ? 'Its share of the map fell from ' + fmt.pct(y.s25) + ' in ' + y.y1 + ' to ' + fmt.pct(y.s26) + ' in ' + y.y2 + '.' : 'Its share of the map held at about ' + fmt.pct(y.s26) + ' from ' + y.y1 + ' to ' + y.y2 + '.');
  if (F.bridge) out.push('It shares “' + phDisp(F.bridge.t) + '” with ' + REG[F.bridge.r].name + ', which holds ' + fmtW(F.bridge.n) + ' of the phrase’s ' + fmtW(F.bridge.tot) + ' works outside the box.');
  return out;
}
function askBox() {
  const a = st.ask, place = whereName(a.where, 26), q = '“' + whatName(a.what, 30) + '”';
  return E('div', { class: 'fx-ask', id: 'fx-ask', role: 'group', 'aria-label': 'A question, asked once' },
    E('span', null, 'You found ', E('b', { text: q }), ' while ', E('b', { text: place }), ' is open. Keep it to the place, or look at it on the whole map? Your answer holds for this session.'),
    E('div', { class: 'btns' },
      E('button', { class: 'btn', type: 'button', id: 'fx-ask-narrow', text: 'In ' + CA.clip(place, 22) + ' (' + fmtW(fCount({ where: a.where, what: a.what }).n) + ')', onclick: () => answerAsk('narrow') }),
      E('button', { class: 'btn', type: 'button', id: 'fx-ask-replace', text: 'Whole map (' + fmtW(fCount({ where: null, what: a.what }).n) + ')', onclick: () => answerAsk('replace') })));
}
function phrasesOf(f, k) {
  return remember('fph|' + focusKey(f) + '|' + lensKey() + '|' + wkey() + '|' + k, () => {
    const works = fWorks(f, false), skip = f.what && f.what.k === 'p' ? f.what.t : -1;
    if (!works.length) return [];
    return CA.distinctPhrases(M, works, st.win, { prior: MT.cells.prior, minIn: MT.cells.min_in, z: MT.cells.z, k: k + 1 }, MW()).filter((p) => p.t !== skip).slice(0, k);
  });
}
/* nothing open: the Focus tab tells the view and follows it as the map moves, as the crumb does (9 Dec 2026:
   it refreshes with the area in view, in the same layout as a place). Zoomed out (under the crumb's VIEW_K)
   the view is the whole map and its parts are the regions; zoomed in, the works in view and the places they belong
   to. Nothing here is ranked by views, citations or points (the long tail is not cut to its top): a place is listed by
   how many of the works in view it holds, its work is the one in view nearest the place's middle on the map, and the
   works start at the middle of the screen */
const VIEW_K = 1.8, VIEW_PLACES = 6;
const viewF = () => { const v = st.view; return v && v.k >= VIEW_K ? { where: { k: 'b', B: visRect(v).map((x) => Math.round(x * 1e4) / 1e4) }, what: null } : { where: null, what: null }; };
/* each place's and each region's middle on the map: the mean of its works */
const placeMid = (() => { let o = null; return (reg) => {
  if (!o) { const a = (n) => ({ x: new Float64Array(n), y: new Float64Array(n), n: new Float64Array(n) }); o = [a(CL.length), a(REG.length)];
    for (let i = 0; i < N; i++) { const c = M.C[i]; if (c < 0) continue; for (const [P, g] of [[o[0], c], [o[1], M.REGOF[c]]]) { P.x[g] += M.X[i]; P.y[g] += M.Y[i]; P.n[g]++; } }
    for (const P of o) for (let g = 0; g < P.n.length; g++) if (P.n[g]) { P.x[g] /= P.n[g]; P.y[g] /= P.n[g]; } }
  return o[reg ? 1 : 0]; }; })();
let viewKey = '', viewT = 0;
/* the map moved: once it rests 250 ms, the Focus tab says the new view (only while it shows the view) */
function viewSoon() {
  if (HOOK.view) HOOK.view();
  if (st.tab !== 'focus' || !isEmpty(st.focus) || (!phone() && !st.panel) || compassStatus() || st.ask) return;
  if (focusKey(viewF()) === viewKey) return;
  clearTimeout(viewT);
  viewT = setTimeout(() => { viewT = 0; if (st.tab === 'focus' && isEmpty(st.focus) && focusKey(viewF()) !== viewKey) renderPanel(false); }, 250);
}
function viewParts(f) {
  const v = st.view, whole = !f.where, S = fCount(f), works = countedWorks(f), mid = placeMid(whole), secs = [];
  viewKey = focusKey(f);
  const by = new Map();
  for (const i of works) { const c = M.C[i]; if (c < 0) continue; const g = whole ? M.REGOF[c] : c; let o = by.get(g); if (!o) by.set(g, (o = { g, n: 0, best: -1, d: Infinity })); o.n++;
    const d = Math.hypot(M.X[i] - mid.x[g], M.Y[i] - mid.y[g]); if (d < o.d) { o.d = d; o.best = i; } }
  const groups = [...by.values()].sort((a, b) => b.n - a.n || a.g - b.g), shownG = whole ? groups : groups.slice(0, VIEW_PLACES);
  const o = whole ? -1 : ownerAtWorld(v.cx, v.cy);
  const head = E('section', { class: 'sec', id: 'fx-head' },
    E('p', { class: 'fx-kick', id: 'fx-kick', text: whole ? 'Nothing open' : 'In view' }),
    E('h2', { class: 'fx-title', id: 'fx-title', text: whole ? 'The whole map' : o >= 0 ? CL[o].name : 'Open sea' }),
    !whole && o >= 0 ? E('p', { class: 'small fx-where', id: 'fx-where' }, 'At the middle of the screen, in ', E('button', { type: 'button', class: 'linkish', text: REG[CL[o].region].name, onclick: () => openPlace('r', CL[o].region, 'panel') }), '. It changes as you move the map.') : null);
  secs.push(head);
  const unit = (x) => (x === 1 ? ' work' : ' works');
  const stats = E('section', { class: 'sec', id: 'fx-stats' },
    E('p', { class: 'fx-count', id: 'fx-count' }, E('b', { text: fmtW(S.n) }), unit(S.n) + (whole ? '' : ' in view') + (timeOn() ? ' in ' + winShort(st.win) : whole ? ', ' + winText([0, LASTM]) : '') + (whole ? '' : ' · ' + fmt.one(100 * S.n / Math.max(1, S.mapN)) + '% of the map') + (lensWords() ? ', ' + lensWords() : '')),
    sidesBar(S));
  const lean = whole ? '' : leanText(S);
  if (lean) stats.append(E('div', { class: 'fx-find', id: 'fx-find' }, E('span', { text: lean })));
  secs.push(stats);
  if (shownG.length) secs.push(E('section', { class: 'sec picks', id: 'fx-view-places' },
    E('h3', null, whole ? 'Regions' : 'Places in view', E('span', { class: 'mono sub', text: whole ? '' : groups.length > shownG.length ? ' the ' + shownG.length + ' with most works in view, of ' + groups.length : '' })),
    E('ul', { class: 'items', id: 'fx-view-list' }, shownG.map((G) => E('li', { class: 'item pick view-place', dataset: { id: M.ID[G.best] } },
      E('button', { type: 'button', class: 'vp-name', title: 'Open ' + (whole ? 'the region' : 'the place'), onclick: () => openPlace(whole ? 'r' : 'c', G.g, 'panel') }, E('span', { text: whole ? REG[G.g].name : CL[G.g].name }), E('span', { class: 'mono sub', text: ' ' + fmtW(G.n) + (whole ? '' : ' in view') })),
      E('span', { class: 'side-dot', style: { background: COL.side[sideOf(G.best)] }, title: SIDE_NAME[sideOf(G.best)] }),
      titleLink(G.best, null, titleOf(G.best)),
      E('div', { class: 'pick-why', text: [D.sources[IT.s[G.best]] || '', fmt.day(M.DT[G.best]), signalText(G.best)].filter(Boolean).join(' · ') })))),
    E('p', { class: 'small', text: (whole ? 'Each region with the work nearest its middle on the map; the most works first.' : 'Each place with the work in view nearest its middle on the map; the most works in view first.') + ' ' + (touchy() ? 'Tap' : 'Click') + ' a name to open it.' })));
  if (!whole) {
    const ph = phrasesOf(f, 6);
    if (ph.length) secs.push(E('section', { class: 'sec', id: 'fx-phrases' }, E('h3', { text: 'Phrases that set it apart' }),
      E('div', { class: 'chips', id: 'fx-ph' }, ph.map((p) => E('button', { class: 'chip', type: 'button', title: 'In ' + fmtW(p.c) + ' of the works in view. ' + (touchy() ? 'Tap' : 'Click') + ' to open this phrase.', onclick: () => setWhat({ k: 'p', t: p.t, how: 'panel' }) }, phDisp(p.t), E('span', { class: 'mono sub', text: ' ' + p.c })))),
      E('p', { class: 'small', text: 'Phrases far more common in the works in view than in the others. The number is how many of them use it.' })));
    const near = works.slice().sort((a, b) => Math.hypot(M.X[a] - v.cx, M.Y[a] - v.cy) - Math.hypot(M.X[b] - v.cx, M.Y[b] - v.cy)), shown = st.open.fx || 8;
    if (near.length) secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('h3', null, 'Works in view, from the middle of the screen out', E('span', { class: 'mono sub', text: fmtW(near.length) })),
      E('ul', { class: 'items', id: 'fx-items' }, near.slice(0, shown).map((i) => itemRow(i))),
      near.length > shown ? E('button', { class: 'btn more', type: 'button', id: 'fx-more', text: near.length - shown <= 12 ? 'Show the last ' + int(near.length - shown) : 'Show 12 more of ' + int(near.length - shown), onclick: () => { st.open.fx = shown + 12; renderPanel(true); } }) : null));
  }
  const cited = citedSection(works); if (cited) secs.push(cited);
  secs.push(E('section', { class: 'sec' }, E('p', { class: 'small', text: touchy() ? 'Tap a place, a word or a dot to open it here.' : 'Click a place, a word or a dot, find a phrase, or draw a box (Shift and drag) to open it here.' })));
  return secs;
}
function renderFocus() {
  const f = st.focus, S = fStats(), wh = f.where, secs = [];
  const status = compassStatus();
  /* the start (entry.js): e, a or c in place of the whole map's panel, unless the compass or a question is speaking, or
     a sources filter is on (then the whole map shows its picks from those sources) */
  if (isEmpty(f) && !status && !st.ask) {
    const vf = viewF();
    if (!vf.where && PK && st.entry !== 'b' && !lensOn()) { viewKey = focusKey(vf); return entryParts(); }
    if (vf.where || !lensOn()) return viewParts(vf);   // under a sources filter the whole map keeps its picks
  }
  const head = E('section', { class: 'sec', id: 'fx-head' });
  if (status) head.append(...[].concat(status));
  if (st.ask) head.append(askBox());
  head.append(...[trail()].filter(Boolean), E('p', { class: 'fx-kick', id: 'fx-kick', text: kicker(f) }), E('h2', { class: 'fx-title', id: 'fx-title', text: focusTitle(f) + (wh && wh.k === 's' && !f.what ? ': ' + fmtW(S.n) + (S.n === 1 ? ' work' : ' works') : '') }));
  if (wh && (wh.k === 'r' || wh.k === 'c')) head.append(E('p', { class: 'fx-headrow' }, f.what ? null : copyButton('fx-copy', 'Copy link', () => placeUrl(wh.k, wh.id))));
  secs.push(head);
  /* the picks first, above the fold, before any count; then the numbers */
  const picks = isEmpty(f) && !lensOn() ? null : picksSection(f);   // under a sources filter the whole map has picks too
  if (picks) secs.push(picks);
  const links = connectedSection(f), inPlaces = placesOfSection(f);   // a map with a graph (graph.js)
  const stats = picks ? E('section', { class: 'sec', id: 'fx-stats' }) : head;
  if (wh && wh.k === 's') stats.append(spotLine(wh));
  if (wh && wh.k === 'n') stats.append(E('ul', { class: 'items' }, itemRow(wh.i)), E('p', { class: 'sub', text: 'The work and its ' + NEIGH_K + ' nearest works on the map.' }));
  stats.append(countLine(f, S), sidesBar(S));
  const F = findingParts(f, S);
  if (F.out.length) stats.append(E('div', { class: 'fx-find', id: 'fx-find' }, F.out.map((t) => E('span', { text: t }))));
  if (F.acts.length) stats.append(E('div', { class: 'fx-acts' }, F.acts));
  if (isEmpty(f) && !lensOn()) stats.append(E('p', { class: 'small', text: touchy() ? 'Tap a place, a word or a dot to see it here.' : 'Click a place, a word or a dot, find a phrase, or draw a box (Shift and drag). The panel then shows that one focus, in this same layout.' }));
  if (picks && links) secs.push(links);
  if (stats !== head) secs.push(stats);
  if (!picks && links) secs.push(links);
  if (inPlaces) secs.push(inPlaces);
  if (!isEmpty(f)) { const cited = citedSection(countedWorks(f)); if (cited) secs.push(cited); }
  if (f.what && f.what.cmp && cx.on && cx.res) secs.push(ringsSection());
  if (!isEmpty(f) && !links) {   // beside what it is connected to, a second list of phrases says the same thing again
    const ph = phrasesOf(f, 6);
    secs.push(E('section', { class: 'sec', id: 'fx-phrases' }, E('h3', { text: 'Phrases that set it apart' }),
      ph.length ? E('div', { class: 'chips', id: 'fx-ph' }, ph.map((p) => E('button', { class: 'chip', type: 'button', title: 'In ' + fmtW(p.c) + ' of these works. ' + (touchy() ? 'Tap' : 'Click') + ' to narrow to this phrase.', onclick: () => setWhat({ k: 'p', t: p.t, how: 'panel' }) }, phDisp(p.t), E('b', { text: fmtW(p.c) })))) : E('p', { class: 'empty', text: 'No phrase stands out here.' }),
      E('p', { class: 'small', text: 'Phrases far more common in these works than in the others' + (timeOn() && !weighted() ? ' of this time range' : '') + (f.what && f.what.k === 'p' ? '; the phrase itself is left out' : '') + '. The number is how many of these works use it.' })));
  }
  if (wh && (wh.k === 'r' || wh.k === 'c')) { const g = wh.k === 'r' ? REG[wh.id] : CL[wh.id]; if (g.line) secs.push(E('section', { class: 'sec' }, E('p', { class: 'small', text: g.line }))); }
  const works = panelWorks(f), shown = st.open.fx || 8;
  /* with picks, the long list waits behind one button */
  if (!works.length) secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('p', { class: 'empty', text: 'No works to list' + (filtWords() ? ' with ' + filtWords() : '') + '.' })));   // no "All 0 works" button
  else if (picks && !st.open.all) secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('button', { class: 'btn more', type: 'button', id: 'fx-all', text: 'All ' + fmtW(works.length) + (works.length === 1 ? ' work' : ' works') + ', ' + AREA.sorted, onclick: () => { st.open.all = true; renderPanel(true); } })));
  else secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('h3', null, 'Works, ' + AREA.sorted, E('span', { class: 'mono sub', text: fmtW(works.length) })),
    E('p', { class: 'small', text: AREA.rank_note + ' ' + (timeOn() ? winText(st.win) + '.' : 'All months.') }),
    E('ul', { class: 'items', id: 'fx-items' }, works.slice(0, shown).map((i) => itemRow(i))),
    works.length > shown ? E('button', { class: 'btn more', type: 'button', id: 'fx-more', text: works.length - shown <= 12 ? 'Show the last ' + int(works.length - shown) : 'Show 12 more of ' + int(works.length - shown), onclick: () => { st.open.fx = shown + 12; renderPanel(true); } }) : null));
  if (isEmpty(f) && COMPASS) secs.push(E('section', { class: 'sec' }, E('p', { class: 'eyebrow', text: 'Or ask the Jev compass' }),
    E('p', { class: 'small', text: 'Type in the find field (' + FIND_KEY + '): a phrase opens the compass on it, its rings show here and on the map. ' + liveLine() }),
    E('div', { class: 'cmp-ex' }, CMP_EX.map((q) => E('button', { type: 'button', class: 'cmp-link', text: q, onclick: () => askCompass(q) })))));
  return secs;
}
/* the About tab: the start (entry.js: what this is, how to use it, three works to open), then, each closed until it
   is asked for so the start stays one screen: what is on the map, how it is made, what it cannot show, the Method
   page, the code, the licences and the maker, then keys and the Lens credit. The history of the names stays on the
   Method page. */
const aboutOpen = {};   // the parts a visitor opened: the panel is built again on every change, and they stay open
function showAbout(id) {   // a link to one part: the tab, that part open, its heading at the top
  if (st.sheetMin) setSheet(1);   // a phone: the visitor asked for this part by a link, so a lowered sheet comes up to show it (as for a tab's own tap)
  aboutOpen[id] = true; setTab('about');
  const h = $(id), s = h && h.closest('.sec');
  if (s) scrollEl.scrollTop += s.getBoundingClientRect().top - scrollEl.getBoundingClientRect().top;
}
/*{maker*/const CODE_PAGE = 'https://github.com/kuniiii/discourse-atlas';/*maker}*/
const FIND_KEY = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent) ? '⌘K' : 'Ctrl+K';   // the same test as the find bar's key hint (main.js)
function aboutParts() {
  const P = (...k) => E('p', null, ...k);
  const sec = (id, h, ...kids) => {
    const d = E('details', { class: 'sec about', open: !!aboutOpen[id] }, E('summary', null, E('h3', { id, text: h })), E('div', { class: 'about-body' }, ...kids));
    d.addEventListener('toggle', () => { aboutOpen[id] = d.open; });
    return d;
  };
  const phAvg = (j) => { let n = 0, k = 0; for (let i = 0; i < N; i++) if (M.STR[i] === j) { n++; k += M.off[i + 1] - M.off[i]; } return k / Math.max(1, n); };
  const out = (href, text, rel) => E('a', { href, target: '_blank', rel: rel || 'noopener', text });
  const kbd = (...ks) => ks.flatMap((k, j) => (k === 'or' ? [' or '] : [E('kbd', { text: k })]));
  /* what the method says, read from the data's own notes (atlas.v1.json meta), so the page cannot drift from the run */
  const num = (re, t, d) => { const m = re.exec(t || ''); return m ? m[1] : d; };
  const dims = num(/UMAP (\d+)D/, MT.clusters, 'more'), nb = num(/n_neighbors (\d+)/, MT.layout, null);
  const model = String(MT.model || '').split('/').pop();
  /* the sources, each as wide as its count: one side's in its colour, then the other's (here the researchers' two, the AI builders' four) */
  const A = AREA.about, srcs = STREAM.map((s, j) => ({ k: s.key, n: (MT.stream_n || [])[j] || 0, name: s.short, side: AREA.kinds[s.kind].side })).filter((x) => x.n)
    .sort((x, y) => x.side - y.side || y.n - x.n);
  const total = srcs.reduce((t, x) => t + x.n, 0);
  const shade = (x) => { const same = srcs.filter((y) => y.side === x.side); return Math.max(0.2, 1 - 0.18 * same.indexOf(x)); };
  const ph = (A.lengths || []).map(([name, j]) => [name, phAvg(j)]), phMax = Math.max(...ph.map((r) => r[1]));
  const glyph = (cls, kids) => E('dt', null, E('span', { class: cls }, ...kids));
  return [
    PK || MT.area ? startParts() : null,
    sec('onmap-h', 'Read the map',
      E('dl', { class: 'marks' },
        glyph('g-dots', [E('i', { class: TWO ? 'g-b' : 'g-r' }), E('i', { class: 'g-r' }), E('i', { class: TWO ? 'g-b' : 'g-r' })]), E('dd', null, E('b', { text: 'A dot' }), A.dot),
        glyph('g-ph', [SAMPLE]), E('dd', null, E('b', { text: 'A phrase' }), ' from the works’ text, set where its works crowd. More come up as you zoom in.'),
        glyph('g-reg', ['REGION']), E('dd', null, E('b', { text: 'A region' }), ', ', String(REG.length), ' in all, holds works with related text. Zoom in for its ', String(CL.length), ' places.'),
        E('dt', null, E('span', { class: 'g-fog' })), E('dd', null, E('b', { text: 'Fog' }), ' is where works are dense.'), BUILD.graph ? [E('dt', null, E('span', { class: 'g-line' })), E('dd', null, E('b', { text: 'Lines' }), ' come with a picked dot or phrase: to the works it cites, the works that cite it, or what it is named with.')] : null)),
    sec('how-h', 'How it is made',
      E('ol', { class: 'steps' },
        E('li', null, E('span', null, E('b', { text: 'Gather' }), ' ' + int(total) + ' records from ' + A.sources + '.',
          E('span', { class: 'srcbar', 'aria-hidden': 'true' }, srcs.map((x) => E('i', { style: { flexGrow: String(x.n), background: COL.side[x.side], opacity: String(shade(x)) } }))),
          E('span', { class: 'srcleg' }, srcs.map((x) => E('span', null, E('b', { text: int(x.n) }), ' ' + x.name))),
          MT.twins_n ? E('span', { class: 'm', text: int(MT.twins_n || 0) + ' papers and their preprints count once: ' + int(MT.works) + ' dots.' }) : null)),
        E('li', null, E('span', null, E('b', { text: 'Read' }), A.read, E('code', { text: model }), '.')),
        E('li', null, E('span', null, E('b', { text: 'Place' }), ' the works in two dimensions with UMAP' + (nb ? ' (cosine distance, ' + nb + ' neighbours)' : '') + '.')),
        E('li', null, E('span', null, E('b', { text: 'Group' }), ' them with Ward clustering in ' + dims + ' UMAP dimensions, cut at ' + REG.length + ' regions and ' + CL.length + ' places.')),
        E('li', null, E('span', null, E('b', { text: 'Find phrases' }), A.phrases))),
      METHOD_PAGE ? P('Every step in detail, with the numbers behind it: ', E('a', { href: METHOD_PAGE, text: 'the Methodology page' }), '.') : null),
    sec('about-h', 'What it cannot show',
      E('div', { class: 'cav' },
        E('p', null, E('b', { text: 'Exact borders.' }), ' ' + int(MT.works - MT.inside_total) + ' of ' + int(MT.works) + ' dots sit outside their own place’s outline. Places are found in ' + dims + ' dimensions and the map has 2.'),
        ph.length ? E('div', null, E('p', null, E('b', { text: 'Sources of different length.' }), A.lengths_why),
          E('div', { class: 'bars' }, ph.flatMap(([name, v]) => [E('span', { text: name }), E('i', { style: { width: (100 * v / phMax).toFixed(1) + '%' } }), E('b', { text: fmt.one(v) })]))) : null,
        E('p', null, E('b', { text: 'Time in the words.' }), ' The words are placed using all months. A time range changes the dots and the counts, not the words.'),
        A.said ? E('p', null, E('b', { text: A.said[0] }), A.said[1]) : null)),
    touchy() ? sec('keys-h', 'Gestures',
      E('div', { class: 'keys2' },
        E('span', { text: 'Pan' }), E('span', { class: 'k' }, ...kbd('Drag')), E('span', { text: 'Zoom' }), E('span', { class: 'k' }, ...kbd('Pinch')),
        E('span', { text: 'Pin a work' }), E('span', { class: 'k' }, ...kbd('Tap')), E('span', { text: 'Let it go' }), E('span', { class: 'k' }, ...kbd('Tap'), ' the open map'),
        E('span', { text: 'Lens' }), E('span', { class: 'k' }, ...kbd('Hold'))),
      lensCredit())
    : sec('keys-h', 'Keys and gestures',
      E('div', { class: 'keys2' },
        E('span', { class: 'h', text: 'Move' }),
        E('span', { text: 'Pan' }), E('span', { class: 'k' }, ...kbd('Drag', 'or', '←', '→')),
        E('span', { text: 'Zoom' }), E('span', { class: 'k' }, ...kbd('Scroll', 'or', '+', '−')),
        E('span', { text: 'Fit the map' }), E('span', { class: 'k' }, ...kbd('0')),
        E('span', { class: 'h', text: 'Look' }),
        E('span', { text: 'Pin a work' }), E('span', { class: 'k' }, ...kbd('Click')),
        E('span', { text: 'Lens' }), E('span', { class: 'k' }, ...kbd('L')),
        E('span', { text: 'Resize the lens' }), E('span', { class: 'k' }, ...kbd('Shift', 'Scroll')),
        E('span', { text: 'A box' }), E('span', { class: 'k' }, ...kbd('Shift', 'Drag', 'or', 'B')),
        E('span', { text: 'Find' }), E('span', { class: 'k' }, ...kbd(...FIND_KEY.split('+').map((k) => (k === 'Ctrl' ? 'Ctrl' : k)))),
        E('span', { text: 'Back out one step' }), E('span', { class: 'k' }, ...kbd('Esc')),
        ...(AREA.preview ? [E('span', { text: 'The next in view, when one is kept' }), E('span', { class: 'k' }, ...kbd('←', '→'))] : []),
        E('span', { class: 'h', text: 'Time' }),
        E('span', { text: 'Step the range' }), E('span', { class: 'k' }, ...kbd(',', '.')),
        E('span', { text: 'Play' }), E('span', { class: 'k' }, ...kbd('P'))),
      lensCredit()),
    /*{maker*/!AREA.maker ? null : sec('method-h', 'Code, data and contact',
      E('p', { id: 'about-maker' }, 'Made by ', out('https://peterkun.com', 'Peter Kun', 'author noopener'), ' and his agent buddies.'),
      E('dl', { class: 'kv' },
        E('dt', { text: 'Code' }), E('dd', { id: 'about-code' }, 'Apache 2.0, ', out(CODE_PAGE, 'github.com/kuniiii/discourse-atlas')),
        E('dt', { text: 'Data' }), E('dd', { id: 'about-lic' }, 'CC BY-NC 4.0', METHOD_PAGE ? [' (', E('a', { href: METHOD_PAGE + '#rights', text: 'what that allows' }), ')'] : null),
        METHOD_PAGE && PLACE_PAGES ? [E('dt', { text: 'As text' }), E('dd', null, E('a', { href: 'p/', text: 'Every place, as plain pages of links' }))] : null,   // only a public build with p/ has both (build_site.py)
        E('dt', { text: 'Contact' }), E('dd', { id: 'about-contact' }, 'Questions, corrections and takedowns: ', E('a', { href: 'mailto:peter@peterkun.com', text: 'peter@peterkun.com' })))),/*maker}*/
  ].filter(Boolean);
}
/* the Lens's sources, under the keys that open it */
function lensCredit() {
  const out = (href, text) => E('a', { href, target: '_blank', rel: 'noopener', text });
  return E('p', { id: 'about-lens', class: 'small' }, 'The Lens lists the works nearest its centre, as many as fit, and rings their dots. It follows ', out('https://www.cond.org/guess/', 'GUESS'), ' by Eytan Adar and ',
    out('https://www.cs.umd.edu/projects/hcil/excentric/', 'Excentric Labeling'), ' by Jean-Daniel Fekete and Catherine Plaisant (CHI 1999).');
}
