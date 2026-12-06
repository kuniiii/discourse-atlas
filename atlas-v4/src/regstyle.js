/* regstyle.js (explore/regions): region-name styles to compare, one per address. rl=a..e picks one; no rl is today's
   plate, unchanged.
     a  Swiss: light spaced caps, lighter than every phrase, a paper halo
     b  atlas italic: spaced italic serif caps (Source Serif 4, a NEW font, self-hosted in fonts/)
     c  on the rim: the names stand off the land in two columns, left and right of the map, each with a hairline
        leader to its region (the DataMapPlot Wikipedia map); a phone has no room beside the map and gets a.
        (A first c set the names along each region's spine, Imhof's curved area names. At the whole map 12 of the 14
        names were longer than their spine, so it fell back to straight text everywhere; spineShape stays, unused.)
     d  ground lettering: big faint caps under the dots, no halo
     e  sized by works: caps whose size and weight follow the region's works
   Line breaks fall at ", " and before " and ", balanced, never inside a word. Canvas letterSpacing adds space after the
   last glyph too; widths here leave it out and the text is drawn half a track to the right, so it stays centred.
   Exports: RL, regStyle, regShapeV, rasterRegionV, regKey, regCol, regPad, regUnder, regRingOps. */
const RL = (() => { try { const m = /[#&]rl=([a-e])(?=&|$)/.exec(location.hash); return m ? m[1] : ''; } catch (e) { return ''; } })();
const SERIF = '"Source Serif 4", Georgia, serif';
const REG_NMIN = Math.min(...REG.map((g) => g.n)), REG_NMAX = Math.max(...REG.map((g) => g.n));
const regT = (r) => Math.sqrt((REG[r].n - REG_NMIN) / Math.max(1, REG_NMAX - REG_NMIN));
function regStyle(r) {
  const ph = phone(), v = RL === 'c' && ph ? 'a' : RL;
  let size = 12.5, w = 500, fam = SANS, it = '', track = 3, col = '#716D64', hov = '#1E1E2E', halo = 5, maxL = 3, wrap = ph ? 130 : 180;
  if (v === 'a') { size = ph ? 11.5 : 12.5; track = ph ? 2.3 : 3; }
  else if (v === 'b') { size = ph ? 12.5 : 14; fam = SERIF; it = 'italic '; track = 0.16 * size; col = '#68645B'; halo = 4; }
  else if (v === 'c') { size = 11.5; w = 600; track = 2.2; col = '#4F4B42'; halo = 4; wrap = 170; }
  else if (v === 'd') { size = ph ? 13.5 : 18; w = 600; track = 0.2 * size; col = '#ADA99F'; hov = '#5A5446'; halo = 0; maxL = 2; wrap = ph ? 230 : 330; }
  else if (v === 'e') { const t = regT(r); size = ph ? 10 + 4 * t : 11 + 6 * t; w = Math.round(500 + 150 * t); track = 0.14 * size; col = '#56524A'; halo = 6; }
  size = Math.round(size * 100) / 100; track = Math.round(track * 100) / 100;
  return { v, size, font: it + w + ' ' + size + 'px ' + fam, track, col, hov, halo, maxL, wrap, lh: Math.round(size * (v === 'c' ? 1.3 : 1.35) * 10) / 10, under: v === 'd',
    align: v === 'c' ? (RIM.side[r] ? 'left' : 'right') : 'center' };
}
const regCache = new Map();
function regMeasure(t, S, track) {
  const tr = track == null ? S.track : track, key = S.font + '|' + tr + '|' + t;
  let w = regCache.get(key);
  if (w == null) { mctx.font = S.font; mctx.letterSpacing = tr + 'px'; w = mctx.measureText(t).width - tr; mctx.letterSpacing = '0px'; regCache.set(key, w); }
  return w;
}
/* the name in at most maxL balanced lines: the fewest lines that fit the wrap width, else the most even split */
function regLines(name, S, maxL, wrap, mw) {
  const chunks = name.replace(/, /g, ',\u0001').replace(/ and /g, '\u0001and ').split('\u0001').map((t) => t.toUpperCase());
  let best = null;
  const parts = (n, L) => {   // every split of n chunks into L runs
    if (L === 1) return [[n]];
    const out = []; for (let a = 1; a <= n - L + 1; a++) for (const rest of parts(n - a, L - 1)) out.push([a, ...rest]);
    return out;
  };
  for (let L = 1; L <= Math.min(maxL, chunks.length); L++) {
    let bestL = null;
    for (const p of parts(chunks.length, L)) {
      let k = 0; const lines = p.map((a) => { const t = chunks.slice(k, k + a).join(' '); k += a; return t; });
      const m = Math.max(...lines.map(mw));
      if (!bestL || m < bestL.m) bestL = { lines, m };
    }
    if (bestL.m <= wrap) return bestL.lines;
    if (!best || bestL.m < best.m) best = bestL;
  }
  return best.lines;
}
const regKey = (r) => 'r' + r + ':' + (RL ? RL + ':' + (phone() ? 1 : 0) + ':' + Math.round(st.view.s0) : J.rbox ? 1 : 0);
const regShapes = new Map();
function regShapeV(r) {
  const key = regKey(r);
  let sh = regShapes.get(key);
  if (!sh) { sh = flatShape(r, regStyle(r)); regShapes.set(key, sh); }
  return sh;
}
function flatShape(r, S) {
  const mw = (t) => regMeasure(t, S), lines = regLines(REG[r].name, S, S.maxL, S.wrap, mw);
  return { S, lines, w: Math.ceil(Math.max(...lines.map(mw))), h: Math.ceil(lines.length * S.lh), at: null };
}
/* the region's spine: the main axis of its works (weighted by nothing but their count), bent through the mean of the
   works across it at 7 stations, a quadratic; at most 35 degrees off level and 20 degrees of bend in all */
const spines = new Map();
function regSpine(r) {
  if (spines.has(r)) return spines.get(r);
  const xs = [], ys = [];
  for (let i = 0; i < N; i++) if (!M.TW[i] && M.REGOF[M.C[i]] === r) { xs.push(M.X[i]); ys.push(M.Y[i]); }
  const n = xs.length; let mx = 0, my = 0; for (let k = 0; k < n; k++) { mx += xs[k]; my += ys[k]; } mx /= n; my /= n;
  let cxx = 0, cyy = 0, cxy = 0; for (let k = 0; k < n; k++) { const dx = xs[k] - mx, dy = ys[k] - my; cxx += dx * dx; cyy += dy * dy; cxy += dx * dy; }
  let th = 0.5 * Math.atan2(2 * cxy, cxx - cyy);
  const LIM = 35 * Math.PI / 180;
  th = Math.max(-LIM, Math.min(LIM, th));
  const c = Math.cos(th), s = Math.sin(th), us = [], ws = [];
  for (let k = 0; k < n; k++) { const dx = xs[k] - mx, dy = ys[k] - my; us.push(dx * c + dy * s); ws.push(-dx * s + dy * c); }
  const sorted = [...us].sort((a, b) => a - b), q = (p) => sorted[Math.floor(p * (n - 1))], u0 = q(0.1), u1 = q(0.9);
  const st7 = [];
  for (let b = 0; b < 7; b++) {
    const lo = u0 + (u1 - u0) * b / 7, hi = u0 + (u1 - u0) * (b + 1) / 7; let sw = 0, m = 0;
    for (let k = 0; k < n; k++) if (us[k] >= lo && us[k] < hi) { sw += ws[k]; m++; }
    if (m >= 5) st7.push([(lo + hi) / 2, sw / m]);
  }
  let A = 0, B = 0, C = 0;
  if (st7.length >= 3) {   // least squares w = A u^2 + B u + C
    const S = Array(5).fill(0), T = Array(3).fill(0);
    for (const [u, w] of st7) { for (let p = 0; p < 5; p++) S[p] += u ** p; for (let p = 0; p < 3; p++) T[p] += w * u ** p; }
    const Mx = [[S[4], S[3], S[2]], [S[3], S[2], S[1]], [S[2], S[1], S[0]]], R = [T[2], T[1], T[0]];
    const det = (m) => m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
    const D0 = det(Mx);
    if (Math.abs(D0) > 1e-18) { const col = (j) => Mx.map((row, i) => row.map((x, jj) => (jj === j ? R[i] : x))); A = det(col(0)) / D0; B = det(col(1)) / D0; C = det(col(2)) / D0; }
  }
  const out = { mx, my, th, u0, u1, A, B, C };
  spines.set(r, out); return out;
}
function spineShape(r, S) {
  const sp = regSpine(r), s0 = st.view.s0;
  let th = sp.th + Math.atan(sp.B);   // the fit's slope folds into the axis
  const LIM = 35 * Math.PI / 180; th = Math.max(-LIM, Math.min(LIM, th));
  const Lspan = (sp.u1 - sp.u0) * s0, Lt = 0.7 * Lspan, uc = (sp.u0 + sp.u1) / 2 * s0;
  let a = sp.A / s0;   // px: w = a U^2 (+ the fit's offset at the middle)
  const half = Lt / 2 + 1, bendMax = 20 * Math.PI / 180;   // total bend: 2 atan(2 a half)
  if (2 * Math.atan(Math.abs(2 * a * half)) > bendMax) a = Math.sign(a) * Math.tan(bendMax / 2) / (2 * half);
  const tr0 = 0.12 * S.size, single = regMeasure(REG[r].name.toUpperCase(), S, tr0);
  const mw0 = (t) => regMeasure(t, S, tr0);
  const lines = single <= Lt ? [REG[r].name.toUpperCase()] : regLines(REG[r].name, S, 2, 0, mw0);
  if (Math.max(...lines.map(mw0)) > Lt) return null;   // too long for its spine: set straight
  const capH = 0.7 * S.size, glyphs = [];
  mctx.font = S.font; mctx.letterSpacing = '0px';
  lines.forEach((t, li) => {
    const ch = [...t], gw = ch.map((x) => mctx.measureText(x).width), sp_ = ch.filter((x) => x === ' ').length;
    const base = gw.reduce((p, q) => p + q, 0), gaps = ch.length - 1 + 1.5 * sp_;   // a word space is 2.5 tracks wide
    const tr = Math.max(tr0, Math.min(4 * capH, 0.9 * S.size, (Lt - base) / Math.max(1, gaps)));
    const off = (li - (lines.length - 1) / 2) * S.lh;
    // the curve w(U) = a (U - uc)^2, arc length from the middle out
    const P = (U) => [U, a * (U - uc) ** 2 + off], tan = (U) => 2 * a * (U - uc);
    const total = base + tr * gaps;
    let pos = -total / 2;
    ch.forEach((x, k) => {
      const mid = pos + gw[k] / 2;
      // arc length to U: walk small steps from the middle
      let U = uc, d = 0; const step = mid >= 0 ? 0.5 : -0.5;
      while (Math.abs(d) < Math.abs(mid)) { const g = tan(U + step / 2); d += Math.sign(step) * Math.abs(step) * Math.sqrt(1 + g * g); U += step; }
      const [pu, pw] = P(U);
      if (x !== ' ') glyphs.push({ ch: x, u: pu - uc, w: pw, rot: Math.atan(tan(U)) });
      pos += gw[k] + tr * (x === ' ' ? 2.5 : 1);
    });
  });
  // into screen px around the spine's middle, rotated by th
  const c = Math.cos(th), s = Math.sin(th);
  for (const g of glyphs) { g.x = g.u * c - g.w * s; g.y = g.u * s + g.w * c; g.rot += th; }
  const R = S.size * 0.62 + S.halo / 2 + 1;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const g of glyphs) { x0 = Math.min(x0, g.x - R); x1 = Math.max(x1, g.x + R); y0 = Math.min(y0, g.y - R); y1 = Math.max(y1, g.y + R); }
  const bcx = (x0 + x1) / 2, bcy = (y0 + y1) / 2;
  for (const g of glyphs) { g.x -= bcx; g.y -= bcy; }
  // the spine's middle in the world, and the box's middle from it (px at the whole map, so in world units / s0)
  const ucw = uc / s0, wcw = sp.A * ucw * ucw + sp.B * ucw + sp.C;   // the fit at the middle
  const mwx = sp.mx + ucw * Math.cos(sp.th) - wcw * Math.sin(sp.th), mwy = sp.my + ucw * Math.sin(sp.th) + wcw * Math.cos(sp.th);
  return { S, lines, glyphs, w: Math.ceil(x1 - x0 - S.halo), h: Math.ceil(y1 - y0 - S.halo), bw: x1 - x0, bh: y1 - y0, at: [mwx + bcx / s0, mwy + bcy / s0] };
}
function rasterRegionV(r) {
  const sh = regShapeV(r), S = sh.S, pad = S.halo + 4;
  if (sh.glyphs) {
    const wc = sh.bw + 4, hc = sh.bh + 4;
    const s = makeSprite(wc, hc, wc / 2, hc / 2, 1, (c) => {
      c.font = S.font; c.textAlign = 'center'; c.letterSpacing = '0px';
      for (const pass of [0, 1]) for (const g of sh.glyphs) {
        c.save(); c.translate(g.x, g.y); c.rotate(g.rot);
        if (pass === 0) { if (S.halo) { c.lineWidth = S.halo; c.strokeStyle = 'rgb(0,255,0)'; c.strokeText(g.ch, 0, 0); } }
        else { c.fillStyle = 'rgb(255,0,0)'; c.fillText(g.ch, 0, 0); }
        c.restore();
      }
    });
    s.sh = sh; return s;
  }
  const wc = sh.w + 2 * pad, hc = sh.h + 2 * pad;
  const s = makeSprite(wc, hc, wc / 2, hc / 2, 1, (c) => {
    c.font = S.font; c.letterSpacing = S.track + 'px'; c.textAlign = 'center';
    c.textAlign = S.align;
    for (const pass of [0, 1]) sh.lines.forEach((t, k) => {
      const yy = -sh.h / 2 + S.lh * (k + 0.5), xx = S.align === 'left' ? -sh.w / 2 : S.align === 'right' ? sh.w / 2 + S.track : S.track / 2;
      if (pass === 0) { if (S.halo) { c.lineWidth = S.halo; c.strokeStyle = 'rgb(0,255,0)'; c.strokeText(t, xx, yy); } }
      else { c.fillStyle = 'rgb(255,0,0)'; c.fillText(t, xx, yy); }
    });
  });
  s.sh = sh; return s;
}
/* a name's half sizes for collisions and the hit test: the text and a few px (a plate: its box) */
const regPad = () => (RL ? [3, 2] : J.rbox ? [6, 4] : [6, 4]);
const regColCache = new Map();
function regCol(r, hovered) {
  const S = regStyle(r), c = hovered ? S.hov : S.col;
  if (!regColCache.has(c)) regColCache.set(c, rgbOf(c).map((x) => x / 255));
  return regColCache.get(c);
}
const regUnder = () => RL === 'd';
/* the hovered region's outline: its rings as hairlines in ink (the area lights up, not the label) */
function regRingOps(v, r, ops) {
  for (const R of REG[r].rings || []) {
    const n = R.length / 2;
    for (let k = 0; k < n; k++) {
      const a = k, b = (k + 1) % n;
      ops.push({ t: 'l', x0: VX(v, R[2 * a] / 1e4), y0: VY(v, R[2 * a + 1] / 1e4), x1: VX(v, R[2 * b] / 1e4), y1: VY(v, R[2 * b + 1] / 1e4), hw: 0.65, col: inkA(0.7) });
    }
  }
}
/* c, the rim: which column each region's name stands in (the 7 regions furthest left on the left), the works' extent,
   and the columns laid out per zoom band: at the anchor's height, then pushed apart down the column and back up into it */
const RIM = (() => {
  const order = REG.map((g) => g.id).sort((p, q) => REG[p].anchor[0] - REG[q].anchor[0]), side = new Array(REG.length);
  order.forEach((r, k) => { side[r] = k < order.length / 2 ? 0 : 1; });
  let x0 = 1, x1 = 0, y0 = 1, y1 = 0;
  for (let i = 0; i < N; i++) if (!M.TW[i]) { x0 = Math.min(x0, M.X[i]); x1 = Math.max(x1, M.X[i]); y0 = Math.min(y0, M.Y[i]); y1 = Math.max(y1, M.Y[i]); }
  return { side, x0, x1, y0, y1 };
})();
const rimOn = () => RL === 'c' && !phone();
function rimPlace(s, pad) {
  const cols = [[], []], GAP = 16 / s, VG = 9 / s, out = [];
  for (const g of REG) {
    const r = g.id, sh = regionShape(r), w = (sh.w + 2 * pad) / s, h = (sh.h + 2 * pad) / s, side = RIM.side[r];
    cols[side].push({ id: r, sh, w, h, x: side ? RIM.x1 + GAP + w / 2 : RIM.x0 - GAP - w / 2, y: g.anchor[1] });
  }
  for (const col of cols) {
    col.sort((p, q) => p.y - q.y);
    for (let k = 1; k < col.length; k++) col[k].y = Math.max(col[k].y, col[k - 1].y + (col[k - 1].h + col[k].h) / 2 + VG);
    const last = col[col.length - 1], over = last.y + last.h / 2 - (RIM.y1 + 0.02);
    if (over > 0) { last.y -= over; for (let k = col.length - 2; k >= 0; k--) col[k].y = Math.min(col[k].y, col[k + 1].y - (col[k].h + col[k + 1].h) / 2 - VG); }
    for (const L of col) out.push(L);
  }
  return out;
}
/* the rim's leaders: a hairline from the name's inner edge to its region's anchor, a small ink dot there */
function rimLeaderOps(v, drawn, ops) {
  if (!rimOn()) return;
  for (const L of drawn) {
    if (L.kind !== 'r') continue;
    const a = REG[L.id].anchor, ax = VX(v, a[0]), ay = VY(v, a[1]), side = RIM.side[L.id], al = (L.inst ? L.inst.a : 1);
    const bx = side ? L.box.x - 3 : L.box.x + L.box.w + 3, by = L.box.y + L.box.h / 2;
    if ((side && ax > bx - 4) || (!side && ax < bx + 4)) continue;   // the name already stands over its anchor
    ops.push({ t: 'l', x0: bx, y0: by, x1: ax, y1: ay, hw: 0.45, col: inkA(0.45 * al) });
  }
  for (const L of drawn) if (L.kind === 'r') { const a = REG[L.id].anchor; ops.push({ t: 'c', x: VX(v, a[0]), y: VY(v, a[1]), r: 2, fill: inkA(0.8 * (L.inst ? L.inst.a : 1)) }); }
}
