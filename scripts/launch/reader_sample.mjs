// The reader test's sample: 10 places drawn at random (a fixed seed) from atlas-v4/picks.v1.json, printed for reading.
//   node scripts/launch/reader_sample.mjs [--seed 20261205] [--n 10] [--json]
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './atlas_node.mjs';

export function sample(keys, n, seed) {
  let s = seed >>> 0;
  const rnd = () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const a = keys.slice();
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a.slice(0, n);
}

if (import.meta.url === 'file://' + process.argv[1]) {
  const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
  const P = JSON.parse(fs.readFileSync(path.join(ROOT, 'atlas-v4', 'picks.v1.json'), 'utf8'));
  const keys = sample(Object.keys(P.places), +opt('--n', 10), +opt('--seed', 20261205));
  if (args.includes('--json')) { console.log(JSON.stringify(keys)); process.exit(0); }
  for (const k of keys) {
    const p = P.places[k];
    console.log(`\n== ${k} ${p.name} (${p.kind}, ${p.works} works, ${Math.round(100 * p.share)}% research)`);
    for (const x of p.picks) console.log(`  [${x.source}] ${x.title}\n     ${x.reason}`);
  }
}
