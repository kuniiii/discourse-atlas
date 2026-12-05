// The review page for the picks-data branch: scripts/launch/picks-preview/index.html, from atlas-v4/picks.v1.json,
// the atlas and scripts/launch/reader-test.json. Every number on it is computed here.   node scripts/launch/picks_preview.mjs
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, loadAtlas, placeItems } from './atlas_node.mjs';

const A = loadAtlas(), { D, M, CA, urlOf } = A;
const PJ = JSON.parse(fs.readFileSync(path.join(ROOT, 'atlas-v4', 'picks.v1.json'), 'utf8'));
const RT = JSON.parse(fs.readFileSync(path.join(ROOT, 'scripts', 'launch', 'reader-test.json'), 'utf8'));
const OUT = path.join(ROOT, 'scripts', 'launch', 'picks-preview');

const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const int = (v) => Math.round(v).toLocaleString('en-US');
const pc = (x) => Math.round(100 * x) + '%';
const SNAME = ['talk', 'venue paper', 'arXiv preprint', 'Hacker News story', 'YC company', 'podcast episode'];
const P = A.PICKS.prepare(M);

// what the v4 panel lists first today for a place: its works by rank within their own group (CA.byRank), no topic test
function today(key, k) {
  const [kind, id] = [key[0], +key.slice(2)];
  const works = CA.worksOf(M, placeItems(M, kind, id)).filter((v) => !M.TW[v]).sort(CA.byRank(M));
  return works.slice(0, k).map((v) => ({ title: D.items.t[v], url: urlOf(v), source: SNAME[P.SRCI[v]], side: P.SRCI[v] === 1 || P.SRCI[v] === 2 ? 'research' : 'builders',
    why: M.RK[v] ? '#' + int(M.RK[v]) + ' of ' + int(M.RGN[v]) + ' in ' + D.series[M.SE[v]].name : 'no rank, newest first' }));
}

const pickLi = (x) => `<li class="pk"><span class="dot ${x.side}" title="${x.side === 'research' ? 'Research' : 'Builders'}"></span><div>
  <a class="t" href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a>
  <div class="m"><span class="src">${esc(x.source)}</span> ${esc(x.reason)}</div></div></li>`;
const todayLi = (x) => `<li class="pk"><span class="dot ${x.side}"></span><div>
  <a class="t" href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a>
  <div class="m"><span class="src">${esc(x.source)}</span> ${esc(x.why)}</div></div></li>`;

// the one door
const DOOR = 'c:11', door = PJ.places[DOOR], doorToday = today(DOOR, 5);
const doorCl = D.clusters[11];

// numbers
const places = Object.entries(PJ.places);
const per = places.map(([, p]) => p.picks.length);
const hist = [0, 1, 2, 3, 4, 5].map((k) => per.filter((x) => x === k).length);
const oneSide = places.filter(([, p]) => p.picks.length && new Set(p.picks.map((x) => x.side)).size < 2);
const nPicks = per.reduce((a, b) => a + b, 0);
const srcCount = {}; for (const [, p] of places) for (const x of p.picks) srcCount[x.source] = (srcCount[x.source] || 0) + 1;
const looseN = places.reduce((a, [, p]) => a + p.picks.filter((x) => !(x.signal > 0)).length, 0);   // picks whose job needs no count (closest, new here)
const cl = places.filter(([, p]) => p.kind === 'cluster').map(([, p]) => p.share);
const sig = PJ.counts.signalled;
const worksBy = { talks: 0, research: 0, news: 0, yc: 0, podcasts: 0 };
for (let v = 0; v < M.N; v++) if (!M.TW[v]) worksBy[['talks', 'research', 'news', 'yc', 'podcasts'][M.L[v]]]++;
const lastRound = RT.rounds.filter((r) => r.clean != null);

const findingHtml = PJ.findings.map((f) => `<div class="card find"><p class="eyebrow">${esc(f.title.toUpperCase())}</p><p class="small">${esc(f.line)}</p><ol>${f.places.map((p) => `
  <li><b>${esc(p.name)}</b> <span class="mono muted">${int(p.works)} works, ${pc(p.share)} research</span>${p.top ? `<br><a href="${esc(p.top.url)}" target="_blank" rel="noopener">${esc(p.top.title)}</a><span class="m"> ${esc(p.top.source)}</span>` : ''}</li>`).join('')}</ol></div>`).join('');

const verdictCell = (v) => `<td class="v ${v[0]}"><b>${v[0]}</b> ${esc(v[1])}</td>`;
const rtRows = RT.verdicts.map((r) => { const p = PJ.places[r.place]; return `<tr><td><span class="mono muted">${esc(r.place)}</span> ${esc(p.name)}<div class="m">${p.picks.map((x) => esc(x.title.length > 60 ? x.title.slice(0, 58) + '…' : x.title)).join(' · ')}</div></td>${verdictCell(r.hn)}${verdictCell(r.academic)}${verdictCell(r.startup)}</tr>`; }).join('');

const allHtml = D.regions.map((r) => {
  const rp = PJ.places['r:' + r.id];
  const cls = D.clusters.filter((c) => c.region === r.id).sort((a, b) => a.code.localeCompare(b.code));
  return `<section class="region"><h3>${esc(r.name)} <span class="mono muted">region ${esc(r.code)}, ${int(rp.works)} works, ${pc(rp.share)} research</span></h3>
  <ul class="picks">${rp.picks.map(pickLi).join('')}</ul>
  ${cls.length > 1 ? `<div class="clusters">${cls.map((c) => { const p = PJ.places['c:' + c.id]; return `<div class="cl"><h4>${esc(c.name)} <span class="mono muted">${esc(c.code)}, ${int(p.works)}, ${pc(p.share)} research</span></h4>${p.picks.length ? `<ul class="picks">${p.picks.map(pickLi).join('')}</ul>` : '<p class="small muted">No picks: no work at its core passes the rule.</p>'}</div>`; }).join('')}</div>` : ''}</section>`;
}).join('');

const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atlas picks preview</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&family=Spline+Sans+Mono:wght@400;500&display=swap">
<style>
:root { color-scheme: light; --bg: #EEEAE0; --card: #FFFFFF; --ink: #1E1E2E; --muted: #6C6F85; --muted-2: #4C4F69; --rule: #DCD5C3; --surface: #F6F3EA;
  --side-r: #8839EF; --side-b: #E2580A; --ok: #40A02B; --off: #D20F39; --weak: #DF8E1D;
  --body: "Schibsted Grotesk", system-ui, sans-serif; --mono: "Spline Sans Mono", ui-monospace, monospace; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--body); font-size: 15px; line-height: 1.45; }
a { color: var(--ink); text-decoration-color: color-mix(in oklab, var(--ink) 35%, transparent); }
a:hover { text-decoration-color: var(--ink); }
.wrap { max-width: 1240px; margin: 0 auto; padding: 28px 16px 64px; }
h1 { font-size: 30px; line-height: 1.15; margin: 0 0 6px; font-weight: 700; letter-spacing: -0.01em; }
h2 { font-size: 19px; margin: 40px 0 12px; }
h3 { font-size: 16px; margin: 0 0 8px; }
h4 { font-size: 14px; margin: 0 0 6px; }
p { margin: 0 0 10px; }
.lede { font-size: 17px; max-width: 760px; }
.eyebrow { font-family: var(--mono); font-weight: 500; font-size: 11px; letter-spacing: .06em; color: var(--muted-2); margin: 0 0 6px; }
.mono { font-family: var(--mono); font-size: 12px; }
.muted { color: var(--muted); }
.small { font-size: 13px; color: var(--muted-2); }
.card { background: var(--card); border: 1.5px solid var(--ink); box-shadow: 3px 3px 0 var(--ink); padding: 16px 18px; }
.row { display: grid; gap: 18px; }
.two { grid-template-columns: 1fr 1fr; }
.three { grid-template-columns: repeat(3, 1fr); }
@media (max-width: 860px) { .two, .three { grid-template-columns: 1fr; } }
ul.picks { list-style: none; margin: 0; padding: 0; }
.pk { display: grid; grid-template-columns: 12px minmax(0, 1fr); gap: 2px 10px; padding: 7px 0; border-top: 1px solid var(--rule); }
.pk:first-child { border-top: 0; }
.dot { width: 9px; height: 9px; border-radius: 50%; margin-top: 6px; display: inline-block; }
.dot.research { background: var(--side-r); } .dot.builders { background: var(--side-b); }
.t { font-weight: 500; font-size: 14px; overflow-wrap: anywhere; }
.t::after { content: " \\2197"; color: var(--muted); font-size: .85em; }
.m { font-size: 12.5px; color: var(--muted-2); }
.src { font-family: var(--mono); font-size: 11px; color: var(--ink); border: 1px solid var(--rule); padding: 0 4px; margin-right: 4px; white-space: nowrap; }
.before .t { font-weight: 400; }
.tag { display: inline-block; font-family: var(--mono); font-size: 11px; border: 1px dashed var(--ink); padding: 0 6px; background: var(--card); color: var(--muted-2); }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 14px; }
@media (max-width: 860px) { .stats { grid-template-columns: 1fr 1fr; } }
.stat b { display: block; font-size: 26px; font-weight: 700; line-height: 1.1; }
.stat span { font-size: 12.5px; color: var(--muted-2); }
.find ol { margin: 6px 0 0; padding-left: 18px; } .find li { margin: 6px 0; font-size: 14px; }
table { width: 100%; border-collapse: collapse; background: var(--card); border: 1.5px solid var(--ink); font-size: 13px; }
th, td { text-align: left; vertical-align: top; padding: 7px 9px; border-top: 1px solid var(--rule); }
th { font-family: var(--mono); font-weight: 500; font-size: 11px; color: var(--muted-2); border-top: 0; }
td.v b { font-family: var(--mono); font-size: 11px; font-weight: 600; margin-right: 4px; }
td.v.ok b { color: var(--ok); } td.v.off b { color: var(--off); } td.v.weak b { color: var(--weak); }
.tablewrap { overflow-x: auto; }
.region { background: var(--card); border: 1.5px solid var(--ink); box-shadow: 3px 3px 0 var(--ink); padding: 16px 18px; margin-bottom: 18px; }
.clusters { display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 14px 22px; margin-top: 14px; padding-top: 12px; border-top: 1.5px solid var(--ink); }
.cl .pk { padding: 5px 0; } .cl .t { font-size: 13px; }
.rule li { margin: 4px 0; }
.filter { font: inherit; font-size: 14px; padding: 6px 10px; border: 1.5px solid var(--ink); width: min(420px, 100%); background: var(--card); }
.hide { display: none; }
</style></head>
<body><div class="wrap">
<p class="eyebrow">BRANCH ADVISOR/PICKS-DATA · NOT MERGED · WAITS FOR PETER'S GO</p>
<h1>Picks: a curated way into every place</h1>
<p class="lede">Click a place on the map and get three to five links worth opening, each with its reason in plain words. One function, <span class="mono">atlas-v4/src/picks.js</span>, runs in the page and in the build. The page does not use it yet: that is the next branch.</p>
<div class="stats">
  <div class="stat"><b>${int(nPicks)}</b><span>picks across ${places.length} places (${D.clusters.length} clusters, ${D.regions.length} regions)</span></div>
  <div class="stat"><b>${hist[5]} of ${places.length}</b><span>places get 5 picks; ${hist[3] + hist[4]} get 3 or 4; ${hist[0] + hist[1] + hist[2]} get fewer</span></div>
  <div class="stat"><b>${lastRound.map((r) => r.clean + ' of 10').join(', ')}</b><span>places with no off-topic pick in the reader test (two samples, the second held out)</span></div>
  <div class="stat"><b>${oneSide.length}</b><span>places where every pick is from one side (research or builders)</span></div>
</div>

<h2>The one door: ${esc(doorCl.name)}</h2>
<p class="small">${int(door.works)} works, ${pc(door.share)} research papers. Left: what the v4 panel lists first today, by rank in each work's own group, with no topic test. Right: the picks.</p>
<div class="row two">
  <div class="card before"><p class="eyebrow">TODAY, THE FIRST 5 THE PANEL LISTS</p><ul class="picks">${doorToday.map(todayLi).join('')}</ul></div>
  <div class="card"><p class="eyebrow">PICKS</p><ul class="picks">${door.picks.map(pickLi).join('')}</ul></div>
</div>

<h2>Three findings, three places each</h2>
<p class="small">By the share of research papers among a place's works (a paper and its preprint once), as the page counts it. Only clusters with at least ${int(D.meta.few)} works (${PJ.counts.big} of ${D.clusters.length}). Under each place, its first pick. Place names are a model's (<span class="tag">named by a model</span>).</p>
<div class="row three">${findingHtml}</div>

<h2>The rule</h2>
<div class="card"><ol class="rule">${PJ.rule.map((r) => `<li>${esc(r)}</li>`).join('')}</ol>
<p class="small">Works with a public count: talks ${int(sig.talks)} of ${int(worksBy.talks)}, research papers ${int(sig.research)} of ${int(worksBy.research)} (venue papers; preprints have none), Hacker News ${int(sig.news)} of ${int(worksBy.news)}, podcasts ${int(sig.podcasts)} of ${int(worksBy.podcasts)}, YC companies ${int(sig.yc)} of ${int(worksBy.yc)}. ${looseN} of the ${int(nPicks)} picks fill a slot with no count. Picks by source: ${Object.entries(srcCount).sort((a, b) => b[1] - a[1]).map(([k, v]) => int(v) + ' ' + k + (v === 1 ? '' : 's')).join(', ')}.</p></div>

<h2>Reader test</h2>
<p class="small">${esc(RT.what)}</p>
<p class="small">${RT.rounds.map((r, k) => `Round ${k + 1} (${esc(r.rule)}, seed ${r.seed}): ${r.clean != null ? r.clean + ' of 10 clean' : (10 - r.off.length) + ' of 10 clean'}${r.off.length ? ', off-topic in ' + r.off.join(', ') : ''}.`).join(' ')}</p>
<div class="tablewrap"><table><thead><tr><th>PLACE AND ITS PICKS</th><th>HN VISITOR</th><th>ACADEMIC</th><th>STARTUP PERSON</th></tr></thead><tbody>${rtRows}</tbody></table></div>

<h2>Every place</h2>
<p><input class="filter" id="q" type="search" placeholder="Filter places and picks" aria-label="Filter places and picks"></p>
<div id="all">${allHtml}</div>
<p class="small" style="margin-top:24px">Made by <span class="mono">scripts/launch/picks_preview.mjs</span> from <span class="mono">atlas-v4/picks.v1.json</span> (atlas ${esc(PJ.atlas.sha256)}). Purple dots: research. Orange dots: industry and builders.</p>
</div>
<script>
const q = document.getElementById('q');
q.addEventListener('input', () => {
  const s = q.value.trim().toLowerCase();
  for (const sec of document.querySelectorAll('.region')) {
    let any = false;
    for (const cl of sec.querySelectorAll('.cl')) { const hit = !s || cl.textContent.toLowerCase().includes(s); cl.classList.toggle('hide', !hit); any = any || hit; }
    const head = sec.querySelector(':scope > h3').textContent.toLowerCase() + ' ' + sec.querySelector(':scope > ul').textContent.toLowerCase();
    sec.classList.toggle('hide', !!s && !any && !head.includes(s));
  }
});
</script>
</body></html>`;
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(path.join(OUT, 'index.html'), html);
console.log(path.join(OUT, 'index.html'), (html.length / 1e3).toFixed(0) + ' kB;', 'one side:', oneSide.map(([k]) => k).join(' '), '; hist', hist.join(','));
