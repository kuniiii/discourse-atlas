/* state.js: the page's state in one place, and what follows from it (memoised by key).
   st: the view, the focus { where, what }, the sources filter (st.lens), the window, the tool, the hover and the picked work, the panels.
   J: the jig (the look). FJ: the focus switches. TM: the time mode. A change goes through the modules that own it
   (focus.js, time.js, jig.js), which mark what is dirty and ask for a frame (render.js: redraw).
   Exports: st, J, JDEF, FJ, FDEF, FOK, TM, TM_DEF, TM_OK, remember, forget, MW, wkey, weighted, lensKey, lensOn, lensMask, dirty. */
const JDEF = { pal: 'mauve', r: AREA.preview ? 1.3 : 0.85, emph: 1, smooth: 'none', lean: true, leanS: 0.5, fog: true, lev: 10, ld: 0.45, marks: false, ti: true };   // the default look
const J = { ...JDEF };
/* the focus switches: clicking a word (spot or place), a phrase while a place is open (narrow, replace, ask once),
   clicking a work (a card, or it becomes the focus), how the map draws the focus (dim, outline, halo) */
const FDEF = { wc: 'spot', phr: 'replace', work: 'card', draw: 'dim' };
const FOK = { wc: ['spot', 'place'], phr: ['narrow', 'replace', 'ask'], work: ['card', 'focus'], draw: ['dim', 'outline', 'halo'] };
const FJ = { ...FDEF };
/* time: a window of months, recency decay (half-life in months), or quarters; f: the box finding on or off */
const TM_DEF = { tm: 'win', hl: '6', f: 'on' }, TM_OK = { tm: ['win', 'decay', 'q'], hl: ['3', '6', '12'], f: ['on', 'off'] };
const TM = { ...TM_DEF };
/* what a module that is not in every build listens to (preview.js): hover(h), pick(i), view(), scroll() */
const HOOK = {};
const st = {
  view: null, picked: -1, pinAt: 0, tool: 'pan', drag: null, hover: null, win: [0, LASTM], playing: false, tab: 'focus',
  jig: false, panel: true, sheet: 1, sheetMin: false, intro: true, gestured: false,
  cornerBox: null, chipBoxes: [], introBox: null, lensObs: null, lensHid: [], fromAbout: false,   // a phone: the corner the intro takes under the name (labels keep out); a focus that was opened from the About tab (leaving it comes back there)
  timeOpen: false, xOk: false, ctl: null,   // a phone: the time strip open; the X and the chips may paint (main.js); the box of the map buttons (labels keep out)
  focus: { where: null, what: null }, lens: { src: [] }, ask: null, offer: null, open: {},
  debug: !BUILD.public && /(^|[?&#])debug=1(&|$)/.test(location.search + '&' + location.hash.slice(1)),   // a launch build: never
  // what the last frame drew (for hit tests, atlasWhy and the invariants)
  drawn: [], titles: [], titlesSkipped: [], spotMarks: [], tagRect: null, fscene: null, treat: [], treatMax: 0, scene: null,
  lines: true, gx: null, gxHot: -1, peek: -1,   // graph.js: its lines shown, what they were drawn to, the one under the pointer in the panel; preview.js: the work pointed at
  dotsDrawn: 0, focusDrawn: 0, lastDrawMs: 0, noFade: false, selfTesting: false,
};
/* memo: derived values by key, most recently used last. Past 400 keys the oldest go, but never the lenses, the decay
   weights or a where's mask (lens|, mw|, wh|), which every frame reads */
const memo = new Map(), MEMO_MAX = 400, MEMO_KEEP = /^(lens|mw|wh)\|/;
function remember(key, f) {
  if (memo.has(key)) { const v = memo.get(key); memo.delete(key); memo.set(key, v); return v; }
  const v = f(); memo.set(key, v);
  if (memo.size > MEMO_MAX) for (const k of memo.keys()) { if (memo.size <= MEMO_MAX * 0.8) break; if (!MEMO_KEEP.test(k)) memo.delete(k); }
  return v;
}
const forget = (prefix) => { for (const k of [...memo.keys()]) if (k.startsWith(prefix)) memo.delete(k); };
const MW = () => (TM.tm === 'decay' ? remember('mw|' + TM.hl, () => CA.decayWeights(NM, +TM.hl)) : null);
const wkey = () => st.win.join('.') + (TM.tm === 'decay' ? '|d' + TM.hl : '');
const weighted = () => TM.tm === 'decay';
/* the sources filter: st.lens.src holds the units it keeps (keys, in the data's order); none is no filter */
const lensKey = () => st.lens.src.join(',');
const lensOn = () => st.lens.src.length > 0;
const lensMask = () => remember('lens|' + lensKey(), () => CA.srcWorks(M, st.lens.src.map((k) => SRC.byKey.get(k))));
/* what a frame must rebuild before it draws: dots (their window, lens and focus classes), ground (fog, lean tint,
   contours), focus (the outline's buffers), place (the words' placement per band) */
const dirty = { dots: true, ground: true, focus: true, place: true };
const fmtW = (x) => (weighted() ? fmt.one(x) : int(x));
