/* labels.js: which words, region names and reading marks show, and where. Placement is v3's, per zoom band: greedy,
   biggest first; a band keeps every word of the band before (they cannot collide: words grow as k^0.162 while the map
   grows as k) and adds what now fits. Phrases first: the biggest phrases (BIG_N() by works) are placed before the region
   names, and a name takes the first spot round its region's anchor that hides none of them and no bigger region's name,
   or is left out (they fade out from zoom 1.4 to 1.8, where places and phrases take over). Then the other words; the
   reading marks (a jig switch) come before all of them. Each frame a screen-space test keeps any label that would overlap one placed before it out (it fades);
   a region name is fixed to the map like a word: its spot is chosen in map units with the band (or when the data or the
   filters change), never on a pan, so a pan moves it with the land. Where the map's chrome (intro, legend, wayfinding
   line, time strip, buttons, chips, panel, sheet) would cover it, it is left out and comes back at the same spot; at
   the screen's edge it is cut like the land, and left out once more than REG_LOOK.edge of it is outside.
   Words that join or leave fade over FADE ms, during a gesture too.
   Exports: placement, labelFrame, prefetchLabels, LFADE, BIG_N, bigTerm, regOnLand. */
let tplace = { key: '', bands: [] };
/* the phrases that come before the region names: the biggest of the whole map's level, 24 (a phone, where the words
   take more of the map: 14, which still holds "students", "LLMs", "mental health", "designers" and "claude code") */
const BIG_N = () => (phone() ? 14 : 24);
const REG_GAP = 6;
const bigTerm = (j) => TLV[j] === 0 && TRANK[j] * LV_N[0] < BIG_N();
function placement(b) {
  const v = st.view, key = [v.s0.toFixed(2), J.ld, J.marks ? 1 : 0, phone() ? 1 : 0].join('|');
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
  const termBox = (j, x, y) => { const fs = termFS(j, k), w = (termW10(j) * fs / 10 + 3) / s, h = (fs * 0.95) / s; return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]; };
  const kept = new Set(), later = [];
  const want = (j) => !kept.has(j) && LV_BAND[TLV[j]] <= b && !(j && TRANK[j] >= J.ld);
  const keep = (j) => { add(termBox(j, TERMS[j][1], TERMS[j][2])); kept.add(j); out.terms.push(j); };
  // the reading marks (a jig switch, off by default) first: they are few and small
  if (J.marks && k < MARK_OFF) MARKS.forEach((m, j) => {
    const wpx = 18 + measure(m.kind + ' ', 'markB') + measure(m.text(), 'mark'), x = m.at[0], y = m.at[1];
    const B = [x - 9 / s, y - 9 / s, x + (wpx + 4) / s, y + 9 / s];
    if (fits(B)) { add(B); out.marks.push(j); }
  });
  // the band before's words stay; its biggest phrases, and this band's, come before the region names
  if (prev) for (const j of prev.terms) if (bigTerm(j)) keep(j); else later.push(j);
  if (k < REG_OFF[1]) for (let j = 0; j < TN; j++) if (bigTerm(j) && want(j) && fits(termBox(j, TERMS[j][1], TERMS[j][2]))) keep(j);
  /* a region name's spot: clear of the phrases (by its frame box, 3 and 2 px round the letters) and of the bigger names
     (REG_GAP more), inside the whole map's open area and off the chrome that stands on it there (the intro, the legend,
     the buttons, the time strip), so at the whole map no name starts cut or covered. The chrome is read once, with the
     band: a pan never moves a name. The spots round its anchor first (REG_SPOTS), then farther ones whose middle is
     still inside its region's outline */
  const hv = homeView(v.W, v.H), fr = visRect(hv), toMap = (B) => [WX(hv, B[0]), WY(hv, B[1]), WX(hv, B[2]), WY(hv, B[3])];
  const chrome = k < REG_OFF[1] ? regObstacles(phone() ? st.ctl : null).concat(st.introBox ? [st.introBox] : [], phone() && st.cornerBox ? [st.cornerBox] : []).map(toMap) : [];
  if (k < REG_OFF[1]) for (const r of REG.map((g) => g.id).sort((p, q) => REG[q].n - REG[p].n || p - q)) {
    const sh = regionShape(r), w = (sh.w + 6) / s, h = (sh.h + 4) / s, gw = (sh.w + 6 + 2 * REG_GAP + 1) / s, gh = (sh.h + 4 + 2 * REG_GAP + 1) / s, a = REG[r].anchor;
    const was = prev && prev.regs.find((R) => R.id === r), tries = (was ? [[was.x, was.y]] : []).concat(REG_SPOTS.map(([dx, dy]) => [a[0] + dx * w, a[1] + dy * h]), regFar(r, w, h));
    for (const [x, y] of tries) {
      if (!regOnLand(r, x, y)) continue;   // on its own land, or not at all (it comes back closer in)
      const B = [x - w / 2, y - h / 2, x + w / 2, y + h / 2];
      if (B[0] >= fr[0] && B[1] >= fr[1] && B[2] <= fr[2] && B[3] <= fr[3] && !chrome.some((o) => B[0] < o[2] && o[0] < B[2] && B[1] < o[3] && o[1] < B[3]) && fits(B)) { add([x - gw / 2, y - gh / 2, x + gw / 2, y + gh / 2]); out.regs.push({ id: r, x, y, sh }); break; }
    }
  }
  for (const j of later) keep(j);
  for (let j = 0; j < TN; j++) {
    if (!want(j)) continue;
    const B = termBox(j, TERMS[j][1], TERMS[j][2]);
    if (fits(B)) { add(B); kept.add(j); out.terms.push(j); }
  }
  tplace.bands[b] = out;
  return out;
}

/* the farther spots for a region's name, nearest its anchor first: a grid over its outline's box (an eighth of the name's
   width and a quarter of its height apart, finer on a small region), so a name wider than its region still finds a free
   spot on it (placement keeps those on the region's own land) */
function regFar(r, w, h) {
  const a = REG[r].anchor, b = [1e9, 1e9, -1e9, -1e9], out = [];
  for (const R of REG[r].rings || []) { const q = ringBox(R); b[0] = Math.min(b[0], q[0] / 1e4); b[1] = Math.min(b[1], q[1] / 1e4); b[2] = Math.max(b[2], q[2] / 1e4); b[3] = Math.max(b[3], q[3] / 1e4); }
  const sx = Math.min(w / 8, (b[2] - b[0]) / 16), sy = Math.min(h / 4, (b[3] - b[1]) / 16);
  if (!(sx > 0 && sy > 0)) return out;
  for (let x = b[0] + sx / 2; x < b[2]; x += sx) for (let y = b[1] + sy / 2; y < b[3]; y += sy) out.push([x, y, Math.hypot(x - a[0], y - a[1])]);
  return out.sort((p, q) => p[2] - q[2]);
}
/* a region name sits on its own region's land: the middle of its box (x, y in map units) inside the region's outline and
   over the land, where the fog's density is above REG_LAND of its top (the paper round the map has none). Every spot
   tried is held to it, the band before's too; the self test and the phone walk check the drawn names against it */
const REG_LAND = 0.04;
function regOnLand(r, x, y) {
  if (!insideRings(REG[r].rings || [], x * 1e4, y * 1e4)) return false;
  const u = (x + TPAD) / TSPAN, w = (y + TPAD) / TSPAN;   // the fog there as the GPU draws it (geom.js bspline)
  return u >= 0 && w >= 0 && u <= 1 && w <= 1 && bspline(terrain().fogA, TG, 1, 0, u, w) > 255 * 0.24 * REG_LAND;
}
const LFADE = 200;
const lst = new Map();   // a label's state: its alpha now, whether it should show, its last sprite
const lstats = { frames: 0, collideFrames: 0, collisions: 0, fadingFrames: 0, raster: 0, rasterMs: 0, shown: 0 };
let lastLabelT = 0, lastTerms = null, lastRegs = false, lastGen = -1;
const rgbF = (c) => rgbOf(c).map((x) => x / 255);
const TCOLF = TCOL.map(rgbF);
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
  /* what covers the map: a phone's top row (the name and the find field) and its sheet or time strip; a wider screen's
     jig on the left and panel on the right. A region name under any of it, or under the chrome that floats on the map
     (regObstacles), is left out; a word the buttons or a chip would cut is left out */
  const onPhone = phone(), ctl = onPhone ? st.ctl : null, top = v.ins.t, bot = v.H - v.ins.b + (onPhone ? 8 : 0);   // bot: just over the sheet, or over the time strip
  const cover = onPhone ? [-1e9, top, 1e9, bot] : [v.ins.l > 0 ? v.ins.l : -1e9, -1e9, v.ins.r > 0 ? v.W - v.ins.r : 1e9, 1e9];
  const by = onPhone ? st.cornerBox : null;   // the corner under the name where the intro stands: no name or word of the map goes there
  const hid = []; st.lensHid = hid;   // the region names the lens hides this frame (lens.js asks whether it still covers them)
  const termC = (j) => {
    const q = TERMS[j], x = VX(v, q[1]), y = VY(v, q[2]), fs = termFS(j, v.k), hw = termW10(j) * fs / 20 + 1.5, hh = fs * 0.475;
    if (x + hw < -200 || x - hw > v.W + 200 || y + hh < -120 || y - hh > v.H + 120) return;   // a margin: a pan brings words in already shown
    cand.push({ key: 'w' + j, kind: 't', id: j, x, y, hw, hh, fs, mul: 1 });
  };
  if (J.marks && v.k < MARK_OFF) for (const j of P.marks) {
    const m = MARKS[j], x = VX(v, m.at[0]), y = VY(v, m.at[1]), w = 22 + measure(m.kind + ' ', 'markB') + measure(m.text(), 'mark');
    cand.push({ key: 'm' + j, kind: 'm', id: j, x, y, hw: 0, hh: 9, box: { x: x - 9, y: y - 9, w, h: 18 }, mul: 1 });
  }
  for (const j of P.terms) if (bigTerm(j)) termC(j);   // phrases first: the biggest come before the region names
  const obs = regA > 0 ? regObstacles(ctl).concat(LP.on && st.lensObs ? st.lensObs : []) : [];   // the lens's circle, labels and card too
  if (regA > 0) for (const R of P.regs) {
    const hw = R.sh.w / 2 + 3, hh = R.sh.h / 2 + 2, x = VX(v, R.x), y = VY(v, R.y);   // its spot on the map, never moved to dodge
    // the lens's circle, labels and card cover the map: a region name under them is left out while the lens is there
    if (LP.on && st.lensObs && st.lensObs.some((B) => x - hw < B[2] && B[0] < x + hw && y - hh < B[3] && B[1] < y + hh)) { hid.push([x - hw, y - hh, x + hw, y + hh]); continue; }
    cand.push({ key: 'r' + R.id, kind: 'r', id: R.id, x, y, mx: R.x, my: R.y, hw, hh, mul: regA });
  }
  for (const j of P.terms) if (!bigTerm(j)) termC(j);
  const CELL = 64, grid = new Map(), placed = [];
  let coll = 0;
  const onGrid = (B, inset) => {
    for (let gx = Math.floor(B[0] / CELL); gx <= Math.floor(B[2] / CELL); gx++) for (let gy = Math.floor(B[1] / CELL); gy <= Math.floor(B[3] / CELL); gy++) {
      const l = grid.get(gx * 10007 + gy); if (l) for (const o of l) { const d = o.r ? inset : 0; if (B[0] + d < o[2] && o[0] < B[2] - d && B[1] + d < o[3] && o[1] < B[3] - d) return true; }
    }
    return false;
  };
  if (by) for (let gx = 0; gx <= Math.floor(by[2] / CELL); gx++) for (let gy = 0; gy <= Math.floor(by[3] / CELL); gy++) grid.set(gx * 10007 + gy, [by]);
  if (ctl) { const B = [ctl.x0 - 4, ctl.y0 - 4, ctl.x1 + 4, ctl.y1 + 4]; for (let gx = Math.floor(B[0] / CELL); gx <= Math.floor(B[2] / CELL); gx++) for (let gy = Math.floor(B[1] / CELL); gy <= Math.floor(B[3] / CELL); gy++) grid.set(gx * 10007 + gy, [B]); }
  /* a chip for what is applied floats on the map too, and so do the legend's text and the wayfinding line: a word any of
     them would cover or cut is left out */
  const lg = $('legend').dataset.fold !== '2' ? chromeBox('legend') : null, cr = chromeBox('crumb'), pad = (b) => [b.x0 - 4, b.y0 - 4, b.x1 + 4, b.y1 + 4];
  const keep = st.chipBoxes.concat(st.introBox ? [st.introBox] : [], lg ? [pad(lg)] : [], cr ? [pad(cr)] : []);
  for (const B of keep) for (let gx = Math.floor(B[0] / CELL); gx <= Math.floor(B[2] / CELL); gx++) for (let gy = Math.floor(B[1] / CELL); gy <= Math.floor(B[3] / CELL); gy++) { const k2 = gx * 10007 + gy; if (!grid.has(k2)) grid.set(k2, []); grid.get(k2).push(B); }
  for (const c of cand) {
    let B = c.box ? [c.box.x, c.box.y, c.box.x + c.box.w, c.box.y + c.box.h] : [c.x - c.hw, c.y - c.hh, c.x + c.hw, c.y + c.hh];
    let hit = false;
    /* a region name stays at its spot: it is left out while anything covers it (the chrome, the panel or sheet, a phrase,
       a name placed before it: REG_GAP px apart, so two never read as one) or while more than REG_LOOK.edge of it is off the
       screen; it never slides or jumps to dodge */
    if (c.kind === 'r') {
      const ow = Math.max(0, Math.min(B[2], v.W) - Math.max(B[0], 0)), oh = Math.max(0, Math.min(B[3], v.H) - Math.max(B[1], 0));
      if (ow * oh < (1 - REG_LOOK.edge) * (B[2] - B[0]) * (B[3] - B[1])) continue;   // off the screen: no collision, it is just not there
      hit = B[0] < cover[0] || B[1] < cover[1] || B[2] > cover[2] || B[3] > cover[3] ||
        obs.some((o) => B[0] < o[2] && o[0] < B[2] && B[1] < o[3] && o[1] < B[3]) || onGrid(B, -REG_GAP);
    } else hit = onGrid(B, 0);
    if (hit) { coll++; continue; }
    if (c.kind === 'r') B.r = 1;   // two region names keep REG_GAP px apart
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
    const e = lst.get(c.key), key = c.kind === 't' ? wordKey(c.id, tier) : c.kind === 'r' ? regKey(c.id) : 'm' + c.id;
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
    else if (!e.want && c.kind === 'r') { c.x = VX(v, c.mx); c.y = VY(v, c.my); }   // a region name too
    const scale = c.kind === 't' ? f / e.S.tier : 1;   // its size now against the step its sprite was rastered at
    const inst = { S: e.S, x: c.x, y: c.y, scale, a: e.a * c.mul, col: c.kind === 't' ? TCOLF[c.id] : c.kind === 'r' ? regCol(!!(st.hover && st.hover.kind === 'r' && st.hover.id === c.id)) : INKF, kind: c.kind, id: c.id };
    out.push(inst);
    if (e.want) {
      if (c.kind === 't') { const tw = termW10(c.id) * c.fs / 10; drawn.push({ kind: 't', id: c.id, a: e.a, inst, box: { x: c.x - tw / 2 - 2, y: c.y - c.fs * 0.55, w: tw + 4, h: c.fs * 1.1 } }); }
      else if (c.kind === 'r') {   // a finger's hit box: at least REG_TAP each way, round the name (input.js tries the names' own boxes first)
        if (c.mul > 0.4) { const tw = touchy() ? Math.max(c.hw, REG_TAP / 2) : c.hw, th = touchy() ? Math.max(c.hh, REG_TAP / 2) : c.hh;
          drawn.push({ kind: 'r', id: c.id, inst, box: { x: c.x - c.hw, y: c.y - c.hh, w: 2 * c.hw, h: 2 * c.hh }, hit: { x: c.x - tw, y: c.y - th, w: 2 * tw, h: 2 * th } }); } }
      else drawn.push({ kind: 'm', id: c.id, inst, box: c.box });
    }
  }
  out.sort((p, q) => (p.kind === 't' ? 0 : 1) - (q.kind === 't' ? 0 : 1));   // words first, names and marks on top
  if (fading) lstats.fadingFrames++;
  lstats.shown = out.length;
  return { list: out, drawn, fading, rast, coll, band, P };
}
const INKF = rgbF('#1E1E2E');
/* the chrome a region name keeps out of, in the stage's px and 4 px wider: the intro (its line, and its card while
   open), the legend, the wayfinding line, the time strip, the map's buttons and the maker line (a phone: the buttons
   are st.ctl, the strip is under the open map's bottom edge) */
function regObstacles(ctl) {
  const ids = phone() ? ['intro', 'legend', 'crumb'] : ['intro', 'legend', 'crumb', 'time', 'zoomctl', 'attrib'], out = [];
  for (const id of ids) { const b = chromeBox(id); if (b) out.push([b.x0 - 4, b.y0 - 4, b.x1 + 4, b.y1 + 4]); }
  if (ctl) out.push([ctl.x0 - 6, ctl.y0 - 4, ctl.x1 + 4, ctl.y1 + 4]);
  return out;
}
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
    if (!left && !prefetchTitles(lim)) left = true;
    if (left) prefetchLabels();
  };
  preT = window.requestIdleCallback ? requestIdleCallback(run, { timeout: 500 }) : setTimeout(run, 50);
}

/* ---------- titles when zoomed in (the jig's "titles when zoomed in", J.ti, on by default) ----------
   From the zoom where the dots stand a title's height apart (the median distance from a dot to its nearest dot, measured
   on the data at the first need, reaches ZT.LINE px), works in view carry their titles beside their dots.
   Placement is in map units, per zoom step (the pixel scale times ZT.F from that threshold): greedy, in priority order
   (the focus's works; then works in the window and the sources kept; then rank within their own group, an unranked
   work counted as the middle of its group; then how central the work sits in its cluster), each title trying the
   right of its dot, then the left, above, below and the four diagonals (a title left of its dot is set flush right,
   toward it); never over another title, a word of the step or any dot (an occupancy grid of every drawn dot's disc,
   its radius at the step plus 2 px, in map units): a title that fits nowhere is dropped, never drawn over a dot
   (Peter, 5 Dec 2026: "needs some prevent overlap algo"). A step keeps every title of the step before on the same
   side (the map grows, titles do not) unless a dot now sits under it, and adds what now fits, so a pan never moves
   a title and a zoom in only adds. Steps are built in slices: a frame's budget, then idle time.
   Each frame a title fades out (LFADE) when it would cover a word, a region name, a callout, the tag or the lens, or
   leave the open area. Works outside the window or the sources kept come last and draw faded, like their dots.
   Exports: ZT, ZT_FONT, titleFrame, ztScale0, ztStepOf, ztPlaced, prefetchTitles, ztstats. */
const ZT = { F: 1.25, LINE: 14, LH: 13, GAP: 5, MAXW: 172, MAXW_PHONE: 150, LINES: 3, OUT_A: 0.38 };   // about 30 characters a line
const ZT_FONT = '400 11px ' + SANS;
const ztstats = { built: 0, buildMs: 0, raster: 0, rasterMs: 0, shown: 0, hidden: 0, frameMs: 0 };
let ztBase = 0;
/* the pixel scale (px per map unit) at which the median nearest-dot distance is ZT.LINE px */
function ztScale0() {
  if (ztBase) return ztBase;
  const G = 0.004, grid = new Map(), key = (a, b) => a * 65536 + b, d = new Float64Array(ORDER.length);
  for (const i of ORDER) { const k = key(Math.floor(M.X[i] / G), Math.floor(M.Y[i] / G)); let l = grid.get(k); if (!l) grid.set(k, l = []); l.push(i); }
  ORDER.forEach((i, n) => {
    const gx = Math.floor(M.X[i] / G), gy = Math.floor(M.Y[i] / G); let best = G * 2;   // past G the exact distance does not matter: the median is below it
    for (let a = gx - 1; a <= gx + 1; a++) for (let b = gy - 1; b <= gy + 1; b++) { const l = grid.get(key(a, b)); if (l) for (const j of l) if (j !== i) { const q = Math.hypot(M.X[i] - M.X[j], M.Y[i] - M.Y[j]); if (q < best) best = q; } }
    d[n] = best;
  });
  d.sort();
  ztstats.medianNN = d[d.length >> 1];
  ztBase = ZT.LINE / Math.max(1e-6, ztstats.medianNN);
  return ztBase;
}
const ztS = (m) => ztScale0() * Math.pow(ZT.F, m);
const ztStepOf = (s) => { const b = ztScale0(); return s < b * (1 - 1e-9) ? -1 : Math.floor(Math.log(s / b) / Math.log(ZT.F) + 1e-9); };
/* the static order: rank within the work's own group (unranked: the middle), then its centrality in its cluster */
let ztStatic = null;
function ztOrder() {
  if (ztStatic) return ztStatic;
  const K = CL.length, sx = new Float64Array(K), sy = new Float64Array(K), cn = new Float64Array(K), dist = new Float64Array(N), cen = new Float32Array(N), by = new Map();
  for (const i of ORDER) { sx[M.C[i]] += M.X[i]; sy[M.C[i]] += M.Y[i]; cn[M.C[i]]++; }
  for (const i of ORDER) { const c = M.C[i]; dist[i] = Math.hypot(M.X[i] - sx[c] / cn[c], M.Y[i] - sy[c] / cn[c]); if (!by.has(c)) by.set(c, []); by.get(c).push(i); }
  for (const l of by.values()) { l.sort((a, b) => dist[a] - dist[b]); l.forEach((i, n) => { cen[i] = n / l.length; }); }
  const rk = (i) => (M.RK[i] ? (M.RK[i] - 1) / M.RGN[i] : 0.5);
  ztStatic = { order: ORDER.slice().sort((a, b) => rk(a) - rk(b) || cen[a] - cen[b] || a - b), cen, rk };
  return ztStatic;
}
/* a title in lines: at most ZT.LINES (2 on a phone) of at most ZT.MAXW px; only a longer title ends in an ellipsis */
const ztTC = [[], []];
function ztLines(i) {
  const p = phone() ? 1 : 0;
  let T = ztTC[p][i];
  if (!T) {
    mctx.font = ZT_FONT; mctx.letterSpacing = '0px';
    const mw = (t) => mctx.measureText(t).width, r = wrapLines(titleOf(i), p ? ZT.MAXW_PHONE : ZT.MAXW, p ? 2 : ZT.LINES, mw);
    T = ztTC[p][i] = { lines: r.lines, clipped: r.clipped, w: Math.ceil(Math.max(...r.lines.map(mw))) + 1, h: r.lines.length * ZT.LH + 2, key: r.lines.join('\n') };
  }
  return T;
}
const ztW = (i) => ztLines(i).w;
const ztSpriteKey = (i, sd) => 'zt|' + (ztFlushR(sd) ? 'r|' : 'l|') + ztLines(i).key;
/* a title's box around its dot, in px: 0 right, 1 left, 2 above, 3 below, 4 up right, 5 up left, 6 down right,
   7 down left. A box left of the dot (1, 5, 7) has its lines set flush right, toward the dot */
const ZT_SIDES = [0, 1, 2, 3, 4, 5, 6, 7], ZT_DIAG = 4;
const ztFlushR = (sd) => sd === 1 || sd === 5 || sd === 7;
function ztBoxPx(i, sd) {
  const T = ztLines(i), w = T.w, h = T.h, g = ZT.GAP, c = ZT_DIAG;
  switch (sd) {
    case 0: return [g, -h / 2, g + w, h / 2];
    case 1: return [-g - w, -h / 2, -g, h / 2];
    case 2: return [-3, -h - 3, w - 3, -3];
    case 3: return [-3, 3, w - 3, h + 3];
    case 4: return [c, -h - c, c + w, -c];
    case 5: return [-c - w, -h - c, -c, -c];
    case 6: return [c, c, c + w, c + h];
    default: return [-c - w, c, -c, c + h];
  }
}
/* is a work in range: in the window (any month under recency decay) and in the sources kept */
const ztInRange = (i, lm, mw) => (!lm || !!lm[i]) && (mw ? true : CA.dotInW(M, i, st.win));
const zt = { key: '', steps: [], prev: [], job: null, cand: null };
const ztKey = () => [phone() ? 1 : 0, st.view.s0.toFixed(1), focusKey(st.focus), wkey(), lensKey(), J.ld, J.r, J.emph].join('|');
function ztSync() { const key = ztKey(); if (key !== zt.key) { if (zt.steps.length) zt.prev = zt.steps; zt.key = key; zt.steps = []; zt.job = null; zt.cand = null; } }
function ztCands() {
  if (zt.cand) return zt.cand;
  const O = ztOrder().order, fm = isEmpty(st.focus) ? null : fMask(st.focus), lm = lensMask(), mw = MW(), b = [[], [], []];
  for (const i of O) b[fm && fm[i] ? 0 : ztInRange(i, lm, mw) ? 1 : 2].push(i);
  zt.cand = b[0].concat(b[1], b[2]);
  return zt.cand;
}
/* build step m (and the steps before it); lim() says whether time is left. Returns true when it is built */
function ztBuild(m, lim) {
  for (let q = 0; q <= m; q++) if (!zt.steps[q] && !ztStep(q, lim)) return false;
  return true;
}
function ztStep(m, lim) {
  const t0 = performance.now();
  let Jb = zt.job;
  if (!Jb || Jb.m !== m) {
    const s = ztS(m), v = st.view, k = s / v.s0, prev = m ? zt.steps[m - 1] : null, CELL = 128 / s, hash = new Map();
    Jb = zt.job = { m, s, pos: 0, hash, CELL, at: new Map(), cand: ztCands(), dots: ztDotGrid(s, k) };
    if (k >= 1) for (const j of placement(bandOf(Math.min(k, K_MAX))).terms) {   // the step's words, at their size there
      const fs = termFS(j, k), w = (termW10(j) * fs / 10 + 3) / s, h = (fs * 0.95) / s;
      ztAdd(Jb, [TERMS[j][1] - w / 2, TERMS[j][2] - h / 2, TERMS[j][1] + w / 2, TERMS[j][2] + h / 2]);
    }
    if (prev) for (const [i, sd] of prev.at) { const B = ztBoxW(i, sd, s); if (!ztDotsClear(Jb.dots, B, i)) continue; ztAdd(Jb, B); ztAdd(Jb, ztDotW(i, s)); Jb.at.set(i, sd); }   // a dot that came under it (rare: two dots almost on one spot) drops it
  }
  const C = Jb.cand, s = Jb.s;
  let c = 0;
  while (Jb.pos < C.length) {
    const i = C[Jb.pos++];
    if (Jb.at.has(i)) continue;
    const D = ztDotW(i, s);
    if (ztFits(Jb, D)) for (const sd of ZT_SIDES) { const B = ztBoxW(i, sd, s); if (ztFits(Jb, B) && ztDotsClear(Jb.dots, B, i)) { ztAdd(Jb, B); ztAdd(Jb, D); Jb.at.set(i, sd); break; } }
    if ((++c & 127) === 0 && !lim()) { ztstats.buildMs += performance.now() - t0; return false; }
  }
  zt.steps[m] = { m, s, at: Jb.at }; zt.job = null; ztstats.built++; ztstats.buildMs += performance.now() - t0;
  return true;
}
const ztPadW = () => (phone() ? 4 : 2);
function ztBoxW(i, sd, s) { const b = ztBoxPx(i, sd), p = ztPadW(), x = M.X[i], y = M.Y[i]; return [x + (b[0] - p) / s, y + (b[1] - p / 2) / s, x + (b[2] + p) / s, y + (b[3] + p / 2) / s]; }
/* the occupancy grid of the dots at a step: every drawn dot (ORDER) by its cell (cells of 16 px at the step, fewer
   when that would pass 4M cells), its disc's radius in map units (the dot's radius at the step's zoom, a focus
   work's the larger one, plus 2 px). Typed arrays: a cell's dots are it[st[c] .. st[c + 1]) */
let ztExt = null;
function ztDotGrid(s, k) {
  if (!ztExt) { let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity; for (const i of ORDER) { a = Math.min(a, M.X[i]); b = Math.min(b, M.Y[i]); c = Math.max(c, M.X[i]); d = Math.max(d, M.Y[i]); } ztExt = [a, b, c, d]; }
  const [x0, y0, x1, y1] = ztExt, fm = isEmpty(st.focus) ? null : fMask(st.focus), r0 = dotRad(k), r1 = Math.max(2.2, r0 + 0.9);
  const C = Math.max(16 / s, Math.sqrt((x1 - x0) * (y1 - y0) / 4e6)), nx = Math.floor((x1 - x0) / C) + 1, ny = Math.floor((y1 - y0) / C) + 1;
  const cell = new Int32Array(ORDER.length), start = new Int32Array(nx * ny + 1), it = new Int32Array(ORDER.length), R = new Float32Array(N);
  let rmax = 0;
  ORDER.forEach((i, n) => {
    const r = ((fm && fm[i] ? r1 : r0) + 2) / s; R[i] = r; if (r > rmax) rmax = r;
    const c = Math.floor((M.Y[i] - y0) / C) * nx + Math.floor((M.X[i] - x0) / C); cell[n] = c; start[c + 1]++;
  });
  for (let c = 0; c < nx * ny; c++) start[c + 1] += start[c];
  const fill = start.slice(0, nx * ny);
  ORDER.forEach((i, n) => { it[fill[cell[n]]++] = i; });
  return { C, x0, y0, nx, ny, start, it, R, rmax };
}
/* does box B (map units) keep clear of every dot's disc but its own dot's (i)? */
function ztDotsClear(Dg, B, i) {
  const { C, x0, y0, nx, ny, start, it, R } = Dg, m = Dg.rmax, X = M.X, Y = M.Y;
  const a0 = Math.max(0, Math.floor((B[0] - m - x0) / C)), a1 = Math.min(nx - 1, Math.floor((B[2] + m - x0) / C));
  const b0 = Math.max(0, Math.floor((B[1] - m - y0) / C)), b1 = Math.min(ny - 1, Math.floor((B[3] + m - y0) / C));
  for (let b = b0; b <= b1; b++) for (let c = b * nx + a0, ce = b * nx + a1; c <= ce; c++) for (let q = start[c], qe = start[c + 1]; q < qe; q++) {
    const j = it[q];
    if (j === i) continue;
    const x = X[j], y = Y[j], dx = x < B[0] ? B[0] - x : x > B[2] ? x - B[2] : 0, dy = y < B[1] ? B[1] - y : y > B[3] ? y - B[3] : 0, r = R[j];
    if (dx * dx + dy * dy < r * r) return false;
  }
  return true;
}
function ztDotW(i, s) { const x = M.X[i], y = M.Y[i], r = 4 / s; return [x - r, y - r, x + r, y + r]; }
function ztFits(Jb, B) {
  const C = Jb.CELL;
  for (let a = Math.floor(B[0] / C); a <= Math.floor(B[2] / C); a++) for (let b = Math.floor(B[1] / C); b <= Math.floor(B[3] / C); b++) {
    const l = Jb.hash.get(a * 100003 + b); if (!l) continue;
    for (const o of l) if (B[0] < o[2] && o[0] < B[2] && B[1] < o[3] && o[1] < B[3]) return false;
  }
  return true;
}
function ztAdd(Jb, B) {
  const C = Jb.CELL;
  for (let a = Math.floor(B[0] / C); a <= Math.floor(B[2] / C); a++) for (let b = Math.floor(B[1] / C); b <= Math.floor(B[3] / C); b++) { const h = a * 100003 + b; let l = Jb.hash.get(h); if (!l) Jb.hash.set(h, l = []); l.push(B); }
}
/* the placement to draw at scale s: this key's deepest built step at or below s, else the last key's (still clear of
   itself: titles do not grow), else none */
function ztPlaced(s) {
  const n = ztStepOf(s);
  if (n < 0) return null;
  for (const L of [zt.steps, zt.prev]) for (let m = Math.min(n, L.length - 1); m >= 0; m--) if (L[m]) return L[m];
  return null;
}
const ztl = new Map();   // a title's state: its alpha now, whether it should show, its sprite
let ztLastT = 0, ztGen = -1;
const ZT_COL = rgbF('#3B372F');   // a work's title, set tight (a phrase is spaced: data.js PH_TRACK)
/* one frame of titles, after the scene (it knows the tag, the callouts and the spot marks). Returns the sprite
   instances under the focus's treatment and over it (the focus's own works), whether more frames are needed; pushes
   the titles' boxes into st.drawn (kind zt: the hit test treats one as its dot) */
function titleFrame(now, full) {
  const t00 = performance.now(), v = st.view, s = v.s0 * v.k, dt = ztLastT ? Math.min(100, now - ztLastT) : 1e9, out = { under: [], over: [], busy: false, rast: 0 };
  ztLastT = now;
  if (ztGen !== spriteGen) { for (const e of ztl.values()) e.S = null; ztGen = spriteGen; }
  for (const e of ztl.values()) e.want = 0;
  let P = null;
  if (J.ti && ztStepOf(s) >= 0) {
    ztSync();
    const n = ztStepOf(s);
    if (!zt.steps[n]) { const t0 = performance.now(); if (!ztBuild(n, full ? () => true : () => performance.now() - t0 < 2)) out.busy = true; }
    if (zt.steps[n]) zt.prev = [];
    P = ztPlaced(s);
  }
  let shown = 0, hidden = 0;
  if (P) {
    const i0 = v.ins, open = [i0.l + 2, i0.t + 2, v.W - i0.r - 2, v.H - i0.b - 2], CELL = 64, grid = new Map(), obs = [];
    const addObs = (b) => { obs.push(b); for (let a = Math.floor(b[0] / CELL); a <= Math.floor(b[2] / CELL); a++) for (let c = Math.floor(b[1] / CELL); c <= Math.floor(b[3] / CELL); c++) { const h = a * 10007 + c; let l = grid.get(h); if (!l) grid.set(h, l = []); l.push(b); } };
    for (const L of st.drawn) if (L.kind !== 'zt' && (L.kind !== 't' || L.a == null || L.a > 0.05)) addObs([L.box.x, L.box.y, L.box.x + L.box.w, L.box.y + L.box.h]);
    if (st.tagRect) addObs([st.tagRect.x - 3, st.tagRect.y - 3, st.tagRect.x + st.tagRect.w + 3, st.tagRect.y + st.tagRect.h + 3]);
    if (LP.on) { addObs([LP.x - LP.Rd - 4, LP.y - LP.Rd - 4, LP.x + LP.Rd + 4, LP.y + LP.Rd + 4]); for (const h of LP.hits) addObs([h.box.x, h.box.y, h.box.x + h.box.w, h.box.y + h.box.h]); if (LP.box) addObs([LP.box.x, LP.box.y, LP.box.x + LP.box.w, LP.box.y + LP.box.h]); }
    const callout = new Set(st.titles.map((t) => t.i)), hit = (b) => {
      for (let a = Math.floor(b[0] / CELL); a <= Math.floor(b[2] / CELL); a++) for (let c = Math.floor(b[1] / CELL); c <= Math.floor(b[3] / CELL); c++) { const l = grid.get(a * 10007 + c); if (l) for (const o of l) if (b[0] < o[2] && o[0] < b[2] && b[1] < o[3] && o[1] < b[3]) return true; }
      return false;
    };
    const wx0 = WX(v, open[0] - 400), wx1 = WX(v, open[2] + 400), wy0 = WY(v, open[1] - 30), wy1 = WY(v, open[3] + 30);
    const fm = isEmpty(st.focus) ? null : fMask(st.focus), lm = lensMask(), mw = MW();
    for (const [i, sd] of P.at) {
      const X = M.X[i], Y = M.Y[i];
      if (X < wx0 || X > wx1 || Y < wy0 || Y > wy1) continue;
      const x = VX(v, X), y = VY(v, Y), b = ztBoxPx(i, sd), B = [x + b[0], y + b[1], x + b[2], y + b[3]];
      if (B[0] < open[0] || B[2] > open[2] || B[1] < open[1] || B[3] > open[3] || callout.has(i) || hit(B)) { if (B[2] > open[0] && B[0] < open[2] && B[3] > open[1] && B[1] < open[3]) hidden++; continue; }
      const key = i * 8 + sd;
      let e = ztl.get(key);
      if (!e) { e = { a: st.noFade ? 1 : 0, want: 1, S: null, i, sd }; ztl.set(key, e); }
      e.want = 1; e.x = x; e.y = y; e.B = B; e.foc = !!(fm && fm[i]); e.inR = ztInRange(i, lm, mw);
      shown++;
    }
  }
  // sprites within a budget (a title that waits for its sprite waits at alpha 0, then fades in)
  const t1 = performance.now();
  for (const e of ztl.values()) {
    if (!e.want || e.S) continue;
    const k = ztSpriteKey(e.i, e.sd);
    let S = sprites.get(k);
    if (!S && (full || performance.now() - t1 < 2)) { S = getSprite(k, () => rasterZTitle(ztLines(e.i), ztFlushR(e.sd))); out.rast++; }
    if (S) e.S = S; else out.busy = true;
  }
  if (out.rast) { ztstats.raster += out.rast; ztstats.rasterMs += performance.now() - t1; }
  for (const [key, e] of ztl) {
    const target = e.want && e.S ? 1 : 0;
    if (st.noFade) e.a = target; else if (e.a !== target) { e.a = target > e.a ? Math.min(1, e.a + dt / LFADE) : Math.max(0, e.a - dt / LFADE); if (e.a !== target) out.busy = true; }
    if (e.a <= 0 && !e.want) { ztl.delete(key); continue; }
    if (e.a <= 0 || !e.S || e.S.gen !== spriteGen) continue;
    if (!e.want) { const b = ztBoxPx(e.i, e.sd); e.x = VX(v, M.X[e.i]); e.y = VY(v, M.Y[e.i]); e.B = [e.x + b[0], e.y + b[1], e.x + b[2], e.y + b[3]]; }   // fading out, it keeps moving with the map
    const a = e.a * (e.inR ? 1 : ZT.OUT_A), inst = { S: e.S, x: e.B[0], y: (e.B[1] + e.B[3]) / 2, a, col: e.foc ? INKF : ZT_COL };
    (e.foc ? out.over : out.under).push(inst);
    if (e.want) st.drawn.push({ kind: 'zt', id: e.i, a: e.a, side: e.sd, inR: e.inR, box: { x: e.B[0], y: e.B[1], w: e.B[2] - e.B[0], h: e.B[3] - e.B[1] } });
  }
  ztstats.shown = shown; ztstats.hidden = hidden; ztstats.frameMs = performance.now() - t00;
  return out;
}
/* in idle time: the steps next to this one, and the sprites of the titles in view at this step and the next */
function prefetchTitles(lim) {
  if (!J.ti) return true;
  const v = st.view, s = v.s0 * v.k, n = ztStepOf(s * ZT.F * ZT.F);   // two steps ahead: the first step is ready before the zoom reaches it
  if (n < 0) return true;
  ztSync();
  if (!ztBuild(n, lim)) return false;
  const i0 = v.ins;
  for (const m of [ztStepOf(s), ztStepOf(s * ZT.F)]) {
    const P = m >= 0 ? zt.steps[m] : null; if (!P) continue;
    for (const [i] of P.at) {
      const x = VX(v, M.X[i]), y = VY(v, M.Y[i]);
      if (x < i0.l - 100 || x > v.W - i0.r + 100 || y < i0.t - 40 || y > v.H - i0.b + 40) continue;
      const sd = P.at.get(i), k = ztSpriteKey(i, sd);
      if (sprites.has(k)) continue;
      if (!lim()) return false;
      getSprite(k, () => rasterZTitle(ztLines(i), ztFlushR(sd)));
    }
  }
  return true;
}
