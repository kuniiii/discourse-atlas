"""Writes board 23 (open questions) for the round-2 canvas as plain markup, so every image path is literal.
Counts come from data_v5.json (render_v5.py).   python3 design/round-4/make_board23.py"""
import json, pathlib, html
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "round-2" / "canvas" / "project" / "23-open.dc.html"
D5 = json.load(open(HERE / "data_v5.json"))
SRC = {"Papers": ("#89B4FA", "research"), "Talks": ("#FAB387", "talks"), "Hacker News": ("#A6E3A1", "news"),
       "YC companies": ("#CBA6F7", "yc"), "Podcasts": ("#94E2D5", "podcasts")}
INK = "#1E1E2E"
e = html.escape
fmt = lambda n: f"{n:,}"


def img(src, l, t, w, h, op=1, alt="map"):
    return (f'<img src="img/{src}" alt="{e(alt)}" style="position: absolute; left: {l}%; top: {t}%; width: {w}%; height: {h}%; '
            f'object-fit: cover; opacity: {op}">')


def box(l, t, w, txt, fs=10, bg="#FFFFFF", sh=True, h=None, fw=500, pill=False, mono=False, center=False, col=INK, border=True):
    st = [f"position: absolute; left: {l}%; top: {t}%; width: {w}%", f"background: {bg}", f"font-size: {fs}px", f"font-weight: {fw}",
          f"color: {col}", "box-sizing: border-box", "padding: 3px 6px", "line-height: 1.25"]
    if h is not None: st.append(f"height: {h}%")
    if border: st.append(f"border: 1.5px solid {INK}")
    if sh: st.append(f"box-shadow: 2px 2px 0 {INK}")
    if pill: st.append("border-radius: 10px")
    if mono: st.append("font-family: 'Spline Sans Mono', monospace")
    if center: st.append("text-align: center")
    return f'<div style="{"; ".join(st)}">{txt}</div>'


def text(l, t, txt, fs=10, fw=400, col=INK, w=None, mono=False, ital=False):
    st = f"position: absolute; left: {l}%; top: {t}%; font-size: {fs}px; font-weight: {fw}; color: {col}; line-height: 1.2"
    if w: st += f"; width: {w}%"
    if mono: st += "; font-family: 'Spline Sans Mono', monospace"
    if ital: st += "; font-style: italic"
    return f'<div style="{st}">{txt}</div>'


def lines(l, t, w, n, gap=7, col="#CCD0DA"):
    return "".join(f'<div style="position: absolute; left: {l}%; top: {t + i * gap}%; width: {w - (i % 3) * 8}%; height: 4px; background: {col}"></div>' for i in range(n))


MAP = lambda l=0, t=0, w=100, h=100, op=1, src="r7-carto.png": img(src, l, t, w, h, op)
chips = lambda l, t: "".join(box(l + i * 19, t, 18, k.split()[0], fs=8, bg=c, sh=False, pill=True, center=True) for i, (k, (c, _)) in enumerate(SRC.items()))

dims = [
  ("What the first screen says", "The title is the first thing an HN reader judges.", [
    ("A topic as the title", "Safe and clear, but says nothing new.", False,
     text(4, 6, "What the field is saying", 17) + MAP(0, 30, 100, 70)),
    ("A finding as the title", "One computed finding in a sentence, marked on the map below. Needs the finding first.", True,
     box(4, 4, 80, "[one computed finding, as a sentence]", fs=11, sh=False, border=False, bg="transparent") + text(5, 21, "SEE IT ON THE MAP ↓", 8, mono=True, col="#4C4F69") + MAP(0, 34, 100, 66) + box(44, 58, 22, "the finding", fs=8, bg="#F5C2E7", pill=True, sh=False)),
    ("The question first", "A big search field leads; the map sits under it. Invites play, hides the map.", False,
     text(4, 5, "AI Discourse Atlas", 10, 600) + box(12, 16, 76, 'Find a word, or ask <span style="float: right; font-family: Spline Sans Mono, monospace">⌘K</span>', fs=13, h=17, fw=400) + MAP(0, 42, 100, 58, 0.55)),
  ]),
  ("Where the sources show", "Five sources: papers, talks, Hacker News, YC and podcasts. Colouring them all brings back research against builders.", [
    ("Colour only when asked", "Dots stay ink. The Source filter colours them, or lights one source.", True,
     MAP() + box(3, 6, 22, "Source ↓", fs=9, pill=True)),
    ("Always coloured", "Every dot in its source colour. Busy, and the map reads as camps.", False,
     MAP(src="r8-src-colour.png") + chips(3, 84)),
    ("One small map per source", "Five maps side by side: who talks about what. A second view, not the front page.", False,
     "".join(img(f"r8-src-{SRC[k][1]}.png", 1 + (i % 3) * 33, 2 + (i // 3) * 50, 32, 46) + text(2 + (i % 3) * 33, 3 + (i // 3) * 50, f"{k} {fmt(D5['by_source'][k])}", 7.5, 600, mono=True)
             for i, k in enumerate(SRC))),
  ]),
  ("What a click opens", "Regions, clusters, phrases and works all open something.", [
    ("A card under the map", "Today's layout. Easy, but the card can fall below the fold.", False,
     MAP(0, 0, 100, 66) + box(3, 71, 94, "AI coding and software engineering", fs=10, h=26, sh=True)),
    ("A panel beside the map", "The map stays in view while you read; the usual shape for map apps.", True,
     MAP(0, 0, 66, 100) + box(67, 3, 31, "AI coding and software engineering", fs=9, h=94, fw=600) + lines(69, 38, 27, 6)),
    ("A page per region", "Room for lists and a link to share. A step away from the map.", False,
     text(4, 6, "AI coding and software engineering", 12, 500, w=60) + img("r7-carto.png", 68, 5, 29, 30) + lines(4, 36, 60, 8, 7)),
  ]),
  ("How time shows", f"2026 holds {fmt(D5['by_year']['2026'])} works and 2025 {fmt(D5['by_year']['2025'])}, so raw counts mostly show the data growing.", [
    ("Dates in cards and lists only", "No time on the front page; every work shows its date.", True,
     MAP(0, 0, 100, 66) + box(3, 71, 60, '<span style="font-family: Spline Sans Mono, monospace">2026-04</span>  Multiplayer agentic engineering', fs=8.5, h=20, sh=False)),
    ("A year switch", "2025 or 2026 redraws the dots. Simple, but invites reading growth as change.", False,
     MAP(src="r8-year-2026.png") + box(3, 6, 30, '2025 <b style="background: #F9E2AF; padding: 0 4px">2026</b>', fs=9, pill=True)),
    ("Then and now, behind a link", "Two years side by side, with shares, not counts. For the curious.", False,
     img("r8-year-2025.png", 1, 14, 48.5, 80) + img("r8-year-2026.png", 50.5, 14, 48.5, 80) + text(2, 3, f"2025 · {fmt(D5['by_year']['2025'])}", 8, 600, mono=True) + text(51.5, 3, f"2026 · {fmt(D5['by_year']['2026'])}", 8, 600, mono=True)),
  ]),
  ("How far ⌘K goes", "The map is for wandering; search decides how fast you get somewhere.", [
    ("Words, and the terms around", "Fuzzy match on names and titles, then nearby phrases to hop to. Free, no server.", True,
     MAP(op=0.5) + box(8, 8, 84, "multiplayer", fs=10, h=16) + "".join(box(8 + i * 28, 30, 27, p, fs=7.5, pill=True, sh=False, bg=b) for i, (p, b) in enumerate([("multi-agent system", "#F9E2AF"), ("agent collaboration", "#FFFFFF"), ("game design", "#FFFFFF")]))),
    ("Plain questions, read by Jev", "A question turns into filters you can edit. Needs a small server to hide the key, and your OK. Cents per thousands of questions.", False,
     MAP(op=0.5) + box(8, 8, 84, "papers from 2026 about agents and children", fs=9, h=16) + "".join(box(8 + i * 21, 30, 20, p, fs=7.5, pill=True, sh=False, bg=b) for i, (p, b) in enumerate([("Papers", "#89B4FA"), ("2026", "#FFFFFF"), ("agents", "#F9E2AF"), ("children", "#F9E2AF")]))),
    ("A console", "Filters typed as text. Precise for experts, a test for everyone else.", False,
     MAP(op=0.5) + box(8, 8, 84, 'source:papers year:2026 near:"multi-agent system"', fs=8, h=16, mono=True, fw=400)),
  ]),
  ("How zoom works", "Three label tiers (regions, clusters, places), and work titles at the deepest zoom.", [
    ("Steps", "Snap between all, a region and a cluster. Easy to follow, a little rigid.", False,
     MAP() + box(3, 6, 52, 'All · <b>Region</b> · Cluster', fs=9, pill=True)),
    ("Smooth, labels fade in", "Scroll to zoom; each tier fades in at its depth. How today's Cluster Atlas works.", True,
     MAP(src="r7-carto-zoom.png") + box(88, 62, 9, "+", fs=10, center=True) + box(88, 80, 9, "−", fs=10, center=True)),
    ("Map and a list that follows", "The list shows the works in view. Strong for reading, halves the map.", False,
     MAP(0, 0, 60, 100, src="r7-carto-zoom.png") + box(61, 3, 37, "In view", fs=9, h=94, fw=600, sh=False) + lines(63, 18, 33, 10, 8)),
  ]),
  ("The reading marks", "Middle, knot, edge, bridge and gap teach how to read a map of meaning.", [
    ("Always on, with a switch", "Labelled on the map, off with one click. Most HN visitors come once.", True,
     MAP() + box(42, 52, 25, "bridge human-ai team", fs=7.5, bg="#F5C2E7", pill=True, sh=False) + text(30, 46, "middle +", 8, 600)),
    ("First visit only", "Shown once, then remembered as off. Cleaner for returning readers.", False,
     MAP() + box(3, 82, 60, 'Reading marks are off <u>show</u>', fs=8.5, sh=True)),
    ("A short tour", "Five steps, one mark each. Teaches well; people skip tours.", False,
     MAP(op=0.7) + box(30, 30, 44, '<span style="font-family: Spline Sans Mono, monospace">1 OF 5</span><br><b>The middle</b><br>Broad works sit here.', fs=8.5, h=40) + box(58, 61, 15, "Next", fs=8.5, pill=True, center=True)),
  ]),
]

rows = []
for n, (title, why, opts) in enumerate(dims, 1):
    cards = []
    for name, line, pick, mock in opts:
        tag = (f'<span style="font-family: \'Spline Sans Mono\', monospace; font-size: 10.5px; background: #A6E3A1; border: 1.5px solid {INK}; padding: 1px 6px; white-space: nowrap; flex-shrink: 0">MY LEAN</span>' if pick else "")
        cards.append(f'''      <div style="display: flex; flex-direction: column; gap: 8px; background: #FFFFFF; border: 1.5px solid {INK}; padding: 10px; {"box-shadow: 4px 4px 0 " + INK if pick else ""}">
        <div style="position: relative; height: 170px; overflow: hidden; border: 1.5px solid {INK}; background: #E6E1D2">{mock}</div>
        <div style="display: flex; gap: 8px; align-items: center; justify-content: space-between"><span style="font-size: 16px; font-weight: 600; line-height: 1.25">{e(name)}</span>{tag}</div>
        <div style="font-size: 13.5px; line-height: 1.45; color: #3B372F">{e(line)}</div>
      </div>''')
    rows.append(f'''  <div style="display: grid; grid-template-columns: 250px repeat(3, minmax(0, 1fr)); gap: 18px; align-items: start; border-top: 1.5px solid {INK}; padding-top: 18px">
    <div style="display: flex; flex-direction: column; gap: 6px">
      <span style="font-family: 'Spline Sans Mono', monospace; font-size: 12px">{n:02d}</span>
      <div style="font-size: 24px; line-height: 1.15">{e(title)}</div>
      <div style="font-size: 14px; line-height: 1.45; color: #3B372F">{e(why)}</div>
    </div>
{chr(10).join(cards)}
  </div>''')

page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Open questions</title>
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
<div style="max-width: 1440px; margin: 0 auto; box-sizing: border-box; padding: 36px 48px 56px; display: flex; flex-direction: column; gap: 22px">
  <div style="display: flex; flex-wrap: wrap; gap: 12px 40px; align-items: flex-end; justify-content: space-between; padding-bottom: 4px">
    <div style="display: flex; flex-direction: column; gap: 6px">
      <div style="font-family: 'Spline Sans Mono', monospace; font-size: 12px; letter-spacing: 0.08em">DIVERGE AGAIN · 3 DEC</div>
      <h1 style="margin: 0; font-weight: 400; font-size: 52px; line-height: 1.02; letter-spacing: -0.02em">Seven open questions, three answers each</h1>
    </div>
    <p style="margin: 0; max-width: 560px; font-size: 15px; line-height: 1.5; color: #3B372F">What board 22 leaves open. Each row is one question with three ways to answer it; the shadowed card is my lean. Pictures are sketches on the real map: dots by source and by year are real, the panels and cards are placeholders.</p>
  </div>
{chr(10).join(rows)}
  <p style="margin: 0; font-size: 12.5px; line-height: 1.5; color: #5A5446">Full-text map of 3 Dec 2026. Source and year maps drawn by design/round-4/render_v5.py; counts from its data_v5.json ({fmt(D5['works'])} works). Small dots by source use Catppuccin Latte's deep accents; chips use Mocha's pastels. Board written by design/round-4/make_board23.py.</p>
</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":2600}}}}'>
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
print(OUT, len(page))
