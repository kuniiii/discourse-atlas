/* ring.js: the far ring. Zoomed in (k >= RING.kMin), while the map moves under the hand (a drag, the glide after a
   flick, a flight started from a ring name), a faint true circle round the middle of the open map names up to five
   things that lie far off: the nearest region (not the one under the middle) and the phrases nearest by distance over
   the square root of their count, each at its bearing. Far means every place of the phrase is more than RING.farIn
   open-map widths (or heights) beyond the view's edge, now and along the way the pan is heading; nearer phrases show
   nowhere until they come on screen, where the map names them at their place.
   Calm: the names are chosen once, when the ring comes up (after the pan has moved RING.move of the open width, or a
   flick was let go), and kept for that whole pan. A name only leaves (it fades) when its phrase comes within
   RING.farOut of the view; nothing replaces it until the next pan. The set is chosen so no two names touch and none
   sits on a name the map shows. Bearings are smoothed and turn at most RING.angMax a second. At rest every name holds
   still and the ring fades RING.linger s after the map stops (a pointer resting on a ring name keeps it). Each name
   sits on a small paper plate, so the map's own names slide under it and never change opacity.
   A tap or click on a ring name flies the map there at the same zoom: the other names fade at once, the tapped one
   rides the ring at its bearing.
   Drawn on #ov (render.js drawOverlay) by its own frame loop, which runs only while the ring is up or fading.
   Exports: RING, ringState, ringPoke, ringDraw, ringHit, ringGo, ringHover. */
const RING = { kMin: 4, move: 0.14, farIn: 1.25, farOut: 1.0, maxN: 5, linger: 0.8, fin: 0.2, fout: 0.3, leave: 0.3, angRate: 4, angMax: 22 * Math.PI / 180, turn: 12, rFrac: 0.37, rMax: 280, flyMs: 900 };
const RING_INK = 'rgba(30,30,46,0.66)', RING_PLATE = 'rgba(238,234,224,0.92)', RING_PLINE = 'rgba(30,30,46,0.13)', RING_PAD = 3;
const ringState = { a: 0, state: 'down', names: [], hand: false, restT: -9, panC: null, hl: -1, obs: null, raf: 0, last: 0, vx: 0, vy: 0, prevC: null, flyTo: null, hov: null, hits: [] };
const RING_SPOTS = (() => { const m = new Map(); TERMS.forEach((q, j) => { if (!m.has(q[0])) m.set(q[0], []); m.get(q[0]).push(j); }); return m; })();
const ringClamp = (x, a, b) => Math.max(a, Math.min(b, x));
const ringLerp = (a, b, t) => a + (b - a) * t;
const ringSmooth = (a, b, x) => { const t = ringClamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const ringWrap = (a) => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };
const ringBoxC = (cx, cy, w, h) => [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2];
const ringTouch = (b, q, gx, gy) => b[0] < q[2] + gx && b[2] > q[0] - gx && b[1] < q[3] + gy && b[3] > q[1] - gy;
/* the open map: its edges, its middle (where the view's centre is drawn) and the circle's radius; the chrome on it */
/* (the chrome's boxes are read from the page once when the ring comes up, not every frame: they do not move in a pan) */
function ringGeom(v, fresh) {
  const i = v.ins, l = i.l, t = i.t, r = v.W - i.r, b = v.H - i.b, w = Math.max(1, r - l), h = Math.max(1, b - t);
  if (fresh || !ringState.obs) ringState.obs = regObstacles(phone() ? st.ctl : null).concat(st.chipBoxes || [], st.cornerBox ? [st.cornerBox] : [], st.introBox ? [st.introBox] : []);
  const obs = ringState.obs;
  return { l, t, r, b, w, h, cx: v.ox, cy: v.oy, R: Math.round(Math.min(RING.rMax, RING.rFrac * Math.min(w, h))), obs };
}
const ringDout = (g, sx, sy) => { const ox = sx < g.l ? g.l - sx : sx > g.r ? sx - g.r : 0, oy = sy < g.t ? g.t - sy : sy > g.b ? sy - g.b : 0; return Math.hypot(ox / g.w, oy / g.h); };
const ringMinDout = (g, v, key) => { let m = 1e9; for (const j of RING_SPOTS.get(key)) m = Math.min(m, ringDout(g, VX(v, TERMS[j][1]), VY(v, TERMS[j][2]))); return m; };
const ringBearing = (g, sx, sy) => Math.atan2(sx - g.cx, -(sy - g.cy));
/* a name's text and box: a phrase in the map's sans, lighter than the map's names; a region in the italic serif capitals */
const RING_SIZE = () => (phone() ? 12 : 12.5);
function ringShape(n) {
  if (n.shape) return n.shape;
  if (n.type === 'region') {
    const size = RING_SIZE(), S = { font: 'italic 500 ' + size + 'px ' + REG_FONT, track: Math.round(0.18 * size * 100) / 100, maxL: 2, wrap: phone() ? 150 : 190, lh: Math.round(size * 1.3 * 10) / 10 };
    const mw = (t) => regMeasure(t, S), lines = regLines(n.txt, S, mw);
    n.shape = { S, lines, w: Math.ceil(Math.max(...lines.map(mw))), h: Math.ceil(lines.length * S.lh) };
  } else {
    const font = '400 ' + RING_SIZE() + 'px ' + SANS;
    n.shape = { font, w: Math.ceil(measure(n.txt, font)), h: Math.ceil(RING_SIZE() * 1.25) };
  }
  return n.shape;
}
/* where a name sits for a bearing: just outside the circle; at east and west bearings, where it has no room outside,
   against the open map's edge just above its tick ('edge'); inside the circle only as a last resort */
function ringPlace(g, n, ang) {
  const z = ringShape(n), sn = Math.sin(ang), cs = -Math.cos(ang), s = n.side === 'in' ? -1 : 1, hx = ringClamp(sn / 0.45, -1, 1);
  const px = g.cx + sn * (g.R + s * 7), py = g.cy + cs * (g.R + s * 7);
  if (n.side === 'edge') { const cx = ringLerp(g.l + 8 + z.w / 2, g.r - 8 - z.w / 2, ringSmooth(-0.3, 0.3, sn)), cy = py - z.h / 2 - 4, box = ringBoxC(cx, cy, z.w, z.h); return { cx, cy, w: z.w, h: z.h, box, raw: box }; }
  let cx = px + s * hx * z.w / 2; const cy = py + s * cs * (z.h / 2) * (1 - 0.3 * Math.abs(hx));
  const raw = ringBoxC(cx, cy, z.w, z.h); cx = ringClamp(cx, g.l + z.w / 2 + 6, g.r - z.w / 2 - 6);
  return { cx, cy, w: z.w, h: z.h, box: ringBoxC(cx, cy, z.w, z.h), raw };
}
const ringInside = (g, b, m) => b[0] >= g.l + m && b[2] <= g.r - m && b[1] >= g.t + m && b[3] <= g.b - m;
/* the set, chosen once when the ring comes up */
function ringChoose(v, g) {
  const R = ringState, out = [], s = v.s0 * v.k, scrW = g.w / s, sp = Math.hypot(R.vx, R.vy);
  const L = sp > 1e-6 ? Math.max(sp * 0.9, 0.6 * scrW) : 0, ux = sp > 1e-6 ? R.vx / sp : 0, uy = sp > 1e-6 ? R.vy / sp : 0;
  const cams = [v]; for (let j = 1; j <= 4 && L > 0; j++) cams.push({ ...v, cx: v.cx + ux * L * j / 4, cy: v.cy + uy * L * j / 4 });
  const camE = cams[cams.length - 1], camF = { ...v, cx: v.cx + (camE.cx - v.cx) * 2.5, cy: v.cy + (camE.cy - v.cy) * 2.5 };
  const farAt = (x, y) => { let m = 1e9; for (const c of cams) m = Math.min(m, ringDout(g, VX(c, x), VY(c, y))); return m; };
  const mapBoxes = (st.drawn || []).filter((d) => d.box && (d.kind === 't' || d.kind === 'r' || d.kind === 'zt') && (d.a == null || d.a > 0.3)).map((d) => [d.box.x, d.box.y, d.box.x + d.box.w, d.box.y + d.box.h]);
  const tryAdd = (n, force) => {
    const sx = VX(v, n.x), sy = VY(v, n.y); n.ang = ringBearing(g, sx, sy);
    const ok = (p, m) => ringInside(g, p.raw, m) && !g.obs.some((q) => ringTouch(p.raw, q, 4, 4));
    n.side = 'out'; let p = ringPlace(g, n, n.ang);
    if (!ok(p, 6)) { n.side = 'edge'; p = ringPlace(g, n, n.ang); if (!ok(p, 4)) { n.side = 'in'; p = ringPlace(g, n, n.ang); } }
    if (!ringInside(g, p.box, 2)) return false;
    // no two names may touch, now or where the pan is heading, with room for the slow drift of bearings
    const pE = ringPlace(g, n, ringBearing(g, VX(camE, n.x), VY(camE, n.y))), pF = ringPlace(g, n, ringBearing(g, VX(camF, n.x), VY(camF, n.y)));
    if (out.some((m) => ringTouch(p.box, m.box, 14, 7) || ringTouch(pE.box, m.boxE, 10, 5) || ringTouch(pF.box, m.boxF, 6, 3) || Math.abs(ringWrap(m.ang - n.ang)) < 14 * Math.PI / 180)) return false;
    if (g.obs.some((q) => ringTouch(p.box, q, 3, 3))) return false;
    if (!force && mapBoxes.some((q) => ringTouch(p.box, q, 3, 2))) return false;
    n.box = p.box; n.boxE = pE.box; n.boxF = pF.box; n.a = 1; n.leaving = false; n.p = p;
    n.tl = ringLerp(14, 6, ringClamp((ringDout(g, sx, sy) - 1) / 3, 0, 1)); out.push(n); return true;
  };
  // the nearest region whose anchor is far, other than the one under the middle (if its name has no room, the next)
  const c0 = ownerAtWorld(v.cx, v.cy), here = c0 >= 0 && CL[c0] ? CL[c0].region : -1;
  const regs = REG.map((r, i) => ({ i, x: r.anchor[0], y: r.anchor[1] })).filter((r) => r.i !== here && farAt(r.x, r.y) >= RING.farIn)
    .map((r) => ({ ...r, d: Math.hypot(r.x - v.cx, r.y - v.cy) })).sort((a, b) => a.d - b.d);
  const rn = (r) => ({ type: 'region', key: 'r' + r.i, id: r.i, x: r.x, y: r.y, txt: REG[r.i].name });
  if (regs.length && !regs.slice(0, 3).some((r) => tryAdd(rn(r)))) tryAdd(rn(regs[0]), true);
  // phrases by distance over the square root of the count; a phrase counts only if every place of it is far, now and
  // along the way. One this pan would swing fast round the ring ranks lower
  const ve = sp > 1e-6 ? Math.max(sp, 0.6 * scrW) : 0;
  const turn = (x, y) => { if (!ve) return 0; const rx = x - v.cx, ry = y - v.cy, r2 = rx * rx + ry * ry; return Math.abs(ux * ry - uy * rx) * ve / Math.max(r2, 1e-9) * 180 / Math.PI; };
  const cand = [];
  for (const [key, js] of RING_SPOTS) {
    let bj = -1, be = 1e9, far = true;
    for (const j of js) {
      const q = TERMS[j]; if (farAt(q[1], q[2]) < RING.farIn) { far = false; break; }
      const e = Math.hypot(q[1] - v.cx, q[2] - v.cy) / Math.sqrt(Math.max(1, q[3])); if (e < be) { be = e; bj = j; }
    }
    if (far && bj >= 0) cand.push({ type: 'phrase', key, id: bj, x: TERMS[bj][1], y: TERMS[bj][2], txt: termText(bj), e: be });
  }
  cand.sort((a, b) => a.e - b.e);
  const top = cand.slice(0, 40); for (const n of top) n.s = n.e * (1 + turn(n.x, n.y) / RING.turn);
  top.sort((a, b) => a.s - b.s);
  for (const n of top) { if (out.length >= RING.maxN) break; tryAdd(n); }
  return out;
}
/* the hand: a drag that pans, the glide after a flick, a flight started from a ring name */
const ringHand = () => !!st.view && st.view.k >= RING.kMin && st.tool === 'pan' && !LP.on &&
  ((!!st.drag && st.drag.kind === 'pan' && st.drag.moved > 3 && !st.drag.long) || !!st.glide || (!!fly && !!ringState.flyTo && fly.to === ringState.flyTo));
function ringStep(dt, now) {
  const R = ringState, v = st.view; if (!v) return;
  const g = ringGeom(v), hand = ringHand();
  if (R.prevC && dt > 0) { R.vx = ringLerp(R.vx, (v.cx - R.prevC[0]) / dt, 0.5); R.vy = ringLerp(R.vy, (v.cy - R.prevC[1]) / dt, 0.5); }
  R.prevC = [v.cx, v.cy];
  if (hand && !R.hand) R.panC = [v.cx, v.cy];
  if (!hand && R.hand) R.restT = now;
  R.hand = hand;
  if (R.hov && R.state === 'up') R.restT = now;   // a pointer resting on a ring name keeps the ring
  if (hand) {
    const go = Math.hypot(v.cx - R.panC[0], v.cy - R.panC[1]) * v.s0 * v.k >= RING.move * g.w || st.glide || !!R.flyTo;
    if (R.state === 'down' && R.a <= 0 && go) { R.hl = -1; R.names = ringChoose(v, ringGeom(v, true)); R.state = 'up'; }
    else if (R.state === 'down' && R.a > 0) R.state = 'up';   // a new pan before the ring had gone: same ring, same names
  } else if (R.state === 'up' && now - R.restT >= RING.linger) R.state = 'down';
  if (v.k < RING.kMin) R.state = 'down';
  R.a = ringClamp(R.a + (R.state === 'up' ? dt / RING.fin : -dt / RING.fout), 0, 1);
  if (R.state === 'down' && R.a <= 0) { R.names = []; R.hl = -1; R.flyTo = null; R.hov = null; R.obs = null; }
  const ka = 1 - Math.exp(-dt * RING.angRate), cap = RING.angMax * dt, kt = 1 - Math.exp(-dt * 3), done = [];
  for (const n of R.names) {
    const sx = VX(v, n.x), sy = VY(v, n.y);
    if (!n.leaving && (n.type === 'phrase' ? ringMinDout(g, v, n.key) : ringDout(g, sx, sy)) < RING.farOut) n.leaving = true;
    if (!n.leaving && R.hl !== -1 && n.key !== R.hl) n.leaving = true;   // a tap on a ring name: the others fade at once
    if (n.leaving) n.a = Math.max(0, n.a - dt / RING.leave);
    if (!hand) { n.p = ringPlace(g, n, n.ang); done.push(n); continue; }   // at rest: hold still, only fade
    // the bearing turns slowly towards the place. A name never touches a higher-ranked one: if its next step would,
    // it waits; if that one comes at it, it is carried along ahead of it
    let ang = ringWrap(n.ang + ringClamp(ringWrap(ringBearing(g, sx, sy) - n.ang) * ka, -cap, cap)), p = ringPlace(g, n, ang);
    const hit = (pp) => done.find((m) => m.a > 0.05 && ringTouch(pp.box, m.p.box, 6, 3));
    if (hit(p)) {
      ang = n.ang; p = ringPlace(g, n, ang); const b2 = hit(p);
      if (b2) { const dir = Math.sign(ringWrap(n.ang - b2.ang)) || 1; for (let j = 1; j <= 12 && hit(p); j++) { ang = ringWrap(n.ang + dir * cap * 0.25 * j); p = ringPlace(g, n, ang); } }
    }
    n.ang = ang; n.p = p; done.push(n);
    n.tl += (ringLerp(14, 6, ringClamp((ringDout(g, sx, sy) - 1) / 3, 0, 1)) - n.tl) * kt;
  }
  R.names = R.names.filter((n) => n.a > 0);
}
/* its own frames, only while the ring is up or fading; each draws the overlay (the lens and debug too) */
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
  const g = ringGeom(v);
  c.save(); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.globalAlpha = R.a; c.letterSpacing = '0px';
  c.strokeStyle = 'rgba(30,30,46,0.24)'; c.lineWidth = 1; c.setLineDash([2, 4]); c.beginPath(); c.arc(g.cx, g.cy, g.R, 0, Math.PI * 2); c.stroke(); c.setLineDash([]);
  c.fillStyle = 'rgba(30,30,46,0.45)'; c.beginPath(); c.arc(g.cx, g.cy, 2.2, 0, 7); c.fill();
  c.strokeStyle = COL.ink; c.lineWidth = 1.4;
  for (const n of R.names) { const sn = Math.sin(n.ang), cs = -Math.cos(n.ang); c.globalAlpha = R.a * n.a * 0.8; c.beginPath(); c.moveTo(g.cx + sn * (g.R - n.tl / 2), g.cy + cs * (g.R - n.tl / 2)); c.lineTo(g.cx + sn * (g.R + n.tl / 2), g.cy + cs * (g.R + n.tl / 2)); c.stroke(); }
  for (const n of R.names) {
    const p = n.p, a = R.a * n.a, z = ringShape(n); if (a <= 0.005 || !p) continue;
    c.globalAlpha = a; c.fillStyle = RING_PLATE; c.strokeStyle = RING_PLINE; c.lineWidth = 0.75;
    c.beginPath(); c.roundRect(p.cx - p.w / 2 - RING_PAD, p.cy - p.h / 2 - RING_PAD, p.w + 2 * RING_PAD, p.h + 2 * RING_PAD, 3); c.fill(); c.stroke();
    const on = n.key === R.hl || (R.hov && R.hov.key === n.key);
    c.fillStyle = on ? COL.ink : RING_INK; c.textAlign = 'center'; c.textBaseline = 'middle';
    if (n.type === 'region') {
      c.font = z.S.font; c.letterSpacing = z.S.track + 'px';
      z.lines.forEach((t, k) => c.fillText(t, p.cx + z.S.track / 2, p.cy - z.h / 2 + z.S.lh * (k + 0.5)));
      c.letterSpacing = '0px';
    } else { c.font = z.font; c.fillText(n.txt, p.cx, p.cy + 0.5); }
    if (on) c.fillRect(p.cx - p.w / 2, p.cy + p.h / 2 - 1, p.w, 1.2);
    if (a > 0.2 && !n.leaving) R.hits.push({ x: p.cx - p.w / 2, y: p.cy - p.h / 2, w: p.w, h: p.h, n });
  }
  c.restore();
  return true;
}
/* a ring name under the pointer (a finger's box is at least 44 px each way), nearest first */
function ringHit(px, py) {
  let best = null;
  for (const h of ringState.hits) {
    const ex = Math.max(RING_PAD, (44 - h.w) / 2), ey = Math.max(RING_PAD, (44 - h.h) / 2);
    if (px > h.x - ex && px < h.x + h.w + ex && py > h.y - ey && py < h.y + h.h + ey) { const d = Math.hypot(px - (h.x + h.w / 2), py - (h.y + h.h / 2)); if (!best || d < best.d) best = { n: h.n, d }; }
  }
  return best ? best.n : null;
}
/* a mouse resting on a ring name: it turns ink, the pointer is a hand, and the ring stays while it rests there */
function ringHover(px, py) {
  const R = ringState, n = R.a > 0.2 ? ringHit(px, py) : null, was = R.hov;
  R.hov = n; glc.style.cursor = n ? 'pointer' : '';
  if (n !== was) { if (n) tip.hide(); ringPoke(); if (st.view) drawOverlay(st.view); }
  return !!n;
}
/* fly to a ring name's place at the same zoom; the others fade at once */
function ringGo(n) {
  const R = ringState, v = st.view;
  trace('input', 'ring name ' + n.txt, 'the map flies there');
  R.hl = n.key; R.hov = null; glc.style.cursor = '';
  const to = clampV({ ...v, cx: n.x, cy: n.y });
  R.flyTo = to; R.state = 'up';
  flyTo(to, RING.flyMs);
  ringPoke();
}
