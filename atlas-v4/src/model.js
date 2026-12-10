/* model.js: the data model and every number the page shows, pure (no DOM): tested in node against atlas.v1.json by
   checks/pure.mjs and checks/recompute.py. Ported from atlas-v3's pure block; only what v4 uses is here.
   Exports: CA. */
const CA = (() => {
  const inBox = (x, y, B) => x >= B[0] && x <= B[2] && y >= B[1] && y <= B[3];
  const normBox = (a, c) => [Math.min(a[0], c[0]), Math.min(a[1], c[1]), Math.max(a[0], c[0]), Math.max(a[1], c[1])];
  function b64u8(s) { const bin = atob(s), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; }
  function stemsOf(key) { return new Set(String(key).toLowerCase().split(/[\s\-/]+/).filter(Boolean).map((w) => w.slice(0, 5))); }

  /* ---------- the model: columns decoded once ----------
     A work is a venue paper with its arXiv preprint (one dot, indexed by the paper), or any other item.
     D.meta.page holds the area's words and shape (which side each lens is on, what its counts count): an area's data
     carries its own (atlas-v4/area_words.py); the AI discourse area's are atlas-v4/area.json, set by the page (data.js)
     and by scripts/launch/atlas_node.mjs. */
  function model(D) {
    const A = D.meta.page;
    if (!A) throw new Error('the data has no page words (meta.page; the AI discourse area has them in atlas-v4/area.json)');
    const IT = D.items, N = IT.id.length, K = D.clusters.length, NM = D.meta.months.length, WV = D.meta.weights;
    const X = new Float64Array(N), Y = new Float64Array(N), C = new Int16Array(N), L = new Uint8Array(N), MO = new Uint8Array(N),
      SE = new Uint16Array(N), MASK = new Int32Array(N), WC = new Uint8Array(N), WT = new Float64Array(N), STR = new Uint8Array(N), SIDE = new Uint8Array(N);
    for (let i = 0; i < N; i++) {
      X[i] = IT.x[i] / 1e4; Y[i] = IT.y[i] / 1e4; C[i] = IT.c[i]; L[i] = IT.l[i]; MO[i] = IT.mo[i]; SE[i] = IT.se[i]; MASK[i] = IT.m[i];
      WC[i] = IT.w[i] & 3; WT[i] = WV[WC[i]];
      STR[i] = D.series[SE[i]].stream; SIDE[i] = A.kinds[L[i]].side;
    }
    const TW = new Uint8Array(N), TWON = new Int32Array(N).fill(-1), TWOF = new Int32Array(N).fill(-1);
    for (const [t, v] of D.twins) { TW[t] = 1; TWON[v] = t; TWOF[t] = v; }
    // pooled month: a venue paper with a preprint counts at its first public appearance
    const MP = MO.slice();
    for (const [t, v] of D.twins) MP[v] = Math.min(MO[v], MO[t]);
    const off = new Uint32Array(b64u8(D.ph.off).buffer), flat = new Uint16Array(b64u8(D.ph.flat).buffer);
    const V = D.vocab.length, pn = new Uint32Array(V + 1);
    for (let k = 0; k < flat.length; k++) pn[flat[k] + 1]++;
    for (let t = 0; t < V; t++) pn[t + 1] += pn[t];
    const pitems = new Uint32Array(flat.length), fillp = pn.slice(0, V);
    for (let i = 0; i < N; i++) for (let k = off[i]; k < off[i + 1]; k++) pitems[fillp[flat[k]]++] = i;
    const REGOF = D.clusters.map((c) => c.region);
    const gBit = new Map(D.groups.map((g, b) => [g.key, b]));
    // a venue paper with a preprint carries both items' phrases, each once
    const WPH = new Map();
    for (const [t, v] of D.twins) {
      const a = Array.from(flat.subarray(off[v], off[v + 1]));
      for (let k = off[t]; k < off[t + 1]; k++) if (!a.includes(flat[k])) a.push(flat[k]);
      WPH.set(v, a);
    }
    const M = {
      D, A,               // the data as loaded (atlas.v1.json); the area's words and shape (meta.page)
      TWO: A.sides.length === 2,   // does the area compare two sides?
      N, K, NM, V,        // counts: items, clusters, months, phrases in the vocabulary
      X, Y,               // an item's place on the map, 0..1
      C, L,               // its cluster; its lens, by its place in D.lenses (here: 0 talks, 1 research, 2 Hacker News, 3 YC, 4 podcasts)
      MO, MP,             // its month; the pooled month (a venue paper with a preprint: the earlier of the two)
      SE, MASK,           // its series (a venue and year, an event, a show); the bit mask of its groups
      WC, WT, STR,        // its weight class and weight (Research and Builders pooled); its stream, by its place in D.streams (here: 0 talks, 1 venue, 2 arXiv, 3 HN, 4 YC, 5 podcasts)
      SIDE,               // its side: 0 the first (Researchers), 1 the second; 0 for all where the area has no two sides
      TW, TWON, TWOF,     // 1 for a preprint folded into its paper; the paper's preprint (or -1); the preprint's paper (or -1)
      off, flat,          // the phrases of item i: flat[off[i] .. off[i + 1]]
      pn, pitems,         // the items carrying phrase t: pitems[pn[t] .. pn[t + 1]]
      REGOF, gBit, WPH,   // a cluster's region; a group key's bit; a paper's phrases with its preprint's, each once
      gmemo: new Map(),   // group masks, by key
      SG: IT.sg, DT: IT.d, ID: IT.id,   // an item's signal (views, citations, points), date, id
      curMem: D.currents.map((c) => new Uint16Array(b64u8(c.members).buffer)),   // each current's members
    };
    ranks(M);
    return M;
  }
  /* rank within the item's own group: views within a talk event, citations within a venue and year, points on Hacker
     News. Rank = 1 + the items in the group with a strictly larger signal. */
  function ranks(M) {
    const RK = new Int32Array(M.N), RGN = new Int32Array(M.N), by = new Map();
    for (let i = 0; i < M.N; i++) {
      const s = M.D.series[M.SE[i]].stream;
      const c = M.A.streams[s].count;
      if (!c || c.rank !== 'series' || M.SG[i] == null) continue;
      if (!by.has(M.SE[i])) by.set(M.SE[i], []);
      by.get(M.SE[i]).push(i);
    }
    for (const list of by.values()) {
      const sigs = list.map((i) => M.SG[i]).sort((a, b) => b - a);
      for (const i of list) {
        let lo = 0, hi = sigs.length;
        while (lo < hi) { const mid = (lo + hi) >> 1; if (sigs[mid] > M.SG[i]) lo = mid + 1; else hi = mid; }
        RK[i] = lo + 1; RGN[i] = list.length;
      }
    }
    M.RK = RK; M.RGN = RGN;
  }
  /* list order: rank within the item's own group first; items with no rank newest first. A count of 0 is no rank:
     a paper nobody has cited yet does not sort above works with views, citations or points */
  const rankKey = (M, i) => (M.RK[i] && M.SG[i] > 0 ? (M.RK[i] - 1) / M.RGN[i] : 2);
  const byRank = (M) => (a, b) => rankKey(M, a) - rankKey(M, b) || (M.RK[a] && M.RK[b] ? (M.SG[b] || 0) - (M.SG[a] || 0) : 0) ||
    (M.DT[a] < M.DT[b] ? 1 : M.DT[a] > M.DT[b] ? -1 : 0) || (M.ID[a] < M.ID[b] ? -1 : 1);
  const inW = (m, w) => m >= w[0] && m <= w[1];
  /* a dot is in the window when its item, or the arXiv preprint sitting on it, appeared in the window */
  const dotInW = (M, i, w) => inW(M.MO[i], w) || (M.TWON[i] >= 0 && inW(M.MO[M.TWON[i]], w));

  /* ---------- sets ---------- */
  function groupSet(M, key) {
    if (M.gmemo.has(key)) return M.gmemo.get(key);
    const m = new Uint8Array(M.N);
    if (key === 'all') m.fill(1);
    else { const b = 1 << M.gBit.get(key); for (let i = 0; i < M.N; i++) if (M.MASK[i] & b) m[i] = 1; }
    M.gmemo.set(key, m);
    return m;
  }
  function litSet(M, lit) {
    if (!lit) return null;
    const m = new Uint8Array(M.N), j = lit.indexOf(':'), kind = lit.slice(0, j), v = lit.slice(j + 1);
    if (kind === 'r') { const r = +v; for (let i = 0; i < M.N; i++) if (M.REGOF[M.C[i]] === r) m[i] = 1; }
    else if (kind === 'c') { const c = +v; for (let i = 0; i < M.N; i++) if (M.C[i] === c) m[i] = 1; }
    else if (kind === 'k') { for (const i of M.curMem[+v]) m[i] = 1; }
    else if (kind === 's') return groupSet(M, v);
    else if (kind === 'p') { const t = +v; for (let k = M.pn[t]; k < M.pn[t + 1]; k++) m[M.pitems[k]] = 1; }
    return m;
  }
  /* a dot is lit when its item, or the arXiv preprint sitting on it, is in the set */
  const dotLit = (M, m, i) => m[i] === 1 || (M.TWON[i] >= 0 && m[M.TWON[i]] === 1);
  const workOf = (M, i) => (M.TWOF[i] >= 0 ? M.TWOF[i] : i);
  function worksOf(M, idxs) {
    const seen = new Uint8Array(M.N), out = [];
    for (const i of idxs) { const v = workOf(M, i); if (!seen[v]) { seen[v] = 1; out.push(v); } }
    return out;
  }
  function eachPh(M, v, f) {
    const a = M.WPH.get(v);
    if (a) { for (const t of a) f(t); return; }
    for (let k = M.off[v]; k < M.off[v + 1]; k++) f(M.flat[k]);
  }
  /* recency decay: a work of month m weighs 2^(-age / h), age in months before the corpus's last month */
  function decayWeights(NM, h) { const a = new Float64Array(NM); for (let m = 0; m < NM; m++) a[m] = Math.pow(2, -(NM - 1 - m) / h); return a; }
  /* works per lens per month, each at its first public appearance; with a set, only its works */
  function monthWorks(M, lm) {
    const out = Array.from({ length: M.D.lenses.length }, () => new Array(M.NM).fill(0));
    for (let v = 0; v < M.N; v++) if (!M.TW[v] && (!lm || dotLit(M, lm, v))) out[M.L[v]][M.MP[v]]++;
    return out;
  }

  /* ---------- what a box holds in a window: every item in its own series at its own month ---------- */
  function boxStats(M, B, w, mw) {
    const SN = M.A.streams.length, n = new Float64Array(SN), stTot = new Float64Array(SN), nRaw = new Int32Array(SN), inside = [];
    for (let i = 0; i < M.N; i++) {
      if (!inW(M.MO[i], w)) continue;
      const s = M.STR[i], a = mw ? mw[M.MO[i]] : 1;
      stTot[s] += a;
      if (inBox(M.X[i], M.Y[i], B)) { inside.push(i); n[s] += a; nRaw[s]++; }
    }
    const works = worksOf(M, inside);
    let total = works.length;
    if (mw) { total = 0; for (const v of works) total += mw[M.MP[v]]; }
    return { inside, works, n, nRaw, stTot, total, nWorks: works.length, nItems: inside.length, weighted: !!mw };
  }
  /* phrases that set a set of works apart from the rest of the window: weighted log-odds with an informative Dirichlet
     prior (Monroe, Colaresi and Quinn 2008); a phrase whose word stems are all in phrases listed before is skipped */
  function distinctPhrases(M, works, w, o, mw) {
    const V = M.V, df = new Float64Array(V), yi = new Float64Array(V);
    for (let v = 0; v < M.N; v++) { if (M.TW[v] || !dotInW(M, v, w)) continue; const a = mw ? mw[M.MP[v]] : 1; eachPh(M, v, (t) => { df[t] += a; }); }
    for (const v of works) { const a = mw ? mw[M.MP[v]] : 1; eachPh(M, v, (t) => { yi[t] += a; }); }
    let dfSum = 0, ni = 0;
    for (let t = 0; t < V; t++) { dfSum += df[t]; ni += yi[t]; }
    const a0 = o.prior * dfSum, nj = dfSum - ni, out = [];
    for (let t = 0; t < V; t++) {
      const c = yi[t];
      if (c < o.minIn) continue;
      const a = o.prior * df[t], cj = df[t] - c;
      const delta = Math.log((c + a) / (ni + a0 - c - a)) - Math.log((cj + a) / (nj + a0 - cj - a));
      const z = delta / Math.sqrt(1 / (c + a) + 1 / (cj + a));
      if (z >= o.z) out.push({ t, c, z });
    }
    out.sort((p, q) => q.z - p.z || p.t - q.t);
    const res = [], used = new Set();
    for (const p of out) {
      const s = stemsOf(M.D.vocab[p.t][0]);
      if ([...s].every((x) => used.has(x))) continue;
      res.push(p); s.forEach((x) => used.add(x));
      if (res.length === o.k) break;
    }
    return res;
  }
  /* the box finding, by code: which source is over-represented, the box's share of the map in the window's last calendar year against the one before (2025 and 2026 here), and a
     bridge (a distinct phrase whose works outside the box gather in another region) */
  const FIND_MIN = 10, BRIDGE_LIFT = 1.5;
  function boxFinding(M, S, B, w, mw, terms) {
    const wm = (m) => (mw ? mw[m] : 1), mo = M.D.meta.months, y2 = mo[M.NM - 1].slice(0, 4), y1 = String(+y2 - 1);
    const yEnd = mo.findIndex((x) => x.slice(0, 4) === y2) - 1, yFrom = Math.max(0, mo.findIndex((x) => x.slice(0, 4) === y1));   // the months of the year before: yFrom to yEnd (none when the data is one year)
    let Wall = 0, Wbox = 0;
    const yr = { a25: 0, b25: 0, a26: 0, b26: 0, y1, y2 };
    for (let i = 0; i < M.N; i++) {
      if (!M.WT[i]) continue;
      const m = M.MP[i], inb = inBox(M.X[i], M.Y[i], B), wt = M.WT[i];
      if (inW(m, w)) { const a = wt * wm(m); Wall += a; if (inb) Wbox += a; }
      if (m < yFrom) continue;
      if (m <= yEnd) { yr.a25 += wt; if (inb) yr.b25 += wt; } else { yr.a26 += wt; if (inb) yr.b26 += wt; }
    }
    const boxShare = Wall ? Wbox / Wall : 0;
    const streams = [];
    for (let j = 0; j < S.stTot.length; j++) if (S.stTot[j] > 0) streams.push({ j, n: S.n[j], N: S.stTot[j], nRaw: S.nRaw[j], ratio: boxShare ? (S.n[j] / S.stTot[j]) / boxShare : 0 });
    const elig = streams.filter((r) => r.nRaw >= FIND_MIN);
    const over = elig.length ? elig.reduce((a, b) => (b.ratio > a.ratio ? b : a)) : null;
    const under = elig.length ? elig.reduce((a, b) => (b.ratio < a.ratio ? b : a)) : null;
    yr.s25 = yr.a25 ? yr.b25 / yr.a25 : 0; yr.s26 = yr.a26 ? yr.b26 / yr.a26 : 0;
    const RN = M.D.regions.length, R = new Float64Array(RN), inR = new Float64Array(RN);
    const tpos = new Map(terms.map((p, k) => [p.t, k])), outT = terms.map(() => new Float64Array(RN)), outTot = terms.map(() => 0), dfT = terms.map(() => 0);
    let Wworks = 0;
    for (let v = 0; v < M.N; v++) {
      if (M.TW[v] || !dotInW(M, v, w)) continue;
      const a = wm(M.MP[v]), r = M.REGOF[M.C[v]], inb = inBox(M.X[v], M.Y[v], B);
      Wworks += a; R[r] += a; if (inb) inR[r] += a;
      eachPh(M, v, (t) => { const k = tpos.get(t); if (k == null) return; dfT[k] += a; if (!inb) { outT[k][r] += a; outTot[k] += a; } });
    }
    let mainReg = 0;
    for (let r = 1; r < RN; r++) if (inR[r] > inR[mainReg]) mainReg = r;
    const phrase = terms.length ? { t: terms[0].t, c: terms[0].c, z: terms[0].z, nb: S.total, out: dfT[0] - terms[0].c, nout: Wworks - S.total } : null;
    let bridge = null;
    terms.forEach((p, k) => {
      for (let r = 0; r < RN; r++) {
        if (r === mainReg || !outTot[k] || !R[r]) continue;
        const n = outT[k][r], lift = (n / outTot[k]) / (R[r] / Wworks);
        if (n >= FIND_MIN && lift >= BRIDGE_LIFT && (!bridge || n > bridge.n || (n === bridge.n && lift > bridge.lift))) bridge = { t: p.t, r, n, tot: outTot[k], lift, inBox: p.c };
      }
    });
    return { Wall, Wbox, boxShare, streams, over, under, yr, phrase, mainReg, mainW: inR[mainReg], bridge, Wworks };
  }

  /* ---------- one focus: a WHERE and an optional WHAT, counted in works ----------
     where: null (the whole map), { k: 'r', id } a region, { k: 'c', id } a cluster, { k: 'b', B } a box, { k: 'n', i, ids }
     a work and its nearest works, { k: 's', j, ids } a spot (the works under a word). what: an item mask or null. */
  function whereItems(M, wh) {
    if (!wh) return null;
    const m = new Uint8Array(M.N);
    if (wh.k === 'r') { for (let i = 0; i < M.N; i++) if (M.REGOF[M.C[i]] === wh.id) m[i] = 1; }
    else if (wh.k === 'c') { for (let i = 0; i < M.N; i++) if (M.C[i] === wh.id) m[i] = 1; }
    else if (wh.k === 'b') { for (let v = 0; v < M.N; v++) if (!M.TW[v] && inBox(M.X[v], M.Y[v], wh.B)) m[v] = 1; }
    else if (wh.k === 'n' || wh.k === 's') { for (const v of wh.ids) m[v] = 1; }
    return m;
  }
  /* a spot: its phrase's works within the word's radius of the word's place (build.py's count, the tooltip's) */
  function spotWorks(M, t, x, y, r) {
    const seen = new Uint8Array(M.N), out = [], r2 = r * r;
    for (let k = M.pn[t]; k < M.pn[t + 1]; k++) {
      const v = workOf(M, M.pitems[k]);
      if (seen[v]) continue;
      seen[v] = 1;
      if ((M.X[v] - x) ** 2 + (M.Y[v] - y) ** 2 <= r2) out.push(v);
    }
    return out.sort((a, b) => a - b);
  }
  function focusWorks(M, whereM, whatM) {
    const f = new Uint8Array(M.N);
    for (let v = 0; v < M.N; v++) {
      if (M.TW[v]) continue;
      if (whereM && !dotLit(M, whereM, v)) continue;
      if (whatM && !dotLit(M, whatM, v)) continue;
      f[v] = 1;
    }
    return f;
  }
  /* ---------- the sources a visitor can filter to, read from the data (never listed by hand) ----------
     Each of the data's dishes (a venue, arXiv, an event series, Hacker News, YC, the podcasts) is one source. A dish
     whose items carry several source names (the year and "online" dropped) is split into them: AI Engineer talks into
     World's Fair, Europe, NYC, ...; the podcasts into their shows. A dish named after one of its names stays one
     source: "Figma Config talks" holds Config, Config India and Schema; "YC companies" holds its batches, which are
     dates (the strip filters by date). A unit is a leaf; a split dish and a kind (the lens: papers, talks, ...) only
     group units. A work is in a unit when its item, or the arXiv preprint sitting on it, is (as dotLit). */
  const srcName = (s) => String(s).replace(/\s+online$/i, '').replace(/\s+(19|20)\d\d$/, '').trim();
  const slugOf = (s) => String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/&/g, ' and ').replace(/['’]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  function sourceUnits(M) {
    if (M.units) return M.units;
    const D = M.D, IT = D.items, gl = new Map(D.groups.map((g) => [g.key, g.label])), dishes = [], units = [];
    const dishOf = new Int16Array(D.sources.length).fill(-1), kindOf = new Int16Array(D.sources.length).fill(-1);
    for (let i = 0; i < M.N; i++) {
      const s = IT.s[i];
      if (dishOf[s] >= 0) continue;
      kindOf[s] = M.L[i];
      for (let d = 0; d < D.dishes.length; d++) if (M.MASK[i] & (1 << M.gBit.get(D.dishes[d]))) { dishOf[s] = d; break; }
    }
    const taken = new Set(D.groups.map((g) => g.key));   // a show or an event never takes a group's key
    D.dishes.forEach((key, d) => {
      const srcs = []; for (let s = 0; s < D.sources.length; s++) if (dishOf[s] === d) srcs.push(s);
      if (!srcs.length) return;
      const label = gl.get(key) || key, names = [...new Set(srcs.map((s) => srcName(D.sources[s])))];
      const words = new Set(label.toLowerCase().split(/[^a-z0-9&]+/).filter(Boolean));
      // "Figma Config talks" holds Config, Config India and Schema: half of them or more. One "Journal of ..." does not name "Journal papers"
      const namedAfter = 2 * names.filter((n) => words.has(n.toLowerCase().replace(/^(the|a|an)\s+/, '').split(/\s+/)[0])).length >= names.length;
      const dish = { key, label, kind: kindOf[srcs[0]], split: names.length > 1 && !namedAfter, units: [] };
      if (!dish.split) { dish.units.push(units.length); units.push({ key, label: names.length === 1 ? names[0] : label, dish: key, kind: dish.kind, srcs }); }
      else for (const name of names) {
        let k = slugOf(name); if (taken.has(k)) k = key + '-' + k; taken.add(k);
        dish.units.push(units.length); units.push({ key: k, label: name, dish: key, kind: dish.kind, srcs: srcs.filter((s) => srcName(D.sources[s]) === name) });
      }
      dishes.push(dish);
    });
    const unitOfSrc = new Int16Array(D.sources.length).fill(-1);
    units.forEach((u, k) => { for (const s of u.srcs) unitOfSrc[s] = k; });
    const UI = new Int16Array(M.N);   // each item's unit
    for (let i = 0; i < M.N; i++) UI[i] = unitOfSrc[IT.s[i]];
    const n = new Float64Array(units.length);
    for (let v = 0; v < M.N; v++) { if (M.TW[v]) continue; n[UI[v]]++; const t = M.TWON[v]; if (t >= 0 && UI[t] !== UI[v]) n[UI[t]]++; }
    units.forEach((u, k) => { u.n = n[k]; });
    // a split dish's units, biggest first
    for (const d of dishes) if (d.split) d.units.sort((a, b) => units[b].n - units[a].n || a - b);
    M.units = { units, dishes, UI, byKey: new Map(units.map((u, k) => [u.key, k])) };
    return M.units;
  }
  /* the works in any of the units (indices), as a mask; null for none (no filter) */
  function srcWorks(M, idx) {
    if (!idx || !idx.length) return null;
    const U = sourceUnits(M), on = new Uint8Array(U.units.length), f = new Uint8Array(M.N);
    for (const k of idx) on[k] = 1;
    for (let v = 0; v < M.N; v++) {
      if (M.TW[v]) continue;
      if (on[U.UI[v]] || (M.TWON[v] >= 0 && on[U.UI[M.TWON[v]]])) f[v] = 1;
    }
    return f;
  }
  /* works per unit in the window (mw: decay weights instead); a paper with an arXiv preprint counts under both */
  function srcCounts(M, w, mw) {
    const U = sourceUnits(M), n = new Float64Array(U.units.length);
    for (let v = 0; v < M.N; v++) {
      if (M.TW[v]) continue;
      const a = mw ? mw[M.MP[v]] : dotInW(M, v, w) ? 1 : 0;
      if (!a) continue;
      n[U.UI[v]] += a; const t = M.TWON[v]; if (t >= 0 && U.UI[t] !== U.UI[v]) n[U.UI[t]] += a;
    }
    return n;
  }
  /* the units whose items all sit in a data group ('research', 'builders', 'venue', 'aie', 'podcasts', ...): an old
     address's side or source lens, and the shortest way to write a set of units */
  function unitsOfGroup(M, key) {
    if (!M.gBit.has(key)) return [];
    const U = sourceUnits(M), b = 1 << M.gBit.get(key), all = new Uint8Array(U.units.length).fill(1), any = new Uint8Array(U.units.length);
    for (let i = 0; i < M.N; i++) { const u = U.UI[i]; if (M.MASK[i] & b) any[u] = 1; else all[u] = 0; }
    const out = []; for (let k = 0; k < U.units.length; k++) if (all[k] && any[k]) out.push(k);
    return out;
  }
  /* a focus's counts under the lenses, and the whole map under the same lenses (the tick) */
  function focusCount(M, fm, w, mw, lm) {
    let n = 0, r = 0, nAll = 0, mapN = 0, mapR = 0;
    const months = new Array(M.NM).fill(0);
    for (let v = 0; v < M.N; v++) {
      if (M.TW[v] || (lm && !lm[v])) continue;
      const inw = mw ? true : dotInW(M, v, w), a = mw ? mw[M.MP[v]] : 1, res = M.SIDE[v] === 0;
      if (inw) { mapN += a; if (res) mapR += a; }
      if (fm && !fm[v]) continue;
      nAll++; months[M.MP[v]]++;
      if (inw) { n += a; if (res) r += a; }
    }
    return { n, r, b: n - r, nAll, months, mapN, mapR, share: n ? r / n : 0, mapShare: mapN ? mapR / mapN : 0 };
  }
  function nearestWorks(M, i, k) {
    const d = [];
    for (let v = 0; v < M.N; v++) if (!M.TW[v]) d.push([(M.X[v] - M.X[i]) ** 2 + (M.Y[v] - M.Y[i]) ** 2, v]);
    d.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    return d.slice(0, k + 1).map((p) => p[1]);
  }

  /* ---------- the address (v3's keys, so an atlas-v3 link opens the same view) ---------- */
  function encodeHash(s) {
    const p = [];
    if (s.c != null) p.push('c=' + s.c);
    p.push('w=' + s.w[0] + '.' + s.w[1]);
    if (s.l) p.push('l=' + encodeURIComponent(s.l));
    p.push('s=none');
    p.push('b=' + (s.b ? s.b.map((x) => Math.round(x * 1e4)).join(',') : 'none'));
    if (s.z) p.push('z=' + s.z.k.toFixed(3) + ',' + s.z.cx.toFixed(4) + ',' + s.z.cy.toFixed(4));
    if (s.t) p.push('t=' + s.t);
    for (const [k, v] of Object.entries(s.x || {})) if (v != null && v !== '') p.push(k + '=' + encodeURIComponent(v).replace(/%2C/g, ','));
    return '#' + p.join('&');
  }
  function decodeHash(h) {
    const o = {};
    for (const part of String(h || '').replace(/^#/, '').split('&')) {
      const j = part.indexOf('=');
      if (j < 0) continue;
      const k = part.slice(0, j), v = part.slice(j + 1);
      if (k === 'c') o.c = v;
      else if (k === 'w') { const a = v.split('.'); if (a.length === 2) o.w = a; }
      else if (k === 'l') { try { o.l = decodeURIComponent(v); } catch (e) { /* a broken address */ } }
      else if (k === 'b') o.b = v === 'none' ? null : v.split(',').map((x) => +x / 1e4);
      else if (k === 'z') { const a = v.split(',').map(Number); if (a.length === 3 && a.every(isFinite)) o.z = { k: a[0], cx: a[1], cy: a[2] }; }
      else if (k === 't') o.t = v;
      else if (k === 's' || k === 'n' || k === 'm') continue;
      else { o.x = o.x || {}; try { o.x[k] = decodeURIComponent(v); } catch (e) { /* a broken address */ } }
    }
    return o;
  }
  function wrap(text, maxW, measure) {
    const words = String(text).split(/\s+/).filter(Boolean), lines = [];
    for (const w of words) { const last = lines[lines.length - 1]; if (last != null && measure(last + ' ' + w) <= maxW) lines[lines.length - 1] = last + ' ' + w; else lines.push(w); }
    return lines;
  }
  function clip(text, n) {
    const t = String(text || '');
    if (t.length <= n) return t;
    const cut = t.slice(0, n), sp = cut.lastIndexOf(' ');
    return (sp > n * 0.6 ? cut.slice(0, sp) : cut).replace(/[\s,.:;!?-]+$/, '') + '…';
  }
  return { inBox, normBox, b64u8, stemsOf, model, rankKey, byRank, inW, dotInW, groupSet, litSet, dotLit, workOf, worksOf, eachPh,
    decayWeights, monthWorks, boxStats, distinctPhrases, FIND_MIN, BRIDGE_LIFT, boxFinding, whereItems, spotWorks, focusWorks, sourceUnits, srcWorks, srcCounts, unitsOfGroup, slugOf,
    focusCount, nearestWorks, encodeHash, decodeHash, wrap, clip };
})();
