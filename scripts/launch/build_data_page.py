#!/usr/bin/env python3
"""Two pages from the release draft, every number read from the files the release tools wrote:

  python3 scripts/launch/build_data_page.py [--out release/site]

  release/site/data/index.html   the public /data/ page as a visitor would see it (draft: licence pending)
  release/site/index.html        the review page for the maker: the decisions, the download, the repo dry run

Reads release/atlas-data-v1/ (manifest.json, works.csv) and release/repo-dryrun-report.json, and release_fields.py.
Copies the zip next to the data page so its download link works in the preview. Fonts come from Google Fonts in this
preview only; the public build (public-build brief) serves them locally.
"""
import argparse, csv, html, json, pathlib, shutil, subprocess, sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from release_fields import RELEASE, FILES, RIGHTS, LEFT_OUT, LICENCE_OPTIONS, LICENCE  # noqa: E402

E = html.escape
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800'
         '&family=Spline+Sans+Mono:wght@400;500&display=swap">')
RIGHT_LABEL = {"project": "this project", "project-model": "a model's text", "jev-model": "a model's decision",
               "arxiv-cc0": "arXiv, CC0", "facts": "facts", "title": "titles", "hn": "HN points", "s2": "Semantic Scholar"}
CSS = """
:root{--ground:#F3EFE4;--paper:#FFFFFF;--ink:#1E1E2E;--ink-2:#33354A;--muted:#6C6F85;--rule:#1E1E2E;--hair:#DCD5C3;
--surface:#F6F3EA;--sel:#F9E2AF;--ok:#40A02B;--bad:#D20F39;--warn:#DF8E1D;
--r-project:#1E1E2E;--r-project-model:#8839EF;--r-jev-model:#E2580A;--r-arxiv-cc0:#40A02B;--r-facts:#9CA0B0;
--r-title:#1E66F5;--r-hn:#DF8E1D;--r-s2:#D20F39;
--font:"Schibsted Grotesk",system-ui,sans-serif;--mono:"Spline Sans Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--ground:#1E1E2E;--paper:#24273A;--ink:#E6E9EF;
--ink-2:#CAD3F5;--muted:#A5ADCB;--rule:#E6E9EF;--hair:#45475A;--surface:#2A2D3E;--sel:#5B4A1F;--r-project:#E6E9EF;--r-facts:#7C7F93}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--ground);color:var(--ink);font:15px/1.5 var(--font)}
main{max-width:1180px;margin:0 auto;padding:28px 16px 64px}
h1{font-size:30px;line-height:1.15;margin:0 0 6px;font-weight:750;letter-spacing:-.01em}
h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;margin:0 0 10px;font-weight:700}
h3{font-size:16px;margin:0 0 6px;font-weight:700}
p{margin:0 0 10px}a{color:inherit;text-decoration-thickness:1px;text-underline-offset:2px}
.lede{color:var(--ink-2);max-width:760px;font-size:16px}
.mono,td.n,.n{font-family:var(--mono);font-size:13px;font-variant-numeric:tabular-nums}
.box{background:var(--paper);border:1.5px solid var(--rule);border-radius:6px;padding:16px 18px;min-width:0;overflow-wrap:anywhere}
.grid{display:grid;gap:16px;grid-template-columns:repeat(12,1fr);margin-top:18px}
.c4{grid-column:span 4}.c5{grid-column:span 5}.c6{grid-column:span 6}.c7{grid-column:span 7}.c8{grid-column:span 8}.c12{grid-column:span 12}
@media (max-width:900px){.c4,.c5,.c6,.c7,.c8{grid-column:span 12}}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:5px 8px 5px 0;border-bottom:1px solid var(--hair);vertical-align:top}
th{font-size:12px;color:var(--muted);font-weight:600}td.n,th.n{text-align:right}
.tag{display:inline-block;font:600 11px/1 var(--font);padding:3px 6px;border:1.5px solid var(--rule);border-radius:4px;white-space:nowrap}
.tag.rec{background:var(--sel)}.tag.ok{color:var(--ok);border-color:var(--ok)}.tag.bad{color:var(--bad);border-color:var(--bad)}
.dot{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:0}
.cols{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:13px}
.cols span{white-space:nowrap}
.opt{border-top:1px solid var(--hair);padding:8px 0}.opt:first-of-type{border-top:0}
.opt b{font-weight:700}.small{font-size:13px;color:var(--muted)}
.dl{display:inline-flex;gap:10px;align-items:center;border:1.5px solid var(--rule);border-radius:6px;padding:10px 14px;
background:var(--ink);color:var(--ground);text-decoration:none;font-weight:700}
.dl .mono{color:var(--ground);opacity:.8}
details{border-top:1px solid var(--hair);padding:8px 0}details summary{cursor:pointer;font-weight:600}
ul{margin:4px 0 10px;padding-left:18px}li{margin:2px 0}
.stat{font:700 26px/1.1 var(--mono)}.statl{font-size:12px;color:var(--muted)}
.stats{display:flex;gap:22px;flex-wrap:wrap;margin:12px 0 4px}
.banner{background:var(--sel);border:1.5px solid var(--rule);border-radius:6px;padding:8px 12px;font-weight:600;margin:12px 0 0}
.scroll{overflow-x:auto}
"""


def page(title, body, desc):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><meta name="description" content="{E(desc)}">{FONTS}<style>{CSS}</style></head>'
            f'<body><main>{body}</main></body></html>\n')


def n(x):
    return f"{x:,}"


def mb(b):
    return f"{b / 1e6:.1f} MB"


def dot(r):
    return f'<span class="dot" style="background:var(--r-{r})"></span>'


def legend():
    return '<div class="cols">' + "".join(f'<span>{dot(k)}{E(RIGHT_LABEL[k])}</span>' for k in RIGHTS) + "</div>"


def stats_of(rel):
    m = json.loads((rel / "manifest.json").read_text())
    with open(rel / "works.csv", newline="") as f:
        w = list(csv.DictReader(f))
    st = Counter(r["stream"] for r in w)
    notai = Counter(r["stream"] for r in w if r["ai"] == "false")
    months = sorted({r["month"] for r in w})
    return m, w, st, notai, months


def data_page(m, w, st, notai, months, zip_name):
    S = [("talks", "talks"), ("venue", "venue papers"), ("arxiv", "arXiv preprints"), ("news", "Hacker News stories"),
         ("yc", "YC companies"), ("podcasts", "podcast episodes")]
    files = m["files"]
    rows = "".join(f'<tr><td class="mono">{E(name)}</td><td class="n">{n(files[name]["rows"])}</td>'
                   f'<td class="n">{mb(files[name]["bytes"])}</td><td>One row is {E(what)}.</td></tr>'
                   for name, (what, _) in FILES.items())
    fields = ""
    for name, (what, cols) in FILES.items():
        trs = "".join(f'<tr><td class="mono">{E(c)}</td><td>{dot(r)}{E(RIGHT_LABEL[r])}</td><td>{E(d)}</td></tr>' for c, t, r, d in cols)
        fields += (f'<details><summary><span class="mono">{E(name)}</span> <span class="small">{len(cols)} columns</span></summary>'
                   f'<div class="scroll"><table><tr><th>Column</th><th>Rights</th><th>What it is</th></tr>{trs}</table></div></details>')
    left = "".join(f'<li><span class="mono">{E(k)}</span>: {E(v)}</li>' for k, v in LEFT_OUT.items())
    rights = "".join(f'<li>{dot(k)}<b>{E(RIGHT_LABEL[k])}</b>: {E(v)}</li>' for k, v in RIGHTS.items())
    shows = [s["source"] for s in m["sources"] if s["stream"] == "podcasts"]
    undated = m["signals_undated"]
    body = f"""
<p class="small"><a href="../">Review page</a> / data</p>
<h1>Data and code</h1>
<p class="lede">Everything on the map, as files you can check: {n(len(w))} works from {months[0]} to {months[-1]}, where each one sits,
which group it falls in, the phrases found in it and its 8 nearest neighbours. The names of groups were written by a model,
and the columns that hold them say so.</p>
<div class="banner">Draft. Nothing here is published yet.</div>
<div class="stats">{''.join(f'<div><div class="stat">{n(st.get(k, 0))}</div><div class="statl">{E(l)}</div></div>' for k, l in S)}</div>
<div class="grid">
<section class="box c8"><h2>Download</h2>
<p><a class="dl" href="{E(zip_name)}">{E(RELEASE)}.zip <span class="mono">{mb(m["zip"]["bytes"])}</span></a></p>
<p class="small">CSV files in UTF-8 with a <span class="mono">datapackage.json</span> that names the type and the rights of every column.
SHA-256 <span class="mono">{m["zip"]["sha256"][:16]}...</span></p>
<div class="scroll"><table><tr><th>File</th><th class="n">Rows</th><th class="n">Size</th><th></th></tr>{rows}</table></div></section>
<section class="box c4"><h2>Licence</h2><p><b><a href="{E(LICENCE['data']['url'])}">{E(LICENCE['data']['name'])}</a>.</b> {E(LICENCE['data']['plain'])}
Third-party fields keep their own rights.</p>
<h2 style="margin-top:14px">Code</h2><p><b><a href="{E(LICENCE['code']['url'])}">{E(LICENCE['code']['name'])}</a>.</b> {E(LICENCE['code']['plain'])}
The app and the pipeline go in a public repo built from an allowlist, with a fresh history.
Link to come.</p>
<h2 style="margin-top:14px">Good to know</h2>
<ul><li><span class="mono">id</span> holds within this release only; join on <span class="mono">key</span>.</li>
<li>{n(sum(notai.values()))} works are not about AI ({n(notai.get("venue", 0))} venue papers and {n(notai.get("talks", 0))} talks):
venues and events were taken whole.</li>
<li>Citation counts without a read date: {n(undated.get("cites", 0))} of {n(m["signals"]["cites"])} (the UIST fetch did not record one).</li>
<li>The text that placed the works is not here. Positions can be checked, not rebuilt from the download.</li></ul></section>
<section class="box c12"><h2>Every column and whose rights it carries</h2>{legend()}{fields}</section>
<section class="box c6"><h2>Rights, one line each</h2><ul style="list-style:none;padding:0">{rights}</ul></section>
<section class="box c6"><h2>Left out, and why</h2><ul>{left}</ul></section>
<section class="box c12"><h2>Credits</h2>
<ul><li><b>arXiv</b> ({n(st.get("arxiv", 0))}): Thank you to arXiv for use of its open access interoperability. Metadata CC0. Not endorsed by arXiv.</li>
<li><b>Crossref</b> ({n(st.get("venue", 0))}): bibliographic metadata from Crossref.</li>
<li><b>Semantic Scholar</b>: citation counts from Semantic Scholar.</li>
<li><b>Hacker News</b> ({n(st.get("news", 0))}): stories and points via its public API and Algolia's HN Search. Not affiliated with Y Combinator.</li>
<li><b>Y Combinator</b> ({n(st.get("yc", 0))}): the company directory, via the yc-oss mirror. Not affiliated with Y Combinator.</li>
<li><b>Talks</b> ({n(st.get("talks", 0))}): AI Engineer, Figma (Config) and Hatch, on YouTube. Descriptions belong to the channels.</li>
<li><b>Podcasts</b> ({n(st.get("podcasts", 0))}): {E(", ".join(shows))}. Notes belong to the shows.</li>
<li><b>Models</b>: embeddings by EmbeddingGemma (Gemma Terms of Use). About-AI flag: Jev 1.14.0 by TypeSafe. Names and phrase types: Claude by Anthropic.</li></ul></section>
</div>"""
    return page("Data and code", body, f"The {RELEASE} download: files, columns, rights and credits (draft).")


def review_page(m, w, st, months, rep):
    files = m["files"]
    checks = "".join(f'<tr><td>{E(k)}</td><td class="n">{n(v["release"])}</td><td class="n">{n(v["page"])}</td>'
                     f'<td><span class="tag {"ok" if v["release"] == v["page"] else "bad"}">{"same" if v["release"] == v["page"] else "differs"}</span></td></tr>'
                     for k, v in m["checks"].items())

    def opts(kind):
        out = ""
        for o in LICENCE_OPTIONS[kind]:
            out += (f'<div class="opt"><b><a href="{E(o["url"])}">{E(o["name"])}</a></b> {"<span class=\"tag rec\">recommended</span>" if o["recommended"] else ""}'
                    f'<div>{E(o["gives"])}</div><div class="small">For: {E(o["for"])}</div><div class="small">Against: {E(o["against"])}</div></div>')
        return out

    by_rule = rep["scan"]["by_rule"]
    scan_rows = "".join(f'<tr><td>{E(r)}</td><td class="n">{n(sum(v.values()))}</td><td class="mono small">{E(", ".join(sorted(v)[:4]))}{" ..." if len(v) > 4 else ""}</td></tr>'
                        for r, v in sorted(by_rule.items(), key=lambda kv: -sum(kv[1].values())))
    runs = "".join(f'<tr><td>{E(k)}</td><td><span class="tag {"ok" if v["ok"] else "bad"}">{"runs" if v["ok"] else "fails"}</span></td>'
                   f'<td class="small">{E(str(v["detail"]).replace(str(ROOT) + "/", "")[:180])}</td></tr>' for k, v in rep["runs"].items())
    outside = "".join(f'<li><span class="mono">{E(f)}</span> reads {E(", ".join(v))}/</li>' for f, v in rep["reads_outside_copy"].items())
    excl = "".join(f'<li class="mono">{E(x)}</li>' for x in rep["allowlist"]["exclude"] + rep["labels_left_out_unpublishable"])
    sizes = "".join(f'<tr><td class="mono">{E(k)}</td><td class="n">{n(files[k]["rows"])}</td><td class="n">{mb(files[k]["bytes"])}</td></tr>'
                    for k in FILES)
    rights_mix = Counter(r for _, (_, cols) in FILES.items() for _, _, r, _ in cols)
    mix = "".join(f'<span>{dot(k)}{E(RIGHT_LABEL[k])} <span class="mono">{rights_mix[k]}</span></span>' for k in RIGHTS)
    body = f"""
<p class="small">advisor / open-data-and-code / branch <span class="mono">advisor/open-data-and-code</span></p>
<h1>Open data and code: release draft</h1>
<p class="lede">The download is built and checked: {len(FILES)} files, {n(len(w))} works, every count equal to the page's.
The code repo dry run works from a clean copy with one commit and no remote, and its scan lists what still has to go
before it can be public. Nothing is published. Four things wait on you.</p>
<div class="grid">
<section class="box c6"><h2>1. Licence for the data</h2>{opts("data")}</section>
<section class="box c6"><h2>2. Licence for the code</h2>{opts("code")}
<h2 style="margin-top:16px">3. Two calls on what ships</h2>
<div class="opt"><b>The YouTube fetcher in the public repo?</b> <span class="tag rec">recommended: leave it out</span>
<div class="small">It shows a route YouTube's terms bar. Out of the dry run today; the map still rebuilds from the cached text.</div></div>
<div class="opt"><b>YC one-liners in the download?</b> <span class="tag rec">recommended: out</span>
<div class="small">They are YC's company copy. The page already shows them as short quotes next to the name.</div></div>
<h2 style="margin-top:16px">4. A lawyer's read</h2><p class="small">Before launch, given EU database rights and US sources (research/release-plan.md section 7). Your call.</p></section>

<section class="box c5"><h2>The download</h2>
<p><a class="dl" href="data/{E(RELEASE)}.zip">{E(RELEASE)}.zip <span class="mono">{mb(m["zip"]["bytes"])}</span></a>
&nbsp;<a href="data/">the public /data/ page, draft</a></p>
<table><tr><th>File</th><th class="n">Rows</th><th class="n">Size</th></tr>{sizes}</table></section>
<section class="box c7"><h2>Same numbers as the page</h2>
<table><tr><th>Check</th><th class="n">Release</th><th class="n">atlas.v1.json</th><th></th></tr>{checks}</table>
<h2 style="margin-top:16px">Rights of the {sum(rights_mix.values())} columns</h2><div class="cols">{mix}</div>
<p class="small" style="margin-top:8px">Data scan: clean (private hosts, paths, keys, employer list, text over 300 characters outside arXiv abstracts,
left-out fields).</p></section>

<section class="box c7"><h2>Code repo dry run</h2>
<div class="stats"><div><div class="stat">{n(rep["files"])}</div><div class="statl">files of {n(rep["tracked_in_private_repo"])} tracked</div></div>
<div><div class="stat">{rep["commits"]}</div><div class="statl">commit, fresh history</div></div>
<div><div class="stat">{len(rep["remotes"])}</div><div class="statl">remotes</div></div>
<div><div class="stat">{n(rep["scan"]["findings"])}</div><div class="statl">scan findings to fix</div></div></div>
<table><tr><th>Scan rule</th><th class="n">Hits</th><th>Files</th></tr>{scan_rows}</table></section>
<section class="box c5"><h2>Run from the copy</h2><table>{runs}</table>
<h3 style="margin-top:12px">Code that reads folders the copy lacks</h3><ul>{outside}</ul>
<h3>Kept out on purpose</h3><ul>{excl}</ul></section>
<section class="box c12"><h2>Found on the way</h2><ul>{"".join(f"<li>{x}</li>" for x in found_on_the_way(m, rep))}</ul></section>
</div>"""
    return page("Open data and code", body, "Release draft for the Discourse Atlas: data download, licence options, code repo dry run.")


def found_on_the_way(m, rep):
    """Things the release plan of 3 Dec did not know, each counted here from the files."""
    a = json.loads((ROOT / "atlas-v4" / "atlas.v1.json").read_text())
    it, lenses = a["items"], a["lenses"]
    views = sum(1 for l, s in zip(it["l"], it["sg"]) if lenses[l] in ("talks", "podcasts") and s is not None)
    yc_lines = sum(1 for l, t in zip(it["l"], it["t"]) if lenses[l] == "yc" and ": " in t)
    by_rule = rep["scan"]["by_rule"]
    page_hits = sorted(f for r in ("tailnet host", "workers host") for f in by_rule.get(r, {}) if f.startswith("atlas-v4/src/"))
    tracked = set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split())
    hn_fetch = "research/hn-text/fetch.py" in tracked
    out = [
        f"The map is placed by full text ({E(m['map']['text'])}, model {E(m['map']['model'])}): abstracts, talk descriptions, "
        "YC descriptions, and for HN the linked page and first comments. None of that text can ship, so positions can be "
        "checked against the download but not rebuilt from it. The release plan of 3 Dec assumed titles and bge-base (MIT); "
        "credits now name EmbeddingGemma under the Gemma Terms of Use, which claim no rights in outputs.",
        f"The page data already ships what the download leaves out: {n(views)} talk and podcast view counts in the signal "
        f"column and {n(yc_lines)} YC one-liners inside titles. Either the download follows the page or the page follows "
        "the release plan. Your call, with the views question first (YouTube's terms).",
    ]
    if page_hits:
        out.append(f"The app's own source links to private hosts ({E(', '.join(page_hits))}): a tailnet link in the method "
                   "panel and the compass worker. The public build must drop both (visitor-mode and compass-off-switch briefs).")
    if not hn_fetch:
        out.append("The HN text fetcher (research/hn-text/fetch.py), which feeds the map's positions, is not in git at all. "
                   "The public pipeline needs it, moved into the enrich stage.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "release" / "site"))
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    rel = ROOT / "release" / RELEASE
    rep = json.loads((ROOT / "release" / "repo-dryrun-report.json").read_text())
    m, w, st, notai, months = stats_of(rel)
    (out / "data").mkdir(parents=True, exist_ok=True)
    zip_name = f"{RELEASE}.zip"
    shutil.copy2(rel / zip_name, out / "data" / zip_name)
    (out / "data" / "index.html").write_text(data_page(m, w, st, notai, months, zip_name))
    (out / "index.html").write_text(review_page(m, w, st, months, rep))
    print(f"{out / 'index.html'}\n{out / 'data' / 'index.html'}")


if __name__ == "__main__":
    main()
