/* panel.js: the panel island (a bottom sheet on a phone): tabs Focus, Compass and About. The Focus tab is one template
   for any focus: the trail with Back and Forward, how it was made, the sentence, the count, the sides with a
   tick for the whole map, the finding by code, its buttons, the compass's rings when the what came from the compass,
   the phrases that set it apart, and its works ranked within their own group.
   Exports: renderPanel, setTab, paintTabs, setPanelOpen, setSheetMin, relayout, timeOn, timeLabel, lensWords. */
const panelEl = $('panel'), scrollEl = $('scroll');
function setTab(t, quiet) {
  t = ['focus', 'about'].concat(COMPASS ? ['compass'] : []).includes(t) ? t : 'focus';
  st.tab = t;
  for (const b of document.querySelectorAll('.tab')) b.setAttribute('aria-selected', String(b.dataset.tab === t));
  if (!quiet) { if (!st.panel) setPanelOpen(true); if (st.sheetMin) setSheetMin(false); renderPanel(); scheduleHash(); }
}
for (const b of document.querySelectorAll('.tab')) b.addEventListener('click', () => { setTab(b.dataset.tab); scrollEl.scrollTop = 0; });
function paintTabs() { $('tab-focus-n').textContent = isEmpty(st.focus) ? '' : fmtW(fStats().n); }
function renderPanel(keepScroll) {
  const scroll = scrollEl.scrollTop, parts = [];
  paintTabs();
  if (st.tab === 'compass') parts.push(renderCompass());
  else if (st.tab === 'about') parts.push(...aboutParts());
  else parts.push(...renderFocus());
  scrollEl.replaceChildren(...parts);
  if (keepScroll) scrollEl.scrollTop = scroll;
  const pc = $('fx-count');
  trace('panel', st.tab + (st.picked >= 0 ? ' + card ' + M.ID[st.picked] : '') + ': ' + ($('fx-title') ? $('fx-title').textContent + ', ' : '') + (pc ? pc.textContent.replace(/\s+/g, ' ').trim() : ''), 'renderPanel');
}
/* the panel and the jig open and close; the map keeps its scale and the point in the middle */
function relayout() { sizeCanvas(); renderTimeline(); redraw(); scheduleHash(); }
function setPanelOpen(on) { if (st.panel === !!on) return; st.panel = !!on; document.body.classList.toggle('panel-on', st.panel); relayout(); }
/* on a phone the panel is a bottom sheet: folded it is a 44 px handle with the tabs; open it takes 46% of the height */
function setSheetMin(on) { st.sheetMin = !!on; document.body.classList.toggle('sheet-min', st.sheetMin); $('grab').textContent = st.sheetMin ? '▴' : '▾'; relayout(); }
$('panel-close').addEventListener('click', () => setPanelOpen(false));
$('panel-tab').addEventListener('click', () => setPanelOpen(true));
$('grab').addEventListener('click', () => setSheetMin(!st.sheetMin));

const timeOn = () => TM.tm !== 'win' || st.win[0] > 0 || st.win[1] < LASTM;
const winShort = (w) => { const a = monthName(w[0]), b = monthName(w[1]); return w[0] === w[1] ? a : a.slice(-4) === b.slice(-4) ? a.slice(0, 3) + ' to ' + b : a + ' to ' + b; };
const timeLabel = () => (TM.tm === 'decay' ? 'Recency, ' + TM.hl + ' mo half-life' : TM.tm === 'q' ? qName(Math.floor(st.win[0] / 3)) : timeOn() ? winText(st.win) : 'All time');
const lensWords = () => [st.lens.side === 'r' ? 'research only' : st.lens.side === 'b' ? 'industry and builders only' : '', st.lens.src ? gByKey.get(st.lens.src).label + ' only' : ''].filter(Boolean).join(', ');
const wTag = () => (weighted() ? E('span', { class: 'wtag', title: 'Each work weighs 2^(−age / ' + TM.hl + ' months)', text: 'newer weighs more' }) : null);
const modelTag = () => E('span', { class: 'model-tag', text: 'named by a model' });
/* the lean: within 5 points of the whole map in the same window is "about as common" */
function leanText(S) {
  const r = S.share, m = S.mapShare;
  if (!S.n) return '';
  if (Math.abs(r - m) < 0.05) return 'The two sides are about as common here as on the whole map (research ' + fmt.pc(r) + ' against ' + fmt.pc(m) + ').';
  const res = r > m, a = res ? r : 1 - r, b = res ? m : 1 - m;
  return (res ? 'Research' : 'Industry') + ' leans here: ' + fmt.pc(a) + ' of these works, against ' + fmt.pc(b) + ' on the whole map.';
}
/* the what's works outside the where, by region, under the lenses */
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
  return E('div', { class: 'fx-sides', id: 'fx-sides' },
    E('div', { class: 'rw' }, E('span', null, E('b', { text: 'Research ' + fmt.pc(r) }), ' ', E('span', { class: 'mono', text: fmtW(S.r) })), E('span', null, E('b', { text: 'Industry ' + fmt.pc(1 - r) }), ' ', E('span', { class: 'mono', text: fmtW(S.b) }))),
    E('div', { class: 'fx-bar', role: 'img', 'aria-label': 'Research ' + fmt.pc(r) + ' of the focus; the whole map in the same window ' + fmt.pc(m) + ' research' },
      E('span', { style: { width: (100 * r).toFixed(2) + '%', background: COL.side[0] } }), E('span', { style: { flex: '1', background: COL.side[1] } }), E('i', { style: { left: (100 * m).toFixed(2) + '%' } })),
    E('span', { class: 'tk', text: 'The tick: the whole map in the same window, research ' + fmt.pc(m) }));
}
function trail() {
  const f = st.focus, sep = () => E('span', { 'aria-hidden': 'true', text: '›' }), crumbs = [];
  crumbs.push(isEmpty(f) ? E('span', { class: 'now', text: 'Map' }) : E('button', { type: 'button', text: 'Map', title: 'Back to the whole map (a new step)', onclick: () => commit({ where: null, what: null }, {}) }));
  if (f.where) crumbs.push(sep(), f.what ? E('button', { type: 'button', text: whereName(f.where, 20), title: 'Drop the what', onclick: () => setWhat(null) }) : E('span', { class: 'now', text: whereName(f.where, 26) }));
  if (f.what) crumbs.push(sep(), E('span', { class: 'now', text: whatName(f.what, 24) }));
  /* Back and Forward live in the bar (board 43: one of each); the crumbs only when there is a step to drop (a where
     and a what), else the title says it all */
  if (!(f.where && f.what)) return null;
  return E('div', { class: 'fx-trail' }, E('nav', { class: 'fx-crumbs', 'aria-label': 'The focus' }, crumbs));
}
const KIND = { r: 'REGION', c: 'PLACE', b: 'BOX', n: 'A WORK AND ITS ' + NEIGH_K + ' NEAREST', s: 'WORKS UNDER A WORD' };
function kicker(f) {
  const wh = f.where, wt = f.what, win = timeOn() ? ' · ' + (TM.tm === 'decay' ? 'NEWER WEIGHS MORE' : winShort(st.win).toUpperCase()) : '';
  if (isEmpty(f)) return 'THE WHOLE MAP' + win;
  const whatK = wt ? (wt.k === 'k' ? 'THEME' : wt.k === 'x' ? (wt.cmp ? 'ASKED' : 'SET') : wt.cmp ? 'COMPASS TERM' : 'PHRASE') : '';
  if (wh && wt) return (wh.k === 'b' ? 'BOX' : wh.k === 'n' ? 'NEAR A WORK' : 'PLACE') + ' AND ' + (whatK === 'PHRASE' || whatK === 'COMPASS TERM' ? 'PHRASE' : whatK) + win;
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
/* a spot's line: the phrase in all, the share under its words, and the other spots to hop to (biggest first) */
function spotLine(wh) {
  const os = otherSpots(wh), all = fCount({ where: null, what: { k: 'p', t: wh.t } }).nAll;
  const under = remember('sunder|' + wh.t, () => { const s = new Set(); for (const j of [wh.j, ...os]) for (const v of spotWhere(j).ids) s.add(v); return s.size; });
  const chip = (j) => { const o = spotWhere(j), c = spotCluster(j); return E('button', { class: 'chip', type: 'button', dataset: { j: String(j) }, title: 'Open the works under the word here: ' + int(o.ids.length) + ' works under the word' + (c >= 0 ? ', most in ' + clusterName(c) : ''), onclick: () => openSpot(j, 'spot') }, 'near ' + CA.clip(spotPlace(j), 34), E('b', { text: int(o.ids.length) })); };
  return E('div', { class: 'fx-spots', id: 'fx-spots' },
    E('p', { class: 'small', text: 'The works that say “' + phDisp(wh.t) + '” within ' + fmt.one(100 * wh.r) + '% of the map’s width of the word. ' + int(all) + ' works say it in all; ' + int(under) + ' of them sit under one of its ' + (os.length + 1) + (os.length ? ' words.' : ' word.') }),
    E('p', { class: 'small', id: 'fx-spots-n', text: os.length ? 'The phrase also crowds in ' + os.length + (os.length === 1 ? ' other place' : ' other places') + ' (dashed rings on the map):' : 'The phrase crowds in no other place on the map.' }),
    os.length ? E('div', { class: 'chips' }, os.map(chip)) : null);
}
function findingParts(f, S) {
  const wh = f.where, wt = f.what, out = [], acts = [];
  const btn = (text, id, fn, on) => E('button', { class: 'btn', type: 'button', id, text, 'aria-pressed': on ? 'true' : null, onclick: fn });
  if (!S.n) out.push('No works in this focus under the lenses' + (timeOn() ? ' (' + timeLabel() + ')' : '') + (lensOn() ? ', ' + lensWords() : '') + '.');
  if (wh && wt && S.nAll) {
    const el = elsewhere(f), q = '“' + whatName(wt, 30) + '”';
    if (wh.k === 'b') out.push(fmtW(S.n) + ' of the box’s ' + fmtW(fCount({ where: wh, what: null }).n) + ' works say ' + q + '; ' + fmtW(el.n) + ' more say it elsewhere.');
    else if (el.n) out.push(fmtW(el.n) + ' more say ' + q + ' elsewhere (' + el.top.map(([r, n]) => CA.clip(REG[r].name, 17) + ' ' + fmtW(n)).join(', ') + ').');
    else out.push('No other work says ' + q + (lensOn() || timeOn() ? ' under these lenses.' : '.'));
  }
  if (timeOn() && !weighted() && !isEmpty(f) && S.nAll) out.push(int(S.n) + ' of the ' + int(S.nAll) + ' appeared in ' + winText(st.win) + '.');
  if (!isEmpty(f)) out.push(leanText(S));
  if (wh && wh.k === 'b' && !wt && !lensOn() && TM.f === 'on') out.push(...boxFindingSents(wh.B));
  if (wh && wt) {
    acts.push(btn('Whole map (' + fmtW(fCount({ where: null, what: wt }).n) + ')', 'fx-wholemap', () => setWhere(null)));
    acts.push(btn((wh.k === 'b' ? 'Whole box' : wh.k === 'n' ? 'All ' + (NEIGH_K + 1) : 'All of ' + whereName(wh, 18)) + ' (' + fmtW(fCount({ where: wh, what: null }).n) + ')', 'fx-wholewhere', () => setWhat(null)));
  }
  if (st.offer && !wh && wt) acts.push(btn('Only in ' + whereName(st.offer, 22) + ' (' + fmtW(fCount({ where: st.offer, what: wt }).n) + ')', 'fx-onlyin', onlyIn, true));
  if (wh && wh.k === 's' && !wt) acts.push(btn('Every work that says it (' + fmtW(fCount({ where: null, what: { k: 'p', t: wh.t } }).n) + ')', 'fx-allsay', () => commit({ where: null, what: { k: 'p', t: wh.t, how: 'panel' } }, {})));
  if (wh) acts.push(btn('Zoom into it', 'fx-zoom', () => flyToWhere(wh)));
  return { out: out.filter(Boolean), acts };
}
/* the box finding (by code, no model), for a box with no what and no side or source lens */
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
    E('span', null, 'You found ', E('b', { text: q }), ' while ', E('b', { text: place }), ' is open. Keep it to the place, or look at it on the whole map? Your answer holds for this session (the jig can forget it).'),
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
  /* the start (entry.js): a or c in place of the whole map's panel, unless the compass or a question is speaking */
  if (isEmpty(f) && PK && st.entry !== 'b' && !status && !st.ask) return entryParts();
  const head = E('section', { class: 'sec', id: 'fx-head' });
  if (status) head.append(...[].concat(status));
  if (st.ask) head.append(askBox());
  head.append(...[trail()].filter(Boolean), E('p', { class: 'fx-kick', id: 'fx-kick', text: kicker(f) }), E('h2', { class: 'fx-title', id: 'fx-title', text: focusTitle(f) + (wh && wh.k === 's' && !f.what ? ': ' + fmtW(S.n) + (S.n === 1 ? ' work' : ' works') : '') }));
  if (wh && (wh.k === 'r' || wh.k === 'c')) head.append(E('p', { class: 'fx-headrow' }, modelTag(), f.what ? null : copyButton('fx-copy', 'Copy link', () => placeUrl(wh.k, wh.id))));
  secs.push(head);
  /* the picks first, above the fold, before any count (J1); then the numbers */
  const picks = isEmpty(f) ? null : picksSection(f);
  if (picks) secs.push(picks);
  const stats = picks ? E('section', { class: 'sec', id: 'fx-stats' }) : head;
  if (wh && wh.k === 's') stats.append(spotLine(wh));
  if (wh && wh.k === 'n') stats.append(E('ul', { class: 'items' }, itemRow(wh.i)), E('p', { class: 'sub', text: 'The work and its ' + NEIGH_K + ' nearest works on the map (by distance on the map, a paper and its preprint once).' }));
  stats.append(countLine(f, S), sidesBar(S));
  const F = findingParts(f, S);
  if (F.out.length) stats.append(E('div', { class: 'fx-find', id: 'fx-find' }, F.out.map((t) => E('span', { text: t }))));
  if (F.acts.length) stats.append(E('div', { class: 'fx-acts' }, F.acts));
  if (isEmpty(f)) stats.append(E('p', { class: 'small', text: 'Click a place, a word or a dot, find a phrase, or draw a box (Shift and drag). The panel then shows that one focus, in this same layout.' }));
  if (stats !== head) secs.push(stats);
  if (f.what && f.what.cmp && cx.on && cx.res) secs.push(ringsSection());
  if (!isEmpty(f)) {
    const ph = phrasesOf(f, 6);
    secs.push(E('section', { class: 'sec', id: 'fx-phrases' }, E('h3', { text: 'Phrases that set it apart' }),
      ph.length ? E('div', { class: 'chips', id: 'fx-ph' }, ph.map((p) => E('button', { class: 'chip', type: 'button', title: 'In ' + fmtW(p.c) + ' of these works. Click: the phrase becomes the what.', onclick: () => setWhat({ k: 'p', t: p.t, how: 'panel' }) }, phDisp(p.t), E('b', { text: fmtW(p.c) })))) : E('p', { class: 'empty', text: 'No phrase passes the test here.' }),
      E('p', { class: 'small', text: 'Found by code: weighted log-odds of these works against the rest of the window, a paper and its preprint once' + (f.what && f.what.k === 'p' ? ', the phrase itself left out' : '') + '. The number is how many of these works carry it.' })));
  }
  if (wh && (wh.k === 'r' || wh.k === 'c')) { const g = wh.k === 'r' ? REG[wh.id] : CL[wh.id]; if (g.line) secs.push(E('section', { class: 'sec' }, E('p', { class: 'small', text: g.line }), E('p', { class: 'sub', text: 'Named and summarised by a model.' }))); }
  const works = panelWorks(f), shown = st.open.fx || 8;
  /* with picks, the long list waits behind one button */
  if (picks && !st.open.all) secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('button', { class: 'btn more', type: 'button', id: 'fx-all', text: 'All ' + fmtW(works.length) + (works.length === 1 ? ' work' : ' works') + ', highest signal first', onclick: () => { st.open.all = true; renderPanel(true); } })));
  else secs.push(E('section', { class: 'sec', id: 'fx-works' }, E('h3', null, 'Works, highest signal in their own source', E('span', { class: 'mono sub', text: fmtW(works.length) })),
    E('p', { class: 'small', text: 'Ranked within their own group (views within a talk event, citations within a venue and year, points on Hacker News); arXiv, YC and podcasts newest first. ' + (timeOn() ? winText(st.win) + '.' : 'All months.') }),
    works.length ? E('ul', { class: 'items', id: 'fx-items' }, works.slice(0, shown).map((i) => itemRow(i))) : E('p', { class: 'empty', text: 'None under these lenses.' }),
    works.length > shown ? E('button', { class: 'btn more', type: 'button', id: 'fx-more', text: 'Show 12 more of ' + int(works.length - shown), onclick: () => { st.open.fx = shown + 12; renderPanel(true); } }) : null));
  if (isEmpty(f) && COMPASS) secs.push(E('section', { class: 'sec' }, E('p', { class: 'eyebrow', text: 'OR ASK THE JEV COMPASS' }),
    E('p', { class: 'small', text: 'Type in the find field (⌘K): a phrase opens the compass on it, its rings show here and on the map. ' + liveLine() }),
    E('div', { class: 'cmp-ex' }, CMP_EX.map((q) => E('button', { type: 'button', class: 'cmp-link', text: q, onclick: () => askCompass(q) })))));
  return secs;
}
/* the method lines in the data name their files; a visitor reads the words without them */
const noFiles = (s) => String(s || '').replace(/\s*\((?:[^()]*?[\w-]+\/[\w./-]*\.(?:json|py|npy|jsonl))[^()]*\)/g, '')
  .replace(/\s*(?:from|in) (?:[\w-]+\/)+[\w.-]+\.(?:json|py|npy|jsonl)(?:, [\w./-]+\.(?:json|py|npy|jsonl))*/g, '')
  .replace(/[^.]*\b[\w-]+\/[\w./-]*\.(?:json|py|npy|jsonl)\b[^.]*\.\s*/g, ' ').replace(/\s{2,}/g, ' ').trim();
/* the About tab: what is on the map, how it is made, what it cannot show, method and data, keys */
function aboutParts() {
  const P = (...k) => E('p', null, ...k), code = (t) => E('code', { text: t });
  const Wt = MT.weights, sec = (id, h, ...kids) => E('section', { class: 'sec about' }, E('h3', { id, text: h }), ...kids);
  const phAvg = (j) => { let n = 0, k = 0; for (let i = 0; i < N; i++) if (M.STR[i] === j) { n++; k += M.off[i + 1] - M.off[i]; } return k / Math.max(1, n); };
  return [
    sec('onmap-h', 'What is on the map',
      P('Each dot is one work, placed by its full text; near means similar text. ', int(SIDE_WORKS[0]), ' research works (venue papers and arXiv preprints; a venue paper and its preprint are one dot) and ', int(SIDE_WORKS[1]), ' from industry and builders (talks, Hacker News stories, YC companies, podcast episodes).'),
      P('The words at the whole map come from ', int(TN0), ' phrases found by code, each placed where its works crowd. A phrase carried by ', int(MT.term_min), ' or more works goes to the densest spot of its works; it is kept when ', int(MT.term_local), ' or more of them sit within ', fmt.one(100 * D.term_r), '% of the map’s width of that spot and its share of the works there is ', fmt.one(MT.term_lift), ' or more times its share of the whole map. Its size is its works there (', int(TLO), ' to ', int(THI), '). A phrase whose words are all in a bigger one nearby is left out.'),
      P('As you zoom in, more words come up: ', D.term_levels.slice(1).map((L, l) => int(L[2]) + ' places at ' + fmt.one(100 * L[0]) + '% (from zoom ' + BANDS[LV_BAND[l + 1]] + ', ' + int(L[1]) + ' works there or more)').join(', '), ', found by the same rule at a smaller radius. Each fades in as it joins. A word grows a little as you zoom (1.4 times from zoom 1 to zoom 8) and keeps its size after.'),
      P('The grey fog is the works’ density; the hairlines are its contours. Region names (uppercase) and their summaries are a model’s grouping; every count is computed by code.')),
    J.marks ? sec('guide-h', 'How to read a map of meaning', ...MARKS.map((m) => E('div', { class: 'guide-row' }, E('span', { text: '◆' }), E('span', null, E('b', { text: m.title + '. ' }), m.g + ' ', E('span', { class: 'mono', text: m.kind + ' ' + m.text() }))))) : null,
    sec('how-h', 'How this map is made',
      P('Each item is placed by its full text: a paper’s abstract, a YC company’s description, a talk’s conference abstract and video description, a podcast episode’s key points and show notes, a Hacker News story’s post, linked page or top comments. Embeddings: ', MT.model || MT.space, '. Layout: ', MT.layout, '.'),
      MT.stranded ? P('The layout now and then strands a work far from its nearest works by text (Nvidia buying Hugging Face sat among EEG papers). A check finds them: a work more than ' + Math.round(100 * 0.15) + '% of the map’s width from the middle of its 15 nearest works by text (centred by source), with fewer than 20% of those in its region. ' + int(MT.stranded.moved) + ' of ' + int(MT.stranded.of) + ' works (' + fmt.one(100 * MT.stranded.moved / MT.stranded.of) + '%) were moved to their neighbours and took their cluster.') : null,
      P('Clusters by code: ', MT.clusters, '. The layout and the clusters were fitted on ', int(MT.fit_n), ' items (arXiv and Hacker News at ', int(MT.cap), ' each); the other ', int(MT.total - MT.fit_n), ' were placed on that map.'),
      P('Pooled sides count arXiv and Hacker News as ', int(MT.cap), ' items each (', Wt[2].toFixed(2), ' and ', Wt[3].toFixed(2), ' per item) and a preprint of a venue paper once, as its paper. The lean tint and the box finding use this rule.'),
      P('Time: each item sits at its month, ', monthName(0), ' to ', monthName(LASTM), '. A paper and its preprint count once, at the first of the two dates.'),
      P('The about-AI flag finds about ', Math.round(100 * MT.hn_recall), '% of the Hacker News AI stories by title, so some are missing from the industry side.'),
      P('Data: titles, links, dates and places of ', int(MT.works), ' works; every number on the page is computed from it by the page’s code.')),
    sec('about-h', 'What it cannot show',
      P('Exact borders. Clusters come from a 10-dimensional layout and this map is a 2D one, so ', int(MT.works - MT.inside_total), ' of ', int(MT.works), ' dots sit outside their own cluster’s outline.'),
      P('Levels across sources. A venue paper carries ', fmt.one(phAvg(1)), ' kept phrases on average, an arXiv preprint ', fmt.one(phAvg(2)), ', a Hacker News title ', fmt.one(phAvg(3)), ', so the words lean toward what papers spell out.'),
      P('What a talk said. A talk is its title, the conference’s abstract where one was found, and the channel’s own description.'),
      P('Time in the words. The words are placed on all months; the window and decay change the dots, the tint and the counts, not the words.')),
    sec('method-h', 'Method and data',
      P('The method notes and the full corpus table are not public yet.'),
      P('Phrases: ', noFiles(MT.phrases_by), '. Themes: ', noFiles(MT.currents_by), '. Names of regions and places: ', noFiles(MT.names_by))),
    sec('keys-h', 'Keys and gestures',
      P('Drag pans; the wheel or a pinch zooms around the pointer; a double click zooms in (Shift: out). Shift and drag draws a box. Hover a dot to see the work; click (or tap) to pin it. L or the Lens button: a lens that lists the works under it (a long press on a phone). Arrows pan, + and − zoom, 0 fits, B puts a box in the middle, , and . step the window, P plays, Esc closes the latest card or lens, ` opens the jig, ⌘K finds.')),
  ].filter(Boolean);
}
