// How the window counts a venue paper with an arXiv preprint (one dot). A window counts the dot when either of the two
// dates falls in it (CA.dotInW); the time bars count it once, at the earlier date (M.MP). So the counts of the single
// months add up to more than All time, by the pairs whose two dates fall in different months. This prints both, so
// the page's wording can be checked against the code.   node atlas-v4/checks/windows.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const v4 = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CA = new Function(fs.readFileSync(path.join(v4, 'src', 'model.js'), 'utf8') + '\nreturn CA;')();
const D = JSON.parse(fs.readFileSync(path.join(v4, 'atlas.v1.json'), 'utf8'));
D.meta.page ||= JSON.parse(fs.readFileSync(path.join(v4, 'area.json'), 'utf8'));
const M = CA.model(D), last = M.NM - 1;
let all = 0, sum = 0, bars = 0, split = 0;
for (let v = 0; v < M.N; v++) {
  if (M.TW[v]) continue;
  all += CA.dotInW(M, v, [0, last]) ? 1 : 0;
  for (let m = 0; m <= last; m++) sum += CA.dotInW(M, v, [m, m]) ? 1 : 0;
  bars++;
  if (M.TWON[v] >= 0 && M.MO[v] !== M.MO[M.TWON[v]]) split++;
}
console.log(JSON.stringify({ allTime: all, sumOfMonths: sum, overBy: sum - all, pairsInTwoMonths: split, barsTotal: bars }));
if (sum - all !== split) { console.log('the months add up to All time plus something other than the split pairs'); process.exit(1); }
