"""The shelf page for the data checks (data-embarrassments, 5 Dec 2026).

Reads the JSON files the checks wrote in launch-checks/data-embarrassments/ and writes index.html next to them.
Every number on the page is computed here from those files. Run after the checks:
  .venv/bin/python scripts/launch/data_checks_report.py
"""
import collections
import html
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT  # noqa: E402


def load(name):
    p = OUT / name
    return json.loads(p.read_text()) if p.exists() else None


def e(x):
    return html.escape(str(x))


def fmt(n):
    return f"{n:,}"


def pct(a, b):
    return f"{100 * a / b:.0f}%" if b else "n/a"


CSS = """
:root{--bg:#eff1f5;--panel:#ffffff;--ink:#1e2030;--sub:#5c5f77;--line:#1e2030;--soft:#ccd0da;--ok:#40a02b;--warn:#df8e1d;--bad:#d20f39;--acc:#1e66f5;--chip:#e6e9ef}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#1e1e2e;--panel:#24273a;--ink:#cad3f5;--sub:#a5adcb;--line:#6e738d;--soft:#363a4f;--ok:#a6da95;--warn:#eed49f;--bad:#ed8796;--acc:#8aadf4;--chip:#363a4f}}
:root[data-theme="dark"]{--bg:#1e1e2e;--panel:#24273a;--ink:#cad3f5;--sub:#a5adcb;--line:#6e738d;--soft:#363a4f;--ok:#a6da95;--warn:#eed49f;--bad:#ed8796;--acc:#8aadf4;--chip:#363a4f}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 "Schibsted Grotesk",system-ui,sans-serif}
main{max-width:1240px;margin:0 auto;padding:28px 16px 64px}
h1{font-size:30px;line-height:1.1;margin:0 0 6px;font-weight:700;letter-spacing:-.01em}
h2{font-size:19px;margin:0 0 4px}
p{margin:4px 0 8px}
.sub{color:var(--sub)}
.mono,td.n,.tile b{font-family:"Spline Sans Mono",ui-monospace,monospace}
.lede{font-size:17px;max-width:70ch}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:20px 0 28px}
.tile{background:var(--panel);border:1.5px solid var(--line);border-radius:6px;padding:12px 14px}
.tile b{display:block;font-size:28px;line-height:1.1;font-weight:600}
.tile span{display:block;font-size:13px;color:var(--sub)}
.tile i{font-style:normal;font-size:13px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media (max-width:900px){.grid{grid-template-columns:1fr}}
section{background:var(--panel);border:1.5px solid var(--line);border-radius:6px;padding:16px 18px;margin:0 0 16px;min-width:0}
.rule{border-left:3px solid var(--acc);padding:4px 10px;margin:10px 0;background:var(--chip);border-radius:0 4px 4px 0;font-size:14px}
table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}
th{text-align:left;font-weight:600;color:var(--sub);border-bottom:1.5px solid var(--line);padding:4px 6px}
td{border-bottom:1px solid var(--soft);padding:4px 6px;vertical-align:top}
td.n,th.n{text-align:right;white-space:nowrap}
.scroll{overflow-x:auto;max-height:520px;overflow-y:auto}
.chip{display:inline-block;padding:0 7px;border-radius:10px;font-size:12px;font-weight:600;background:var(--chip);white-space:nowrap}
.c-ok{color:var(--ok)}.c-warn{color:var(--warn)}.c-bad{color:var(--bad)}
.bar{display:flex;height:12px;border:1.5px solid var(--line);border-radius:3px;overflow:hidden;margin:6px 0}
.bar>div{height:100%}
.legend{font-size:12px;color:var(--sub)}
.legend span{margin-right:12px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px;vertical-align:middle}
a{color:var(--acc)}
ul.open li{margin:4px 0}
.tag{font-size:11px;color:var(--sub);border:1px solid var(--soft);border-radius:3px;padding:0 4px;margin-left:4px;white-space:nowrap}
"""

VERDICT_CLASS = {"ok": "c-ok", "partly": "c-warn", "grab bag": "c-bad", "misleading": "c-bad"}


def tile(big, label, note=""):
    return f'<div class="tile"><b>{big}</b><span>{label}</span>{f"<i>{note}</i>" if note else ""}</div>'


def table(head, rows, nums=()):
    th = "".join(f'<th class="n">{e(h)}</th>' if i in nums else f"<th>{e(h)}</th>" for i, h in enumerate(head))
    body = "".join("<tr>" + "".join(f'<td class="n">{c}</td>' if i in nums else f"<td>{c}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def main():
    st, rp, ns, nv, pe, lk, dd = (load(x) for x in ("stranded-after.json", "repeats.json", "names-sample.json", "names-verdicts.json",
                                                    "pick-evidence.json", "links.json", "data-date.json"))
    parts = []
    # ---- tiles
    verdicts = collections.Counter(v[0] for v in nv["verdicts"].values())
    nplaces = len(nv["verdicts"])
    res = lk["results"] if lk else []
    lk_ok = sum(r["ok"] is True for r in res)
    lk_bad = sum(r["ok"] is False for r in res)
    lk_ref = sum(r["ok"] is None for r in res)
    hn = [r for r in res if r["group"].startswith("hn") and r.get("points_now") is not None]
    hn_nov = [r for r in hn if r["group"] == "hn_november"]
    drift = [(r["points_now"] - r["points_then"]) / r["points_then"] for r in hn_nov if r["points_then"]]
    rep_groups = sum(rp["counts"]["groups_by_kind"].values())
    parts.append('<div class="tiles">' + "".join([
        tile(fmt(st["fail_now"]), "works still stranded by the fix's own rule", f'{fmt(st["fail_old_check"])} by the old check'),
        tile(fmt(st["second_pass"][-1][1]), "left after the same move runs to a fixed point", f'{len(st["second_pass"])} rounds, in memory'),
        tile(fmt(rep_groups), "repeat groups", f'{rp["counts"]["not_works"]} entries that are not works'),
        tile(f'{verdicts["ok"]}/{nplaces}', "model-made names that fit", f'{verdicts["partly"]} partly, {verdicts["grab bag"]} grab bag, {verdicts["misleading"]} misleading'),
        tile(f'{pe["off"]}/{pe["picks"]}', "likely picks off topic", f'{pe["places_clean"]} of {pe["places"]} places clean'),
        tile(f"{lk_ok}/{len(res)}", "sampled links alive", f"{lk_bad} dead, {lk_ref} refused or failed"),
    ]) + "</div>")

    # ---- stranded
    rnd = " → ".join(str(n) for _, n in st["second_pass"])
    reg = "".join(f"<tr><td>{e(k)}</td><td class='n'>{v}</td></tr>" for k, v in st["fail_now_by_region"].items())
    fails_in_top = [r for r in st["fails"] if r.get("in_top500")]
    near = st["near_misses_top500"]
    rows = [[e(r["id"]), e(r["title"][:90]), e(r["source"]), e(r["region_name"][:28]), f'{r["far"]:.2f}', f'{r["same"]:.2f}',
             f'{r["signal_rank"][0]} of {r["signal_rank"][1]}' if r["signal_rank"] else ""] for r in near]
    frows = [[e(r["id"]), e(r["title"][:90]), e(r["source"]), e(r["region_name"][:28]), f'{r["far"]:.2f}', f'{r["same"]:.2f}',
              f'{r["signal_rank"][0]} of {r["signal_rank"][1]}'] for r in fails_in_top]
    parts.append(f"""<section><h2>1. Stranded works after the fix</h2>
<p>fix_stranded.py moved {fmt(st["moved_by_fix"])} works. Asked again on the map it wrote, with its own rule ({e(st["rule"])}),
<b>{fmt(st["fail_now"])}</b> of {fmt(st["works"])} works still fail. Only {st["fail_now_moved_by_fix"]} of them were moved; {st["fail_now_with_moved_neighbours"]} have a neighbour that was moved.
The fix is one round: moving a work strands the works that sat next to it. The old check (check_stranded.py, the map's CORAL space, which the fix chose not to use) counts {fmt(st["fail_old_check"])}; {st["fail_both"]} fail both.</p>
<div class="rule"><b>Proposed rule.</b> Run the same move until nothing fails (in memory here: {rnd} works failing at the start of each round). Hold the works that still fail out of picks.</div>
<div class="grid"><div><p class="sub">Still failing, by region (model-made names)</p><table><tbody>{reg}</tbody></table></div>
<div><p class="sub">Failing works among the 500 with the best signal in their own group</p>{table(["id", "title", "source", "region", "far", "same", "rank"], frows, nums=(4, 5, 6))}</div></div>
<p class="sub">The 30 nearest misses among those 500 (pass, but closest to both limits). far: distance to the median spot of its 15 nearest works by text, share of map width. same: share of them in its region.</p>
<div class="scroll">{table(["id", "title", "source", "region", "far", "same", "rank"], rows, nums=(4, 5, 6))}</div>
<p class="sub">Top 500: {e(st["top500_rule"])}.</p></section>""")

    # ---- repeats
    kinds = rp["counts"]["groups_by_kind"]
    allg = rp["same_title"] + rp["near_title"]
    rrows = []
    for g in sorted(allg, key=lambda g: g[0]["kind"]):
        rrows.append([f'<span class="chip">{e(g[0]["kind"])}</span>', e(g[0]["title"][:80]),
                      "<br>".join(f'{e(x["id"])} {e(x["source"])} {e(x["date"])}' + (f' <span class="mono">{fmt(x["signal"])}</span>' if x["signal"] else "") for x in g)])
    nw = "".join(f'<tr><td>{e(x["id"])}</td><td>{e(x["source"])}</td><td>{e(x["title"][:100])}</td></tr>' for x in rp["not_works"])
    kt = "".join(f"<tr><td>{e(k)}</td><td class='n'>{v}</td></tr>" for k, v in kinds.items())
    parts.append(f"""<section><h2>2. Repeats</h2>
<p>{fmt(rp["works"])} dots checked. No two share a link. {rp["counts"]["same_title_groups"]} groups share a title after normalising (case, accents, punctuation, [tags], (parentheses) except a (Part N));
{rp["counts"]["near_title_pairs"]} more pairs share 85% of their title words. {rp["counts"]["same_title_cross_region"]} same-title groups sit in two regions.</p>
<div class="rule"><b>Proposed rule.</b> One dot per work inside a lens: a same or near title in the same lens keeps the dot with the higher signal, and the other's source joins its reason ("also at Config India 2026").
A preprint whose title matches a venue paper becomes its twin, as the exact matches already are. Corrigenda, workshop proceedings and a "Welcome" talk leave. A talk and an HN thread of one title are two works and stay.</div>
<div class="grid"><div><table><tbody>{kt}</tbody></table><p class="sub">Not works</p><table><tbody>{nw}</tbody></table></div>
<div class="scroll">{table(["kind", "title", "dots"], rrows)}</div></div></section>""")

    # ---- names
    by_key = {f'{p["level"]} {p["code"]}': p for p in ns["places"]}
    nrows = []
    for key, (v, note) in nv["verdicts"].items():
        p = by_key[key]
        nrows.append([e(key), f'<span class="chip {VERDICT_CLASS[v]}">{e(v)}</span>', e(p["name"]) + '<span class="tag">model-made</span>',
                      f'<span class="mono">{fmt(p["works"])}</span>', e(note), str(len(nv["off_topic_picks"].get(key, [])))])
    order = {"misleading": 0, "grab bag": 1, "partly": 2, "ok": 3}
    nrows.sort(key=lambda r: (order[r[1].split(">")[1].split("<")[0]], r[0]))
    seg = "".join(f'<div style="width:{100 * verdicts[k] / nplaces:.2f}%;background:var(--{c})" title="{k}"></div>'
                  for k, c in (("ok", "ok"), ("partly", "warn"), ("grab bag", "bad"), ("misleading", "bad")) if verdicts[k])
    parts.append(f"""<section><h2>3. Names checker</h2>
<p>The 14 region and 64 cluster names and lines are made by a model. {e(ns["names_by"][:220])}... One more reader pass: 16 random works and the 5 likely picks of each place, read next to the name and line.
<span class="tag">verdicts by a model (Claude Opus 5.5), one reader</span></p>
<div class="bar">{seg}</div>
<p class="legend"><span><i class="dot" style="background:var(--ok)"></i>ok {verdicts["ok"]}</span><span><i class="dot" style="background:var(--warn)"></i>partly {verdicts["partly"]}</span><span><i class="dot" style="background:var(--bad)"></i>grab bag {verdicts["grab bag"]}, misleading {verdicts["misleading"]}</span></p>
<p class="sub">ok: the name and line describe 12 or more of the 16. partly: 4 or more outside, or two unrelated halves. grab bag: a list of unrelated topics. misleading: most works are about something else. Nothing renamed here.</p>
<div class="scroll">{table(["place", "verdict", "name", "works", "why", "off picks"], nrows, nums=(3, 5))}</div></section>""")

    # ---- picks evidence
    lrows = [[e(k), str(v["picks"]), str(v["off"]), pct(v["off"], v["picks"])] for k, v in sorted(pe["by_lens"].items(), key=lambda x: -x[1]["off"] / x[1]["picks"])]
    frows2 = [[f'{f["floor"]:.2f}', str(f["kept"]), str(f["off_dropped"]), str(f["off_kept"]), str(f["good_dropped"])] for f in pe["floors"]]
    offrows = [[e(r["place"]), e(r["title"][:70]), e(r["lens"]), str(r["lens_n"]), f'{r["share"]:.2f}'] for r in pe["rows"] if r["off"]]
    parts.append(f"""<section><h2>4. Likely picks: what goes wrong</h2>
<p>Not the picks-data branch's picks: a stand-in by the brief's rule (best signal rank inside its own group, best of each lens first, at most 2 per lens, 5 per place).
Read by hand: <b>{pe["off"]} of {pe["picks"]}</b> are off topic for their place, and only <b>{pe["places_clean"]} of {pe["places"]}</b> places have none. The J1 check asks for 9 of 10.</p>
<div class="grid"><div><p class="sub">Off topic by lens</p>{table(["lens", "picks", "off", "share"], lrows, nums=(1, 2, 3))}
<p>Research picks almost never miss. Talks and HN stories do: a talk's views and a story's points measure fame, not fit, and "best of each lens first" forces one from a lens that may have 2 works in the place.</p></div>
<div><p class="sub">A floor on text evidence: share of a pick's 15 nearest works by text that sit in the same place. Separates off from good with AUC {pe["auc"]:.2f} (median {pe["median_share_off"]:.2f} against {pe["median_share_good"]:.2f}).</p>
{table(["floor", "kept", "off dropped", "off kept", "good dropped"], frows2, nums=(0, 1, 2, 3, 4))}
<div class="rule"><b>For picks-data.</b> A floor of 0.33 halves the misses but is not enough alone. Add: a lens fills a "best of" slot only when the pick also passes the floor; otherwise the slot goes to the next lens.</div></div></div>
<details><summary class="sub">The {pe["off"]} off-topic likely picks</summary><div class="scroll">{table(["place", "title", "lens", "lens works here", "share"], offrows, nums=(3, 4))}</div></details></section>""")

    # ---- links
    g = collections.defaultdict(lambda: [0, 0, 0])
    for r in res:
        g[r["group"]][0 if r["ok"] is True else 1 if r["ok"] is False else 2] += 1
    grows = [[e(k), str(v[0]), str(v[1]), str(v[2])] for k, v in g.items()]
    bad = [[e(r["group"]), e(r["id"]), e(r["title"][:70]), e(r.get("why", ""))[:100]] for r in res if r["ok"] is not True]
    hn_ch = [r for r in hn if r["points_now"] != r["points_then"]]
    drift_txt = (f"median change {100 * statistics.median(drift):+.1f}%, largest {100 * max(drift, key=abs):+.0f}%" if drift else "no November story checked yet")
    big = sorted(hn_nov, key=lambda r: -abs(r["points_now"] - r["points_then"]))[:8]
    brow = [[e(r["id"]), e(r["date"]), e(r["title"][:70]), fmt(r["points_then"]), fmt(r["points_now"])] for r in big]
    parts.append(f"""<section><h2>5. Links and Hacker News points (sample)</h2>
<p>{len(res)} requests, all through the shared polite limiter, each on the service's own route: the HN API for stories, the DOI handle API for papers (not the publisher's page),
a HEAD on arXiv at its 15 s crawl delay, YC company pages, podcast pages. YouTube links are not checked: the only route without a key answers 401 for videos that cannot be embedded, and the limiter treats 401 as a block of the whole host.</p>
<div class="grid"><div>{table(["group", "alive", "dead", "refused or failed"], grows, nums=(1, 2, 3))}
{table(["group", "id", "title", "why"], bad) if bad else "<p>No dead link in the sample.</p>"}</div>
<div><p><b>{len(hn_ch)} of {len(hn)}</b> HN stories have different points now than in the snapshot. November stories ({len(hn_nov)} checked): {drift_txt}.</p>
{table(["id", "date", "title", "then", "now"], brow, nums=(3, 4))}</div></div></section>""")

    # ---- data date
    fr = "".join(f'<tr><td>{e(k)}</td><td class="mono">{e(v["first"][:16])}</td><td class="mono">{e(v["last"][:16])}</td><td class="n">{v["files"]}</td></tr>' for k, v in dd["fetched"].items())
    nw2 = ", ".join(f'{e(k)} {e(v)}' for k, v in dd["newest_work_by_source"].items())
    last = ", ".join(f"{k[-2:]} Nov: {v}" for k, v in dd["hn_november_last_week"].items())
    parts.append(f"""<section><h2>6. Data date</h2>
<div class="rule"><b>Line for the page.</b> {e(dd["proposed_line"])}</div>
<div class="grid"><div><p class="sub">Raw files that record when they were fetched (UTC)</p><table><thead><tr><th>set</th><th>first</th><th>last</th><th class="n">files</th></tr></thead><tbody>{fr}</tbody></table>
<p class="sub">Talks, YC and podcasts record no fetch time in their raw files; the corpus README dates the YC mirror 30 Nov 2026.</p></div>
<div><p>HN stories enter at 150 points. The last week of November does not thin out: {e(last)} AI stories a day, against a median of {dd["hn_november_per_day_median_1_to_23"]} for 1 to 23 Nov.</p>
<p class="sub">Newest work by source: {nw2}</p></div></div></section>""")

    # ---- open
    parts.append("""<section><h2>Open</h2><ul class="open">
<li>Nothing is fixed in the data here: the moves, merges and drops above are proposals for the pipeline team (scripts/corpus/), after Peter's go.</li>
<li>The picks are a stand-in until picks-data lands; rerun names_sample.py and check_pick_evidence.py on the real picks.json.</li>
<li>The names verdicts are one model's reading. Region 4 (the one Peter asked about) and cluster 7f need a new name or a split; that is a pipeline and naming decision.</li>
<li>Words: the recount of single words at the whole map in v4, with a phrase-first rule, is not done.</li>
<li>Links: YouTube (talks) is unchecked; the full pass over every pick waits for the real pick list.</li>
<li>HN points: a refetch of all November stories (about 1,000 calls to the HN API) before launch, then print the date.</li>
</ul></section>""")

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Data checks before launch</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;700&family=Spline+Sans+Mono:wght@400;600&display=swap">
<style>{CSS}</style></head><body><main>
<h1>Data checks before launch</h1>
<p class="lede">What a hostile first reader of the AI Discourse Atlas could find in the data, counted. Branch advisor/data-embarrassments, 5 Dec 2026. Read only: nothing in the corpus was changed.</p>
{"".join(parts[:1])}<p><img src="summary.png" alt="Six small charts of the counts below" style="width:100%;border:1.5px solid var(--line);border-radius:6px;background:#fff"></p>
{"".join(parts[1:])}
<p class="sub">Made by scripts/launch/data_checks_report.py from the JSON files next to this page. Region and cluster names are model-made.</p>
</main></body></html>"""
    (OUT / "index.html").write_text(page)
    print("wrote", OUT / "index.html", len(page) // 1000, "kB")


if __name__ == "__main__":
    main()
