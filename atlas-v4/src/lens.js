/* lens.js: the lens: a circle at the pointer for a close look. The works
   inside it (in the window and under the lenses) are listed around it, the first by their own signal, in two columns
   left and right of the rim, each on a leader from its dot, in its dots' top-to-bottom order (excentric labels,
   Fekete and Plaisant, CHI 1999, doi:10.1145/302979.303148; the design follows the excentric lens of GUESS by Eytan Adar,
   https://www.cond.org/guess/). Under the rim: how many works, the research and builders split, the clusters most of them
   sit in. Shift + scroll resizes it; plain scroll zooms the map; a click holds it (another frees it); hover its titles
   shows their card; a click on a title pins that work. Drawn on the 2D overlay only: moving it never draws the map.
   On a phone: the Lens button or a long press puts a held lens where the finger is.
   Exports: LP, LOUPE_R, setTool, loupeHit, loupeMove, drawLens. */
const LOUPE_R = [24, 320], LOUPE_H = 17, LOUPE_LH = 15;   // the radius's least and most; a label row's height when rows are counted; a label's line height
/* The numbers the lens is laid out with; the lengths are in CSS px. */
const FULL_TURN = Math.PI * 2;            // arc()'s end angle for a whole circle
const LOUPE_DASH = [5, 4];                // the rim while the lens follows the pointer: 5 on, 4 off (a held lens has a solid rim)
const LOUPE_EDGE = 4;                     // the labels and the stats box stay this far inside the map's insets
const LOUPE_GAP = 14;                     // from the rim out to the label columns: the leaders bend in this gap
const LOUPE_RING = 3;                     // the ring around a named work's dot: its radius is the dot's plus this
/* how many works get a label: one per pxEach of radius (a bigger lens names more), at least `least`; never more than
   two columns of the rows that fit the map's height, and that cap is held between capMin and capMax */
const LOUPE_NAMED = { pxEach: 6, least: 6, capMin: 4, capMax: 28 };
const LOUPE_LINE_W = { desk: 250, phone: 170, min: 60 };   // the widest line of a label, on a wide screen and on a phone; a label is never wrapped narrower than min
const LOUPE_ROOM = { min: 40, pad: 4 };   // a side's room for labels: pad comes off before a label is wrapped to it, and it never counts as less than min
/* a label: at most `lines` lines; its width is its widest line's plus padW, its height its lines' plus padH; `need`
   is added to its width when the lens asks whether a side has room for it */
const LOUPE_LABEL = { lines: 2, padW: 2, padH: 4, need: 8 };
const LP = { on: false, x: 0, y: 0, R: 90, held: false, over: -1, hits: [], stats: null, at: 0 };
function loupeHit(px, py) { for (let k = 0; k < LP.hits.length; k++) { const b = LP.hits[k].box; if (px >= b.x && px <= b.x + b.w && py >= b.y && py <= b.y + b.h) return k; } return -1; }
/* returns true when the map's own hover should run (a held lens, the pointer off its titles) */
function loupeMove(px, py, cx0, cy0) {
  const k = loupeHit(px, py);
  glc.style.cursor = k >= 0 ? 'pointer' : '';
  if (k >= 0) {
    if (k !== LP.over) { LP.over = k; drawOverlayNow(); }
    const i = LP.hits[k].i; if (i !== st.picked) tip.show(tipItem(i), cx0, cy0); else tip.hide();
    return false;
  }
  if (LP.over >= 0) { LP.over = -1; tip.hide(); drawOverlayNow(); }
  if (LP.held) return true;
  LP.x = px; LP.y = py; drawOverlayNow(); return false;
}
const drawOverlayNow = () => { if (!st.view) return; if (LP.on && ztl.size) redraw(); else drawOverlay(st.view); };   // titles when zoomed in make way for the lens: a whole frame
function setTool(t, at) {
  st.tool = t; mapEl.dataset.tool = t; $('tool-lens').setAttribute('aria-pressed', String(t === 'lens'));
  if (t === 'lens' && !LP.on) { LP.at = performance.now(); const v = st.view; LP.x = at ? at[0] : v.ox; LP.y = at ? at[1] : v.oy; LP.R = phone() ? 70 : LP.R; }
  LP.on = t === 'lens'; LP.held = t === 'lens' && (phone() || !!at); LP.over = -1;
  dropHover(t === 'lens' ? 'the lens opened' : 'the tool changed');   // a hover card (the map's or a lens title's) never outlives the tool it came from
  if (t === 'lens') hint(phone() ? 'Lens: tap to move it · tap a title to pin it · the Lens button closes it' : 'Lens: point at works · Shift + scroll resizes it · click holds it · L or Esc closes');
  trace('state', 'tool ' + t, 'the Lens button, key L or a long press'); drawOverlayNow(); paintX();
}
/* a phone: the button first lowers the sheet to its peek, so the Lens opens in the middle of a map with room for it */
$('tool-lens').addEventListener('click', () => { const on = st.tool === 'lens'; if (!on && phone() && st.sheet > 0) setSheet(0); setTool(on ? 'pan' : 'lens'); });
function drawLens(c, v) {
  LP.hits = [];
  if (st.drag && st.drag.kind === 'pan' && st.drag.moved > 3 && !LP.held) return;
  const cx0 = LP.x, cy0 = LP.y, R = LP.R, R2 = R * R, w = st.win, lm = lensMask(), mw = MW(), inside = [], byC = new Map();
  let n = 0, nr = 0;
  const x0 = WX(v, cx0 - R), x1 = WX(v, cx0 + R), y0 = WY(v, cy0 - R), y1 = WY(v, cy0 + R);
  for (const i of ORDER) {
    const X = M.X[i], Y = M.Y[i];
    if (X < x0 || X > x1 || Y < y0 || Y > y1) continue;
    const dx = VX(v, X) - cx0, dy = VY(v, Y) - cy0;
    if (dx * dx + dy * dy > R2 || (lm && !lm[i]) || (!mw && !CA.dotInW(M, i, w))) continue;
    inside.push(i); n++; if (sideOf(i) === 0) nr++; byC.set(M.C[i], (byC.get(M.C[i]) || 0) + 1);
  }
  c.setTransform(dpr, 0, 0, dpr, 0, 0); c.globalAlpha = 1; c.letterSpacing = '0px';
  c.beginPath(); c.arc(cx0, cy0, R, 0, FULL_TURN); c.lineWidth = LP.held ? 1.6 : 1; c.strokeStyle = COL.ink; c.setLineDash(LP.held ? [] : LOUPE_DASH); c.globalAlpha = 0.8; c.stroke(); c.setLineDash([]); c.globalAlpha = 1;
  const i0 = v.ins, top = i0.t + LOUPE_EDGE, bot = v.H - i0.b - LOUPE_EDGE, rd = dotRad(v.k) + LOUPE_RING, rows = Math.floor((bot - top) / LOUPE_H);
  const cap = Math.max(LOUPE_NAMED.capMin, Math.min(LOUPE_NAMED.capMax, rows * 2)), lineW = phone() ? LOUPE_LINE_W.phone : LOUPE_LINE_W.desk;
  const shown = inside.slice().sort(byRank).slice(0, Math.min(cap, Math.max(LOUPE_NAMED.least, Math.round(R / LOUPE_NAMED.pxEach))));
  const labs = [];
  /* a rim label: the source in bold, then the title, in up to two lines (only a longer title ends in an ellipsis) */
  const mwT = (t) => measure(t, 'mark'), lab = (i, fit) => { const head = titleHead(i), hw = measure(head + ' ', 'markB'), W = Math.max(LOUPE_LINE_W.min, Math.min(lineW, fit)), r = wrapLines(titleOf(i), W, LOUPE_LABEL.lines, mwT, hw);
    const tw = Math.max(hw + mwT(r.lines[0]), ...r.lines.slice(1).map(mwT)) + LOUPE_LABEL.padW; return { head, hw, lines: r.lines, tw, h: r.lines.length * LOUPE_LH + LOUPE_LABEL.padH }; };
  const room = { '-1': cx0 - R - LOUPE_GAP - (i0.l + LOUPE_EDGE), '1': v.W - i0.r - LOUPE_EDGE - (cx0 + R + LOUPE_GAP) };
  const wOf = (i) => lab(i, lineW).tw + LOUPE_LABEL.need;
  let sideOfL = (i) => (VX(v, M.X[i]) < cx0 ? -1 : 1);
  const need = (sd) => Math.max(0, ...shown.filter((i) => sideOfL(i) === sd).map(wOf));
  if (phone()) { const sd = room['-1'] > room['1'] ? -1 : 1; sideOfL = () => sd; }   // a phone: one column, on the side with more room
  else if (need(-1) > room['-1'] && room['1'] >= Math.max(need(1), need(-1))) sideOfL = () => 1;
  else if (need(1) > room['1'] && room['-1'] >= Math.max(need(1), need(-1))) sideOfL = () => -1;
  for (const side of [-1, 1]) {
    const fit = Math.max(LOUPE_ROOM.min, room[String(side)] - LOUPE_ROOM.pad);
    let col = shown.filter((i) => sideOfL(i) === side).map((i) => ({ i, x: VX(v, M.X[i]), y: VY(v, M.Y[i]), ...lab(i, fit) })).sort((a, b) => a.y - b.y);
    // as many as the column holds, best ranked first, kept in their top-to-bottom order
    { let hsum = 0; const keep = new Set(); for (const p of col.slice().sort((a, b) => shown.indexOf(a.i) - shown.indexOf(b.i))) { if (hsum + p.h > bot - top) continue; hsum += p.h; keep.add(p); } col = col.filter((p) => keep.has(p)); }
    if (!col.length) continue;
    const mid = col.reduce((a, p) => a + p.y, 0) / col.length, h = col.reduce((a, p) => a + p.h, 0);
    let y = Math.max(top, Math.min(bot - h, mid - h / 2));
    for (const p of col) { p.ly = y + p.h / 2; y += p.h; }
    const ax = cx0 + side * (R + LOUPE_GAP);
    for (const p of col) {
      const bx = side < 0 ? Math.max(i0.l + LOUPE_EDGE, ax - p.tw) : Math.min(v.W - i0.r - LOUPE_EDGE - p.tw, ax);
      labs.push({ ...p, side, bx, ax: side < 0 ? bx + p.tw : bx });
    }
  }
  c.lineWidth = 1;
  for (const L of labs) {
    const ex = L.side < 0 ? L.ax + 3 : L.ax - 3, ly0 = L.ly - (L.lines.length - 1) * LOUPE_LH / 2;
    c.globalAlpha = 0.55; c.strokeStyle = COL.ink; c.beginPath(); c.moveTo(L.x, L.y); c.lineTo(cx0 + L.side * (R + 4), ly0); c.lineTo(ex, ly0); c.stroke();
    c.globalAlpha = 1; c.beginPath(); c.arc(L.x, L.y, rd, 0, FULL_TURN); c.lineWidth = 1.3; c.stroke(); c.lineWidth = 1;
  }
  c.textBaseline = 'middle'; c.textAlign = 'left';
  labs.forEach((L, k) => {
    const B = { x: L.bx - 3, y: L.ly - L.h / 2, w: L.tw + 6, h: L.h }, hot = k === LP.over, ly0 = L.ly - (L.lines.length - 1) * LOUPE_LH / 2;
    c.globalAlpha = 0.94; c.fillStyle = hot ? COL.white : COL.mapbg; c.fillRect(B.x, B.y, B.w, B.h); c.globalAlpha = 1;
    if (hot) { c.lineWidth = 1.2; c.strokeStyle = COL.ink; c.strokeRect(B.x + 0.5, B.y + 0.5, B.w - 1, B.h - 1); }
    c.fillStyle = COL.side[sideOf(L.i)]; c.fillRect(L.bx - 1, ly0 - 4, 3, 8);
    c.fillStyle = COL.ink; c.font = FONTS.markB; c.fillText(L.head + ' ', L.bx + 5, ly0); c.font = FONTS.mark;
    L.lines.forEach((t, n) => c.fillText(t, L.bx + 5 + (n ? 0 : L.hw), ly0 + n * LOUPE_LH));
    LP.hits.push({ i: L.i, box: B, lines: L.lines, head: L.head, maxW: Math.max(LOUPE_LINE_W.min, Math.min(lineW, Math.max(LOUPE_ROOM.min, room[String(L.side)] - LOUPE_ROOM.pad))) });
  });
  const clus = [...byC.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 2).map(([g, k]) => CA.clip(CL[g].name, 30) + ' ' + int(k));
  const l1 = int(n) + (n === 1 ? ' work' : ' works') + (n ? ' · Research ' + Math.round(100 * nr / n) + '% · Builders ' + (100 - Math.round(100 * nr / n)) + '%' : '') + (n > shown.length ? ' · ' + shown.length + ' named' : '');
  const lines = [l1].concat(clus.length ? ['most in ' + clus.join(', ')] : [], [phone() ? 'tap to move it · tap a title to pin it' : LP.held ? 'held: hover its titles · click the map to free it' : 'click to hold it · Shift + scroll resizes']);
  const lw = Math.min(v.W - i0.l - i0.r - 8, Math.max(...lines.map((t, k) => { c.font = k ? FONTS.mark : FONTS.markB; return c.measureText(t).width; })) + 16), lh = 16 * lines.length + 14;   // each line measured in the font it is drawn in (the first is bold)
  for (let k = 0; k < lines.length; k++) { c.font = k ? FONTS.mark : FONTS.markB; while (lines[k].length > 6 && c.measureText(lines[k]).width > lw - 16) lines[k] = lines[k].slice(0, -2).replace(/[\s,·…]+$/, '') + '…'; }
  const sx = Math.max(i0.l + LOUPE_EDGE, Math.min(v.W - i0.r - LOUPE_EDGE - lw, cx0 - lw / 2)), sy = Math.min(bot - lh, cy0 + R + 8);
  LP.box = { x: sx, y: sy, w: lw, h: lh };
  c.fillStyle = COL.white; c.fillRect(sx, sy, lw, lh); c.lineWidth = 1.2; c.strokeStyle = COL.ink; c.strokeRect(sx + 0.5, sy + 0.5, lw - 1, lh - 1);
  if (n) { const bw = lw - 16, rw = bw * nr / n; c.fillStyle = COL.side[0]; c.fillRect(sx + 8, sy + 6, rw, 4); c.fillStyle = COL.side[1]; c.fillRect(sx + 8 + rw, sy + 6, bw - rw, 4); }
  lines.forEach((t, k) => { c.fillStyle = k === lines.length - 1 ? COL.ink2 : COL.ink; c.font = k ? FONTS.mark : FONTS.markB; c.fillText(t, sx + 8, sy + 20 + 16 * k); });
  LP.stats = { n, research: nr, shown: shown.length, clusters: clus, R, held: LP.held };
}
