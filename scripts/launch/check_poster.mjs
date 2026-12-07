// Is the map's poster (atlas-v4/poster.webp) and the home card's map (atlas-v4/og-map.webp) still the map the page draws?
// Both are pictures of the first frame, taken by scripts/launch/poster.mjs in a browser. When the data or the code that
// draws the first frame changes, they show an old map until someone takes them again. poster.mjs writes a hash of each
// input below into poster.json; this check hashes them again and fails, naming the files, when one differs.
//   node scripts/launch/check_poster.mjs        (make check and make launch-check run it)
// A change that does not show (a comment) also fails it: taking the pictures again takes a minute and settles it.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
// what the first frame is made of: the data, the defaults and colours, the fit, the ground (fog, tint, contours), the
// words and region names and how they are placed, the draw itself, and the two fonts the canvas sets text in
export const INPUTS = [
  'atlas-v4/atlas.v1.json',
  'atlas-v4/src/data.js', 'atlas-v4/src/state.js', 'atlas-v4/src/view.js', 'atlas-v4/src/geom.js', 'atlas-v4/src/sprites.js',
  'atlas-v4/src/regstyle.js', 'atlas-v4/src/labels.js', 'atlas-v4/src/render.js',
  'atlas-v4/fonts/schibsted-grotesk-latin-wght-normal.woff2', 'atlas-v4/fonts/source-serif-4-latin-opsz-italic.woff2',
];
export const PICTURES = ['atlas-v4/poster.webp', 'atlas-v4/og-map.webp'];
const sha = (f) => crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, f))).digest('hex').slice(0, 16);
export const hashes = (files) => Object.fromEntries(files.map((f) => [f, sha(f)]));

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const fail = (m) => { console.error('check_poster: ' + m); process.exit(1); };
  const pj = path.join(ROOT, 'atlas-v4', 'poster.json');
  const P = JSON.parse(fs.readFileSync(pj, 'utf8'));
  const take = 'take them again: node scripts/launch/poster.mjs --url BASE (BASE serves atlas-v4/ after build.py), then build.py';
  if (!P.inputs || !P.pictures) fail('poster.json records no inputs: the pictures were taken before this check; ' + take);
  const want = new Set(INPUTS), had = new Set(Object.keys(P.inputs));
  if (INPUTS.some((f) => !had.has(f)) || [...had].some((f) => !want.has(f))) fail('the list of inputs changed since the pictures were taken; ' + take);
  for (const f of PICTURES) if (!fs.existsSync(path.join(ROOT, f))) fail(f + ' is missing; ' + take);
  const now = hashes(INPUTS), changed = INPUTS.filter((f) => now[f] !== P.inputs[f]);
  if (changed.length) fail('the first frame may have changed since the pictures were taken (' + changed.join(', ') + (changed.length > 1 ? ' differ' : ' differs') + '); ' + take);
  const pics = hashes(PICTURES), swapped = PICTURES.filter((f) => pics[f] !== P.pictures[f]);
  if (swapped.length) fail(swapped.join(', ') + (swapped.length > 1 ? ' are not the pictures' : ' is not the picture') + ' poster.mjs recorded; ' + take);
  console.log('check_poster: poster.webp and og-map.webp match the ' + INPUTS.length + ' inputs of the first frame');
}
