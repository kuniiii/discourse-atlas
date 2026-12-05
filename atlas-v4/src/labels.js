/* labels.js: which words, region names and reading marks show, and where. Placement is v3's, per zoom band: greedy,
   biggest first; a band keeps every word of the band before (they cannot collide: words grow as k^0.162 while the map
   grows as k) and adds what now fits. Region names first while they show (they fade out from zoom 1.9 to 2.6), then
   reading marks, then words. Each frame a screen-space test keeps any label that would overlap one placed before it
   out (it fades); words that join or leave fade over FADE ms, during a gesture too.
   Exports: placement, labelFrame, prefetchLabels, LFADE. */
let tplace = { key: '', bands: [] };
function placement(b) {
  const v = st.view, key = [v.s0.toFixed(2), J.ld, J.marks ? 1 : 0, J.rbox ? 1 : 0].join('|');
  if (tplace.key !== key || dirty.place) { tplace = { key, bands: [] }; dirty.place = false; }
  if (tplace.bands[b]) return tplace.bands[b];
  const prev = b > 0 ? placement(b - 1) : null, k = BANDS[b], s = v.s0 * k, CELL = 0.03, hash = new Map();
  const hk = (i, j) => i * 4096 + j;
  const fits = (B) => {
    for (let i = Math.floor(B[0] / CELL); i <= Math.floor(B[2] / CELL); i++) for (let j = Math.floor(B[1] / CELL); j <= Math.floor(B[3] / CELL); j++) {
      const l = hash.get(hk(i, j)); if (!l) continue;
      for (const o of l) if (B[0] < o[2] && o[0] < B[2] && B[1] < o[3] && o[1] < B[3]) return false;
    }
    return true;
  };
  const add = (B) => { for (let i = Math.floor(B[0] / CELL); i <= Math.floor(B[2] / CELL); i++) for (let j = Math.floor(B[1] / CELL); j <= Math.floor(B[3] / CELL); j++) { const h = hk(i, j); if (!hash.has(h)) hash.set(h, []); hash.get(h).push(B); } };
  const out = { regs: [], marks: [], terms: [] };
  if (k < REG_OFF[1]) for (const r of REG.map((g) => g.id).sort((p, q) => REG[q].n - REG[p].n || p - q)) {
    const sh = regionShape(r), pad = J.rbox ? 8 : 3, w = (sh.w + 2 * pad) / s, h = (sh.h + 2 * pad) / s, a = REG[r].anchor;
    let at = null;
    for (const [dx, dy] of [[0, 0], [0, -1.1], [0, 1.1], [-0.6, 0], [0.6, 0], [0, -2.2], [0, 2.2]]) { const x = a[0] + dx * w, y = a[1] + dy * h, B = [x - w / 2, y - h / 2, x + w / 2, y + h / 2]; if (fits(B)) { at = [x, y, B]; break; } }
    if (!at) at = [a[0], a[1], [a[0] - w / 2, a[1] - h / 2, a[0] + w / 2, a[1] + h / 2]];
    add(at[2]); out.regs.push({ id: r, x: at[0], y: at[1], sh });
  }
  if (J.marks && k < MARK_OFF) MARKS.forEach((m, j) => {
    const wpx = 18 + measure(m.kind + ' ', 'markB') + measure(m.text(), 'mark'), x = m.at[0], y = m.at[1];
    const B = [x - 9 / s, y - 9 / s, x + (wpx + 4) / s, y + 9 / s];
    if (fits(B)) { add(B); out.marks.push(j); }
  });
  const termBox = (j, x, y) => { const fs = termFS(j, k), w = (termW10(j) * fs / 10 + 3) / s, h = (fs * 0.95) / s; return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]; };
  const kept = new Set();
  if (prev) for (const j of prev.terms) { add(termBox(j, TERMS[j][1], TERMS[j][2])); kept.add(j); out.terms.push(j); }
  for (let j = 0; j < TN; j++) {
    if (kept.has(j) || LV_BAND[TLV[j]] > b || (j && TRANK[j] >= J.ld)) continue;
    const B = termBox(j, TERMS[j][1], TERMS[j][2]);
    if (fits(B)) { add(B); out.terms.push(j); }
  }
  tplace.bands[b] = out;
  return out;
}

const LFADE = 200;
const lst = new Map();   // a label's state: its alpha now, whether it should show, its last sprite
const lstats = { frames: 0, collideFrames: 0, collisions: 0, fadingFrames: 0, raster: 0, rasterMs: 0, shown: 0 };
let lastLabelT = 0, lastTerms = null, lastRegs = false, lastGen = -1;
const rgbF = (c) => rgbOf(c).map((x) => x / 255);
const TCOLF = TCOL.map(rgbF);
const regSprite = (r) => getSprite('r' + r + ':' + (J.rbox ? 1 : 0), () => rasterRegion(r));
const wordKey = (j, tier) => 'w' + j + ':' + tier;
/* one frame of labels. Returns the sprite instances (css px anchors, a scale, an alpha, a fill colour), whether a fade
   is running, how many sprites were rastered; fills st.drawn with the labels' screen boxes for the hit test */
function labelFrame(now, budgetMs) {
  const v = st.view, band = bandOf(v.k), P = placement(band), dt = lastLabelT ? Math.min(100, now - lastLabelT) : 1e9;
  lastLabelT = now;
  if (lastGen !== spriteGen) { for (const e of lst.values()) e.S = null; lastGen = spriteGen; }
  const regA = v.k <= REG_OFF[0] ? 1 : Math.max(0, (REG_OFF[1] - v.k) / (REG_OFF[1] - REG_OFF[0]));
  const f = sizeK(v.k), tier = tierOf(f);
  for (const e of lst.values()) e.want = 0;
  const cand = [];
  if (regA > 0) for (const R of P.regs) {
    const hw = R.sh.w / 2 + 6, x = Math.max(v.ins.l + hw + 6, Math.min(v.W - v.ins.r - hw - 6, VX(v, R.x))), y = VY(v, R.y);
    cand.push({ key: 'r' + R.id, kind: 'r', id: R.id, x, y, hw, hh: R.sh.h / 2 + 4, mul: regA });
  }
  if (J.marks && v.k < MARK_OFF) for (const j of P.marks) {
    const m = MARKS[j], x = VX(v, m.at[0]), y = VY(v, m.at[1]), w = 22 + measure(m.kind + ' ', 'markB') + measure(m.text(), 'mark');
    cand.push({ key: 'm' + j, kind: 'm', id: j, x, y, hw: 0, hh: 9, box: { x: x - 9, y: y - 9, w, h: 18 }, mul: 1 });
  }
  for (const j of P.terms) {
    const q = TERMS[j], x = VX(v, q[1]), y = VY(v, q[2]), fs = termFS(j, v.k), hw = termW10(j) * fs / 20 + 1.5, hh = fs * 0.475;
    if (x + hw < -200 || x - hw > v.W + 200 || y + hh < -120 || y - hh > v.H + 120) continue;   // a margin: a pan brings words in already shown
    cand.push({ key: 'w' + j, kind: 't', id: j, x, y, hw, hh, fs, mul: 1 });
  }
  const CELL = 64, grid = new Map(), placed = [];
  let coll = 0;
  for (const c of cand) {
    const B = c.box ? [c.box.x, c.box.y, c.box.x + c.box.w, c.box.y + c.box.h] : [c.x - c.hw, c.y - c.hh, c.x + c.hw, c.y + c.hh];
    let hit = false;
    if (c.kind === 'r') {   // a region name gives way only to a bigger region's name it really covers (3 px of their boxes may touch)
      for (const o of placed) if (o.kind === 'r' && B[0] + 3 < o.x + o.hw - 3 && o.x - o.hw + 3 < B[2] - 3 && B[1] + 3 < o.y + o.hh - 3 && o.y - o.hh + 3 < B[3] - 3) { hit = true; break; }
    } else for (let gx = Math.floor(B[0] / CELL); gx <= Math.floor(B[2] / CELL) && !hit; gx++) for (let gy = Math.floor(B[1] / CELL); gy <= Math.floor(B[3] / CELL) && !hit; gy++) {
      const l = grid.get(gx * 10007 + gy); if (l) for (const o of l) if (B[0] < o[2] && o[0] < B[2] && B[1] < o[3] && o[1] < B[3]) { hit = true; break; }
    }
    if (hit) { coll++; continue; }
    for (let gx = Math.floor(B[0] / CELL); gx <= Math.floor(B[2] / CELL); gx++) for (let gy = Math.floor(B[1] / CELL); gy <= Math.floor(B[3] / CELL); gy++) { const k2 = gx * 10007 + gy; if (!grid.has(k2)) grid.set(k2, []); grid.get(k2).push(B); }
    let e = lst.get(c.key);
    // a word the band already had (it came in by a pan) shows at once; one the band adds fades in
    if (!e) { e = { a: st.noFade || !lstats.frames || !lastTerms || (c.kind === 't' ? lastTerms.has(c.id) : c.kind === 'r' ? lastRegs : true) ? 1 : 0, want: 1, S: null }; lst.set(c.key, e); }
    e.want = 1; e.c = c; placed.push(c);
  }
  lastTerms = new Set(P.terms); lastRegs = regA > 0;
  lstats.frames++; if (coll) { lstats.collideFrames++; lstats.collisions += coll; }
  // sprites for what shows, within a time budget (a word that waits for its sprite waits at alpha 0, then fades in)
  const t0 = performance.now();
  let rast = 0;
  for (const c of placed) {
    const e = lst.get(c.key), key = c.kind === 't' ? wordKey(c.id, tier) : c.kind === 'r' ? 'r' + c.id + ':' + (J.rbox ? 1 : 0) : 'm' + c.id;
    let S = sprites.get(key);
    if (!S && (!rast || performance.now() - t0 < budgetMs)) { S = getSprite(key, () => (c.kind === 't' ? rasterWord(c.id, tier) : c.kind === 'r' ? rasterRegion(c.id) : rasterMark(c.id))); rast++; }
    if (S) e.S = S;
  }
  if (rast) { lstats.raster += rast; lstats.rasterMs += performance.now() - t0; }
  let fading = false;
  const out = [], drawn = [];
  for (const [key, e] of lst) {
    const target = e.want && e.S ? 1 : 0;
    if (st.noFade) e.a = target; else if (e.a !== target) { e.a = target > e.a ? Math.min(1, e.a + dt / LFADE) : Math.max(0, e.a - dt / LFADE); if (e.a !== target) fading = true; }
    if (e.a <= 0 && !e.want) { lst.delete(key); continue; }
    if (e.a <= 0 || !e.S || e.S.gen !== spriteGen) continue;
    const c = e.c;
    if (!e.want && c.kind === 't') { c.x = VX(v, TERMS[c.id][1]); c.y = VY(v, TERMS[c.id][2]); c.fs = termFS(c.id, v.k); }   // fading out, it keeps moving with the map
    const scale = c.kind === 't' ? f / e.S.tier : 1;   // its size now against the step its sprite was rastered at
    const inst = { S: e.S, x: c.x, y: c.y, scale, a: e.a * c.mul, col: c.kind === 't' ? TCOLF[c.id] : c.kind === 'r' && !J.rbox ? REGF : INKF, kind: c.kind, id: c.id };
    out.push(inst);
    if (e.want) {
      if (c.kind === 't') { const tw = termW10(c.id) * c.fs / 10; drawn.push({ kind: 't', id: c.id, a: e.a, inst, box: { x: c.x - tw / 2 - 2, y: c.y - c.fs * 0.55, w: tw + 4, h: c.fs * 1.1 } }); }
      else if (c.kind === 'r') { if (c.mul > 0.4) drawn.push({ kind: 'r', id: c.id, inst, box: { x: c.x - c.hw, y: c.y - c.hh, w: 2 * c.hw, h: 2 * c.hh } }); }
      else drawn.push({ kind: 'm', id: c.id, inst, box: c.box });
    }
  }
  out.sort((p, q) => (p.kind === 't' ? 0 : 1) - (q.kind === 't' ? 0 : 1));   // words first, names and marks on top
  if (fading) lstats.fadingFrames++;
  lstats.shown = out.length;
  return { list: out, drawn, fading, rast, coll, band, P };
}
const INKF = rgbF('#1E1E2E'), REGF = rgbF('#3B372F');
/* in idle time, at rest: placements for every band, and the sprites the next bands in and out would add near the view */
let preT = 0;
function prefetchLabels() {
  if (preT) return;
  const run = (dl) => {
    preT = 0;
    if (st.drag || fly || st.glide) return;
    const v = st.view, b0 = bandOf(v.k), t0 = performance.now(), lim = () => (dl && dl.timeRemaining ? dl.timeRemaining() > 2 : performance.now() - t0 < 6);
    let left = false;
    for (let b = 0; b < BANDS.length && !left; b++) { if (!tplace.bands[b]) { placement(b); if (!lim()) left = true; } }
    // the words in view at the size steps next to this one (a zoom in or out needs them first), then the next bands
    const f0 = sizeK(v.k), near = [...new Set([tierOf(f0 * 1.09), tierOf(f0 / 1.09)])].filter((t) => t !== tierOf(f0));
    for (const tier of near) {
      if (left) break;
      for (const j of placement(b0).terms) {
        if (sprites.has(wordKey(j, tier))) continue;
        const x = VX(v, TERMS[j][1]), y = VY(v, TERMS[j][2]);
        if (x < -100 || x > v.W + 100 || y < -60 || y > v.H + 60) continue;
        if (!lim()) { left = true; break; }
        getSprite(wordKey(j, tier), () => rasterWord(j, tier));
      }
    }
    for (const b of [b0 + 1, b0 - 1, b0 + 2]) {
      if (left || b < 0 || b >= BANDS.length) continue;
      const P = placement(b), k = Math.max(BANDS[b], 1), tier = tierOf(sizeK(k * 1.2));
      for (const j of P.terms) {
        if (sprites.has(wordKey(j, tier))) continue;
        const x = v.ox + (TERMS[j][1] - v.cx) * v.s0 * k, y = v.oy + (TERMS[j][2] - v.cy) * v.s0 * k;
        if (x < -300 || x > v.W + 300 || y < -200 || y > v.H + 200) continue;
        if (!lim()) { left = true; break; }
        getSprite(wordKey(j, tier), () => rasterWord(j, tier));
      }
    }
    if (left) prefetchLabels();
  };
  preT = window.requestIdleCallback ? requestIdleCallback(run, { timeout: 500 }) : setTimeout(run, 50);
}
