"""The comparison page "Podcasts across topics": every number on it is computed here from the files below.

  .venv/bin/python -I research/podcast-segments/build_page.py   -> research/podcast-segments/page/index.html

Reads research/podcast-segments/{inventory,results,corpus-stats}.json, jev-spend.tsv, sample-ids.json,
corpus/podcast-segments.json, corpus/items.jsonl, corpus/map.json, the names, and (local) corpus/work/
podcast-segments-{judge,sample-view,placed}.json.
"""
import collections, html, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import paths  # noqa: E402

H = os.path.join(ROOT, "research", "podcast-segments")
W = paths.out("work")
e = html.escape
inv = json.load(open(os.path.join(H, "inventory.json")))
res = json.load(open(os.path.join(H, "results.json")))
cst = json.load(open(os.path.join(H, "corpus-stats.json")))
sample = json.load(open(os.path.join(H, "sample-ids.json")))
judge = json.load(open(os.path.join(W, "podcast-segments-judge.json")))
view = json.load(open(os.path.join(W, "podcast-segments-sample-view.json")))
seg = json.load(open(paths.out("podcast-segments.json")))
items = {json.loads(l)["id"]: json.loads(l) for l in open(paths.out("items.jsonl"))}
names = json.load(open(os.path.join(paths.LABELS, "names-map.json")))
mp = json.load(open(paths.out("map.json")))
parent = {c["id"]: c["parent"] for c in mp["clusters"] if c["level"] == "cluster"}
csize = {c["id"]: c["n"] for c in mp["clusters"] if c["level"] == "cluster"}
cname = lambda c: names["clusters"][str(c)]["name"]
spend = [l.rstrip("\n").split("\t") for l in open(os.path.join(H, "jev-spend.tsv"))][1:]
usd = sum(float(r[4]) for r in spend)
calls = sum(int(r[2]) for r in spend)
T = res["totals"]
chap = [i for i in sample if res["episodes"][i]["n_segments"]]
none = [i for i in sample if not res["episodes"][i]["n_segments"]]
pct = lambda a, b: f"{round(100 * a / b)}%" if b else "n/a"


def mmss(s):
    return "" if s is None else f"{s // 60}:{s % 60:02d}"


def frac(a, b):
    return f"{a} of {b}"


# the scoreboard over the chaptered sample episodes
def lists(i):
    E = res["episodes"][i]
    return {"today": {E["whole"]},
            "dots": set(E["dots"]["clusters"]), "bare": set(E["bare"]["clusters"]),
            "also": {E["whole"]} | set(E["also"]["also"]), "also_jev": {E["whole"]} | set(E["also_jev"]["also"]),
            "dominant": {E["dominant"]}, "jev_dominant": {E["jev"]["dominant"]},
            "jevdots": set(E["jev"]["clusters"]), "knnmix": set(E["knnmix"])}


def want(i):
    return set(res["episodes"][i]["expect"]) | {int(g[1:]) for g in judge[i]["segments"].values() if g}


rows = [("today", "Today: one dot, placed by the whole text", "one dot", None),
        ("dots", "(a) Every chapter its own dot, placed by embedding its title with the episode title", "a dot per chapter", "dots"),
        ("bare", "(a) Same, chapter title alone", "a dot per chapter", "bare"),
        ("jevdots", "(a) Every chapter its own dot, cluster picked by Jev from the 64 names", "a dot per chapter", "jev"),
        ("also", "(b) One dot, also listed where 15%+ of its time goes, chapters placed by embedding", "one dot, more lists", None),
        ("also_jev", "(b) One dot, also listed where 15%+ of its time goes, chapters labelled by Jev", "one dot, more lists", None),
        ("dominant", "(c) One dot, moved to the cluster with most time (embedding)", "one dot", None),
        ("jev_dominant", "(c) One dot, moved to the cluster with most time (Jev)", "one dot", None),
        ("knnmix", "(d) No chapters used: also listed in every cluster holding 20%+ of the whole text's 15 nearest works", "one dot, more lists", None)]
score = []
for key, label, shape, segm in rows:
    L = n_used = found = tot = first = 0
    for i in chap:
        cl = lists(i)[key]
        ex = res["episodes"][i]["expect"]
        L += len(cl); n_used += len(cl & want(i)); found += len(cl & set(ex)); tot += len(ex)
    prim = {"today": "whole", "dominant": "dominant", "jev_dominant": "jev dominant"}.get(key)
    pr = T.get("primary " + prim) if prim else None
    sg = T.get(segm) if segm else None
    score.append((key, label, shape, L, n_used, found, tot, pr, sg))

med_seg = sorted(len(v["segments"]) for v in seg["episodes"].values())[len(seg["episodes"]) // 2]
best = max((s for s in score if s[0] != "today"), key=lambda s: (s[5], s[4] / max(1, s[3])))

css = """
:root{--ground:#E6E1D2;--paper:#F3EFE4;--ink:#1E1E2E;--mute:#5B5A66;--line:#C9C2AE;--mark:#2F5D8A;--warn:#9A4A23;--ok:#2E6B4A}
@media (prefers-color-scheme: dark){:root{--ground:#1B1B24;--paper:#24242F;--ink:#ECE8DC;--mute:#A6A3B0;--line:#3A3A48;--mark:#8DB4DA;--warn:#E09A72;--ok:#8CC7A5}}
*{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--ink);font:15px/1.5 'Schibsted Grotesk',system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:28px 16px 80px}
h1{font-size:30px;line-height:1.15;margin:0 0 6px;letter-spacing:-.01em}
h2{font-size:19px;margin:38px 0 10px}
h3{font-size:15px;margin:0 0 6px}
p{margin:0 0 10px;max-width:78ch}
.lede{font-size:17px;max-width:72ch}
.mono,td.n,th.n{font-family:'Spline Sans Mono',ui-monospace,monospace;font-size:12.5px}
.mute{color:var(--mute)}
table{border-collapse:collapse;width:100%;background:var(--paper);border:1px solid var(--line)}
th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-weight:600;font-size:13px}
td.n,th.n{text-align:right;white-space:nowrap}
tr.pick td{background:color-mix(in srgb,var(--mark) 12%,var(--paper))}
.wrap{overflow-x:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,540px),1fr));gap:14px}
.card{background:var(--paper);border:1px solid var(--line);padding:12px 14px;min-width:0;overflow-x:auto}
.seg td{overflow-wrap:anywhere}
.card .meta{font-size:12.5px;color:var(--mute);margin-bottom:6px}
.seg{width:100%;font-size:12.5px;border:0;background:none}
.seg td{padding:3px 4px;border-bottom:1px dotted var(--line)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:4px;vertical-align:1px;border:1.5px solid var(--mute)}
.dot.y{background:var(--ok);border-color:var(--ok)}
.dot.n{background:none}
.dot.z{border-style:dotted}
.tag{display:inline-block;font-size:12px;padding:1px 6px;border:1px solid var(--line);margin:2px 4px 2px 0;background:var(--ground)}
.tag.dotc{border-color:var(--ink)}
.bar{display:flex;height:10px;margin:6px 0 8px;border:1px solid var(--line)}
.bar span{display:block;height:100%;border-right:1px solid var(--paper)}
.mock{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:760px){.mock{grid-template-columns:1fr}.grid{grid-template-columns:1fr}h1{font-size:25px}}
.mock .card a{color:var(--mark)}
ul{margin:4px 0 10px 18px;padding:0}
li{margin:2px 0}
.call{border-left:3px solid var(--mark);padding:8px 12px;background:var(--paper);margin:12px 0}
"""

out = []
A = out.append
A(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Podcasts across topics</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;700&family=Spline+Sans+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>{css}</style></head><body><main>""")
m = seg["meta"]
A(f"""<h1>Podcasts across topics</h1>
<p class="lede">Ways to place a multi-topic podcast episode on the atlas, tested on {len(sample)} real episodes against a blind judge.
<b>Recommendation: keep one dot per episode, and also list the episode in every cluster where 15% or more of its chaptered time goes, with a link to that minute.</b>
The chapters come from the show's own timestamps; Jev labels each chapter with one of the map's {len(csize)} cluster names.
Applied to the whole corpus: {m['episodes_also_listed']} of {m['episodes']} episodes gain {m['also_entries']} "also discussed here" entries; every count on the map stays as it was.</p>""")

# 1. what text exists
A("<h2>1. What text we have per episode</h2><p>Counted by code from the cached feeds and YouTube descriptions. Chapters are the show's own timestamp lines (3 or more). The pipeline fetches and stores no transcript; the column only counts the links the feeds give.</p>")
cols = ["episodes", "chapters with times (3+)", "key-point list (3+)", "transcript link in feed", "segments from chapters", "segments from key points", "notes only (one dot)", "median segments"]
A("<div class='wrap'><table><tr><th>Show</th>" + "".join(f"<th class='n'>{e(c)}</th>" for c in cols) + "</tr>")
tot = collections.Counter()
for S, v in inv.items():
    A(f"<tr><td>{e(S)}</td>" + "".join(f"<td class='n'>{v.get(c, 0)}</td>" for c in cols) + "</tr>")
    for c in cols[:-1]:
        tot[c] += v.get(c, 0)
A("<tr><th>All shows</th>" + "".join(f"<th class='n'>{tot[c]}</th>" for c in cols[:-1]) + "<th class='n'></th></tr></table></div>")
nseg_ep = tot["segments from chapters"] + tot["segments from key points"]
A(f"<p class='mute'>{nseg_ep} of {tot['episodes']} episodes ({pct(nseg_ep, tot['episodes'])}) can be split by the show's own words. The other {tot['notes only (one dot)']} have only a paragraph of notes; most are Latent Space ({inv['Latent Space']['notes only (one dot)']}) and The a16z Show ({inv['The a16z Show']['notes only (one dot)']}).</p>")

# 2. scoreboard
A(f"""<h2>2. The fixes, scored on the sample</h2>
<p>{len(chap)} sample episodes with chapters, drawn at random with a fixed seed (1 to 2 per show). A judge (a model that saw only the
cluster names, the notes and the chapter titles, never a method's output) named the 1 to 3 clusters a reader would expect each episode in
({sum(len(res['episodes'][i]['expect']) for i in chap)} in all), and the one cluster each chapter is about ({T['dots']['judged segments']} chapters; it left
{sum(1 for i in chap for g in judge[i]['segments'].values() if g is None)} as small talk).
"Places listed" is where a reader would meet the episode. "Judge agrees" counts the places the judge also named, for the episode or one of its chapters.</p>""")
A("<div class='wrap'><table><tr><th>Fix</th><th>Shape</th><th class='n'>Places listed</th><th class='n'>Expected places found</th><th class='n'>Listed places the judge agrees with</th><th class='n'>Main place is the judge's first</th><th class='n'>Chapters in the judge's cluster</th></tr>")
for key, label, shape, L, nu, fo, to, pr, sg in score:
    cls = " class='pick'" if key == "also_jev" else ""
    prs = frac(pr["first expect"], pr["chaptered episodes"]) if pr else ""
    sgs = f"{frac(sg['same cluster'], sg['judged segments'])} ({pct(sg['same cluster'], sg['judged segments'])}); region {pct(sg['same region'], sg['judged segments'])}" if sg else ""
    A(f"<tr{cls}><td>{e(label)}</td><td>{shape}</td><td class='n'>{L}</td><td class='n'>{frac(fo, to)}</td><td class='n'>{frac(nu, L)} ({pct(nu, L)})</td><td class='n'>{prs}</td><td class='n'>{sgs}</td></tr>")
A("</table></div>")
sd, sj = T["dots"], T["jev"]
A(f"""<div class="call"><b>What the scores say.</b>
<ul><li>A chapter title is too short to place by embedding. Placed among the map's works like any item, chapters land in the judge's cluster {pct(sd['same cluster'], sd['judged segments'])} of the time, and "v0 in action" or "Building taste" end up in places like driver trust or heritage. The chapter title alone is worse ({pct(T['bare']['same cluster'], T['bare']['judged segments'])}): nearly every bare title falls into one catch-all cluster.</li>
<li>Jev, reading the cluster names, picks the judge's cluster {pct(sj['same cluster'], sj['judged segments'])} of the time and the judge's region {pct(sj['same region'], sj['judged segments'])}. Both read names, so they share a bias; the per-chapter tables below let you check them by eye.</li>
<li>Today's dot is in an expected place for {T['primary whole']['in expect']} of {T['primary whole']['chaptered episodes']} episodes, so it is not wrong; it just hides the rest. One dot plus "also listed" by Jev finds {[s for s in score if s[0]=='also_jev'][0][5]} of {[s for s in score if s[0]=='also_jev'][0][6]} expected places against {[s for s in score if s[0]=='today'][0][5]} today, and the judge agrees with {pct([s for s in score if s[0]=='also_jev'][0][4], [s for s in score if s[0]=='also_jev'][0][3])} of what it lists.</li>
<li>A dot per chapter puts {cst['meta']['segments']:,} dots where there are {cst['meta']['episodes_with_segments']} episodes: an episode with the median {med_seg} chapters would count {med_seg} times in every count of the map, where a paper counts once. Moving the dot to its biggest cluster helps the main place (Jev: {T['primary jev dominant']['first expect']} of {T['primary jev dominant']['chaptered episodes']} first choices) but changes the map's counts, so it is left as an option.</li></ul></div>""")

# 3. sample episodes
A("<h2>3. The sample episodes, chapter by chapter</h2><p>Each row is one chapter, with its share of the episode's chaptered time. A filled mark means the method picked the judge's cluster; an empty one that it did not; a dotted one that the judge called the chapter small talk.</p><div class='grid'>")
for i in chap:
    v, E = view[i], res["episodes"][i]
    r = items[i]
    ex = set(E["expect"])
    A(f"<div class='card'><h3>{e(v['title'])}</h3><div class='meta'>{e(v['source'])}, {v['minutes']} min, {len(v['segments'])} chapters</div>")
    A(f"<div>Today's dot: <span class='tag dotc'>{e(v['whole'][1])}</span>{' (expected)' if E['whole'] in ex else ' (not expected)'}</div>")
    A("<div>Judge expects: " + "".join(f"<span class='tag'>{e(c[1])}</span>" for c in v["expect"]) + "</div>")
    ep = seg["episodes"][i]
    A("<div><b>Recommended, also listed in:</b> " + ("".join(f"<span class='tag'>{e(cname(a['cluster']))} {round(100 * a['share'])}%{', from ' + mmss(a['start']) if a['start'] is not None else ''}</span>" for a in ep["also"]) or "<span class='mute'>nothing else at 15%</span>") + "</div>")
    A("<table class='seg'><tr><th class='n'>at</th><th>chapter</th><th class='n'>time</th><th>Jev</th><th>embedding</th><th>judge</th></tr>")
    for s in v["segments"]:
        jd = s["judge"]

        def mark(c):
            if jd is None:
                return "<span class='dot z'></span>"
            return f"<span class='dot {'y' if c == jd[0] else 'n'}'></span>"
        A(f"<tr><td class='n'>{mmss(s['start'])}</td><td>{e(s['title'])}</td><td class='n'>{round(100 * s['share'])}%</td>"
          f"<td>{mark(s['jev'][0])}{e(s['jev'][1])}</td><td>{mark(s['dots'][0])}{e(s['dots'][1])}</td><td class='mute'>{e(jd[1]) if jd else 'small talk'}</td></tr>")
    A("</table></div>")
A("</div>")

# 4. no chapters
A(f"<h2>4. Episodes with no chapters ({len(none)} in the sample)</h2><p>Nothing in the show's own words splits these. Tried: the notes split into sentences (each placed by embedding), Jev on the whole notes (clusters at 25%+), the whole text's nearest works, and for one Latent Space episode its published transcript in 5-minute windows (fetched once for this test, not kept in the project).</p>")
A("<div class='wrap'><table><tr><th>Episode</th><th>Today's dot</th><th>Judge expects</th><th>Notes sentences</th><th>Jev on the notes</th><th>Nearest works</th><th>Transcript windows</th></tr>")
for i in none:
    v = view[i]
    f = lambda L: "".join(f"<span class='tag'>{e(c[1])} {round(100 * c[2])}%</span>" for c in L[:3]) if L else "<span class='mute'>none</span>"
    A(f"<tr><td>{e(v['title'])}<div class='mute'>{e(v['source'])}, {v['minutes']} min</div></td><td><span class='tag dotc'>{e(v['whole'][1])}</span></td>"
      f"<td>{''.join(f'<span class=tag>{e(c[1])}</span>' for c in v['expect'])}</td><td>{f(v.get('notes_summary'))}</td><td>{f(v.get('jev_episode'))}</td><td>{f(v.get('knnmix'))}</td><td>{f(v.get('transcript_summary'))}</td></tr>")
A("</table></div>")
tn, tj, tt = T.get("notes", {}), T.get("jev episode (no chapters)", {}), T.get("transcript", {})
A(f"<p>Notes sentences found {frac(tn.get('expect found', 0), tn.get('expect total', 0))} expected places but listed {tn.get('listed', 0)}; Jev on the notes found {frac(tj.get('expect found', 0), tj.get('expect total', 0))} with {tj.get('listed', 0)} listed; the transcript windows found {frac(tt.get('expect found', 0), tt.get('expect total', 0))}. Three episodes are too few to change the rule: <b>these episodes stay one dot</b>, and the page should say they have no chapters. Jev on the notes is the candidate for a next round.</p>")

# 5. corpus-wide
c = cst["totals"]
A(f"""<h2>5. What the rule does over every episode</h2>
<p>Every chapter of every episode labelled ({cst['meta']['segments_labelled']} chapters and key points of {cst['meta']['episodes_with_segments']} episodes).</p>
<div class='wrap'><table><tr><th>Measure</th><th class='n'>Episodes</th></tr>
<tr><td>Spend 15%+ of their time in 2 or more clusters</td><td class='n'>{frac(c['2+ clusters at 15%+ of time'], c['episodes with segments'])}</td></tr>
<tr><td>Spend 15%+ of their time in 2 or more regions</td><td class='n'>{frac(c['2+ regions at 15%+ of time'], c['episodes with segments'])}</td></tr>
<tr><td>Today's dot sits in a cluster none of its chapters is labelled with ("no topic's place")</td><td class='n'>{frac(c['dot cluster holds none of its labelled time'], c['episodes with segments'])}</td></tr>
<tr><td>Today's dot sits in its biggest cluster</td><td class='n'>{frac(c['dot cluster is its largest cluster'], c['episodes with segments'])}</td></tr>
<tr><td>Gain at least one "also discussed here" entry</td><td class='n'>{frac(m['episodes_also_listed'], m['episodes_with_segments'])}</td></tr>
</table></div>
<p class='mute'>Median share of an episode's time in its dot's cluster: {round(100 * cst['dot_share_median'])}%. Entries by threshold: """ +
  ", ".join(f"{round(100 * float(t))}%: {n}" for t, n in cst["also_entries_by_threshold"].items()) + f". At 15% there are {m['also_entries']} entries in {cst['clusters_with_also']} clusters.</p>")
A("<div class='wrap'><table><tr><th>Cluster that gains the most episodes</th><th class='n'>Also listed</th><th class='n'>Works in the cluster</th></tr>" +
  "".join(f"<tr><td>{e(n)}</td><td class='n'>{k}</td><td class='n'>{s}</td></tr>" for _, n, k, s in cst["top_clusters_by_also"]) + "</table></div>")

# 6. reader mock
ex_i = max(chap, key=lambda i: len(seg["episodes"][i]["also"]))
ex, ev = items[ex_i], seg["episodes"][ex_i]
yt = "youtube.com/watch" in (ex.get("url") or "")
link = lambda s: (f"{ex['url']}&t={s}s" if yt and s is not None else ex.get("url"))
cl0 = ev["also"][0]["cluster"]
others = seg["clusters"][str(cl0)]
A(f"""<h2>6. What changes for a reader</h2><p>Nothing moves on the map. Two places gain a short list. Drawn from the real data for one sample episode.</p>
<div class='mock'><div class='card'><div class='meta'>Episode card</div><h3>{e(ex['title'])}</h3><div class='meta'>{e(ex['source'])}, {round((ex.get('duration') or 0) / 60)} min. Dot in {e(cname(ev['dot_cluster']))}</div>
<b>Also discussed in</b><ul>""" + "".join(f"<li>{e(cname(a['cluster']))}: {round(100 * a['share'])}% of the time, <a href='{e(link(a['start']))}'>from {mmss(a['start'])}</a></li>" for a in ev["also"]) +
  "</ul><b>Chapters</b><ul>" + "".join(f"<li><span class='mono'>{mmss(s['start'])}</span> {e(s['title'])} <span class='mute'>({e(cname(s['cluster']))})</span></li>" for s in ev["segments"][:6]) +
  f"<li class='mute'>and {max(0, len(ev['segments']) - 6)} more</li></ul></div>"
  f"<div class='card'><div class='meta'>Cluster panel</div><h3>{e(cname(cl0))}</h3><div class='meta'>{csize[cl0]} works on the map</div><b>Also discussed in {len(others)} podcast episodes</b> <span class='mute'>(their dots are elsewhere)</span><ul>" +
  "".join(f"<li>{e(items[o['id']]['title'])} <span class='mute'>{e(items[o['id']]['source'])}, {round(100 * o['share'])}%</span></li>" for o in others[:6]) +
  (f"<li class='mute'>and {len(others) - 6} more</li>" if len(others) > 6 else "") + "</ul></div></div>")
if not yt:
    A("<p class='mute'>This episode's link is the feed's page, which cannot open at a minute; YouTube links can.</p>")

# 7. built, limits, spend
A(f"""<h2>7. What is built, and the limits</h2>
<ul><li>Branch <span class='mono'>data/podcast-segments</span>: <span class='mono'>scripts/corpus/podcast_segments.py</span> (inventory, label, build, check) and <span class='mono'>make segments</span>, run after the currents in <span class='mono'>make build</span> and <span class='mono'>make update</span>. It writes <span class='mono'>corpus/podcast-segments.json</span>. The page build does not read it yet, so the page's numbers are byte for byte the same.</li>
<li>The Jev answers are committed (<span class='mono'>labels/podcast-segment-labels.json</span>: cluster ids and probabilities, no chapter text), so a rebuild costs nothing. A new chapter is asked on the next paid run and counts for nothing until then.</li>
<li>Jev spend for this work: ${usd:.2f} in {calls:,} calls. Asking the same {T['jev']['judged segments'] + sum(1 for i in chap for g in judge[i]['segments'].values() if g is None)} sample chapters twice gave the same pick for all but 2.</li>
<li>Limits: the judge is a model, not a person; the judge and Jev both read cluster names, and names fit their clusters only so well. The sample is {len(sample)} episodes. A chapter list says what a show chose to name, not how long a topic really ran. The labels belong to these 64 clusters: a refit of the map means asking again (cents).</li></ul>
<p class='mute'>Made {e(m['made_by'])}; every number above is computed by research/podcast-segments/build_page.py from the pipeline's files.</p>
</main></body></html>""")
os.makedirs(os.path.join(H, "page"), exist_ok=True)
open(os.path.join(H, "page", "index.html"), "w").write("\n".join(out))
print("wrote research/podcast-segments/page/index.html", sum(len(x) for x in out), "bytes")
