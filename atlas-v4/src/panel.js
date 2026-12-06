/* panel.js: the panel island (a bottom sheet on a phone): tabs Focus, About and Filters (the sources list), and Compass in a build that has it. The Focus tab is one template
   for any focus: the trail with Back and Forward, how it was made, the sentence, the count, Research and Builders with a
   mark for the whole map, the finding by code, its buttons, the compass's rings when the what came from the compass,
   the phrases that set it apart, and its works ranked within their own group.
   Exports: renderPanel, setTab, paintTabs, setPanelOpen, setSheet, sheetMark, relayout, timeOn, timeLabel, winShort, lensWords, showAbout. */
const panelEl = $('panel'), scrollEl = $('scroll');
function setTab(t, quiet) {
  t = ['focus', 'about', 'sources'].concat(COMPASS ? ['compass'] : []).includes(t) ? t : 'focus';
  st.tab = t;
  for (const b of document.querySelectorAll('.tab')) b.setAttribute('aria-selected', String(b.dataset.tab === t));
  if (!quiet) { if (!st.panel) setPanelOpen(true); renderPanel(); scheduleHash(); }
}
/* a phone: a tap on a tab while the sheet stands at its lowest stop brings it up. Only the visitor's own tap on the
   sheet does that: a tab that changes for another reason (a focus opened on the map, a question asked) leaves the sheet where it is */
for (const b of document.querySelectorAll('.tab')) b.addEventListener('click', () => { if (st.sheetMin) setSheet(1); setTab(b.dataset.tab); scrollEl.scrollTop = 0; });
function paintTabs() { $('tab-focus-n').textContent = isEmpty(st.focus) ? '' : fmtW(fStats().n); }
function renderPanel(keepScroll) {
  const scroll = scrollEl.scrollTop, parts = [];
  paintTabs();
  if (st.tab === 'compass') parts.push(renderCompass());
  else if (st.tab === 'about') parts.push(...aboutParts());
  else if (st.tab === 'sources') parts.push(E('section', { class: 'sec', id: 'src-sec' }, srcListEl('panel')));   // the Filters tab: the sources list
  else parts.push(...renderFocus());
  if (phone()) {
    /* a phone: a time range that is on is named first, in the strip's short words, with the same quiet button that lifts
       it (the strip is closed while the sheet is up); and the sheet ends with the links the bar has no room for, and the maker line */
    if (st.tab === 'focus' && timeOn() && TM.tm === 'win') parts.unshift(E('div', { class: 'sec range-line', id: 'range-line' }, E('span', { text: winShort(st.win) }), E('button', { class: 'quiet', type: 'button', id: 'range-all', text: 'All time', onclick: () => { stopPlay(); setWindow([0, LASTM]); } })));
    parts.push(E('div', { class: 'sec sheet-foot', id: 'sheet-foot' },
      PLACE_PAGES ? E('a', { class: 'foot-link', id: 'foot-places', href: 'p/', text: 'Every place, as text' }) : null,
      METHOD_PAGE ? E('a', { class: 'foot-link', id: 'foot-method', href: METHOD_PAGE, text: 'Method' })
        : E('a', { class: 'foot-link', id: 'foot-method', href: '#', text: 'Method', onclick: (ev) => { ev.preventDefault(); showAbout('how-h'); } }),   // a build without the method page: the About tab's part on it
      E('p', { class: 'foot-maker' }, 'Made by ', E('a', { href: 'https://peterkun.com', target: '_blank', rel: 'author noopener', text: 'Peter Kun' }), ' and his agent buddies')));
  }
  scrollEl.replaceChildren(...parts);
  if (keepScroll) scrollEl.scrollTop = scroll;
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
const timeLabel = () => (TM.tm === 'decay' ? 'Recency, ' + TM.hl + ' mo half-life' : TM.tm === 'q' ? qName(Math.floor(st.win[0] / 3)) : timeOn() ? winText(st.win) : 'All time');
const lensWords = () => (lensOn() ? srcWords() + ' only' : '');
/* the filters that are on, in a visitor's words ("this time range and these sources"); '' with none */
const filtWords = () => [timeOn() ? 'this time range' : '', lensOn() ? 'these sources' : ''].filter(Boolean).join(' and ');
const wTag = () => (weighted() ? E('span', { class: 'wtag', title: 'Each work weighs 2^(−age / ' + TM.hl + ' months)', text: 'newer weighs more' }) : null);
const modelTag = () => E('span', { class: 'model-tag', text: 'named by a model' });
/* the lean: within 5 points of the whole map in the same window is "about as common" */
function leanText(S) {
  const r = S.share, m = S.mapShare;
  if (!S.n) return '';
  if (Math.abs(r - m) < 0.05) return 'About as much Research here as on the whole map (' + fmt.pc(r) + ' against ' + fmt.pc(m) + ').';   // kept short: a place's first screen has a word budget (checks/j1.mjs)
  const res = r > m, a = res ? r : 1 - r, b = res ? m : 1 - m;
  return (res ? 'Research leans' : 'Builders lean') + ' here: ' + fmt.pc(a) + ' of these works, against ' + fmt.pc(b) + ' on the whole map.';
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
  const r = S.share, m = S.mapShare;
  /* a sources filter that keeps one group: a 100 to 0 bar says nothing, one line names what the filter keeps */
  if (lensOn() && S.mapN && (m === 0 || m === 1)) return E('p', { class: 'small', id: 'fx-sides', text: 'The sources filter keeps ' + lensWords() + '.' });
  return E('div', { class: 'fx-sides', id: 'fx-sides' },
    E('div', { class: 'rw' }, E('span', null, E('b', { text: 'Research ' + fmt.pc(r) }), ' ', E('span', { class: 'mono', text: fmtW(S.r) })), E('span', null, E('b', { text: 'Builders ' + fmt.pc(1 - r) }), ' ', E('span', { class: 'mono', text: fmtW(S.b) }))),
    E('div', { class: 'fx-bar', role: 'img', 'aria-label': 'Research ' + fmt.pc(r) + ' of these works; the whole map in the same time range ' + fmt.pc(m) + ' Research' },
      E('span', { style: { width: (100 * r).toFixed(2) + '%', background: COL.side[0] } }), E('span', { style: { flex: '1', background: COL.side[1] } }), E('i', { style: { left: (100 * m).toFixed(2) + '%' } })),
    E('span', { class: 'tk', text: 'Mark on the bar: the whole map' + (timeOn() ? ' in the same time range' : '') + ', Research ' + fmt.pc(m) }));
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
const KIND = { r: 'REGION', c: 'PLACE', b: 'BOX', n: 'A WORK AND ITS ' + NEIGH_K + ' NEAREST', s: 'WORKS AROUND A PHRASE' };
function kicker(f) {
  const wh = f.where, wt = f.what, win = timeOn() ? ' · ' + (TM.tm === 'decay' ? 'NEWER WEIGHS MORE' : winShort(st.win).toUpperCase()) : '';
  if (isEmpty(f)) return 'THE WHOLE MAP' + win;
  const whatK = wt ? (wt.k === 'k' ? 'THEME' : wt.k === 'x' ? (wt.cmp ? 'ASKED' : 'SET') : wt.cmp ? 'COMPASS TERM' : 'PHRASE') : '';
  if (wh && wt) return (wh.k === 'b' ? 'BOX' : wh.k === 'n' ? 'NEAR A WORK' : wh.k === 'r' ? 'REGION' : 'PLACE') + ' AND ' + (whatK === 'PHRASE' || whatK === 'COMPASS TERM' ? 'PHRASE' : whatK) + win;
  return (wh ? KIND[wh.k] : whatK) + win;   // how the focus was made stays in the trace (atlasWhy), not on the page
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
/* a spot's line: the phrase in all, the share near where it is printed, and the other spots to hop to (biggest first) */
function spotLine(wh) {
  const os = otherSpots(wh), all = fCount({ where: null, what: { k: 'p', t: wh.t } }).nAll;
  const under = remember('sunder|' + wh.t, () => { const s = new Set(); for (const j of [wh.j, ...os]) for (const v of spotWhere(j).ids) s.add(v); return s.size; });
  const chip = (j) => { const o = spotWhere(j), c = spotCluster(j); return E('button', { class: 'chip', type: 'button', dataset: { j: String(j) }, title: 'Open the works around the phrase there: ' + int(o.ids.length) + (o.ids.length === 1 ? ' work' : ' works') + (c >= 0 ? ', most in ' + clusterName(c) : ''), onclick: () => openSpot(j, 'spot') }, 'near ' + CA.clip(spotPlace(j), 34), E('b', { text: int(o.ids.length) })); };
  return E('div', { class: 'fx-spots', id: 'fx-spots' },
    E('p', { class: 'small', text: 'The works that say “' + phDisp(wh.t) + '” within ' + fmt.one(100 * wh.r) + '% of the map’s width of where the phrase is printed here. ' + int(all) + (all === 1 ? ' work says' : ' works say') + ' it in all. The map prints the phrase ' + (os.length ? (os.length + 1) + ' times' : 'once') + ', and ' + int(under) + ' of those works are near ' + (os.length ? 'one of them.' : 'it.') }),
    E('p', { class: 'small', id: 'fx-spots-n', text: os.length ? 'The phrase is also printed at ' + os.length + (os.length === 1 ? ' other point' : ' other points') + ' on the map (dashed rings):' : 'The phrase is printed nowhere else on the map.' }),
    os.length ? E('div', { class: 'chips' }, os.map(chip)) : null);
}
function findingParts(f, S) {
  const wh = f.where, wt = f.what, out = [], acts = [];
  const btn = (text, id, fn, on) => E('button', { class: 'btn', type: 'button', id, text, 'aria-pressed': on ? 'true' : null, onclick: fn });
  if (!S.n) out.push('No works here' + (timeOn() && !weighted() ? ' in ' + timeLabel() : '') + (lensOn() ? ' from ' + srcWords() : '') + '.');
  if (wh && wt && S.nAll) {
    const el = elsewhere(f), q = '“' + whatName(wt, 30) + '”';
    if (wh.k === 'b') out.push(fmtW(S.n) + ' of the box’s ' + fmtW(fCount({ where: wh, what: null }).n) + ' works say ' + q + '; ' + fmtW(el.n) + ' more say it elsewhere.');
    else if (el.n) out.push(fmtW(el.n) + ' more say ' + q + ' elsewhere (' + el.top.map(([r, n]) => CA.clip(REG[r].name, 17) + ' ' + fmtW(n)).join(', ') + ').');
    else out.push('No other work says ' + q + (filtWords() ? ' with ' + filtWords() : '') + '.');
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
  if (y.s25 && y.s26) out.push(r >= 1.1 ? 'Its share of the map rose from ' + fmt.pct(y.s25) + ' in 2025 to ' + fmt.pct(y.s26) + ' in 2026.' : r <= 1 / 1.1 ? 'Its share of the map fell from ' + fmt.pct(y.s25) + ' in 2025 to ' + fmt.pct(y.s26) + ' in 2026.' : 'Its share of the map held at about ' + fmt.pct(y.s26) + ' from 2025 to 2026.');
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
function renderFocus() {
  const f = st.focus, S = fStats(), wh = f.where, secs = [];
  const status = compassStatus();
  /* the start (entry.js): e, a or c in place of the whole map's panel, unless the compass or a question is speaking, or
     a sources filter is on (then the whole map shows its picks from those sources) */
  if (isEmpty(f) && PK && st.entry !== 'b' && !status && !st.ask && !lensOn()) return entryParts();
  const head = E('section', { class: 'sec', id: 'fx-head' });
  if (status) head.append(...[].concat(status));
  if (st.ask) head.append(askBox());
  head.append(...[trail()].filter(Boolean), E('p', { class: 'fx-kick', id: 'fx-kick', text: kicker(f) }), E('h2', { class: 'fx-title', id: 'fx-title', text: focusTitle(f) + (wh && wh.k === 's' && !f.what ? ': ' + fmtW(S.n) + (S.n === 1 ? ' work' : ' works') : '') }));
  if (wh && (wh.k === 'r' || wh.k === 'c')) head.append(E('p', { class: 'fx-headrow' }, modelTag(), f.what ? null : copyButton('fx-copy', 'Copy link', () => placeUrl(wh.k, wh.id))));
  secs.push(head);
  /* the picks first, above the fold, before any count; then the numbers */
  const picks = isEmpty(f) && !lensOn() ? null : picksSection(f);   // under a sources filter the whole map has picks too
  if (picks) secs.push(picks);
  const stats = picks ? E('section', { class: 'sec', id: 'fx-stats' }) : head;
  if (wh && wh.k === 's') stats.append(spotLine(wh));
  if (wh && wh.k === 'n') stats.append(E('ul', { class: 'items' }, itemRow(wh.i)), E('p', { class: 'sub', text: 'The work and its ' + NEIGH_K + ' nearest works on the map (by distance on the map; a paper and its preprint count once).' }));
  stats.append(countLine(f, S), sidesBar(S));
  const F = findingParts(f, S);
  if (F.out.length) stats.append(E('div', { class: 'fx-find', id: 'fx-find' }, F.out.map((t) => E('span', { text: t }))));
  if (F.acts.length) stats.append(E('div', { class: 'fx-acts' }, F.acts));
  if (isEmpty(f) && !lensOn()) stats.append(E('p', { class: 'small', text: touchy() ? 'Tap a place, a word or a dot to see it here.' : 'Click a place, a word or a dot, find a phrase, or draw a box (Shift and drag). The panel then shows that one focus, in this same layout.' }));
  if (stats !== head) secs.push(stats);
  if (f.what && f.what.cmp && cx.on && cx.res) secs.push(ringsSection());
  if (!isEmpty(f)) {
    const ph = phrasesOf(f, 6);
    secs.push(E('section', { class: 'sec', id: 'fx-phrases' }, E('h3', { text: 'Phrases that set it apart' }),
      ph.length ? E('div', { class: 'chips', id: 'fx-ph' }, ph.map((p) => E('button', { class: 'chip', type: 'button', title: 'In ' + fmtW(p.c) + ' of these works. ' + (touchy() ? 'Tap' : 'Click') + ' to narrow to this phrase.', onclick: () => setWhat({ k: 'p', t: p.t, how: 'panel' }) }, phDisp(p.t), E('b', { text: fmtW(p.c) })))) : E('p', { class: 'empty', text: 'No phrase stands out here.' }),
      E('p', { class: 'small', text: 'Found by code: phrases far more common in these works than in the other works' + (timeOn() && !weighted() ? ' of this time range' : '') + '. A paper and its preprint count once' + (f.what && f.what.k === 'p' ? '; the phrase itself is left out' : '') + '. The number is how many of these works use the phrase.' })));
  }
  if (wh && (wh.k === 'r' || wh.k === 'c')) { const g = wh.k === 'r' ? REG[wh.id] : CL[wh.id]; if (g.line) secs.push(E('section', { class: 'sec' }, E('p', { class: 'small', text: g.line }), E('p', { class: 'sub', text: 'Named and summarised by a model.' }))); }
  const works = panelWorks(f), shown = st.open.fx || 8;
  /* with picks, the long list waits behind one button */
  if (!works.length) secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('p', { class: 'empty', text: 'No works to list' + (filtWords() ? ' with ' + filtWords() : '') + '.' })));   // no "All 0 works" button
  else if (picks && !st.open.all) secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('button', { class: 'btn more', type: 'button', id: 'fx-all', text: 'All ' + fmtW(works.length) + (works.length === 1 ? ' work' : ' works') + ', most viewed, cited or upvoted first', onclick: () => { st.open.all = true; renderPanel(true); } })));
  else secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('h3', null, 'Works, most viewed, cited or upvoted first', E('span', { class: 'mono sub', text: fmtW(works.length) })),
    E('p', { class: 'small', text: 'Ranked within their own group (views within a talk event, citations within a venue and year, points on Hacker News); arXiv, YC and podcasts newest first. ' + (timeOn() ? winText(st.win) + '.' : 'All months.') }),
    E('ul', { class: 'items', id: 'fx-items' }, works.slice(0, shown).map((i) => itemRow(i))),
    works.length > shown ? E('button', { class: 'btn more', type: 'button', id: 'fx-more', text: works.length - shown <= 12 ? 'Show the last ' + int(works.length - shown) : 'Show 12 more of ' + int(works.length - shown), onclick: () => { st.open.fx = shown + 12; renderPanel(true); } }) : null));
  if (isEmpty(f) && COMPASS) secs.push(E('section', { class: 'sec' }, E('p', { class: 'eyebrow', text: 'OR ASK THE JEV COMPASS' }),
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
const CODE_PAGE = 'https://github.com/kuniiii/discourse-atlas';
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
  return [
    PK ? startParts() : null,
    sec('onmap-h', 'What is on the map',
      P('Discourse Atlas is a map of what AI builders and HCI research say, ', monthName(0), ' to ', monthName(LASTM), '.'),
      P('Each dot is one work, placed by its text; near means similar text. ', int(SIDE_WORKS[0]), ' are HCI research (papers from venues such as CHI and UIST, and arXiv cs.HC preprints; a paper and its preprint are one dot) and ', int(SIDE_WORKS[1]), ' are from builders (talks, Hacker News stories, YC companies, podcast episodes).'),
      P('The words on the map are phrases found by code, each placed where its works crowd; more come up as you zoom in. The grey fog is where works are dense. Region and place names (uppercase) and their summaries are written by a model, and the names were checked in a second pass; every count is computed by code.')),
    J.marks ? sec('guide-h', 'How to read a map of meaning', ...MARKS.map((m) => E('div', { class: 'guide-row' }, E('span', { text: '◆' }), E('span', null, E('b', { text: m.title + '. ' }), m.g + ' ', E('span', { class: 'mono', text: m.kind + ' ' + m.text() }))))) : null,
    sec('how-h', 'How this map is made',
      P('Each work is placed by its text: a paper’s abstract, a YC company’s description, a talk’s conference abstract and video description, a podcast episode’s key points and show notes, a Hacker News story’s post, linked page or top comments. Near on the map means similar text. The ', String(CL.length), ' places and ', String(REG.length), ' regions are groups of works found by code.'),
      P('Time: each work sits at its month, ', monthName(0), ' to ', monthName(LASTM), '. A paper and its preprint count once, at the first of the two dates.')),
    sec('about-h', 'What it cannot show',
      P('Exact borders. Places are found in ', (/UMAP (\d+)D/.exec(MT.clusters) || [0, 'more'])[1], ' dimensions and the map has 2, so ', int(MT.works - MT.inside_total), ' of ', int(MT.works), ' dots sit outside their own place’s outline.'),
      P('Sources of different length. A venue paper yields ', fmt.one(phAvg(1)), ' phrases on average, an arXiv preprint ', fmt.one(phAvg(2)), ', a Hacker News story ', fmt.one(phAvg(3)), ', so the words on the map lean toward what papers spell out.'),
      P('What a talk said. A talk is its title, the conference’s abstract where one was found, and the channel’s own description.'),
      P('Every topic of an episode. A podcast episode can cover many topics. It is still one dot, placed by its key points and show notes.'),
      P('Time in the words. The words are placed using all months. A time range or Recency changes the dots, the tint and the counts, not the words.')),
    sec('method-h', 'Method, code and licences',
      METHOD_PAGE ? P('Every step, the numbers behind it, what the map cannot show and how to rerun it: ', E('a', { href: METHOD_PAGE, text: 'the Method page' }), '.') : null,
      METHOD_PAGE && PLACE_PAGES ? P('The places without the map, as plain pages of links: ', E('a', { href: 'p/', text: 'Every place, as text' }), '.') : null,   // only a public build with p/ has both (build_site.py)
      E('p', { id: 'about-code' }, 'The code of the map and of the pipeline behind it: ', out(CODE_PAGE, 'github.com/kuniiii/discourse-atlas'), '.'),
      E('p', { id: 'about-lic' }, 'Licences: the code is Apache 2.0, the data is CC BY-NC 4.0', METHOD_PAGE ? [' (', E('a', { href: METHOD_PAGE + '#rights', text: 'what that allows' }), ')'] : null, '.'),
      E('p', { id: 'about-maker' }, 'Made by ', out('https://peterkun.com', 'Peter Kun', 'author noopener'), ' and his agent buddies.'),
      E('p', { id: 'about-contact' }, 'Questions, corrections and takedowns: ', E('a', { href: 'mailto:peter@peterkun.com', text: 'peter@peterkun.com' }), '.')),
    touchy() ? sec('keys-h', 'Gestures',
      P('Drag pans the map. A pinch zooms. Tap a dot to pin the work, and tap the open map to let it go. Press and hold opens the Lens under your finger.'),
      E('p', { id: 'about-lens' }, 'The Lens (the Lens button, or press and hold) lists the works under it. It follows the lens in GUESS by ', out('https://www.cond.org/guess/', 'Eytan Adar'), ' and Excentric Labeling by Fekete and Plaisant (CHI 1999).'))
    : sec('keys-h', 'Keys and gestures',
      P('Pointer: drag pans. The wheel or a pinch zooms around the pointer. A double click zooms in (with Shift: out). Shift and drag draws a box. Hover a dot to see the work; click or tap to pin it.'),
      P('Keys: arrows pan, + and − zoom, 0 fits the map, B puts a box in the middle, , and . step the time range, P plays it, L opens the Lens, Esc closes the latest card or the Lens, ' + FIND_KEY + ' finds.'),
      E('p', { id: 'about-lens' }, 'The Lens (L, the Lens button, or a long press on a phone) lists the works under it. It follows the lens in GUESS by ', out('https://www.cond.org/guess/', 'Eytan Adar'), ' and Excentric Labeling by Fekete and Plaisant (CHI 1999).')),
  ].filter(Boolean);
}
