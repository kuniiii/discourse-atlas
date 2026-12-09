/* data.js: atlas.v1.json, the model and what is derived from them once: names, the words (terms) and their sizes,
   the terrain grid, the cluster owner grid, a hover grid, the dot order, text measures.
   Exports: D, MT, M, N, NM, LASTM, IT, CL, REG, CUR, GR, VOC, TERMS, TN, ... (see below). */
/* the data, under the browser's normal cache rules (a changed file is fetched again, an unchanged one answers 304).
   One retry after 2 s on a network or server error; a stalled download gives up after 40 s. */
async function fetchData() {
  const once = async () => {
    const ac = new AbortController(), t = setTimeout(() => ac.abort(), 40000);
    try {
      const r = await fetch('atlas.v1.json', { signal: ac.signal });
      if (!r.ok) { const e = new Error('HTTP ' + r.status); e.retry = r.status >= 500; throw e; }
      return await r.json();
    } catch (e) {
      if (e && e.name === 'AbortError') { const a = new Error('the download took too long'); a.retry = false; throw a; }
      if (e && e.retry == null) e.retry = e instanceof TypeError;   // a network error
      throw e;
    } finally { clearTimeout(t); }
  };
  try { return await once(); } catch (e) { if (!e.retry) throw e; await new Promise((res) => setTimeout(res, 2000)); return once(); }
}
/* the picks (scripts/launch/build_picks.mjs: picks.v1.json), fetched beside the data; made for this atlas.v1.json or
   left out (the page then opens on the whole map's works, as before) */
const picksP = fetch('picks.v1.json').then((r) => (r.ok ? r.json() : null)).catch(() => null);
const D = await (async () => {
  try {
    const d = await fetchData();
    if (d.version !== 'atlas.v1') throw new Error('atlas.v1.json has version ' + d.version);
    return d;
  } catch (e) {
    const ld = document.getElementById('loading'); if (ld) ld.remove();
    document.getElementById('map').append(E('p', { class: 'nogl', text: 'The map’s data did not load (' + (e && e.message || e) + '). ' },
      E('button', { class: 'btn', type: 'button', text: 'Reload', onclick: () => location.reload() })));
    throw e;
  }
})();
/* the area's words and shape: its title, its sides, what one item of each kind is called (atlas-v4/area_words.py writes
   them into an area's data; the AI discourse area's are area.json, which build.py puts in BUILD) */
const MT = D.meta, AREA = MT.page = MT.page || BUILD.area, M = CA.model(D), TWO = M.TWO;   // TWO: the area compares two sides
const PK = await picksP.then((p) => (p && p.version === 'picks.v1' && p.atlas && String(p.atlas.sha256).startsWith(BUILD.data) ? p : null));
/* the live picks of any set: each work's closeness to its own cluster's centre by text and its text neighbours there */
const PICK_OPTS = PK ? (() => { const h = CA.b64u8(PK.home), u = new Uint16Array(h.length / 2); new Uint8Array(u.buffer).set(h); const sm = PK.same ? CA.b64u8(PK.same) : null; return PICKS.fromArrays(u, CA.b64u8(PK.homeNear), sm && new Uint32Array(sm.buffer, sm.byteOffset, sm.length / 4)); })() : null;
const IT = D.items, N = M.N, NM = M.NM, LASTM = NM - 1, MONTHS = MT.months;
const CL = D.clusters, REG = D.regions, CUR = D.currents, GR = D.groups, SER = D.series, VOC = D.vocab;
const gByKey = new Map(GR.map((g) => [g.key, g]));
const codeToId = new Map(CL.map((c) => [c.code, c.id]));
/* the sources a visitor can filter to (model.js: sourceUnits, read from the data); kinds by lens, papers first */
const SRC = CA.sourceUnits(M);
const KIND_NAME = AREA.kinds.map((k) => k.name), KIND_ORDER = AREA.kinds_order, STREAM = AREA.streams;
const SNAME = STREAM.map((s) => s.name), SUNIT = STREAM.map((s) => s.many), LUNIT = AREA.kinds.map((k) => k.many);
const SIDE_NAME = TWO ? AREA.sides.map((s) => s.name) : [null, null];   // the two groups as a visitor reads them (here Researchers: papers and preprints; AI builders: talks, Hacker News, YC, podcasts)
const SIDE_WORDS = TWO ? AREA.sides.map((s) => s.words) : ['', ''], fill = PICKS.fill;   // the same inside a sentence ("researchers")
const MSHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const int = fmt.int;
const monthName = (m) => { const s = MONTHS[m]; return MSHORT[+s.slice(5) - 1] + ' ' + s.slice(0, 4); };
const winText = (w) => (w[0] === w[1] ? monthName(w[0]) : monthName(w[0]) + ' to ' + monthName(w[1]));
/* quarters of the calendar: Q0 months of the first one lie before the data's first month */
const Q0 = (+MONTHS[0].slice(5) - 1) % 3, qOf = (m) => Math.floor((m + Q0) / 3), qWin = (q) => [Math.max(0, 3 * q - Q0), Math.min(LASTM, 3 * q - Q0 + 2)];
const QLAST = qOf(LASTM), qShort = (LASTM + Q0) % 3 !== 2;
const qMonths = MONTHS.slice(qWin(QLAST)[0]).map((m) => MSHORT[+m.slice(5) - 1]).join(' and ');
const qName = (q) => MT.quarters[q].replace('-', ' ');
const phDisp = (t) => VOC[t][1] || VOC[t][0];
const urlOf = (i) => D.url_prefixes[IT.p[i]] + IT.u[i];
/* a title: a link to the work, or plain text when the item has no address (an area's own records) */
const hasUrl = (i) => !!urlOf(i), refOf = (i) => (IT.r && IT.r[i]) || '';
const titleLink = (i, attrs, text) => (hasUrl(i) ? E('a', { class: 'item-title', href: urlOf(i), target: '_blank', rel: 'noopener', ...attrs, text }) : E('span', { class: 'item-title', ...attrs, text }));
const titleOf = (i) => IT.t[i] || (M.TWOF[i] >= 0 ? IT.t[M.TWOF[i]] : '') || 'Untitled';
const byRank = CA.byRank(M);
const sideOf = (i) => M.SIDE[i];
const VKEY = new Map(VOC.map((v, t) => [v[0], t]));
const ID_INDEX = new Map(); for (let i = 0; i < N; i++) ID_INDEX.set(M.ID[i], i);
const toIndex = (x) => (typeof x === 'number' ? x : ID_INDEX.has(x) ? ID_INDEX.get(x) : -1);

/* the dot order: a fixed shuffle so neither side is always on top; the preprint of a venue paper is its paper's dot */
const ORDER = (() => { const o = []; for (let i = 0; i < N; i++) if (!M.TW[i]) o.push(i); let s = 11; for (let i = o.length - 1; i > 0; i--) { s = (s * 1103515245 + 12345) % 2147483648; const j = s % (i + 1); [o[i], o[j]] = [o[j], o[i]]; } return o; })();
const SIDE_WORKS = (() => { const n = [0, 0]; for (const i of ORDER) n[sideOf(i)]++; return n; })();
/* a 64 x 64 grid over the map: the dot nearest a point */
const GI = 64, hgrid = new Map();
for (let i = 0; i < N; i++) { if (M.TW[i]) continue; const k = Math.floor(M.X[i] * GI) * 1000 + Math.floor(M.Y[i] * GI); if (!hgrid.has(k)) hgrid.set(k, []); hgrid.get(k).push(i); }
function nearestItem(x, y, rWorld, okFn) {
  const r = Math.ceil(rWorld * GI), gx = Math.floor(x * GI), gy = Math.floor(y * GI);
  let best = -1, bd = rWorld * rWorld;
  for (let i = gx - r; i <= gx + r; i++) for (let j = gy - r; j <= gy + r; j++) {
    const cell = hgrid.get(i * 1000 + j);
    if (!cell) continue;
    for (const k of cell) { const d = (M.X[k] - x) ** 2 + (M.Y[k] - y) ** 2; if (d < bd && (!okFn || okFn(k))) { bd = d; best = k; } }
  }
  return best;
}
/* the clusters' owner grid: which cluster's ground a point of the map is */
const GN = MT.grid.n, GPAD = MT.grid.pad;
const owner = (() => { const s = atob(D.owner), o = new Int16Array(s.length); for (let i = 0; i < s.length; i++) o[i] = s.charCodeAt(i) - 1; return o; })();
function ownerAtWorld(x, y) {
  const i = Math.floor((x + GPAD) / (1 + 2 * GPAD) * GN), j = Math.floor((y + GPAD) / (1 + 2 * GPAD) * GN);
  if (i < 0 || j < 0 || i >= GN || j >= GN) return -1;
  return owner[j * GN + i];
}
/* the terrain: build.py's density grid (320 x 320 over the padded square) */
const TG = D.terrain.n, TPAD = D.terrain.pad, TSPAN = 1 + 2 * TPAD;
const TBASE = (() => { const u = new Uint16Array(CA.b64u8(D.terrain.grid).buffer), f = new Float32Array(u.length); for (let i = 0; i < u.length; i++) f[i] = u[i] / 65535; return f; })();

/* colours */
const hex3 = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const rgbOf = (c) => { c = String(c).trim(); if (c[0] === '#') return hex3(c); const m = c.match(/[\d.]+/g); return m ? m.slice(0, 3).map(Number) : [238, 234, 224]; };
const mixc = (a, b, t) => 'rgb(' + a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(',') + ')';
/* two sides, one colour each (validated on the ground #EEEAE0; atlas-v3/notes.md has the results) */
const PALETTES = {
  iris: { name: 'Iris and ember', r: '#7C5CC4', b: '#D25A14' },
  blue: { name: 'Latte blue and peach', r: '#1E66F5', b: '#E2580A' },
  mauve: { name: 'Latte mauve and peach', r: '#8839EF', b: '#E2580A' },
  red: { name: 'Latte blue and red', r: '#1E66F5', b: '#D20F39' },
  green: { name: 'Latte green and mauve', r: '#2F8A1F', b: '#8839EF' },
  ink: { name: 'Ink, no colour', r: '#1E1E2E', b: '#9C968A' },
};
const COL = { ink: '#1E1E2E', ink2: '#3B372F', muted2: '#4D483F', white: '#FFFFFF', mapbg: '#EEEAE0', sel: '#F9E2AF', band: 'rgba(249,226,175,0.7)', cont: '#A89F8A', fog: [112, 110, 104], region: '#3B372F', side: ['#8839EF', '#E2580A'] };

/* type */
const SANS = '"Schibsted Grotesk", system-ui, sans-serif', MONO = '"Spline Sans Mono", ui-monospace, monospace';
const FONTS = { mark: '400 12px ' + SANS, markB: '600 12px ' + SANS, markN: '400 10.5px ' + MONO };
const mctx = document.createElement('canvas').getContext('2d');
const mcache = new Map();
function measure(text, font) {
  const key = font + '|' + text;
  let w = mcache.get(key);
  if (w == null) { mctx.font = FONTS[font] || font; mctx.letterSpacing = '0px'; w = Math.ceil(mctx.measureText(text).width) + 1; mcache.set(key, w); }
  return w;
}

/* the words on the map: build.py's terms, a phrase where its works crowd. Levels 1 to 3 are finer places that join
   the placement from zoom 2.25, 5 and 11.4. Size by the works there; ink by the same weight. */
const TERMS = D.terms, TN = TERMS.length;
const TLV = TERMS.map((q) => q[7] || 0), NLV = Math.max(0, ...TLV) + 1;
const LV_N = Array.from({ length: NLV }, (_, l) => TLV.filter((x) => x === l).length), TN0 = LV_N[0];
const TRANK = (() => { const seen = new Array(NLV).fill(0); return TLV.map((l) => seen[l]++ / Math.max(1, LV_N[l])); })();
const LV_BAND = [0, 2, 4, 6];
const TLO = Math.min(...TERMS.map((q) => q[3])), THI = Math.max(...TERMS.map((q) => q[3]));
const TONE = TERMS.map((q) => Math.sqrt((q[3] - TLO) / Math.max(1, THI - TLO)));
const TSIZE = TONE.map((t) => 5.5 + 13 * t);   // v3's size at zoom 1
const TWT = TONE.map((t) => (t > 0.62 ? 600 : t > 0.3 ? 500 : 400));
const TCOL = TONE.map((t) => mixc(hex3('#5A5446'), hex3('#1E1E2E'), Math.pow(t, 0.8)));
const HALO = 6;
/* label size, a gentle ramp as map apps use: a word's base size is the spike's (v3's at
   zoom 2.25, set by its works), times a smooth factor of the zoom, k^0.162, about 1.4 times from zoom 1 to zoom 8 and
   no more after. Set every frame from the zoom; no word is ever a stretched picture. Above PH_KNEE px the biggest
   phrases grow at PH_SLOPE the rate (the top one 20 px, not 24; their order kept), so the region names, set wider and
   spaced, stay the top of the map's type. */
const PH_KNEE = 18, PH_SLOPE = 0.4;
const TBASE_FS = TSIZE.map((t) => { const f = Math.min(t * Math.pow(2.25, 0.3), t + 9); return f > PH_KNEE ? PH_KNEE + (f - PH_KNEE) * PH_SLOPE : f; });
const SIZE_CAP = 1.4, sizeK = (k) => Math.min(SIZE_CAP, Math.pow(Math.max(1, k), 0.162));
const termFS = (j, k) => TBASE_FS[j] * sizeK(k);
const termText = (j) => phDisp(TERMS[j][0]);
const termR = (j) => (D.term_levels ? D.term_levels[TLV[j]][0] : D.term_r);
const tw10 = new Map();
/* a phrase is the name of a place, and names of places are spaced (the region names widely, REG_LOOK.track); a work's
   title is text and is set tight. PH_TRACK em between the letters keeps the two apart at the deep zooms, where both are
   small, where without it the two styles were too alike to tell apart (9 Dec 2026) */
const PH_TRACK = 0.04;
function termW10(j) {   // the word's width at 10 px in its own weight and spacing (canvas spaces after the last letter too: left out)
  let w = tw10.get(j);
  if (w == null) { mctx.font = TWT[j] + ' 10px ' + SANS; mctx.letterSpacing = PH_TRACK * 10 + 'px'; w = mctx.measureText(termText(j)).width - PH_TRACK * 10; mctx.letterSpacing = '0px'; tw10.set(j, w); }
  return w;
}
const TERM_OF = new Map(); TERMS.forEach((q, j) => { if (!TERM_OF.has(q[0])) TERM_OF.set(q[0], j); });   // a phrase's first (biggest) place
const BANDS = [1, 1.5, 2.25, 3.4, 5, 7.6, 11.4, 17, 26, 40];
const REG_OFF = [1.4, 1.8], MARK_OFF = 2.6;   // region names fade out from zoom 1.4 and are gone at 1.8: places and phrases take over
const bandOf = (k) => { let b = 0; while (b + 1 < BANDS.length && BANDS[b + 1] <= k + 1e-9) b++; return b; };
/* reading marks, found by code in build.py (a jig switch, off by default) */
const MK = D.marks;
const MARKS = [
  { key: 'middle', at: MK.middle, kind: 'middle', text: () => 'of the field', path: 'M7 1 V13 M1 7 H13', fill: 'none', dash: [], title: 'The middle', g: 'Broad works sit between many regions.', why: () => 'The mean position of all ' + int(MT.works) + ' works.' },
  { key: 'knot', at: MK.knot, kind: 'densest', text: () => CL[MK.knot_cluster].name, path: 'M7 1.5 L12.8 12 H1.2 Z', fill: 'ink', dash: [], model: true, title: 'A knot', g: 'One narrow topic, many works close together.', why: () => 'The densest of ' + MK.bins[0] + ' by ' + MK.bins[1] + ' cells: ' + int(MK.knot_n) + ' works within a cell of it, most in the place named here.' },
  { key: 'edge', at: MK.edge, kind: 'edge', text: () => CL[MK.edge_cluster].name, path: 'M7 1.5 L12.5 7 L7 12.5 L1.5 7 Z', fill: 'white', dash: [], model: true, title: 'An edge', g: 'Far from the middle: the specific and the separate.', why: () => 'The place of 40 or more items whose centre lies furthest from the middle.' },
  { key: 'bridge', at: MK.bridge, kind: 'bridge', text: () => phDisp(MK.bridge_phrase), path: 'M2 7 H12 M4 4 V10 M10 4 V10', fill: 'none', dash: [], title: 'A bridge', g: 'A phrase whose works split between two regions.', why: () => int(MK.bridge_n) + ' works carry it: ' + MK.bridge_regions.slice(0, 2).map(([r, n]) => int(n) + ' in ' + REG[r].name).join(' and ') + '. The mark sits at their mean.' },
  { key: 'gap', at: MK.gap, kind: 'gap', text: () => 'no works here', path: 'M7 1.5 A5.5 5.5 0 1 1 6.99 1.5 Z', fill: 'none', dash: [2, 2], title: 'A gap', g: 'Nothing here. A finding only if you expected something.', why: () => 'An empty patch of the map with the most works around it.' },
];
