// How well each place's name fits what it holds, by code (5 Dec 2026, advisor/names-fit).
//
//   node scripts/launch/name_fit.mjs [--corpus DIR] [--names FILE] [--json OUT]
//
// For every place (64 clusters, 14 regions) three shares, each "carries a phrase from the name":
//   central  the central third of its works by text (cosine to the mean of their text embeddings, as picks.js uses)
//   picks    its current picks (atlas-v4/picks.v1.json)
//   top      its top 14 phrases by log-odds (the phrases the names were written from)
// A phrase is "from the name" when it shares a word stem (the first 5 letters of a word, a plural s dropped) with the name,
// leaving out stems that fit any place (GENERIC below). A work carries the phrases of its text (a paper also its
// preprint's). fit = the mean of the three shares. --names reads names from a names-map.json instead of the data.
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, loadAtlas, loadSpace, placeItems } from './atlas_node.mjs';

const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const corpus = opt('--corpus', path.join(ROOT, 'corpus'));
export const GENERIC = new Set(['ai', 'llm', 'llms', 'model', 'langu', 'large', 'artif', 'intel', 'gener', 'and', 'the', 'of',
  'for', 'with', 'in', 'on', 'to', 'a', 'an', 'its', 'their', 'from', 'by', 'mixed', 'other', 'new', 'use', 'using']);
const { D, M, CA } = loadAtlas();
// model.js stemsOf (first 5 letters) after a plural s is dropped, so "jobs" meets "job" and "games" meets "game"
const stems = (s) => new Set(String(s).toLowerCase().replace(/[,:;()'’.]/g, ' ').split(/[\s\-/]+/).filter(Boolean)
  .map((w) => (w.length > 3 && /[^s]s$/.test(w) ? w.slice(0, -1) : w).slice(0, 5)).filter((x) => !GENERIC.has(x)));
const space = loadSpace(D, corpus);
const P = JSON.parse(fs.readFileSync(path.join(ROOT, 'atlas-v4', 'picks.v1.json'), 'utf8'));
const altNames = opt('--names') ? JSON.parse(fs.readFileSync(opt('--names'), 'utf8')) : null;
const idx = new Map(D.items.id.map((id, i) => [id, i]));
const phrasesOf = (v) => M.WPH.get(v) || Array.from(M.flat.subarray(M.off[v], M.off[v + 1]));
const V = D.vocab.length, vstem = D.vocab.map((t) => stems(t[0]));
const rows = [];
for (const [kind, list] of [['c', D.clusters], ['r', D.regions]]) for (const g of list) {
  const name = altNames ? altNames[kind === 'c' ? 'clusters' : 'regions'][g.id].name : g.name;
  const ns = stems(name);
  const fits = new Uint8Array(V); for (let t = 0; t < V; t++) for (const x of vstem[t]) if (ns.has(x)) { fits[t] = 1; break; }
  const carries = (v) => phrasesOf(v).some((t) => fits[t]);
  const works = CA.worksOf(M, placeItems(M, kind, g.id)).filter((v) => !M.TW[v]);
  const cen = space.centre(works), central = works.filter((v) => cen.get(v) < 1 / 3);
  const picks = (P.places[kind + ':' + g.id] || { picks: [] }).picks.map((p) => idx.get(p.id));
  const top = g.phrases.slice(0, 14).map((p) => p[0]);
  const share = (a, f) => (a.length ? a.filter(f).length / a.length : 0);
  const r = { place: kind + ':' + g.id, kind, id: g.id, name, works: works.length,
    central: share(central, carries), nCentral: central.length, picks: share(picks, carries), nPicks: picks.length,
    top: share(top, (t) => fits[t]), topPhrases: top.map((t) => D.vocab[t][1] || D.vocab[t][0]),
    centralTitles: central.sort((a, b) => cen.get(a) - cen.get(b)).map((v) => [D.items.id[v], D.items.l[v], D.items.t[v]]) };
  r.fit = (r.central + r.picks + r.top) / 3;
  rows.push(r);
}
rows.sort((a, b) => a.fit - b.fit || a.place.localeCompare(b.place));
if (opt('--json')) fs.writeFileSync(opt('--json'), JSON.stringify(rows));
const pc = (x) => String(Math.round(100 * x)).padStart(3) + '%';
console.log('place  fit  central picks top14  name');
for (const r of rows) console.log(r.place.padEnd(6), pc(r.fit), pc(r.central), pc(r.picks), pc(r.top), ' ', r.name);
