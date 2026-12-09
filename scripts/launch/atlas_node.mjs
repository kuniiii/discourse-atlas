// Loads the page's own pure modules (atlas-v4/src/model.js and picks.js) into node, so a build step runs the same code
// the page runs. No copy: the files are read and evaluated as they are.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');

export function loadModules(root = ROOT) {
  const src = ['model', 'picks', 'slug'].map((m) => fs.readFileSync(path.join(root, 'atlas-v4', 'src', m + '.js'), 'utf8')).join('\n');
  const mods = new Function(src + '\nreturn { CA, PICKS, SLUG };')();
  // data that carries no page words of its own is the AI discourse area's (atlas-v4/area.json, as the page has it)
  const AREA = JSON.parse(fs.readFileSync(path.join(root, 'atlas-v4', 'area.json'), 'utf8')), model = mods.CA.model;
  mods.CA.model = (D) => { D.meta.page ||= AREA; return model(D); };
  return mods;
}

export function loadAtlas(file = path.join(ROOT, 'atlas-v4', 'atlas.v1.json'), root = ROOT) {
  const D = JSON.parse(fs.readFileSync(file, 'utf8'));
  if (D.version !== 'atlas.v1') throw new Error(file + ' has version ' + D.version);
  const { CA, PICKS } = loadModules(root);
  const M = CA.model(D);
  const urlOf = (i) => D.url_prefixes[D.items.p[i]] + D.items.u[i];
  return { D, M, CA, PICKS, urlOf };
}

// the text space (corpus/work/emb-gemma-rich-full.npy) in atlas items order, each row unit length, centred by lens over
// the fit set as scripts/corpus/fix_stranded.py does. Returns centre(works) -> Map work -> share of the set closer to
// the set's mean direction (0 the most central).
export function loadSpace(D, corpus = path.join(ROOT, 'corpus')) {
  const m = JSON.parse(fs.readFileSync(path.join(corpus, 'map.json'), 'utf8'));
  const emb = m.meta.embedding, W = path.join(corpus, 'work');
  let sid = JSON.parse(fs.readFileSync(path.join(W, emb.slice(0, -4) + '.ids.json'), 'utf8'));
  sid = Array.isArray(sid) ? sid : sid.ids;
  const buf = fs.readFileSync(path.join(W, emb));
  const hlen = buf.readUInt16LE(8), header = buf.slice(10, 10 + hlen).toString('latin1');
  if (!/'descr': '<f4'/.test(header) || /'fortran_order': True/.test(header)) throw new Error('unexpected npy ' + header);
  const [R, Dm] = header.match(/'shape': \((\d+), (\d+)\)/).slice(1).map(Number);
  const raw = new Float32Array(buf.buffer.slice(buf.byteOffset + 10 + hlen, buf.byteOffset + 10 + hlen + R * Dm * 4));
  const ids = D.items.id, N = ids.length, row = new Map(sid.map((i, n) => [i, n]));
  const fit = new Map(m.items.map((o) => [o.id, !!o.fit]));
  const S = new Float32Array(N * Dm);
  const unit = (o) => { let s = 0; for (let d = 0; d < Dm; d++) s += S[o + d] ** 2; s = Math.sqrt(s) || 1; for (let d = 0; d < Dm; d++) S[o + d] /= s; };
  for (let i = 0; i < N; i++) { const r = row.get(ids[i]); S.set(raw.subarray(r * Dm, r * Dm + Dm), i * Dm); unit(i * Dm); }
  for (const L of [...new Set(D.items.l)]) {
    const mean = new Float64Array(Dm); let c = 0;
    for (let i = 0; i < N; i++) if (D.items.l[i] === L && fit.get(ids[i])) { c++; for (let d = 0; d < Dm; d++) mean[d] += S[i * Dm + d]; }
    for (let d = 0; d < Dm; d++) mean[d] /= c || 1;
    for (let i = 0; i < N; i++) if (D.items.l[i] === L) { for (let d = 0; d < Dm; d++) S[i * Dm + d] -= mean[d]; unit(i * Dm); }
  }
  function centre(works) {
    const mean = new Float64Array(Dm);
    for (const v of works) for (let d = 0; d < Dm; d++) mean[d] += S[v * Dm + d];
    const sim = works.map((v) => { let s = 0; for (let d = 0; d < Dm; d++) s += S[v * Dm + d] * mean[d]; return [s, v]; });
    sim.sort((a, b) => b[0] - a[0] || a[1] - b[1]);
    return new Map(sim.map(([, v], k) => [v, k / works.length]));
  }
  // the K nearest works by text (cosine in the same space; a preprint is never a neighbour, as in fix_stranded.py)
  const tw = new Uint8Array(N); for (const [t] of D.twins) tw[t] = 1;
  const nnMemo = new Map();
  function neighbours(v, K = 15) {
    if (nnMemo.has(v)) return nnMemo.get(v);
    const best = [];   // [sim, w], kept sorted, K long
    const o = v * Dm;
    for (let w = 0; w < N; w++) {
      if (w === v || tw[w]) continue;
      let s = 0; const q = w * Dm;
      for (let d = 0; d < Dm; d++) s += S[o + d] * S[q + d];
      if (best.length < K || s > best[best.length - 1][0]) {
        let k = best.length < K ? best.length : K - 1;
        if (best.length < K) best.push(null);
        while (k > 0 && best[k - 1][0] < s) { best[k] = best[k - 1]; k--; }
        best[k] = [s, w];
      }
    }
    const out = best.map((b) => b[1]);
    nnMemo.set(v, out);
    return out;
  }
  // a work's unit vector in this space (a view, not a copy)
  const vec = (v) => S.subarray(v * Dm, v * Dm + Dm);
  return { centre, neighbours, vec, dim: Dm, made: emb + ', centred by lens over the fit set; closeness: cosine to the set mean; neighbours: the 15 nearest by cosine' };
}

// the works of a place: a region (r:ID) or a cluster (c:ID), as item indices
export function placeItems(M, kind, id) {
  const out = [];
  for (let i = 0; i < M.N; i++) if (kind === 'r' ? M.REGOF[M.C[i]] === id : M.C[i] === id) out.push(i);
  return out;
}
