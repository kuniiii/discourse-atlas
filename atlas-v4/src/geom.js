/* geom.js: shapes and grids in map units. The terrain (the density grid, smoothed by the jig, its contour levels and
   fog alpha), the lean tint (a 128 x 128 RGBA grid), the ground colour at a point (for halos and checks), rings and
   their pieces, and the outline of a set of works (ownShape).
   Exports: blur3, terrain, LEAN_X, leanLayer, groundRGB, inRing, insideRings, ringBox, pieceStats, ownShape, circleRing. */
function boxBlur(a, W, H, r, tmp) {   // one horizontal and one vertical pass of a box of half-width r
  const n = 2 * r + 1;
  for (let y = 0; y < H; y++) { let s = 0; const o = y * W; for (let x = -r; x <= r; x++) s += a[o + Math.min(W - 1, Math.max(0, x))]; for (let x = 0; x < W; x++) { tmp[o + x] = s / n; s += a[o + Math.min(W - 1, x + r + 1)] - a[o + Math.max(0, x - r)]; } }
  for (let x = 0; x < W; x++) { let s = 0; for (let y = -r; y <= r; y++) s += tmp[Math.min(H - 1, Math.max(0, y)) * W + x]; for (let y = 0; y < H; y++) { a[y * W + x] = s / n; s += tmp[Math.min(H - 1, y + r + 1) * W + x] - tmp[Math.max(0, y - r) * W + x]; } }
}
const blur3 = (a, W, H, r, tmp) => { if (r < 1) return; for (let k = 0; k < 3; k++) boxBlur(a, W, H, r, tmp); };
const SMOOTH_R = { none: 0, soft: 2, strong: 5 };
const MS = [[], [[3, 0]], [[0, 1]], [[3, 1]], [[1, 2]], [[3, 2], [0, 1]], [[0, 2]], [[3, 2]], [[2, 3]], [[0, 2]], [[0, 3], [1, 2]], [[1, 2]], [[1, 3]], [[0, 1]], [[0, 3]], []];

/* the terrain: fog alpha = 0.24 x min(1, density / 97th percentile)^0.7; contour levels at density quantiles 0.06 to 0.985 */
let ter = null;
function terrain() {
  const key = J.smooth + '|' + J.lev;
  if (ter && ter.key === key) return ter;
  let g = ter && ter.smooth === J.smooth ? ter.grid : null;
  if (!g) {
    g = TBASE.slice();
    const r = SMOOTH_R[J.smooth] || 0;
    if (r) { const tmp = new Float32Array(g.length); blur3(g, TG, TG, r, tmp); let mx = 0; for (const v of g) if (v > mx) mx = v; for (let i = 0; i < g.length; i++) g[i] /= mx || 1; }
  }
  const sorted = (() => { const a = []; for (const v of g) if (v > 0.01) a.push(v); return Float32Array.from(a).sort(); })();
  const q97 = sorted[Math.floor(0.97 * (sorted.length - 1))] || 1, fogA = new Uint8ClampedArray(TG * TG);
  for (let i = 0; i < g.length; i++) fogA[i] = Math.round(255 * 0.24 * Math.pow(Math.min(1, g[i] / q97), 0.7));
  const L = Math.min(40, Math.max(2, J.lev | 0)), levels = [];   // the shader holds 40 levels
  if (J.lev >= 2) for (let k = 0; k < L; k++) { const q = 0.06 + 0.925 * k / (L - 1); levels.push(sorted[Math.min(sorted.length - 1, Math.floor(q * (sorted.length - 1)))]); }
  let med = 0; { const a = []; for (let i = 0; i < g.length; i += 7) if (g[i] > 0.01) a.push(g[i]); a.sort((p, q) => p - q); med = a[a.length >> 1] || 1; }
  ter = { key, smooth: J.smooth, grid: g, fogA, levels, med, gridChanged: !ter || ter.smooth !== J.smooth };
  return ter;
}
/* the lean tint (on by default): works in the window (or weighted by recency) on a 128 x 128 grid, research and
   industry apart with pooled weights, blurred. log2 of research's share of all research against industry's share of
   all industry; neutral under 2 times, full at about 5.7 times; faded where under about five pooled works sit close;
   side colours mixed 50% toward the paper, at most 40% opaque times the strength, faded with the fog's density */
const LG = 128;
let leanCache = null;
const peakMemo = new Map();
function onePeak(r) {
  if (peakMemo.has(r)) return peakMemo.get(r);
  const n = 6 * r + 3, a = new Float32Array(n * n), t = new Float32Array(n * n);
  a[(n >> 1) * n + (n >> 1)] = 1; blur3(a, n, n, r, t);
  const v = a[(n >> 1) * n + (n >> 1)]; peakMemo.set(r, v); return v;
}
/* the lean tint starts where one group is LEAN_X times as common as the other, each against its own total; below
   that the paper shows (a 2x start tinted most of the map, so the tint stopped marking anything) */
const LEAN_X = 3;
function leanLayer() {
  if (!TWO || !J.lean || !(J.leanS > 0)) return null;
  const key = [J.pal, J.smooth, J.leanS, wkey()].join('|');
  if (leanCache && leanCache.key === key) return leanCache;
  const R = new Float32Array(LG * LG), B = new Float32Array(LG * LG), tmp = new Float32Array(LG * LG), mw = MW(), w = st.win;
  let sr = 0, sb = 0;
  for (const i of ORDER) {
    let wt = M.WT[i];
    if (mw) wt *= mw[M.MP[i]]; else if (!CA.dotInW(M, i, w)) continue;
    const gx = Math.floor((M.X[i] + TPAD) / TSPAN * LG), gy = Math.floor((M.Y[i] + TPAD) / TSPAN * LG);
    if (gx < 0 || gy < 0 || gx >= LG || gy >= LG) continue;
    if (sideOf(i) === 0) { R[gy * LG + gx] += wt; sr += wt; } else { B[gy * LG + gx] += wt; sb += wt; }
  }
  const r = { none: 2, soft: 4, strong: 7 }[J.smooth] || 4;
  blur3(R, LG, LG, r, tmp); blur3(B, LG, LG, r, tmp);
  const sup = 5 * onePeak(r), d = new Uint8ClampedArray(LG * LG * 4), mapRgb = hex3(COL.mapbg);
  const tint = COL.side.map(hex3).map((c) => c.map((v, k) => Math.round(v + (mapRgb[k] - v) * 0.5)));
  const T = terrain();
  let tinted = 0;
  for (let c = 0; c < LG * LG; c++) {
    const tot = R[c] + B[c]; if (tot <= 1e-9 || !sr || !sb) continue;
    const lr = Math.log2((R[c] / sr + 1e-9) / (B[c] / sb + 1e-9)), s = Math.max(0, Math.min(1, (Math.abs(lr) - Math.log2(LEAN_X)) / 1.5)) * Math.min(1, tot / sup);
    if (s <= 0) continue;
    const tdx = Math.min(TG - 1, Math.floor(((c % LG) + 0.5) / LG * TG)), tdy = Math.min(TG - 1, Math.floor((Math.floor(c / LG) + 0.5) / LG * TG)), dn = Math.min(1, T.grid[tdy * TG + tdx] / T.med);
    if (dn <= 0.02) continue;
    const col = tint[lr > 0 ? 0 : 1], o = 4 * c;
    d[o] = col[0]; d[o + 1] = col[1]; d[o + 2] = col[2]; d[o + 3] = Math.round(255 * 0.4 * J.leanS * s * dn);
    if (s > 0.5) tinted++;
  }
  leanCache = { key, data: d, tinted };
  return leanCache;
}
/* the ground the page paints at a map point (paper, fog, lean tint), sampled as the GPU does: a cubic B-spline over the
   grid's cells, clamped at the edge, the tint premultiplied */
function bspline(A, n, stride, off, u, v, pm) {
  const x = u * n - 0.5, y = v * n - 0.5, i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j;
  const w = (f) => [(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f * f + 4) / 6, (-3 * f ** 3 + 3 * f * f + 3 * f + 1) / 6, f ** 3 / 6], wx = w(fx), wy = w(fy);
  let s = 0;
  for (let b = 0; b < 4; b++) for (let a = 0; a < 4; a++) {
    const ia = Math.max(0, Math.min(n - 1, i - 1 + a)), jb = Math.max(0, Math.min(n - 1, j - 1 + b)), o = (jb * n + ia) * stride;
    s += wx[a] * wy[b] * (pm ? Math.round(A[o + off] * A[o + 3] / 255) : A[o + off]);
  }
  return s;
}
function groundRGB(wx, wy) {
  const x = (wx + TPAD) / TSPAN, y = (wy + TPAD) / TSPAN, T = terrain(), lean = leanLayer();
  let [r, g, b] = hex3(COL.mapbg);
  if (x < 0 || y < 0 || x > 1 || y > 1) return [r, g, b];
  if (J.fog) { const a = bspline(T.fogA, TG, 1, 0, x, y) / 255; r += (COL.fog[0] - r) * a; g += (COL.fog[1] - g) * a; b += (COL.fog[2] - b) * a; }
  if (lean) { const d = lean.data, a = bspline(d, LG, 4, 3, x, y) / 255; r = r * (1 - a) + bspline(d, LG, 4, 0, x, y, 1); g = g * (1 - a) + bspline(d, LG, 4, 1, x, y, 1); b = b * (1 - a) + bspline(d, LG, 4, 2, x, y, 1); }
  return [r, g, b];
}

/* ---------- rings: [x0, y0, x1, y1, ...] in map units ---------- */
function inRing(R, x, y) {
  let ins = false;
  for (let i = 0, j = R.length - 2; i < R.length; j = i, i += 2) { const yi = R[i + 1], yj = R[j + 1]; if ((yi > y) !== (yj > y) && x < (R[j] - R[i]) * (y - yi) / (yj - yi) + R[i]) ins = !ins; }
  return ins;
}
const insideRings = (rings, x, y) => { let odd = false; for (const R of rings) if (inRing(R, x, y)) odd = !odd; return odd; };
const ringBox = (R) => { const b = [1e9, 1e9, -1e9, -1e9]; for (let k = 0; k < R.length; k += 2) { if (R[k] < b[0]) b[0] = R[k]; if (R[k] > b[2]) b[2] = R[k]; if (R[k + 1] < b[1]) b[1] = R[k + 1]; if (R[k + 1] > b[3]) b[3] = R[k + 1]; } return b; };
const ringArea = (R) => { let a = 0; for (let i = 0, j = R.length - 2; i < R.length; j = i, i += 2) a += R[j] * R[i + 1] - R[i] * R[j + 1]; return Math.abs(a / 2); };
const circleRing = (x, y, r, n) => { const R = []; for (let k = 0; k < n; k++) R.push(x + r * Math.cos(k * 2 * Math.PI / n), y + r * Math.sin(k * 2 * Math.PI / n)); return R; };
/* the pieces of a shape (outer rings; a ring inside another is its hole) and how many of the works each holds */
function pieceStats(rings, works) {
  const bx = rings.map(ringBox), hole = rings.map((R, k) => rings.some((Q, m) => m !== k && R.length && inRing(Q, R[0], R[1]) && bx[m][0] <= bx[k][0] && bx[m][2] >= bx[k][2]));
  const pieces = [];
  rings.forEach((R, k) => { if (!hole[k]) pieces.push({ ring: k, n: 0, b: bx[k], area: ringArea(R) }); });
  let inside = 0;
  for (const v of works) {
    const x = M.X[v], y = M.Y[v];
    let odd = false, own = -1;
    for (let k = 0; k < rings.length; k++) { const b = bx[k]; if (x < b[0] || x > b[2] || y < b[1] || y > b[3]) continue; if (inRing(rings[k], x, y)) { odd = !odd; if (!hole[k]) own = k; } }
    if (odd) { inside++; const p = pieces.find((q) => q.ring === own); if (p) p.n++; }
  }
  pieces.sort((a, b) => b.n - a.n || b.area - a.area);
  return { pieces, inside, n: works.length, share: works.length ? inside / works.length : 1 };
}
/* where a set of works actually is: the works on a 168 x 168 grid, blurred (about a
   Gaussian of sigma 0.025 to 0.05 map units, wider for fewer works), contoured at the density the 90th percentile work
   sits at, so about nine in ten fall inside */
const OG = 168, OLO = -0.1, OSPAN = 1.2, OCS = OSPAN / OG, OWN_COVER = 0.9;
const ownSigma = (n) => Math.min(0.05, Math.max(0.025, 0.03 * Math.pow(Math.max(1, n) / 200, -0.2)));
function ownShape(works) {
  const n = works.length;
  if (!n) return null;
  const g = new Float32Array(OG * OG), tmp = new Float32Array(OG * OG);
  for (const v of works) {
    const fx = (M.X[v] - OLO) / OCS - 0.5, fy = (M.Y[v] - OLO) / OCS - 0.5, ix = Math.floor(fx), iy = Math.floor(fy), ax = fx - ix, ay = fy - iy;
    if (ix < 1 || iy < 1 || ix > OG - 3 || iy > OG - 3) continue;
    g[iy * OG + ix] += (1 - ax) * (1 - ay); g[iy * OG + ix + 1] += ax * (1 - ay); g[(iy + 1) * OG + ix] += (1 - ax) * ay; g[(iy + 1) * OG + ix + 1] += ax * ay;
  }
  const sig = ownSigma(n), sc = sig / OCS, r = Math.max(1, Math.round((-1 + Math.sqrt(1 + 4 * sc * sc)) / 2));
  blur3(g, OG, OG, r, tmp);
  for (let k = 0; k < OG; k++) { g[k] = 0; g[(OG - 1) * OG + k] = 0; g[k * OG] = 0; g[k * OG + OG - 1] = 0; }
  const at = (v) => { const fx = (M.X[v] - OLO) / OCS - 0.5, fy = (M.Y[v] - OLO) / OCS - 0.5, ix = Math.max(0, Math.min(OG - 2, Math.floor(fx))), iy = Math.max(0, Math.min(OG - 2, Math.floor(fy))), ax = fx - ix, ay = fy - iy;
    return g[iy * OG + ix] * (1 - ax) * (1 - ay) + g[iy * OG + ix + 1] * ax * (1 - ay) + g[(iy + 1) * OG + ix] * (1 - ax) * ay + g[(iy + 1) * OG + ix + 1] * ax * ay; };
  const vals = Float32Array.from(works, at).sort().reverse();
  const lev = Math.max(1e-6, vals[Math.min(n - 1, Math.ceil(OWN_COVER * n) - 1)] * 0.995);
  const segs = [], ends = new Map();
  const eid = (x, y, e) => (e === 0 ? 2 * (y * OG + x) : e === 1 ? 2 * (y * OG + x + 1) + 1 : e === 2 ? 2 * ((y + 1) * OG + x) : 2 * (y * OG + x) + 1);
  const mx = (gx) => OLO + (gx + 0.5) * OCS;
  for (let y = 0; y < OG - 1; y++) for (let x = 0; x < OG - 1; x++) {
    const v0 = g[y * OG + x], v1 = g[y * OG + x + 1], v2 = g[(y + 1) * OG + x + 1], v3 = g[(y + 1) * OG + x];
    const c = (v0 > lev) | ((v1 > lev) << 1) | ((v2 > lev) << 2) | ((v3 > lev) << 3);
    if (c === 0 || c === 15) continue;
    const ep = (e) => (e === 0 ? [x + (lev - v0) / (v1 - v0), y] : e === 1 ? [x + 1, y + (lev - v1) / (v2 - v1)] : e === 2 ? [x + (lev - v3) / (v2 - v3), y + 1] : [x, y + (lev - v0) / (v3 - v0)]);
    for (const [a, b] of MS[c]) {
      const k = segs.length, A = ep(a), B = ep(b), ea = eid(x, y, a), eb = eid(x, y, b);
      segs.push([ea, mx(A[0]), mx(A[1]), eb, mx(B[0]), mx(B[1])]);
      for (const e of [ea, eb]) { const l = ends.get(e); if (l) l.push(k); else ends.set(e, [k]); }
    }
  }
  const used = new Uint8Array(segs.length), rings = [];
  for (let s0 = 0; s0 < segs.length; s0++) {
    if (used[s0]) continue;
    used[s0] = 1;
    const R = [segs[s0][1], segs[s0][2], segs[s0][4], segs[s0][5]], start = segs[s0][0];
    let e = segs[s0][3], guard = 0;
    while (e !== start && guard++ < 1e5) {
      const nx = (ends.get(e) || []).find((k) => !used[k]);
      if (nx == null) break;
      used[nx] = 1;
      const Sg = segs[nx], fwd = Sg[0] === e;
      R.push(fwd ? Sg[4] : Sg[1], fwd ? Sg[5] : Sg[2]);
      e = fwd ? Sg[3] : Sg[0];
    }
    if (R.length >= 8) rings.push(R);
  }
  return { rings, sigma: sig, level: lev, cover: OWN_COVER };
}
