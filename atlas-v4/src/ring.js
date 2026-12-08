/* ring.js: street signs for the zoomed-in map. Zoomed in (k >= RING.kMin), while the map moves under the hand (a drag,
   the glide after a flick, a flight started from a sign), the map names, in each of eight directions, the nearest
   phrase just past the view's edge: the next street that way, not the biggest landmark. Phrases are the ones the map
   names at this zoom (its finer levels when deep in); a phrase with a place on screen, or within RING.here of the
   edge, is the map's to name and gets no sign. An empty direction shows nothing: the count comes from the directions,
   not from a cap. Where the view is, the wayfinding line at the foot says; the signs say what lies next.
   Three ways to show them, one per URL (?ring=signs, the default; ?ring=edges; ?ring=bearing):
   - signs: a faint true circle round the middle; each direction has a fixed slot on it (north at the top, then every
     45 degrees). A sign never moves; a small tick on the circle points to its phrase's true bearing.
   - edges: no circle; each direction's slot is where its ray leaves the open map (the middle of an edge, or near a
     corner), like the street names at the end of streets; a small chevron beside the name points along the bearing.
   - bearing: the circle, each name at its phrase's true bearing (it turns as the map pans, at most RING.angMax a second).
   Calm: the signs are chosen when the ring comes up (after the pan has moved RING.move of the open width, or a flick
   was let go). A sign leaves (fades in place) when its phrase comes within RING.here of the view, where the map names
   it; its slot then takes the next phrase that way, in the same place, at most once per RING.swap s. At rest nothing
   changes: the signs hold still and the ring fades RING.linger s after the map stops (a mouse resting on a sign keeps
   it). Each sign sits on a small paper plate, so the map's own names slide under it and never change opacity.
   A tap or click on a sign flies the map to that phrase at the same zoom; the other signs fade at once.
   Drawn on #ov (render.js drawOverlay) by its own frame loop, which runs only while the ring is up or fading.
   Exports: RING, RING_MODE, ringState, ringPoke, ringDraw, ringHit, ringGo, ringHover, ringGeom, ringDout, ringPhraseDout. */
const RING = { kMin: 4, move: 0.14, here: 0.08, ahead: 0.5, linger: 0.8, fin: 0.2, fout: 0.3, leave: 0.3, swap: 1.5, angRate: 4, angMax: 22 * Math.PI / 180, rFrac: 0.37, rMax: 280, flyMs: 700, dirs: 8 };
const RING_MODE = (() => { const m = new URLSearchParams(location.search).get('ring'); return ['signs', 'edges', 'bearing'].includes(m) ? m : 'signs'; })();
const RING_INK = 'rgba(30,30,46,0.7)', RING_PLATE = 'rgba(238,234,224,0.92)', RING_PLINE = 'rgba(30,30,46,0.13)', RING_PAD = 3;
const ringState = { a: 0, state: 'down', names: [], slots: [], slotT: [], hand: false, restT: -9, panC: null, hl: -1, obs: null, raf: 0, last: 0, now: 0, vx: 0, vy: 0, prevC: null, flyTo: null, hov: null, hits: [], picks: 0, swaps: 0 };
const RING_SPOTS = (() => { const m = new Map(); TERMS.forEach((q, j) => { if (!m.has(q[0])) m.set(q[0], []); m.get(q[0]).push(j); }); return m; })();
const ringClamp = (x, a, b) => Math.max(a, Math.min(b, x));
const ringLerp = (a, b, t) => a + (b - a) * t;
const ringSmooth = (a, b, x) => { const t = ringClamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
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
/* how far a point is past the open map's edge, in open-map widths and heights (0 on screen) */
const ringDout = (g, sx, sy) => { const ox = sx < g.l ? g.l - sx : sx > g.r ? sx - g.r : 0, oy = sy < g.t ? g.t - sy : sy > g.b ? sy - g.b : 0; return Math.hypot(ox / g.w, oy / g.h); };
const ringBearing = (g, sx, sy) => Math.atan2(sx - g.cx, -(sy - g.cy));
const ringSector = (ang) => ((Math.round(ang / (2 * Math.PI / RING.dirs)) % RING.dirs) + RING.dirs) % RING.dirs;
/* the phrases the map names at this zoom: a level joins at its band (labels.js placement) */
const ringLevOk = (j, band) => LV_BAND[TLV[j]] <= band;
/* how near a phrase is: the least of its places' distances past the edge (its places the map names at this zoom) */
function ringPhraseDout(g, v, key, band) {
  let m = 1e9; for (const j of RING_SPOTS.get(key)) if (ringLevOk(j, band)) m = Math.min(m, ringDout(g, VX(v, TERMS[j][1]), VY(v, TERMS[j][2])));
  return m;
}
/* the next street in direction s: the phrase whose place in that direction is nearest past the edge. A phrase with a
   place on screen or within RING.here, now or RING.ahead s along the pan, is passed over (the map names it) */
function ringPick(v, g, s, used) {
  const band = bandOf(v.k), R = ringState, va = { ...v, cx: v.cx + R.vx * RING.ahead, cy: v.cy + R.vy * RING.ahead };
  let best = null;
  for (const [key, js] of RING_SPOTS) {
    if (used.has(key)) continue;
    let here = false, bd = 1e9, bj = -1;
    for (const j of js) {
      if (!ringLevOk(j, band)) continue;
      const x = TERMS[j][1], y = TERMS[j][2], sx = VX(v, x), sy = VY(v, y), d = ringDout(g, sx, sy);
      if (d < RING.here || ringDout(g, VX(va, x), VY(va, y)) < RING.here) { here = true; break; }
      if (d < bd && ringSector(ringBearing(g, sx, sy)) === s) { bd = d; bj = j; }
    }
    if (!here && bj >= 0 && (!best || bd < best.d)) best = { key, j: bj, d: bd };
  }
  if (!best) return null;
  const q = TERMS[best.j], sx = VX(v, q[1]), sy = VY(v, q[2]);
  return { s, key: best.key, j: best.j, x: q[1], y: q[2], txt: termText(best.j), d: best.d, ang: ringBearing(g, sx, sy), a: 0, leaving: false };
}
/* a sign's text and box: the map's sans, lighter than the map's names */
const RING_SIZE = () => (phone() ? 12 : 12.5);
function ringShape(n) {
  if (!n.shape) { const font = '400 ' + RING_SIZE() + 'px ' + SANS; n.shape = { font, w: Math.ceil(measure(n.txt, font)), h: Math.ceil(RING_SIZE() * 1.25) }; }
  return n.shape;
}
/* where a name sits on the circle for an angle: just outside it; at east and west, where it has no room outside, against
   the open map's edge just above its spot ('edge'); inside the circle as a last resort */
function ringPlaceAt(g, n, ang, side) {
  const z = ringShape(n), sn = Math.sin(ang), cs = -Math.cos(ang), s = side === 'in' ? -1 : 1, hx = ringClamp(sn / 0.45, -1, 1);
  const px = g.cx + sn * (g.R + s * 7), py = g.cy + cs * (g.R + s * 7);
  if (side === 'edge') { const cx = ringLerp(g.l + 8 + z.w / 2, g.r - 8 - z.w / 2, ringSmooth(-0.3, 0.3, sn)), cy = py - z.h / 2 - 4, box = ringBoxC(cx, cy, z.w, z.h); return { cx, cy, w: z.w, h: z.h, box, raw: box }; }
  let cx = px + s * hx * z.w / 2; const cy = py + s * cs * (z.h / 2) * (1 - 0.3 * Math.abs(hx));
  const raw = ringBoxC(cx, cy, z.w, z.h); cx = ringClamp(cx, g.l + z.w / 2 + 6, g.r - z.w / 2 - 6);
  return { cx, cy, w: z.w, h: z.h, box: ringBoxC(cx, cy, z.w, z.h), raw };
}
/* edges: where direction s's ray leaves the open map, 10 px in, the name pulled inside; slid along the edge off chrome */
function ringPlaceEdge(g, n, s, free) {
  const z = ringShape(n), th = s * 2 * Math.PI / RING.dirs, dx = Math.sin(th), dy = -Math.cos(th), m = 10;
  const tx = dx ? ((dx > 0 ? g.r - m : g.l + m) - g.cx) / dx : 1e9, ty = dy ? ((dy > 0 ? g.b - m : g.t + m) - g.cy) / dy : 1e9, t = Math.min(Math.abs(tx), Math.abs(ty));
  const px = g.cx + dx * t, py = g.cy + dy * t, horiz = Math.abs(ty) <= Math.abs(tx);   // on the top or bottom edge: slide sideways
  // first along the edge a little; then (chrome on the edge: the intro, the legend, the wayfinding line) inward along
  // its own direction, so the sign still stands on the way to its phrase
  for (const f of [1, 0.9, 0.8, 0.7, 0.6, 0.5]) for (const off of [0, 24, -24, 48, -48]) {
    const qx = g.cx + dx * t * f, qy = g.cy + dy * t * f;
    const cx = ringClamp(qx + (horiz ? off : 0), g.l + m + z.w / 2 + 8, g.r - m - z.w / 2 - 8), cy = ringClamp(qy + (horiz ? 0 : off), g.t + m + z.h / 2, g.b - m - z.h / 2);
    const box = ringBoxC(cx, cy, z.w, z.h);
    if (free(box)) return { cx, cy, w: z.w, h: z.h, box, raw: box };
  }
  return null;
}
/* a sign's place, chosen once when it is picked (bearing: its side; the place then follows the bearing) */
function ringPlace(g, n, others) {
  const free = (b) => !g.obs.some((q) => ringTouch(b, q, 4, 4)) && !others.some((o) => o.p && ringTouch(b, o.p.box, 10, 5)) && b[0] >= g.l + 2 && b[2] <= g.r - 2 && b[1] >= g.t + 2 && b[3] <= g.b - 2;
  if (RING_MODE === 'edges') return ringPlaceEdge(g, n, n.s, free);
  const ang = RING_MODE === 'signs' ? n.s * 2 * Math.PI / RING.dirs : n.ang;
  for (const side of ['out', 'edge', 'in']) { const p = ringPlaceAt(g, n, ang, side); if (free(p.raw) && free(p.box)) { n.side = side; return p; } }
  return null;
}
/* the hand: a drag that pans, the glide after a flick, a flight started from a sign */
const ringHand = () => !!st.view && st.view.k >= RING.kMin && st.tool === 'pan' && !LP.on &&
  ((!!st.drag && st.drag.kind === 'pan' && st.drag.moved > 3 && !st.drag.long) || !!st.glide || (!!fly && !!ringState.flyTo && fly.to === ringState.flyTo));
/* fill direction s's slot if it is free and its last change was RING.swap s ago */
function ringFill(v, g, s, now, initial) {
  const R = ringState, cur = R.slots[s];
  if (cur && !(cur.leaving && cur.a <= 0)) return;
  if (!initial && now - (R.slotT[s] || -9) < RING.swap) return;
  const used = new Set(R.names.filter((n) => !n.leaving || n.a > 0).map((n) => n.key));
  const n = ringPick(v, g, s, used); R.slotT[s] = now;
  if (!n) { R.slots[s] = null; return; }
  const p = ringPlace(g, n, R.names.filter((o) => o.a > 0 || !o.leaving));
  if (!p) { R.slots[s] = null; return; }
  n.p = p; n.tl = ringLerp(14, 6, ringClamp(n.d / 3, 0, 1)); n.a = initial ? 1 : 0;
  R.slots[s] = n; R.names.push(n); if (initial) R.picks++; else R.swaps++;
}
function ringStep(dt, now) {
  const R = ringState, v = st.view; if (!v) return;
  R.now = now;
  const g = ringGeom(v), hand = ringHand(), band = bandOf(v.k);
  if (R.prevC && dt > 0) { R.vx = ringLerp(R.vx, (v.cx - R.prevC[0]) / dt, 0.5); R.vy = ringLerp(R.vy, (v.cy - R.prevC[1]) / dt, 0.5); }
  R.prevC = [v.cx, v.cy];
  if (hand && !R.hand) R.panC = [v.cx, v.cy];
  if (!hand && R.hand) R.restT = now;
  R.hand = hand;
  if (R.hov && R.state === 'up') R.restT = now;   // a mouse resting on a sign keeps the ring
  if (hand) {
    const go = Math.hypot(v.cx - R.panC[0], v.cy - R.panC[1]) * v.s0 * v.k >= RING.move * g.w || st.glide || !!R.flyTo;
    if (R.state === 'down' && R.a <= 0 && go) {
      const gf = ringGeom(v, true); R.hl = -1; R.names = []; R.slots = []; R.slotT = []; R.state = 'up';
      for (let s = 0; s < RING.dirs; s++) ringFill(v, gf, s, now, true);
    } else if (R.state === 'down' && R.a > 0) R.state = 'up';   // a new pan before the ring had gone: the same signs
  } else if (R.state === 'up' && now - R.restT >= RING.linger) R.state = 'down';
  if (v.k < RING.kMin) R.state = 'down';
  R.a = ringClamp(R.a + (R.state === 'up' ? dt / RING.fin : -dt / RING.fout), 0, 1);
  if (R.state === 'down' && R.a <= 0) { R.names = []; R.slots = []; R.hl = -1; R.flyTo = null; R.hov = null; R.obs = null; }
  const ka = 1 - Math.exp(-dt * RING.angRate), cap = RING.angMax * dt, kt = 1 - Math.exp(-dt * 3), done = [];
  for (const n of R.names) {
    const sx = VX(v, n.x), sy = VY(v, n.y);
    if (!n.leaving && ringPhraseDout(g, v, n.key, band) < RING.here) n.leaving = true;   // passed: the map names it now
    if (!n.leaving && R.hl !== -1 && n.key !== R.hl) n.leaving = true;                   // a tap on a sign: the others fade at once
    n.a = n.leaving ? Math.max(0, n.a - dt / RING.leave) : Math.min(1, n.a + dt / RING.fin);
    if (!hand) { done.push(n); continue; }                                                 // at rest: nothing moves
    n.ang = ringWrap(n.ang + ringClamp(ringWrap(ringBearing(g, sx, sy) - n.ang) * ka, -cap, cap));   // the tick (or chevron) turns slowly
    n.tl += (ringLerp(14, 6, ringClamp(ringDout(g, sx, sy) / 3, 0, 1)) - n.tl) * kt;
    if (RING_MODE === 'bearing') {   // the name follows its bearing; it waits rather than touch one placed before it
      const p = ringPlaceAt(g, n, n.ang, n.side), hit = done.some((m) => m.a > 0.05 && m.p && ringTouch(p.box, m.p.box, 6, 3));
      if (!hit) n.p = p;
    }
    done.push(n);
  }
  R.names = R.names.filter((n) => n.a > 0 || !n.leaving);
  if (hand && R.state === 'up' && R.hl === -1) for (let s = 0; s < RING.dirs; s++) ringFill(v, g, s, now, false);   // a passed sign's slot takes the next street that way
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
  const g = ringGeom(v), circle = RING_MODE !== 'edges';
  c.save(); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.globalAlpha = R.a; c.letterSpacing = '0px';
  if (circle) {
    c.strokeStyle = 'rgba(30,30,46,0.24)'; c.lineWidth = 1; c.setLineDash([2, 4]); c.beginPath(); c.arc(g.cx, g.cy, g.R, 0, Math.PI * 2); c.stroke(); c.setLineDash([]);
    c.fillStyle = 'rgba(30,30,46,0.45)'; c.beginPath(); c.arc(g.cx, g.cy, 2.2, 0, 7); c.fill();
    c.strokeStyle = COL.ink; c.lineWidth = 1.4;
    for (const n of R.names) { if (!n.p) continue; const sn = Math.sin(n.ang), cs = -Math.cos(n.ang); c.globalAlpha = R.a * n.a * 0.8; c.beginPath(); c.moveTo(g.cx + sn * (g.R - n.tl / 2), g.cy + cs * (g.R - n.tl / 2)); c.lineTo(g.cx + sn * (g.R + n.tl / 2), g.cy + cs * (g.R + n.tl / 2)); c.stroke(); }
  }
  for (const n of R.names) {
    const p = n.p, a = R.a * n.a, z = ringShape(n); if (a <= 0.005 || !p) continue;
    c.globalAlpha = a; c.fillStyle = RING_PLATE; c.strokeStyle = RING_PLINE; c.lineWidth = 0.75;
    const chev = RING_MODE === 'edges' ? 11 : 0, sn = Math.sin(n.ang), cs = -Math.cos(n.ang);
    // edges: the plate makes room for a chevron on the side the phrase lies
    const lx = p.cx - p.w / 2 - RING_PAD - (chev && sn < -0.38 ? chev : 0), rx = p.cx + p.w / 2 + RING_PAD + (chev && sn >= -0.38 ? chev : 0);
    c.beginPath(); c.roundRect(lx, p.cy - p.h / 2 - RING_PAD, rx - lx, p.h + 2 * RING_PAD, 3); c.fill(); c.stroke();
    const on = n.key === R.hl || (R.hov && R.hov.key === n.key);
    c.fillStyle = on ? COL.ink : RING_INK; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = z.font;
    c.fillText(n.txt, p.cx, p.cy + 0.5);
    if (chev) {   // a small chevron pointing along the bearing
      const ox = sn >= -0.38 ? rx - 6 : lx + 6, oy = p.cy;
      c.save(); c.translate(ox, oy); c.rotate(n.ang); c.strokeStyle = on ? COL.ink : RING_INK; c.lineWidth = 1.3; c.lineJoin = 'round';
      c.beginPath(); c.moveTo(-3.2, 1.6); c.lineTo(0, -2); c.lineTo(3.2, 1.6); c.stroke(); c.restore();
    }
    if (on) c.fillRect(p.cx - p.w / 2, p.cy + p.h / 2 - 1, p.w, 1.2);
    if (a > 0.2 && !n.leaving) R.hits.push({ x: lx, y: p.cy - p.h / 2 - RING_PAD, w: rx - lx, h: p.h + 2 * RING_PAD, n });
  }
  c.restore();
  return true;
}
/* a sign under the pointer (a finger's box is at least 44 px each way), nearest first */
function ringHit(px, py) {
  let best = null;
  for (const h of ringState.hits) {
    const ex = Math.max(0, (44 - h.w) / 2), ey = Math.max(0, (44 - h.h) / 2);
    if (px > h.x - ex && px < h.x + h.w + ex && py > h.y - ey && py < h.y + h.h + ey) { const d = Math.hypot(px - (h.x + h.w / 2), py - (h.y + h.h / 2)); if (!best || d < best.d) best = { n: h.n, d }; }
  }
  return best ? best.n : null;
}
/* a mouse resting on a sign: it turns ink, the pointer is a hand, and the ring stays while it rests there */
function ringHover(px, py) {
  const R = ringState, n = R.a > 0.2 ? ringHit(px, py) : null, was = R.hov;
  R.hov = n; glc.style.cursor = n ? 'pointer' : '';
  if (n !== was) { if (n) tip.hide(); ringPoke(); if (st.view) drawOverlay(st.view); }
  return !!n;
}
/* fly to a sign's phrase at the same zoom; the others fade at once */
function ringGo(n) {
  const R = ringState, v = st.view;
  trace('input', 'sign ' + n.txt, 'the map flies there');
  R.hl = n.key; R.hov = null; glc.style.cursor = '';
  const to = clampV({ ...v, cx: n.x, cy: n.y });
  R.flyTo = to; R.state = 'up';
  flyTo(to, RING.flyMs);
  ringPoke();
}
