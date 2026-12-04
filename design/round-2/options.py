"""The nine options as data: written once here, rendered into options.json (read by build_boards.py for the Main
board and each board's note band) and options.md. Numbers in the prose come from numbers.json.

Usage: .venv/bin/python design/round-2/options.py
"""
import json, pathlib

HERE = pathlib.Path(__file__).resolve().parent
N = json.load(open(HERE / "numbers.json"))


def s(k):
    return N[k]["shown"]


DIMS = [
    dict(id="D1", name="Front door", range="full map / map + headline / what moved / essay / query"),
    dict(id="D2", name="Soft regions", range="tints / contours / tiles / names only / none"),
    dict(id="D3", name="Time", range="strip / change shade / small multiples / inside a region"),
    dict(id="D4", name="Method shown", range="foot / margin / drawn into marks / essay"),
    dict(id="D5", name="Tool or publication", range="instrument / reference atlas / editorial"),
    dict(id="D6", name="Identity and voice", range="lab / cartographer / news desk / console / reading list"),
    dict(id="D7", name="Phone", range="static image / reflow / essay / list"),
    dict(id="D8", name="Shared link", range="state in address / region / phrase / edition / query"),
    dict(id="D9", name="Weight, first paint", range="one big file / picture first / summaries first / columns"),
]

LAYERS = {
    "main": [
        dict(name="L0 Glance", unit=f"the whole field: {s('works')} works, {s('regions')} regions",
             asks="What is this a map of, where did it come from, what moved? Answered in ten seconds, no method needed."),
        dict(name="L1 Region", unit="one written region, its core and its edge",
             asks="What lives here, how sure is the grouping, who carries it, how did it move?"),
        dict(name="L2 Phrase", unit=f"{s('phrases_multi')} two- and three-word phrases",
             asks="Which phrases define this place, and which rise and fall together?"),
        dict(name="L3 Work", unit="one talk, paper, story, company or episode",
             asks="What is it, where does it sit, what is near it? Link out to the source."),
    ],
    "cross": [
        dict(name="Time", asks="When did it grow or fade, with what? Months, never bands; thin points lighter with n."),
        dict(name="Find and light up", asks="Type a title, phrase or source; it lights in place, nothing moves."),
        dict(name="Method", asks="One place, linked from every number: sources, rules, stability, limits, credits."),
        dict(name="Share", asks="The address holds the view, with a readable title for the link."),
    ],
}

BAR = [
    dict(id="A1", text="Says what it is in the first screen: what a dot is, what near means, where the data comes from."),
    dict(id="A2", text="Map and time both in the first screen at 1280 x 800."),
    dict(id="A4", text="Two or three findings up front, computed by code, each one click from its works, with n of N."),
    dict(id="A5", text="Find yourself: type part of a title, open its card in under 100 ms."),
    dict(id="B3", text="Regions admitted as soft: a written codebook with measured agreement, stated on the page."),
    dict(id="B4", text="Every label a model made is tagged; the classifier's error on a hand-checked sample is shown."),
    dict(id="B5", text="Every share with its own denominator; thin points drawn lighter, never hidden."),
    dict(id="C1", text="No pipeline diary, ids or jargon in visitor copy; nothing that reads as generated."),
    dict(id="C5", text="Who made it, when, with which tools; credits for the sources."),
    dict(id="D1", text="At most 1.5 MB over the wire, map within 1.5 s, layout shift at most 0.1."),
    dict(id="D8", text="Works on a phone at 375 px."),
    dict(id="E1", text="Data download, public code and method page, every view a link."),
]

OPTS = {
    "01": dict(nn="01", slug="plate", name="The Plate",
               idea="A cartographer's plate: one quiet, beautiful map with soft region tints, names set in the land, a legend and an index.",
               pos=dict(D1="The full map as a plate, one plain sentence above it",
                        D2="Soft tints that blend where works are split",
                        D3="A monthly strip under the plate, with presets",
                        D4="A legend beside the map; the full method one link away",
                        D5="Reference atlas: legend, index of regions",
                        D6="Cartographer's atlas: serif, paper, small capitals",
                        D7="The plate as a still image, then the region index",
                        D8="The whole state in the address (as today)",
                        D9="The plate as a picture first, dots after"),
               hn_meets="says what a dot, near and the sources are in the first screen (A1); a still picture paints at once (D1).",
               hn_risk="no finding up front (A4): a beautiful map that leaves the visitor asking so what.",
               effort="M: today's page re-skinned on codebook regions, plus a pre-rendered plate.",
               keeps="map, semantic zoom, box summary, light-up, timeline, address",
               drops="research-against-builders default, cluster codes, small maps on the first screen"),
    "02": dict(nn="02", slug="what-moved", name="What Moved",
               idea="The map shaded by change, with the phrases that rose and fell set where they live, under a headline computed from the data; a new edition each month.",
               pos=dict(D1="A computed headline over the map shaded by change",
                        D2="No region shapes; regions as a table of shares",
                        D3="Change is the default: last 6 months against the 12 before",
                        D4="One line under each list; rules in one foot line",
                        D5="Editorial: few controls, one story per screen",
                        D6="News desk with dated editions",
                        D7="Headline, the two lists, then a still map",
                        D8="A dated edition, then a page per phrase",
                        D9="One shaded picture plus labels; works per phrase"),
               hn_meets="opens on findings computed by code, each with its works (A4); phrases, not words; a dated link per edition (E1).",
               hn_risk="change swings with event months and thin phrases (B6); the lists pull toward a first layer that is not the map.",
               effort="M: the Change shade exists today; needs editions, phrase pages and a minimum-weight rule argued on the page.",
               keeps="Change shade, phrase lines, timeline, light-up, address",
               drops="box summary on the first screen, research-against-builders default, small maps"),
    "03": dict(nn="03", slug="sure-unsure", name="Sure and Unsure",
               idea="Each region drawn only where the model is sure of it: contour lines at 50 and 80 percent membership, the split and homeless works left visible.",
               pos=dict(D1="The map plus three numbers: clear, split, no clear home",
                        D2="Contour lines at 50% and 80% membership",
                        D3="Inside a region and on its borders only",
                        D4="Uncertainty drawn into the marks; method one line under",
                        D5="Scientific figure: white, dense legend",
                        D6="Neutral data lab",
                        D7="The three numbers and the region table; map as a still",
                        D8="One page per border and per region",
                        D9="Contours as vectors, dots after"),
               hn_meets="answers the sceptic first: soft regions admitted, agreement measured, borders with both probabilities (B3, B4).",
               hn_risk="reads as a methods figure with no finding about AI itself (A4); contours look busy across the whole map.",
               effort="M: the codebook data exists (Codebook Map); contours and border pages are new.",
               keeps="box summary, light-up, item card, address",
               drops="cluster grounds and outlines, shade modes, small maps"),
    "04": dict(nn="04", slug="words-map", name="The Words Map",
               idea="The phrases are the map: every two- and three-word phrase set where its works sit, sized by use, coloured by change; dots only when you zoom in.",
               pos=dict(D1="A map made of phrases, no dots until zoom",
                        D2="Region names only, small and pale; no shapes",
                        D3="Colour and weight of type carry change",
                        D4="A one-line key; method in the foot",
                        D5="Typographic publication, almost no chrome",
                        D6="Typographic, after the State of Neuroscience map",
                        D7="A ranked phrase list per region",
                        D8="One page per phrase",
                        D9="Phrase positions first (small), works on zoom"),
               hn_meets="gets it in one look (A1); phrases are the unit Peter asked for; a tiny first payload (D1).",
               hn_risk="no finding stated (A4); can read as a word cloud (which words are hidden?); phrase positions move with every refit (B3).",
               effort="M: phrase placement and zoom levels exist; the typographic layout and change colours are new.",
               keeps="semantic zoom labels, light-up, phrase timelines",
               drops="dots on the first layer, shades, box summary up front, small maps"),
    "05": dict(nn="05", slug="eight-quarters", name="Eight Quarters",
               idea="The same map eight times, one per quarter, so time is the layout and nothing animates.",
               pos=dict(D1="Eight small maps, one per quarter",
                        D2="A faint outline of the whole map; region shares in a table",
                        D3="Time is the layout: small multiples",
                        D4="A note on why quarters differ in size",
                        D5="Data lab grid",
                        D6="Neutral data lab",
                        D7="Quarters stack in one column",
                        D8="A quarter, opened",
                        D9="Eight small pictures first"),
               hn_meets="honest time: every quarter drawn, shares not counts (B5).",
               hn_risk="small maps are hard to read (A1); quarters are event-shaped (a conference, a proceedings) and can be misread as trends.",
               effort="S: the atlas already has small maps by quarter; this promotes them.",
               keeps="small maps by quarter, timeline, region shares",
               drops="the big map as front door, box summary, shades"),
    "06": dict(nn="06", slug="neighbourhoods", name="Neighbourhoods",
               idea="An equal-tile map: hexagon neighbourhoods coloured by the region most of their works belong to, light to load and built to reflow on a phone.",
               pos=dict(D1="A tile map of neighbourhoods",
                        D2="Each tile takes the region on top, paler when mixed",
                        D3="Per tile, a monthly line when opened",
                        D4="The tile rule in one line; method page",
                        D5="Product UI, middle density",
                        D6="Modern civic data site",
                        D7="Tiles turn to portrait; the same tiles",
                        D8="One link per tile and per region",
                        D9=f"{s('tiles_n')} tile summaries first, works per tile"),
               hn_meets="works on a phone by design (D8); light and fast (D1); legible at a glance (A1).",
               hn_risk="tiles hide single works and outliers; the tile size is a constant to argue (B6); tile maps can look generic.",
               effort="M: a new tile build and tile pages; reuses phrases and items.",
               keeps="light-up, item card, phrases, address",
               drops="dots on the first layer, semantic zoom, box drag"),
    "07": dict(nn="07", slug="start-here", name="Start Here",
               idea="A guidebook: fourteen numbered pins on the map, each with the one work that sits most squarely in its region, and a reading list per region.",
               pos=dict(D1="The map with 14 numbered pins and a start-here work each",
                        D2="Pale dots by region; pins at region centres",
                        D3="In the reading list only: share before and after",
                        D4="One line on how a start-here work is picked",
                        D5="Guidebook: a map with a numbered key",
                        D6="A reading list with a point of view",
                        D7="The key as a list, the map as one figure",
                        D8="One page per region's reading list",
                        D9="Map picture and 14 works first"),
               hn_meets="leads back to the papers, the project's purpose; every link is real (C3).",
               hn_risk="the pick reads as an editor's taste, and most typical is not best (B6); time is thin.",
               effort="S: typical works exist in the codebook build; needs a reading-list page.",
               keeps="item card, region panel, links",
               drops="shades, box summary, small maps, the timeline on the front"),
    "08": dict(nn="08", slug="field-guide", name="Field Guide",
               idea="An essay first: four computed findings, each a figure you can open, then the whole map is yours.",
               pos=dict(D1="An essay opening with four computed findings",
                        D2="Dots by region in the first figure; regions explained in words",
                        D3="A slope chart and co-moving lines inside the essay",
                        D4="The essay teaches the method by showing it",
                        D5="Long-form publication",
                        D6="Editorial, with a byline",
                        D7="The essay scrolls; figures are stills",
                        D8="A section anchor, then the open map",
                        D9="Text and four pictures first, map on request"),
               hn_meets="findings up front with numbers (A4); a person's byline (C5); reads well on a phone (D8).",
               hn_risk="prose invites the generated-text charge (C1) unless Peter writes it; the map becomes a second page, against map first.",
               effort="M: the four figures exist here; the words have to be Peter's.",
               keeps="the map, as the last section; computed charts",
               drops="the map as front door, most controls on first view"),
    "09": dict(nn="09", slug="console", name="Console",
               idea="An engineer's instrument: a query field over a dark map, counts and works at once, the address is the query, the payload shown in a status line.",
               pos=dict(D1="A query field over a dark map",
                        D2="Regions only as a filter; dots by source",
                        D3="Bars by month for the query",
                        D4="The query grammar and payload numbers in a status line",
                        D5="Dense instrument, keyboard first",
                        D6="Engineer's console, mono",
                        D7="The query field and the result list; map hidden",
                        D8="A query string anyone can read and edit",
                        D9="Binary columns, works streamed per query"),
               hn_meets="find yourself in one keystroke (A5); every view a readable link (E1); performance shown, not claimed (D1).",
               hn_risk="says little to a newcomer (A1); reads as a developer tool, not a map of design; no finding.",
               effort="L: a query parser, binary data and a new layout.",
               keeps="light-up (as a query), item lists, address, timeline",
               drops="semantic zoom labels, shades, box summary, the light theme"),
}

# dimension ids S1..S9 (the HN bar uses D1..D9 for its performance checks)
for d in DIMS:
    d["id"] = "S" + d["id"][1:]
for o in OPTS.values():
    o["pos"] = {"S" + k[1:]: v for k, v in o["pos"].items()}
LEAD, RUNNER = "02", "04"
R = [p["p"] for p in N["rising"]["value"]]
RB = json.load(open(HERE / "robustness.json"))
RB_WEAK = ", ".join(f"{r['p']} ({r['kept_in']} of 9)" for r in sorted(RB["up"] + RB["down"], key=lambda r: r["kept_in"])[:4])
F = [p["p"] for p in N["falling"]["value"]]


def main():
    out = dict(OPTS)
    out["_dims"] = DIMS
    out["_layers"] = LAYERS
    out["_bar"] = BAR
    out["_lead"] = LEAD
    out["_runner"] = RUNNER
    json.dump(out, open(HERE / "options.json", "w"), indent=1, ensure_ascii=False)
    md = [MD_HEAD]
    for k in sorted(OPTS):
        o = OPTS[k]
        md.append(f"## {o['nn']} {o['name']}{'  (lead)' if k == LEAD else ('  (runner-up)' if k == RUNNER else '')}\n")
        md.append(f"{o['idea']}\n")
        md.append("| Dimension | Position |\n| --- | --- |")
        for d in DIMS:
            md.append(f"| {d['id']} {d['name']} | {o['pos'][d['id']]} |")
        md.append("")
        md.append(f"- **Meets the HN bar:** {o['hn_meets']}")
        md.append(f"- **Risks failing:** {o['hn_risk']}")
        md.append(f"- **Effort:** {o['effort']}")
        md.append(f"- **Keeps from today's page:** {o['keeps']}.")
        md.append(f"- **Drops:** {o['drops']}.")
        md.append(f"- **Boards:** `{o['nn']}-{o['slug']}.dc.html`" + EXTRA.get(k, "") + "\n")
    md.append(MD_LEAD)
    (HERE / "options.md").write_text("\n".join(md))
    print("options.json and options.md written")


EXTRA = {"01": ", `01-plate-region.dc.html` (a region opened)",
         "02": ", `02-what-moved-phrase.dc.html` (a phrase opened)",
         "03": ", `03-sure-unsure-border.dc.html` (a border opened)",
         "06": ", `06-neighbourhoods-phone.dc.html` (390 px)",
         "07": ", `07-start-here-region.dc.html` (a reading list)",
         "08": ", `08-field-guide-phone.dc.html` (390 px)",
         "09": ", `09-console-query.dc.html` (a second query)"}

MD_HEAD = f"""# AI Discourse Atlas: nine options (round 2)

Written 2 Dec 2026, at night, by an agent. Nothing here is Peter's decision unless it is in quotation marks. The
design space (dimensions and layers) is in SPACE.md; the bar every option is judged against is research/hn-bar.md
(short form on the Main board). "AI Discourse Atlas" is a working name.

All nine are drawn on the real data: {s('works')} works ({s('items')} items; a preprint sits on its venue paper),
{s('regions')} regions from the written codebook v1 with Jev's membership (names are a draft), Jan 2025 to Nov 2026.
"Change" everywhere means a share in {s('window_rec')} against the share in {s('window_base')}, pooled (arXiv and
Hacker News count as 1,500 works each). Every number on a board is in numbers.json, recomputed by build_numbers.py.

Each option takes one position on each of the nine dimensions, written in the same words, so two options compare row
by row. They differ in stance, not in colour.

What every option must carry whatever its stance (from the HN bar, not repeated below): a title search on every
page (A5), a maker and credits line (C5, E4; the wording of the maker line is Peter's call), data, code and method
links (E1 to E3), "near means similar in meaning, the axes mean nothing" on the map (A3), no ids or pipeline notes
in visitor copy (C1, C2), and a hand-checked error rate for Jev's membership (B4), which the project does not have
yet: today it has agreement on a second asking ({s('repeat_top1')} same top region), not accuracy.
"""

MD_LEAD = f"""## Lead pick and runner-up (an agent's, not Peter's)

**Lead: 02 What Moved.** It closes the bar's second-ranked gap, a finding up front (A4), without giving up the map:
the map is the front door, shaded by change, with phrases (two and three words, his unit) set where their works sit.
It makes time the default reading rather than a control, which is his "time first class" verdict, and it gives a
shared link something to be: a dated edition, then a page per phrase with its works and the phrases that move with it
(co-movement, not who came first). The headline is computed: in {s('window_rec')} against the year before,
{R[0]}, {R[1]} and {R[2]} rose fastest; {F[0]}, {F[1]} and {F[2]} faded. It is also light to paint (one shaded picture and labels).

What would make me revise it: if the change ratios did not hold when the window moves by a month or the minimum
weight changes (B6), the headline would be noise and 04 or 01 should lead. Tested tonight (robustness.py, 9 runs:
windows ending Sep, Oct and Nov 2026, minimum weights 10, 15 and 25): {RB['up_stable']} of the 16 rising and
{RB['down_stable']} of the 9 falling phrases stay in their list in at least 5 of the 9 runs. The six phrases in the
headline stay in {min(r['kept_in'] for r in RB['up'][:3] + RB['down'][:3])} or more. Weakest: {RB_WEAK}. So the
headline holds; the tail of each list does not, and the page should show only phrases that pass this test. Event months matter: coding agents had {s('ca_peak_n')} works in {s('ca_peak_month')},
{s('ca_peak_src_n')} of them talks from {s('ca_peak_src')}, so every phrase page should show the source split.

**Runner-up: 04 The Words Map.** It is closest to the State of Neuroscience map Peter loved and it makes phrases the
map itself. It loses to 02 on the finding (A4) and on stability: phrase positions move with every refit (B3). The two
combine well: 02's change colours on 04's typographic map is a likely final, with 03's contours as the region layer
(L1) and 06's tiles as the phone strategy.

## What each option keeps for the layers

- L0 Glance: 02 (change map and headline), with 04's type as the labelling style.
- L1 Region: 03's core-and-edge contours and border pages, or 01's region page.
- L2 Phrase: 02's phrase page (works by source per month, what moves with it, where it sits).
- L3 Work: today's item card, with a find-by-title field (A5) that every option needs.
- Phone: 06 (tiles turn to portrait) or 08 (the findings as stills).
"""

if __name__ == "__main__":
    main()
