/* lens.js: the lens: a circle at the pointer for a close look. The works
   inside it (in the window and under the lenses) are listed around it in two columns left and right of the rim, each
   on a leader from its dot, in its dots' top-to-bottom order (excentric labels, Fekete and Plaisant, CHI 1999,
   doi:10.1145/302979.303148; the design follows the excentric lens of GUESS by Eytan Adar, https://www.cond.org/guess/).
   The names go to the works nearest the centre first, since the pointer and the finger aim at the centre: no unnamed
   work in the circle sits nearer the centre than a named one, and among works at nearly one distance (LOUPE_TIE) the
   better ranked one is named. Under the rim: how many works, the research and builders split, the clusters most of
   them sit in. Shift + scroll resizes it; plain scroll zooms the map; a click holds it (another frees it); hover its
   titles shows their card; a click on a title pins that work. On a wide screen a title with a link has a link mark (an
   arrow) at its outer end: a click on the mark opens the link in a new tab and pins nothing. Drawn on the 2D overlay; the map is drawn again only when the
   lens moves off or onto a region name, which keeps out from under it.
   On a phone: the Lens button or a long press puts a held lens where the finger is. Each label stands on its own dot's
   side (a side with too little room hands its labels to the other); a leader runs straight out from its dot to a bend
   just outside the rim, then to its label, so the straight parts are parallel and no two leaders cross. The labels keep
   clear of the map's buttons, a pinned card, the focus's tag and the lens's own card, which is one line under or over
   the rim where no leader runs behind it. No leader is longer than LOUPE_PHONE.lead: near an edge fewer works are
   named. The circle's reach stays inside the open map. The circle keeps its size as it moves (a lens that changed size
   from place to place read as a glitch); when it holds more works than it can name, the nearest the centre are named
   and the card says how many, and that they are the nearest the centre.
   Exports: LP, LOUPE_R, setTool, loupeHit, loupeOnLink, loupeMove, drawLens. */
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
const LOUPE_MARK = 16;                    // a wide screen: the link mark's slot at a title's outer end (a phone has none: too small to tap, and its pinned card has the link)
const LOUPE_TIE = 2;                      // a wide screen: works within the same 2 px ring around the centre are named by rank
/* a phone: a side with less room than col, or than snug while the other side has that, hands its labels to the other side; the leaders bend this far outside the
   rim; the card's height; the margin kept around the buttons, a pinned card and the card; a side's room beyond a
   label's width (label) goes between the rim and the column, up to fan px, and at least fan0 px while the labels keep
   label0 px; the columns stand within reach px of the
   rim, and no leader is longer than lead px */
const LOUPE_PHONE = { col: 72, snug: 100, bend: 4, card: 28, pad: 3, label: 140, fan: 36, fan0: 16, label0: 110, reach: 150, lead: 180 };
/* R: the lens's reach (what the visitor set); Rd: the radius drawn (the same as R) */
const LP = { on: false, x: 0, y: 0, R: 90, Rd: 90, held: false, over: -1, overLink: false, hits: [], rings: [], stats: null, at: 0, box: null };   // rings: the works whose dots are ringed, as drawn; overLink: the pointer is on title over's link mark
function loupeHit(px, py) { for (let k = 0; k < LP.hits.length; k++) { const b = LP.hits[k].box; if (px >= b.x && px <= b.x + b.w && py >= b.y && py <= b.y + b.h) return k; } return -1; }
/* is the point on title k's link mark (its slot, the label's whole height)? */
const loupeOnLink = (k, px, py) => { const b = k >= 0 && LP.hits[k] && LP.hits[k].link; return !!b && px >= b.x && px <= b.x + b.w && py >= b.y && py <= b.y + b.h; };
/* the hover card of a link mark: the title, where the link goes, what a click does */
function tipLink(i) { let host = ''; try { host = new URL(urlOf(i)).hostname.replace(/^www\./, ''); } catch (err) { /* no address: no host line */ }
  return [E('div', { style: { fontWeight: 600 }, text: titleOf(i) }), host ? E('div', { class: 'tip-sub', text: host }) : null, E('div', { class: 'tip-pin', text: 'Click to open in a new tab' })]; }
/* returns true when the map's own hover should run (a held lens, the pointer off its titles) */
function loupeMove(px, py, cx0, cy0) {
  const k = loupeHit(px, py);
  glc.style.cursor = k >= 0 ? 'pointer' : '';
  if (k >= 0) {
    const ln = loupeOnLink(k, px, py);
    if (k !== LP.over || ln !== LP.overLink) { LP.over = k; LP.overLink = ln; drawOverlayNow(); }
    const i = LP.hits[k].i; if (ln) tip.show(tipLink(i), cx0, cy0); else if (i !== st.picked) tip.show(tipItem(i), cx0, cy0); else tip.hide();
    return false;
  }
  if (LP.over >= 0) { LP.over = -1; LP.overLink = false; tip.hide(); drawOverlayNow(); }
  if (LP.held) return true;
  LP.x = px; LP.y = py; drawOverlayNow(); return false;
}
const drawOverlayNow = () => { if (!st.view) return; if (LP.on && ztl.size) redraw(); else drawOverlay(st.view); };   // titles when zoomed in make way for the lens: a whole frame
let lensHinted = false;
function setTool(t, at) {
  st.tool = t; mapEl.dataset.tool = t; $('tool-lens').setAttribute('aria-pressed', String(t === 'lens'));
  if (t === 'lens') firstGesture();   // the lens is a first move too: the intro folds and gives the map's names its room
  if (t === 'lens' && !LP.on) { LP.at = performance.now(); const v = st.view, c = at || focusMid(v) || [v.ox, v.oy]; LP.x = c[0]; LP.y = c[1]; LP.R = phone() ? 70 : LP.R; }
  if ((t === 'lens') !== LP.on && st.focus.where) redraw();   // the open place's titles in place make way for the lens's own (scene.js titleOps), and come back
  LP.on = t === 'lens'; LP.held = t === 'lens' && (phone() || !!at); LP.over = -1; LP.overLink = false;
  if (!LP.on && st.lensObs) { st.lensObs = null; redraw(); }   // the region names the lens covered come back
  dropHover(t === 'lens' ? 'the lens opened' : 'the tool changed');   // a hover card (the map's or a lens title's) never outlives the tool it came from
  if (t === 'lens' && !lensHinted) { lensHinted = true; hint(phone() ? 'Tap to move the lens · tap a title to pin it' : 'Lens: point at works · Shift + scroll resizes it · click holds it · L or Esc closes'); }   // once per page load: after that the toast only covers the map's titles
  trace('state', 'tool ' + t, 'the Lens button, key L or a long press'); drawOverlayNow();
}
/* where the Lens button puts the lens: on the densest part of the open place, phrase or box as it shows on screen
   (the selected work in view with the most selected works within a lens's radius), so the lens opens on what the
   visitor is looking at; with nothing open, the middle of the map. The open area's bottom is the screen's: the
   button lowers the sheet first, and drawLens keeps the circle in the open map */
function focusMid(v) {
  if (isEmpty(st.focus)) return null;
  const fm = fMask(st.focus), lm = lensMask(), mw = MW(), i0 = v.ins, pts = [], R = phone() ? 70 : LP.R, R2 = R * R;
  for (let i = 0; i < N; i++) {
    if (M.TW[i] || fm[i] !== 1 || (lm && !lm[i]) || (!mw && !CA.dotInW(M, i, st.win))) continue;   // shown works only: not those the time range or the sources fade
    const x = VX(v, M.X[i]), y = VY(v, M.Y[i]);
    if (x > i0.l && x < v.W - i0.r && y > i0.t && y < v.H) pts.push(x, y);
  }
  const n = pts.length / 2; if (!n) return null;
  const step = Math.max(1, Math.ceil(n / 300));   // at most 300 candidates, each against every point: a few ms once per press
  let best = 0, bk = 0;
  for (let k = 0; k < n; k += step) { let c = 0; for (let m = 0; m < n; m++) { const dx = pts[2 * m] - pts[2 * k], dy = pts[2 * m + 1] - pts[2 * k + 1]; if (dx * dx + dy * dy <= R2) c++; } if (c > best) { best = c; bk = k; } }
  return [pts[2 * bk], pts[2 * bk + 1]];
}
/* a phone: the button first lowers the sheet to its peek, so the Lens opens in the middle of a map with room for it */
$('tool-lens').addEventListener('click', () => { const on = st.tool === 'lens'; if (!on && phone() && st.sheet > 0) setSheet(0); setTool(on ? 'pan' : 'lens'); });
/* a column's labels, in their order, as near their dots' heights as they go: in one run, or in runs split around the
   holes (the buttons, a pinned card, the lens's card), each run centred on its own dots. Items are [dot y, height];
   returns each label's centre, or null when they do not fit between top and bot */
function stackCol(items, top, bot, holes) {
  const n = items.length; if (!n) return [];
  const segs = []; let a = top;
  for (const [h0, h1] of holes.slice().sort((p, q) => p[0] - q[0])) { if (h0 > a) segs.push([a, Math.min(h0, bot)]); a = Math.max(a, h1); if (a >= bot) break; }
  if (a < bot) segs.push([a, bot]);
  const run = (sg, m, k) => {
    let H = 0, T = 0; for (let j = m; j < k; j++) { H += items[j][1]; T += items[j][0]; }
    if (H > sg[1] - sg[0] + 0.01) return null;
    let y = Math.max(sg[0], Math.min(sg[1] - H, T / (k - m) - H / 2)), cost = 0; const ys = [];
    for (let j = m; j < k; j++) { const cy = y + items[j][1] / 2; ys.push(cy); cost += Math.abs(cy - items[j][0]); y += items[j][1]; }
    return { cost, ys };
  };
  // best[k]: the least cost of the first k labels in the stretches so far; from[s][k]: where stretch s's run began
  let best = new Array(n + 1).fill(Infinity); best[0] = 0; const from = [];
  for (const sg of segs) {
    const cur = best.slice(), fr = best.map(() => -1);
    for (let k = 1; k <= n; k++) for (let m = 0; m < k; m++) { if (best[m] === Infinity) continue; const r = run(sg, m, k); if (r && best[m] + r.cost < cur[k]) { cur[k] = best[m] + r.cost; fr[k] = m; } }
    from.push(fr); best = cur;
  }
  if (best[n] === Infinity) return null;
  const ys = new Array(n); let k = n;
  for (let s = segs.length - 1; s >= 0 && k > 0; s--) { const m = from[s][k]; if (m < 0) continue; run(segs[s], m, k).ys.forEach((y, j) => { ys[m + j] = y; }); k = m; }
  return ys;
}
function drawLens(c, v) {
  LP.hits = []; LP.rings = []; LP.box = null;
  if (st.drag && st.drag.kind === 'pan' && st.drag.moved > 3 && !LP.held) return;
  const P = phone(), cx0 = LP.x;
  let lay = lensLayout(c, v, cx0, LP.y);
  /* a phone: the drawn circle stays inside the open map, so it never runs up under the chips and the find field or
     down under the sheet: a tap near an edge puts the lens as near that edge as its circle goes (laid out again there) */
  for (let k = 0; P && k < 3; k++) {
    const Rd = lay.best.Rd, lo = v.ins.t + Rd, hi = v.H - v.ins.b - Rd, y = hi >= lo ? Math.max(lo, Math.min(hi, lay.cy0)) : (lo + hi) / 2;
    if (Math.abs(y - lay.cy0) < 0.5) break;
    lay = lensLayout(c, v, cx0, y);
  }
  LP.y = lay.cy0;
  const { cy0, R, rd, byC, best, lineW, i0, bot, cardSlots, cardTexts } = lay;
  const { Rd, labs, n, nr } = best, K = labs.length;
  LP.Rd = Rd;
  c.setTransform(dpr, 0, 0, dpr, 0, 0); c.globalAlpha = 1; c.letterSpacing = '0px';
  c.beginPath(); c.arc(cx0, cy0, Rd, 0, FULL_TURN); c.lineWidth = LP.held ? 1.6 : 1; c.strokeStyle = COL.ink; c.setLineDash(LP.held ? [] : LOUPE_DASH); c.globalAlpha = 0.8; c.stroke(); c.setLineDash([]); c.globalAlpha = 1;
  c.lineWidth = 1;
  for (const L of labs) {
    const a = P ? L.axc : L.ax, ex = L.side < 0 ? a + 3 : a - 3, ly0 = L.ly - (L.lines.length - 1) * LOUPE_LH / 2;
    if (!P) L.lead = [[L.x, L.y], [cx0 + L.side * (R + 4), ly0], [ex, ly0]];
    c.globalAlpha = 0.55; c.strokeStyle = COL.ink; c.beginPath(); c.moveTo(L.lead[0][0], L.lead[0][1]); for (const q of L.lead.slice(1)) c.lineTo(q[0], q[1]); c.stroke();
    c.globalAlpha = 1; c.beginPath(); c.arc(L.x, L.y, rd, 0, FULL_TURN); c.lineWidth = 1.3; c.stroke(); c.lineWidth = 1;
    LP.rings.push({ i: L.i, x: L.x, y: L.y, r: rd });   // a listed work's dot is ringed, and only a listed work's
  }
  c.textBaseline = 'middle'; c.textAlign = 'left';
  labs.forEach((L, k) => {
    const B = { x: L.bx - 3, y: L.ly - L.h / 2, w: L.tw + 6, h: L.h }, hot = k === LP.over, ly0 = L.ly - (L.lines.length - 1) * LOUPE_LH / 2;
    const tx = L.bx + (L.side < 0 ? L.mk : 0);   // the text's left edge: a left column's link mark stands at its outer (left) end, before it
    c.globalAlpha = 0.94; c.fillStyle = hot ? COL.white : COL.mapbg; c.fillRect(B.x, B.y, B.w, B.h); c.globalAlpha = 1;
    if (hot) { c.lineWidth = 1.2; c.strokeStyle = COL.ink; c.strokeRect(B.x + 0.5, B.y + 0.5, B.w - 1, B.h - 1); }
    c.fillStyle = COL.side[sideOf(L.i)]; c.fillRect(tx - 1, ly0 - 4, 3, 8);
    c.fillStyle = COL.ink; c.font = FONTS.markB; c.fillText(L.head + ' ', tx + 5, ly0); c.font = FONTS.mark;
    L.lines.forEach((t, m) => c.fillText(t, tx + 5 + (m ? 0 : L.hw), ly0 + m * LOUPE_LH));
    /* the link mark: an arrow up and out, on the first line, in a slot the label's whole height (what a click hits) */
    let link = null;
    if (L.mk) {
      link = L.side < 0 ? { x: B.x, y: B.y, w: L.mk + 1, h: B.h } : { x: L.bx + L.tw - L.mk + 3, y: B.y, w: L.mk, h: B.h };
      const mx = link.x + link.w / 2, a = 3.5, on = hot && LP.overLink;
      c.globalAlpha = on ? 1 : 0.7; c.lineWidth = on ? 1.7 : 1.2; c.strokeStyle = COL.ink; c.beginPath();
      c.moveTo(mx - a, ly0 + a); c.lineTo(mx + a, ly0 - a); c.moveTo(mx - a + 2, ly0 - a); c.lineTo(mx + a, ly0 - a); c.lineTo(mx + a, ly0 + a - 2); c.stroke();
      c.globalAlpha = 1; c.lineWidth = 1;
    }
    LP.hits.push({ i: L.i, box: B, link, lines: L.lines, head: L.head, maxW: Math.max(LOUPE_LINE_W.min, Math.min(lineW, L.fit)) - L.mk, side: L.side, dot: [L.x, L.y], lead: L.lead });
  });
  const clus = [...byC.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 2).map(([g, k]) => CA.clip(CL[g].name, 30) + ' ' + int(k));
  if (P) {   // the phone's card: one line over the research and builders bar
    const C = best.card || cardSlots(Rd, cardTexts(n, nr, K))[0];
    LP.box = { x: C.x, y: C.y, w: C.w, h: C.h };
    c.fillStyle = COL.white; c.fillRect(C.x, C.y, C.w, C.h); c.lineWidth = 1.2; c.strokeStyle = COL.ink; c.strokeRect(C.x + 0.5, C.y + 0.5, C.w - 1, C.h - 1);
    if (n && TWO) { const bw = C.w - 16, rw = bw * nr / n; c.fillStyle = COL.side[0]; c.fillRect(C.x + 8, C.y + 5, rw, 3); c.fillStyle = COL.side[1]; c.fillRect(C.x + 8 + rw, C.y + 5, bw - rw, 3); }
    c.fillStyle = COL.ink; c.font = FONTS.markB; c.fillText(C.text, C.x + 8, C.y + 18);
    LP.stats = { n, research: nr, shown: K, clusters: clus, R: Rd, reach: R, held: LP.held, line: C.text };
    lensObstacles(cx0, cy0, Rd);
    return;
  }
  /* a wide screen's card: the count and the researchers' share in bold, and, when the lens holds more works than it lists,
     a second line that says which it lists, after a ring like the one on each listed dot ("15 nearest the centre
     listed"). How to resize it is in the Lens button's title and the first-use hint, not on every lens */
  const full = cardTexts(n, nr, K)[0], l1 = n > K ? full.slice(0, full.lastIndexOf(' · ')) : full, rule = n > K ? int(K) + ' nearest the centre listed' : '';
  const lines = rule ? [l1, rule] : [l1], ind = (k) => (k ? 14 : 0);   // the second line starts after its ring
  const lw = Math.min(v.W - i0.l - i0.r - 8, Math.max(...lines.map((t, k) => { c.font = k ? FONTS.mark : FONTS.markB; return c.measureText(t).width + ind(k); })) + 16), lh = 16 * lines.length + 14;   // each line measured in the font it is drawn in (the first is bold)
  for (let k = 0; k < lines.length; k++) { c.font = k ? FONTS.mark : FONTS.markB; while (lines[k].length > 6 && c.measureText(lines[k]).width + ind(k) > lw - 16) lines[k] = lines[k].slice(0, -2).replace(/[\s,·…]+$/, '') + '…'; }
  const sy = Math.min(bot - lh, cy0 + R + 8), x0 = i0.l + LOUPE_EDGE, x1 = v.W - i0.r - LOUPE_EDGE - lw;
  /* centred under the circle; when that puts it on a column of titles, moved just clear of that column */
  let sx = Math.max(x0, Math.min(x1, cx0 - lw / 2));
  { const B = labs.map((L) => [L.bx - 3, L.ly - L.h / 2, L.bx + L.tw + 3, L.ly + L.h / 2]).filter((b) => b[1] < sy + lh + 4 && sy - 4 < b[3]), on = (x) => B.some((b) => b[0] < x + lw + 6 && x - 6 < b[2]);
    if (on(sx)) for (const x of [Math.max(0, ...B.filter((b) => b[2] <= cx0).map((b) => b[2])) + 8, Math.min(v.W, ...B.filter((b) => b[0] >= cx0).map((b) => b[0])) - 8 - lw]) if (x >= x0 && x <= x1 && !on(x)) { sx = x; break; } }
  LP.box = { x: sx, y: sy, w: lw, h: lh };
  c.fillStyle = COL.ink; c.fillRect(sx + 3, sy + 3, lw, lh);   // the hard 3 px shadow of what floats over the map (page.html --lift)
  c.fillStyle = COL.white; c.fillRect(sx, sy, lw, lh); c.lineWidth = 1.2; c.strokeStyle = COL.ink; c.strokeRect(sx + 0.5, sy + 0.5, lw - 1, lh - 1);
  if (n && TWO) { const bw = lw - 16, rw = bw * nr / n; c.fillStyle = COL.side[0]; c.fillRect(sx + 8, sy + 6, rw, 4); c.fillStyle = COL.side[1]; c.fillRect(sx + 8 + rw, sy + 6, bw - rw, 4); }
  lines.forEach((t, k) => { c.fillStyle = COL.ink; c.font = k ? FONTS.mark : FONTS.markB; c.fillText(t, sx + 8 + ind(k), sy + 20 + 16 * k); });
  if (rule) { c.beginPath(); c.arc(sx + 8 + Math.min(4.5, rd), sy + 36, Math.min(4.5, rd), 0, FULL_TURN); c.lineWidth = 1.3; c.strokeStyle = COL.ink; c.stroke(); c.lineWidth = 1; }
  LP.stats = { n, research: nr, shown: K, clusters: clus, R, reach: R, held: LP.held, line: full, lines: lines.slice(), card: { ...LP.box } };
  lensObstacles(cx0, cy0, R);
}
/* where the lens's names, leaders and card go with its centre at (cx0, cy0): the works inside, the names chosen, the
   best layout (lay out the phone's or the wide screen's way) */
function lensLayout(c, v, cx0, cy0) {
  const P = phone(), R = LP.R, R2 = R * R, w = st.win, lm = lensMask(), mw = MW(), inside = [], dist = new Map(), byC = new Map();
  const x0 = WX(v, cx0 - R), x1 = WX(v, cx0 + R), y0 = WY(v, cy0 - R), y1 = WY(v, cy0 + R);
  for (const i of ORDER) {
    const X = M.X[i], Y = M.Y[i];
    if (X < x0 || X > x1 || Y < y0 || Y > y1) continue;
    const dx = VX(v, X) - cx0, dy = VY(v, Y) - cy0;
    if (dx * dx + dy * dy > R2 || (lm && !lm[i]) || (!mw && !CA.dotInW(M, i, w))) continue;
    inside.push(i); dist.set(i, Math.sqrt(dx * dx + dy * dy)); byC.set(M.C[i], (byC.get(M.C[i]) || 0) + 1);
  }
  const i0 = v.ins, top = i0.t + LOUPE_EDGE, bot = v.H - i0.b - LOUPE_EDGE, rd = dotRad(v.k) + LOUPE_RING, rows = Math.floor((bot - top) / LOUPE_H);
  const cap = Math.max(LOUPE_NAMED.capMin, Math.min(LOUPE_NAMED.capMax, rows * 2)), lineW = P ? LOUPE_LINE_W.phone : LOUPE_LINE_W.desk;
  const want = Math.min(inside.length, cap, Math.max(LOUPE_NAMED.least, Math.round(R / LOUPE_NAMED.pxEach)));
  // nearest the centre first: on a phone by distance alone (what is named is what the drawn circle holds), on a wide
  // screen by 2 px rings, the better ranked first within a ring
  const rank = new Map(); inside.slice().sort(byRank).forEach((i, k) => rank.set(i, k));
  const ring = (i) => (P ? dist.get(i) : Math.floor(dist.get(i) / LOUPE_TIE));
  const order = inside.slice().sort((a, b) => ring(a) - ring(b) || rank.get(a) - rank.get(b));
  /* a rim label: the source in bold, then the title, in up to two lines (only a longer title ends in an ellipsis) */
  /* a source name that leaves less than LOUPE_LINE_W.min of the first line (a narrow phone column) has the line to
     itself, and the title takes the line under it; one wider than the column ends in an ellipsis */
  const mwT = (t) => measure(t, 'mark'), lab = (i, fit) => { const mk = P || !hasUrl(i) ? 0 : LOUPE_MARK, W = Math.max(LOUPE_LINE_W.min, Math.min(lineW, fit)) - mk; let head = titleHead(i);   // the link mark's slot comes out of the label's width, so the label is no wider
    if (measure(head + ' ', 'markB') > W) { while (head.length > 2 && measure(head + '… ', 'markB') > W) head = head.slice(0, -1); head = head.trimEnd() + '…'; }   // a source name wider than the column itself
    const hw = measure(head + ' ', 'markB'), own = W - hw < LOUPE_LINE_W.min,
    r = own ? { lines: [''].concat(wrapLines(titleOf(i), W, LOUPE_LABEL.lines - 1, mwT).lines) } : wrapLines(titleOf(i), W, LOUPE_LABEL.lines, mwT, hw);
    const tw = Math.max(hw + mwT(r.lines[0]), ...r.lines.slice(1).map(mwT)) + LOUPE_LABEL.padW + mk; return { head, hw, lines: r.lines, tw, mk, h: r.lines.length * LOUPE_LH + LOUPE_LABEL.padH }; };
  const left = i0.l + LOUPE_EDGE, right = v.W - i0.r - LOUPE_EDGE;
  /* a wide screen: the first K names in two columns, each label on its dot's side unless that side has no room for them */
  const crumb = P ? null : chromeBox('crumb');
  function layDesk(K) {
    const shown = order.slice(0, K), labs = [];
    const room = { '-1': cx0 - R - LOUPE_GAP - left, '1': right - (cx0 + R + LOUPE_GAP) };
    const wOf = (i) => lab(i, lineW).tw + LOUPE_LABEL.need;
    let sideOfL = (i) => (VX(v, M.X[i]) < cx0 ? -1 : 1);
    const need = (sd) => Math.max(0, ...shown.filter((i) => sideOfL(i) === sd).map(wOf));
    if (need(-1) > room['-1'] && room['1'] >= Math.max(need(1), need(-1))) sideOfL = () => 1;
    else if (need(1) > room['1'] && room['-1'] >= Math.max(need(1), need(-1))) sideOfL = () => -1;
    for (const side of [-1, 1]) {
      const fit = Math.max(LOUPE_ROOM.min, room[String(side)] - LOUPE_ROOM.pad);
      const col = shown.filter((i) => sideOfL(i) === side).map((i) => ({ i, x: VX(v, M.X[i]), y: VY(v, M.Y[i]), ...lab(i, fit) })).sort((a, b) => a.y - b.y);
      if (!col.length) continue;
      const ax = cx0 + side * (R + LOUPE_GAP), cw = Math.max(...col.map((p) => p.tw)), cx = side < 0 ? [Math.max(left, ax - cw), ax] : [ax, Math.min(right, ax + cw)];
      /* the wayfinding line stands over the time strip: a column above it ends over it */
      const cb = crumb && crumb.x0 - 6 < cx[1] && cx[0] < crumb.x1 + 6 ? Math.min(bot, crumb.y0 - 4) : bot;
      const mid = col.reduce((a, p) => a + p.y, 0) / col.length, h = col.reduce((a, p) => a + p.h, 0);
      if (h > cb - top) return null;   // the column does not hold them all: fewer names
      let y = Math.max(top, Math.min(cb - h, mid - h / 2));
      for (const p of col) { p.ly = y + p.h / 2; y += p.h; }
      for (const p of col) {
        const bx = side < 0 ? Math.max(left, ax - p.tw) : Math.min(right - p.tw, ax);
        labs.push({ ...p, side, bx, ax: side < 0 ? bx + p.tw : bx, fit });
      }
    }
    return { Rd: R, labs, n: inside.length, nr: inside.filter((i) => sideOf(i) === 0).length };
  }
  /* a phone: the radius drawn. It stays the lens's own whatever it names, so the circle never changes size as it moves */
  const reach = () => R;
  const cut = (K) => K;
  /* a phone: what labels and the card keep out from under: the map's buttons, a pinned card, the chips, the focus's tag */
  const hard = [];
  if (P) {
    if (st.ctl) hard.push([st.ctl.x0, st.ctl.y0, st.ctl.x1, st.ctl.y1]);
    const pc = document.getElementById('card'), g = glc.getBoundingClientRect();
    if (pc && !pc.hidden) { const r = pc.getBoundingClientRect(); if (r.height) hard.push([r.left - g.left, r.top - g.top, r.right - g.left, r.bottom - g.top]); }
    for (const b of st.chipBoxes || []) hard.push(b);
    if (st.introBox) hard.push(st.introBox);
    const t = st.tagRect; if (t) hard.push([t.x, t.y, t.x + t.w, t.y + t.h]);
  }
  const PAD = LOUPE_PHONE.pad, meets = (b, x, y, w2, h2) => x < b[2] + PAD && b[0] - PAD < x + w2 && y < b[3] + PAD && b[1] - PAD < y + h2;
  /* the card's one line: the count and the share by researchers ("26 works · 58% researchers", or "all researchers"
     and "all AI builders"), and, when the lens holds more works than it lists, which it lists: "15 nearest the centre listed" (the
     ringed dots). Its shorter form leaves out the share */
  const cardTexts = (n, nr, K) => { const count = int(n) + (n === 1 ? ' work' : ' works'), named = n > K ? ' · ' + int(K) + ' nearest the centre listed' : '';
    const share = !n || !TWO ? '' : nr === n ? ' · all ' + SIDE_WORDS[0] : !nr ? ' · all ' + SIDE_WORDS[1] : ' · ' + Math.round(100 * nr / n) + '% ' + SIDE_WORDS[0];
    return share ? [count + share + named, count + named] : [count + named]; };
  /* the places the card may take, best first: just under the rim, then just over it; centred on the circle, then
     flush with either side of it, then moved left of what is in the centred one's way, and (edges, when asked) lined
     up with a column of labels, so the leaders pass beside it; then the same in the card's shorter form.
     Each is tried with the labels laid out around it, and the first that no leader runs behind is kept */
  function cardSlots(Rd, texts, edges) {
    const out = [], seen = new Set(), ch = LOUPE_PHONE.card;
    let first = null;
    for (const text of texts) {
      c.font = FONTS.markB; const cw = Math.min(right - left, Math.ceil(c.measureText(text).width) + 16);
      const fitX = (x) => Math.max(left, Math.min(right - cw, x));
      if (!first) first = { x: fitX(cx0 - cw / 2), y: Math.max(top, Math.min(bot - ch, cy0 + Rd + 8)), w: cw, h: ch, text };
      for (const y of [cy0 + Rd + 8, cy0 - Rd - 8 - ch]) {
        const xc = fitX(cx0 - cw / 2), xs = [xc, cx0 - Rd, cx0 + Rd - cw].concat(hard.filter((b) => meets(b, xc, y, cw, ch)).map((b) => b[0] - PAD - cw - 1), (edges || []).map(([sd, ax]) => (sd < 0 ? ax - cw : ax)));
        for (const x0 of xs) { const x = fitX(x0), k = text + Math.round(x) + ',' + Math.round(y); if (seen.has(k)) continue; seen.add(k);
          if (y >= top && y + ch <= bot && !hard.some((b) => meets(b, x, y, cw, ch))) out.push({ x, y, w: cw, h: ch, text }); }
      }
    }
    return out.length ? out : [first];
  }
  /* does a leader (a polyline) run through a box (padded by 2 px)? Each straight part is clipped to the box (Liang and Barsky) */
  const segMeets = (p, q, b) => { let t0 = 0, t1 = 1; const dx = q[0] - p[0], dy = q[1] - p[1];
    for (const [d, e] of [[-dx, p[0] - (b[0] - 2)], [dx, b[2] + 2 - p[0]], [-dy, p[1] - (b[1] - 2)], [dy, b[3] + 2 - p[1]]]) {
      if (Math.abs(d) < 1e-9) { if (e < 0) return false; continue; }
      const t = e / d; if (d < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; }
    }
    return t0 <= t1; };
  const leadMeets = (lead, b) => lead.some((q, k) => k > 0 && segMeets(lead[k - 1], q, b));
  const leadLen = (lead) => lead.reduce((a, q, k) => a + (k ? Math.hypot(q[0] - lead[k - 1][0], q[1] - lead[k - 1][1]) : 0), 0);
  function layPhone(K0, inCol) {
    const K = cut(K0), Rd = reach(K);
    const shown = order.slice(0, K);
    let n = 0, nr = 0; for (const i of order) { if (dist.get(i) > Rd) break; n++; if (sideOf(i) === 0) nr++; }
    /* the leaders stay short: the columns stand within reach px over and under the rim (no further when the lens is
       near the top or the bottom of the map), and no leader is longer than LOUPE_PHONE.lead: fewer names rather than a
       label far from its dot */
    const t0 = Math.max(top, cy0 - Rd - LOUPE_PHONE.reach), t1 = Math.min(bot, cy0 + Rd + LOUPE_PHONE.reach);
    const room = { '-1': cx0 - Rd - LOUPE_GAP - left, '1': right - (cx0 + Rd + LOUPE_GAP) };
    /* the map's buttons stand at the right edge: a right column that can be narrowed to pass left of them keeps its
       full height instead of stopping above them */
    const ctl = st.ctl, clear = ctl ? ctl.x0 - PAD - 1 - (cx0 + Rd + LOUPE_GAP) : 0;
    if (ctl && ctl.x0 > cx0 && clear >= LOUPE_PHONE.snug && clear < room['1'] && ctl.y0 < t1 && ctl.y1 > t0) room['1'] = clear;
    // a side keeps its labels when it has the room for them; a cramped side gives them to a side with room to spare
    const snug = (sd) => room[sd] >= LOUPE_PHONE.snug, has = (sd, o) => room[sd] >= LOUPE_PHONE.col && (snug(sd) || !snug(o));
    const okL = has('-1', '1'), okR = has('1', '-1');
    const own = (i) => (VX(v, M.X[i]) < cx0 ? -1 : 1);
    const sideOfL = okL && okR ? own : okL || (!okR && room['-1'] >= room['1']) ? () => -1 : () => 1;
    const cols = [];
    for (const side of [-1, 1]) {
      /* room the labels do not need goes between the rim and the column, so the leaders fan out instead of running
         side by side in a narrow gap (a small circle with a tall column) */
      const rm = room[String(side)], spare = Math.max(rm - LOUPE_PHONE.fan0 >= LOUPE_PHONE.label0 ? LOUPE_PHONE.fan0 : 0, Math.min(LOUPE_PHONE.fan, rm - LOUPE_PHONE.label)), fit = Math.max(LOUPE_ROOM.min, room[String(side)] - spare - LOUPE_ROOM.pad);
      const col = shown.filter((i) => sideOfL(i) === side).map((i) => ({ i, x: VX(v, M.X[i]), y: VY(v, M.Y[i]), ...lab(i, fit) })).sort((a, b) => a.y - b.y || a.x - b.x);
      if (!col.length) continue;
      const ax = cx0 + side * (Rd + LOUPE_GAP + spare), bend = cx0 + side * (Rd + LOUPE_PHONE.bend);
      for (const p of col) p.bx = side < 0 ? Math.max(left, ax - p.tw) : Math.min(right - p.tw, ax);
      // the column's span, from the leaders' bend out to its widest label: the card must keep out of it to keep out of the leaders
      const bx0 = Math.min(bend, ...col.map((p) => p.bx)) - 3, bx1 = Math.max(bend, ...col.map((p) => p.bx + p.tw)) + 3;
      cols.push({ side, col, ax, bend, bx0, bx1, fit });
    }
    for (const card of cardSlots(Rd, cardTexts(n, nr, K), inCol ? cols.map((q) => [q.side, q.ax]) : null)) {
      const obs = hard.concat([[card.x, card.y, card.x + card.w, card.y + card.h]]), labs = [];
      let fail = false;
      for (const { side, col, ax, bend, bx0, bx1, fit } of cols) {
        const holes = obs.filter((b) => b[0] - PAD < bx1 && bx0 < b[2] + PAD).map((b) => [b[1] - PAD, b[3] + PAD]), items = col.map((p) => [p.y, p.h]);
        /* a column the card stands in: first all on the circle's side of the card, so no leader runs behind it; split
           around the card only when that does not fit */
        const cardIn = card.x - PAD < bx1 && bx0 < card.x + card.w + PAD, under = card.y > cy0;
        const ys = (cardIn && stackCol(items, under ? t0 : card.y + card.h + PAD, under ? card.y - PAD : t1, holes)) || stackCol(items, t0, t1, holes);
        if (!ys) { fail = true; break; }
        for (let k = 0; k < col.length; k++) {
          const p = col[k], ly = ys[k], ly0 = ly - (p.lines.length - 1) * LOUPE_LH / 2, ex = side < 0 ? ax + 3 : ax - 3;
          const sx = side < 0 ? Math.max(bend, p.x - rd) : Math.min(bend, p.x + rd), lead = [[sx, p.y], [bend, p.y], [ex, ly0]];
          if (leadLen(lead) > LOUPE_PHONE.lead || leadMeets(lead, obs[obs.length - 1])) { fail = true; break; }
          labs.push({ ...p, ly, side, ax: side < 0 ? p.bx + p.tw : p.bx, axc: ax, fit, lead });   // axc: the column's inner edge, where every leader of the column ends
        }
        if (fail) break;
      }
      if (!fail) return { Rd, labs, n, nr, card };
    }
    return null;
  }
  // as many names as fit: the most of `want` that lay out whole (fewer names when a column does not hold them)
  const lay = P ? layPhone : layDesk;
  /* a wide screen: fewer names only ever make a column shorter, so the most that fit are found by halving. A phone's
     layout is not monotone in the names (the card moves), so it counts down from `want` */
  let best = lay(want);
  if (!best && P) {
    /* the card stays under or over the circle itself; it lines up with a column of labels only when that names more
       than two works more, or any more when the circle names fewer than four (a lens at the bottom or the top, where
       the labels can only go up or down past the card) */
    const most = (inCol) => { for (let k = want; k >= 0; k--) { const t = layPhone(k, inCol); if (t) return t; } return null; };
    const a = most(false), b = most(true);
    best = !b || (a && (a.labs.length === b.labs.length || (a.labs.length >= 4 && a.labs.length >= b.labs.length - 2))) ? a : b;
  } else if (!best) { let hi = want, lo = 0; best = lay(0); while (hi - lo > 1) { const mid = (lo + hi) >> 1, t = lay(mid); if (t) { best = t; lo = mid; } else hi = mid; } }
  return { cy0, R, rd, byC, best, lineW, i0, bot, cardSlots, cardTexts };
}
/* the lens's circle, its labels and its card, for the map's region names to keep out from under (labels.js): a name
   the lens covers is left out while it is there. The map is drawn again only when a region name shown comes under the
   lens or one it hid comes out from under it, so a lens moving over open map draws nothing but itself */
function lensObstacles(x, y, r) {
  const obs = [[x - r, y - r, x + r, y + r]].concat(LP.hits.map(({ box: b }) => [b.x, b.y, b.x + b.w, b.y + b.h]), LP.box ? [[LP.box.x, LP.box.y, LP.box.x + LP.box.w, LP.box.y + LP.box.h]] : []);
  const under = (b) => obs.some((o) => b[0] < o[2] && o[0] < b[2] && b[1] < o[3] && o[1] < b[3]);
  st.lensObs = obs;
  if (st.drawn.some((L) => L.kind === 'r' && under([L.box.x, L.box.y, L.box.x + L.box.w, L.box.y + L.box.h])) || st.lensHid.some((b) => !under(b))) redraw();
}
