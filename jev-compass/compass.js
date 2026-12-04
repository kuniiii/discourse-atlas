// compass.js: the Jev compass in the browser (AI Discourse Atlas, 4 Dec 2026). An ES module, no build step.
//
//   import compass from "./compass.js";
//   await compass.load("compass.json", { worker: "https://canon-jev.example.workers.dev" });
//   compass.resolve("agent memroy")      -> { text, chips, matches, best, confident }
//   compass.rings(phraseId, {chips})     -> { phrase, inner, middle, hidden, works }  each ring: [{ id, label, w, rank }], strongest first
//   await compass.ask("interfaces for agentic development environments")
//                                        -> { from: "precompute" | "live" | "precompute-fallback", chips, query, phrase, inner, middle, hidden, works, reading, usage, note }
//   compass.hop(phraseId)                -> rings, and a crumb on compass.trail
//   compass.back(n)                      -> the result kept at crumb n (the trail is cut after it)
//   compass.trail                        -> [{ label, phraseId, query, result }], the breadcrumb
//
// What is whose: the rings are Jev's reading (a model, jev-1.14.0) of the nearest phrases by meaning; the works are the
// embedding's nearest; sources, venues, shows and years named in words are read by code here and always win over Jev.

const DEFAULT_WORKER = "https://canon-jev.example.workers.dev";
const LENS = { r: "research", t: "talks", n: "news", y: "yc", p: "podcasts" };
const STOP = new Set(("a an the of for and or in on to with about what whats how does do is are who where which that this from by vs " +
  "versus says say think thinks doing use using new into at it its as be me my i show find").split(" "));

// ---------------------------------------------------------------- sources named in words (code wins over Jev)
const SOURCE_RULES = [
  { rx: /\b(hacker news|hn)\b/i, chip: { kind: "source", lens: "news", label: "Hacker News" } },
  { rx: /\b(yc|y combinator|startups?|companies|company)\b/i, chip: { kind: "source", lens: "yc", label: "YC companies" } },
  { rx: /\b(podcasts?)\b/i, chip: { kind: "source", lens: "podcasts", label: "Podcasts" } },
  { rx: /\b(talks?|ai engineer)\b/i, chip: { kind: "source", lens: "talks", label: "Talks" } },
  { rx: /\b(papers?|research|arxiv|hci research)\b/i, chip: { kind: "source", lens: "research", label: "Research" } },
];
const VENUES = [["chi", "CHI"], ["uist", "UIST"], ["cscw", "PACM HCI"], ["iui", "IUI"], ["dis", "DIS"], ["c&c", "C&C"], ["arxiv", "arXiv cs.HC"]];
const SHOWS = [[/lenny'?s( podcast)?/i, "Lenny's Podcast", "podcasts"], [/latent space/i, "Latent Space", "podcasts"], [/how i ai/i, "How I AI", "podcasts"],
  [/dive club/i, "Dive Club", "podcasts"], [/pragmatic engineer/i, "The Pragmatic Engineer", "podcasts"], [/world'?s fair/i, "World's Fair", "talks"],
  [/\bconfig\b/i, "Config", "talks"], [/\bhatch\b/i, "Hatch", "talks"], [/\bschema\b/i, "Schema", "talks"]];

function readChips(text) {
  let rest = " " + text + " ";
  const chips = [];
  const take = (rx) => { rest = rest.replace(rx, " "); };
  for (const [rx, label, lens] of SHOWS) if (rx.test(rest)) { chips.push({ kind: "show", label, lens, fixed: true }); take(new RegExp(rx.source, "gi")); }
  for (const [k, v] of VENUES) {
    const rx = new RegExp(`(?<![a-z])${k.replace("&", "\\&")}(?![a-z])`, "i");
    if (rx.test(rest)) { chips.push({ kind: "venue", label: v, venue: v, lens: "research", fixed: true }); take(new RegExp(rx.source, "gi")); }
  }
  for (const m of rest.matchAll(/\b(2025|2026)\b/g)) chips.push({ kind: "year", label: m[1], year: m[1], fixed: true });
  take(/\b(2025|2026)\b/g);
  for (const { rx, chip } of SOURCE_RULES) {
    if (rx.test(rest) && !chips.some((c) => c.lens === chip.lens && c.kind !== "year")) chips.push({ ...chip, fixed: true });
    take(new RegExp(rx.source, "gi"));
  }
  return { chips, rest: rest.replace(/\s+/g, " ").trim() };
}

// ---------------------------------------------------------------- fuzzy matching (typo tolerant)
function toks(s) {
  return (s.toLowerCase().replace(/[‘’]/g, "'").match(/[a-z0-9][a-z0-9+#'.-]*[a-z0-9+#]|[a-z0-9]/g) || [])
    .map((t) => (t.length > 3 && t.endsWith("s") && !t.endsWith("ss") ? t.slice(0, -1) : t));
}

function lev(a, b, cap) {
  if (Math.abs(a.length - b.length) > cap) return cap + 1;
  let pp = null, prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    let lo = i;
    for (let j = 1; j <= b.length; j++) {
      let v = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] !== b[j - 1] ? 1 : 0));
      if (pp && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, pp[j - 2] + 1); // a swap counts once
      cur.push(v);
      lo = Math.min(lo, v);
    }
    if (lo > cap) return cap + 1;
    pp = prev; prev = cur;
  }
  return prev[b.length];
}

// ---------------------------------------------------------------- state
const S = { C: null, worker: DEFAULT_WORKER, docs: [], inv: new Map(), vocab: [], df: new Map(), byLen: new Map(), expandCache: new Map() };
const trail = [];

function decodeId(s, i) { return S.B[s[i]] * 64 + S.B[s[i + 1]]; }

function phraseLabel(k) { return S.C.phrases[k][1]; }

function work(n) {
  const w = S.C.works[n];
  return { id: w[0], title: w[1], lens: LENS[w[2]], source: S.C.sources[w[3]], month: w[4], region: w[5], cluster: w[6],
    regionName: S.C.regions[w[5]]?.[0], clusterName: S.C.clusters[w[6]]?.[0] };
}

function index() {
  const C = S.C;
  S.B = Object.fromEntries([...C.B64].map((c, i) => [c, i]));
  const docs = [];
  const words = (...ss) => { const t = ss.flatMap(toks); const c = t.filter((x) => !STOP.has(x)); return [...new Set(c.length ? c : t)]; };
  C.phrases.forEach(([key, disp], k) => docs.push({ kind: "phrase", id: k, label: disp, t: words(key, disp) }));
  for (const [id, [name, ph]] of Object.entries(C.regions)) docs.push({ kind: "region", id: +id, label: name, t: words(name), phrases: ph });
  for (const [id, [name, ph]] of Object.entries(C.clusters)) docs.push({ kind: "cluster", id: +id, label: name, t: words(name), phrases: ph });
  C.works.forEach((w, n) => docs.push({ kind: "work", id: n, label: w[1], t: words(w[1]) }));
  docs.forEach((d, i) => {
    for (const t of d.t) {
      if (!S.inv.has(t)) S.inv.set(t, []);
      S.inv.get(t).push(i);
      S.df.set(t, (S.df.get(t) || 0) + 1);
    }
  });
  S.docs = docs;
  S.vocab = [...S.df.keys()];
}

function expand(t) {
  if (S.expandCache.has(t)) return S.expandCache.get(t);
  const out = new Map();
  if (S.df.has(t)) out.set(t, 1);
  for (const v of S.vocab) {
    if (v === t) continue;
    if (t.length >= 3 && v.startsWith(t)) out.set(v, Math.max(out.get(v) || 0, 0.8));
    else if (t.length >= 5 && Math.abs(v.length - t.length) <= 2 && v[0] === t[0] && lev(t, v, t.length >= 8 ? 2 : 1) <= (t.length >= 8 ? 2 : 1)) out.set(v, Math.max(out.get(v) || 0, 0.7));
  }
  S.expandCache.set(t, out);
  return out;
}

// ---------------------------------------------------------------- the API
async function load(url, opts = {}) {
  if (opts.worker !== undefined) S.worker = opts.worker;
  const r = await fetch(url);
  if (!r.ok) throw new Error(`compass: could not load ${url} (${r.status})`);
  S.C = await r.json();
  index();
  return { phrases: S.C.phrases.length, works: S.C.works.length, model: S.C.model, cost: S.C.cost };
}

function resolve(text) {
  const { chips, rest } = readChips(text || "");
  const qt = [...new Set(toks(rest).filter((t) => !STOP.has(t)))];
  const N = S.docs.length;
  const score = new Map();
  for (const t of qt) {
    const ex = expand(t);
    const idf = Math.log(N / (1 + Math.min(...[...ex.keys()].map((v) => S.df.get(v)), N)));
    const best = new Map();
    for (const [v, w] of ex) for (const i of S.inv.get(v) || []) best.set(i, Math.max(best.get(i) || 0, w));
    for (const [i, w] of best) {
      const s = score.get(i) || { s: 0, hit: 0, q: 0 };
      s.s += w * idf; s.hit += 1; s.q += w;
      score.set(i, s);
    }
  }
  const matches = [];
  for (const [i, s] of score) {
    const d = S.docs[i];
    const qcov = s.hit / Math.max(1, qt.length);                 // share of the query's words found
    const dcov = Math.min(1, s.hit / Math.max(1, d.t.length));    // share of the match's words covered
    const exact = s.q / Math.max(1, s.hit);                       // 1 = no typo or prefix needed
    const kindW = d.kind === "work" ? 0.85 : 1;
    matches.push({ kind: d.kind, id: d.id, label: d.label, qcov, dcov, exact, score: +(kindW * (qcov * 2 + dcov + exact * 0.5)).toFixed(3) });
  }
  matches.sort((a, b) => b.score - a.score || a.label.length - b.label.length);
  const top = matches.slice(0, 30);
  const best = top[0] || null;
  const confident = !!best && best.qcov === 1 && (best.kind === "work" ? best.dcov >= 0.8 : best.dcov === 1) && best.exact >= 0.7;
  return { text, rest, chips, words: qt, matches: top, best, confident };
}

function phraseOf(m) {
  if (!m) return null;
  if (m.kind === "phrase") return m.id;
  if (m.kind === "region") return S.C.regions[m.id][1][0];
  if (m.kind === "cluster") return S.C.clusters[m.id][1][0];
  if (m.kind === "work") { const s = S.C.works[m.id][7]; return s ? decodeId(s, 0) : null; }
  return null;
}

function keepWork(w, chips) {
  if (!chips || !chips.length) return true;
  const lenses = chips.filter((c) => c.lens && c.kind !== "year").map((c) => c.lens);
  const venues = chips.filter((c) => c.venue).map((c) => c.venue);
  const shows = chips.filter((c) => c.kind === "show").map((c) => c.label);
  const years = chips.filter((c) => c.year).map((c) => c.year);
  if (lenses.length && !lenses.includes(w.lens)) return false;
  if (venues.length && w.lens === "research" && !venues.includes(w.source)) return false;
  if (shows.length && !shows.some((s) => String(w.source).startsWith(s))) return false;
  if (years.length && !years.some((y) => String(w.month).startsWith(y))) return false;
  return true;
}

function rings(phraseId, opts = {}) {
  const C = S.C;
  const pool = C.pool[phraseId], lev = C.lev[phraseId];
  const inner = [], middle = [], hidden = [];
  for (let i = 0; i < lev.length; i++) {
    const c = lev[i];
    if (c === "-") continue;
    const id = decodeId(pool, 2 * i);
    const e = { id, label: phraseLabel(id), rank: i + 1 };
    if (c >= "a" && c <= "j") inner.push({ ...e, w: (c.charCodeAt(0) - 97 + 0.5) / 10 });
    else if (c >= "A" && c <= "J") middle.push({ ...e, w: (c.charCodeAt(0) - 65 + 0.5) / 10 });
    else hidden.push({ ...e, w: (c.charCodeAt(0) - 48 + 0.5) / 10 });
  }
  const byW = (a, b) => b.w - a.w || a.rank - b.rank;
  inner.sort(byW); middle.sort(byW);
  const works = C.near[phraseId].map(work).filter((w) => keepWork(w, opts.chips));
  return {
    phrase: { id: phraseId, label: phraseLabel(phraseId), works: C.phrases[phraseId][2] },
    inner, middle, hidden, works, filteredBy: opts.chips?.length ? opts.chips.map((c) => c.label) : null, from: "precompute",
  };
}

async function post(path, body) {
  const r = await fetch(S.worker + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(j.reason || j.error || `worker ${r.status}`); e.status = r.status; e.body = j; throw e; }
  return j;
}

function poolOf(k) {
  const s = S.C.pool[k], out = [];
  for (let i = 0; i < s.length; i += 2) out.push(decodeId(s, i));
  return out;
}

function candidatesFor(res, extraPhrases = []) {
  // The browser has no embedding of a free sentence, so it stands in for the trial's recipe (the nearest 250 phrases to
  // the query's nearest works) with a vote: seeds are the phrases the words match and the nearest phrases of the works
  // whose titles match; every phrase in a seed's pool gets the seed's weight x (1 - rank / 250). The top 250 go to Jev.
  const seeds = new Map();
  const vote = (k, w) => seeds.set(k, (seeds.get(k) || 0) + w);
  res.matches.filter((m) => m.kind !== "work" && m.qcov >= 0.5).slice(0, 3).forEach((m) => { const k = phraseOf(m); if (k != null) vote(k, 1 + m.qcov); });
  res.matches.filter((m) => m.kind === "work").slice(0, 10).forEach((m) => {
    const s = S.C.works[m.id][7];
    for (let i = 0; i < s.length; i += 2) vote(decodeId(s, i), i === 0 ? 1 : 0.5);
  });
  for (const k of extraPhrases) vote(k, 1);
  const score = new Map();
  for (const [s, w] of seeds) {
    score.set(s, (score.get(s) || 0) + 2 * w);
    poolOf(s).forEach((k, i) => score.set(k, (score.get(k) || 0) + w * (1 - i / 250)));
  }
  const ids = [...score.entries()].sort((a, b) => b[1] - a[1]).slice(0, 250).map((e) => e[0]);
  const top = [...seeds.entries()].sort((a, b) => b[1] - a[1]).map((e) => e[0]);
  return { seeds: top, ids };
}

function regionPhrases(reading) {
  const name = reading?.region?.[0]?.[0];
  const hit = Object.values(S.C.regions).find((r) => r[0] === name);
  return hit ? hit[1].slice(0, 2) : [];
}

async function ask(text, opts = {}) {
  const res = resolve(text);
  const base = { query: text, chips: res.chips, resolved: res.best };
  trail.length = 0;
  if (res.confident || !S.worker || opts.offline) {
    const k = phraseOf(res.best);
    if (k == null) return { ...base, from: "none", note: "Nothing in the atlas's vocabulary matches these words." };
    const out = { ...base, ...rings(k, { chips: res.chips }), from: "precompute" };
    trail.push({ label: phraseLabel(k), phraseId: k, query: text, result: out });
    return out;
  }
  // a free sentence: ask the worker. The read call gives the region (for candidates when no word matched) and the reading.
  let reading = null, usage = { usd: 0, calls: 0 };
  try {
    const q = res.rest || text;
    const readP = post("/read", { q });
    let cand = candidatesFor(res);
    if (!cand.ids.length) {
      reading = await readP;
      cand = candidatesFor(res, regionPhrases(reading));
    }
    const rankP = post("/rank", { q, candidates: cand.ids.map(phraseLabel) });
    const [rd, rk] = await Promise.all([reading ? Promise.resolve(reading) : readP, rankP]);
    reading = rd;
    for (const j of [rd, rk]) if (!j.cached) { usage.usd += j.usage?.usd || 0; usage.calls += 1; }
    // fixed chips from the words win over Jev's source answers
    if (res.chips.length) reading = { ...reading, sources_overridden_by: res.chips.map((c) => c.label) };
    const inner = [], middle = [], hidden = [];
    rk.scores.forEach((p, i) => {
      if (!p) return;
      const id = cand.ids[i], e = { id, label: phraseLabel(id), rank: i + 1 };
      if (p[2] >= 500) inner.push({ ...e, w: p[2] / 1000 });
      else if (p[0] >= 500) hidden.push({ ...e, w: p[0] / 1000 });
      else middle.push({ ...e, w: (p[1] + p[2]) / 1000 });
    });
    const byW = (a, b) => b.w - a.w || a.rank - b.rank;
    inner.sort(byW); middle.sort(byW);
    const anchor = inner[0]?.id ?? cand.seeds[0];
    const seenW = new Set(), works = [];
    for (const k of [...inner.slice(0, 3).map((e) => e.id), ...cand.seeds.slice(0, 2)]) {
      for (const n of S.C.near[k]) if (!seenW.has(n)) { seenW.add(n); const w = work(n); if (keepWork(w, res.chips)) works.push(w); }
    }
    const out = {
      ...base, from: "live", phrase: { id: anchor, label: text }, reading, usage, inner, middle, hidden,
      works: works.slice(0, 24), candidates: cand.ids.length, seeds: cand.seeds.slice(0, 8).map(phraseLabel), cached: !!(rk.cached && rd.cached),
    };
    trail.push({ label: text, phraseId: null, query: text, result: out });
    return out;
  } catch (e) {
    const k = phraseOf(res.best);
    const note = e.status === 429 ? e.message : `Live reading unavailable (${e.message}).`;
    if (k == null) return { ...base, from: "none", note };
    const out = { ...base, ...rings(k, { chips: res.chips }), from: "precompute-fallback", note: `${note} Showing the nearest phrase, "${phraseLabel(k)}", from the precompute.` };
    trail.push({ label: phraseLabel(k), phraseId: k, query: text, result: out });
    return out;
  }
}

function hop(phraseId, opts = {}) {
  const out = rings(phraseId, opts);
  trail.push({ label: phraseLabel(phraseId), phraseId, query: null, result: out });
  return out;
}

function back(n) {
  if (!trail.length) return null;
  trail.length = Math.max(1, Math.min(trail.length, n + 1));
  return trail[trail.length - 1].result;
}

function find(label) {
  const l = String(label).toLowerCase();
  const k = S.C.phrases.findIndex(([key, disp]) => key === l || disp.toLowerCase() === l);
  return k < 0 ? null : k;
}

const compass = { load, resolve, rings, ask, hop, back, find, trail, phraseLabel, get worker() { return S.worker; }, get data() { return S.C; } };
export default compass;
export { load, resolve, rings, ask, hop, back, find, trail };
