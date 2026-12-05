"""Writes index.html: the fresh first screen, the designs compared, the reader panel, the pair rule (5 Dec 2026).
The built start's text comes from atlas-v4/picks.v1.json; the round-1 designs are the exact text the panel read."""
import json, pathlib, html
HERE = pathlib.Path(__file__).parent
PK = json.loads((HERE / "../../atlas-v4/picks.v1.json").read_text())
F = PK["fresh"]
e = html.escape
MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
mn = lambda m: MON[int(m[5:]) - 1] + " " + m[:4]
def clip(t, n):
    import re
    if len(t) <= n: return t
    cut = t[:n]; sp = cut.rfind(" ")
    return re.sub(r"[\s,.:;!?-]+$", "", cut[:sp] if sp > n * 0.6 else cut) + "…"
def a(url, text): return f'<a href="{e(url)}" target="_blank" rel="noopener">{e(text)}</a>'

def built_rows(pairs, show):
    out = []
    for k, p in enumerate(pairs):
        n, t = p["now"], p["then"]
        out.append(f'<li class="echo{" more" if k >= show else ""}"><div class="now">{a(n["url"], clip(n["title"], 52))} <span class="why">{e(n["what"])}, {e(n["month"])}</span></div>'
                   f'<div class="then {p["dir"]}"><span class="lead">{e(t["lead"])}</span> {a(t["url"], clip(t["title"], 42))} <span class="why">{e(t["what"])}</span>'
                   f'<span class="score">cosine {p["cos"]:.3f} full text, {p["tcos"]:.3f} titles</span></div></li>')
    return "".join(out)

built = (f'<div class="screen"><p class="kick">ECHOES, {mn(F["from"])[:3].upper()} TO {mn(F["to"]).upper()}</p>'
         '<p class="lede">New works beside the nearest older work by text from the other side.</p>'
         f'<ol class="echoes">{built_rows(F["pairs"], F["rule"]["SHOW"])}</ol>'
         f'<p class="foot"><span class="btn">{len(F["pairs"]) - F["rule"]["SHOW"]} more</span> Paired by text, not by hand; data from {mn(F["start"])}.</p></div>')

R1 = {
 "W": ("Three findings (the start Peter rejected)", "All time", [
   ("Where research and builders meet (49 to 51% research)", "Video and animation · Voice agents, speech and audio · Social media platforms and creators", ("A Text-Native Interface for Generative Video Authoring", "https://doi.org/10.1145/3830398.3830715", "4 citations, UIST 2026")),
   ("Where builders lead (1 to 4% research)", "Claude Code, Codex and agent products · GPUs, chips and fast inference · Open models and LLM inference", ("Claude Fable 5", "https://news.ycombinator.com/item?id=48463808", "2,626 points on Hacker News")),
   ("Where research leads (92 to 94% research)", "EEG, brain-computer interfaces and emotion · Accessibility and assistive technology · AI companions and relationships", ("Anticipation Before Action: EEG-Based Implicit Intent Detection for Ad…", "https://doi.org/10.1145/3772318.3790523", "8 citations, CHI 2026"))]),
 "X": ("Who got there first (pairs, first cut)", "Sep to Nov 2026", [
   ("All AI-generated code should be Open Source", "https://news.ycombinator.com/item?id=50507303", "Hacker News, 1,293 points, Nov 2026", "16 months earlier, DIS 2025:", "Copyrighting Generative AI Co-Creations", "https://doi.org/10.1145/3715336.3735683"),
   ("Show HN: Subvocal – Talk to your computer without making noise", "https://news.ycombinator.com/item?id=50340088", "Hacker News, 849 points, Nov 2026", "8 months earlier, CHI 2026:", "NasoVoce: A Nose-Mounted Low-Audibility Speech Interface for Always-Available Speech Interaction", "https://doi.org/10.1145/3772318.3791397"),
   ("Lea: An Agent Backbone for Mathematician-Controlled Formalization in Lean", "https://arxiv.org/abs/2611.08849", "arXiv, Nov 2026", "8 months earlier, Hacker News, 783 points:", "Leanstral: Open-source agent for trustworthy coding and formal proof engineering", "https://news.ycombinator.com/item?id=47404796"),
   ("Project Progress Desk: Know Where All Your Claude Code and Codex Projects Stand at a Glance", "https://arxiv.org/abs/2611.13287", "arXiv, Nov 2026", "10 months earlier, Hacker News, 521 points:", "Claude Code's new hidden feature: Swarms", "https://news.ycombinator.com/item?id=46743908")]),
 "Y": ("Rising since September (spots)", "Sep to Nov 2026 against the year before", [
   ("decision models", "near Model training, evals, reasoning and trust: 8 works, the year before predicts 0", "I built non-autoregressive decision models with RL a year ago", "https://news.ycombinator.com/item?id=49765348", "Hacker News, 1,363 points"),
   ("vibrations", "near XR, sensing, accessibility, music and video: 8 works, the year before predicts 0.9", "Electrotactile Improves Thermal Referral", "https://doi.org/10.1145/3830398.3830581", "UIST 2026"),
   ("software factory", "near AI coding and software engineering: 8 works, the year before predicts 1.3", "All Code Is Slop (Except Mine)", "https://www.youtube.com/watch?v=O_zcc6Xl12g", "AI Engineer CODE 2026, 2M views"),
   ("mathematics", "near Learning, teaching and children: 9 works, the year before predicts 2.1", "A misalignment of AI in mathematics", "https://news.ycombinator.com/item?id=49662371", "Hacker News, 1,242 points")]),
 "Z": ("Just landed (November 2026)", "Nov 2026", [
   ("Jensen Huang resigns", "https://news.ycombinator.com/item?id=50467087", "Hacker News, 4,060 points, top 1% of 4,696", "Compute markets, ERP and supply chains"),
   ("Astra can read and write weights to improve Qwen", "https://news.ycombinator.com/item?id=50341174", "Hacker News, 2,971 points", "LLM reasoning, judges and post-training"),
   ("All Code Is Slop (Except Mine)", "https://www.youtube.com/watch?v=O_zcc6Xl12g", "AI Engineer CODE 2026, 2M views", "Coding agents, IDEs and code generation"),
   ("Steerable Chatbots: Exploring Direct Manipulation Interfaces for LLM Personalization via Activation Steering", "https://doi.org/10.1145/3830398.3830533", "UIST 2026, 24 citations, top 1% of 251", "LLM reasoning, judges and post-training"),
   ("The 2026 Software Factory Standard", "https://www.youtube.com/watch?v=LL0YmIyBKSU", "Latent Space, 113k views", "Coding agents and software teams")]),
}
def r1_body(k):
    t, win, rows = R1[k]
    if k == "W":
        return "".join(f'<div class="item"><b>{e(h)}</b><div class="places">{e(pl)}</div><div>Top pick: {a(u, ti)} <span class="why">{e(w)}</span></div></div>' for h, pl, (ti, u, w) in rows)
    if k == "X":
        return "".join(f'<div class="item">{a(u, ti)} <span class="why">{e(w)}</span><div class="then">{e(l)} {a(u2, t2)}</div></div>' for ti, u, w, l, t2, u2 in rows)
    if k == "Y":
        return "".join(f'<div class="item"><b>{e(ph)}</b> <span class="why">{e(n)}</span><div>Top: {a(u, ti)} <span class="why">{e(w)}</span></div></div>' for ph, n, ti, u, w in rows)
    return "".join(f'<div class="item">{a(u, ti)} <span class="why">{e(w)}. In: {e(pl)}</span></div>' for ti, u, w, pl in rows)

VERD = {  # round 1: (rank, curated, recent, the persona's own words, shortened)
 "W": [("HN regular", 4, 2, 2, "A stat, not a finding. I read the Claude Fable 5 thread months ago."), ("HCI academic", 2, 3, 2, "A share of volume is not priority. 4 or 8 citations is not a pick."), ("Founder", 4, 3, 2, "Could have been written a year ago.")],
 "X": [("HN regular", 1, 4, 4, "The only one that shows me something I could not get from the front page. Title overclaims."), ("HCI academic", 1, 4, 4, "This month's HN hit has a peer-reviewed near twin. But 'first' is wrong; pair 4 is weak."), ("Founder", 1, 4, 5, "Tells me something competitors have not read. Pair 1 looks wrong.")],
 "Y": [("HN regular", 3, 2, 4, "A real idea buried under numbers I do not trust. 8 against 0 is small-n noise."), ("HCI academic", 4, 2, 4, "'vibrations' smells like the UIST calendar."), ("Founder", 2, 3, 4, "Points at movement but makes me work for it.")],
 "Z": [("HN regular", 2, 3, 5, "Competent but stale to a daily reader. Jensen Huang is news everyone saw."), ("HCI academic", 3, 2, 5, "A leaderboard. Points, views and citations are not comparable."), ("Founder", 3, 2, 5, "Fast, but duplicates Hacker News.")],
}
def verd(k):
    return "".join(f'<tr><td>{e(p)}</td><td class="n">{r}</td><td class="n">{c}</td><td class="n">{rc}</td><td class="q">{e(q)}</td></tr>' for p, r, c, rc, q in VERD[k])

cols = "".join(f'<section class="col{" win" if k == "X" else ""}"><p class="tag">{k}{" · picked" if k == "X" else ""}{" · rejected" if k == "W" else ""}</p><h3>{e(R1[k][0])}</h3><p class="win-l">{e(R1[k][1])}</p>{r1_body(k)}'
               f'<table class="v"><tr><th>Reader</th><th>Rank</th><th>Curated</th><th>Recent</th><th></th></tr>{verd(k)}</table></section>' for k in "WXYZ")

RULES = [("Cosine in the map's text space (full text)", "1 1 1", "2 1 2"),
         ("Cosine plus its gap to the next candidate", "1 2 2", "2 2 0"),
         ("The gap to the next candidate alone", "1 2 2", "2 0 2"),
         ("How far above its 50 nearest it stands (z)", "1 2 1", "2 0 0"),
         ("Cosine, with a gap of 0.05 or more", "1 1 2", "2 1 2"),
         ("Two text spaces agree: full text and titles (built)", "2 2 2", "2 2 2")]
rules = "".join(f'<tr{" class=built" if "built" in r else ""}><td>{e(r)}</td><td class="n mono">{x}</td><td class="n mono">{y}</td></tr>' for r, x, y in RULES)

page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fresh first screen</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;600;700&family=Spline+Sans+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {{ --bg: #FBFAF7; --ink: #16151A; --ink2: #4A4852; --muted: #7C7A84; --rule: #DAD7CF; --card: #FFFFFF; --res: #8839EF; --bld: #E2580A; --hi: #F3EEDF; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg: #15141A; --ink: #EEEDF2; --ink2: #C4C2CC; --muted: #8E8C96; --rule: #34323C; --card: #1D1C23; --hi: #2A2733; }} }}
:root[data-theme="dark"] {{ --bg: #15141A; --ink: #EEEDF2; --ink2: #C4C2CC; --muted: #8E8C96; --rule: #34323C; --card: #1D1C23; --hi: #2A2733; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.5 "Schibsted Grotesk", system-ui, sans-serif; }}
main {{ max-width: 1320px; margin: 0 auto; padding: 28px 16px 60px; }}
h1 {{ font-size: 30px; line-height: 1.15; margin: 0 0 8px; letter-spacing: -.01em; }}
h2 {{ font-size: 19px; margin: 40px 0 10px; }}
h3 {{ font-size: 15px; margin: 2px 0 2px; }}
p {{ margin: 0 0 10px; max-width: 72ch; }}
a {{ color: var(--ink); text-decoration: underline; text-decoration-color: color-mix(in oklab, var(--ink) 35%, transparent); text-underline-offset: 3px; }}
.mono, .kick, .tag, .score, .btn {{ font-family: "Spline Sans Mono", ui-monospace, monospace; }}
.lead-p {{ font-size: 17px; color: var(--ink2); }}
.top {{ display: grid; grid-template-columns: minmax(0, 380px) minmax(0, 1fr); gap: 28px; align-items: start; margin-top: 18px; }}
.screen {{ background: var(--card); border: 1.5px solid var(--ink); box-shadow: 3px 3px 0 var(--ink); padding: 14px 16px; }}
.kick {{ font-size: 11px; letter-spacing: .06em; color: var(--muted); margin: 0 0 4px; }}
.lede {{ font-size: 12.5px; color: var(--ink2); margin: 0 0 8px; }}
.echoes {{ list-style: none; margin: 0; padding: 0; display: grid; gap: 11px; font-size: 12.5px; line-height: 1.4; }}
.echo .now a {{ font-size: 13.5px; font-weight: 500; }}
.echo .then {{ padding-left: 10px; border-left: 2px solid var(--rule); margin-top: 3px; }}
.echo .then.lag {{ border-left-color: var(--bld); }} .echo .then.echo {{ border-left-color: var(--res); }}
.echo.more {{ opacity: .55; }}
.why {{ color: var(--muted); }}
.lead {{ color: var(--ink2); }}
.score {{ display: block; font-size: 10.5px; color: var(--muted); }}
.foot {{ font-size: 12px; color: var(--muted); margin: 10px 0 0; }}
.btn {{ font-size: 11px; border: 1.5px solid var(--ink); padding: 1px 6px; margin-right: 6px; color: var(--ink); }}
.facts {{ display: grid; gap: 10px; }}
.facts div {{ border-top: 1px solid var(--rule); padding-top: 8px; }}
.cols {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }}
.col {{ background: var(--card); border: 1px solid var(--rule); padding: 12px; font-size: 13px; }}
.col.win {{ border: 1.5px solid var(--ink); box-shadow: 3px 3px 0 var(--ink); }}
.tag {{ font-size: 11px; color: var(--muted); margin: 0; }}
.win-l {{ font-size: 12px; color: var(--muted); margin-bottom: 8px; }}
.item {{ border-top: 1px solid var(--rule); padding: 7px 0; }}
.item .then {{ padding-left: 8px; border-left: 2px solid var(--rule); margin-top: 3px; }}
.places {{ color: var(--ink2); }}
table {{ border-collapse: collapse; width: 100%; }}
.v {{ margin-top: 10px; font-size: 12px; }}
.v th {{ text-align: left; font-weight: 500; color: var(--muted); font-size: 11px; border-bottom: 1px solid var(--rule); padding: 3px 4px 3px 0; }}
.v td {{ border-bottom: 1px solid var(--rule); padding: 4px 4px 4px 0; vertical-align: top; }}
.v td.q {{ color: var(--ink2); }}
.n {{ text-align: center; }}
.rules {{ max-width: 760px; font-size: 14px; }}
.rules th, .rules td {{ border-bottom: 1px solid var(--rule); padding: 6px 8px 6px 0; text-align: left; }}
.rules tr.built td {{ background: var(--hi); font-weight: 600; }}
.r2 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }}
.r2 div {{ background: var(--card); border: 1px solid var(--rule); padding: 12px; font-size: 14px; }}
ul.plain {{ padding-left: 18px; max-width: 80ch; }}
@media (max-width: 1100px) {{ .cols {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 760px) {{ .top, .cols, .r2 {{ grid-template-columns: minmax(0, 1fr); }} h1 {{ font-size: 24px; }} }}
</style></head><body><main>
<p class="kick">DISCOURSE ATLAS · V4 FIRST SCREEN · 5 DEC 2026</p>
<h1>Fresh first screen</h1>
<p class="lead-p">The map now opens on <b>Echoes</b>: three works from the last three months, each beside the nearest older work by text from the other side (research or Builders). In both reader rounds it beat the findings start.</p>
<div class="top">
  <div>{built}<p class="foot">As built on branch advisor/fresh-entry. The faded rows sit behind “5 more”. The scores show on hover in the map. <a href="../fresh-entry-map/">Open the map with it</a></p></div>
  <div class="facts">
    <div><b>Why this one.</b> Three reader personas (an HN regular, an HCI academic, a founder) read four first screens with their real links. All three ranked the pairs first. The HN reader: “the only one that shows me something I could not get from the front page”.</div>
    <div><b>What changed after the panel.</b> No priority claim (“who got there first” became “months earlier”), preprints labelled, the data's start said, and a stricter pair rule. Loose pairs were the one complaint all three made.</div>
    <div><b>The pair rule.</b> A recent work's nearest older work on the other side, if two text models agree: the map's full-text space (cosine 0.5 or more) and a second model on titles (0.35 or more). Ranked by the sum, each work once. Every number and link comes from the data, by code.</div>
    <div><b>Open.</b> The judges are model personas, not people. The pairs are nearness of text, not lineage. The title model lacks works added after 2 Dec, so new podcast episodes cannot pair yet.</div>
  </div>
</div>

<h2>Round 1: four first screens, as each read today</h2>
<p>The same day's data. Place names are a model's. Ranks are 1 (best) to 4; curated and recent are 1 to 5.</p>
<div class="cols">{cols}</div>

<h2>The pair rule, tested on blind labels</h2>
<p>A judge rated candidate pairs without seeing scores: 2 the same specific thing, 1 the same topic, 0 loose. The top three pairs each rule would show, in this window (Sep to Nov 2026) and a held-out one (Jun to Aug 2026):</p>
<table class="rules"><tr><th>Rule</th><th>Sep to Nov</th><th>Jun to Aug</th></tr>{rules}</table>
<p style="margin-top:10px">Labelled 2 pairs average 0.45 in the title model, 1s 0.28, 0s 0.23. Two models that read different text agree on pairs about the same thing.</p>

<h2>Round 2: the built version against the findings</h2>
<div class="r2">
<div><b>HN regular: clearly better.</b><br>“NEW shows me specific things with points and dates.” Curated 4, recent 4. Weakest: the robot arm pair, “both are robots”.</div>
<div><b>HCI academic: clearly better.</b><br>“NEW gives pairs I can check, with DOIs.” Curated 3, recent 4. Asked to lead with the tightest pair and drop same-topic ones.</div>
<div><b>Founder: slightly better.</b><br>“NEW gives me things to click.” Curated 3, recent 4. Wanted the loose pair out of the top three.</div>
</div>
<p style="margin-top:10px">All three named the same loose pair (a robot arm launch beside a teleoperation paper). The two-model rule above came from that: it drops that pair and puts the splat, loneliness and Lean pairs on top.</p>
</main></body></html>'''
(HERE / "index.html").write_text(page)
print("wrote", HERE / "index.html", len(page))
