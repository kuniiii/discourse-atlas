"""Render research/hn-bar/index.html (the shelf page "HN Bar") and research/hn-bar.md from evidence.json,
measured.json and bar.py. No network.

  python3 research/hn-bar/scripts/build_page.py
"""
import os, sys, json, html, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))
import bar

E = json.load(open(os.path.join(HERE, "evidence.json")))
M = json.load(open(os.path.join(HERE, "measured.json")))
Q = {}
for q in E["quotes"]:
    Q.setdefault(q["comment"], []).append(q)
S = {s["id"]: s for s in E["stories"]}
esc = lambda t: html.escape(str(t), quote=True)
STATUS = {"pass": "Pass", "partial": "Partial", "fail": "Fail", "unknown": "Not measured", "todo": "To do"}
CODE_NAMES = {
    "first-10s": "First look", "axes": "Axes and position", "finding": "So what?", "llm-output": "LLM output as content",
    "find-yourself": "Find yourself", "interaction": "Interaction", "method": "Method", "openness-code": "Code",
    "openness-data": "Data download", "stability": "Stability", "writeup": "Write-up", "honest-limits": "Not overclaiming",
    "classifier-errors": "Classifier errors", "llm-labels": "Model labels", "constants": "Assumptions and constants",
    "normalise": "Denominators", "selection": "Selection bias", "spot-check": "Readers spot-check numbers",
    "slop": "Generated prose", "disclosure": "Disclosure", "title": "Title", "hug-of-death": "Hug of death",
    "performance": "Performance", "mobile": "Phone", "privacy": "Privacy", "rights": "Rights of sources",
}


def ev_html(ref):
    if isinstance(ref, int):
        q = Q[ref][0]
        t = q["quote"] if len(q["quote"]) <= 120 else q["quote"][:117].rsplit(" ", 1)[0] + " ..."
        return f'<li><a href="{esc(q["link"])}">&ldquo;{esc(t)}&rdquo;</a> <span class="src">{esc(q["story_title"][:48])}, {q["story_points"]} pts</span></li>'
    kind, key = ref.split(":", 1)
    if kind == "s":
        s = S[int(key)]
        return f'<li><a href="{esc(s["hn"])}">{esc(s["title"][:70])}</a> <span class="src">{s["points"]} pts, {s["comments"]} comments</span></li>'
    if kind == "g":
        g = E["guidelines"][int(key)]
        t = g["quote"] if len(g["quote"]) <= 120 else g["quote"][:117].rsplit(" ", 1)[0] + " ..."
        return f'<li><a href="{esc(g["url"])}">&ldquo;{esc(t)}&rdquo;</a> <span class="src">{esc(g["url"].rsplit("/", 1)[1])}</span></li>'
    if kind == "m":
        return f'<li><a href="measured.json">measured: {esc(key)}</a> <span class="src">this audit</span></li>'
    raise ValueError(ref)


def ev_md(ref):
    if isinstance(ref, int):
        q = Q[ref][0]
        return f'[{q["comment"]}]({q["link"]})'
    kind, key = ref.split(":", 1)
    if kind == "s":
        return f'[story {key}]({S[int(key)]["hn"]})'
    if kind == "g":
        g = E["guidelines"][int(key)]
        return f'[{g["url"].rsplit("/", 1)[1]}]({g["url"]})'
    return f"measured.json `{key}`"


def pill(st):
    return f'<span class="pill {st}"><i aria-hidden="true"></i>{STATUS[st]}</span>'


def counts(checks):
    c = collections.Counter(x["status"] for x in checks)
    return [(k, c[k]) for k in STATUS if c[k]]


def hour_chart():
    hrs = E["show_hn_2026"]["ge150_by_utc_hour"]
    vals = [hrs[str(h)] for h in range(24)]
    W, H, pl, pb, pt = 720, 200, 34, 26, 10
    bw = (W - pl - 8) / 24
    mx = 60
    out = [f'<svg class="hours" viewBox="0 0 {W} {H}" role="img" aria-label="Show HN posts from Jan to Nov 2026 that reached 150 points, by posting hour in UTC. Highest at 15 UTC (51) and 16 UTC (54).">']
    for v in (0, 20, 40, 60):
        y = H - pb - (H - pb - pt) * v / mx
        out.append(f'<line class="grid" x1="{pl}" x2="{W - 8}" y1="{y:.1f}" y2="{y:.1f}"/><text class="ax" x="{pl - 6}" y="{y + 3.5:.1f}" text-anchor="end">{v}</text>')
    for h, v in enumerate(vals):
        x = pl + h * bw + 1
        bh = (H - pb - pt) * v / mx
        y = H - pb - bh
        w = bw - 2
        r = min(4, w / 2, bh)
        d = f"M{x:.1f},{H - pb}V{y + r:.1f}Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f}H{x + w - r:.1f}Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f}V{H - pb}Z"
        out.append(f'<g class="bar" data-tip="{h:02d}:00 UTC: {v} posts"><rect class="hit" x="{pl + h * bw:.1f}" y="{pt}" width="{bw:.1f}" height="{H - pb - pt}"/><path d="{d}"/></g>')
        if h % 3 == 0:
            out.append(f'<text class="ax" x="{x + w / 2:.1f}" y="{H - 8}" text-anchor="middle">{h:02d}</text>')
    out.append("</svg>")
    return "".join(out)


def build_html():
    sh = E["show_hn_2026"]
    allc = counts(bar.CHECKS)
    groups_html = []
    for gid, gname, gdesc in bar.GROUPS:
        cs = [c for c in bar.CHECKS if c["g"] == gid]
        rows = []
        for c in cs:
            rows.append(f'''<tr id="{c["id"]}">
<td class="cid">{c["id"]}</td>
<td class="cname"><strong>{esc(c["name"])}</strong><p>{esc(c["threshold"])}</p><p class="how">How: {esc(c["measure"])}</p></td>
<td class="today">{pill(c["status"])}<p>{esc(c["today"])}</p></td>
<td class="ev"><ul>{"".join(ev_html(r) for r in c["ev"])}</ul></td></tr>''')
        groups_html.append(f'''<section class="group" id="g-{gid}"><div class="ghead"><h3>{esc(gname)}</h3><p>{esc(gdesc)}</p>
<div class="gcount">{"".join(f'<span class="pill {k} sm"><i aria-hidden="true"></i>{n} {STATUS[k].lower()}</span>' for k, n in counts(cs))}</div></div>
<div class="tablewrap"><table class="checks"><thead><tr><th>#</th><th>Check and threshold</th><th>Today's atlas</th><th>HN evidence</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>''')

    score = []
    for gid, gname, _ in bar.GROUPS:
        cs = [c for c in bar.CHECKS if c["g"] == gid]
        segs = "".join(f'<span class="seg {c["status"]}" title="{c["id"]} {esc(c["name"])}: {STATUS[c["status"]]}"><a href="#{c["id"]}">{c["id"]}</a></span>' for c in cs)
        score.append(f'<div class="srow"><a class="sname" href="#g-{gid}">{esc(gname)}</a><div class="segs">{segs}</div></div>')

    gaps = []
    for i, g in enumerate(bar.GAPS, 1):
        links = ", ".join(f'<a href="#{c}">{c}</a>' for c in g["checks"])
        gaps.append(f'<tr><td class="rank">{i}</td><td><strong>{esc(g["gap"])}</strong><p class="how">Checks {links}</p></td><td><span class="sev {g["severity"].lower()}">{g["severity"]}</span></td><td class="eff">{g["effort"]}</td><td>{esc(g["fix"])}</td></tr>')

    slop = "".join(f'<tr><td><strong>{esc(k)}</strong><p class="how">{esc(d)}</p></td><td class="ex">{esc(x)}</td></tr>' for k, d, x in bar.SLOP["kinds"])

    codes = collections.OrderedDict()
    for q in E["quotes"]:
        codes.setdefault(q["code"], []).append(q)
    chips = "".join(f'<button type="button" class="chip" data-code="{c}" aria-pressed="false">{esc(CODE_NAMES.get(c, c))} <span>{len(v)}</span></button>' for c, v in codes.items())
    quotes = "".join(f'''<li class="q {q["stance"]}" data-code="{q["code"]}"><blockquote><a href="{esc(q["link"])}">{esc(q["quote"])}</a></blockquote>
<p class="src"><span class="stance">{q["stance"]}</span> {esc(CODE_NAMES.get(q["code"], q["code"]))} &middot; <a href="https://news.ycombinator.com/item?id={q["story"]}">{esc(q["story_title"])}</a>, {q["story_points"]} pts</p></li>''' for q in E["quotes"])

    kinds = {"kin": "Kin", "near-miss": "Near miss", "data-source": "HN data", "slop-signal": "Slop signal"}
    stories = "".join(f'''<tr class="{s["kind"]}"><td><span class="kind">{kinds[s["kind"]]}</span></td><td class="num">{s["points"]:,}</td><td class="num">{s["comments"]:,}</td><td class="num">{s["date"][:7]}</td>
<td><a href="{esc(s["hn"])}">{esc(s["title"])}</a>{' <span class="read">threads read</span>' if s["threads_read"] else ""}</td><td class="site">{f'<a href="{esc(s["url"])}">{esc(s["url"].split("/")[2].replace("www.", ""))}</a>' if s["url"] else "text post"}</td></tr>''' for s in sorted(E["stories"], key=lambda s: (["kin", "near-miss", "data-source", "slop-signal"].index(s["kind"]), -s["points"])))
    nkin = sum(1 for s in E["stories"] if s["kind"] == "kin")
    kin_pts = [s["points"] for s in E["stories"] if s["kind"] == "kin"]

    notm = "".join(f"<li>{esc(x)}</li>" for x in bar.NOT_MEASURED)
    total_pass = dict(allc).get("pass", 0); total = len(bar.CHECKS)
    first_visit_mb = M["payload"]["first_visit_transfer_bytes"] / 1e6

    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>HN Bar</title>
<meta name="description" content="What Hacker News front-page quality means for the AI discourse atlas, with an audit of today's atlas.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap">
<style>
:root {{
  --bg: #f6f6f3; --surface: #fdfdfb; --surface-2: #efefeb; --ink: #111213; --ink-2: #4b4c50; --muted: #6f7076;
  --rule: #e2e1dc; --rule-strong: #c4c3bc; --link: #1f5fae; --bar: #2a78d6; --grid: #e1e0d9;
  --good: #0ca30c; --good-ink: #006300; --warn: #fab219; --warn-ink: #7a5300; --crit: #d03b3b; --crit-ink: #a12424;
  --neutral: #8d8e93; --pill-bg: color-mix(in oklab, var(--surface-2) 70%, var(--surface));
  --font-d: "Bricolage Grotesque", system-ui, sans-serif; --font-t: "IBM Plex Sans", system-ui, sans-serif; --font-m: "IBM Plex Mono", ui-monospace, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #121211; --surface: #1a1a19; --surface-2: #242422; --ink: #ededea; --ink-2: #b9b9b4; --muted: #8e8e89;
  --rule: #2c2c2a; --rule-strong: #45453f; --link: #8cb8f2; --bar: #5b9be6; --grid: #2c2c2a;
  --good-ink: #5fcf5f; --warn-ink: #f2c35a; --crit-ink: #f08080; --pill-bg: #242422; }} }}
:root[data-theme="dark"] {{ --bg: #121211; --surface: #1a1a19; --surface-2: #242422; --ink: #ededea; --ink-2: #b9b9b4; --muted: #8e8e89;
  --rule: #2c2c2a; --rule-strong: #45453f; --link: #8cb8f2; --bar: #5b9be6; --grid: #2c2c2a; --good-ink: #5fcf5f; --warn-ink: #f2c35a; --crit-ink: #f08080; --pill-bg: #242422; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.5 var(--font-t); }}
a {{ color: var(--link); text-decoration-thickness: 1px; text-underline-offset: 2px; }}
.wrap {{ max-width: 1240px; margin: 0 auto; padding: 28px 16px 64px; }}
header .eyebrow {{ font: 500 12px/1 var(--font-m); color: var(--muted); letter-spacing: .04em; text-transform: uppercase; }}
h1 {{ font: 700 44px/1.05 var(--font-d); margin: 10px 0 10px; letter-spacing: -.01em; }}
h2 {{ font: 650 26px/1.15 var(--font-d); margin: 48px 0 6px; }}
h3 {{ font: 650 19px/1.2 var(--font-d); margin: 0; }}
.lede {{ font-size: 18px; max-width: 70ch; color: var(--ink-2); margin: 0; }}
.meta {{ font: 13px/1.5 var(--font-m); color: var(--muted); margin-top: 12px; }}
.sub {{ color: var(--ink-2); max-width: 78ch; margin: 0 0 16px; }}
.top {{ display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 20px; margin-top: 28px; }}
.card {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; padding: 18px; min-width: 0; }}
.tiles {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-bottom: 16px; }}
.tile b {{ display: block; font: 650 30px/1 var(--font-d); }}
.tile span {{ font-size: 12.5px; color: var(--ink-2); }}
.srow {{ display: grid; grid-template-columns: 170px minmax(0, 1fr); gap: 10px; align-items: center; padding: 5px 0; border-top: 1px solid var(--rule); }}
.srow:first-of-type {{ border-top: 0; }}
.sname {{ color: var(--ink); text-decoration: none; font-weight: 500; font-size: 14px; }}
.segs {{ display: flex; flex-wrap: wrap; gap: 3px; }}
.seg {{ min-width: 38px; height: 26px; border-radius: 5px; display: grid; place-items: center; font: 500 11.5px var(--font-m); }}
.seg a {{ color: inherit; text-decoration: none; }}
.seg.pass {{ background: var(--good); color: #fff; }} .seg.fail {{ background: var(--crit); color: #fff; }}
.seg.partial {{ background: var(--warn); color: #0b0b0b; }} .seg.unknown, .seg.todo {{ background: var(--surface-2); color: var(--ink-2); outline: 1px dashed var(--rule-strong); outline-offset: -1px; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 6px 14px; margin-top: 12px; }}
.pill {{ display: inline-flex; align-items: center; gap: 6px; font: 600 12px/1 var(--font-t); padding: 5px 9px 5px 7px; border-radius: 99px; background: var(--pill-bg); white-space: nowrap; }}
.pill i {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; }}
.pill.pass {{ color: var(--good-ink); }} .pill.pass i {{ background: var(--good); }}
.pill.partial {{ color: var(--warn-ink); }} .pill.partial i {{ background: var(--warn); }}
.pill.fail {{ color: var(--crit-ink); }} .pill.fail i {{ background: var(--crit); }}
.pill.unknown, .pill.todo {{ color: var(--ink-2); }} .pill.unknown i, .pill.todo i {{ background: transparent; border: 1.5px solid var(--neutral); }}
.pill.sm {{ font-size: 11.5px; padding: 3px 8px 3px 6px; }}
.tablewrap {{ overflow-x: auto; border: 1px solid var(--rule); border-radius: 10px; background: var(--surface); }}
table {{ border-collapse: collapse; width: 100%; }}
th {{ text-align: left; font: 500 11.5px var(--font-m); text-transform: uppercase; letter-spacing: .04em; color: var(--muted); padding: 10px 12px; border-bottom: 1px solid var(--rule-strong); }}
td {{ vertical-align: top; padding: 12px; border-top: 1px solid var(--rule); font-size: 14px; }}
td p {{ margin: 4px 0 0; }}
.how {{ color: var(--muted); font-size: 12.5px; }}
.checks td.cid {{ font: 500 13px var(--font-m); color: var(--muted); width: 38px; }}
.checks td.cname {{ width: 34%; }} .checks td.today {{ width: 32%; }} .checks td.today p {{ color: var(--ink-2); }}
.ev ul {{ margin: 0; padding: 0; list-style: none; display: grid; gap: 6px; }}
.ev li {{ font-size: 13px; line-height: 1.4; }}
.src {{ color: var(--muted); font-size: 12px; }}
.group {{ margin-top: 26px; }}
.ghead {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 16px; align-items: end; margin-bottom: 10px; }}
.ghead p {{ margin: 0; color: var(--ink-2); font-size: 14px; grid-column: 1; }}
.gcount {{ grid-column: 2; grid-row: 1 / span 2; display: flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end; }}
.gaps td.rank {{ font: 650 22px/1 var(--font-d); color: var(--muted); width: 36px; }}
.gaps td.eff {{ font: 500 14px var(--font-m); text-align: center; }}
.sev {{ font: 600 12px var(--font-t); padding: 3px 8px; border-radius: 4px; border: 1px solid var(--rule-strong); white-space: nowrap; }}
.sev.blocker {{ background: var(--crit); border-color: var(--crit); color: #fff; }}
.sev.high {{ color: var(--crit-ink); border-color: var(--crit); }}
.sev.medium {{ color: var(--warn-ink); border-color: var(--warn); }}
.slop td.ex {{ font-family: var(--font-m); font-size: 12.5px; color: var(--ink-2); }}
.chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 14px; }}
.chip {{ font: 500 12.5px var(--font-t); border: 1px solid var(--rule-strong); background: var(--surface); color: var(--ink); border-radius: 99px; padding: 5px 10px; cursor: pointer; }}
.chip span {{ color: var(--muted); font-family: var(--font-m); font-size: 11.5px; }}
.chip[aria-pressed="true"] {{ background: var(--ink); color: var(--bg); border-color: var(--ink); }}
.chip[aria-pressed="true"] span {{ color: inherit; }}
.quotes {{ list-style: none; margin: 0; padding: 0; columns: 3 300px; column-gap: 14px; }}
.q {{ break-inside: avoid; background: var(--surface); border: 1px solid var(--rule); border-left: 3px solid var(--neutral); border-radius: 8px; padding: 10px 12px; margin: 0 0 12px; }}
.q.attack {{ border-left-color: var(--crit); }} .q.praise {{ border-left-color: var(--good); }} .q.request {{ border-left-color: var(--bar); }} .q.admission {{ border-left-color: var(--warn); }}
.q blockquote {{ margin: 0; font-size: 14px; }}
.q blockquote a {{ color: var(--ink); text-decoration: none; }} .q blockquote a:hover {{ text-decoration: underline; }}
.q .src {{ margin: 6px 0 0; }}
.stance {{ font: 500 11px var(--font-m); text-transform: uppercase; letter-spacing: .04em; }}
.q[hidden] {{ display: none; }}
.hours {{ width: 100%; height: auto; display: block; }}
.hours .grid {{ stroke: var(--grid); stroke-width: 1; }}
.hours .ax {{ font: 10.5px var(--font-m); fill: var(--muted); }}
.hours .bar path {{ fill: var(--bar); }}
.hours .bar .hit {{ fill: transparent; }}
.hours .bar:hover path, .hours .bar:focus path {{ fill: color-mix(in oklab, var(--bar) 75%, var(--ink)); }}
.tip {{ position: fixed; pointer-events: none; background: var(--ink); color: var(--bg); font: 500 12px var(--font-m); padding: 5px 8px; border-radius: 5px; transform: translate(-50%, -130%); }}
.stories td {{ font-size: 13.5px; padding: 8px 12px; }}
.stories td.num {{ font-family: var(--font-m); font-size: 12.5px; text-align: right; white-space: nowrap; }}
.stories .kind {{ font: 500 11px var(--font-m); text-transform: uppercase; letter-spacing: .03em; color: var(--muted); white-space: nowrap; }}
.stories .read {{ font: 500 11px var(--font-m); color: var(--good-ink); margin-left: 6px; white-space: nowrap; }}
.stories td.site {{ font-size: 12.5px; white-space: nowrap; }}
.note {{ font-size: 13px; color: var(--muted); margin: 8px 0 0; }}
ul.plain {{ padding-left: 18px; max-width: 90ch; }} ul.plain li {{ margin: 4px 0; }}
footer {{ margin-top: 56px; padding-top: 16px; border-top: 1px solid var(--rule); color: var(--muted); font-size: 13px; }}
@media (max-width: 860px) {{
  .top {{ grid-template-columns: minmax(0, 1fr); }}
  .tiles {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .srow {{ grid-template-columns: minmax(0, 1fr); gap: 4px; }}
  h1 {{ font-size: 34px; }}
  .checks thead {{ display: none; }}
  .checks tr {{ display: grid; grid-template-columns: 36px minmax(0, 1fr); }}
  .checks td {{ width: auto !important; border-top: 0; }}
  .checks td.cid {{ grid-row: 1 / span 3; border-top: 1px solid var(--rule); }}
  .checks td.cname {{ border-top: 1px solid var(--rule); }}
  .ghead {{ grid-template-columns: minmax(0, 1fr); }} .gcount {{ grid-column: 1; grid-row: auto; justify-content: flex-start; }}
}}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">AI discourse atlas &middot; research</div>
  <h1>HN Bar</h1>
  <p class="lede">What it takes for the atlas to hold up on the Hacker News front page: {total} checks drawn from what HN praised and attacked on {nkin} kin pages, and how today's atlas does on each. Today it passes {total_pass} of {total}.</p>
  <p class="meta">Audit of the friends preview <a href="https://ai-canon.peterkun.com/">ai-canon.peterkun.com</a> (Cluster Atlas), 2 Dec 2026, Chrome at 1280 x 800 on the box. Evidence from the HN Algolia and Firebase APIs.</p>
</header>

<div class="top">
  <div class="card">
    <h3>Today's atlas, check by check</h3>
    <p class="note" style="margin:4px 0 10px">Each box is one check. Click one to read it.</p>
    {"".join(score)}
    <div class="legend">{"".join(f'<span class="pill {k} sm"><i aria-hidden="true"></i>{n} {STATUS[k].lower()}</span>' for k, n in allc)}</div>
  </div>
  <div class="card">
    <div class="tiles">
      <div class="tile"><b>{first_visit_mb:.2f} MB</b><span>over the wire on a first visit (half of it a favicon fallback)</span></div>
      <div class="tile"><b>{M["load_cold"]["first_map_render_ms"]:,} ms</b><span>to the first map, cold</span></div>
      <div class="tile"><b>{M["cls"]["value"]}</b><span>layout shift (budget 0.1)</span></div>
      <div class="tile"><b>{M["text_at_rest"]["internal_item_ids_visible"]}</b><span>internal ids in the text at rest</span></div>
    </div>
    <h3>Three things HN said that matter most here</h3>
    <ul class="ev" style="padding:0;list-style:none;display:grid;gap:8px;margin:10px 0 0">
      {ev_html(41499015)}{ev_html(46570547)}{ev_html(42430255)}
    </ul>
  </div>
</div>

<h2>Top gaps, ranked</h2>
<p class="sub">Ranked by how likely each is to sink the thread, then by effort. Effort: S under a day, M a few days, L a week or more.</p>
<div class="tablewrap"><table class="gaps"><thead><tr><th>#</th><th>Gap</th><th>Severity</th><th>Effort</th><th>Fix</th></tr></thead><tbody>{"".join(gaps)}</tbody></table></div>

<h2>The bar</h2>
<p class="sub">Each check has a threshold, how to measure it, today's result and the HN evidence behind it. Thresholds are this project's budgets, set against the evidence; they are not HN rules.</p>
{"".join(groups_html)}

<h2>What slop means on this page</h2>
<p class="sub">{esc(bar.SLOP["definition"])} HN's own rule: &ldquo;Don't post generated text or AI-edited text.&rdquo; Examples are verbatim from today's atlas.</p>
<div class="tablewrap"><table class="slop"><thead><tr><th>Kind</th><th>Found on today's atlas</th></tr></thead><tbody>{slop}</tbody></table></div>

<h2>What HN said</h2>
<p class="sub">{len(E["quotes"])} verbatim comments from {len(E["threads_read"])} threads, coded by theme. Left edge: red attacks, green praise, blue requests, amber the maker's own admission. Click a theme to filter.</p>
<div class="chips" role="group" aria-label="Filter quotes by theme"><button type="button" class="chip" data-code="" aria-pressed="true">All <span>{len(E["quotes"])}</span></button>{chips}</div>
<ul class="quotes" id="quotes">{quotes}</ul>

<h2>Show HN in 2026</h2>
<p class="sub">Of {sh["total"]:,} Show HN posts from Jan to Nov 2026, {sh["ge100"]} reached 100 points and {sh["ge150"]} ({sh["share_ge150_pct"]}%) reached 150. The chart counts those {sh["ge150"]} by the hour they were posted. It shows when successes were posted, not the odds per hour.</p>
<div class="card">{hour_chart()}<p class="note">Show HN posts with 150+ points, Jan to Nov 2026, by posting hour (UTC). Hover a bar for its count. Source: hn.algolia.com search_by_date, tags show_hn.</p></div>

<h2>The stories</h2>
<p class="sub">{nkin} kin stories at 150 points or more ({min(kin_pts)} to {max(kin_pts):,}), four near misses under 150, three HN data releases and five threads on generated content. Threads were read for {len(E["threads_read"])} of them.</p>
<div class="tablewrap"><table class="stories"><thead><tr><th>Kind</th><th>Points</th><th>Comments</th><th>Month</th><th>Story</th><th>Site</th></tr></thead><tbody>{stories}</tbody></table></div>

<h2>What could not be measured</h2>
<ul class="plain">{notm}</ul>

<footer>
  Made 2 Dec 2026 for the AI discourse atlas. Files: <a href="evidence.json">evidence.json</a> (stories, coded quotes, guidelines, Show HN counts),
  <a href="measured.json">measured.json</a> (today's atlas), scripts/bar.py (the checks), scripts/build_evidence.py and scripts/build_page.py.
  Every HN fetch went through the shared rate limiter. Quotes are verbatim and checked against the stored comments. Nothing was posted anywhere.
</footer>
</div>
<div class="tip" id="tip" hidden></div>
<script>
(() => {{
  const chips = document.querySelectorAll('.chip');
  const qs = document.querySelectorAll('#quotes .q');
  chips.forEach((c) => c.addEventListener('click', () => {{
    chips.forEach((x) => x.setAttribute('aria-pressed', String(x === c)));
    const code = c.dataset.code;
    qs.forEach((q) => {{ q.hidden = !!code && q.dataset.code !== code; }});
  }}));
  const tip = document.getElementById('tip');
  document.querySelectorAll('.hours .bar').forEach((b) => {{
    b.addEventListener('mousemove', (e) => {{ tip.textContent = b.dataset.tip; tip.style.left = e.clientX + 'px'; tip.style.top = e.clientY + 'px'; tip.hidden = false; }});
    b.addEventListener('mouseleave', () => {{ tip.hidden = true; }});
  }});
}})();
</script>
</body>
</html>
'''


def build_md():
    L = ["# HN Bar: what front-page quality means for the atlas", "",
         "2 Dec 2026. Peter: \"my goal for this AI discourse atlas is now to make it to the level that it could go to hackernews front page. define what that means for quality and expectations and let's target it.\"", "",
         f"The page: HN Bar on the shelf (research/hn-bar/index.html). Evidence: research/hn-bar/evidence.json ({len(E['stories'])} stories, {len(E['quotes'])} verbatim coded comments from {len(E['threads_read'])} threads, the Show HN and news guidelines, Show HN 2026 counts). Today's atlas measured in research/hn-bar/measured.json.", "",
         "## What front-page quality means here", "",
         "HN rewards maps of a body of text when four things hold, and attacks them when they do not:", "",
         "1. **A visitor gets it in one look** and can find something of their own in it (a paper, a company, a story).",
         "2. **A sceptic can check it**: method on the page, data and code to download, denominators everywhere, model labels tagged, and the map's arbitrary parts admitted (\"those are more a result of a particular UMAP run than inherent in the data\", https://news.ycombinator.com/item?id=41499015).",
         "3. **It reads as written by a person.** Generated prose and pipeline leftovers get called out at once (\"The prose is, of course, LLM-generated.\", https://news.ycombinator.com/item?id=48952585), and HN's guidelines forbid generated text in posts and comments.",
         "4. **It does not break under the traffic**, on a laptop or a phone.", "",
         f"Base rate: {E['show_hn_2026']['ge150']} of {E['show_hn_2026']['total']:,} Show HN posts in Jan to Nov 2026 reached 150 points ({E['show_hn_2026']['share_ge150_pct']}%).", ""]
    for gid, gname, gdesc in bar.GROUPS:
        L += [f"## {gname}", "", gdesc, "", "| # | Check | Threshold | How to measure | Today | Evidence |", "|---|---|---|---|---|---|"]
        for c in [c for c in bar.CHECKS if c["g"] == gid]:
            cell = lambda t: t.replace("|", "/").replace("\n", " ")
            L.append(f'| {c["id"]} | {cell(c["name"])} | {cell(c["threshold"])} | {cell(c["measure"])} | **{STATUS[c["status"]]}**: {cell(c["today"])} | {", ".join(ev_md(r) for r in c["ev"])} |')
        L.append("")
    L += ["## Slop, defined for this page", "", bar.SLOP["definition"], "", "| Kind | What it is | On today's atlas |", "|---|---|---|"]
    L += [f"| {k} | {d} | {x.replace('|', '/')} |" for k, d, x in bar.SLOP["kinds"]]
    L += ["", "## Ranked gaps", "", "| # | Gap | Severity | Effort | Fix |", "|---|---|---|---|---|"]
    L += [f'| {i} | {g["gap"]} ({", ".join(g["checks"])}) | {g["severity"]} | {g["effort"]} | {g["fix"]} |' for i, g in enumerate(bar.GAPS, 1)]
    L += ["", "## The submission, drafted as checks", "",
          "- Title: plain, what it is, no \"I\", no hype. Draft: \"Show HN: A map of what AI builders and HCI researchers talk about, month by month\".",
          "- First comment: Peter writes it himself. Why he made it, what is in it, what is opinionated (the regions), what it cannot show, links to data, code and method, the feedback he wants.",
          f"- Timing: Show HN posts that reached 150 points in 2026 were most often posted at 15 UTC ({E['show_hn_2026']['ge150_by_utc_hour']['15']}) and 16 UTC ({E['show_hn_2026']['ge150_by_utc_hour']['16']}) (counts, not rates). Stay for 3 hours or more.",
          "", "## What could not be measured", ""]
    L += [f"- {x}" for x in bar.NOT_MEASURED]
    L += ["", "Rebuild: `python3 research/hn-bar/scripts/build_evidence.py && python3 research/hn-bar/scripts/build_page.py`.", ""]
    return "\n".join(L)


open(os.path.join(HERE, "index.html"), "w").write(build_html())
open(os.path.join(os.path.dirname(HERE), "hn-bar.md"), "w").write(build_md())
print("wrote", os.path.join(HERE, "index.html"), "and", os.path.join(os.path.dirname(HERE), "hn-bar.md"))
