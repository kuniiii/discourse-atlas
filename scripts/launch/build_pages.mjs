// A page per place, /p/<slug>/, the list of them at /p/, and the home card's tags (share links and og tags).
//
//   node scripts/launch/build_pages.mjs --site https://ADDRESS [--out public-pages]
//
// Each page is static HTML: its own title, description, canonical address, og and twitter tags with the place's image
// (scripts/launch/og.py, run first: it writes <out>/og/ and og/index.json), the place's picks as plain links, and a link
// that opens the place on the map. p/go.js follows that link at once in a browser with WebGL2, so a visitor lands on the
// map; a crawler, a browser without WebGL2, or a visitor who asks for the text (?text in the address, as every link on
// /p/ does) stays and reads the page. Slugs come from atlas-v4/src/slug.js, the same code the page's "Copy link" runs.
// Writes <out>/p/<slug>/index.html (78 pages: 14 regions, 64 places), p/index.html (every place, as text, by region),
// p/p.css, p/go.js, p/index.json (the manifest: the address, each page, and the data and picks these pages were built
// from, so build_site.py can refuse a mixed set), home-head.html (the root page's og tags, which build_site.py puts in
// the shell) and _redirects (a place's code, /p/c3a/, to its page).
// --site: the public address. Without it the pages use https://discourse-atlas.invalid (a reserved name that resolves
// nowhere) and say so on stderr; build_site.py --launch refuses such a set.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { ROOT, loadAtlas } from './atlas_node.mjs';

const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const SITE = opt('--site', 'https://discourse-atlas.invalid').replace(/\/+$/, '');
const OUT = path.resolve(opt('--out', path.join(ROOT, 'public-pages')));
if (!args.includes('--site')) console.error('build_pages: no --site, the pages point at ' + SITE + ' (a placeholder: pass --site https://ADDRESS for a real build)');

const A = loadAtlas();
const { D } = A;
const { SLUG } = (await import('./atlas_node.mjs')).loadModules();
const sha16 = (file) => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex').slice(0, 16);
const PICKS_FILE = path.join(ROOT, 'atlas-v4', 'picks.v1.json');
const PK = JSON.parse(fs.readFileSync(PICKS_FILE, 'utf8'));
const OG = JSON.parse(fs.readFileSync(path.join(OUT, 'og', 'index.json'), 'utf8'));
// the pages print counts and picks from the picks file and point at the cards: all three must be of this data
const DATA_HASH = sha16(path.join(ROOT, 'atlas-v4', 'atlas.v1.json'));
const stale = (what, has, cmd) => { console.error(`build_pages: ${what} was made for data ${has}, atlas-v4/atlas.v1.json is ${DATA_HASH}: run ${cmd} first`); process.exit(1); };
if ((PK.atlas || {}).sha256 !== DATA_HASH) stale('atlas-v4/picks.v1.json', (PK.atlas || {}).sha256, 'node scripts/launch/build_picks.mjs');
if (OG.data !== DATA_HASH) stale(path.join(OUT, 'og', 'index.json'), OG.data, '.venv/bin/python scripts/launch/og.py');
const slugs = SLUG.places(D);
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const MSHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const mname = (m) => MSHORT[+m.slice(5) - 1] + ' ' + m.slice(0, 4);
const span = mname(D.meta.months[0]) + ' to ' + mname(D.meta.months[D.meta.months.length - 1]);
const clip = (s, n) => (s.length <= n ? s : s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…');
const num = (x) => x.toLocaleString('en-US');
// the foot of every page here: who made it, and the ways on (up: the path to the site's root)
const foot = (up, index) => `<p class="foot">Made by <a href="https://peterkun.com" rel="author">Peter Kun</a> and his agent buddies · <a href="${up}">Map</a> · <a href="${up}method/">Method</a>${index ? ` · <a href="${up}p/">Every place, as text</a>` : ''}</p>`;

function tags({ title, desc, url, image, alt }) {
  return [
    `<title>${esc(title)}</title>`,
    `<meta name="description" content="${esc(desc)}">`,
    `<link rel="canonical" href="${esc(url)}">`,
    `<meta property="og:type" content="website">`,
    `<meta property="og:site_name" content="Discourse Atlas">`,
    `<meta property="og:title" content="${esc(title)}">`,
    `<meta property="og:description" content="${esc(desc)}">`,
    `<meta property="og:url" content="${esc(url)}">`,
    `<meta property="og:image" content="${esc(image)}">`,
    `<meta property="og:image:width" content="1200">`,
    `<meta property="og:image:height" content="630">`,
    `<meta property="og:image:alt" content="${esc(alt)}">`,
    `<meta name="twitter:card" content="summary_large_image">`,
    `<meta name="twitter:title" content="${esc(title)}">`,
    `<meta name="twitter:description" content="${esc(desc)}">`,
    `<meta name="twitter:image" content="${esc(image)}">`,
  ].join('\n');
}

fs.rmSync(path.join(OUT, 'p'), { recursive: true, force: true });
fs.mkdirSync(path.join(OUT, 'p'), { recursive: true });
const manifest = [], redirects = [];
const places = [...D.regions.map((g) => ['r', g]), ...D.clusters.map((g) => ['c', g])];
for (const [kind, g] of places) {
  const key = kind + ':' + g.id, P = PK.places[key], slug = slugs.byKey.get(key);
  const pct = Math.round(100 * P.share), url = SITE + '/p/' + slug + '/', image = SITE + '/og/' + OG[key];
  const region = kind === 'c' ? D.regions[g.region] : null;
  const title = g.name + ' · Discourse Atlas';
  const picks = P.picks.slice(0, 3).map((q) => clip(q.title, 60));
  const desc = `${P.works.toLocaleString('en-US')} works on a map of what AI builders and HCI research say (${span}), ${pct}% of them research papers.` +
    (picks.length ? ' Picks: ' + picks.join('; ') + '.' : '');
  const open = '../../#pl=' + kind + g.code;
  const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
${tags({ title, desc, url, image, alt: 'A map of ' + D.meta.works.toLocaleString('en-US') + ' works as grey dots, with the ' + P.works.toLocaleString('en-US') + ' works of ' + g.name + ' in colour' })}
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="../../favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../p.css">
<script src="../go.js" defer></script>
</head>
<body>
<main>
<p class="eyebrow"><a href="../../">Discourse Atlas</a>${region ? ` · <a href="../${slugs.byKey.get('r:' + region.id)}/?text">${esc(region.name)}</a>` : ''}</p>
<h1>${esc(g.name)}</h1>
<p class="tag">Named by a model</p>
<p class="count">${P.works.toLocaleString('en-US')} works · ${pct}% research papers</p>
${g.line ? `<p class="line">${esc(g.line)} <span class="sub">Summarised by a model.</span></p>` : ''}
<h2>Picks here</h2>
${P.picks.length ? `<ol class="picks">\n${P.picks.map((q) => `<li><a href="${esc(q.url)}">${esc(q.title)}</a><span>${esc(q.reason)}</span></li>`).join('\n')}\n</ol>` : '<p>No work here fills a pick’s job and passes the on-topic test.</p>'}
<p class="open"><a id="open" href="${esc(open)}">Open ${esc(g.name)} on the map</a></p>
<p class="sub">Picks by code. Each pick has one job that its line names: the most viewed, cited or upvoted work of its kind here, the closest to what this ${kind === 'r' ? 'region' : 'place'} is about, or a new one. Each passes an on-topic test. <a href="../../method/">How the map is made</a>.</p>
${foot('../../', true)}
</main>
</body>
</html>
`;
  fs.mkdirSync(path.join(OUT, 'p', slug), { recursive: true });
  fs.writeFileSync(path.join(OUT, 'p', slug, 'index.html'), html);
  manifest.push({ key, slug, code: kind + g.code, name: g.name, title, desc, image: OG[key], picks: P.picks.length, works: P.works, region: region ? 'r:' + region.id : null });
  redirects.push(`/p/${kind}${g.code}/ /p/${slug}/ 301`, `/p/${kind}${g.code} /p/${slug}/ 301`);
}
// a place renamed (names-map.json keeps its old name as "was") keeps its old address: the old slug goes to the new one
const NMAP = JSON.parse(fs.readFileSync(path.join(ROOT, 'areas', 'ai-discourse', 'labels', 'names-map.json'), 'utf8'));
const wasName = (kind, g) => (NMAP[kind === 'r' ? 'regions' : 'clusters'][g.id] || {}).was;
const oldSlugs = SLUG.places({ ...D, regions: D.regions.map((g) => ({ ...g, name: wasName('r', g) || g.name })),
  clusters: D.clusters.map((g) => ({ ...g, name: wasName('c', g) || g.name })) });
let renamed = 0;
for (const [kind, g] of places) {
  const key = kind + ':' + g.id, was = oldSlugs.byKey.get(key), now = slugs.byKey.get(key);
  if (was && was !== now && ![...slugs.byKey.values()].includes(was)) { redirects.push(`/p/${was}/ /p/${now}/ 301`, `/p/${was} /p/${now}/ 301`); renamed++; }
}
if (renamed) console.log(renamed + ' renamed places keep their old address by a redirect');
fs.writeFileSync(path.join(OUT, 'p', 'index.json'), JSON.stringify({ site: SITE, data: DATA_HASH, picks: sha16(PICKS_FILE), places: manifest }, null, 1));
// /p/: every place, as text. Regions largest first, each with its places largest first; every link asks for the text.
{
  const big = (a, b) => b.works - a.works || a.name.localeCompare(b.name);
  const row = (m) => `<a href="${m.slug}/?text">${esc(m.name)}</a> <span>${num(m.works)} works</span>`;
  const regions = manifest.filter((m) => !m.region).sort(big);
  const title = 'Every place, as text · Discourse Atlas';
  const desc = `The ${regions.length} regions and ${manifest.length - regions.length} places on a map of ${num(D.meta.works)} works about AI, each as a plain page with its count, its picks and their sources.`;
  fs.writeFileSync(path.join(OUT, 'p', 'index.html'), `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
${tags({ title, desc, url: SITE + '/p/', image: SITE + '/og/' + OG.home, alt: 'A map of ' + num(D.meta.works) + ' works as dots, Research in purple, Builders in orange' })}
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="p.css">
</head>
<body>
<main>
<p class="eyebrow"><a href="../">Discourse Atlas</a></p>
<h1>Every place, as text</h1>
<p class="count">${regions.length} regions · ${manifest.length - regions.length} places · ${num(D.meta.works)} works</p>
<p class="line">Each link opens a plain page: the count, the picks and their sources. A model grouped the works and named the regions and places. Largest first. <a href="../method/">How the map is made</a>.</p>
${regions.map((r) => `<section class="region">
<h2>${row(r)}</h2>
<ul class="places">
${manifest.filter((m) => m.region === r.key).sort(big).map((m) => `<li>${row(m)}</li>`).join('\n')}
</ul>
</section>`).join('\n')}
${foot('../', false)}
</main>
</body>
</html>
`);
}
fs.writeFileSync(path.join(OUT, '_redirects'), '# a place by its code (as the map\'s address names it) goes to its page; written by build_pages.mjs\n' + redirects.join('\n') + '\n');
fs.writeFileSync(path.join(OUT, 'p', 'go.js'), `/* a browser that can draw the map goes straight to the place on it; a crawler, a browser without WebGL2, or a visitor
   who asked for the text (?text in the address) stays on this page and reads it */
(function () {
  var a = document.getElementById('open'), ok = false;
  if (!a) return;
  try { ok = !!(window.WebGL2RenderingContext && document.createElement('canvas').getContext('webgl2')); } catch (e) { ok = false; }
  if (!ok) document.documentElement.className += ' nogl';
  else if (!/(^|[?&])text(=|&|$)/.test(location.search)) location.replace(a.href);
})();
`);
fs.writeFileSync(path.join(OUT, 'p', 'p.css'), `@font-face{font-family:"Schibsted Grotesk";font-style:normal;font-weight:400 900;font-display:swap;src:url(../assets/fonts/schibsted.woff2) format("woff2")}
@font-face{font-family:"Spline Sans Mono";font-style:normal;font-weight:300 700;font-display:swap;src:url(../assets/fonts/spline-mono.woff2) format("woff2")}
:root { color-scheme: light; --ground: #EEEAE0; --ink: #1E1E2E; --muted: #5C5F77; --rule: #DCD5C3; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--ground); color: var(--ink); font: 16px/1.5 "Schibsted Grotesk", system-ui, sans-serif; }
main { max-width: 680px; margin: 0 auto; padding: 40px 20px 64px; }
a { color: var(--ink); text-underline-offset: 3px; }
.eyebrow { font: 500 12px/1.4 "Spline Sans Mono", ui-monospace, monospace; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); margin: 0 0 10px; }
.eyebrow a { color: inherit; }
h1 { font-size: 40px; line-height: 1.1; font-weight: 640; margin: 0 0 10px; }
h2 { font-size: 17px; margin: 28px 0 8px; }
.tag { display: inline-block; border: 1.5px solid var(--ink); padding: 0 8px; font: 13px/1.6 "Spline Sans Mono", ui-monospace, monospace; margin: 0; }
.count { font-size: 19px; margin: 12px 0; }
.line, .sub { color: var(--muted); font-size: 14px; }
.picks { margin: 0; padding: 0 0 0 22px; display: grid; gap: 10px; }
.picks a { font-weight: 560; }
.picks span { display: block; font-size: 14px; color: var(--muted); }
.open a { display: inline-block; margin-top: 18px; border: 1.5px solid var(--ink); padding: 8px 14px; background: #fff; box-shadow: 2px 2px 0 var(--ink); text-decoration: none; font-weight: 600; }
.region h2 { margin: 30px 0 6px; padding-top: 12px; border-top: 1px solid var(--rule); }
.region h2 span, .places span { color: var(--muted); font-size: 14px; font-weight: 400; white-space: nowrap; }
.places { list-style: none; margin: 0; padding: 0; display: grid; gap: 4px; }
.foot { margin: 44px 0 0; padding-top: 12px; border-top: 1px solid var(--rule); color: var(--muted); font-size: 14px; }
`);
const home = tags({ title: 'Discourse Atlas', desc: `A map of ${D.meta.works.toLocaleString('en-US')} papers, talks, Hacker News stories, YC companies and podcast episodes about AI, ${span}, placed by what they say. Each dot is one work, one click from its source.`, url: SITE + '/', image: SITE + '/og/' + OG.home, alt: 'A map of ' + D.meta.works.toLocaleString('en-US') + ' works as dots, Research in purple, Builders in orange' })
  .split('\n').filter((l) => !/^<title>|name="description"/.test(l)).join('\n');   // the shell has its own title and description
fs.writeFileSync(path.join(OUT, 'home-head.html'), home + '\n');
console.log(`${manifest.length} place pages and their index in ${path.join(OUT, 'p')}, home tags, ${redirects.length} redirects; site ${SITE}; data ${DATA_HASH}`);
