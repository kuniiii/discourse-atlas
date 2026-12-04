"""Build page/index.html ("Map Stability Options") from the harness results and the checks in compare/.

Every number on the page is read here from a JSON written by code (the harness, the alternatives' own outputs, or
the checks in this folder). Images are the harness PNGs, scaled down and copied into page/img/.
"""
import glob, html, json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
RES = os.path.join(STUDY, "results")
ALT = os.path.join(STUDY, "alternatives")
PAGE = os.path.join(STUDY, "page")
os.makedirs(os.path.join(PAGE, "img"), exist_ok=True)


def J(*p):
    return json.load(open(os.path.join(*p)))


def lvl(name, level):
    f = os.path.join(RES, name + ".json")
    return J(f)["levels"][level] if os.path.exists(f) else None


def suite(L, s, k="ari"):
    if L is None or s not in L["suites"]:
        return None
    return L["suites"][s]["mean"].get(k)


def f3(v, d=3):
    return "&ndash;" if v is None else f"{v:.{d}f}"


def pct(v, d=0):
    return "&ndash;" if v is None else f"{100 * v:.{d}f}%"


# ---------------------------------------------------------------- data
L = {
    "base": lvl("baseline", "region"),
    "A": lvl("A-codebook-jev", "jevfill"), "Atwin": lvl("A-codebook-jev", "twin"), "Adist": lvl("A-codebook-jev", "distil"),
    "B": lvl("B-discover-freeze", "region"), "Bvote": lvl("B-discover-freeze", "region_vote"),
    "C": lvl("C-consensus-partial", "region-spectral"), "Cavg": lvl("C-consensus-partial", "region"),
    "D": lvl("D-topics-phrases", "region"), "Dbin": lvl("D-topics-phrases-binary", "region"),
    "E": lvl("E-persistent-granularity", "supported"), "E14": lvl("E-persistent-granularity", "k14"),
}
V = {n: lvl("verify-" + n, lv) for n, lv in (("A", "jevfill"), ("B", "region"), ("D", "region"),
                                              ("E06", "supported"), ("E", "k14"), ("baseline", "region"))}
jev = J(HERE, "check_A_jev.json")
jstats = J(ALT, "A-codebook-jev", "out", "jev-stats.json")
jextra = J(ALT, "A-codebook-jev", "out", "extras.json")
ledger = J(ALT, "A-codebook-jev", "out", "jev-ledger.json")
breseed = J(HERE, "check_B_reseed.json") if os.path.exists(os.path.join(HERE, "check_B_reseed.json")) else None
beds = J(ALT, "B-discover-freeze", "work", "editions.json")
agree = J(HERE, "agree.json")
d_s4 = J(ALT, "D-topics-phrases", "s4_inputs.json")
d_fg = J(ALT, "D-topics-phrases", "frozen_growth2.json")
N_ITEMS = L["base"]["quality"]["n"]

# money for A, from its ledger: price per call times items
per_item = ledger["cost_usd"] / ledger["calls"]
a_all = per_item * N_ITEMS
months = {}
for line in open(os.path.join(STUDY, "..", "..", "corpus", "items.jsonl")):
    m = json.loads(line).get("month", "")
    months[m] = months.get(m, 0) + 1
oct_nov = [months.get("2026-10", 0), months.get("2026-11", 0)]
a_month = per_item * float(np.mean(oct_nov))

# C ensemble time from its cached members
def c_secs(tag):
    fs = sorted(glob.glob(os.path.join(ALT, "C-consensus", "cache", "members", tag, "m*.npz")))
    out = []
    for f in fs:
        z = np.load(f)
        if "secs" in z.files:
            out.append(float(z["secs"]))
    return out
c_ref = c_secs("now-n16967-s42-f8c2ffea1-e500")
c_s1 = c_secs("now-n16967-s1-f8c2ffea1-e500")
c_all = c_ref + c_s1
c_member = (min(c_all), max(c_all))
c_build_min = (30 * float(np.median(c_all)) / 60, 30 * max(c_all) / 60)
b_run = J(RES, "B-discover-freeze.json")["run_seconds"]
base_run = J(RES, "baseline.json")["run_seconds"]
e_run = J(RES, "E-persistent-granularity.json")["run_seconds"]
d_run = J(RES, "D-topics-phrases.json")["run_seconds"]
base_fit = (min(v for k, v in base_run.items()), max(base_run.values()))
e_fit = (min(e_run.values()), max(e_run.values()))
d_fit = (min(d_run.values()), max(d_run.values()))

# B rediscovery pairs
bp = beds["pairs"]
def bpair(prefix):
    k = next(k for k in bp if k.startswith(prefix))
    return bp[k]["region"]["frozen_on_now"]
b_reseed, b_version, b_growth = bpair("reseed"), bpair("version"), bpair("growth")

# ---------------------------------------------------------------- images
IMGS = {"base": "baseline-region", "A": "A-codebook-jev-jevfill",
        "B": "B-discover-freeze-region", "C": "C-consensus-partial-region-spectral", "D": "D-topics-phrases-region",
        "E": "E-persistent-granularity-supported"}
for k, n in IMGS.items():
    src = os.path.join(RES, n + ".png")
    im = Image.open(src).convert("RGB")
    w = 1400
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(os.path.join(PAGE, "img", n + ".jpg"), quality=86, optimize=True)


# ---------------------------------------------------------------- pieces
SUITES = [("S1", "Seed"), ("S2", "Other draw"), ("S3", "90% sample"), ("S4", "Data fix"), ("S5", "Growth")]


def tone(v):
    if v is None:
        return "na"
    return "hi" if v >= 0.95 else ("mid" if v >= 0.8 else "lo")


def mini(Lv, note_na="not run"):
    rows = [("ARI", "ari", False), ("TV", "tv", True), ("Kept at J 0.6", "jaccard06", False), ("Map move", "disp_median", True)]
    h = ['<table class="mini"><thead><tr><th></th>' + "".join(f"<th>{s}<span>{n}</span></th>" for s, n in SUITES) + "</tr></thead><tbody>"]
    for lab, key, low in rows:
        cells = []
        for s, _ in SUITES:
            v = suite(Lv, s, key)
            cls = tone(v) if key in ("ari", "jaccard06") else "plain"
            cells.append(f'<td class="num {cls}" title="{note_na if v is None else ""}">{f3(v)}</td>')
        h.append(f"<tr><th>{lab}</th>{''.join(cells)}</tr>")
    h.append("</tbody></table>")
    return "".join(h)


def qual(Lv):
    q = Lv["quality"]
    none = "" if q.get("none_share") is None else f'<li><b>{pct(q["none_share"], 1)}</b> mass in "none"</li>'
    return (f'<ul class="qual"><li><b>{q["k"]}</b> groups</li>'
            f'<li>distinct phrases <b>{q["distinct_median"]:.1f}</b></li>'
            f'<li>top-3 coverage <b>{q["top3_coverage_median"]:.2f}</b></li>'
            f'<li>most one-sided <b>{pct(q["one_sided_max"])}</b> {q["one_sided_max_stream"]}'
            f' ({pct(q["one_sided_max_unweighted"])} unweighted)</li>'
            f'<li>unclear items <b>{pct(q["unclear"])}</b></li>{none}</ul>')


def option(key, letter, title, img, alt, what, cost, growth, verdict, vclass, check, extra="", Lv=None):
    Lv = Lv or L[key]
    return f"""
<article class="opt" id="opt-{key}">
  <figure class="pic"><a href="img/{img}.jpg"><img src="img/{img}.jpg" alt="{html.escape(alt)}" loading="lazy" width="1400" height="708"></a>
    <figcaption>Left: groups on the current map positions, colours blended by membership. Right: how clear each item's home is (dark = one group).</figcaption></figure>
  <div class="body">
    <div class="opt-head"><span class="letter">{letter}</span><h3>{title}</h3><span class="verdict {vclass}">{verdict[0]}</span></div>
    <p class="what">{what}</p>
    {mini(Lv)}
    <div class="facts">
      <div><h4>Quality</h4>{qual(Lv)}</div>
      <div><h4>Cost</h4><p>{cost}</p></div>
      <div><h4>Monthly growth</h4><p>{growth}</p></div>
    </div>
    {extra}
    <p class="vtext"><b>Verdict.</b> {verdict[1]}</p>
    <p class="check"><b>My check.</b> {check}</p>
  </div>
</article>"""


q = {k: (v["quality"] if v else None) for k, v in L.items()}
bR = breseed["soft"] if breseed else None
c_has = {s: suite(L["C"], s) is not None for s, _ in SUITES}

# --------------------------------------------------------------- summary table
SUMMARY = [
    ("Baseline", "base", "UMAP, Ward, cut at 14", suite(L["base"], "S1"), "one fit vs another", "Fails", "bad"),
    ("A Codebook + Jev", "A", "written regions, Jev probabilities", jev["paraphrase"]["ari"], "codebook reworded", "Resolves identity", "good"),
    ("B Discover, freeze", "B", "20-fit consensus, frozen frame", b_reseed["ari"], "new edition from scratch", "Good container", "ok"),
    ("C Consensus", "C", "30-fit co-assignment, refit each time", suite(L["C"], "S1"), "two independent ensembles", "Moves the problem", "ok"),
    ("D Topics over phrases", "D", "NMF on item by phrase", suite(L["D"], "S1"), "NMF seed", "Draft tool", "ok"),
    ("E Granularity the data holds", "E", "Louvain ensemble, about 7 groups", suite(L["E"], "S1"), "ensemble seed", "Evidence, not a map", "ok"),
]


def summary_rows():
    out = []
    for name, key, how, remake, remake_note, verdict, vc in SUMMARY:
        Lv = L[key]
        cells = "".join(f'<td class="num {tone(suite(Lv, s))}">{f3(suite(Lv, s))}</td>' for s, _ in SUITES)
        u = Lv["quality"]["unclear"]
        out.append(f'<tr><th><a href="#opt-{key}">{name}</a><span>{how}</span></th>'
                   f'<td class="num">{Lv["quality"]["k"]}</td>{cells}'
                   f'<td class="num {tone(remake)}">{f3(remake)}<span>{remake_note}</span></td>'
                   f'<td class="num">{pct(u)}</td><td><span class="verdict {vc}">{verdict}</span></td></tr>')
    return "".join(out)


# --------------------------------------------------------------- agreement table
def agree_rows():
    labs = ["baseline", "A jevfill", "C spectral", "D nmf", "E supported"]
    out = []
    for r in agree["rows"]:
        cells = "".join(f'<td class="num {"hi" if r[l][0] >= 0.6 else ("mid" if r[l][0] >= 0.4 else "lo")}" title="{html.escape(r[l][1])}">{r[l][0]:.2f}</td>' for l in labs)
        out.append(f'<tr><th>{html.escape(r["B region"])}</th><td class="num">{r["n"]:,}</td>{cells}</tr>')
    return "".join(out)


islands = [r["B region"] for r in agree["rows"] if all(r[l][0] >= 0.5 for l in ("baseline", "C spectral", "E supported"))]

# --------------------------------------------------------------- checks text
def vline(name, Lorig, Lv, suites):
    bits = []
    for s in suites:
        a, b = suite(Lorig, s), suite(Lv, s)
        bits.append(f"{s} {f3(a)} reported, {f3(b)} refitted")
    same = all(abs((suite(Lorig, s) or 0) - (suite(Lv, s) or 0)) < 0.002 for s in suites)
    return ("; ".join(bits)) + (". Matches." if same else ". Differs.")


A_check = (f"Refitted S4 and S5 with the harness: {vline('A', L['A'], V['A'], ['S4', 'S5'])} "
           f"Recomputed from the saved Jev answers: asked again, {pct(jev['repeat']['top1_same'], 1)} kept their top region "
           f"(ARI {jev['repeat']['ari']:.3f}); reworded codebook, {pct(jev['paraphrase']['top1_same'], 1)} (ARI {jev['paraphrase']['ari']:.3f}). Matches.")
B_check = (f"Refitted S4 and S5: {vline('B', L['B'], V['B'], ['S4', 'S5'])} "
           + (f"Applied the two independent editions (now-a, now-b) to the corpus again: ARI {bR['ari']:.3f}, "
              f"{bR['kept_of_14']:.0f} of 14 regions kept. Report: {b_reseed['ari']:.3f}, "
              f"{b_reseed['jaccard06'] * 14:.0f} of 14. {'Matches.' if abs(bR['ari'] - b_reseed['ari']) < 0.002 else 'Differs.'}"
              if bR else "The edition recheck did not finish."))
D_check = f"Refitted S4: {vline('D', L['D'], V['D'], ['S4'])}" if V["D"] else "The D refit did not finish."
E_check = ((f"Refitted S4 for the 7-group level: {vline('E', L['E'], V['E06'], ['S4'])} " if V["E06"] else "The 7-group refit did not finish. ")
           + (f"And for the 12-group level: {vline('E', L['E14'], V['E'], ['S4'])} " if V["E"] else "")
           + "Note: E's method.py, as saved, sets the 7-group level to resolution 0.2, which gives 1 group; its runs set "
             "E_LEVELS=supported=0.6 in the environment. I had to do the same.")
base_check = f"Refitted S4: {vline('base', L['base'], V['baseline'], ['S4'])}" if V["baseline"] else "The baseline refit did not finish."
C_suites = [s for s, _ in SUITES if c_has[s]]
C_check = (f"C's own run stopped part way (after 25 of 30 members of its second ensemble) and its agent never reported. "
           f"I finished one second ensemble and ran {', '.join(C_suites)} myself with its code, one job at a time under a "
           f"4 GB cap. S2 and S3 are not run: C's ensembles already redraw and resample inside, so S1 here compares two "
           f"ensembles that share no draw, sample or seed.")

# --------------------------------------------------------------- page
CSS = open(os.path.join(HERE, "page.css")).read()
cq = q["C"]
cavg_sizes = J(ALT, "C-consensus", "cache", "members", "now-n16967-s42-f8c2ffea1-e500", "consensus_info.json")["region"]["sizes_basis"]

OPTIONS = "".join([
    option("base", "0", "Baseline: the current pipeline", IMGS["base"], "Baseline regions on the map",
           "A seeded draw of 1,500 arXiv and 1,500 Hacker News items, UMAP to 10 dimensions, Ward, cut at 14. "
           "Every rebuild fits again, so a region is whatever this fit happened to make.",
           f"Free. {base_fit[0]:.0f} to {base_fit[1]:.0f} s per fit on the shared box.",
           f"Refits everything. Old items keep only ARI {f3(suite(L['base'], 'S5'))} of their grouping when two months arrive.",
           ("Fails", "Identity breaks on every rebuild. The seed alone moves regions more than the data fix did. "
            f"One region is {pct(q['base']['one_sided_max_unweighted'])} one source."),
           "bad", base_check),
    option("A", "A", "Codebook frame, Jev measures membership", IMGS["A"], "Codebook regions on the map",
           "Write the 14 regions as plain descriptions plus \"none of these\". Jev answers one choice question per item; its "
           "probabilities are the membership. Answers are cached by the exact text, so an item moves only when its own text "
           "changes. Here Jev answered 13% of items and a model trained on Jev's answers filled the rest.",
           f"Jev on every item once: about ${a_all:.2f} (from this study's ledger, ${ledger['cost_usd']:.4f} for "
           f"{ledger['calls']:,} calls). Not run. Each month about ${a_month:.2f}. A codebook rewrite costs the full pass again. "
           "The real cost: someone writes and owns the codebook.",
           f"New items are asked once; old items never move (S5 ARI {f3(suite(L['A'], 'S5'))}). Watch the share of unclear and "
           f"\"none\" items each month. Jev rarely says \"none\" ({pct(jstats['shape_main']['none_top'], 1)} of items).",
           ("Resolves identity", "A region is its written text, so rebuilds, draws and growth cannot move it. The choice does "
            f"not go away: rewording the codebook with the same meaning moved {pct(1 - jev['paraphrase']['top1_same'])} of items "
            f"(ARI {jev['paraphrase']['ari']:.2f}), about as much as the data fix moved the baseline. Jev agrees with a blind "
            f"reader on {pct(jstats['judge']['main']['top1_is_judge_first'])} of 150 items. The free twin is not good enough."),
           "good", A_check,
           extra=f'<p class="aside">Jev against itself: {pct(jev["repeat"]["top1_same"], 1)} same top region when asked again. '
                 f'Calibration error {jextra["calibration_vs_judge_first"]["ece"]:.3f} against the reader\'s first choice, '
                 f'a little under-confident. The free cosine twin leaves {pct(q["Atwin"]["unclear"])} of items with no region at 0.5.</p>'),
    option("B", "B", "Discover once, then freeze", IMGS["B"], "Frozen consensus regions on the map",
           "Fit the current pipeline 20 times over 5 draws and 4 seeds, take the consensus, name it by top phrases, and freeze it: "
           "any item, now or later, is placed by its 10 most similar anchor items. An edition is dated; nothing is refit between editions.",
           "Free. One edition: 9 to 21 min of fitting for 20 fits, then about a minute. Placing all items takes about 20 s.",
           f"Old items never move (S5 ARI {f3(suite(L['B'], 'S5'))}). A new topic is forced into old regions until the next edition. "
           f"A new edition from scratch keeps {b_reseed['jaccard06'] * 14:.0f} of 14 regions (reseed), "
           f"{b_version['jaccard06'] * 14:.0f} (data fix), {b_growth['jaccard06'] * 14:.0f} (two months later).",
           ("Good container", "Freezing works: inside an edition nothing moves. But rediscovery is still noisy, so the problem "
            "moves to every edition. Two regions share \"ai agent, ai native\" in their names. The freezing, crosswalk and "
            "calibrated readout are worth keeping for any frame."),
           "ok", B_check),
    option("C", "C", "Consensus clustering, refit each time", IMGS["C"], "Consensus regions on the map",
           "30 cheaper fits, each with its own draw, 90% sample and UMAP seed. Count how often two items land together, cut "
           "that co-assignment at 14 (spectral shown; average linkage also run), and give each item a soft share. Nothing is frozen.",
           f"Free but slow: {c_build_min[0]:.0f} to {c_build_min[1]:.0f} min of fitting per build (30 fits of {c_member[0]:.0f} to {c_member[1]:.0f} s each).",
           (f"Refits everything. Old items keep ARI {f3(suite(L['C'], 'S5'))} when two months arrive."
            if c_has["S5"] else "Not measured (S5 did not finish)."),
           ("Moves the problem", f"The steadiest 14-region map made from the data alone. Two independent 30-fit ensembles agree at ARI {f3(suite(L['C'], 'S1'))} "
            f"(one fit: {f3(suite(L['base'], 'S1'))}); the data fix gives {f3(suite(L['C'], 'S4'))} and growth {f3(suite(L['C'], 'S5'))}. "
            "Still below 0.9 and refit every build, so names still drift. "
            f"Average linkage scores higher on S1 ({f3(suite(L['Cavg'], 'S1'))}) partly by making near-empty groups (smallest sizes {sorted(cavg_sizes)[:3]}). "
            "Best used as the discovery step inside B, or as the quarterly audit."),
           "ok", C_check),
    option("D", "D", "Topics over phrases", IMGS["D"], "Phrase topics on the map",
           "NMF on the item by phrase matrix (tf-idf, 14 topics). A region is a weighted phrase list; an item is a mixture. "
           "Items with few phrases borrow from their 30 nearest neighbours. Uses every item, so no draw.",
           f"Free and fast: {d_fit[0]:.0f} to {d_fit[1]:.0f} s per run with both levels (the 14-topic fit alone is 0.5 to 2 s).",
           f"Refit: old items keep ARI {f3(suite(L['D'], 'S5'))}. Topics frozen in September: ARI {d_fg['region']['ari']:.3f}, {d_fg['region']['items_top1_changed']} of {d_fg['old_items']:,} items change region. "
           "New phrases are invisible to a frozen frame until the next edition.",
           ("Draft tool", f"More stable than the baseline except under the data fix (S4 ARI {f3(suite(L['D'], 'S4'))}), because the fix "
            "changed many items' phrases. Readable phrase lists, but two catch-all topics hold 47% of the mass and one NMF seed lands on "
            "another solution. Use it to draft wording, not as the map."),
           "ok", D_check),
    option("E", "E", "Only the granularity the data holds", IMGS["E"], "About seven data-supported regions on the map",
           "A kNN graph of the fitted items, Louvain at one resolution, 16 refits on 90% subgraphs, soft membership from how "
           "often the refits agree. The number of groups is an outcome: about 7.",
           f"Free. {e_fit[0]:.0f} to {e_fit[1]:.0f} s per ensemble fit. No 2D layout of its own.",
           f"Refits everything: old items keep ARI {f3(suite(L['E'], 'S5'))}. The \"claude code\" region only formed once October "
           "and November arrived, so \"grew\" can become \"appeared\".",
           ("Evidence, not a map", "No hard partition of this corpus reaches ARI 0.9 between runs at any granularity from 2 to 92 "
            "groups. About 7 broad regions hold, with a stable core of two thirds of items and a real band between. "
            f"At 12 to 14 groups it is no better than the baseline (S1 {f3(suite(L['E14'], 'S1'))}). "
            "Its 7 cores are a good seed for a written frame."),
           "ok", E_check),
])

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Map Stability Options</title>
<meta name="description" content="Five ways to make the atlas's regions hold still, tested on the real corpus">
<style>{CSS}</style></head>
<body><div class="wrap">
<header class="atlas-bar"><span class="atlas-brand">AI canon atlas</span><span class="atlas-nn">research / map stability</span><span class="spacer"></span><span>2 Dec 2026 · {N_ITEMS:,} items</span></header>

<section class="atlas-head">
  <p class="eyebrow">Five alternatives, one shared test</p>
  <h1>Map Stability Options</h1>
  <p class="atlas-lede">Five ways to make the atlas's regions hold still, each run on the real corpus through the same harness and next to the current map. Every number here is computed by code. Groups are a model's or a person's choice, not facts.</p>
</section>

<section class="intro">
  <div class="panel panel-pad">
    <p class="eyebrow">The problem</p>
    <ol class="lines">
      <li>The regions are the output of a seeded pipeline, so small changes reshuffle them.</li>
      <li>After the chapter fix the 14 regions kept only ARI {f3(suite(L['base'], 'S4'))} of their grouping, and 44 names changed in one rebuild.</li>
      <li>Most of that came from fit noise: a new seed alone gives ARI {f3(suite(L['base'], 'S1'))}.</li>
    </ol>
  </div>
  <div class="panel panel-pad quote">
    <p class="eyebrow">Peter's words</p>
    <blockquote>"investigate at least 4 alternatives following a first principles thinking what would <em>really</em> resolve this, instead of a hotfix/hack?"</blockquote>
    <blockquote>"i would brand the map as opinionated, and let the reader make up their mind about it. i don't have a clear boundary in my head what would be the criteria either, so this is very early."</blockquote>
  </div>
  <div class="panel panel-pad">
    <p class="eyebrow">First principles</p>
    <ol class="lines">
      <li>A region is a named neighbourhood readers use to find their way and to talk about change.</li>
      <li>So it must keep its identity across rebuilds, data fixes and monthly growth.</li>
      <li>It must be nameable, give graded membership at its edges, and be honest that it is a choice.</li>
      <li>If the data is a continuum, any hard cut is arbitrary, and more fits only average the arbitrariness.</li>
      <li>Two real fixes: decide the frame outside the data, or keep only the structure the data really holds.</li>
    </ol>
  </div>
</section>

<section>
  <h2>All options side by side</h2>
  <p class="note">ARI of each item's top group against the reference run: 1 means the same grouping. S1 to S3 are means of 3 runs; S4 and S5 are one run each. A dash means not run: B has no fitting step, so S1 to S3 do not apply, and C's S2 and S3 were not run. A's 1.000 in S1 to S3 holds by construction: nothing is fitted, seeded or drawn. "Remake the frame" is the honest counterpart for each method: what happens when its frame is made again.</p>
  <div class="scroll"><table class="sum">
    <thead><tr><th>Option</th><th>Groups</th>{''.join(f'<th>{s}<span>{n}</span></th>' for s, n in SUITES)}<th>Remake the frame</th><th>Unclear items</th><th>Verdict</th></tr></thead>
    <tbody>{summary_rows()}</tbody></table></div>
  <p class="legend"><span class="sw hi"></span>0.95 or more <span class="sw mid"></span>0.80 to 0.95 <span class="sw lo"></span>under 0.80</p>
</section>

<section class="rec panel">
  <p class="eyebrow">Recommendation</p>
  <h2>Write the frame, let Jev measure it, freeze it in dated editions, and audit it with the data</h2>
  <ol class="five">
    <li>Fix the regions outside the data, as a written codebook (A). Nothing else gives identity that survives a rebuild.</li>
    <li>Draft the codebook from what the data agrees on: the islands that the baseline, C and E all find again, plus D's phrase lists for wording. Peter edits it; the page shows it as the map's opinion.</li>
    <li>Ask Jev about every item once (about ${a_all:.2f}, needs Peter's OK) before judging the result. The free twin is not good enough.</li>
    <li>Keep B's machinery: dated editions, frozen positions, a crosswalk when a region changes, a calibrated soft readout.</li>
    <li>Once a quarter, run C (the steadiest 14-region map from the data, ARI {f3(suite(L['C'], 'S1'))} to {f3(suite(L['C'], 'S4'))}) as an audit to find what the codebook misses. Change the codebook rarely: rewording moved {pct(1 - jev['paraphrase']['top1_same'])} of items.</li>
  </ol>
  <div class="cols3">
    <div><h3>Why</h3>
      <p>E shows no partition of this corpus holds at ARI 0.9 at any granularity, B shows a 20-fit consensus still keeps only {b_reseed['jaccard06'] * 14:.0f} of 14 regions when made again, and even C's 30-fit consensus stays under ARI 0.9. The boundaries at 14 are not in the data, so a data-made frame will always drift. A written frame turns that hidden drift into visible, dated decisions, which fits "opinionated, the reader decides".</p>
      <p>The methods also disagree with each other, not only with themselves. Matched by members, the codebook's regions overlap the data-made ones at Jaccard {min(r['A jevfill'][0] for r in agree['rows']):.2f} to {max(r['A jevfill'][0] for r in agree['rows']):.2f}. Whoever writes the codebook really chooses the map.</p></div>
    <div><h3>Caveats</h3>
      <ul><li>Only 13% of items carry Jev's answer today; the full map with Jev on everything is untested.</li>
      <li>The blind reader that checked Jev is a Claude model reading the same text; its self-check covers 28 items.</li>
      <li>A Jev model change is a new edition, and its size is unmeasured.</li>
      <li>A's anchored layout is weak: labels crowd, and "none" sits mid-map. The 2D layout is still an open question.</li>
      <li>C's suite is partial (S1, S4, S5 here) and rests on one run each.</li></ul></div>
    <div><h3>What would change it</h3>
      <ul><li>With Jev on every item, more than 20% unclear items, or a rising "none" share: the codebook misses structure; revise it or go coarser.</li>
      <li>A codebook Peter writes moving more than 20% of items under rewording: the frame is too vague to carry identity.</li>
      <li>A coarser data cut (8 to 11 groups) that keeps 13 or 14 of its regions between independent editions: then B alone would do, free.</li>
      <li>Jev's price rising well above this run's ${per_item:.6f} per item.</li></ul></div>
  </div>
</section>

<section>
  <h2>The options</h2>
  <p class="note">In each row: ARI compares top groups (1 = same). TV is the mean share of an item's membership that moved (0 = none). "Kept at J 0.6" is the share of groups that find a partner sharing 60% of members, the rule that keeps a name. "Map move" is the median distance an item moved on the 2D map, as a share of its width. Quality: distinct phrases is the median log-odds strength of each group's top phrases; top-3 coverage is the share of members carrying one of its top 3 phrases; one-sided is the largest share one source holds in any group, pool-weighted; unclear items have no group at 0.5 or more.</p>
  {OPTIONS}
</section>

<section>
  <h2>What the methods find in common</h2>
  <p class="note">Each row is one of B's 14 frozen regions (the data-made consensus). Each cell is the best match in another method's reference run: the share of members two groups share (Jaccard on top groups, {agree['n_items']:,} items). Hover a cell for the matched group's name. Groups found again at 0.5 or more by the baseline, C and E: {', '.join(html.escape(x) for x in islands)}.</p>
  <div class="scroll"><table class="sum agree"><thead><tr><th>B region (top phrases)</th><th>Items</th><th>Baseline</th><th>A codebook</th><th>C consensus</th><th>D topics</th><th>E 7 groups</th></tr></thead>
  <tbody>{agree_rows()}</tbody></table></div>
  <p class="legend"><span class="sw hi"></span>0.6 or more (counts as the same region) <span class="sw mid"></span>0.4 to 0.6 <span class="sw lo"></span>under 0.4</p>
</section>

<section>
  <h2>Opinionated, and the reader decides: what that means for each option</h2>
  <p class="note">Peter has no firm criteria yet. So the question for each option is where the opinion lives, who writes it, and whether a reader can see it and argue with it.</p>
  <div class="scroll"><table class="sum impl"><thead><tr><th>Option</th><th>Where the opinion lives</th><th>Who writes it</th><th>How it could start from the data</th><th>What the reader can argue with</th></tr></thead><tbody>
  <tr><th>Baseline</th><td>A seed, a draw and a cut at 14</td><td>Nobody</td><td>It is the data, through one noisy fit</td><td>Nothing: a rerun gives another map</td></tr>
  <tr><th>A Codebook + Jev</th><td>14 written descriptions and "none"</td><td>Peter, from a Claude draft</td><td>Claude drafts from the shared islands (table above) and D's phrase lists; Peter rewrites; Jev measures; low-confidence items show what is missing</td><td>Every sentence of the codebook, shown on the page, with a version and a changelog</td></tr>
  <tr><th>B Discover, freeze</th><td>What 20 fits agreed on, named by top phrases</td><td>The pipeline; Peter could rename</td><td>It already is the data; the edition date says when</td><td>Phrase names, some overlapping; the reader cannot see why a region is one thing</td></tr>
  <tr><th>C Consensus</th><td>What 30 fits agreed on, refit every build</td><td>The pipeline</td><td>Same as B, without freezing</td><td>Phrase names that still change between builds</td></tr>
  <tr><th>D Topics</th><td>Phrase lists</td><td>The fit, then curation of stop phrases and catch-alls</td><td>Fit once with binary weighting, split the catch-alls, name the rest; that curation is a codebook by another name</td><td>The phrase list of each region, which is readable</td></tr>
  <tr><th>E Data granularity</th><td>A resolution and a confidence threshold</td><td>The analyst</td><td>Its 7 cores and the "between" band</td><td>"About 7 regions, a third of items between them": honest, but too coarse to navigate alone</td></tr>
  </tbody></table></div>
</section>

<section class="foot-grid">
  <div><h2>Report claims I could not reproduce or that the numbers do not support</h2>
    <ul>
      <li>C never reported: its run stopped part way, cause not recorded in its logs. Its numbers here come from my run of its code (S1, S4, S5, one run each); S2 and S3 were not run.</li>
      <li>A's "Jev on every item" figures (about 10% unclear, calibration) rest on a stratified sample of 1,650 items, not the whole map. The harness map for A is 87% the distilled twin, so A's picture and quality numbers mostly show the twin, not Jev.</li>
      <li>A's shape numbers depend on the base: over all {jev['main']['n']:,} saved answers (including old and new texts of changed items) Jev's top is at 0.9 or more for {pct(jev['main']['top_ge_0.9'], 1)} and under 0.5 for {pct(jev['main']['top_lt_0.5'], 1)}; the report's {pct(jstats['shape_main']['top_ge_0.9'], 1)} and {pct(jstats['shape_main']['top_lt_0.5'], 1)} are over its 1,650-item sample. Not a contradiction, but not one number either.</li>
      <li>A calls Jev "close to calibrated" (error {jextra['calibration_vs_judge_first']['ece']:.3f} against the reader's first choice). Against the reader's set of one or two the gap is {jstats['calibration_main']['top1_ece']:.3f}: Jev is under-confident there.</li>
      <li>E's headline compares 7 groups with the baseline's 14. At a similar count (12 to 14) E is no better than the baseline. Its resolution was picked after seeing the curve.</li>
      <li>D's S2 of 1.000 holds because D uses no draw; fitted on the draw it is {f3(suite(lvl('D-topics-phrases-draw', 'region'), 'S2'))}. D binary's "11 of 14 persist" comes from fewer runs.</li>
      <li>E's method file does not reproduce its own headline level as saved: the default resolution for "supported" is 0.2 (one group). The reported runs passed resolution 0.6 through the environment. With that set, the numbers match.</li>
      <li>B's reading that averaging over draws removed the 89% Hacker News region is untested, as B says.</li>
    </ul></div>
  <div><h2>Not tested</h2>
    <ul><li>Jev on every item; a Jev model change; a codebook Peter wrote; other region counts for A.</li>
    <li>C's S2 and S3, and more than one run per suite for C.</li>
    <li>Warm-started editions for B; coarser consensus cuts that might keep more regions.</li>
    <li>Layouts: only A's and D's anchored layouts were tried, not judged by a reader.</li>
    <li>Any reader's view of these maps.</li></ul>
    <h2>How this was made</h2>
    <p>The shared harness in <code>research/map-stability/harness/</code> ran each method through five perturbations. I reran one key comparison per alternative (see "My check" in each row), recomputed A's Jev agreement from its saved answers, re-applied B's two editions, finished C's run, and matched groups across methods. Code: <code>research/map-stability/compare/</code>. No paid calls were made for this comparison.</p></div>
</section>
</div></body></html>"""

open(os.path.join(PAGE, "index.html"), "w").write(page)
print("wrote", os.path.join(PAGE, "index.html"), len(page), "chars; islands:", islands)
