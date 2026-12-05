"""The review page of the public build: every scan hit, the weight of a first visit, the files. Written by build_site.py
to public-review/index.html next to a copy of the built folder (site/). Every number here comes from scan.json."""
import html, json, pathlib

BUDGET = 1.6e6   # the brief: a first visit pulls at most 1.6 MB over the wire

# which advisor brief removes each kind of hit (advisor/INTENT-AND-PLAN.md section 3)
FIXED_BY = {
    "tailnet": "method-page: the Method and Data links in panel.js point at the tailnet; the Method page replaces them",
    "workers.dev": "compass-off-switch: the compass is off at launch, so jev.js and its Worker address leave the public script",
    "long-text": "method-page: the model's naming notes in meta belong on the Method page, not in the shipped data",
    "google-fonts": "this build: fonts ship as local files",
    "third-party-request": "visitor-mode or the module named",
    "bluesky": "a reviewed exception, see the reason",
    "not-allowlisted": "this build: the allowlist names every file",
}
PLUGINS = {"picks.v1.json": "picks-data", "p": "share-links-og", "method": "method-page", "og": "share-links-og", "data": "open-data-and-code"}

CSS = """
:root { --paper:#EEEAE0; --card:#F6F3EC; --ink:#1E1E2E; --ink2:#3B372F; --muted:#5C5F77; --line:#3B372F; --soft:#CFC8B8;
  --bad:#D20F39; --ok:#40A02B; --mark:#F9E2AF; --warn:#DF8E1D; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --paper:#1E1E2E; --card:#24273A; --ink:#EEEAE0; --ink2:#CDD6F4;
  --muted:#A6ADC8; --line:#9399B2; --soft:#45475A; --bad:#F38BA8; --ok:#A6E3A1; --mark:#5B4A1F; --warn:#FAB387; } }
:root[data-theme="dark"] { --paper:#1E1E2E; --card:#24273A; --ink:#EEEAE0; --ink2:#CDD6F4; --muted:#A6ADC8; --line:#9399B2;
  --soft:#45475A; --bad:#F38BA8; --ok:#A6E3A1; --mark:#5B4A1F; --warn:#FAB387; }
* { box-sizing: border-box; }
html, body { margin: 0; background: var(--paper); color: var(--ink); }
body { font: 400 15px/1.5 "Schibsted Grotesk", system-ui, sans-serif; padding: 32px 16px 64px; }
main { max-width: 1120px; margin: 0 auto; }
code, .mono { font-family: "Spline Sans Mono", ui-monospace, monospace; font-size: 12.5px; }
h1 { font-size: 30px; line-height: 1.15; margin: 0 0 6px; font-weight: 700; letter-spacing: -0.01em; }
h2 { font-size: 13px; text-transform: uppercase; letter-spacing: .08em; margin: 40px 0 12px; font-weight: 650; color: var(--ink2); }
.sub { color: var(--muted); margin: 0 0 20px; max-width: 760px; }
.verdict { border: 1.5px solid var(--line); background: var(--card); padding: 16px 18px; font-size: 18px; font-weight: 600; margin: 0 0 16px; }
.verdict b.bad { color: var(--bad); } .verdict b.ok { color: var(--ok); }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; }
.tile { border: 1.5px solid var(--line); background: var(--card); padding: 12px 14px; }
.tile .n { font-size: 28px; font-weight: 700; font-variant-numeric: tabular-nums; line-height: 1.1; }
.tile .l { font-size: 12.5px; color: var(--muted); }
.tile.bad .n { color: var(--bad); } .tile.ok .n { color: var(--ok); }
a { color: var(--ink); text-underline-offset: 2px; }
.open { display: inline-block; margin: 14px 0 0; border: 1.5px solid var(--line); padding: 8px 14px; font-weight: 600; text-decoration: none; background: var(--mark); }
table { width: 100%; border-collapse: collapse; border: 1.5px solid var(--line); background: var(--card); }
th, td { text-align: left; vertical-align: top; padding: 8px 10px; border-bottom: 1px solid var(--soft); }
th { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); font-weight: 600; }
td.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.rule { font-weight: 650; white-space: nowrap; }
.rule .why { display: block; font-weight: 400; color: var(--muted); font-size: 12.5px; white-space: normal; max-width: 220px; }
.ctx { word-break: break-word; }
mark { background: var(--mark); color: var(--ink); padding: 0 2px; }
.tag { display: inline-block; font-size: 11px; border: 1px solid var(--line); padding: 0 6px; margin-right: 6px; text-transform: uppercase; letter-spacing: .05em; }
.tag.bad { border-color: var(--bad); color: var(--bad); } .tag.waived { border-color: var(--warn); color: var(--warn); }
.fix { color: var(--muted); font-size: 13px; }
ul.plain { margin: 0; padding-left: 18px; } ul.plain li { margin: 2px 0; }
pre { background: var(--card); border: 1.5px solid var(--line); padding: 12px; overflow-x: auto; font-size: 12px; margin: 0; }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
@media (max-width: 760px) { .cols { grid-template-columns: 1fr; } table { display: block; overflow-x: auto; } h1 { font-size: 24px; } }
"""


def e(s):
    return html.escape(str(s))


def kb(n):
    return f"{n / 1e3:,.0f} kB" if n < 1e6 else f"{n / 1e6:.2f} MB"


def ctx_marked(h):
    c, m = h["context"], h["match"]
    i = c.lower().find(m.lower()) if h["rule"] not in ("long-text", "not-allowlisted") else -1
    if i < 0:
        return e(c)
    return e(c[:i]) + "<mark>" + e(c[i:i + len(m)]) + "</mark>" + e(c[i + len(m):])


def render(r, review_dir):
    s, f = r["summary"], r["facts"]
    net = None
    p = pathlib.Path(review_dir) / "netcheck.json"
    if p.exists():
        net = json.loads(p.read_text())
    fonts = {row["file"].split("/")[-1].split(".")[0]: row["file"] for row in r["first_visit"] if row["file"].endswith(".woff2")}
    font_face = "".join(f"@font-face{{font-family:\"{fam}\";font-weight:300 900;src:url(site/{path}) format(\"woff2\")}}"
                        for fam, stem in (("Schibsted Grotesk", "schibsted-grotesk-latin-wght-normal"),
                                          ("Spline Sans Mono", "spline-sans-mono-latin-wght-normal")) if (path := fonts.get(stem)))
    wire = r["first_visit_gzip"]
    verdict = (f'<b class="ok">The scan passes.</b> {s["waived"]} waived hit(s) listed below for a look.' if r["passed"] else
               f'<b class="bad">The build fails, as it should today.</b> The scan found {s["failing"]} hit(s) to fix in atlas-v4\'s '
               f'current output and {s["waived"]} waived. Nothing was written to public-site/.')
    tiles = [
        (s["failing"], "hits to fix", "bad" if s["failing"] else "ok"),
        (s["waived"], "waived, reason given", ""),
        (kb(wire), f"first visit, gzip, budget {kb(BUDGET)}", "ok" if wire <= BUDGET else "bad"),
        (len(r["files"]), "files, all on the allowlist" if not s["by_rule"].get("not-allowlisted") else "files", ""),
    ]
    if net:
        other = net.get("other_hosts", [])
        tiles.append((len(other), "requests to other hosts, measured", "ok" if not other else "bad"))
    rows = []
    for h in sorted(r["hits"], key=lambda h: (bool(h["waived"]), h["rule"], h["file"], h["line"])):
        where = f'{e(h["file"])}' + (f':{h["line"]}' if h["line"] else "") + (f'<br><b>{e(h["where"])}</b>' if h["where"] else "")
        tag = f'<span class="tag waived">waived</span>' if h["waived"] else '<span class="tag bad">hit</span>'
        fix = e(h["waived"]) if h["waived"] else e(FIXED_BY.get(h["rule"], "to decide"))
        rows.append(f'<tr><td class="rule">{tag}{e(h["rule"])}<span class="why">{e(h["why"])}</span></td>'
                    f'<td class="mono">{where}</td><td class="ctx mono">{ctx_marked(h)}</td><td class="fix">{fix}</td></tr>')
    weight = "".join(f'<tr><td class="mono">{e(w["file"])}</td><td class="num">{kb(w["raw"])}</td><td class="num">{kb(w["gzip"])}</td></tr>'
                     for w in r["first_visit"])
    weight += (f'<tr><td><b>Total</b></td><td class="num"><b>{kb(sum(w["raw"] for w in r["first_visit"]))}</b></td>'
               f'<td class="num"><b>{kb(wire)}</b></td></tr>')
    files = "".join(f'<tr><td class="mono">{e(n)}</td><td class="num">{kb(b)}</td></tr>' for n, b in r["files"])
    plugs = "".join(f'<li><code>{e(n)}</code>: {"plugged in" if n in f["plugged"] else "not built yet"}, brief <b>{e(PLUGINS[n])}</b></li>'
                    for n in PLUGINS)
    headers = (pathlib.Path(r["folder"]) / "_headers").read_text()
    netpart = ""
    if net:
        netpart = (f'<h2>Measured in a browser</h2><p class="sub">{e(net.get("how", ""))}</p><table><tr><th>Host</th><th>Requests</th></tr>'
                   + "".join(f'<tr><td class="mono">{e(hn)}</td><td class="num">{c}</td></tr>' for hn, c in net.get("hosts", {}).items())
                   + "</table>" + ("".join(f'<p class="sub mono">{e(x)}</p>' for x in net.get("notes", []))))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>Public build review</title>
<style>{font_face}{CSS}</style></head>
<body><main>
<h1>Public build review</h1>
<p class="sub">What would ship if the AI Discourse Atlas went public from atlas-v4's output as it is now, and what the scan
finds in it. Built {e(r["made"])} from <code>{e(r["v4"])}</code> by <code>scripts/launch/build_site.py</code>. Nothing is deployed.
robots.txt and every response say noindex.</p>
<div class="verdict">{verdict}</div>
<div class="tiles">{"".join(f'<div class="tile {c}"><div class="n">{e(n)}</div><div class="l">{e(l)}</div></div>' for n, l, c in tiles)}</div>
<a class="open" href="site/index.html">Open the built site</a>
<h2>Every hit ({s["hits"]})</h2>
<table><tr><th>Rule</th><th>Where</th><th>Text around it</th><th>Who fixes it</th></tr>{"".join(rows) or '<tr><td colspan="4">No hits.</td></tr>'}</table>
{netpart}
<div class="cols"><div>
<h2>A first visit</h2>
<p class="sub">The files a cold load fetches before the map can draw, gzip level 9 (Cloudflare serves Brotli, a little smaller).
Fonts are already compressed. The compass is not part of the public build.</p>
<table><tr><th>File</th><th>Raw</th><th>Gzip</th></tr>{weight}</table>
<h2>Still to plug in</h2><ul class="plain">{plugs}</ul>
<h2>Asset rewrites</h2><p class="sub">Literal strings in the script pointed at hashed files; each must occur exactly once or the build stops:
{", ".join(f"<code>{e(x)}</code>" for x in f["rewrites"])}.</p>
</div><div>
<h2>Every file ({len(r["files"])})</h2>
<table><tr><th>Path</th><th>Size</th></tr>{files}</table>
<h2>_headers</h2><pre>{e(headers)}</pre>
</div></div>
</main></body></html>
"""
