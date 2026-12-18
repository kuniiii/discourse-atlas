/* cards.js: the DOM around the map: item rows, the hover cards (a work, a word, a spot, a region name, a mark), the
   pinned card beside its dot, the hover ring, the legend top right and the wayfinding line.
   Exports: itemRow, rankText, tipFor, renderPin, placePin, placeHoverRing, tipOffTag, paintLegend, crumbSoon. */
/* a work's standing in its own group, in words, and only when it is high: the most viewed, cited or upvoted of its
   group, or in its top tenth ("Top 4% of 880 CHI 2026 papers by citations"). No rank lines for the rest. */
/* the hover cards of a word, a spot and a region count every source and every month: with a filter on they say so */
const allNote = () => { const a = [lensOn() ? 'all sources' : '', timeOn() ? 'all months' : ''].filter(Boolean).join(' and '); return a ? ' Counted over ' + a + '.' : ''; };
const rankText = (i) => {
  if (!M.RK[i]) return null;
  const s = SER[M.SE[i]], c = STREAM[s.stream].count, n = M.RGN[i];
  if (!c || n < 10) return null;
  const what = fill(c.of, { series: s.name });
  if (M.RK[i] === 1) return 'Most ' + c.verb + ' of ' + int(n) + ' ' + what;
  if (M.RK[i] / n > 0.1) return null;
  return 'Top ' + Math.max(1, Math.ceil(100 * M.RK[i] / n)) + '% of ' + int(n) + ' ' + what + ' by ' + c.many;
};
function signalText(i) {
  const c = STREAM[M.STR[i]].count, v = M.SG[i];
  return v == null || !c ? '' : (c.round ? fmt.k(v) : int(v)) + ' ' + (v === 1 && c.one ? c.one : c.many);
}
/* pinned: the pinned card, whose next line has the preprint's link */
function itemRow(i, pinned) {
  const extra = [];
  if (rankText(i)) extra.push(E('span', { class: 'rank', text: rankText(i) }));
  if (M.TWON[i] >= 0 && !pinned) extra.push(E('a', { href: urlOf(M.TWON[i]), target: '_blank', rel: 'noopener', text: 'its arXiv preprint' }));
  if (M.TWOF[i] >= 0) extra.push(E('a', { href: urlOf(M.TWOF[i]), target: '_blank', rel: 'noopener', text: 'the paper it became' }));
  return E('li', { class: 'item', dataset: { id: M.ID[i] } },
    E('span', { class: 'side-dot', style: { background: COL.side[sideOf(i)] }, title: SIDE_NAME[sideOf(i)] }),
    titleLink(i, null, titleOf(i)),
    E('div', { class: 'item-meta' }, E('span', { text: D.sources[IT.s[i]] || '' }), E('span', { text: fmt.day(M.DT[i]) }),
      signalText(i) ? E('span', { text: signalText(i) }) : null, refOf(i) ? E('span', { class: 'ref', text: refOf(i) }) : null, ...extra));
}
/* the hover cards. A work the pinned one is linked with says which way ("Cites the pinned work", graph.js); row: the
   card of a row in the pinned work's list, where a click keeps the row's line and does not pin */
function tipItem(i, row) {
  const g = CL[M.C[i]], sd = sideOf(i), src = D.sources[IT.s[i]], rel = refRelLine(i);
  return [E('div', { style: { fontWeight: 600 }, text: titleOf(i) }),
    E('div', { class: 'tip-sub' }, E('span', { class: 'tip-side' }, E('i', { style: { background: COL.side[sd] } }), SNAME[M.STR[i]]), ' · ' + [src === 'HN' || src === SNAME[M.STR[i]] ? null : src, fmt.day(M.DT[i]), signalText(i)].filter(Boolean).join(' · ')),
    rel ? E('div', { class: 'tip-sub tip-rel', text: rel }) : null,
    rankText(i) ? E('div', { class: 'tip-sub', text: rankText(i) }) : null,
    refOf(i) ? E('div', { class: 'tip-sub', text: refOf(i) }) : null,
    M.TWON[i] >= 0 ? E('div', { class: 'tip-sub', text: 'Its arXiv preprint (' + monthName(M.MO[M.TWON[i]]) + ') sits on this dot.' }) : null,
    E('div', { class: 'tip-sub', text: 'In ' + g.name + '.' + (CA.dotInW(M, i, st.win) || weighted() ? '' : ' Outside your time range, ' + winShort(st.win) + '.') }),
    E('div', { class: 'tip-pin', text: row ? (st.gxAt === i ? 'Click again to go back' : 'Click to centre it on the map') : phone() ? 'Tap to pin' : AREA.preview ? 'Click to keep it' : 'Click to pin' }),
    !phone() && hasUrl(i) ? E('div', { class: 'tip-pin', text: (ON_MAC ? 'Cmd' : 'Ctrl') + '-click to open in a new tab' }) : null];   // input.js's openTabAt: the pin and the lens stay
}
function tipTerm(j) {
  const q = TERMS[j];
  return [E('div', { style: { fontWeight: 600 }, text: phDisp(q[0]) }),
    E('div', { class: 'tip-sub', text: int(q[3]) + ' of the ' + int(q[5]) + (q[5] === 1 ? ' work that uses it ' : ' works that use it ') + (q[3] === 1 ? 'is' : 'are') + ' here.' }),
    allNote() ? E('div', { class: 'tip-sub', text: allNote().trim() }) : null,
    E('div', { class: 'tip-pin', text: FJ.wc === 'spot' ? 'Click to open the ' + int(spotWhere(j).ids.length) + ' works here' : 'Click to open the place: ' + clusterName(wordCluster(j).c, 40) })];
}
function tipSpot(j) {
  const g = CL[spotCluster(j)];
  return [E('div', { style: { fontWeight: 600 }, text: phDisp(TERMS[j][0]) + ' near ' + spotPlace(j) }),
    E('div', { class: 'tip-sub', text: int(spotWhere(j).ids.length) + ' works around the phrase here' + (g ? ', most in ' + g.name : '') + '.' + allNote() }),
    E('div', { class: 'tip-pin', text: 'Click to open the works around this phrase' })];
}
function regionHits() {
  const wt = st.focus.what; if (!wt) return null;
  return remember('rhits|' + whatKey(wt), () => { const fm = fMask({ where: null, what: wt }), out = new Float64Array(REG.length); for (let v = 0; v < N; v++) if (fm[v]) out[M.REGOF[M.C[v]]]++; return out; });
}
function tipRegion(id) {
  const r = REG[id], hits = regionHits();
  return [E('div', { style: { fontWeight: 600 }, text: r.name }), E('div', { text: (hits ? int(hits[id]) + ' of ' : '') + int(r.works) + ' works' + (hits ? ' say “' + whatName(st.focus.what, 30) + '”' : '') }),
    TWO || allNote() ? E('div', { class: 'tip-sub', text: (TWO ? [0, 1].map((k) => int(r.wlens.reduce((n, x, l) => n + (AREA.kinds[l].side === k ? x : 0), 0)) + ' ' + AREA.by + ' ' + SIDE_WORDS[k]).join(', ') + '.' : '') + allNote() }) : null,
    E('div', { class: 'tip-sub', text: CL.filter((c) => c.region === r.id).length + ' places.' }),
    E('div', { class: 'tip-pin', text: 'Click to open it' })];
}
function tipMark(k) {
  const m = MARKS[k];
  return [E('div', { style: { fontWeight: 600 }, text: m.title + ': ' + m.kind + ' ' + m.text() }), E('div', { class: 'tip-sub', text: m.g }), E('div', { class: 'tip-sub', text: 'Found by code. ' + m.why() }),
    m.model ? E('div', { class: 'tip-sub', text: 'The name is a model’s.' }) : null,
    ['knot', 'edge'].includes(m.key) ? E('div', { class: 'tip-pin', text: 'Click to open the place' }) : m.key === 'bridge' ? E('div', { class: 'tip-pin', text: 'Click to find its works' }) : null];
}
function tipFor(h) { return h.kind === 'i' || h.kind === 'wt' ? tipItem(h.id) : h.kind === 't' ? tipTerm(h.id) : h.kind === 'sp' ? tipSpot(h.id) : h.kind === 'r' ? tipRegion(h.id) : h.kind === 'gn' ? tipNode(h.id) : h.kind === 'm' ? tipMark(h.id) : h.kind === 'cp' ? tipCompass(h.id, h.label) : []; }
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
/* the hover ring on a dot: an SVG circle over the map (DOM, so a hover never draws the map). Its centre is the dot's
   drawn centre: the dot shader puts a dot at VX * dpr canvas pixels, and the canvas shows its round(W * dpr) pixels
   in W css px, so the ring sits at VX * dpr * W / canvas width, unrounded (an SVG circle is drawn at its exact
   centre; a bordered div snaps to the pixel grid, which put the ring up and left of its dot) */
const hoverRing = $('hoverring');
const hoverCircle = (() => { const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg'), c = document.createElementNS(ns, 'circle'); svg.setAttribute('aria-hidden', 'true'); svg.append(c); hoverRing.append(svg); return c; })();
function placeHoverRing() {
  const h = st.hover, v = st.view;
  if (!h || h.kind !== 'i' || h.id === st.picked || st.drag) { hoverRing.hidden = true; return; }
  const fm = focusMask(), r = (fm && fm[h.id] ? Math.max(2.2, dotRad(v.k) + 0.9) : dotRad(v.k)) + 3, c = hoverDotCentre(h.id);
  hoverRing.hidden = false;
  hoverCircle.setAttribute('cx', c[0].toFixed(3)); hoverCircle.setAttribute('cy', c[1].toFixed(3)); hoverCircle.setAttribute('r', (r - 0.75).toFixed(3));   // the stroke's middle: the old ring's 1.5 px border inside 2r
}
/* a dot's drawn centre in css px of the map: the shader's VX * dpr, scaled back by the canvas's real css/pixel ratio */
function hoverDotCentre(i) { const v = st.view; return [VX(v, M.X[i]) * dpr * v.W / (glc.width || 1), VY(v, M.Y[i]) * dpr * v.H / (glc.height || 1)]; }
/* the pinned card: the work's link; its source, date and count with Copy link; its preprint and its place; then (a
   desktop) the works it is linked with and the names it carries (graph.js cardGraph), or (a phone) one line with their
   counts, shown with the sheet at its lowest stop. Beside its dot; it follows the dot and hides out of view */
let pinEl = null, pinFor = -1;
function renderPin(force) {
  const i = AREA.preview ? -1 : st.picked;   // with a Preview tab, that is the card
  if (i < 0 || i >= N) { if (pinEl) { const had = pinEl.contains(document.activeElement); pinEl.remove(); pinEl = null; document.body.style.removeProperty('--pin-h'); markCtl();   /* the map's buttons stand lower again, and are back if they gave way to the card */ if (had) glc.focus({ preventScroll: true }); } pinFor = -1; return; }   // the keyboard goes back to the map, not to nowhere
  if (pinEl && pinFor === i && !force) return;
  const stood = pinEl && pinFor === i && st.gxDock ? [pinEl.style.left, pinEl.style.top] : null;   // the card waits where it stands after a row's click (placePin): a redraw ("N more") keeps that place
  if (pinEl) pinEl.remove();
  if (pinFor !== i) { placePin.side = null; st.refOpen = {}; st.gxAt = -1; st.gxBack = null; st.gxDock = 0; }   // a new pin chooses its side again, and starts with a short list and no row gone to, however it came (a click, the address)
  st.gxRow = -1; tip.hide();   // the rows are new: none is under the pointer until it moves
  const g = CL[M.C[i]], tw = M.TWON[i];
  pinEl = E('div', { class: 'pin-card', id: 'card', role: 'dialog', 'aria-label': 'The pinned work' },
    /* the close mark: the same drawn X as every other close, at every width */
    E('button', { class: 'pin-x', type: 'button', id: 'card-close', 'aria-label': touchy() ? 'Unpin' : 'Unpin (Esc)', title: touchy() ? 'Unpin' : 'Unpin (Esc)', onclick: () => pick(-1) },
      xIcon()),
    E('ul', { class: 'items' }, itemRow(i, true)),
    E('div', { class: 'pin-meta' },
      tw >= 0 ? E('a', { href: urlOf(tw), target: '_blank', rel: 'noopener', text: 'arXiv preprint, ' + monthName(M.MO[tw]) }) : null,   // one link where a link and a sentence said it twice
      E('span', null, 'In ', E('button', { class: 'linkbtn', type: 'button', title: 'Open the place', text: g.name, onclick: () => { pick(-1); openPlace('c', g.id, 'card'); } }))),
    phone() ? pinSum(i) : cardGraph(i));
  document.body.append(pinEl); pinFor = i;
  if (stood) Object.assign(pinEl.style, { left: stood[0], top: stood[1] });
  trace('panel', 'pinned card ' + M.ID[i], 'a click on a work');
  placePin();
  if (!force) dotClear(i);
}
/* a phone: the docked card must not sit on its own dot. When it would, the map slides the dot to the middle of the room
   left above the card: once, at the pin (also at the end of a flight to a found work); after that the map is the visitor's */
function dotClear(i) {
  if (!phone() || !pinEl || pinEl.hidden || !st.view) return;
  const v = (fly && fly.to) || st.view, top = pinEl.getBoundingClientRect().top - glc.getBoundingClientRect().top, y = VY(v, M.Y[i]);
  if (y < top - 16 || top < v.ins.t + 60) return;
  flyTo(clampV({ ...v, cy: v.cy + (y - (v.ins.t + (top - v.ins.t) / 2)) / (v.s0 * v.k) }), 260);
}
/* a phone: a work that was just pinned must show its card. Only when the card itself has no room between the top row
   (and the chips under it) and the half sheet, on a short screen, the sheet goes down to its lowest stop, where the
   card fits. It stays there when the work is unpinned: only the visitor brings the sheet up again */
function pinRoom() {
  if (!phone() || st.picked < 0 || st.sheet !== 1 || !pinEl || !pinEl.hidden || placePin.drag) return;
  setSheet(0); dotClear(st.picked);
}
/* the drawn X of the find field, for the buttons a phone shows it on */
function xIcon() { const s = S('svg', { class: 'ic', viewBox: '0 0 18 18', 'aria-hidden': 'true' }); s.append(S('path', { d: 'M4.75 4.75l8.5 8.5M13.25 4.75l-8.5 8.5' })); return s; }
/* the keyboard follows a work pinned from find to its card: the card is the last element of the page, far behind Tab.
   The card is hidden while its dot is out of view (the frames of the flight there), so this waits for it, about a
   second at most, and gives up when the keyboard has moved on */
function focusPin(n, from) {
  const a = pinEl && pinEl.querySelector('a.item-title');
  n = n || 0; from = from || document.activeElement;
  if (!a || (n && document.activeElement !== from)) return;
  if (!pinEl.hidden) { a.focus({ preventScroll: true }); return; }
  if (n < 60) requestAnimationFrame(() => focusPin(n + 1, from));
}
function placePin() {
  if (!pinEl || st.picked < 0 || !st.view) return;
  if (phone()) {
    /* a phone: the card is docked over the sheet (over the time strip while that is open), not beside its dot, and it
       stays while the map moves; it is away while the sheet is dragged and at the full stop, where there is no map left */
    const up = stripUp(), edge = up ? innerHeight - $('time').getBoundingClientRect().top : sheetH();
    pinEl.hidden = st.sheet > 1 || !!placePin.drag;
    Object.assign(pinEl.style, { left: '', top: 'auto', bottom: Math.round(edge + (up ? 8 : 12)) + 'px' });
    /* the card needs its own height under the top row and the chips for what is applied. Where it has none (a short
       screen with the sheet at half) it waits out of sight, and a new pin lowers the sheet (pinRoom). The map's
       buttons stand above the card; where the card fits but they do not, the buttons give way while the work is
       pinned and the sheet stays where it is (view.js: markCtl) */
    if (!pinEl.hidden) {
      const top = topRow() + 8 + chipRoom(), cardTop = innerHeight - Math.round(edge + (up ? 8 : 12)) - pinEl.offsetHeight;
      if (cardTop < top) pinEl.hidden = true;
    }
    document.body.style.setProperty('--pin-h', pinEl.hidden ? '0px' : (pinEl.offsetHeight + 8) + 'px');
    markCtl();
    return;
  }
  const v = st.view, cr = glc.getBoundingClientRect(), x = VX(v, M.X[st.picked]), y = VY(v, M.Y[st.picked]);
  const on = x > v.ins.l && x < v.W - v.ins.r && y > v.ins.t && y < v.H - v.ins.b;
  /* a row's click sent the map to its work (graph.js visitRow): the card waits where it stood, with its list, wherever
     its dot now is; Back, another pin or Esc ends that. A card that moved under the pointer would lose the list */
  if (st.gxDock && pinEl.style.left) {
    pinEl.hidden = false;
    const b = pinEl.getBoundingClientRect(), over = b.bottom - (innerHeight - 8);   // a longer list ("N more") or a smaller window: the card still ends on the screen
    if (over > 0 && b.top > 8) pinEl.style.top = Math.max(8, b.top - over) + 'px';
    return;
  }
  pinEl.hidden = !on; if (!on) return;
  const w = pinEl.offsetWidth, h = pinEl.offsetHeight, top = (t) => Math.max(v.ins.t + 8, Math.min(v.H - v.ins.b - h - 8, t));
  /* four places: right of the dot, then left, each with the card's top near the dot and with its bottom near it. The
     first that covers none of the listed works' dots and none of their lines; else the one that covers fewest dots,
     then fewest lines. Chosen at the pin and again at another zoom (or when the place no longer fits), so a pan and a
     longer list never make the card jump */
  const C = [[x + 16, y - 18], [x + 16, y + 18 - h], [x - 16 - w, y - 18], [x - 16 - w, y + 18 - h]].map(([l, t]) => [l, top(t)]);
  const fits = (c) => c[0] >= v.ins.l + 4 && c[0] + w <= v.W - v.ins.r - 8, S = placePin.side;
  let k = S && S.i === st.picked && Math.abs(Math.log(S.k / v.k)) < 0.05 && fits(C[S.n]) ? S.n : -1;
  if (k < 0) {
    const ends = GX && !AREA.preview ? refListed(CA.workOf(M, st.picked)).map((e) => [VX(v, M.X[e.i]), VY(v, M.Y[e.i])]) : [];
    let best = null;
    C.forEach((c, n) => { if (!fits(c)) return; const R = [c[0] - 4, c[1] - 4, c[0] + w + 4, c[1] + h + 4], s = [0, 0];
      for (const [ex, ey] of ends) { if (ex > R[0] && ex < R[2] && ey > R[1] && ey < R[3]) s[0]++; else if (segMeetsBox(x, y, ex, ey, R)) s[1]++; }
      if (!best || s[0] < best.s[0] || (s[0] === best.s[0] && s[1] < best.s[1])) best = { n, s }; });
    if (best) { const was = S && S.i === st.picked ? S.n : -1; k = best.n; placePin.side = { i: st.picked, k: v.k, n: k }; if (k !== was) trace('draw', 'pinned card placed ' + ['right, top at the dot', 'right, bottom at the dot', 'left, top at the dot', 'left, bottom at the dot'][k], best.s[0] + ' listed dots and ' + best.s[1] + ' of their lines under it, of ' + ends.length); }
  }
  let L = k >= 0 ? C[k][0] : Math.max(4, (v.W - w) / 2), T = k >= 0 ? C[k][1] : top(y - 18);   // no room either side: the middle, as before
  if (phone() && L + w > x - 10 && L < x + 10) T = y + 22 + h < v.H - v.ins.b ? y + 22 : Math.max(v.ins.t + 4, y - 22 - h);   // on a phone the card never covers its own dot
  pinEl.style.bottom = '';   // a phone turned on its side changes layout: nothing of the docked place may stay
  pinEl.style.left = Math.round(cr.left + L) + 'px'; pinEl.style.top = Math.round(cr.top + T) + 'px';
}
/* whether the segment from (x0, y0) to (x1, y1) passes through the box [l, t, r, b] (Liang-Barsky) */
function segMeetsBox(x0, y0, x1, y1, B) {
  let a = 0, b = 1; const dx = x1 - x0, dy = y1 - y0;
  for (const [p, q] of [[-dx, x0 - B[0]], [dx, B[2] - x0], [-dy, y0 - B[1]], [dy, B[3] - y0]]) {
    if (Math.abs(p) < 1e-9) { if (q < 0) return false; continue; }
    const r = q / p; if (p < 0) a = Math.max(a, r); else b = Math.min(b, r);
    if (a > b) return false;
  }
  return true;
}
/* the legend, top right: what colour and size mean, and one line per lens that fades dots */
const SAMPLE = AREA.sample || 'agents';   // the phrase the key shows as an example
function paintLegend() {
  const key = $('legend'), sw = (col, text, n) => E('span', { class: 'sw' }, E('span', { text }), n != null ? E('span', { class: 'num', text: int(n) }) : null, E('span', { class: 'dt', style: { background: col } }));
  /* the key of the three marks (the two groups, their colours and counts stand in the intro under the title, main.js) */
  const mk = (glyph, text) => E('span', { class: 'sw' }, E('span', { text }), E('span', { class: 'gl' }, glyph));
  const parts = [E('div', { class: 'lg lg-key', id: 'legend-key' },
    mk(E('span', { class: 'g-dots' }, E('i', { class: TWO ? 'g-b' : 'g-r' }), E('i', { class: 'g-r' }), E('i', { class: 'g-r' })), 'One work each. Near means similar text.'),
    mk(E('span', { class: 'g-ph', text: SAMPLE }), 'A phrase, set where its works crowd'),
    mk(E('span', { class: 'g-reg', text: 'REGION' }), 'A region of related works'))];
  const extra = [];
  if (J.lean && TWO) extra.push('Tint: where ' + SIDE_WORDS.join(' or ') + ' lead, ' + LEAN_X + ' times or more');
  if (TM.tm === 'decay') extra.push('Fainter dots are older (half-life ' + TM.hl + ' months)');
  else if (st.win[0] > 0 || st.win[1] < LASTM) extra.push('Faded: outside ' + winText(st.win));
  if (lensOn()) extra.push('Faded: all but ' + srcWords());
  if (extra.length) parts.push(E('div', { class: 'lg lg-note' }, ...extra.map((t) => E('span', { class: 'sw', style: { maxWidth: '230px' }, text: t }))));
  key.replaceChildren(...parts);
  if (st.view) fitLegend();   // what it says changed: as long as it was, it may fit again
}
/* where you are, bottom centre once zoomed in: the region and cluster at the middle, the works in view (at most every 100 ms).
   With a place open, the crumb does not say its name again (the chip and the panel do): the view that frames the place
   shows only its region, and the count of works in view comes back once the view no longer frames it, so it never
   stands next to the place's own count as a second, different number */
let crumbKey = '', crumbAt = 0, crumbT = 0, frameKey = '', frameB = null;
function crumbSoon() {
  const now = performance.now();
  if (now - crumbAt >= 100) { crumbAt = now; clearTimeout(crumbT); crumbT = 0; paintCrumb(); return; }
  if (!crumbT) crumbT = setTimeout(() => { crumbT = 0; crumbAt = performance.now(); paintCrumb(); }, 100 - (now - crumbAt));
}
/* the view frames the open place: its frame (as a fly to it fits it) lies in the open area, give or take 4%, and
   spans half of it or more across or down */
function framesPlace(v, wh) {
  const fk = wh.k + ':' + wh.id;
  if (fk !== frameKey) { frameKey = fk; frameB = whereFrame(wh); }
  const B = frameB, r = visRect(v), aw = r[2] - r[0], ah = r[3] - r[1], sx = 0.04 * aw, sy = 0.04 * ah;
  return B[0] >= r[0] - sx && B[2] <= r[2] + sx && B[1] >= r[1] - sy && B[3] <= r[3] + sy && (B[2] - B[0] >= 0.5 * aw || B[3] - B[1] >= 0.5 * ah);
}
function paintCrumb() {
  const el = $('crumb'), v = st.view;
  if (!el || !v) return;
  if (v.k < 1.8) { if (!el.hidden) { el.hidden = true; crumbKey = ''; } return; }
  const wh = st.focus.where, open = wh && wh.k === 'c' ? wh.id : -1, framed = open >= 0 && framesPlace(v, wh);
  const o = framed ? open : ownerAtWorld(v.cx, v.cy), r = visRect(v);
  let n = 0;
  if (!framed) for (const i of ORDER) if (M.X[i] >= r[0] && M.X[i] <= r[2] && M.Y[i] >= r[1] && M.Y[i] <= r[3]) n++;
  const k = o + '|' + n + '|' + open + '|' + framed;
  if (k === crumbKey && !el.hidden) return;
  crumbKey = k; el.hidden = false;
  const kids = [];
  if (o >= 0) {
    const g = CL[o];
    kids.push(E('button', { type: 'button', title: 'Open the region: ' + REG[g.region].name, text: CA.clip(REG[g.region].name, 26), onclick: () => openPlace('r', g.region, 'wayfinding') }));
    if (o !== open) kids.push(E('span', { 'aria-hidden': 'true', text: '›' }), E('button', { type: 'button', title: 'Open the place: ' + g.name, text: CA.clip(g.name, 36), onclick: () => openPlace('c', o, 'wayfinding') }));
  } else kids.push(E('span', { text: 'Open sea' }));
  if (!framed) kids.push(E('span', { class: 'wv' }, E('span', { class: 'mono', text: int(n) }), ' works in view'));   // the number in mono, the words in the body face
  const b0 = chromeBox('crumb');
  el.replaceChildren(...kids);
  // a new box over a word the last frame drew: one more frame, so the map's words keep out of it (labels.js)
  const b1 = chromeBox('crumb'), moved = !b0 || b0.x0 !== b1.x0 || b0.y0 !== b1.y0 || b0.x1 !== b1.x1 || b0.y1 !== b1.y1;
  if (b1 && moved && st.drawn.some((L) => L.kind !== 'r' && L.box.x < b1.x1 + 4 && b1.x0 - 4 < L.box.x + L.box.w && L.box.y < b1.y1 + 4 && b1.y0 - 4 < L.box.y + L.box.h)) redraw();
}
