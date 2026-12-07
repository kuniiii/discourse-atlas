/* regstyle.js: the region names, as atlases name areas: spaced italic serif capitals (Source Serif 4 Italic, OFL,
   self-hosted in fonts/), no box, a thin halo in the ground colour. The serif is used only here, on the canvas: main.js
   waits for it (at most SERIF_WAIT ms) before the first frame, so no name is drawn in the fallback first.
   Line breaks fall at ", " and before " and ", balanced, never inside a word. Canvas letterSpacing adds space after the
   last glyph too; widths here leave it out and the text is drawn half a track to the right, so it stays centred.
   The names are the top of the map's type: larger and more widely spaced than the biggest phrases (as atlases set the
   names of areas over the names of towns), not heavier, in the ink a little lighter (REG_LOOK).
   Hovered, a name turns ink and its region's outline is drawn as a hairline (regRingOps); a finger's hit box round a
   name is at least REG_TAP px each way (labels.js).
   Exports: SERIF_FACE, SERIF_WAIT, REG_TAP, REG_SPOTS, REG_LOOK, regLook, regionShape, rasterRegion, regFontsIn, regKey,
   regCol, regRingOps. */
const SERIF_FACE = 'italic 500 14px "Source Serif 4"', SERIF_WAIT = 1500, REG_TAP = 44;
const REG_FONT = '"Source Serif 4", Georgia, "Times New Roman", serif';
const REG_HOV = '#1E1E2E', REG_PAPER = '#EEEAE0';   // hovered, ink
/* size in px (a phone: sizePh), letter spacing in em, the share of ink over the paper, and how much of a name may be off
   the screen's edge (cut like the land) before it is left out */
const REG_LOOK = { size: 16, sizePh: 15, track: 0.22, ink: 0.9, edge: 1 / 4, maxL: 3 };
let regColF = null;
/* a test build tries other settings side by side: the names are measured, rastered and placed again */
function regLook(o) { Object.assign(REG_LOOK, o || {}); regColF = null; regFontsIn(); resetSprites(); dirty.place = true; return { ...REG_LOOK }; }
/* where a name may stand round its region's anchor, nearest first, in its own widths and heights */
const REG_SPOTS = [[0, 0], [0, -0.6], [0, 0.6], [-0.35, 0], [0.35, 0], [0, -1.1], [0, 1.1], [-0.35, -0.6], [0.35, -0.6], [-0.35, 0.6], [0.35, 0.6], [-0.6, 0], [0.6, 0], [0, -1.6], [0, 1.6], [-0.6, -1.1], [0.6, -1.1], [-0.6, 1.1], [0.6, 1.1], [0, -2.2], [0, 2.2]];
function regStyle() {
  const ph = phone(), size = ph ? REG_LOOK.sizePh : REG_LOOK.size, track = Math.round(REG_LOOK.track * size * 100) / 100;
  return { size, font: 'italic 500 ' + size + 'px ' + REG_FONT, track, halo: 4, maxL: REG_LOOK.maxL, wrap: Math.round((ph ? 130 : 180) * size / 14), lh: Math.round(size * 1.3 * 10) / 10 };
}
const regCache = new Map();
function regMeasure(t, S) {
  const key = S.font + '|' + S.track + '|' + t;
  let w = regCache.get(key);
  if (w == null) { mctx.font = S.font; mctx.letterSpacing = S.track + 'px'; w = mctx.measureText(t).width - S.track; mctx.letterSpacing = '0px'; regCache.set(key, w); }
  return w;
}
/* the name in at most maxL balanced lines: the fewest lines that fit the wrap width, else the most even split */
function regLines(name, S, mw) {
  const chunks = name.replace(/, /g, ',\u0001').replace(/ and /g, '\u0001and ').split('\u0001').map((t) => t.toUpperCase());
  const parts = (n, L) => {   // every split of n chunks into L runs
    if (L === 1) return [[n]];
    const out = []; for (let a = 1; a <= n - L + 1; a++) for (const rest of parts(n - a, L - 1)) out.push([a, ...rest]);
    return out;
  };
  let best = null;
  for (let L = 1; L <= Math.min(S.maxL, chunks.length); L++) {
    let bestL = null;
    for (const p of parts(chunks.length, L)) {
      let k = 0; const lines = p.map((a) => { const t = chunks.slice(k, k + a).join(' '); k += a; return t; });
      const m = Math.max(...lines.map(mw));
      if (!bestL || m < bestL.m) bestL = { lines, m };
    }
    if (bestL.m <= S.wrap) return bestL.lines;
    if (!best || bestL.m < best.m) best = bestL;
  }
  return best.lines;
}
const regKey = (r) => 'r' + r + ':' + (phone() ? 1 : 0);
const regShapes = new Map();
function regionShape(r) {
  const key = regKey(r);
  let sh = regShapes.get(key);
  if (!sh) {
    const S = regStyle(), mw = (t) => regMeasure(t, S), lines = regLines(REG[r].name, S, mw);
    sh = { S, lines, w: Math.ceil(Math.max(...lines.map(mw))), h: Math.ceil(lines.length * S.lh) };
    regShapes.set(key, sh);
  }
  return sh;
}
/* the web font came in (or the wait for it ran out): the names are measured again */
function regFontsIn() { regCache.clear(); regShapes.clear(); }
function rasterRegion(r) {
  const sh = regionShape(r), S = sh.S, pad = S.halo + 4, wc = sh.w + 2 * pad, hc = sh.h + 2 * pad;
  const s = makeSprite(wc, hc, wc / 2, hc / 2, 1, (c) => {
    c.font = S.font; c.letterSpacing = S.track + 'px'; c.textAlign = 'center';
    for (const pass of [0, 1]) sh.lines.forEach((t, k) => {
      const yy = -sh.h / 2 + S.lh * (k + 0.5), xx = S.track / 2;
      if (pass === 0) { c.lineWidth = S.halo; c.strokeStyle = GREEN; c.strokeText(t, xx, yy); } else { c.fillStyle = RED; c.fillText(t, xx, yy); }
    });
    c.letterSpacing = '0px';
  });
  s.sh = sh; return s;
}
const regCol = (hovered) => {
  if (!regColF) { const ink = hex3(REG_HOV), pa = hex3(REG_PAPER); regColF = [pa.map((v, i) => (v + (ink[i] - v) * REG_LOOK.ink) / 255), ink.map((x) => x / 255)]; }
  return regColF[hovered ? 1 : 0];
};
/* the hovered region's outline: its rings as hairlines in ink (the area lights up, not the label) */
function regRingOps(v, r, ops) {
  for (const R of REG[r].rings || []) {
    const n = R.length / 2;
    for (let k = 0; k < n; k++) {
      const b = (k + 1) % n;
      ops.push({ t: 'l', x0: VX(v, R[2 * k] / 1e4), y0: VY(v, R[2 * k + 1] / 1e4), x1: VX(v, R[2 * b] / 1e4), y1: VY(v, R[2 * b + 1] / 1e4), hw: 0.65, col: inkA(0.7) });
    }
  }
}
