/* ring.js: the ring of names round the middle of the zoomed-in map, while the map moves under the hand.
   What shows: the phrases the map itself labels at this zoom (labels.js placement for the zoom band, the very same
   list) whose place lies off the open map, at most RING.range screens past its edge. A phrase whose label the map shows
   readable on the open map gets no name on the ring. A phrase with several places shows its nearest one.
   Where: each name sits on a true circle round the view's middle, at its place's exact bearing, computed every frame
   (no smoothing, no lag): pan straight towards a name and its phrase comes in along that line. The names move with the
   map, slower than it (the circle is nearer the middle than the places are). A name is a street sign (RING_LOOKS): a plate
   whose tone tells the place's works, a small ink point outside it aimed along the bearing. Where two
   names would overlap, the nearer phrase keeps its spot; the farther one fades and waits RING.back s before it may come
   back. A name under the map's chrome (the intro, the legend, the wayfinding line, chips) fades too.
   How long: the ring comes up when a drag has moved RING.slop px, a flick glides, or a flight from a name runs; it goes
   RING.linger s after the map stops (at once if something else moves the map: a wheel, a pinch). A name joins, only
   while the hand moves the map, when its phrase comes within RING.range screens. It leaves when the map shows the
   phrase's label readable on the open map (the hand-over: for a moment both show), or when the phrase falls behind past
   RING.out screens. At rest nothing moves and nothing joins; a name leaves only for the hand-over.
   A tap or click on a name flies the map to that place at the same zoom; the other names fade at once.
   Drawn on #ov (render.js drawOverlay) by its own frame loop, which runs only while the ring is up or fading.
   Exports: RING, RING_LOOKS, ringLook, ringState, ringPoke, ringDraw, ringHit, ringGo, ringHover, ringGeom, ringDout, ringCands, ringOnMap. */
const RING = { kMin: 4, slop: 10, range: 1.5, out: 2.0, linger: 1.0, fin: 0.15, fout: 0.4, join: 0.2, leave: 0.25, back: 1.0, rFrac: 0.37, rMax: 280, flyMs: 700 };
/* how a name looks: a street sign, a plate with square corners, the phrase's own words spaced as on the map, and a small
   ink point outside it aimed along the bearing (fainter the farther the place). Nothing else on the map is a plate like
   it: a phrase is ink on a halo, a region spaced serif capitals, the chrome white with an ink rule and a lift.
   Every plate is the same white plate with a rule, so the names read as one kind of thing; how many works the place
   holds, against the places the map labels at this zoom (ringRank, 0 to 1), is told by one ordered channel inside it.
   'ramp' (the default): the letters and the rule go from the map's grey to its ink and from 400 to 600 weight, the
   same ramp the map's own phrases use (data.js TCOL, TWT). 'bar' and 'pips' (a test build, ?ring=): the letters stay
   ink and a thin bar under them is as long as the rank, or one to three small squares before them count the tier */
const RING_LOOKS = ['ramp', 'bar', 'pips'], RING_BOX = { padX: 6, padY: 3, gapX: 10, gapY: 6, edge: 14 }, RING_TOP = 0.15;
let ringLookM = (() => { try { const m = new URLSearchParams(location.search).get('ring'); return RING_LOOKS.includes(m) ? m : 'ramp'; } catch (e) { return 'ramp'; } })();
const ringLk = () => RING_BOX;
/* a place's rank by its works among the places the map labels at the zoom's band: the share of them with fewer works
   (ties share the lowest), 0 to 1; its tier 2 from 1 - RING_TOP up, 1 from the middle up, 0 below */
const ringQs = new WeakMap();
function ringRank(j) {
  const P = placement(bandOf(st.view.k));
  let w = ringQs.get(P);
  if (!w) { w = Float64Array.from(P.terms.map((t) => TERMS[t][3])).sort(); ringQs.set(P, w); }
  const n = TERMS[j][3]; let lo = 0, hi = w.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (w[m] < n) lo = m + 1; else hi = m; }
  return w.length > 1 ? Math.min(1, lo / (w.length - 1)) : 1;
}
const ringTierOf = (r) => (r >= 1 - RING_TOP ? 2 : r >= 0.5 ? 1 : 0);
const ringState = { stepV: null, a: 0, state: 'down', names: [], hand: false, restT: -9, hl: -1, obs: null, raf: 0, last: 0, now: 0, flyTo: null, hov: null, hits: [], joins: 0, leaves: 0, drops: 0, why: {} };
const ringClamp = (x, a, b) => Math.max(a, Math.min(b, x));
const ringLerp = (a, b, t) => a + (b - a) * t;
const ringWrap = (a) => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };
const ringBoxC = (cx, cy, w, h) => [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2];
const ringTouch = (b, q, gx, gy) => b[0] < q[2] + gx && b[2] > q[0] - gx && b[1] < q[3] + gy && b[3] > q[1] - gy;
/* the open map: its edges, its middle (where the view's centre is drawn) and the circle's radius; the chrome on it
   (read from the page once when the ring comes up, not every frame: it does not move in a pan) */
function ringGeom(v, fresh) {
  const i = v.ins, l = i.l, t = i.t, r = v.W - i.r, b = v.H - i.b, w = Math.max(1, r - l), h = Math.max(1, b - t);
  if (fresh || !ringState.obs) ringState.obs = regObstacles(phone() ? st.ctl : null).concat(st.chipBoxes || [], st.cornerBox ? [st.cornerBox] : [], st.introBox ? [st.introBox] : []);
  return { l, t, r, b, w, h, cx: v.ox, cy: v.oy, R: Math.round(Math.min(RING.rMax, RING.rFrac * Math.min(w, h))), obs: ringState.obs };
}
/* how far a point is past the open map's edge, in open-map widths and heights (0 on the open map) */
const ringDout = (g, sx, sy) => { const ox = sx < g.l ? g.l - sx : sx > g.r ? sx - g.r : 0, oy = sy < g.t ? g.t - sy : sy > g.b ? sy - g.b : 0; return Math.hypot(ox / g.w, oy / g.h); };
const ringBearing = (g, sx, sy) => Math.atan2(sx - g.cx, -(sy - g.cy));
/* the phrases the map labels on the open map now, readable: their label drawn this frame (st.drawn, labels.js), at
   least 90% of its width inside the open map. These are the map's to name; the ring names none of them */
function ringOnMap(g) {
  const on = new Set(), gb = g.b + (phone() ? 8 : 0);   // a phone's map labels go 8 px lower, just over the sheet (labels.js)
  for (const L of st.drawn) {
    if (L.kind !== 't' || L.a <= 0.5) continue;
    const b = L.box, vw = Math.min(b.x + b.w, g.r) - Math.max(b.x, g.l), vh = Math.min(b.y + b.h, gb) - Math.max(b.y, g.t);
    if (vw >= 0.9 * b.w && vh >= 0.7 * b.h) on.add(TERMS[L.id][0]);
  }
  return on;
}
/* the candidates now: per phrase the map labels at this band (labels.js placement, the very same list), its nearest
   place, unless the map shows that phrase's label on the open map; d is how far the place lies past the open map's edge
   (0 for a place on it whose label is cut by the edge or covered) */
function ringCands(v, g) {
  const P = placement(bandOf(v.k)), best = new Map(), on = ringOnMap(g);
  for (const j of P.terms) {
    const q = TERMS[j], key = q[0]; if (on.has(key)) continue;
    const sx = VX(v, q[1]), sy = VY(v, q[2]), d = ringDout(g, sx, sy);
    if (d > RING.out) continue;
    const b = best.get(key); if (!b || d < b.d) best.set(key, { key, j, d, sx, sy });
  }
  return { best, on };
}
/* a name's text and box: the map's sans, lighter than the map's names */
const RING_WT = [400, 500, 600];
function ringFit(n) { n.rank = ringRank(n.j); n.tier = ringTierOf(n.rank); const z = ringShape(n.txt, ringLookM === 'ramp' ? n.tier : 1); n.font = z.font; n.tr = z.tr; n.w = z.w; n.h = z.h; return n; }
function ringShape(txt, tier) {
  const z = phone() ? 11.5 : 12, tr = PH_TRACK * z, font = RING_WT[tier] + ' ' + z + 'px ' + SANS;
  mctx.font = font; mctx.letterSpacing = tr + 'px'; const w = Math.ceil(mctx.measureText(txt).width - tr); mctx.letterSpacing = '0px';
  return { font, tr, w: w + (ringLookM === 'pips' ? RING_PIP.w : 0), h: Math.ceil(z * 1.3) };
}
/* where a name sits: its middle on the circle at the bearing, kept inside the open map */
function ringPlace(g, n) {
  const L = ringLk(), sn = Math.sin(n.ang), cs = -Math.cos(n.ang), hw = n.w / 2 + L.padX, hh = n.h / 2 + L.padY;
  const cx = ringClamp(g.cx + sn * g.R, g.l + hw + L.edge, g.r - hw - L.edge), cy = ringClamp(g.cy + cs * g.R, g.t + hh + L.edge, g.b - hh - L.edge);
  return { cx, cy, box: [cx - hw, cy - hh, cx + hw, cy + hh] };
}
/* the hand: a drag that pans (past RING.slop px), the glide after a flick, a flight started from a name */
const ringHand = () => !!st.view && st.view.k >= RING.kMin && st.tool === 'pan' && !LP.on &&
  ((!!st.drag && st.drag.kind === 'pan' && st.drag.moved >= RING.slop && !st.drag.long) || !!st.glide || (!!fly && !!ringState.flyTo && fly.to === ringState.flyTo));
function ringStep(dt, now) {
  const R = ringState, v = st.view; if (!v) return;
  const sv = R.stepV, moved = !sv || sv[0] !== v.cx || sv[1] !== v.cy || sv[2] !== v.k || sv[3] !== v.W || sv[4] !== v.H;
  R.now = now; R.stepV = [v.cx, v.cy, v.k, v.W, v.H];
  const hand = ringHand();
  if (!hand && R.hand) R.restT = now;
  R.hand = hand;
  if (R.hov && R.state === 'up') R.restT = now;   // a mouse resting on a name keeps the ring
  if (hand && R.state === 'down') { if (R.a <= 0) { R.names = []; R.hl = -1; ringGeom(v, true); } R.state = 'up'; }
  else if (!hand && R.state === 'up' && (now - R.restT >= RING.linger || (moved && sv))) R.state = 'down';   // stopped, or moved by anything but the hand (a wheel, a pinch): it goes
  if (v.k < RING.kMin) R.state = 'down';
  R.a = ringClamp(R.a + (R.state === 'up' ? dt / RING.fin : -dt / RING.fout), 0, 1);
  if (R.state === 'down' && R.a <= 0) { R.names = []; R.hits = []; R.hl = -1; R.flyTo = null; R.hov = null; R.obs = null; return; }
  const g = ringGeom(v);
  if (!hand) {   // at rest, or going: no name joins; one leaves only when the map comes to label its phrase (a label that was
    // still fading in when the hand stopped); a name moves only if the map does (with it, to its bearing)
    const on = ringOnMap(g);
    for (const n of R.names) if (n.want && on.has(n.key)) { n.want = false; n.why = 'gone'; R.leaves++; }
    for (const n of R.names) { if (moved && n.want) { const sx = VX(v, n.x), sy = VY(v, n.y); n.d = ringDout(g, sx, sy); n.ang = ringBearing(g, sx, sy); n.p = ringPlace(g, n); }
      n.a = n.want && R.state === 'up' ? Math.min(1, n.a + dt / RING.join) : Math.max(0, n.a - dt / RING.leave); }
    return;
  }
  /* which names want to show, nearest first; the ones showing before newcomers, so a newcomer never pushes one out */
  const { best } = ringCands(v, g), byKey = new Map(R.names.map((n) => [n.key, n]));
  for (const n of R.names) {
    const c = best.get(n.key);
    if (!c) { if (n.want) { n.want = false; n.why = 'gone'; R.leaves++; } continue; }   // its label on the open map (the hand-over), or behind
    if (c.j !== n.j && n.a <= 0) { n.j = c.j; n.x = TERMS[c.j][1]; n.y = TERMS[c.j][2]; ringFit(n); }   // a hidden name may take its phrase's nearer place
    if (c.j === n.j) { n.d = c.d; n.ang = ringBearing(g, c.sx, c.sy); }
    else { const sx = VX(v, n.x), sy = VY(v, n.y); n.d = ringDout(g, sx, sy); n.ang = ringBearing(g, sx, sy); }
    n.p = ringPlace(g, n);
  }
  for (const c of best.values()) {
    if (byKey.has(c.key) || c.d > RING.range) continue;
    const n = ringFit({ key: c.key, j: c.j, x: TERMS[c.j][1], y: TERMS[c.j][2], txt: termText(c.j), d: c.d, ang: ringBearing(g, c.sx, c.sy), a: 0, want: false, dropT: -9, why: 'new' });
    n.p = ringPlace(g, n); R.names.push(n); byKey.set(n.key, n);
  }
  const LK = ringLk(), order = R.names.filter((n) => best.has(n.key)).sort((p, q) => (q.want - p.want) || (p.d - q.d)), kept = [];
  for (const n of order) {
    const free = !g.obs.some((o) => ringTouch(n.p.box, o, 3, 3)) && !kept.some((m) => ringTouch(n.p.box, m.p.box, LK.gapX, LK.gapY));
    const tapped = R.hl !== -1 && n.key !== R.hl;
    if (n.want) {
      if (!free || tapped) { n.want = false; n.dropT = now; n.why = tapped ? 'tap' : 'overlap'; if (!tapped) R.drops++; R.leaves++; }
      else kept.push(n);
    } else if (free && !tapped && n.d <= RING.range && now - n.dropT >= RING.back) { n.want = true; n.why = 'in'; R.joins++; kept.push(n); }
  }
  for (const n of R.names) n.a = n.want ? Math.min(1, n.a + dt / RING.join) : Math.max(0, n.a - dt / RING.leave);
  // a name that has faded and is no longer a candidate is forgotten (its wait to come back is kept while it is one)
  R.names = R.names.filter((n) => n.a > 0 || n.want || (best.has(n.key) && now - n.dropT < RING.back));
}
/* its own frames, only while the ring is up or fading */
function ringTick(t) {
  const R = ringState; R.raf = 0;
  const dt = Math.min(0.05, Math.max(0, (t - R.last) / 1000)); R.last = t;
  ringStep(dt, t / 1000);
  if (st.view && !raf) drawOverlay(st.view);   // a map frame already asked for draws the overlay itself
  if (R.a > 0 || R.state === 'up' || ringHand()) R.raf = requestAnimationFrame(ringTick);
}
function ringPoke() {
  const R = ringState;
  if (R.raf || !(R.a > 0 || R.state === 'up' || ringHand())) return;
  R.last = performance.now(); R.raf = requestAnimationFrame(ringTick);
}
function ringDraw(c, v) {
  const R = ringState; R.hits = [];
  if (R.a <= 0.005 || !v) return false;
  const sv = R.stepV; if (!sv || sv[0] !== v.cx || sv[1] !== v.cy || sv[2] !== v.k || sv[3] !== v.W || sv[4] !== v.H) ringStep(0, R.now);   // the map moved since the ring's last step: the names follow in this same frame
  const g = ringGeom(v);
  c.save(); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.globalAlpha = R.a; c.letterSpacing = '0px';
  c.strokeStyle = 'rgba(30,30,46,0.24)'; c.lineWidth = 1; c.setLineDash([2, 4]); c.beginPath(); c.arc(g.cx, g.cy, g.R, 0, Math.PI * 2); c.stroke(); c.setLineDash([]);
  c.fillStyle = 'rgba(30,30,46,0.45)'; c.beginPath(); c.arc(g.cx, g.cy, 2.2, 0, 7); c.fill();
  for (const n of R.names) {
    const p = n.p, a = R.a * n.a; if (a <= 0.005 || !p) continue;
    const on = n.key === R.hl || (R.hov && R.hov.key === n.key), far = ringClamp(n.d / RING.range, 0, 1);
    c.globalAlpha = a;
    ringDrawName(c, n, p, on, far);
    if (a > 0.2 && n.want) R.hits.push({ x: p.box[0], y: p.box[1], w: p.box[2] - p.box[0], h: p.box[3] - p.box[1], n });
  }
  c.restore();
  return true;
}
/* where the line from the name's middle along its bearing leaves its box: the side (0 top, 1 right, 2 bottom, 3 left)
   and the point */
function ringExit(n, p) {
  const sn = Math.sin(n.ang), cs = -Math.cos(n.ang), hw = (p.box[2] - p.box[0]) / 2, hh = (p.box[3] - p.box[1]) / 2;
  const tx = Math.abs(sn) > 1e-6 ? hw / Math.abs(sn) : 1e9, ty = Math.abs(cs) > 1e-6 ? hh / Math.abs(cs) : 1e9, t = Math.min(tx, ty);
  return { sn, cs, t, x: p.cx + sn * t, y: p.cy + cs * t, side: tx < ty ? (sn > 0 ? 1 : 3) : (cs > 0 ? 2 : 0) };
}
/* a filled ink point just outside the box, on the line from the middle through the name, aimed along it */
function ringPoint(c, n, p, gap, col, halo) {
  const E = ringExit(n, p);
  c.save(); c.translate(p.cx + E.sn * (E.t + gap), p.cy + E.cs * (E.t + gap)); c.rotate(n.ang);
  c.beginPath(); c.moveTo(-4, 2.2); c.lineTo(0, -3.2); c.lineTo(4, 2.2); c.closePath();
  if (halo) { c.lineJoin = 'round'; c.lineWidth = 3; c.strokeStyle = halo; c.stroke(); }
  c.fillStyle = col; c.fill(); c.restore();
}
/* a name: the white plate and its rule, the words spaced as on the map, the works in the look's channel, the point
   outside; under the pointer or tapped, a rule under the words */
const RING_INK = [hex3('#67625A'), hex3('#1E1E2E')], RING_PIP = { s: 3, gap: 2, w: 3 * 3 + 2 * 2 + 5 };
function ringDrawName(c, n, p, on, far) {
  const [x0, y0, x1, y1] = p.box.map((q) => Math.round(q) + 0.5), M = ringLookM, r = M === 'ramp' ? Math.pow(n.rank, 0.8) : 1;
  const ink = mixc(RING_INK[0], RING_INK[1], r);
  c.fillStyle = '#FFFFFF'; c.beginPath(); c.roundRect(x0, y0, x1 - x0, y1 - y0, 2); c.fill();   // opaque: a title under it never shows through
  c.lineWidth = 1; c.strokeStyle = M === 'ramp' ? 'rgba(30,30,46,' + (0.3 + 0.7 * r).toFixed(3) + ')' : '#1E1E2E'; c.stroke();
  const tx = p.cx + (M === 'pips' ? RING_PIP.w / 2 : 0);
  c.fillStyle = ink; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = n.font; c.letterSpacing = n.tr.toFixed(2) + 'px';
  c.fillText(n.txt, tx + n.tr / 2, p.cy + 0.5); c.letterSpacing = '0px';
  const tw = n.w - (M === 'pips' ? RING_PIP.w : 0);
  if (M === 'bar') { c.fillStyle = 'rgba(30,30,46,0.18)'; c.fillRect(tx - tw / 2, y1 - 3, tw, 1.5); c.fillStyle = '#1E1E2E'; c.fillRect(tx - tw / 2, y1 - 3, Math.max(2, tw * n.rank), 1.5); }
  if (M === 'pips') { const S = RING_PIP, px = tx - tw / 2 - S.w + 1, py = Math.round(p.cy - S.s / 2);
    for (let k = 0; k < 3; k++) { c.fillStyle = k <= n.tier ? '#1E1E2E' : 'rgba(30,30,46,0.2)'; c.fillRect(px + k * (S.s + S.gap), py, S.s, S.s); } }
  c.fillStyle = ink;
  if (on) c.fillRect(tx - tw / 2, y1 - (M === 'bar' ? 5 : 3.5), tw, 1);
  ringPoint(c, n, p, 6, 'rgba(30,30,46,' + ringLerp(0.95, 0.5, far) + ')', 'rgba(238,234,224,0.9)');   // farther: the point fainter
}
/* a test build: another look; the names showing take its shape at once */
function ringLook(m) {
  if (m && RING_LOOKS.includes(m)) { ringLookM = m; for (const n of ringState.names) ringFit(n); ringState.stepV = null; if (st.view) drawOverlay(st.view); }
  return ringLookM;
}
/* a name under the pointer (a finger's box is at least 44 px each way), nearest first */
function ringHit(px, py) {
  if (ringState.a <= 0.2) return null;   // a ring that is gone or going takes no tap
  let best = null;
  for (const h of ringState.hits) {
    const ex = Math.max(0, (44 - h.w) / 2), ey = Math.max(0, (44 - h.h) / 2);
    if (px > h.x - ex && px < h.x + h.w + ex && py > h.y - ey && py < h.y + h.h + ey) { const d = Math.hypot(px - (h.x + h.w / 2), py - (h.y + h.h / 2)); if (!best || d < best.d) best = { n: h.n, d }; }
  }
  return best ? best.n : null;
}
/* a mouse resting on a name: it turns ink, the pointer is a hand, and the ring stays while it rests there */
function ringHover(px, py) {
  const R = ringState, n = R.a > 0.2 ? ringHit(px, py) : null, was = R.hov;
  R.hov = n; glc.style.cursor = n ? 'pointer' : '';
  if (n !== was) { if (n) tip.hide(); ringPoke(); if (st.view) drawOverlay(st.view); }
  return !!n;
}
/* fly to a name's place at the same zoom; the others fade at once */
function ringGo(n) {
  const R = ringState, v = st.view;
  trace('input', 'ring name ' + n.txt, 'the map flies there');
  R.hl = n.key; R.hov = null; glc.style.cursor = '';
  const to = clampV({ ...v, cx: n.x, cy: n.y });
  R.flyTo = to; R.state = 'up';
  flyTo(to, RING.flyMs);
  ringPoke();
}
