"""Writes board 27 (search read by Jev: the compass) from research/jev-query/results.json and stats.json.
   python3 design/round-4/make_board27.py"""
import json, math, pathlib, html
ROOT = pathlib.Path(__file__).resolve().parents[2]
R = json.load(open(ROOT / "research/jev-query/results.json")); Q = {e["id"]: e for e in R["queries"]}
ST = json.load(open(ROOT / "research/jev-query/stats.json"))
OUT = ROOT / "design/round-2/canvas/project/27-jev-compass.dc.html"
e = html.escape
INK = "#1E1E2E"


def pmap(q):
    m = {t["term"]: t["p"] for t in q["terms"]}; m.update({t["term"]: t["p"] for t in q["sweep"]}); return m


q1 = Q["q01"]; c1 = q1["combined"]; P = pmap(q1)
W, H, cx, cy = 1100, 600, 550, 300
rings = [("same", c1["same_chips"], 270, 105, math.pi / 8), ("around", c1["around_chips"], 410, 185, 0.0), ("further", c1["sweep_new"], 505, 262, math.pi / 8)]
items = []
for kind, terms, rx, ry, off in rings:
    for i, t in enumerate(terms[:8]):
        a = off + i * 2 * math.pi / 8 - math.pi / 2
        p = P.get(t, [0, 0, 0]); val = p[2] if kind != "around" else p[1]
        fs = round(12 + 4 * val, 1) if kind != "further" else 12.5
        w = len(t) * fs * 0.56 + 52; h = fs * 1.3 + 10
        items.append(dict(kind=kind, t=t, val=val, fs=fs, w=w, h=h, x=cx + rx * math.cos(a), y=cy + ry * math.sin(a)))
items.append(dict(kind="centre", t="your query", w=120, h=34, x=cx, y=cy, fixed=True))
for _ in range(400):                      # push overlapping chips apart, mostly vertically, keep inside the panel
    moved = False
    for i, A in enumerate(items):
        for B in items[i + 1:]:
            ox = (A["w"] + B["w"]) / 2 + 6 - abs(A["x"] - B["x"]); oy = (A["h"] + B["h"]) / 2 + 4 - abs(A["y"] - B["y"])
            if ox > 0 and oy > 0:
                moved = True
                if oy < ox:
                    d = oy / 2 + 0.5; sgn = 1 if A["y"] >= B["y"] else -1
                    if not A.get("fixed"): A["y"] += sgn * d
                    if not B.get("fixed"): B["y"] -= sgn * d
                else:
                    d = ox / 2 + 0.5; sgn = 1 if A["x"] >= B["x"] else -1
                    if not A.get("fixed"): A["x"] += sgn * d
                    if not B.get("fixed"): B["x"] -= sgn * d
    for A in items:
        A["x"] = min(max(A["x"], A["w"] / 2 + 8), W - A["w"] / 2 - 8); A["y"] = min(max(A["y"], A["h"] / 2 + 8), H - A["h"] / 2 - 34)
    if not moved:
        break
chips = []
for it in items:
    if it["kind"] == "centre":
        continue
    st = {"same": f"background: #FFFFFF; border: 1.5px solid {INK}; box-shadow: 2px 2px 0 {INK}; font-weight: 600",
          "around": f"background: #FFFFFF; border: 1.5px solid {INK}",
          "further": "background: transparent; border: 1.5px dashed #9CA0B0; color: #4C4F69"}[it["kind"]]
    chips.append(f'<div style="position: absolute; left: {it["x"] / W * 100:.2f}%; top: {it["y"] / H * 100:.2f}%; transform: translate(-50%, -50%); white-space: nowrap; border-radius: 14px; padding: 3px 10px; font-size: {it["fs"]}px; {st}">{e(it["t"])} <span style="font-family: \'Spline Sans Mono\', monospace; font-size: 10px; font-weight: 400; color: #6C6F85">{it["val"]:.2f}</span></div>')
ellipses = "".join(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="#CCC4B0" stroke-width="1"></ellipse>' for _, _, rx, ry, _ in rings)

rd = q1["read"]
def rchip(label, p):
    on = p >= 0.8
    return (f'<span style="display: inline-flex; gap: 6px; align-items: center; border: 1.5px {"solid" if on else "dashed"} {INK}; border-radius: 14px; padding: 4px 11px; font-size: 13.5px; background: {"#F9E2AF" if on else "#FFFFFF"}">{e(label)} <span style="font-family: \'Spline Sans Mono\', monospace; font-size: 10.5px; color: #4C4F69">{p:.2f}</span></span>')
reading = (rchip("Explore", rd["intent"][0][1]) + rchip("Any time", rd["time"][0][1]) + rchip(rd["region"][0][0], rd["region"][0][1]) + rchip(rd["region"][1][0], rd["region"][1][1]))
hidden = ", ".join(f'<s>{e(h)}</s>' for h in c1["hidden"])
best = q1["rank"]["work_titles"]
bestrows = "".join(f'<div style="display: flex; gap: 10px; align-items: baseline; padding: 7px 0; border-top: 1px solid #CCD0DA"><span style="font-family: \'Spline Sans Mono\', monospace; font-size: 11px; color: #4C4F69; width: 34px">{p:.2f}</span><span style="font-size: 14px; line-height: 1.35">{e(best[w])}</span></div>' for w, p in q1["rank"]["work"])


def mini(q, title, before, after, chips_after, hidden_after):
    ca = "".join(f'<span style="border: 1.5px solid {INK}; border-radius: 12px; padding: 2px 8px; font-size: 12.5px; background: #FFFFFF">{e(c)}</span>' for c in chips_after)
    return f'''<div style="flex: 1 1 560px; border: 1.5px solid {INK}; background: #FFFFFF; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px">
      <div style="font-family: 'Spline Sans Mono', monospace; font-size: 11px; color: #4C4F69">{e(title)}</div>
      <div style="border: 1.5px solid {INK}; padding: 8px 12px; font-size: 17px">{e(q["q"])}</div>
      <div style="font-size: 14px; line-height: 1.5; color: #3B372F"><b>Without Jev:</b> {before}</div>
      <div style="font-size: 14px; line-height: 1.5; color: #3B372F"><b>With Jev:</b> {after}</div>
      <div style="display: flex; flex-wrap: wrap; gap: 6px">{ca}</div>
      <div style="font-size: 12.5px; color: #6C6F85">Hidden by Jev: {", ".join("<s>" + e(h) + "</s>" for h in hidden_after)}</div>
    </div>'''

q14, q08 = Q["q14"], Q["q08"]
m1 = mini(q14, "A TYPO", "the misspelt word sends the embedding to fabrication and CAD: 63% of the 50 nearest works.",
          f'reads it as prompt: region “{e(q14["read"]["region"][0][0])}” at {q14["read"]["region"][0][1]:.2f}, and hides the fabrication terms.',
          q14["combined"]["same_chips"][:6], q14["combined"]["hidden"][:6])
m2 = mini(q08, "A WHO QUESTION", "papers on coding agents lead the results.",
          f'intent “who” at {q08["read"]["intent"][0][1]:.2f} turns on the YC filter: ' + ", ".join(e(t.split(": ", 1)[1]) for t in q08["combined"]["top_works"][:5]) + ".",
          q08["combined"]["same_chips"][:6], q08["combined"]["hidden"][:5])

lat = ST["latency_all"]; cost = ST["cost_usd"]["total"]
page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Search, read by Jev</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
<link href="https://fonts.googleapis.com/css2?family=Spline+Sans+Mono:wght@400;500&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
</style>
</helmet>
<div style="background: #E6E1D2; color: {INK}; font-family: 'Schibsted Grotesk', system-ui, sans-serif; min-height: 100%">
<div style="max-width: 1440px; margin: 0 auto; box-sizing: border-box; padding: 36px 48px 56px; display: flex; flex-direction: column; gap: 20px">
  <div style="display: flex; flex-wrap: wrap; gap: 12px 40px; align-items: flex-end; justify-content: space-between; border-bottom: 1.5px solid {INK}; padding-bottom: 16px">
    <div style="display: flex; flex-direction: column; gap: 6px">
      <div style="font-family: 'Spline Sans Mono', monospace; font-size: 12px; letter-spacing: 0.08em">OPEN QUESTION 05 · A REAL TRIAL</div>
      <h1 style="margin: 0; font-weight: 400; font-size: 52px; line-height: 1.02; letter-spacing: -0.02em">Search, read by Jev: the compass</h1>
    </div>
    <p style="margin: 0; max-width: 580px; font-size: 15px; line-height: 1.5; color: #3B372F">Jev answers choice questions with probabilities. Here it reads the query and sorts the free side's candidate phrases into rings: same topic, around it, and further out. Real output for your query, from a trial of 30 queries: {ST["calls"]} calls, ${cost:.3f} in all, {lat["p50"]} ms a call at the median.</p>
  </div>

  <div style="display: flex; flex-direction: column; gap: 20px">
    <div style="border: 1.5px solid {INK}; background: #FFFFFF; box-shadow: 4px 4px 0 {INK}; display: flex; flex-direction: column">
      <div style="display: flex; align-items: center; gap: 12px; padding: 0 16px; min-height: 56px; border-bottom: 1.5px solid {INK}">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="{INK}" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><line x1="16.5" y1="16.5" x2="21" y2="21"></line></svg>
        <span style="font-size: 20px">{e(q1["q"])}</span>
      </div>
      <div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 10px 16px; border-bottom: 1.5px solid {INK}">
        <span style="font-size: 13px; font-weight: 600; margin-right: 4px">Jev reads it as</span>{reading}
        <span style="font-size: 12.5px; color: #6C6F85">solid: on (0.8 or more); dashed: offered, off</span>
      </div>
      <div style="position: relative; height: {H}px; background: #EEEAE0">
        <svg width="100%" height="100%" viewBox="0 0 {W} {H}" preserveAspectRatio="none" style="position: absolute; inset: 0" aria-hidden="true">{ellipses}</svg>
        <div style="position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); background: {INK}; color: #FFFFFF; border-radius: 16px; padding: 6px 14px; font-size: 14px">your query</div>
        {"".join(chips)}
        <div style="position: absolute; left: 14px; bottom: 10px; display: flex; gap: 14px; font-size: 12px; color: #3B372F">
          <span><b>Inner ring</b> same topic</span><span><b>Middle</b> around it</span><span><b>Outer, dashed</b> further: found by sweeping all 3,475 phrases</span>
        </div>
      </div>
      <div style="padding: 10px 16px; border-top: 1.5px solid {INK}; font-size: 13px; color: #3B372F">Hidden by Jev as unrelated, one click away: {hidden}. Click any chip to hop; the trail stays as a breadcrumb.</div>
    </div>
    <div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; align-items: start">
      <div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 14px 16px">
        <div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">Jev's best works, out of 30</div>
        {bestrows}
        <div style="font-size: 12.5px; color: #6C6F85; margin-top: 6px">A pick to pin, not a ranking: the median top probability across the trial was 0.45.</div>
      </div>
      <div style="border: 1.5px solid {INK}; background: #F9E2AF; padding: 14px 16px; font-size: 14px; line-height: 1.5">
        <div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">Where is “multiplayer”?</div>
        Not in the rings yet. On the free side “multiplayer agents” ranks 148th of 3,475 phrases, and only the nearest 80 went to Jev. Shown to Jev on its own, it rates it “around it” at 0.68. Fix: send the nearest 250.
      </div>
      <div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 14px 16px; font-size: 14px; line-height: 1.5">
        <div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">Speed and cost</div>
        Read, then rank: {ST["read_then_rank_ms_p50"]} ms at the median, about $0.0006 a query, $0.60 per 1,000. With the full sweep about $1.80 per 1,000. Fast enough on a pause in typing, not on every key; fuzzy matches show instantly before it.
      </div>
    </div>
  </div>

  <div style="display: flex; flex-wrap: wrap; gap: 20px">
{m1}
{m2}
  </div>

  <div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px">
    <div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 14px 16px; font-size: 14px; line-height: 1.5"><div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">Where Jev is weak</div>Yes or no per source made wrong hard filters on 4 of 30. “what hacker news thinks of claude code” switched on YC too. Rule: a source named in words wins over Jev. It is overconfident on ambiguous words and lacks product knowledge: it rated “lovable” unrelated to vibe coding.</div>
    <div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 14px 16px; font-size: 14px; line-height: 1.5"><div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">Needs your OK to go live</div>Either a small server that holds the key (fixed questions, a cache, a rate limit, a daily spend cap), or no server: precompute Jev's answers for all 3,475 phrases once, about $1.70. Nothing is built or deployed.</div>
  </div>
  <p style="margin: 0; font-size: 12.5px; line-height: 1.5; color: #5A5446">Trial of 3 Dec 2026, research/jev-query/ (notes.md, results.json, stats.json; Jev 1.14.0). Chip numbers are Jev's probabilities: same topic for the inner and outer rings, around it for the middle ring. Ring positions are layout only. Helped and hurt counts are Claude's judgement per query (verdicts.json). Board written by design/round-4/make_board27.py.</p>
</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":2050}}}}'>
class Component extends DCLogic {{
  renderVals() {{
    return {{}};
  }}
}}
</script>
</body>
</html>
'''
OUT.write_text(page)
print(OUT)
