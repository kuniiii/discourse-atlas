/* cards.js: the DOM around the map: item rows, the hover cards (a work, a word, a spot, a region name, a mark), the
   pinned card beside its dot, the hover ring, the legend top right and the wayfinding line.
   Exports: itemRow, rankText, tipFor, renderPin, placePin, placeHoverRing, tipOffTag, paintLegend, crumbSoon. */
const UNIT = { 0: 'views', 1: 'citations', 3: 'points' }, COUNTU = { 0: 'a view count', 1: 'a citation count', 3: 'points' };
const rankText = (i) => {
  if (!M.RK[i]) return null;
  const s = SER[M.SE[i]], all = M.RGN[i] >= s.n;
  return '#' + int(M.RK[i]) + ' of ' + int(M.RGN[i]) + (all ? ' by ' + UNIT[s.stream] : ' with ' + COUNTU[s.stream]) + ', ' + s.name;
};
function signalText(i) {
  const l = M.L[i], v = M.SG[i];
  if (v == null) return '';
  if (l === 0 || l === 4) return fmt.k(v) + ' views';
  if (l === 1) return int(v) + (v === 1 ? ' citation' : ' citations');
  if (l === 2) return int(v) + ' points';
  return '';
}
function itemRow(i) {
  const extra = [];
  if (rankText(i)) extra.push(E('span', { class: 'rank', text: rankText(i) }));
  if (M.TWON[i] >= 0) extra.push(E('a', { href: urlOf(M.TWON[i]), target: '_blank', rel: 'noopener', text: 'arXiv preprint ' + M.ID[M.TWON[i]] }));
  if (M.TWOF[i] >= 0) extra.push(E('a', { href: urlOf(M.TWOF[i]), target: '_blank', rel: 'noopener', text: 'preprint of ' + M.ID[M.TWOF[i]] }));
  return E('li', { class: 'item', dataset: { id: M.ID[i] } },
    E('span', { class: 'side-dot', style: { background: COL.side[sideOf(i)] }, title: SIDE_NAME[sideOf(i)] }),
    E('a', { class: 'item-title', href: urlOf(i), target: '_blank', rel: 'noopener', text: titleOf(i) }),
    E('div', { class: 'item-meta' }, E('span', { class: 'mono', text: M.ID[i] }), E('span', { text: D.sources[IT.s[i]] || '' }), E('span', { text: fmt.day(M.DT[i]) }),
      signalText(i) ? E('span', { text: signalText(i) }) : null, ...extra));
}
/* the hover cards */
function tipItem(i) {
  const g = CL[M.C[i]], sd = sideOf(i), src = D.sources[IT.s[i]];
  return [E('div', { style: { fontWeight: 600 }, text: titleOf(i) }),
    E('div', { class: 'tip-sub' }, E('span', { class: 'tip-side' }, E('i', { style: { background: COL.side[sd] } }), SNAME[M.STR[i]]), ' · ' + [src === 'HN' || src === SNAME[M.STR[i]] ? null : src, fmt.day(M.DT[i]), signalText(i)].filter(Boolean).join(' · ')),
    rankText(i) ? E('div', { class: 'tip-sub', text: rankText(i) }) : null,
    M.TWON[i] >= 0 ? E('div', { class: 'tip-sub', text: 'Its arXiv preprint ' + M.ID[M.TWON[i]] + ' sits on this dot (' + monthName(M.MO[M.TWON[i]]) + ').' }) : null,
    E('div', { class: 'tip-sub', text: 'Cluster ' + g.code + ': ' + g.name + ' (named by a model).' + (CA.dotInW(M, i, st.win) || weighted() ? '' : ' Outside the window.') }),
    E('div', { class: 'tip-pin', text: phone() ? 'Tap to pin' : 'Click to pin' })];
}
function tipTerm(j) {
  const q = TERMS[j];
  return [E('div', { style: { fontWeight: 600 }, text: phDisp(q[0]) }),
    E('div', { class: 'tip-sub', text: int(q[3]) + ' of its ' + int(q[5]) + ' works sit here (within ' + fmt.one(100 * termR(j)) + '% of the map’s width), ' + q[4].toFixed(1) + ' times its share of the whole map.' }),
    E('div', { class: 'tip-sub', text: 'A phrase found by code; its size is the works here.' }),
    E('div', { class: 'tip-pin', text: FJ.wc === 'spot' ? 'Click to open the ' + int(spotWhere(j).ids.length) + ' works here' : 'Click to open the place: ' + clusterName(wordCluster(j).c, 40) })];
}
function tipSpot(j) {
  const g = CL[spotCluster(j)];
  return [E('div', { style: { fontWeight: 600 }, text: phDisp(TERMS[j][0]) + ' near ' + spotPlace(j) }),
    E('div', { class: 'tip-sub', text: int(spotWhere(j).ids.length) + ' works under the word here, within ' + fmt.one(100 * termR(j)) + '% of the map’s width' + (g ? ', most in ' + g.code + ' ' + g.name : '') + '.' }),
    E('div', { class: 'tip-pin', text: 'Click to open this spot' })];
}
function regionHits() {
  const wt = st.focus.what; if (!wt) return null;
  return remember('rhits|' + whatKey(wt), () => { const fm = fMask({ where: null, what: wt }), out = new Float64Array(REG.length); for (let v = 0; v < N; v++) if (fm[v]) out[M.REGOF[M.C[v]]]++; return out; });
}
function tipRegion(id) {
  const r = REG[id], hits = regionHits();
  return [E('div', { style: { fontWeight: 600 }, text: r.name }), E('div', { text: (hits ? int(hits[id]) + ' of ' : '') + int(r.works) + ' works' + (hits ? ' say “' + whatName(st.focus.what, 30) + '”' : '') }),
    E('div', { class: 'tip-sub', text: int(r.wlens[1]) + ' research papers, ' + int(r.wlens[0] + r.wlens[2] + r.wlens[3] + r.wlens[4]) + ' from industry and builders (a paper and its preprint once).' }),
    E('div', { class: 'tip-sub', text: 'Named by a model. ' + CL.filter((c) => c.region === r.id).length + ' clusters.' }),
    E('div', { class: 'tip-pin', text: 'Click to make it the where' })];
}
function tipMark(k) {
  const m = MARKS[k];
  return [E('div', { style: { fontWeight: 600 }, text: m.title + ': ' + m.kind + ' ' + m.text() }), E('div', { class: 'tip-sub', text: m.g }), E('div', { class: 'tip-sub', text: 'Found by code. ' + m.why() }),
    m.model ? E('div', { class: 'tip-sub', text: 'The name is a model’s.' }) : null,
    ['knot', 'edge'].includes(m.key) ? E('div', { class: 'tip-pin', text: 'Click to open the cluster' }) : m.key === 'bridge' ? E('div', { class: 'tip-pin', text: 'Click to find its works' }) : null];
}
function tipFor(h) { return h.kind === 'i' || h.kind === 'wt' ? tipItem(h.id) : h.kind === 't' ? tipTerm(h.id) : h.kind === 'sp' ? tipSpot(h.id) : h.kind === 'r' ? tipRegion(h.id) : h.kind === 'm' ? tipMark(h.id) : h.kind === 'cp' ? tipCompass(h.id, h.label) : []; }
/* a hover card never covers the focus's tag: it moves below the tag, to the pointer's other side, or above it */
function tipOffTag(cx, cy) {
  const el = tip.el(), t = st.tagRect;
  if (!el || el.hidden || !t) return;
  const a = el.getBoundingClientRect(), c = glc.getBoundingClientRect(), T = { l: c.left + t.x - 6, t: c.top + t.y - 6, r: c.left + t.x + t.w + 6, b: c.top + t.y + t.h + 6 };
  const hits = (x, y) => x < T.r && x + a.width > T.l && y < T.b && y + a.height > T.t;
  if (!hits(a.left, a.top)) return;
  for (const [x, y] of [[a.left, T.b + 4], [cx - a.width - 16, a.top], [cx + 16, a.top], [a.left, T.t - a.height - 4]]) {
    if (x < 8 || y < 8 || x + a.width > innerWidth - 8 || y + a.height > innerHeight - 8 || hits(x, y)) continue;
    el.style.left = x + 'px'; el.style.top = y + 'px';
    trace('draw', 'hover card moved off the focus tag', 'it would have covered the tag');
    return;
  }
}
/* the hover ring on a dot: a DOM ring, so a hover never draws the map */
const hoverRing = $('hoverring');
function placeHoverRing() {
  const h = st.hover, v = st.view;
  if (!h || h.kind !== 'i' || h.id === st.picked || st.drag) { hoverRing.hidden = true; return; }
  const fm = focusMask(), r = (fm && fm[h.id] ? Math.max(2.2, dotRad(v.k) + 0.9) : dotRad(v.k)) + 3, x = VX(v, M.X[h.id]), y = VY(v, M.Y[h.id]);
  hoverRing.hidden = false; hoverRing.style.width = hoverRing.style.height = (2 * r) + 'px';
  hoverRing.style.transform = 'translate(' + (x - r - 0.75).toFixed(1) + 'px,' + (y - r - 0.75).toFixed(1) + 'px)';
}
/* the pinned card: the work's link, its cluster and a close, beside its dot; it follows the dot and hides out of view */
let pinEl = null, pinFor = -1;
function renderPin(force) {
  const i = st.picked;
  if (i < 0 || i >= N) { if (pinEl) { pinEl.remove(); pinEl = null; } pinFor = -1; return; }
  if (pinEl && pinFor === i && !force) return;
  if (pinEl) pinEl.remove();
  const g = CL[M.C[i]];
  pinEl = E('div', { class: 'pin-card', id: 'card', role: 'dialog', 'aria-label': 'The pinned work' },
    E('button', { class: 'pin-x', type: 'button', id: 'card-close', 'aria-label': 'Unpin (Esc)', title: 'Unpin (Esc)', text: '×', onclick: () => pick(-1) }),
    E('ul', { class: 'items' }, itemRow(i)),
    E('div', { class: 'pin-meta' },
      M.TWON[i] >= 0 ? E('span', { text: 'Its arXiv preprint ' + M.ID[M.TWON[i]] + ' appeared in ' + monthName(M.MO[M.TWON[i]]) + '.' }) : null,
      E('span', null, 'Cluster ', E('button', { class: 'linkbtn', type: 'button', title: 'Open the cluster', text: g.code + ' ' + g.name, onclick: () => { pick(-1); openPlace('c', g.id, 'card'); } }), '.')));
  document.body.append(pinEl); pinFor = i;
  trace('panel', 'pinned card ' + M.ID[i], 'a click on a work');
  placePin();
}
function placePin() {
  if (!pinEl || st.picked < 0 || !st.view) return;
  const v = st.view, cr = glc.getBoundingClientRect(), x = VX(v, M.X[st.picked]), y = VY(v, M.Y[st.picked]);
  const on = x > v.ins.l && x < v.W - v.ins.r && y > v.ins.t && y < v.H - v.ins.b;
  pinEl.hidden = !on; if (!on) return;
  const w = pinEl.offsetWidth, h = pinEl.offsetHeight;
  let L = x + 16; if (L + w > v.W - v.ins.r - 8) L = x - 16 - w;
  if (L < v.ins.l + 4) L = Math.max(4, (v.W - w) / 2);
  let T = Math.max(v.ins.t + 8, Math.min(v.H - v.ins.b - h - 8, y - 18));
  if (phone() && L + w > x - 10 && L < x + 10) T = y + 22 + h < v.H - v.ins.b ? y + 22 : Math.max(v.ins.t + 4, y - 22 - h);   // on a phone the card never covers its own dot
  pinEl.style.left = Math.round(cr.left + L) + 'px'; pinEl.style.top = Math.round(cr.top + T) + 'px';
}
/* the legend, top right: what colour and size mean, and one line per lens that fades dots */
function paintLegend() {
  const key = $('legend'), sw = (col, text, n) => E('span', { class: 'sw' }, E('span', { text }), n != null ? E('span', { class: 'num', text: int(n) }) : null, E('span', { class: 'dt', style: { background: col } }));
  const sizes = [TERMS[Math.floor(TN0 * 0.8)][3], TERMS[Math.floor(TN0 * 0.3)][3], TERMS[0][3]], idx = sizes.map((n) => TERMS.findIndex((q) => q[3] === n));
  const parts = [E('div', { class: 'lg' }, E('span', { class: 'lg-h', text: 'ONE DOT PER WORK' }), sw(COL.side[0], SIDE_NAME[0], SIDE_WORKS[0]), sw(COL.side[1], SIDE_NAME[1], SIDE_WORKS[1])),
    E('div', { class: 'lg' }, E('span', { class: 'lg-h', text: 'WORD SIZE: ITS WORKS THERE' }), E('span', { class: 'sizes' }, ...idx.map((j, k) => E('span', { style: { font: TWT[j] + ' ' + termFS(j, 1).toFixed(1) + 'px ' + SANS, color: TCOL[j] }, text: int(sizes[k]) }))))];
  const extra = [];
  if (J.lean) extra.push('Tint: a place where one side is 2 times or more as common as the other, each against its own total');
  if (TM.tm === 'decay') extra.push('Fainter dots are older (half-life ' + TM.hl + ' months)');
  else if (st.win[0] > 0 || st.win[1] < LASTM) extra.push('Faded: outside ' + winText(st.win));
  if (st.lens.side !== 'all') extra.push('Faded: ' + (st.lens.side === 'r' ? 'industry and builders' : 'research') + ' (side lens)');
  if (st.lens.src) extra.push('Faded: all but ' + gByKey.get(st.lens.src).label + ' (source lens)');
  if (extra.length) parts.push(E('div', { class: 'lg' }, ...extra.map((t) => E('span', { class: 'sw', style: { maxWidth: '230px' }, text: t }))));
  key.replaceChildren(...parts);
}
/* where you are, bottom centre once zoomed in: the region and cluster at the middle, the works in view (at most every 100 ms) */
let crumbKey = '', crumbAt = 0, crumbT = 0;
function crumbSoon() {
  const now = performance.now();
  if (now - crumbAt >= 100) { crumbAt = now; clearTimeout(crumbT); crumbT = 0; paintCrumb(); return; }
  if (!crumbT) crumbT = setTimeout(() => { crumbT = 0; crumbAt = performance.now(); paintCrumb(); }, 100 - (now - crumbAt));
}
function paintCrumb() {
  const el = $('crumb'), v = st.view;
  if (!el || !v) return;
  if (v.k < 1.8) { if (!el.hidden) { el.hidden = true; crumbKey = ''; } return; }
  const o = ownerAtWorld(v.cx, v.cy), r = visRect(v);
  let n = 0;
  for (const i of ORDER) if (M.X[i] >= r[0] && M.X[i] <= r[2] && M.Y[i] >= r[1] && M.Y[i] <= r[3]) n++;
  const k = o + '|' + n;
  if (k === crumbKey && !el.hidden) return;
  crumbKey = k; el.hidden = false;
  const kids = [];
  if (o >= 0) {
    const g = CL[o];
    kids.push(E('button', { type: 'button', title: 'Make the region the where: ' + REG[g.region].name, text: CA.clip(REG[g.region].name, 26), onclick: () => openPlace('r', g.region, 'wayfinding') }), E('span', { 'aria-hidden': 'true', text: '›' }),
      E('button', { type: 'button', title: 'Make the cluster the where: ' + g.name, text: g.code + ' ' + CA.clip(g.name, 32), onclick: () => openPlace('c', o, 'wayfinding') }));
  } else kids.push(E('span', { text: 'Open sea' }));
  kids.push(E('span', { class: 'mono', text: int(n) + ' works in view' }));
  el.replaceChildren(...kids);
}
