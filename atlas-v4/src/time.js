/* time.js: the time strip at the bottom of the open map: a range of months (drag across the months, presets, play),
   recency decay (every month, weighted, half-life 3, 6 or 12 months) or quarters. A filter: it fades the dots outside
   and every count follows; the focus never changes. Bars per month: Research and Builders stacked in their colours,
   the focus's works as dark bars.
   On a phone the strip waits behind a button on the map (setTimeOpen).
   Exports: setWindow, shiftWindow, setTimeMode, setTM, togglePlay, stopPlay, renderTimeline, paintWindow, fitPresets, setTimeOpen, paintTimeBtn. */
const tlEl = $('tl'), qsEl = $('qs'), preSeg = $('presets');
const TL = { h: 40, top: 2, bot: 11 };   // h: the strip's height off a phone (30 on one, tlGeom.H)
let tlGeom = null;
const MONTH_TOT = CA.monthWorks(M);
/* the strip's presets */
/* every month, the last two calendar years (here the whole of the data), the last six and three months; a range as long as the data is All */
const YEARS2 = [...new Set(MONTHS.map((m) => m.slice(0, 4)))].slice(-2).map((y) => [y, [MONTHS.findIndex((m) => m.startsWith(y)), MONTHS.findLastIndex((m) => m.startsWith(y))]]);
const PRESETS = [['All', [0, LASTM]], ...YEARS2, ['Last 6 mo', [LASTM - 5, LASTM]], ['Last 3 mo', [LASTM - 2, LASTM]]].filter(([name, w]) => name === 'All' || (w[0] >= 0 && w[1] - w[0] < LASTM));
PRESETS.forEach(([name, w]) => preSeg.append(E('button', { type: 'button', 'aria-pressed': 'false', dataset: { w: w.join('.') }, text: name, onclick: () => { stopPlay(); setWindow(w); } })));
function setWindow(w, quiet) {
  if (!w || !w.every(Number.isFinite)) return;
  if (TM.tm === 'decay') w = [0, LASTM];
  const a = Math.max(0, Math.min(LASTM, Math.min(w[0], w[1]))), b = Math.max(0, Math.min(LASTM, Math.max(w[0], w[1])));
  const was = st.win.join('.');
  st.win = [a, b];
  if (was !== st.win.join('.')) trace('state', 'window ' + winText(st.win), quiet ? 'play or strip' : 'time strip or lens');
  if (quiet) return;
  paintWindow(); paintLegend(); paintTabs(); countsChanged(); scheduleHash();
  schedulePanel();
  $('live').textContent = 'Time range ' + winText(st.win) + '.';
}
/* the panel follows the window one frame after the map and the strip have painted */
let lateRaf = 0, lateT = 0;
function schedulePanel() { cancelAnimationFrame(lateRaf); clearTimeout(lateT); lateRaf = requestAnimationFrame(() => { lateT = setTimeout(() => { lateRaf = 0; renderPanel(true); }, 0); }); }
function shiftWindow(d) {
  if (TM.tm === 'decay') return;
  if (TM.tm === 'q') { setWindow(qWin(Math.max(0, Math.min(QLAST, qOf(st.win[0]) + d)))); return; }
  const w = st.win, len = w[1] - w[0]; let a = w[0] + d; a = Math.max(0, Math.min(LASTM - len, a)); setWindow([a, a + len]);
}
function setTimeMode(tm, hl) {
  stopPlay();
  TM.tm = TM_OK.tm.includes(tm) ? tm : 'win';
  if (hl && TM_OK.hl.includes(String(hl))) TM.hl = String(hl);
  if (TM.tm === 'decay') st.win = [0, LASTM];
  else if (TM.tm === 'q' && qWin(qOf(st.win[0])).join() !== st.win.join()) st.win = qWin(Math.max(0, QLAST - 1));
  paintTM(); renderTimeline(); paintLegend(); paintTabs(); countsChanged(); renderPanel(true); scheduleHash();
}
function setTM(k, v) {
  if (!TM_OK[k] || !TM_OK[k].includes(v)) return;
  if (k === 'tm' || k === 'hl') { setTimeMode(k === 'tm' ? v : 'decay', k === 'hl' ? v : null); layoutOverlays(st.view.W); return; }
  TM[k] = v; paintTM(); if (k === 'f') renderPanel(true); scheduleHash();
}
function paintTM() { paintJig(); const hl = $('hl'); hl.hidden = TM.tm !== 'decay'; for (const b of hl.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.dataset.v === TM.hl)); }
$('hl').addEventListener('click', (e) => { const b = e.target.closest('button[data-v]'); if (b) setTM('hl', b.dataset.v); });
/* play steps a 3-month window month by month to the last month */
let playT = 0;
const PLAY_MS = 1100;
function stopPlay() { if (st.playing) { st.playing = false; clearTimeout(playT); paintPlay(); } }
function togglePlay() { if (st.playing) stopPlay(); else startPlay(); }
function startPlay() {
  if (TM.tm === 'decay') return;
  st.playing = true; paintPlay();
  const w = st.win;
  if (TM.tm === 'q') { if (w[1] >= LASTM) setWindow(qWin(0)); } else if (w[1] - w[0] !== 2 || w[1] >= LASTM) setWindow([0, 2]);
  const tick = () => { if (!st.playing) return; if (st.win[1] >= LASTM) { stopPlay(); return; } shiftWindow(1); st.playSteps = (st.playSteps || 0) + 1; playT = setTimeout(tick, PLAY_MS); };
  playT = setTimeout(tick, PLAY_MS);
}
/* the button's word sits beside two icons; a phone shows the icon, so the word is also its label */
function paintPlay() { const b = $('play'), t = st.playing ? 'Pause' : 'Play'; b.querySelector('.play-t').textContent = t; b.setAttribute('aria-label', t); b.setAttribute('aria-pressed', String(st.playing)); }
$('play').addEventListener('click', togglePlay);
paintPlay();   // the button's name from the start: on a phone it is an icon alone
/* a phone: the strip is closed until its button on the map opens it. It opens over the sheet's peek (the sheet goes
   down for it) and closes with its own X, with the button, or when the sheet comes up. Closing keeps the range: a dot
   on the button says a range is on. A map nobody moved is fitted again to the room that is left. */
function paintTimeBtn() {
  const b = $('time-open'), open = phone() && stripUp(), on = timeOn();
  b.setAttribute('aria-expanded', String(open));   // it opens and closes the strip: expanded says so (page.html draws the held look from it)
  b.dataset.on = on && !open ? '1' : '0';
  b.setAttribute('aria-label', open ? 'Close the time range' : on ? 'Time range, now ' + timeLabel() : 'Time range');
}
function setTimeOpen(on) {
  on = !!on && phone();
  if (on === !!st.timeOpen) { paintTimeBtn(); return; }
  if (on && st.sheet > 0) setSheet(0);
  if (!on) stopPlay();
  const v = st.view, home = v && Math.abs(v.k - 1) < 1e-3 && Math.abs(v.cx - 0.5) < 1e-3 && Math.abs(v.cy - 0.5) < 1e-3;
  st.timeOpen = on; document.body.classList.toggle('time-open', on);
  relayout(); if (home) { st.view = homeView(st.view.W, st.view.H); redraw(); }
  placePin(); paintTimeBtn();
  $('live').textContent = on ? 'Time range open.' : 'Time range closed.';
}
$('time-open').addEventListener('click', () => setTimeOpen(!st.timeOpen));
$('time-x').addEventListener('click', () => setTimeOpen(false));
function renderQuarters() {
  const qt = MONTH_TOT.map((a) => MT.quarters.map((_, q) => a.slice(Math.max(0, 3 * q - Q0), Math.max(0, 3 * q - Q0 + 3)).reduce((x, y) => x + y, 0))), qmax = qt.map((a) => Math.max(1, ...a));
  qsEl.replaceChildren(...MT.quarters.map((_, q) => {
    const w = qWin(q), svg = S('svg', { viewBox: '0 0 100 34', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
    KIND_ORDER.forEach((l, k) => { const hh = 30 * qt[l][q] / qmax[l], step = 95 / KIND_ORDER.length; svg.append(S('rect', { x: 4 + k * step, y: 32 - hh, width: step - 4, height: Math.max(0.5, hh), fill: COL.side[AREA.kinds[l].side], stroke: COL.ink, 'stroke-width': 0.8, 'vector-effect': 'non-scaling-stroke' })); });
    svg.append(S('line', { x1: 0, x2: 100, y1: 32.5, y2: 32.5, stroke: COL.ink, 'stroke-width': 1, 'vector-effect': 'non-scaling-stroke' }));
    const all = qt.reduce((x, a) => x + a[q], 0), short = qShort && q === QLAST;
    const b = E('button', { class: 'qcell', type: 'button', 'aria-pressed': 'false', dataset: { q }, onclick: () => { stopPlay(); setWindow(w); } },
      E('span', { class: 'qn' }, E('span', { text: qName(q) }), short ? E('span', { class: 'mono', text: 'partial' }) : null), svg);
    b.addEventListener('pointermove', (e) => tip.show([E('div', { text: qName(q) + (short ? ' (' + qMonths + ' only)' : '') + ': ' + int(all) + ' works' }),
      E('div', { class: 'tip-sub', text: KIND_ORDER.map((l) => int(qt[l][q]) + ' ' + LUNIT[l] + ' (busiest quarter ' + int(qmax[l]) + ')').join(', ') })], e.clientX, e.clientY));
    b.addEventListener('pointerleave', () => tip.hide());
    return b;
  }));
}
function paintWindow() {
  const mode = TM.tm, q = qOf(st.win[0]), P = phone();
  /* a phone: the range alone, in short words that are never cut ("Mar to May 2025"), and with no range a hint at how to set one */
  $('win-lab').firstChild.textContent = P ? '' : mode === 'decay' ? 'Recency ' : mode === 'q' ? 'Quarter ' : 'Time range ';
  $('win-hint').hidden = !(P && mode === 'win' && !timeOn());
  paintTimeBtn();
  $('win-text').textContent = P ? (mode === 'win' && timeOn() ? winShort(st.win) : timeLabel()) : mode === 'decay' ? 'every month, weighted, half-life ' + TM.hl + ' months' : mode === 'q' ? qName(q) + ' (' + winText(st.win) + (qShort && q === QLAST ? ', the data ends in ' + monthName(LASTM) : '') + ')' : winText(st.win) + ' (' + (st.win[1] - st.win[0] + 1) + (st.win[1] === st.win[0] ? ' month)' : ' months)');
  for (const b of preSeg.children) b.setAttribute('aria-pressed', String(b.dataset.w === st.win.join('.')));
  fitPresets();
  $('win-all').hidden = mode !== 'win' || (st.win[0] === 0 && st.win[1] === LASTM);   // a phone has no presets: this one button brings the whole span back
  for (const b of qsEl.children) b.setAttribute('aria-pressed', String(+b.dataset.q === q && mode === 'q'));
  paintSrcList(); paintX();   // the Filters tab's counts follow the window, and the time chip names it
  if (!tlGeom || mode === 'q') return;
  const { cw } = tlGeom, band = tlEl.querySelector('.band');
  if (band) { band.setAttribute('x', st.win[0] * cw); band.setAttribute('width', (st.win[1] - st.win[0] + 1) * cw); }
  const lm = !isEmpty(st.focus), litM = lm ? fStats().months : null, mw = MW();
  const tot = MONTH_TOT[0].map((_, m) => MONTH_TOT.reduce((s, a) => s + a[m], 0)), mx = Math.max(...tot), ph = (tlGeom.H || TL.h) - TL.top - TL.bot;
  for (const g of tlEl.querySelectorAll('g[data-m]')) {
    const m = +g.dataset.m;
    g.setAttribute('opacity', mw ? String(0.15 + 0.85 * mw[m]) : CA.inW(m, st.win) ? '1' : '0.28');
    const lr = g.querySelector('.lit'), hh = lm ? ph * litM[m] / mx : 0;
    lr.setAttribute('y', TL.top + ph - hh); lr.setAttribute('height', hh);
  }
  $('time-sub').textContent = mode === 'win' ? 'Works per month' + (lm ? '. Dark bars: the works in the focus' : '') + '. Drag across the months to set the time range.' : mode === 'decay' ? 'The line is the weight each month’s works carry: 2^(−age / ' + TM.hl + ').' : 'Click a quarter.';
}
/* a narrow strip (a tablet, a laptop with the panel open): the presets that do not fit beside the range and Play are
   left out, the last first ("Last 3 mo", then "Last 6 mo", then the two years together, then All), so none is cut
   in half */
function fitPresets() {
  const kids = [...preSeg.children], row = preSeg.parentElement;
  for (const b of kids) b.hidden = false;
  preSeg.hidden = TM.tm !== 'win';   // the presets are a range's (recency and quarters have none)
  if (phone() || !row.offsetWidth || preSeg.hidden) return;
  const over = () => preSeg.scrollWidth > preSeg.clientWidth + 1 || row.scrollWidth > row.clientWidth + 1 || kids.some((b) => !b.hidden && b.offsetHeight > kids[0].offsetHeight + 2);
  const years = kids.filter((b) => /^\d/.test(b.textContent)), first = 1 + years.length;
  for (let k = kids.length - 1; k >= first && over(); k--) kids[k].hidden = true;
  if (over()) years.forEach((b) => { b.hidden = true; });
  if (over()) preSeg.hidden = true;   // not even All fits (a phone on its side): the strip keeps its range and Play
}
const tlMonth = (e) => { const r = tlEl.getBoundingClientRect(), W = r.width || (tlGeom ? tlGeom.W : 800); return Math.max(0, Math.min(LASTM, Math.floor((e.clientX - r.left) / W * NM))); };
$('win-all').addEventListener('click', () => { stopPlay(); setWindow([0, LASTM]); });
let brush = null;
tlEl.addEventListener('pointerdown', (e) => { if (TM.tm !== 'win') return; stopPlay(); brush = { m0: tlMonth(e) }; try { tlEl.setPointerCapture(e.pointerId); } catch (err) { /* synthetic */ }
  /* a finger that lands on the strip changes nothing yet: a tap, or a drag that began here by chance, must not narrow the range */
  if (e.pointerType === 'touch') { brush.x0 = e.clientX; brush.y0 = e.clientY; brush.wait = true; return; }
  setWindow([brush.m0, brush.m0]); });
tlEl.addEventListener('pointermove', (e) => {
  const m = tlMonth(e);
  if (brush && brush.wait) { const dx = Math.abs(e.clientX - brush.x0), dy = Math.abs(e.clientY - brush.y0);
    if (dy >= 6 && dy > dx) { brush = null; return; }   // a finger heading up or down is on its way to the sheet's handle or the map: not a range
    if (dx < 6) return; brush.wait = false; }
  if (brush) { if (st.win[0] !== Math.min(brush.m0, m) || st.win[1] !== Math.max(brush.m0, m)) setWindow([brush.m0, m]); return; }
  if (e.pointerType !== 'mouse') return;
  const parts = MONTH_TOT.map((_, l) => (MONTH_TOT[l][m] ? int(MONTH_TOT[l][m]) + ' ' + LUNIT[l] : null)).filter(Boolean);
  tip.show([E('div', { text: monthName(m) + ': ' + int(MONTH_TOT.reduce((s, a) => s + a[m], 0)) + ' works' }), E('div', { class: 'tip-sub', text: parts.join(', ') }),
    !isEmpty(st.focus) ? E('div', { class: 'tip-sub', text: int(fStats().months[m]) + ' of them in the focus' }) : null], e.clientX, e.clientY);
});
const endBrush = () => { brush = null; };
tlEl.addEventListener('pointerup', endBrush); tlEl.addEventListener('pointercancel', endBrush);
tlEl.addEventListener('pointerleave', () => { if (!brush) tip.hide(); });
function renderTimeline() {
  const W = Math.max(200, Math.round(tlEl.getBoundingClientRect().width || 600)), H = phone() ? 30 : TL.h, mode = TM.tm;
  tlEl.style.display = mode === 'q' ? 'none' : ''; qsEl.hidden = mode !== 'q'; tlEl.dataset.mode = mode;
  preSeg.hidden = mode !== 'win'; $('play').hidden = mode === 'decay';
  if (mode === 'q') { renderQuarters(); paintWindow(); return; }
  tlEl.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
  const sideM = [0, 1].map((sd) => MONTHS.map((_, m) => MONTH_TOT.reduce((n, a, l) => n + (AREA.kinds[l].side === sd ? a[m] : 0), 0)));
  const tot = sideM[0].map((v, m) => v + sideM[1][m]), mx = Math.max(...tot), cw = W / NM, ph = H - TL.top - TL.bot, y = (v) => TL.top + ph - ph * v / mx;
  tlGeom = { W, cw, H };
  const kids = [S('rect', { class: 'band', x: 0, y: 0, width: 0, height: H - TL.bot + 1, fill: mode === 'win' ? COL.band : 'transparent' })], mw = MW();
  /* many months in a narrow strip: the years alone, then every second or fifth year */
  const every = cw * 12 >= 34 ? 1 : cw * 24 >= 34 ? 2 : 5, labelled = (m, mo) => cw * 3 >= 24 || (mo === 1 && +MONTHS[m].slice(0, 4) % every === 0);
  for (let m = 0; m < NM; m++) {
    const g = S('g', { dataset: { m } });
    let acc = 0;
    for (const sd of [0, 1]) { const v = sideM[sd][m]; if (!v) continue; const y0 = y(acc), y1 = y(acc + v); g.append(S('rect', { x: m * cw + 1, y: y1, width: Math.max(1, cw - 2), height: Math.max(0.5, y0 - y1), fill: COL.side[sd], opacity: 0.8 })); acc += v; }
    g.append(S('rect', { class: 'lit', x: m * cw + cw * 0.3, y: y(0), width: cw * 0.4, height: 0, fill: COL.ink }));
    kids.push(g);
    const mo = +MONTHS[m].slice(5);
    /* a phone's months are narrower than the first year's label: it starts at the edge, not half outside it */
    const edge = m === 0 && phone();
    if (mo % 3 === 1 && labelled(m, mo)) kids.push(S('text', { x: edge ? 0 : m * cw + cw / 2, y: H - 2, 'text-anchor': edge ? 'start' : 'middle', class: mo === 1 ? 'yr' : null, text: mo === 1 ? MONTHS[m].slice(0, 4) : MSHORT[mo - 1] }));
  }
  kids.push(S('line', { x1: 0, x2: W, y1: y(0) + 0.5, y2: y(0) + 0.5, stroke: COL.ink, 'stroke-width': 1 }));
  if (mw) kids.push(S('polyline', { points: Array.from(mw).map((v, m) => (m * cw + cw / 2) + ',' + (TL.top + ph - ph * v)).join(' '), fill: 'none', stroke: COL.ink, 'stroke-width': 1.5 }));
  tlEl.replaceChildren(...kids);
  paintWindow();
}
