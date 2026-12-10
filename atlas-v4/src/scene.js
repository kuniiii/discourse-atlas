/* scene.js: what the map draws over the words, as one op list per frame (render.js runs it): the focus's treatment
   (dim outside with one ink outline, outline only, or halo), its dots in the side colours, the spot's and the what's
   words in ink, a spot's other spots (dashed rings and their names), one tag, the compass's marks, the titles in
   place, the picked dot, the hovered word, a box being drawn. Positions are recomputed per frame (a pan or a zoom only
   moves them); text is sprites rastered once.
   Exports: buildScene, tagAt, TITLE_N, titleHead, underPaper. */
const INK = [0x1E / 255, 0x1E / 255, 0x2E / 255];
const inkA = (a) => [INK[0], INK[1], INK[2], a];
const sideRGBA = (sd, a) => { const c = hexf(COL.side[sd]); return [c[0], c[1], c[2], a]; };
const TITLE_N = 5, TITLE_CLIP = 40, TITLE_H = 18, TITLE_LH = 15, TITLE_W = 250, TITLE_GAP = 3, TITLE_OFF = 12;   // a title in place: up to 2 lines of TITLE_W px
const titleHead = (i) => CA.clip(D.sources[IT.s[i]] || SNAME[M.STR[i]], 18);
/* where the tag goes: above the piece of the focus that holds most works, or above a what's place */
function tagAt(v, f, dots, drawn) {
  const Gm = focusGeom(f), p0 = Gm.pieces[0], word = f.what && f.what.k === 'p' && TERM_OF.has(f.what.t) && drawn.some((L) => L.kind === 't' && L.id === TERM_OF.get(f.what.t));
  /* a phone with a phrase or a question alone and no word of it on the map: no tag. Its chip names it and the Focus
     tab counts it; a count floating over the map read as the label of whatever it landed on */
  if (phone() && !f.where && !word) return null;
  if (p0 && (f.where || Gm.stroke) && (p0.n > 0 || Gm.stroke)) return [VX(v, (p0.b[0] + p0.b[2]) / 2), VY(v, p0.b[1]) - 30, 'c'];   // a place: over its biggest piece
  // a phrase whose word is on the map: the tag names the word, above it
  if (word) { const q = phrasePos(f.what.t); return [VX(v, q[0]), VY(v, q[1]) - 34, 'c']; }
  // else above the works' one clear group in view (the most of them within TAG_GROUP px of one of them); works spread
  // with no such group get no tag: the chip names them, and a tag over one of them read as naming that spot
  const pts = dots.map((i) => [VX(v, M.X[i]), VY(v, M.Y[i])]), R2 = TAG_GROUP * TAG_GROUP;
  let best = [];
  for (const p of pts.length > 400 ? pts.filter((_, k) => k % Math.ceil(pts.length / 400) === 0) : pts) { const g = pts.filter((q) => (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 <= R2); if (g.length > best.length) best = g; }
  if (best.length >= Math.max(3, 0.6 * pts.length)) { let sx = 0, sy = 0, top = Infinity; for (const q of best) { sx += q[0]; top = Math.min(top, q[1]); } return [sx / best.length, top - 34, 'c']; }
  return null;
}
const TAG_GROUP = 60;   // px: how close works stand to count as one group the tag can sit above
function tagOp(v, x, y, name, sub, anchor, ops, slot) {
  const S = tagSprite(slot || 'focus', name, sub), w = S.tw, h = S.th, i0 = v.ins;
  let x0 = anchor === 'c' ? x - w / 2 : x;
  x0 = Math.max(i0.l + 8, Math.min(v.W - i0.r - w - 8, x0));
  let y0 = Math.max(i0.t + 2, Math.min(v.H - i0.b - h - 6, y));
  // the tag stays left of the map's buttons (a phone's, a wider screen's zoom buttons) and, on a wider screen, under the intro
  const ctl = phone() ? st.ctl : chromeBox('zoomctl');
  if (ctl && y0 + h > ctl.y0 - 4 && y0 < ctl.y1 + 4 && x0 + w > ctl.x0 - 6) x0 = Math.max(i0.l + 8, ctl.x0 - 6 - w);
  const ib = phone() || $('intro').dataset.open === '1' ? null : chromeBox('intro');   // an open intro folds out of its way instead (tagClear)
  if (ib && y0 + h > ib.y0 - 4 && y0 < ib.y1 + 4 && x0 + w > ib.x0 - 6 && x0 < ib.x1 + 6 && ib.y1 + 6 + h <= v.H - i0.b - 6) y0 = ib.y1 + 6;
  ops.push({ t: 's', S, x: Math.round(x0), y: Math.round(y0), a: 1 });
  return { x: Math.round(x0), y: Math.round(y0), w, h };
}
/* an overlay's box in the map's px (null when it does not show) */
function chromeBox(id) {
  const el = $(id); if (!el || el.hidden || !el.getClientRects().length) return null;
  const b = el.getBoundingClientRect(), g = glc.getBoundingClientRect();
  return b.width ? { x0: b.left - g.left, y0: b.top - g.top, x1: b.right - g.left, y1: b.bottom - g.top } : null;
}
/* a wider screen, after each frame: an open intro the tag lands on folds to its one line once something is applied
   (as it does when the chips need its room), and the legend folds out of the tag's way */
function tagClear() {
  const t = st.tagRect, ib = chromeBox('intro');
  if (ib && st.intro && !st.gestured && !$('chips').hidden && t.x < ib.x1 && ib.x0 < t.x + t.w && t.y < ib.y1 && ib.y0 < t.y + t.h) { firstGesture(); redraw(); }
  fitLegend(true);
}
/* a word or region name under the paper: the map dims outside the outline and its middle is outside it */
function underPaper(L, v) {
  const fs = st.fscene, f = st.focus;
  if ((L.kind !== 't' && L.kind !== 'r') || !fs || !fs.dim || isEmpty(f)) return false;
  const Gm = focusGeom(f);
  return Gm.stroke && !insideRings(Gm.rings, WX(v, L.box.x + L.box.w / 2), WY(v, L.box.y + L.box.h / 2));
}
/* the focus's works as a list (memoised by focus), for counts and the tag */
const focusList = (f) => remember('fl|' + focusKey(f), () => { const fm = fMask(f), out = []; for (const i of ORDER) if (fm[i]) out.push(i); return out; });
function inkWord(L, ops, underline, alpha) {   // a drawn word again, in ink, above the treatment
  ops.push({ t: 's', S: L.inst.S, x: L.inst.x, y: L.inst.y, scale: L.inst.scale, a: alpha == null ? 1 : alpha, col: INK });
  if (underline) { const fs = termFS(L.id, st.view.k), tw = termW10(L.id) * fs / 10, x = L.inst.x, y = L.inst.y + fs * 0.55 + underline / 2; ops.push({ t: 'l', x0: x - tw / 2, y0: y, x1: x + tw / 2, y1: y, hw: underline / 2, col: inkA(alpha == null ? 1 : alpha) }); }
}

function buildScene(v, U, Lf) {
  const ops = [], drawn = Lf.drawn, f = st.focus, r = dotRad(v.k), rr = Math.max(2.2, r + 0.9);
  st.treat = []; st.tagRect = null; st.fscene = null; st.spotMarks = []; st.titles = []; st.titlesSkipped = []; st.focusDrawn = 0;
  // the quiet dots in view (what pass 0 draws), for atlasWhy and the checks
  { let nd = 0; const fade = dotFade(v.k);
    if (fade >= 0.02) { const vr = [WX(v, -8), WY(v, -8), WX(v, v.W + 8), WY(v, v.H + 8)], fm = focusMask(), lm = lensMask(), mw = MW(), A = dotAlpha(v.k);
      for (const i of ORDER) { const x = M.X[i], y = M.Y[i]; if (x < vr[0] || x > vr[2] || y < vr[1] || y > vr[3] || (fm && fm[i])) continue;
        let a = (lm && !lm[i]) || (!mw && !CA.dotInW(M, i, st.win)) ? 0.12 * fade : A * fade * (mw ? 0.12 + 0.88 * mw[M.MP[i]] : 1); if (Math.round(a * 20) > 0) nd++; } }
    st.dotsDrawn = nd; }
  const d = st.drag && st.drag.kind === 'box' && st.drag.box ? st.drag : null;
  if (d) {   // a box being drawn: its outline and count, in place of the focus until the drag ends
    const B = d.box, x0 = Math.round(VX(v, B[0])) + 0.5, y0 = Math.round(VY(v, B[1])) + 0.5, x1 = Math.round(VX(v, B[2])) + 0.5, y1 = Math.round(VY(v, B[3])) + 0.5, c = inkA(0.9);
    for (const [a, b, e, g] of [[x0, y0, x1, y0], [x1, y0, x1, y1], [x1, y1, x0, y1], [x0, y1, x0, y0]]) ops.push({ t: 'l', x0: a, y0: b, x1: e, y1: g, hw: 0.8, col: c });
    const sub = fmtW(d.n || 0) + (d.n === 1 ? ' work' : ' works');
    st.tagRect = tagOp(v, x0, y0 - 30, 'This box', sub, 'l', ops, 'box');
    st.treat.push({ of: 'drag', kind: 'outline' }); st.treatMax = Math.max(st.treatMax, 1);
    st.fscene = { key: 'drag', drag: true, tag: { ...st.tagRect, name: 'This box', sub }, on: 0 };
  } else if (!isEmpty(f)) {
    const mode = FJ.draw, Gm = focusGeom(f), sh = Gm.stroke && Gm.rings.length > 0, what = !!f.what, paper = hexf(COL.mapbg);
    // 1. the treatment
    if (mode === 'dim') ops.push({ t: 'f', fn: () => {
      if (sh) { stencilFocus(U); fillWhere(0, [paper[0] * DIM, paper[1] * DIM, paper[2] * DIM, DIM]); if (what || f.where.k === 's') fillWhere(1, [paper[0] * DIM_IN, paper[1] * DIM_IN, paper[2] * DIM_IN, DIM_IN]); gl.disable(gl.STENCIL_TEST); }
      else fillWhere(-1, [paper[0] * DIM, paper[1] * DIM, paper[2] * DIM, DIM]);
    } });
    else if (mode === 'halo' && sh) ops.push({ t: 'f', fn: () => {
      setSegStyle(8, 14, [1, 1, 1, 0.55]); drawOutline(U);
      stencilFocus(U); fillWhere(1, [0.2, 0.2, 0.2, 0.2]); gl.disable(gl.STENCIL_TEST);
    } });
    // 2. its works: dots in the side colours, emphasised, at any zoom (under a lens or outside the window faded)
    ops.push({ t: 'f', fn: () => {
      if (mode === 'halo' && (!sh || what)) { drawDots(U, 2, 0.001, 9, { r: 6, col: [1, 1, 1, 0.28] }); drawDots(U, 2, 0.001, 9, { r: 3, col: [1, 1, 1, 0.5] }); }
      drawDots(U, 1, 0.001, 0.5); drawDots(U, 1, 0.5, 9);
      if (mode === 'outline' && what) drawDots(U, 2, 0.001, 9, { r: 2.2, ring: 0.9, col: inkA(0.9) });
    } });
    // the strong dots in view (drawn = counted, the invariant), and the dots in view for the tag
    const vr = [WX(v, -8), WY(v, -8), WX(v, v.W + 8), WY(v, v.H + 8)], lm = lensMask(), mw = MW(), dots = [];
    let on = 0;
    for (const i of focusList(f)) {
      if (M.X[i] < vr[0] || M.X[i] > vr[2] || M.Y[i] < vr[1] || M.Y[i] > vr[3]) continue;
      dots.push(i);
      const a = lm && !lm[i] ? 0.14 : mw ? 0.2 + 0.75 * mw[M.MP[i]] : CA.dotInW(M, i, st.win) ? 0.95 : 0.16;
      if (Math.round(a * 20) / 20 >= 0.5) on++;
    }
    st.focusDrawn = on;
    // 3. the spot's word in ink above the paper; the what's word where it sits in the focus, in ink and underlined
    const ul = [];
    for (const L of drawn) {
      if (L.kind !== 't') continue;
      if (f.where && f.where.k === 's' && L.id === f.where.j) inkWord(L, ops, 0);
      else if (f.what && f.what.k === 'p' && wordInFocus(L.id)) { inkWord(L, ops, 2); ul.push({ j: L.id, x: TERMS[L.id][1], y: TERMS[L.id][2] }); }
    }
    // 4. one ink outline (none for the halo: its light is the edge)
    if (sh && mode !== 'halo') ops.push({ t: 'f', fn: () => { setSegStyle((mode === 'outline' ? 2.2 : 1.6) / 2, 0, inkA(0.9)); drawOutline(U); } });
    if (f.where && f.where.k === 'n') ops.push({ t: 'c', x: VX(v, M.X[f.where.i]), y: VY(v, M.Y[f.where.i]), r: rr + 3.5, sw: 2, stroke: inkA(1) });
    if (f.where && f.where.k === 's') otherSpotOps(v, f.where, ops, drawn);
    // 5. one tag: the name and the count
    const S = fStats(), ta = tagAt(v, f, dots, drawn), [tx, ty, an] = ta || [0, 0, 'c'], tagName = focusTitle(f, f.what ? 20 : f.where && f.where.k === 's' ? 72 : 44);
    let tagSub = tagCount(S);
    if (!phone()) { const z = chromeBox('zoomctl'), room = (z ? z.x0 - 6 : v.W - v.ins.r - 8) - (v.ins.l + 8); if (tagWidth(tagName, tagSub) > room) tagSub = tagCount(S, true); }
    st.tagRect = ta ? tagOp(v, tx, ty, tagName, tagSub, an, ops) : null;
    st.fscene = { key: focusKey(f), mode, shape: sh ? f.where.k : 'dots', stroke: sh && mode !== 'halo', dim: mode === 'dim', tag: ta ? { ...st.tagRect, name: tagName, sub: tagSub, at: [tx, ty, an] } : null, on, inView: dots.length, ul };
    st.treat.push({ of: 'focus', kind: mode, shape: sh ? f.where.k : 'dots' });
    st.treatMax = Math.max(st.treatMax, st.treat.length);
  }
  compassOps(v, ops, drawn);
  gxLines(v, ops, drawn);
  titleOps(v, r, ops, drawn);
  gxNames(v, ops, drawn);
  // the picked dot: a ring and its dot, at any zoom
  if (st.picked >= 0) { const x = VX(v, M.X[st.picked]), y = VY(v, M.Y[st.picked]); ops.push({ t: 'c', x, y, r: Math.max(2.5, r + 1), fill: sideRGBA(sideOf(st.picked), 1) }, { t: 'c', x, y, r: r + 4, sw: 2, stroke: inkA(1) }); }
  // the hovered word (in ink, underlined; under the paper it stays under it) or region name (its outline)
  const h = st.hover;
  if (h && (h.kind === 't' || h.kind === 'r')) {
    const L = drawn.find((q) => q.kind === h.kind && q.id === h.id);
    if (L && h.kind === 't') inkWord(L, ops, 1, underPaper(L, v) ? 1 - DIM : 1);
    else if (L) regRingOps(v, h.id, ops);   // a region name: its region's outline as a hairline (the name turns ink, labels.js)
  }
  return { ops };
}
/* a spot's other spots: the same phrase written elsewhere, a dashed ring of its own radius with its name and count */
function otherSpotOps(v, wh, ops, drawn) {
  const s = v.s0 * v.k;
  for (const j of otherSpots(wh)) {
    const o = spotWhere(j), x = VX(v, o.x), y = VY(v, o.y), rp = Math.max(6, o.r * s);
    if (x + rp < v.ins.l || x - rp > v.W - v.ins.r || y + rp < v.ins.t || y - rp > v.H - v.ins.b) continue;
    ops.push({ t: 'c', x, y, r: rp, sw: 1, stroke: inkA(0.75), dash: [3, 3] });
    // its name in up to two lines (the place's name wraps rather than ending early in an ellipsis), the count after it
    const n = int(o.ids.length), lines = wrapLines(phDisp(o.t) + ' near ' + spotPlace(j), phone() ? 200 : 260, 2, (t) => measure(t, 'markB'), 0).lines, word = lines.join('\n');
    const S = getSprite('sp|' + word + '|' + n, () => rasterNameCount(lines, n)), hh = 18 + (lines.length - 1) * 15, ty = y - rp - hh / 2, w = S.tw;
    ops.push({ t: 's', S, x, y: ty, a: 1, col: INK });
    drawn.push({ kind: 'sp', id: j, box: { x: x - Math.max(w / 2, rp) - 2, y: ty - hh / 2, w: Math.max(w, 2 * rp) + 4, h: rp * 2 + hh } });
    st.spotMarks.push({ j, n: o.ids.length, x, y, rp, head: { x: x - w / 2 - 3, y: ty - hh / 2, w: w + 6, h: hh } });
  }
}
/* titles in place, as callouts: with a place open, its picks (entry.js: calloutWorks; else the panel's first TITLE_N works) get their source
   and title next to their dots; with a spot open, each other spot in view gets its first work. Each group lays its
   labels in two columns, left and right of its works (a work left of the group's middle gets a label on the left), at
   the spot's ring or, for a wide place, beside each dot; a column keeps its dots' top-to-bottom order, pushed apart
   only vertically, so leaders never cross. Side and order come from the works' places, which a pan and a zoom keep,
   so a label slides with its dot. Plates sit above the dots and words; what still overlaps is left out. */
function calloutGroups(v, s) {
  const f = st.focus, out = [], wh = f.where;
  const ring = wh.k === 's' && !f.what ? { x: VX(v, wh.x), y: VY(v, wh.y), R: Math.max(6, wh.r * s) } : null;
  out.push({ grp: 'focus', items: calloutWorks(f).slice(0, TITLE_N), ring });
  if (ring) for (const m of st.spotMarks) { const top = calloutWorks({ where: spotWhere(m.j), what: null }).slice(0, 1); if (top.length) out.push({ grp: 'spot', j: m.j, items: top, ring: { x: m.x, y: m.y, R: m.rp } }); }
  return out;
}
function titleOps(v, r, ops, drawn) {
  const f = st.focus, fs = st.fscene;
  if (!f.where || !fs || fs.drag || LP.on) return;   // the lens names what it covers: two sets of titles would cross
  const s = v.s0 * v.k, i0 = v.ins, open = [i0.l + 4, i0.t + 4, v.W - i0.r - 4, v.H - i0.b - 4], rd = Math.max(2.2, r + 0.9) + 3.5, labs = [], fixed = [];
  if (st.tagRect) fixed.push({ x: st.tagRect.x - 3, y: st.tagRect.y - 3, w: st.tagRect.w + 6, h: st.tagRect.h + 6 });
  if (phone() && st.ctl) fixed.push({ x: st.ctl.x0 - 4, y: st.ctl.y0 - 4, w: st.ctl.x1 - st.ctl.x0 + 8, h: st.ctl.y1 - st.ctl.y0 + 8 });   // a title never sits under the map's buttons
  for (const m of st.spotMarks) if (m.head) fixed.push(m.head);
  if (st.gx) for (const o of st.gx.ends) if (o.show && o.box) fixed.push({ x: o.box[0], y: o.box[1], w: o.box[2] - o.box[0], h: o.box[3] - o.box[1] });   // the names of what it is connected to (graph.js)
  let word = null;
  if (f.where.k === 's') for (const L of drawn) if (L.kind === 't' && L.id === f.where.j) { word = L; fixed.push({ x: L.box.x - 2, y: L.box.y - 2, w: L.box.w + 4, h: L.box.h + 4 }); }
  for (const Gp of calloutGroups(v, s)) {
    const pts = Gp.items.map((i, k) => ({ i, k, x: VX(v, M.X[i]), y: VY(v, M.Y[i]) }));
    const inView = pts.filter((p) => p.x > open[0] && p.x < open[2] && p.y > open[1] && p.y < open[3]);
    for (const p of pts) if (!inView.includes(p) && Gp.grp === 'focus') st.titlesSkipped.push(p.i);
    if (!inView.length) continue;
    const xs = inView.map((p) => p.x), mx = Gp.ring ? Gp.ring.x : (Math.min(...xs) + Math.max(...xs)) / 2, spread = Math.max(...xs) - Math.min(...xs);
    const tcol = Gp.ring ? 1 : Math.max(0, Math.min(1, (360 - spread) / 160));
    for (const side of [-1, 1]) {
      const col = inView.filter((p) => (side < 0 ? p.x < mx : p.x >= mx)).sort((a, b) => a.y - b.y || a.k - b.k);
      if (!col.length) continue;
      const edge = Gp.ring ? Gp.ring.x + side * (Gp.ring.R + TITLE_OFF) : side < 0 ? Math.min(...col.map((p) => p.x)) - TITLE_OFF : Math.max(...col.map((p) => p.x)) + TITLE_OFF;
      col.forEach((p, n) => {
        const head = titleHead(p.i), hw = measure(head + ' ', 'markB'), mwT = (t) => measure(t, 'mark'), lines = wrapLines(titleOf(p.i), phone() ? 180 : TITLE_W, 2, mwT, hw).lines, text = lines.join(' ');
        const w = Math.max(hw + mwT(lines[0]), ...lines.slice(1).map(mwT)) + 2, th = TITLE_H + (lines.length - 1) * TITLE_LH;
        const near = p.x + side * (rd + TITLE_OFF), ax0 = near + tcol * (edge - near);
        const ax = side < 0 ? Math.max(ax0, open[0] + w + 6) : Math.min(ax0, open[2] - w - 6);
        labs.push({ ...p, grp: Gp.grp, j: Gp.j, side, n, head, text, lines, w, th, ax, y0: p.y, ly: p.y, col: Gp.grp + (Gp.j || '') + side });
      });
    }
  }
  const boxOf = (L) => ({ x: (L.side < 0 ? L.ax - L.w : L.ax) - 4, y: L.ly - L.th / 2, w: L.w + 8, h: L.th });
  const ov = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  for (let it = 0; it < 60; it++) {
    let moved = false;
    for (let a = 0; a < labs.length; a++) {
      const A = labs[a];
      for (const F of fixed) if (ov(boxOf(A), F)) { const up = A.y0 < F.y + F.h / 2; A.ly = up ? F.y - A.th / 2 - TITLE_GAP : F.y + F.h + A.th / 2 + TITLE_GAP; moved = true; }
      for (let b = a + 1; b < labs.length; b++) {
        const B = labs[b];
        if (!ov(boxOf(A), boxOf(B))) continue;
        const first = A.col === B.col ? (A.n < B.n ? A : B) : (A.y0 < B.y0 || (A.y0 === B.y0 && a < b) ? A : B), second = first === A ? B : A;
        const need = (first.ly + (first.th + second.th) / 2 + TITLE_GAP - second.ly) / 2;
        first.ly -= need; second.ly += need; moved = true;
      }
      A.ly = Math.max(open[1] + A.th / 2, Math.min(open[3] - A.th / 2, A.ly));
    }
    if (!moved) break;
  }
  const order = labs.slice().sort((p, q) => (p.grp === 'focus' ? 0 : 1) - (q.grp === 'focus' ? 0 : 1) || p.k - q.k), kept = [];
  for (const L of order) { const B = boxOf(L); if (fixed.some((F) => ov(B, F)) || kept.some((K) => ov(B, boxOf(K)))) { if (L.grp === 'focus') st.titlesSkipped.push(L.i); continue; } kept.push(L); }
  for (const L of kept) {   // rings and leaders first, then the plates above everything
    const dx = L.ax - L.x, dy = L.ly - L.y, dl = Math.hypot(dx, dy);
    ops.push({ t: 'c', x: L.x, y: L.y, r: rd, sw: 1.5, stroke: inkA(1) });
    if (dl > rd + 3) ops.push({ t: 'l', x0: L.x + dx / dl * rd, y0: L.y + dy / dl * rd, x1: L.ax, y1: L.ly, hw: 0.5, col: inkA(0.75) });
    L.lead = Math.round(dl);
  }
  for (const L of kept) {
    const B = boxOf(L), bx = L.side < 0 ? L.ax - L.w : L.ax, S = getSprite('tt|' + L.head + '|' + L.lines.join('\n'), () => rasterTitle(L.head, L.lines));
    ops.push({ t: 's', S, x: bx, y: L.ly, a: 1 });
    drawn.push({ kind: 'wt', id: L.i, box: B });
    st.titles.push({ i: L.i, grp: L.grp, j: L.j, rank: L.k + 1, text: L.text, head: L.head, x: L.x, y: L.y, box: B, lead: L.lead, side: L.side });
  }
  if (word) inkWord(word, ops, 0);   // the spot's own word on top of its works' rings
}
