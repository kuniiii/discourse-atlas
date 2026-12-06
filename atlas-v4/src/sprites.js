/* sprites.js: every text on the map is rastered once into a sprite atlas (GPU pages of at most 2048 x 2048 device pixels)
   and drawn by the GPU as a quad on whole device pixels. Two kinds:
   - channel sprites (words, region names, reading marks, spot names, compass names): red is the fill, green the halo,
     blue white. The shader colours the fill per word and paints the halo with the ground under each pixel (paper, fog,
     lean tint), so a halo never needs a new raster when the palette, the window or the tint changes.
   - plain sprites (the tag, the titles on their paper plates): premultiplied colour, drawn as they are.
   Up to 6 pages (3 on a phone). When they are full the atlas starts over, never inside a frame: the next frame resets
   it before it places the labels and rasters what it shows without a time budget, so no label blinks out. A tag whose
   count changes (a box being drawn, a play) is rastered again in one fixed slot, not cached once per count.
   A word is rastered at one of five size steps (TIERS) and drawn at its size now (termFS), never more than 1/0.9 off
   its raster, so it stays sharp; the size follows the zoom smoothly, the step only picks the raster.
   Exports: sprites, spritePages, spriteGen, getSprite, resetSprites, spritesDue, TIERS, tierOf, rasterWord, tagSprite ... */
const AW_MAX = 2048, PADS = 2, maxPages = () => (phone() ? 3 : 6);
const TIERS = [1, 1.1, 1.2, 1.3, 1.4];
const tierOf = (f) => { for (const t of TIERS) if (t >= f - 1e-6) return t; return TIERS[TIERS.length - 1]; };
const spritePages = [], sprites = new Map();
let spriteGen = 0, spriteDpr = 0, AW = AW_MAX, spritesFull = false;
const RED = 'rgb(255,0,0)', GREEN = 'rgb(0,255,0)', BLUE = 'rgb(0,0,255)';
/* a page is a GPU texture only: each sprite is drawn on a small scratch canvas and copied into its page at once, so
   the page never also lives in the CPU's memory */
const scratch = document.createElement('canvas'), sctx = scratch.getContext('2d', { willReadFrequently: false });
function resetSprites() {
  for (const P of spritePages) if (P.tex && gl && !gl.isContextLost()) gl.deleteTexture(P.tex);
  spritePages.length = 0; sprites.clear(); tagSlots.clear(); spriteGen++; spriteDpr = dpr; spritesFull = false;
}
/* at the start of a frame: does the atlas start over now (full, nearly full, or rastered for another pixel ratio)? */
function spritesDue() {
  const P = spritePages[spritePages.length - 1];
  return spriteDpr !== dpr || spritesFull || (spritePages.length >= maxPages() && !!P && P.y > AW * 0.85);
}
function newPage() {
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, AW, AW);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const P = { tex, x: PADS, y: PADS, rowH: 0, n: spritePages.length };
  spritePages.push(P); return P;
}
function alloc(w, h) {
  let P = spritePages[spritePages.length - 1] || newPage();
  if (P.x + w + PADS > AW) { P.y += P.rowH + PADS; P.x = PADS; P.rowH = 0; }
  if (P.y + h + PADS > AW) {
    if (spritePages.length >= maxPages()) spritesFull = true;   // one page over the cap until the next frame starts over
    P = newPage();
  }
  const r = { page: P, x: P.x, y: P.y, w, h };
  P.x += w + PADS; P.rowH = Math.max(P.rowH, h);
  return r;
}
/* a sprite of w x h css px, its anchor at (ax, ay) css px; draw(c) paints in css px around the anchor */
function makeSprite(wc, hc, ax, ay, mode, draw, into) {
  if (spriteDpr !== dpr && !into) resetSprites();   // outside a frame only: drawNow resets first (spritesDue)
  const w = Math.min(AW - 2 * PADS, Math.ceil(wc * dpr)), h = Math.min(AW - 2 * PADS, Math.ceil(hc * dpr)), r = into || alloc(w, h);
  if (scratch.width < w || scratch.height < h) { scratch.width = Math.max(scratch.width, w, 256); scratch.height = Math.max(scratch.height, h, 64); }
  const c = sctx;
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, w + 2, h + 2); c.beginPath(); c.rect(0, 0, w, h); c.clip();
  c.setTransform(dpr, 0, 0, dpr, Math.round(ax * dpr), Math.round(ay * dpr));
  c.textBaseline = 'middle'; c.lineJoin = 'round'; c.letterSpacing = '0px';
  try { draw(c); } finally { c.restore(); }
  gl.bindTexture(gl.TEXTURE_2D, r.page.tex); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  if (into) { const uw = into.w, uh = into.h;   // the scratch canvas is at least this big (tagSprite grew it)
    c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(w, 0, uw - w + 2, uh + 2); c.clearRect(0, h, uw + 2, uh - h + 2); c.restore();
    gl.texSubImage2D(gl.TEXTURE_2D, 0, r.x, r.y, uw, uh, gl.RGBA, gl.UNSIGNED_BYTE, scratch);   // the whole slot: the old text goes
  } else gl.texSubImage2D(gl.TEXTURE_2D, 0, r.x, r.y, w, h, gl.RGBA, gl.UNSIGNED_BYTE, scratch);   // the scratch canvas's top-left w x h
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  return { ...r, w, h, ax: Math.round(ax * dpr), ay: Math.round(ay * dpr), mode, gen: spriteGen, wc, hc };
}
function getSprite(key, make) { let s = sprites.get(key); if (!s) { s = make(); sprites.set(key, s); spriteStats.made++; } return s; }
const spriteStats = { made: 0 };
/* a word at a size step */
function rasterWord(j, tier) {
  const fs = TBASE_FS[j] * tier, tw = termW10(j) * fs / 10, wc = tw + HALO + 6, hc = fs * 1.4 + HALO + 4;
  const s = makeSprite(wc, hc, wc / 2, hc / 2, 1, (c) => {
    c.font = TWT[j] + ' ' + fs.toFixed(2) + 'px ' + SANS; c.textAlign = 'center';
    c.lineWidth = HALO; c.strokeStyle = GREEN; c.strokeText(termText(j), 0, 0);
    c.fillStyle = RED; c.fillText(termText(j), 0, 0);
  });
  s.tier = tier; return s;
}
/* a region name: uppercase, tracked; in a white box with an ink shadow (the jig's region boxes) or on a halo */
function regionShape(r) {
  if (RL) return regShapeV(r);
  const lines = CA.wrap(REG[r].name.toUpperCase(), 150, (t) => measure(t, 'reg'));
  return { lines, w: Math.max(...lines.map((t) => measure(t, 'reg'))), h: lines.length * LINE.reg };
}
function rasterRegion(r) {
  if (RL) return rasterRegionV(r);
  const sh = regionShape(r), wc = sh.w + 12 + 3 + 8, hc = sh.h + 8 + 3 + 8, ax = 4 + sh.w / 2 + 6, ay = 4 + sh.h / 2 + 4;
  const s = makeSprite(wc, hc, ax, ay, 1, (c) => {
    const bx = { x: -sh.w / 2 - 6, y: -sh.h / 2 - 4, w: sh.w + 12, h: sh.h + 8 };
    if (J.rbox) {
      c.fillStyle = RED; c.fillRect(bx.x + 3, bx.y + 3, bx.w, bx.h);
      c.fillStyle = BLUE; c.fillRect(bx.x, bx.y, bx.w, bx.h);
      c.lineWidth = 1.5; c.strokeStyle = RED; c.strokeRect(bx.x + 0.75, bx.y + 0.75, bx.w - 1.5, bx.h - 1.5);
    }
    c.font = FONTS.reg; c.letterSpacing = REG_TRACK + 'px'; c.textAlign = 'center';
    sh.lines.forEach((t, k) => {
      const yy = -sh.h / 2 + LINE.reg * (k + 0.5);
      if (!J.rbox) { c.lineWidth = HALO; c.strokeStyle = GREEN; c.strokeText(t, 0, yy); }
      c.fillStyle = RED; c.fillText(t, 0, yy);
    });
  });
  s.sh = sh; return s;
}
/* a reading mark: its icon and its name */
function rasterMark(j) {
  const m = MARKS[j], head = m.kind + ' ', t = m.text(), hw = measure(head, 'markB'), tw = measure(t, 'mark'), wc = 22 + hw + tw + HALO + 4, hc = 24;
  return makeSprite(wc, hc, 10, hc / 2, 1, (c) => {
    c.save(); c.translate(-7, -7); c.setLineDash(m.dash); c.lineWidth = 1.5; c.strokeStyle = RED;
    const p = new Path2D(m.path);
    if (m.fill !== 'none') { c.fillStyle = m.fill === 'ink' ? RED : BLUE; c.fill(p); }
    c.stroke(p); c.restore();
    c.textAlign = 'left'; c.lineWidth = HALO; c.strokeStyle = GREEN;
    c.font = FONTS.markB; c.strokeText(head, 11, 0); c.font = FONTS.mark; c.strokeText(t, 11 + hw, 0);
    c.fillStyle = RED; c.font = FONTS.markB; c.fillText(head, 11, 0); c.font = FONTS.mark; c.fillText(t, 11 + hw, 0);
  });
}
/* a name with a count beside it (another spot of the word), on a halo; the name in one or more lines (centred), the
   count after the last */
function rasterNameCount(word, n) {
  const lines = Array.isArray(word) ? word : [word], L = lines.length, nw = measure(n, 'markN');
  const lw = lines.map((t, k) => measure(t, 'markB') + (k === L - 1 ? 5 + nw : 0)), w = Math.max(...lw), wc = w + HALO + 4, hc = 22 + (L - 1) * 15;
  const s = makeSprite(wc, hc, wc / 2, hc / 2, 1, (c) => {
    c.textAlign = 'left'; c.lineWidth = HALO;
    for (const pass of [0, 1]) lines.forEach((t, k) => {
      const y = (k - (L - 1) / 2) * 15, x0 = -lw[k] / 2;
      if (pass === 0) { c.strokeStyle = GREEN; c.font = FONTS.markB; c.strokeText(t, x0, y); if (k === L - 1) { c.font = FONTS.markN; c.strokeText(n, x0 + lw[k] - nw, y); } }
      else { c.fillStyle = RED; c.font = FONTS.markB; c.fillText(t, x0, y); if (k === L - 1) { c.font = FONTS.markN; c.fillText(n, x0 + lw[k] - nw, y); } }
    });
  });
  s.tw = w; return s;
}
/* a compass ring's phrase: ink (same topic) or soft (around it), on a halo */
function rasterCompassName(label, ring) {
  const font = (ring ? '400 11.5px ' : '600 12px ') + SANS; mctx.font = font; mctx.letterSpacing = '0px';
  const tw = mctx.measureText(label).width, wc = tw + HALO + 4, hc = 20;
  const s = makeSprite(wc, hc, (HALO + 4) / 2, hc / 2, 1, (c) => {
    c.font = font; c.textAlign = 'left'; c.lineWidth = HALO; c.strokeStyle = GREEN; c.strokeText(label, 0, 0); c.fillStyle = RED; c.fillText(label, 0, 0);
  });
  s.tw = tw; return s;
}
/* a tag in a fixed slot (one per place that draws a tag): rastered again in place when its text changes */
const tagSlots = new Map();
function tagSprite(slot, name, sub) {
  const key = name + '|' + sub, T = tagSlots.get(slot);
  if (T && T.key === key && T.S.gen === spriteGen) return T.S;
  let into = null;
  if (T && T.S.gen === spriteGen) {
    mctx.letterSpacing = '0px'; mctx.font = '600 12.5px ' + SANS; const nw = mctx.measureText(name).width; mctx.font = '400 11px ' + MONO; const sw = sub ? mctx.measureText(sub).width + 8 : 0;
    if (Math.ceil((nw + sw + 20) * dpr) <= T.r.w) into = T.r;
  }
  if (!into) {   // a new slot, wide enough for this tag and for most names and counts: later texts are rastered into it
    const r = alloc(Math.min(AW - 2 * PADS, Math.ceil(Math.max(420, measure(name, '600 12.5px ' + SANS) + 140, tagWidth(name, sub) + 8) * dpr)), Math.ceil(26 * dpr));
    if (scratch.width < r.w || scratch.height < r.h) { scratch.width = Math.max(scratch.width, r.w, 256); scratch.height = Math.max(scratch.height, r.h, 64); }
    into = r;
  }
  const S = rasterTag(name, sub, into);
  tagSlots.set(slot, { key, S, r: into });
  return S;
}
/* the tag's width in css px, as rasterTag lays it out, without rastering it */
function tagWidth(name, sub) {
  mctx.letterSpacing = '0px'; mctx.font = '600 12.5px ' + SANS; const nw = mctx.measureText(name).width; mctx.font = '400 11px ' + MONO;
  return nw + (sub ? mctx.measureText(sub).width + (name ? 8 : 0) : 0) + 20;
}
/* the tag: a white label with an ink rule, the name and the count in mono */
function rasterTag(name, sub, into) {
  mctx.letterSpacing = '0px';
  mctx.font = '600 12.5px ' + SANS; const nw = mctx.measureText(name).width, gap = name ? 8 : 0; mctx.font = '400 11px ' + MONO; const sw = sub ? mctx.measureText(sub).width + gap : 0;   // no name (a phone's tag): the count alone, with even margins
  const w = nw + sw + 18, h = 24;
  const s = makeSprite(w + 2, h + 2, 1, 1, 0, (c) => {
    c.fillStyle = COL.white; c.fillRect(0, 0, w, h);
    c.lineWidth = 1.5; c.strokeStyle = COL.ink; c.strokeRect(0.75, 0.75, w - 1.5, h - 1.5);
    c.textAlign = 'left'; c.fillStyle = COL.ink; c.font = '600 12.5px ' + SANS; c.fillText(name, 9, h / 2 + 0.5);
    if (sub) { c.font = '400 11px ' + MONO; c.fillStyle = COL.ink2; c.fillText(sub, 9 + nw + gap, h / 2 + 0.5); }
  }, into);
  s.tw = w; s.th = h; return s;
}
/* a title in place: the source in bold and the title in up to two lines, on a paper plate (scene.js boxOf: w + 8 by
   18, plus TITLE_LH a line more); anchored at the middle of its left edge */
function rasterTitle(head, lines) {
  if (!Array.isArray(lines)) lines = [lines];
  const hw = measure(head + ' ', 'markB'), w = Math.max(hw + measure(lines[0], 'mark'), ...lines.slice(1).map((t) => measure(t, 'mark'))) + 2, pw = w + 8, ph = TITLE_H + (lines.length - 1) * TITLE_LH;
  const s = makeSprite(pw, ph, 4, ph / 2, 0, (c) => {
    c.globalAlpha = 0.92; c.fillStyle = COL.mapbg; c.fillRect(-4, -ph / 2, pw, ph); c.globalAlpha = 1;
    const y0 = -(lines.length - 1) * TITLE_LH / 2;
    c.textAlign = 'left'; c.fillStyle = COL.ink; c.font = FONTS.markB; c.fillText(head + ' ', 0, y0); c.font = FONTS.mark;
    lines.forEach((t, n) => c.fillText(t, n ? 0 : hw, y0 + n * TITLE_LH));
  });
  s.tw = w; return s;
}
/* a work's title when zoomed in (labels.js: titles), in its lines: fill and a thin halo, like a word, anchored at its
   left middle; flush right when it sits left of its dot */
function rasterZTitle(T, right) {
  const wc = T.w + 6, hc = T.h + 4, n = T.lines.length;
  const s = makeSprite(wc, hc, 3, hc / 2, 1, (c) => {
    c.font = ZT_FONT; c.textAlign = right ? 'right' : 'left'; c.lineWidth = 3;
    const x = right ? T.w - 1 : 0;
    T.lines.forEach((t, k) => { const y = (k - (n - 1) / 2) * ZT.LH; c.strokeStyle = GREEN; c.strokeText(t, x, y); });
    T.lines.forEach((t, k) => { const y = (k - (n - 1) / 2) * ZT.LH; c.fillStyle = RED; c.fillText(t, x, y); });
  });
  s.tw = T.w; return s;
}
/* a text in at most maxL lines of at most maxW px (the first line maxW - indent: a bold head before it); only a text
   longer than that ends in an ellipsis, at the end of its last line. mw(t) measures in the text's font.
   Returns { lines, clipped } */
function wrapLines(text, maxW, maxL, mw, indent) {
  const words = String(text || '').split(/\s+/).filter(Boolean), lines = [], room = (n) => maxW - (n ? 0 : indent || 0);
  let k = 0;
  while (k < words.length && lines.length < maxL) {
    let line = words[k++];
    while (k < words.length && mw(line + ' ' + words[k]) <= room(lines.length)) line += ' ' + words[k++];
    lines.push(line);
  }
  let clipped = k < words.length;
  for (let n = 0; n < lines.length; n++) {   // a word wider than its line, or the last line of a text that goes on
    const last = n === lines.length - 1 && clipped;
    if (!last && mw(lines[n]) <= room(n)) continue;
    let t = lines[n];
    if (last || mw(t) > room(n)) {
      while (t.length > 1 && mw(t + '…') > room(n)) { const sp = t.lastIndexOf(' '); t = sp > t.length * 0.5 ? t.slice(0, sp) : t.slice(0, -1); }
      lines[n] = t.replace(/[\s,.:;!?-]+$/, '') + '…'; if (!last) { lines.length = n + 1; clipped = true; }
    }
  }
  return { lines, clipped };
}
