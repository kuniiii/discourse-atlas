// A page per place, /p/<slug>/, and the home card (INTENT-AND-PLAN 3.5: share links and og tags).
//
//   node scripts/launch/build_pages.mjs --site https://ADDRESS [--out public-pages]
//
// Each page is static HTML: its own title, description, canonical address, og and twitter tags with the place's image
// (scripts/launch/og.py, run first: it writes <out>/og/ and og/index.json), the place's picks as plain links, and a link
// that opens the place on the map. p/go.js follows that link at once in a browser with WebGL2, so a visitor lands on the
// map; a crawler, or a browser without WebGL2, stays and reads the links. Slugs come from atlas-v4/src/slug.js, the
// same code the page's "Copy link" runs.
// Writes <out>/p/<slug>/index.html (78 places), p/p.css, p/go.js, p/index.json (the manifest), home-head.html (the
// root page's og tags, which build_site.py puts in the shell) and _redirects (a place's code, /p/c3a/, to its page).
// --site: the public address. It is Peter's decision (INTENT-AND-PLAN 4.2.2), so without it the pages use
// https://ai-discourse-atlas.invalid (a reserved name that resolves nowhere) and say so on stderr.
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, loadAtlas } from './atlas_node.mjs';

const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const SITE = opt('--site', 'https://ai-discourse-atlas.invalid').replace(/\/+$/, '');
const OUT = path.resolve(opt('--out', path.join(ROOT, 'public-pages')));
if (!args.includes('--site')) console.error('build_pages: no --site, the pages point at ' + SITE + ' (the address is Peter\'s call)');

const A = loadAtlas();
const { D } = A;
const { SLUG } = (await import('./atlas_node.mjs')).loadModules();
const PK = JSON.parse(fs.readFileSync(path.join(ROOT, 'atlas-v4', 'picks.v1.json'), 'utf8'));
const OG = JSON.parse(fs.readFileSync(path.join(OUT, 'og', 'index.json'), 'utf8'));
const slugs = SLUG.places(D);
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const MSHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const mname = (m) => MSHORT[+m.slice(5) - 1] + ' ' + m.slice(0, 4);
const span = mname(D.meta.months[0]) + ' to ' + mname(D.meta.months[D.meta.months.length - 1]);
const clip = (s, n) => (s.length <= n ? s : s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…');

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
<p class="eyebrow"><a href="../../">Discourse Atlas</a>${region ? ' · ' + esc(region.name) : ''}</p>
<h1>${esc(g.name)}</h1>
<p class="tag">Named by a model</p>
<p class="count">${P.works.toLocaleString('en-US')} works · ${pct}% research papers</p>
${g.line ? `<p class="line">${esc(g.line)} <span class="sub">Summarised by a model.</span></p>` : ''}
<h2>Picks here</h2>
${P.picks.length ? `<ol class="picks">\n${P.picks.map((q) => `<li><a href="${esc(q.url)}">${esc(q.title)}</a><span>${esc(q.reason)}</span></li>`).join('\n')}\n</ol>` : '<p>No work here has a count to rank by, and none sits at its core.</p>'}
<p class="open"><a id="open" href="${esc(open)}">Open ${esc(g.name)} on the map</a></p>
<p class="sub">Picks by code: the highest signal in its own group (views at a talk event, citations in a venue and year, points on Hacker News) among the works at the core of this place. <a href="../../method/">How the map is made</a>.</p>
<p class="sub maker">Made by <a href="https://peterkun.com" rel="author">Peter Kun</a> and his agent buddies.</p>
</main>
</body>
</html>
`;
  fs.mkdirSync(path.join(OUT, 'p', slug), { recursive: true });
  fs.writeFileSync(path.join(OUT, 'p', slug, 'index.html'), html);
  manifest.push({ key, slug, code: kind + g.code, name: g.name, title, desc, image: OG[key], picks: P.picks.length });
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
fs.writeFileSync(path.join(OUT, 'p', 'index.json'), JSON.stringify({ site: SITE, places: manifest }, null, 1));
fs.writeFileSync(path.join(OUT, '_redirects'), '# a place by its code (as the map\'s address names it) goes to its page; written by build_pages.mjs\n' + redirects.join('\n') + '\n');
fs.writeFileSync(path.join(OUT, 'p', 'go.js'), `/* a browser that can draw the map goes straight to the place on it; a crawler, or a browser without WebGL2, stays
   on this page and reads its links */
(function () {
  var a = document.getElementById('open'), ok = false;
  if (!a) return;
  try { ok = !!(window.WebGL2RenderingContext && document.createElement('canvas').getContext('webgl2')); } catch (e) { ok = false; }
  if (ok) location.replace(a.href);
  else document.documentElement.className += ' nogl';
})();
`);
fs.writeFileSync(path.join(OUT, 'p', 'p.css'), `@font-face{font-family:"Schibsted Grotesk";font-style:normal;font-weight:400 900;font-display:swap;src:url(../assets/fonts/schibsted.woff2) format("woff2")}
:root { color-scheme: light; --ground: #EEEAE0; --ink: #1E1E2E; --muted: #5C5F77; --rule: #DCD5C3; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--ground); color: var(--ink); font: 16px/1.5 "Schibsted Grotesk", system-ui, sans-serif; }
main { max-width: 680px; margin: 0 auto; padding: 40px 20px 64px; }
a { color: var(--ink); text-underline-offset: 3px; }
.eyebrow { font: 500 12px/1.4 ui-monospace, monospace; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); margin: 0 0 10px; }
.eyebrow a { color: inherit; }
h1 { font-size: 40px; line-height: 1.1; font-weight: 640; margin: 0 0 10px; }
h2 { font-size: 17px; margin: 28px 0 8px; }
.tag { display: inline-block; border: 1.5px solid var(--ink); padding: 0 8px; font: 13px/1.6 ui-monospace, monospace; margin: 0; }
.count { font-size: 19px; margin: 12px 0; }
.line, .sub { color: var(--muted); font-size: 14px; }
.maker { margin: 28px 0 0; }
.maker a { color: inherit; }
.picks { margin: 0; padding: 0 0 0 22px; display: grid; gap: 10px; }
.picks a { font-weight: 560; }
.picks span { display: block; font-size: 14px; color: var(--muted); }
.open a { display: inline-block; margin-top: 18px; border: 1.5px solid var(--ink); padding: 8px 14px; background: #fff; box-shadow: 2px 2px 0 var(--ink); text-decoration: none; font-weight: 600; }
`);
const home = tags({ title: 'Discourse Atlas', desc: `A map of ${D.meta.works.toLocaleString('en-US')} papers, talks, Hacker News stories, YC companies and podcast episodes about AI, ${span}, placed by what they say. Each dot is one work, one click from its source.`, url: SITE + '/', image: SITE + '/og/' + OG.home, alt: 'A map of ' + D.meta.works.toLocaleString('en-US') + ' works as dots, research in purple, builders in orange' })
  .split('\n').filter((l) => !/^<title>|name="description"/.test(l)).join('\n');   // the shell has its own title and description
fs.writeFileSync(path.join(OUT, 'home-head.html'), home + '\n');
console.log(`${manifest.length} place pages in ${path.join(OUT, 'p')}, home tags, ${redirects.length} redirects; site ${SITE}`);
