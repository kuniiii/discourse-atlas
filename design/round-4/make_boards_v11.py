"""Design round 4, boards 42 and 43 of the round-2 canvas (4 Dec 2026, late): what is it for, and what stays.

Peter on atlas-v3: "it's messy now, in a different way ... near, compass, all the blocks of text on the right and
probabilities and whatever --> total bloat and slop." Three lens reports (people and jobs, an element audit, small-UI
precedent) merged into five jobs and a cut.

Every number on the boards is computed here:
- panel and bar words: from capture_v11.json, the innerText of the live atlas-v3 page (#ca-panel, header.topbar) at
  1280 x 800 in Peter's state (place r9 plus phrase "visualizations"), read with agent-browser on 4 Dec 2026. The
  blocks below partition that text; the script asserts that their words add up to the page's own count.
- region names, the whole-map side counts and the monthly bars of the time strip: from atlas-v3/data.json with the
  page's rules (one dot per work: a venue paper and its arXiv preprint once; research = label 1).
- HN points: HN Algolia lookups saved by the precedent lens (scratchpad hn_*.json), re-read on 4 Dec 2026.

  python3 -I design/round-4/make_boards_v11.py      # writes the two boards into design/round-2/canvas/project/
"""
import html, json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "design" / "round-2" / "canvas" / "project"
CAP = json.load(open(HERE / "capture_v11.json"))
D = json.load(open(ROOT / "atlas-v3" / "data.json"))

INK, GROUND, PAPER, MUTED, BODY2, YEL, FOOT = "#1E1E2E", "#E6E1D2", "#FFFFFF", "#6C6F85", "#3B372F", "#F9E2AF", "#5A5446"
RED, SANS, MONO = "#D20F39", "'Schibsted Grotesk', system-ui, sans-serif", "'Spline Sans Mono', monospace"
RES, IND = "#7287FD", "#DF8E1D"            # small marks only, as the page's default palette (iris and ember)
e = html.escape


def words(s):
    return len(re.findall(r"\S+", s))


# ---------------------------------------------------------------- data.json: regions, sides, months
REGIONS = {r["code"]: r for r in D["regions"]}
REG_BY_PREFIX = {}
for r in D["regions"]:
    REG_BY_PREFIX[r["name"]] = r
I = D["items"]
N = len(I["id"])
twin = set(t for t, v in D["twins"])
MP = list(I["mo"])
for t, v in D["twins"]:
    MP[v] = min(MP[v], MP[t])
months = D["meta"]["months"]
res_m = [0] * len(months)
ind_m = [0] * len(months)
n_res = n_ind = 0
for i in range(N):
    if i in twin:
        continue
    if I["l"][i] == 1:
        n_res += 1
        if MP[i] is not None and MP[i] >= 0:
            res_m[MP[i]] += 1
    else:
        n_ind += 1
        if MP[i] is not None and MP[i] >= 0:
            ind_m[MP[i]] += 1
assert (n_res, n_ind) == (8316, 7741), (n_res, n_ind)        # the legend's own counts on the live page


def full_name(prefix):
    prefix = prefix.rstrip("…").strip()
    hits = [r["name"] for r in D["regions"] if r["name"].startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]


# ---------------------------------------------------------------- the panel today, as blocks
P = CAP["panel"]
LINES = [l.strip() for l in P.split("\n") if l.strip()]
assert words(P) == CAP["pw"], (words(P), CAP["pw"])


# parse the panel lines in order; every line lands in exactly one block
i0 = LINES.index("PLACE AND PHRASE")
tabs = LINES[:4 + 1]                                  # Focus 22 Compass About ×
trail = LINES[5:i0]
assert tabs[0] == "Focus" and trail[0].startswith("‹ Back"), (tabs, trail)
title_l = LINES[i0 + 1]
nbm = LINES[i0 + 2]
count_l = LINES[i0 + 3]
sides = LINES[i0 + 4:i0 + 6]
tick = LINES[i0 + 6]
also_l = LINES[i0 + 7]
lean = LINES[i0 + 8]
btn_whole, btn_all, btn_zoom = LINES[i0 + 9:i0 + 12]
assert nbm == "named by a model" and tick.startswith("The tick") and also_l.endswith("elsewhere" + also_l.split("elsewhere")[1])
assert lean.startswith("Research leans") and btn_zoom == "Zoom into it", (lean, btn_zoom)
k = i0 + 12
ph_head = LINES[k]
ph_chips = []
k += 1
while not LINES[k].startswith("Found by code"):
    ph_chips.append(LINES[k])
    k += 1
ph_method = LINES[k]
summary = LINES[k + 1]
summ_tag = LINES[k + 2]
works_head = LINES[k + 3:k + 5]
works_method = LINES[k + 5]
assert summ_tag.startswith("Named and summarised") and works_method.startswith("Ranked within"), (summ_tag, works_method)
rows_l = LINES[k + 6:-1]
show_more = LINES[-1]
assert show_more.startswith("Show ")

ID = re.compile(r"^[A-Z]\d+$")
DATE = re.compile(r"^\d{1,2} [A-Z][a-z]{2} \d{4}$")
SIG = re.compile(r"^[\d,]+ (citations?|points|views)$")
RANK = re.compile(r"^#\d+ of ")
PRE = re.compile(r"^arXiv preprint ")
works = []
for l in rows_l:
    if ID.match(l):
        works[-1]["id"] = l
    elif DATE.match(l):
        works[-1]["date"] = l
    elif SIG.match(l):
        works[-1]["sig"] = l
    elif RANK.match(l):
        works[-1]["rank"] = l
    elif PRE.match(l):
        works[-1]["pre"] = l
    elif works and "src" not in works[-1] and "id" in works[-1]:
        works[-1]["src"] = l
    else:
        works.append({"title": l})
assert all("src" in w and "date" in w for w in works), works
n_focus = int(re.match(r"(\d+) works", count_l).group(1))
n_shown = len(works)

# also-said-in places: full names from data.json
also_m = re.match(r"([\d,]+) more say “(.+?)” elsewhere \((.+)\)\.$", also_l)
also_n, phrase = int(also_m.group(1).replace(",", "")), also_m.group(2)
also = []
for part in re.findall(r"(.+?) (\d[\d,]*)(?:, |$)", also_m.group(3)):
    also.append((full_name(part[0]), int(part[1].replace(",", ""))))
region_prefix = re.match(r"“.+?” in (.+)$", title_l).group(1)
region = full_name(region_prefix)
r_side = re.match(r"Research (\d+)% (\d+)", sides[0])
i_side = re.match(r"Industry (\d+)% (\d+)", sides[1])
r_n, i_n = int(r_side.group(2)), int(i_side.group(2))
assert r_n + i_n == n_focus
chip_clean = [re.sub(r"\d+$", "", c).strip() for c in ph_chips]

rowtxt = lambda f: " ".join(w.get(f, "") for w in works)
BLOCKS = [  # (label, text, verdict, note)
    ("Tabs", " ".join(tabs), "cut", "One panel. Compass folds into it; About goes to Method."),
    ("Trail", " ".join(trail), "cut", "The bar's chips and ‹ › already do this."),
    ("Kicker", "PLACE AND PHRASE", "cut", "An internal type name."),
    ("Title", title_l, "keep", "With the full region name."),
    ("Model tag", nbm, "move", "To Method. One line in the legend stays (project rule)."),
    ("Count", count_l, "keep", f"As “{n_focus} works”."),
    ("Sides bar", " ".join(sides), "merge", "Into the count line: “all research”."),
    ("Tick sentence", tick, "move", "To Method."),
    ("Elsewhere", also_l, "keep", "As “Also said in”, full names, each a click (job 3)."),
    ("Lean sentence", lean, "cut", "The third copy of the sides bar."),
    ("Two buttons", btn_whole + " " + btn_all, "cut", "The chip's × does the same."),
    ("Zoom button", btn_zoom, "keep", "As “Zoom in”."),
    ("Phrases", ph_head + " " + " ".join(ph_chips), "keep", "Chips without numbers (job 3)."),
    ("Phrase method", ph_method, "move", "To Method."),
    ("Summary", summary, "keep", "Moved up, under the title."),
    ("Summary tag", summ_tag, "move", "To Method."),
    ("Works heading", " ".join(works_head), "keep", "Shorter."),
    ("Ranking method", works_method, "move", "To Method."),
    ("Work rows", " ".join(f"{w['title']} {w['src']} {w['date']} {w.get('sig', '')}" for w in works), "keep",
     "Title, source, date, signal. Five of them, above the fold."),
    ("Ids", rowtxt("id"), "cut", "Internal ids (V2627)."),
    ("Rank lines", rowtxt("rank"), "cut", "“#552 of 876” reads as a weak credential."),
    ("Preprint links", rowtxt("pre"), "merge", "Into the title's link."),
    ("Show more", show_more, "keep", None),
]
TOTAL_TODAY = sum(words(b[1]) for b in BLOCKS)
assert TOTAL_TODAY == CAP["pw"], (TOTAL_TODAY, CAP["pw"])
by_verdict = {v: sum(words(b[1]) for b in BLOCKS if b[2] == v) for v in ("keep", "merge", "move", "cut")}

# ---------------------------------------------------------------- the reduced panel, as text
SHOW = 5
R_TITLE = f"“{phrase}” in {region}"
R_COUNT = f"{n_focus} works, all research" if i_n == 0 else (f"{n_focus} works, all industry" if r_n == 0 else
                                                              f"{n_focus} works, {r_n} research, {i_n} industry")
R_ZOOM = "Zoom in"
R_ALSO_HEAD = f"Also said in"
R_ALSO = [f"{nm} {n}" for nm, n in also]
R_PH_HEAD = "Phrases here"
R_WORKS_HEAD = "Works, strongest first"
R_ROWS = [(w["title"], " · ".join(x for x in (w["src"], w["date"], w.get("sig")) if x)) for w in works[:SHOW]]
R_MORE = f"Show {n_focus - SHOW} more"
reduced_text = " ".join([R_TITLE, R_COUNT, R_ZOOM, summary, R_ALSO_HEAD, *R_ALSO, R_PH_HEAD, *chip_clean, R_WORKS_HEAD,
                         *[a + " " + b.replace(" · ", " ") for a, b in R_ROWS], R_MORE])
TOTAL_AFTER = words(reduced_text)

# the bar
BAR = CAP["bar"].split("\n")
BAR_BLOCKS = [
    ("Name", "AI Discourse Atlas", "keep", None),
    ("Method Data About", "Method Data About", "merge", "One “Method” link."),
    ("Back, forward", "‹ ›", "keep", "The one Back and Forward."),
    ("Place chip", "IN " + region + " ×", "keep", "Without “IN”."),
    ("Phrase chip", "SAYS " + phrase + " ×", "keep", "Without “SAYS”."),
    ("Search", "⌘K", "keep", "The one box (job 2)."),
    ("Time chip", "All time", "cut", "The time strip has it."),
    ("Side, source chips", "Both sides All sources", "merge", "One “Filter”, or cut with the sides job."),
    ("Model tag", "named by a model", "move", "To Method."),
    ("Jig", "Jig", "move", "Behind a flag in the address."),
]
assert sum(words(b[1]) for b in BAR_BLOCKS) == CAP["bw"], (sum(words(b[1]) for b in BAR_BLOCKS), CAP["bw"])
BAR_AFTER_TEXT = f"AI Discourse Atlas ‹ › {region} × {phrase} × ⌘K Method"
BAR_AFTER = words(BAR_AFTER_TEXT)

Z = CAP["zones"]
SCREEN_TODAY = CAP["pw"] + CAP["bw"] + Z["jig"][4] + Z["strip"][4] + Z["intro"][4]
STRIP_AFTER_TEXT = "Jan 2025 to Nov 2026 All 2025 2026 Play"
SCREEN_AFTER = TOTAL_AFTER + BAR_AFTER + words(STRIP_AFTER_TEXT)
OPEN_PCT = round(100 * (1280 - Z["jig"][2] - Z["panel"][2]) * 752 / (1280 * 800))

# HN points
SCR = pathlib.Path("/tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/scratchpad")


def hn(f, oid):
    for h in json.load(open(SCR / f))["hits"]:
        if h["objectID"] == oid:
            return h["points"], h["title"]
    raise KeyError(oid)


HN = [("Observable", *hn("hn_obs.json", "24351073"), "24351073"),
      ("The Pudding", *hn("hn_pudding.json", "20048752"), "20048752"),
      ("A map of science (best)", *hn("hn_mos.json", "402380"), "402380"),
      ("State of Neuroscience", *hn("hn_neuro.json", "46199453"), "46199453"),
      ("Connected Papers", *hn("hn_cp.json", "23464699"), "23464699")]

NUMBERS = dict(panel_today=TOTAL_TODAY, panel_after=TOTAL_AFTER, by_verdict=by_verdict, bar_today=CAP["bw"],
               bar_after=BAR_AFTER, screen_today=SCREEN_TODAY, screen_after=SCREEN_AFTER, open_pct=OPEN_PCT,
               above_fold=CAP["panel_above_fold_words"], first_work_top=CAP["first_work_top"],
               jig_words=Z["jig"][4], also=also, region=region, n_focus=n_focus, hn=HN)

# ---------------------------------------------------------------- shared HTML bits
HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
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
<div style="background: #E6E1D2; color: #1E1E2E; font-family: 'Schibsted Grotesk', system-ui, sans-serif; min-height: 100%; width: 1440px">
<div style="box-sizing: border-box; width: 1440px; padding: 36px 48px 56px; display: flex; flex-direction: column; gap: 20px">
  <div style="display: flex; flex-wrap: wrap; gap: 12px 40px; align-items: flex-end; justify-content: space-between; border-bottom: 1.5px solid #1E1E2E; padding-bottom: 16px">
    <div style="display: flex; flex-direction: column; gap: 6px">
      <div style="font-family: 'Spline Sans Mono', monospace; font-size: 12px; letter-spacing: 0.08em">{kicker}</div>
      <h1 style="margin: 0; font-weight: 400; font-size: 52px; line-height: 1.02; letter-spacing: -0.02em">{title}</h1>
    </div>
    <p style="margin: 0; max-width: 620px; font-size: 15px; line-height: 1.5; color: #3B372F">{lede}</p>
  </div>
"""
TAIL = """</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{h}}}}}'>
class Component extends DCLogic {{
  renderVals() {{
    return {{}};
  }}
}}
</script>
</body>
</html>
"""

CARD = f"border: 1.5px solid {INK}; background: {PAPER}; padding: 14px 16px; font-size: 14px; line-height: 1.5"
EYEBROW = f"font-family: {MONO}; font-size: 11px; letter-spacing: 0.08em; color: {MUTED}"
H2 = "font-size: 22px; margin-top: 10px"


def pill(v, big=False):
    lab = {"keep": "KEEP", "merge": "MERGE", "move": "MOVE", "cut": "CUT"}[v]
    st = {"keep": f"background: {INK}; color: {PAPER}; border: 1.5px solid {INK}",
          "merge": f"background: {YEL}; color: {INK}; border: 1.5px solid {INK}",
          "move": f"background: {PAPER}; color: {MUTED}; border: 1.5px dashed {MUTED}",
          "cut": f"background: {PAPER}; color: {RED}; border: 1.5px solid {RED}"}[v]
    return (f'<span style="flex: none; display: inline-block; {st}; font-family: {MONO}; font-size: {11 if big else 10}px; '
            f'letter-spacing: 0.06em; padding: 1px 6px; line-height: 1.5">{lab}</span>')


def conf(level):
    n = {"High": 3, "Medium": 2, "Low": 1}[level]
    sq = "".join(f'<span style="display: inline-block; width: 9px; height: 9px; margin-right: 3px; border: 1.5px solid {INK}; '
                 f'background: {INK if i < n else PAPER}"></span>' for i in range(3))
    return f'<span style="white-space: nowrap">{sq}<b style="margin-left: 4px">{level}</b></span>'


# ================================================================ BOARD 42: what is it for
JOBS = [
    dict(tag="CORE 1", name="Get it in one look", who="A Hacker News reader, one visit",
         job="When I land from a Show HN link, I want to see what the map shows in one look and find something I know "
             "on it, so I can judge in 20 seconds if it is real and worth a comment.",
         ev=[("“make it to the level that it could go to hackernews front page”", "Peter, 2 Dec (SPACE.md)"),
             ("“Hover on a dot shows the item.”", "Peter, 4 Dec (atlas-v3/notes.md)"),
             ("“should be just one”", "Peter on focus, 4 Dec (memory)")],
         conf="High", why="High that this is the gate. Medium that “find yourself” is the hook: that comes from coded "
                          "HN threads (hn-bar.md A5), not from you.",
         act="Hover a dot: the item.",
         q="On first load, does a visitor see two or three findings computed by code above the map, or only the map "
           "and one search box?"),
    dict(tag="CORE 2", name="Type my area, land on what to read", who="A builder or designer (GitHub Next, Ink & Switch, tldraw)",
         job="When I am building in an area, I want to type it in my own words and land on that place with the few "
             "works worth reading first, so I know what is already known before I decide.",
         ev=[("“grasp a page in 30 seconds and then want to dig”", "BRIEF.md"),
             ("“always one click from the source”", "BRIEF.md"),
             ("Search “remarkably better” than one textbox", "Peter on Jev, 3 Dec (memory)")],
         conf="High", why="The brief was written for this reader and this job.",
         act="Type in the one box: the place lights up, the works list follows.",
         q="Is a place on the map plus five works to read first the whole answer to a search? Or do you want a "
           "written summary on top?"),
    dict(tag="CORE 3", name="Wander to the idea next door", who="You, and readers with a half-formed interest",
         job="When I have a half-formed interest, I want to see the phrases around it that I did not think to search "
             "for, so I find the angle I would have missed.",
         ev=[("“interfaces for agentic development environments” should lead to “multiplayer”", "your seed (research/jev-query/notes.md)"),
             ("Against: unaided, “multiplayer agents” ranks 148 of 3,475 phrases by nearness; neither the embedding nor Jev surfaced it",
              "same file")],
         conf="Medium", why="High that you want it. Medium that readers have it apart from job 2. The payoff is not "
                            "proven yet.",
         act="Click a phrase or an “also said in” place: the focus hops.",
         q="Is wandering your own job or the readers'? If yours, it shrinks to one quiet row of five phrases."),
    dict(tag="TOOL", name="Name what I see", who="Anyone whose eye a part of the map catches",
         job="When a part of the map catches my eye, I want to draw around it and get one sentence on what it is, so I "
             "can name it without reading 200 titles.",
         ev=[("“drag a box to get a summary”", "decided with round 1's 06 (design/TALK.md)")],
         conf="Medium", why="Medium as a job of its own. It is mostly the tool behind jobs 1 and 2: one sentence, a "
                            "count, the top works. Not a panel of blocks.",
         act="Drag a box: the same panel as a search.",
         q="Is the box a door for visitors, or your tool for finding stories to write up?"),
    dict(tag="ELSEWHERE", name="Check how it was made", who="The sceptic in the HN comments",
         job="When I doubt a map made by a model, I want to see how it was made and get the data, so I can trust it "
             "or attack it.",
         ev=[("“better methodology, not more explanation on the page”", "Peter, 1 Dec (memory)"),
             ("Data download: fail today", "research/hn-bar.md E1")],
         conf="High", why="High that HN demands it. High that it lives on a Method page and a download, not in the "
                          "panel.",
         act="One “Method” link.",
         q="The project rule says groupings are labelled as a model's work. Is one line in the legend enough, with "
           "the rest on the Method page?"),
]
DROPPED = [
    dict(name="Compare research with industry", ev="“MEANINGFUL, just not the main story” (Peter, 3 Dec). “Do not "
         "frame it as industry against science” (TALK.md).",
         against="The BRIEF does say “framed so people can see both”.",
         goes="The sides bar, the tick, the lean sentence, Only in, Pin as A. The two dot colours stay.", conf="Medium"),
    dict(name="See what moved over time", ev="What Moved “is not useful to him as a front-page feature; at most "
         "inside a phrase's card” (memory, 3 Dec).",
         against="Honest time is still a rule, so time stays a lens.",
         goes="Decay and quarters move to the jig. The strip keeps the window and Play.", conf="High"),
    dict(name="Find works like this one (Near)", ev="Near works by items. You want phrases: “Single words are "
         "useless” (1 Dec). No checked precedent shows “near” by default; Connected Papers makes it a view you choose.",
         against="It is the one way today from a work to its neighbours.",
         goes="Near, and the compass's numbers. Job 3 covers the wish with phrases.", conf="Medium"),
    dict(name="Judge Peter's craft", ev="The Field Guide is “kept for his portfolio write-up ..., not for the site” "
         "(memory, 3 Dec).",
         against="If the page carries your name, a hiring manager will open it.",
         goes="Nothing on the page. It serves this only by being good.", conf="High"),
]


def job_card(j, i):
    ev = "".join(f'<li style="margin-bottom: 4px">{e(q)} <span style="color: {MUTED}">({e(s)})</span></li>' for q, s in j["ev"])
    return f"""<div style="border: 1.5px solid {INK}; background: {PAPER}; display: flex; flex-direction: column; box-shadow: 3px 3px 0 {INK}">
  <div style="padding: 14px 16px 10px; display: flex; flex-direction: column; gap: 8px; flex: 1">
    <div style="display: flex; justify-content: space-between; align-items: baseline"><span style="{EYEBROW}">{j['tag']} · {e(j['who']).upper()}</span></div>
    <div style="font-size: 23px; line-height: 1.15; font-weight: 500">{e(j['name'])}</div>
    <div style="font-size: 14.5px; line-height: 1.5">{e(j['job'])}</div>
    <div style="{EYEBROW}; margin-top: 4px">EVIDENCE</div>
    <ul style="margin: 0; padding-left: 18px; font-size: 13px; line-height: 1.45">{ev}</ul>
    <div style="display: flex; gap: 10px; align-items: baseline; font-size: 13px; line-height: 1.45"><span style="{EYEBROW}; flex: none">CONFIDENCE</span>{conf(j['conf'])}</div>
    <div style="font-size: 13px; line-height: 1.45; color: {BODY2}">{e(j['why'])}</div>
    <div style="font-size: 13.5px; line-height: 1.45; border-top: 1px solid #DCD5C3; padding-top: 8px"><span style="{EYEBROW}">CARRIED BY</span><br>{e(j['act'])}</div>
  </div>
  <div style="background: {YEL}; border-top: 1.5px solid {INK}; padding: 10px 16px; font-size: 14px; line-height: 1.45"><b>Ask:</b> {e(j['q'])}</div>
</div>"""


def drop_card(d):
    return f"""<div style="border: 1.5px dashed {MUTED}; background: #F1EDE3; padding: 14px 16px; display: flex; flex-direction: column; gap: 6px; font-size: 13px; line-height: 1.45">
  <div style="font-size: 18px; line-height: 1.2; color: {INK}"><span style="text-decoration: line-through; text-decoration-color: {RED}; text-decoration-thickness: 2px">{e(d['name'])}</span></div>
  <div>{e(d['ev'])}</div>
  <div style="color: {BODY2}"><b>Against dropping:</b> {e(d['against'])}</div>
  <div><span style="{EYEBROW}">WHAT GOES</span><br>{e(d['goes'])}</div>
  <div style="display: flex; gap: 8px; align-items: baseline"><span style="{EYEBROW}">CONFIDENCE</span>{conf(d['conf'])}</div>
</div>"""


mx = max(p for _, p, _, _ in HN)
hn_rows = "".join(
    f"""<div style="display: grid; grid-template-columns: 190px 1fr 56px; gap: 10px; align-items: center; font-size: 13px">
  <div>{e(s)}</div>
  <div style="position: relative; height: 14px"><div style="position: absolute; left: 0; top: 2px; height: 10px; width: {max(2, round(100 * p / mx, 2))}%; background: {INK}"></div></div>
  <div style="font-family: {MONO}; font-size: 12px; text-align: right">{p:,}</div>
</div><div style="font-size: 11.5px; color: {MUTED}; margin: -4px 0 4px 200px">“{e(t)}” · item {oid}</div>""" for s, p, t, oid in HN)

RULES = [
    ("Lead with what it shows, not the instrument.", "A title and at most three findings computed by code, each a link that flies to its spot."),
    ("One interaction per layer.", "Hover a dot: the item. Click: the source. Nothing appears unasked."),
    ("The label is the content.", "Region names and phrases written on the map. No panel repeats them. Caveats behind one Method link."),
    ("A number only next to a question the user asked.", "Counts, never probabilities. A box returns one sentence with its n."),
    ("Search is one box.", "The answer lights the map and shows a short ranked list, not a report."),
]
rules_html = "".join(f'<li style="margin-bottom: 6px"><b>{e(a)}</b> {e(b)}</li>' for a, b in RULES)

QUESTIONS = [
    "First look: findings computed by code above the map, or only the map and one search box? (job 1)",
    "Wandering to the next idea: your job or the readers'? (job 3)",
    "HCI researchers scoping a review or a gap: a target of the public page, or only a source of what it reads? If only a source, the sides bar goes.",
    "Method text: one line in the legend (“regions named by a model”) and everything else on a Method page? (job 5)",
]
q_html = "".join(f"<li style='margin-bottom: 4px'>{e(q)}</li>" for q in QUESTIONS)

b42 = HEAD.format(title="What is it for", kicker="WHAT IS IT FOR · 42",
                  lede="Three lenses merged: the people and their jobs, an audit of every element on atlas-v3, and what "
                       "small pages that reached the Hacker News front page do. Five jobs remain. Each card ends with "
                       "the one question that confirms or kills it.")
b42 += f"""<div style="display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px">
  <div style="{CARD}">
    <div style="font-size: 18px; font-weight: 600; margin-bottom: 2px">The bar: top story per site, Hacker News points</div>
    <div style="font-size: 13px; color: {BODY2}; margin-bottom: 10px">Map-of-science explorers stay under 25 points. Pages that make one claim with one interaction reach hundreds.</div>
    <div style="display: flex; flex-direction: column; gap: 6px">{hn_rows}</div>
  </div>
  <div style="{CARD}">
    <div style="font-size: 18px; font-weight: 600; margin-bottom: 6px">Five rules from those pages</div>
    <ol style="margin: 0; padding-left: 20px; font-size: 14px; line-height: 1.5">{rules_html}</ol>
    <div style="font-size: 12.5px; color: {MUTED}; margin-top: 6px">Precedents opened: State of Neuroscience and its methods page, the Pudding people map, Hacker News, Undermind, Elicit. Connected Papers and Semantic Scholar from earlier notes and the API.</div>
  </div>
</div>
<div style="font-size: 26px; margin-top: 6px">The jobs it is for</div>
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px">{''.join(job_card(j, i) for i, j in enumerate(JOBS[:3]))}</div>
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px">{''.join(job_card(j, i) for i, j in enumerate(JOBS[3:]))}
  <div style="{CARD}; display: flex; flex-direction: column; gap: 8px">
    <div style="font-size: 18px; font-weight: 600">How they share one page</div>
    <div>Jobs 1 to 3 are the page. The box is the tool behind them, with the same panel as a search. Job 5 is a separate Method page and a data download.</div>
    <div style="{EYEBROW}">WHAT WOULD CHANGE THE RANKING</div>
    <div>You saying the page is mainly your own tool: job 3 moves up. Your portfolio on the page: the craft job comes back. A test reader who finds no story once the right-hand text is gone: one findings strip comes back, not the panels.</div>
  </div>
</div>
<div style="font-size: 26px; margin-top: 6px">Jobs to drop</div>
<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px">{''.join(drop_card(d) for d in DROPPED)}</div>
<div style="border: 1.5px solid {INK}; background: {YEL}; padding: 14px 18px; font-size: 15px; line-height: 1.5"><b>Your choices</b>, each changes the cut on 43:<ol style="margin: 6px 0 0; padding-left: 20px">{q_html}</ol></div>
<p style="margin: 0; font-size: 12.5px; line-height: 1.5; color: {FOOT}">Quotes checked on 4 Dec 2026 in BRIEF.md, design/TALK.md, design/round-2/SPACE.md, research/hn-bar.md, research/jev-query/notes.md, atlas-v3/notes.md and the project memory. HN points from HN Algolia, 4 Dec 2026: the top story per site, not a full sample. Confidence is a judgment, not a measurement. Made by design/round-4/make_boards_v11.py.</p>
"""
H42 = 2180
b42 += TAIL.format(h=H42)

# ================================================================ BOARD 43: what stays
SC_W, SC_H = 1344, round(1344 * 3142 / 6016)   # Peter's screenshot, page area only (browser bar cropped)
fx = lambda xs: round(xs * 0.8936) - 11
fy = lambda ys: round((ys * 4 - 182) * 1344 / 6016) - 11
ZONES = [  # (n, xs, ys on the 1504-wide reading of the screenshot, name, verdict, note)
    (1, 136, 300, "Jig", "move", f"Your tool, open for every visitor today ({Z['jig'][4]} words). Behind a flag in the address."),
    (2, 160, 74, "Method, Data, About", "merge", "One “Method” link to a Method and data page."),
    (3, 482, 76, "Focus chips", "keep", "The one place the focus is named. Drop IN and SAYS."),
    (4, 220, 76, "“named by a model”", "move", "To Method; one line in the legend stays."),
    (5, 748, 58, "Lens chips", "merge", "Time lives in the strip. Side and source: one Filter, or cut."),
    (6, 290, 87, "Intro", "merge", "Title plus one line. No placeholder tag."),
    (7, 1198, 92, "Legend", "keep", "Colours only, and only while dots show. Word-size key cut."),
    (8, 697, 166, "Map tag", "merge", "Only the count, at the shape's body. Today it floats over a stray island."),
    (9, 563, 318, "The phrase's own word", "cut", "Drawn at its global peak, outside the place. Draw it inside, or not at all."),
    (10, 696, 447, "Hover card", "merge", "Name and count. Method lines and “click to make it the where” go."),
    (11, 897, 800, "Time strip", "keep", "Histogram and Play. Presets merge in; decay and quarters to the jig."),
    (12, 1244, 768, "Box, +, −, Fit", "keep", None),
    (13, 1284, 330, "Panel", "merge", "One panel, one template: below."),
]
labs = "".join(f'<div data-lab="1" style="position: absolute; left: {fx(xs)}px; top: {fy(ys)}px; width: 22px; height: 22px; '
               f'border-radius: 11px; background: {RED if v == "cut" else INK}; color: #FFFFFF; font-family: {MONO}; font-size: 11px; '
               f'display: flex; align-items: center; justify-content: center; box-shadow: 0 0 0 2px #FFFFFF">{n}</div>'
               for n, xs, ys, _, v, _ in ZONES)
zone_list = "".join(
    f"""<div style="display: flex; gap: 8px; align-items: flex-start; font-size: 13px; line-height: 1.45"><span style="flex: none; width: 22px; height: 22px; border-radius: 11px; background: {RED if v == 'cut' else INK}; color: #FFFFFF; font-family: {MONO}; font-size: 11px; display: flex; align-items: center; justify-content: center">{n}</span><div><div style="display: flex; gap: 6px; align-items: center; margin-bottom: 2px">{pill(v)}<b>{e(nm)}</b></div>{e(note) if note else ''}</div></div>"""
    for n, _, _, nm, v, note in ZONES)

ADDS_UP = [
    ("The legend counts dots that are not drawn.", "At zoom 1 it says one dot per work, 8,316 and 7,741; dots fade in only from zoom 1.02."),
    ("The phrase's word sits outside the place.", "“visualizations” is drawn at its peak on the whole map (9), far from the outline."),
    ("The outline has islands; lit dots fall outside it.", "Outlines come from the 2D map, clusters from a 10D layout."),
    ("The compass's “probabilities” are deciles.", "One letter per score: five values, about 2 bits, shown with two decimals."),
    ("Most words on the whole map are single words.", "60 of 74 in the audit's count, against “phrases, never single words”."),
]
adds_html = "".join(f'<li style="margin-bottom: 4px"><b>{e(a)}</b> {e(b)}</li>' for a, b in ADDS_UP)


def today_row(lbl, txt, v, note):
    w = words(txt)
    shown = e(txt if len(txt) < 150 else txt[:147].rsplit(" ", 1)[0] + " …")
    deco = {"cut": f"text-decoration: line-through; text-decoration-color: {RED}; color: {MUTED}",
            "move": f"color: {MUTED}; font-style: italic", "merge": "", "keep": ""}[v]
    return f"""<div style="display: grid; grid-template-columns: 64px 1fr 34px; gap: 10px; align-items: start; padding: 7px 0; border-bottom: 1px solid #DCD5C3">
  <div>{pill(v)}</div>
  <div style="font-size: 12.5px; line-height: 1.4"><span style="{deco}">{shown}</span>{f'<div style="font-size: 12px; color: {BODY2}; margin-top: 2px">{e(lbl)}: {e(note)}</div>' if note else ''}</div>
  <div style="font-family: {MONO}; font-size: 11.5px; text-align: right; color: {MUTED}">{w}</div>
</div>"""


today_html = "".join(today_row(*b) for b in BLOCKS)
def bar_row(lbl, v, note):
    tail = f'<span style="color: {MUTED}">· {e(note)}</span>' if note else ""
    return f'<div style="display: flex; gap: 6px; align-items: center; font-size: 12.5px">{pill(v)}<span>{e(lbl)}</span>{tail}</div>'


bar_today_html = "".join(bar_row(lbl, v, note) for lbl, _, v, note in BAR_BLOCKS)

chip = lambda t, extra="": f'<span style="display: inline-block; border: 1.5px solid {INK}; border-radius: 12px; padding: 1px 9px; font-size: 12.5px; line-height: 1.5; background: {PAPER}; {extra}">{e(t)}</span>'


def reduced_panel(width):
    rows = "".join(f"""<div style="display: flex; gap: 8px; padding: 5px 0; border-top: 1px solid #E4DED0">
  <span style="flex: none; width: 7px; height: 7px; border-radius: 4px; background: {RES}; margin-top: 6px"></span>
  <div><div style="font-size: 13px; line-height: 1.3">{e(t)} <span style="color: {MUTED}">↗</span></div><div style="font-size: 11.5px; color: {MUTED}; margin-top: 1px">{e(m)}</div></div>
</div>""" for t, m in R_ROWS)
    also_chips = "".join(f'<span style="display: inline-block; border: 1.5px solid {INK}; border-radius: 12px; padding: 1px 9px; font-size: 12px; line-height: 1.45; background: {PAPER}">{e(nm)} <span style="color: {MUTED}">{n}</span></span>' for nm, n in also)
    ph = "".join(chip(c) for c in chip_clean)
    return f"""<div style="box-sizing: border-box; width: {width}px; padding: 14px 18px; display: flex; flex-direction: column; gap: 7px">
  <div style="font-size: 19px; line-height: 1.2; font-weight: 500">{e(R_TITLE)}</div>
  <div style="display: flex; justify-content: space-between; align-items: center; font-size: 13.5px"><span><b>{n_focus}</b>{e(R_COUNT[len(str(n_focus)):])}</span><span style="border: 1.5px solid {INK}; padding: 1px 8px; font-size: 12px; box-shadow: 2px 2px 0 {INK}">{R_ZOOM}</span></div>
  <div style="font-size: 12.5px; line-height: 1.45; color: {BODY2}">{e(summary)}</div>
  <div style="{EYEBROW}; font-size: 10.5px">{R_ALSO_HEAD.upper()}</div>
  <div style="display: flex; flex-wrap: wrap; gap: 5px">{also_chips}</div>
  <div style="{EYEBROW}; font-size: 10.5px">{R_PH_HEAD.upper()}</div>
  <div style="display: flex; flex-wrap: wrap; gap: 5px">{ph}</div>
  <div style="font-size: 14.5px; font-weight: 600; margin-top: 4px">{R_WORKS_HEAD}</div>
  <div>{rows}</div>
  <div style="font-size: 12.5px; text-decoration: underline">{R_MORE}</div>
</div>"""


# the reduced screen mock: the live canvas in Peter's state, a reduced bar, panel and strip
MAPW, BARH, PANW = 1344, 48, 340
win = list(range(months.index("2025-01"), months.index("2026-11") + 1))
hmax = max(res_m[m] + ind_m[m] for m in win)
SW, SH = 380, 34
bw = SW / len(win)
bars = "".join(
    f'<rect x="{i * bw + 0.5:.1f}" y="{SH - SH * (res_m[m] + ind_m[m]) / hmax:.1f}" width="{bw - 1.5:.1f}" height="{SH * ind_m[m] / hmax:.1f}" fill="{IND}"/>'
    f'<rect x="{i * bw + 0.5:.1f}" y="{SH - SH * res_m[m] / hmax:.1f}" width="{bw - 1.5:.1f}" height="{SH * res_m[m] / hmax:.1f}" fill="{RES}"/>'
    for i, m in enumerate(win))
MAP_BG = "#EEEADF"
mock = f"""<div data-frame="1" style="position: relative; width: {MAPW}px; height: 800px; flex: none; border: 1.5px solid {INK}; box-sizing: content-box; overflow: hidden; background: {MAP_BG}">
  <img src="img/r14-v3-canvas.jpg" alt="The live atlas-v3 map canvas in Peter's state, 4 Dec 2026: Society, social media, law and governance outlined, the works that say visualizations lit" style="position: absolute; left: -80px; top: {BARH}px; width: 1280px; height: 752px">
  <div style="position: absolute; left: 0; top: 0; width: {MAPW}px; height: {BARH}px; box-sizing: border-box; background: #E3E1D4; border-bottom: 1.5px solid {INK}; display: flex; align-items: center; gap: 12px; padding: 0 16px; font-size: 14px">
    <b style="font-weight: 600">AI Discourse Atlas</b><span style="color: {MUTED}">‹ ›</span>
    <div style="display: flex; align-items: center; gap: 6px; border: 1.5px solid {INK}; background: {PAPER}; padding: 4px 8px; width: 560px">
      {chip(region + "  ×", "background: " + YEL)}{chip(phrase + "  ×", "background: " + YEL)}<span style="color: {MUTED}; font-size: 12.5px; margin-left: auto">⌘K</span>
    </div>
    <span style="margin-left: auto; text-decoration: underline">Method</span>
  </div>
  <div style="position: absolute; left: {MAPW - PANW}px; top: {BARH}px; width: {PANW}px; height: {800 - BARH}px; background: #FBFAF6; border-left: 1.5px solid {INK}; overflow: hidden">{reduced_panel(PANW)}</div>
  <div style="position: absolute; left: 790px; top: 62px; font-size: 12px; line-height: 1.6; text-align: right">
    <div>Research <span style="display: inline-block; width: 8px; height: 8px; border-radius: 4px; background: {RES}"></span></div>
    <div>Industry and builders <span style="display: inline-block; width: 8px; height: 8px; border-radius: 4px; background: {IND}"></span></div>
    <div style="color: {MUTED}; font-size: 11px">Regions named by a model</div>
  </div>
  <div style="position: absolute; left: 290px; top: 704px; width: 420px; box-sizing: border-box; background: {PAPER}; border: 1.5px solid {INK}; padding: 6px 10px">
    <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px"><span>Jan 2025 to Nov 2026</span><span><u>All</u> · 2025 · 2026 · <b>Play</b></span></div>
    <svg width="{SW}" height="{SH}" viewBox="0 0 {SW} {SH}" style="display: block">{bars}</svg>
  </div>
  <div style="position: absolute; left: 950px; top: 650px; display: flex; flex-direction: column; gap: 6px">
    {''.join(f'<span style="display: block; width: 38px; text-align: center; border: 1.5px solid {INK}; background: {PAPER}; font-size: 12px; padding: 3px 0">{t}</span>' for t in ("Box", "+", "−", "Fit"))}
  </div>
  <div data-lab="1" style="position: absolute; left: 766px; top: 15px; background: {INK}; color: #FFFFFF; font-family: {MONO}; font-size: 11px; padding: 2px 6px">J2</div>
  <div data-lab="1" style="position: absolute; left: 900px; top: 652px; background: {INK}; color: #FFFFFF; font-family: {MONO}; font-size: 11px; padding: 2px 6px">J4</div>
  <div data-lab="1" style="position: absolute; left: 1246px; top: 15px; background: {INK}; color: #FFFFFF; font-family: {MONO}; font-size: 11px; padding: 2px 6px">J5</div>
  <div data-lab="1" style="position: absolute; left: 1300px; top: 253px; background: {INK}; color: #FFFFFF; font-family: {MONO}; font-size: 11px; padding: 2px 6px">J3</div>
  <div data-lab="1" style="position: absolute; left: 512px; top: 410px; background: {INK}; color: #FFFFFF; font-family: {MONO}; font-size: 11px; padding: 2px 6px">J1</div>
</div>"""

w0 = works[0]
hover_card = f"""<div style="border: 1.5px solid {INK}; background: {PAPER}; padding: 8px 10px; font-size: 12.5px; line-height: 1.35; box-shadow: 3px 3px 0 {INK}">
  <div style="font-weight: 600">{e(w0['title'])}</div>
  <div style="color: {MUTED}; margin-top: 2px"><span style="display: inline-block; width: 7px; height: 7px; border-radius: 4px; background: {RES}"></span> {e(w0['src'])} · {e(w0['date'])} · {e(w0['sig'])}</div>
  <div style="color: {MUTED}; margin-top: 2px">Click to open</div>
</div>"""
INTER = [
    ("J1", "Get it in one look", "Hover a dot: the item.", hover_card),
    ("J2", "Type my area", "Type in the one box. The place lights up; the panel lists the works, strongest first.", None),
    ("J3", "Wander next door", "Click a phrase or an “also said in” place. The focus hops; Back returns.", None),
    ("J4", "Name what I see", "Drag a box. The same panel: one sentence, the count, the works.", None),
    ("J5", "Check how it was made", "One “Method” link: how it was made, what it leaves out, the data.", None),
]
inter_html = "".join(f"""<div style="{CARD}; display: flex; flex-direction: column; gap: 6px; font-size: 13.5px">
  <div style="display: flex; gap: 8px; align-items: center"><span style="background: {INK}; color: #FFFFFF; font-family: {MONO}; font-size: 11px; padding: 2px 6px">{j}</span><b>{e(n)}</b></div>
  <div>{e(t)}</div>{x or ''}
</div>""" for j, n, t, x in INTER)

seg = lambda v, c: f'<div style="width: {100 * by_verdict[v] / TOTAL_TODAY:.2f}%; background: {c}; height: 100%"></div>'
stack = (f'<div style="display: flex; height: 14px; border: 1.5px solid {INK}; margin: 6px 0">'
         + seg("keep", INK) + seg("merge", YEL) + seg("move", "#C9C3B4") + seg("cut", RED) + "</div>")

b43 = HEAD.format(title="What stays", kicker="WHAT IS IT FOR · 43",
                  lede=f"Every element of atlas-v3 marked keep, merge, move or cut, judged against the five jobs on "
                       f"42. Today's panel holds {TOTAL_TODAY} words in your state; the reduced one {TOTAL_AFTER}. The "
                       f"whole screen goes from {SCREEN_TODAY} words to {SCREEN_AFTER}.")
b43 += f"""<div style="display: flex; gap: 18px; align-items: center; font-size: 13px; flex-wrap: wrap">{pill('keep', True)} stays as it is or nearly {pill('merge', True)} folds into another element {pill('move', True)} goes to the Method page or the jig {pill('cut', True)} goes</div>
<div style="font-size: 26px">The screen today</div>
<div data-frame="1" style="position: relative; width: {SC_W}px; height: {SC_H}px; flex: none; border: 1.5px solid {INK}; box-sizing: content-box"><img src="img/r14-peter-focus.png" alt="Peter's screenshot of atlas-v3, 4 Dec 2026: the region Society, social media, law and governance with the phrase visualizations, the jig open on the left and the panel on the right" style="position: absolute; left: 0; top: 0; width: {SC_W}px; height: {SC_H}px">{labs}</div>
<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px 18px">{zone_list}</div>
<div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px">
  <div style="{CARD}"><div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">The panel buries the works</div>{CAP['panel_above_fold_words']} words of the panel sit above the fold. The first work title starts at y {CAP['first_work_top']}, below the {CAP['viewport'][1]} px fold.</div>
  <div style="{CARD}"><div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">The map gets half the screen</div>Jig {Z['jig'][2]} px and panel {Z['panel'][2]} px leave {1280 - Z['jig'][2] - Z['panel'][2]} x 752 px for the map: {OPEN_PCT}% of the screen, before the legend, strip and intro sit on it.</div>
  <div style="{CARD}"><div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">Where the words go</div>Panel {TOTAL_TODAY}, jig {Z['jig'][4]}, time strip {Z['strip'][4]}, bar {CAP['bw']}, intro {Z['intro'][4]}: {SCREEN_TODAY} words before the map's own labels.</div>
</div>
<div style="{CARD}"><div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">Why what shows does not add up</div><ul style="margin: 0; padding-left: 18px; font-size: 13.5px">{adds_html}</ul><div style="font-size: 12px; color: {MUTED}; margin-top: 4px">From the audit lens (counted in the live page and the data on 4 Dec). These are fixes for the verify loop, not cuts.</div></div>
<div style="font-size: 26px; margin-top: 6px">The panel and bar, today and reduced</div>
<div style="display: grid; grid-template-columns: 1fr 372px; gap: 28px; align-items: start">
  <div style="{CARD}">
    <div style="display: flex; justify-content: space-between; align-items: baseline"><div style="font-size: 18px; font-weight: 600">Today: the panel, top to bottom</div><div style="{EYEBROW}">WORDS</div></div>
    <div style="font-size: 13px; color: {BODY2}">Keep {by_verdict['keep']} · merge {by_verdict['merge']} · move {by_verdict['move']} · cut {by_verdict['cut']} of {TOTAL_TODAY} words.</div>
    {stack}
    {today_html}
    <div style="font-size: 18px; font-weight: 600; margin-top: 16px">Today: the bar ({CAP['bw']} words)</div>
    <div style="display: flex; flex-direction: column; gap: 5px; margin-top: 6px">{bar_today_html}</div>
  </div>
  <div style="display: flex; flex-direction: column; gap: 10px">
    <div style="font-size: 18px; font-weight: 600">Reduced: {TOTAL_AFTER} words</div>
    <div style="border: 1.5px solid {INK}; background: #FBFAF6">{reduced_panel(370)}</div>
    <div style="font-size: 18px; font-weight: 600; margin-top: 6px">Reduced bar: {BAR_AFTER} words</div>
    <div style="border: 1.5px solid {INK}; background: #E3E1D4; padding: 8px 10px; font-size: 13px; display: flex; flex-wrap: wrap; gap: 6px; align-items: center"><b>AI Discourse Atlas</b><span>‹ ›</span>{chip(region + " ×", "background: " + YEL)}{chip(phrase + " ×", "background: " + YEL)}<span style="color: {MUTED}">⌘K</span><u>Method</u></div>
    <div style="font-size: 12.5px; color: {BODY2}; line-height: 1.45">Same state, same data. No tabs, no kicker, no method lines, no ids or rank lines. The works list moves up from below the fold.</div>
  </div>
</div>
<div style="font-size: 26px; margin-top: 6px">The reduced screen</div>
{mock}
<div style="display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px">{inter_html}</div>
<div style="border: 1.5px solid {INK}; background: {YEL}; padding: 12px 16px; font-size: 15px; line-height: 1.5"><b>Your choice:</b> the cut follows the four questions on 42. If research against industry stays a job, the count line keeps “{r_n} research, {i_n} industry” and Filter stays. If wandering is only yours, “also said in” and the phrases shrink to one row.</div>
<p style="margin: 0; font-size: 12.5px; line-height: 1.5; color: {FOOT}">Today's words: the innerText of the live atlas-v3 panel and bar at 1280 x 800 in Peter's state (read with agent-browser, 4 Dec 2026, design/round-4/capture_v11.json); the blocks above add up to the page's own count. The reduced panel is the same state's text with the cuts made; its words are counted the same way. Region names, the dot colours' counts and the time strip's bars come from atlas-v3/data.json. The map in the reduced screen is the live canvas in this state; its tag and the stray word are today's drawing. Made by design/round-4/make_boards_v11.py.</p>
"""
H43 = 4600
b43 += TAIL.format(h=H43)

for name, s in (("42-jobs.dc.html", b42), ("43-cut.dc.html", b43)):
    assert "{{" not in s and 'src="{' not in s and "—" not in s, name
    (OUT / name).write_text(s)
json.dump(NUMBERS, open(HERE / "data_v11.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in NUMBERS.items() if k != "hn"}, ensure_ascii=False))
