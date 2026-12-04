# Sketch D: Core and Fringe

> Shows the corpus before the 2 Dec 2026 chapter fix: its talks still carry YouTube's automatic chapters, and its phrases, map, currents and names are the older build (`research/spoken.md`, "Automatic chapters left"). Not rebuilt.

## Question

What does everyone carry, and what does only one side carry?

## What the page is

The 64 map clusters as circles in three rings (after PaperQuest's Read / To Read / Fringe zones). Centre: clusters
both sides carry. Middle ring: mostly builders. Outer ring: mostly research. Circle area is the weighted item count; a
thin ring around each circle splits it by source (arXiv in a paler research colour than venue papers). Pale circles
sit near a line; a dashed ring marks a cluster that changed ring from 2025 to 2026 beyond chance. The rule is printed
above the chart in one sentence, with the main caveat (how each side is pooled and capped) under it.

The angle of each circle is its direction from the centre of the 2D map, so map neighbours stay neighbours.

Interaction, "pick what you build": click circles (or search a phrase, then pick it) and the panel recomputes the
fringe for you: the research papers in outer-ring clusters nearest to the builder items of your picks, ranked, with
venue and date, each linked to its paper (and to its arXiv preprint when the venue paper has one), plus the picked
builder item it sits nearest to. The outer-ring circles that hold your fringe fill with research orange and show how
many of your papers sit there. Picks are chips that can be removed one by one or cleared. One tab stop into the
chart; arrow keys move between clusters, Enter picks. The page opens with "Coding, browser and computer-use agents"
picked.

## What changed for the final corpus (2 Dec 2026)

- The build checks the corpus against `corpus/counts.json` (total, lenses, arXiv, venue and Hacker News counts) in
  place of the old 6,538 guard, and checks that arXiv and Hacker News each weigh 1,500 and every preprint of a venue
  paper weighs 0. map.json's cluster lens counts leave preprints of venue papers out; the recount does too.
- Sides are pooled with `pool_weight` (methods rule 2). Builders: talks 1,539, YC 1,322, podcasts 184 and Hacker
  News 4,696 stories counted as 1,500: 4,545. Research: venue papers 2,867 and arXiv 5,449 preprints counted as
  1,500 (the 910 preprints of a venue paper count once, as that paper): 4,367. Circle area and the source ring use
  the same weights, so arXiv no longer fills the outer ring by volume.
- The interval for "near a line" uses the weights' own variance (sum of squared weights), not plain Poisson counts.
- The special cases are gone: no "news last 90 days" or "arXiv last 120 days" in the caveat or the footer. Both
  streams span the whole window.
- New, small: each tooltip gives the cluster's share of every source on its own (rule 1), and the ratio per year,
  2025 and 2026 to 30 Nov, with a 90% interval (rule 4: years, since venue papers arrive once a year). Each side
  keeps its whole-window mix of sources in both years (direct standardisation: talks are 28% of the 2025 builder
  side and 38% of the 2026 one), and a year's ratio shows only with 30 or more items in the cluster that year.
  Dashed when the ring differs and the two log ratios differ at z over 1.645: 3 clusters. Image, 3D and visual design
  tools (papers 1.0x the builder rate in 2025, 2.3x in 2026), LLM reasoning, intent and agents (builders 1.7x, then
  papers 2.9x), Human-AI teaming and collaboration (1.9x, then 3.4x).
- The fringe draws on every research paper in an outer-ring cluster, venue paper or arXiv preprint, and leaves out a
  preprint whose venue paper is in the corpus (the venue paper is shown, with an "also on arXiv" link). Embeddings are
  centred per lens on the fitted items, as `build_map.py --centre` now does. A Hacker News story counts 0.32 in a
  paper's score, as everywhere else. Only the 5,543 fringe papers some builder item reaches go into data.json.
- Phrase search: a phrase needs a weighted count of 3 among builder items (as the corpus's own phrase floor).
- Hacker News recall (rule 3): no AI share is shown; the footer says the flag catches about 87% of AI stories on
  titles, as an estimate with a band, and which clusters that may thin.
- Self-test: starts on cluster 17, clicks 14, then checks the ring counts, the dashed and pale marks against the
  data, and that every listed paper names its venue. It passes headless (linkedom, both index.html and
  artifact.html).

## What is computed (build.py)

- Per cluster: b and r, the weighted builder items and papers; ratio = (r / 4,367) / (b / 4,545). Centre 1/2 to 2;
  middle ring under 1/2; outer ring over 2. Result: 9 in the centre, 29 in the middle, 26 outside. 7 near a line.
- Robustness (`--diag`): counted on the capped set only (`in_fit`), one cluster changes ring (Voice agents and
  text-to-speech, near a line, centre to builders); counted with no weights (twins once), two change (Multi-agent
  systems, memory and RL to the centre; Probing and applying language models to the centre). The rings do not hang
  on the cap.
- Placement: target angle from the map, radius inside the ring by |log2 ratio|, then a collision pass (no overlaps;
  asserted). The largest turn from the map angle is 15 degrees.
- Fringe: for each of the 7,741 builder items, its 10 nearest among the 6,330 fringe papers by cosine, kept at 0.30
  or above (0.25% of all pairs reach it; 6,264 builder items have at least one). For all 3,446 builder items whose
  nearest paper in map.json `nn_other` is a fringe paper, that paper is among their 10 (asserted over 95%).

## One representative result, against the simplest alternative

`build.py --diag` prints the fringe for four picks. For "Coding, browser and computer-use agents" (349 builder
items) the 10-nearest list reaches 570 papers, against 105 for the simplest alternative (map.json's 3 nearest papers
per item, kept when in an outer-ring cluster). Its top 10 is half venue papers, half arXiv: Wide but Shallow (coding
agents in generative art), human-agent collaboration, an agentic teaching assistant, Multi-Agents are Social Groups
(PACM HCI), A Design Space for Live Music Agents (CHI), MapStory (UIST). That reads right for someone who builds
agents. "Enterprise AI agents and governance" surfaces human-AI teaming and agent governance papers (9 of 10 arXiv).

Weaker: "Claude Code and Claude models" (370 items, 340 of them Hacker News titles) gets visualization-code and
programming-education papers; short titles about a product find papers on shared words. "Practitioner lessons on
running agents" opens with an in-car agent paper.

What would make me revise it: a reader who builds coding agents finds the top 10 off topic more often than on; or a
venue-only list reads clearly better than the mixed one.

## What is rough

- Not checked in a real browser by me (labels, the dashed marks, the paler arXiv arc). Headless runs have no text
  measuring, so label placement is untested.
- The list is mostly arXiv for some picks (up to 9 of 10). There is no "venue papers only" switch.
- Hubs are not damped: one visualization survey is near 156 builder items.
- The per-year view lives only in tooltips and the dashed mark; there is no view of the rings by year.
- data.json is 2.70 MB (all 4,696 Hacker News stories are pickable builder items); close to the 3 MB line.
- The fringe is ranked by summed similarity only; citations are shown but do not rank.

## What it cannot show

- Finer time than years: venue papers arrive once a year, talks in bursts, YC in batches, podcasts are capped per
  quarter, 2026 ends on 30 Nov.
- Whose words: builders are one pooled side; the source ring and the per-source shares in the tooltip show the mix.
- Why a paper is near: similarity of one line of text. It finds shared wording, not shared ideas.
- Papers without AI count (206, UIST taken whole), as do 99 design talks without AI.

## Files

- `build.py` (run with `.venv/bin/python`, about 15 s; `--diag` for the comparison and robustness above),
  `data.json` (2.70 MB), `src/page.html`, `index.html` and `artifact.html` (written by `scripts/assemble.py`).
