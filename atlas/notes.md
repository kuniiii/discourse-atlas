# Cluster Atlas

## Question

Where does HCI research sit inside what AI builders talk about, and what moves together over time? (Peter, 2 Dec
2026: "cluster atlas is the direction i want. making HN into ranges and decisions like that dilute anything temporal";
"the atlas concept from the first round was nicer UI and feature set, it became more limited".) Audience: designers
and engineers who build AI products, and HCI researchers. Spec: `atlas/SPEC.md`.

## What the page is

One page, `atlas/index.html` (3.48 MB, self-contained apart from Google Fonts), built from round 1's 06 The Field by
Meaning (UI, interaction, label placement, box summary, light-up, small maps, keyboard, self-test) and sketch B (data,
guards, cluster grounds, codes, pooled comparison wash), on the final corpus.

- **Map.** 16,967 items as 16,057 dots (910 arXiv preprints sit on their venue paper) on `corpus/map.json` positions,
  in source colours, over sketch B's 64 cluster grounds and 14 region outlines. Zoom and pan as 06: buttons, Ctrl or
  Cmd wheel (trackpad pinch), two-finger pinch, double click, keys; a plain wheel scrolls the page. Drag draws a box;
  Pan is a mode and Space-drag. Dots grow with zoom (06's sizes, 1.9 to 4.6 px radius).
- **Semantic zoom**, level shown and clickable top left: Regions (14, every one named) then Clusters (64, as many as
  fit; the selected, lit and box-listed ones first) then Phrases (per grid cell, 12 x 12 then 24 x 24) then Titles.
  Labels by code by default: region and cluster codes plus their top phrases. A region label wraps only between
  phrases, never inside one. "Names by a model" swaps in the model's names, with the violet diamond and the tag.
  06's placement: no overlaps, no crossed leaders, nothing on the box line or under the controls over the map.
- **Time.** A timeline under the map: 23 columns (Jan 2025 to Nov 2026), stacked by source family, one bar per work (a
  venue paper and its preprint once, in the month it first appeared), brushable, with presets (All, 2025, 2026, Last 6
  months, Last 3 months) and Play (a 3-month window stepping month by month). Dots outside the window fade, never
  vanish or move. Lit works show as dark bars. The shading, the panel, the box summary and the small maps follow the
  window. Keys: comma and full stop move the window, P plays.
- **Shade.** None (region greys); Research against builders (default, sketch B's pooled rule); one source against
  another (any of 24 groups against any, or all items); Change: each cluster's share in the window against its share
  in the 12 months before (all earlier months if fewer, and the text names the months), for a chosen side or source,
  rising and falling with a grey middle. The key has its own line, so the map never moves when the mode changes.
- **Panel, three tabs, opening on the starting box.** *Box*: 06's summary per source with shares of each source's
  items in the window, the total in works (a sentence says how many pairs the rows hold twice), the top item per
  source, the box's own timeline, clusters over-represented (lift, 10 items and 1.5 times), phrases that set it apart,
  the items ranked within their group, and Items, Zoom into it, Clear. It follows a drag live. With a lit set that has
  fewer than 5 items in the box, it also lists the set's top items outside the box. *Cluster*: B's panel (code,
  phrases by code, model name tagged, source mix in the window, the shade's comparison lines in whole weighted items,
  central items, its items with lit ones first) plus an **Over time** chart (share of each source's items in the
  cluster; lines for arXiv and Hacker News as 3-month rolling shares, the first two months dashed and lighter; one
  point per talk event, venue proceedings, YC batch and podcast quarter; hollow and lighter under 20 items; hover
  lists every point under the pointer with n of N) and the top 8 phrases, each with a line of its share of the
  cluster's items per quarter. *Lit*: what is lit, its timeline, a current's core phrases with quarter lines, where it
  sits, its items.
- **Light up.** One type-ahead over 14 regions, 64 clusters, 48 currents (labelled by their top core phrases), 24
  sources and all 4,104 kept phrases. With nothing typed it lists every region, cluster, current and source and the 30
  most common phrases, under kind headings. Typed results rank by kind, then word start, then size. It dims the rest
  without moving and closes when focus leaves it.
- **Small maps.** 06's hexagons with the box and the share inside it. By source (AI Engineer, Config, Hatch, YC, Hacker
  News, podcasts; CHI, UIST, DIS, IUI, C&C, PACM HCI, arXiv; under 100 items in the window says "few items") or by
  quarter (2025 Q1 to 2026 Q4, Q4 marked Oct and Nov; builders and research rows, pooled, so their counts are weighted
  items). A click lights the source or sets the window, and a line by the strip says what changed on the map above,
  with a button back to it.
- **Item card** on a dot click: title, source, date, link, signal and rank, the preprint link for a venue paper with
  one, the cluster (opens it), the phrases (light one up).
- **The address** holds the cluster, window, lit set, shade, box, zoom, names switch, small-map mode and tab.
- **Foot**: how the map is made, what it cannot show, links to the Atlas corpus and the Corpus table pages.

## What is computed and how

`atlas/build.py` (project venv) reads `corpus/` only and writes `data.json` (3.27 MB), then assembles the page with
`scripts/assemble.py`. The page's pure functions (between `PURE START` and `PURE END`) compute everything that follows
the window, the box or a lit set.

- **Grounds, codes, labels by code, pooled weights**: sketch B's code, unchanged (weighted binning on a 212 x 212 grid,
  owner cells, contourpy outlines; codes by size within region; arXiv 1,500 / 5,449 = 0.2753 and Hacker News 1,500 /
  4,696 = 0.3194 per item in pooled sides, a preprint of a venue paper 0).
- **Works and items.** A work is a venue paper with its arXiv preprint (one dot), or any other item. Counts that take
  each thing once count works, at the first of the pair's dates: the timeline, the box total, lit counts, "where it
  sits", the phrase tests (box and cells) and the phrase lines, with a pair's phrases merged. A dot is in the window
  when either date is. Each source's own rows and series count its own items at their own dates (an arXiv preprint of
  a venue paper is an arXiv item), as the corpus rule says.
- **Months.** Each item's `month` (0 = Jan 2025, 22 = Nov 2026). Pooled sides count a venue paper with a preprint at
  the earlier month; single sources count their own items at their own months.
- **Shares and comparison** (B's rule, inside the window): per cluster, (pooled weight + 0.5) / (side total + 0.5 x
  64); the wash is log2 of the ratio, full at 8 times (Change: full at 4 times). Hatched under 8 pooled weighted items
  on both sides together (the key says "weighted items" when a side is pooled).
- **Series for the charts** (43): 13 talk events (online recordings join their event, 06's rule), 12 venue-years, 8 YC
  batches (named "YC Spring 2025" and so on), 8 podcast quarters, and the two even streams. An event point sits at
  its items' mean month. Lines: items of the stream in the set over items of the stream, months m-2 to m.
- **Phrase lines**: per quarter, the works of the set (N) and how many carry the phrase (n); the line is n / N, each on
  its own scale; hollow under 20 works; hover gives n of N.
- **Box summary**: rows per source at each item's own month. Lift = observed / expected, expected = sum over the 6
  streams of box items of that stream x the cluster's share of that stream's items in the window. Phrases: weighted
  log-odds (Monroe, Colaresi and Quinn 2008, prior 0.1 x pooled counts of the window's works), z >= 1.96, in at
  least 3 box works, a phrase skipped when all its word stems are already listed. Ranks (06): 1 + items in the group
  with a strictly larger signal; views within a talk event, citations within a venue and year, points within Hacker
  News; arXiv, YC, podcasts and talks without views have no rank and come newest first (podcast views are not
  comparable across shows, so they never order a list).
- **Cell labels**: the same log-odds test, cell against all other items, on cells with at least 8 items that carry a
  phrase: 115 cells at 12 x 12, 292 at 24 x 24. Of the phrases that pass, those of two or more words lead, then single
  words, each by z; a phrase a neighbouring cell already shows on its two lines is left out unless nothing else
  passed. Single-word leads: 7 of 115 cells and 43 of 292 (before the chapter fix of 2 Dec: 4 of 105, was 25, and 30 of
  268, was 40).
- **Small maps**: pointy-top axial hexagons one 20th of the map wide (06), rounding half up; shaded by the share of the
  map's items (or pooled weight) in each hexagon at 0.5%, 1%, 2%.
- **Opening view**: the Box tab on the starting box, around the label of cluster 11a, the largest of the 5 clusters
  where research and builders are within 1.3 times (B's rule); the box is that anchor +- 0.05 (342 works, 365 items;
  before the chapter fix of 2 Dec the map put it at 10a, 531 works).

Guards in `build.py` (all pass): sketch B's against `counts.json` (total, lenses, every venue row, UIST about AI and
not, arXiv, Hacker News, YC, podcasts, talk families, research = venue + arXiv, twins on their paper, the cap, the fitted
set); plus every item has a month in Jan 2025 to Nov 2026; per-item months equal `counts.json` months; monthly totals
per lens sum to the lens totals; monthly totals per source (every one of the 35 `counts.json` rows) sum to the row's
n, and per year to its 2025 and 2026; series totals sum to their streams; every podcast show matches its row; every lit
set in the picker is non-empty; no title keeps an invisible character; data.json under 4.5 MB; the page under 6 MB.

## Decisions and why

- **Tabs in the panel (Box, Cluster, Lit), opening on Box.** Three long columns stacked in a 380 px panel would bury
  the second and third. The page opens on the starting box, as 06 did, so the first screen holds real items with links
  (first link at y 738 at 1280 x 900). Drawing a box opens Box at once, while dragging; clicking a cluster opens
  Cluster; choosing a phrase or current opens Lit.
- **Map, timeline and panel in the first screen.** The map takes the viewport height minus the timeline; at 1280 x 900
  the map runs 262 to 743 px, the timeline 743 to 892, the panel 261 to 893. The key to the map sits under the stage.
- **Works once, items in their own series.** Totals and phrase tests count works so a paper and its preprint do not
  count twice; per-source rows keep the corpus rule. The box says how many pairs its rows hold, so the two numbers do
  not look like a contradiction.
- **The panel and the small maps follow a window change one frame after the map.** The map and the timeline paint
  first; the small maps redraw only when they are on screen.
- **Change colours**: a deep red for rising and a steel blue for falling, a diverging pair with a grey middle.
- **Model names never by default.** Region marks are small squares (code), the violet diamond only with names on, and
  every place that shows a model's name (map, panel eyebrow, lists, picker headings, the find field) carries the tag.
- **No intervals, no hiding.** Every point is drawn; under 20 items it is hollow and lighter and says so on hover.

## What it cannot show

- Exact borders: 3,519 of 16,057 dots sit outside their own cluster's outline (10D clusters on a 2D map).
- Levels across sources: a venue paper carries 9.9 kept phrases on average, an arXiv preprint 10.4, a Hacker News
  title 1.2 (computed on the page). Compare shares within a source.
- What happened between events: an event point says what that event held.
- What a talk said: titles plus the channel's description.
- Hacker News AI stories whose AI angle is only in the article: the flag finds about 87% by title (stated in the foot,
  read from `corpus/work/ai-audit-history.json`).

## How it was checked (final run, 2 Dec 2026, after the review fixes)

**After the two reviews of the rebuild (2 Dec 2026, latest; `research/spoken.md`, "Review fixes").** The shade no
longer gives a ratio when a side has fewer than 8 (weighted) items in its window: the map stays grey and the key and
panel say "No UIST main papers in Apr 2025 to Jun 2025, so there is nothing to compare" (`compareSides` returns
`empty`). Shares under 0.5% read "under 0.5%"; a rank among the items with a signal says "with a citation count"
when some items have none; the foot names the podcasts' map line and both names notes. The model's names fit this
build by `scripts/corpus/names_guard.py`, which `build.py` runs first (6 currents and 1 region renamed, 5 lines
corrected).
- `.venv/bin/python atlas/build.py`: every guard passes; data.json 3,275,224 bytes, index.html 3,489,415,
  artifact.html 3,488,988.
- `.venv/bin/python atlas/checks/recompute.py`: **8,251 values, 0 differences**; the cases add Change on UIST main
  papers, with an empty base (Jul to Dec 2025) and both sides empty (Apr to Jun 2025), and check `empty`.
- Real browser (agent-browser, Chrome, 1280 x 900, session canon-reviewfix-1202, DOM only, no screenshots): 0 console
  errors and 0 page errors; no "null", "undefined" or "NaN" in the page text; no horizontal scroll.
  `window.atlasSelfTest()` ok, **31 steps**, 0 errors (`atlas/checks/selftest-browser.json`): the two new steps shade
  UIST against AI Engineer talks in Apr to Jun 2025 and Change on UIST for Jul to Dec 2025, and read the key and panel.
  Every label level still at 0 overlaps and 0 crossings, with and without names.

**Rebuilt after the chapter fix (2 Dec 2026, later).** YouTube's automatic chapters left the corpus
(`research/spoken.md`), so phrases, map, currents and names were rebuilt; the page code did not change, except that
the build's currents guard now follows `currents.json` (48) instead of a fixed 52.
- `.venv/bin/python atlas/build.py`: every guard passes; data.json 3,273,749 bytes, index.html 3,484,554,
  artifact.html 3,484,127.
- `.venv/bin/python atlas/checks/recompute.py`: **7,837 values, 0 differences** (node 103 ms), same cases.
- Real browser (agent-browser, Chrome, 1280 x 900, session ca-chapters, DOM only, no screenshots): 0 console
  messages and 0 page errors after the self-test; no "null", "undefined" or "NaN" in the page text.
  `window.atlasSelfTest()` ok, 29 steps, 0 errors (`atlas/checks/selftest-browser.json`): every label level at 0
  overlaps and 0 crossings; the picker lists 14, 64, 48, 24 and 30 under 5 headings and "agents" leads with AI
  agents, 1,009; the starting box holds 342 works; first render 547 ms on the first open after a browser launch;
  presets 47 to 52 ms to the painted map. The by-hand mouse and key checks below were not repeated.

The run before the chapter fix:

- `.venv/bin/python atlas/build.py`: every guard passes; data.json 3,282,641 bytes, index.html 3,493,446,
  artifact.html 3,493,019.
- `.venv/bin/python atlas/checks/recompute.py`: node runs the page's pure block on the real data.json for the cases in
  `atlas/checks/cases.json`; an independent Python recomputation from `corpus/` agrees on all **7,842 values, 0
  differences** (node 90 ms). Cases: 3 boxes x 2 windows (rows, denominators, the total in works and in items, lift,
  the 10 phrases with z, the top item and the first five of each list per source, the box's own timeline, two small
  maps); change for research, builders, arXiv and Hacker News in 3 windows (one with 3 months before it); research
  against builders in 2 windows; the time series of 10a, 6a, 2f and 12b for all 43 series, their phrase lines (n and N
  per quarter) and their source mix (rows and the pooled bar) in 5 windows; the timeline under the map for everything
  and for 4 lit sets (a current, a phrase, UIST, a region); lit counts in 5 windows; a current's core phrase lines;
  the small maps by quarter; 5 ranks; the first 8 podcasts, arXiv preprints and talks in list order.
- The comparison bites: putting each old bug back fails it (podcasts ordered by views 21 values, phrase lines at the
  own month 196, phrase lines counting pairs twice 163, source mix bar at the own month 11, timeline counting pairs
  twice 58, box total in items 6, box phrases per item 62, lit counts per item 87).
- Real browser (agent-browser, Chrome, 1280 x 900, session ca-fix2, no screenshots): 0 console messages and 0 page
  errors at load and after the self-test; no "null", "undefined" or "NaN" in the page text. `window.atlasSelfTest()`
  ok, 29 steps, 0 errors (`atlas/checks/selftest-browser.json`), in four runs in a row. It covers every label level
  with codes and names at 0 overlaps, 0 crossings, 0 crowded, 0 on the box line, 0 under the controls, 0 phrases split
  across lines; a box drag that starts on the Cluster tab and shows Box with the right count mid-drag and as it grows;
  Pan mode, Space-drag, Ctrl-wheel and a plain wheel; the picker's browse list (14, 64, 52, 24 and 30 under 5
  headings), its ranking ("agents" leads with AI agents, 1,039) and closing on focus out; lighting a region, cluster,
  current, source and phrase; every preset; a brush; Play for 3 steps; every shade mode; the cluster chart and a phrase
  line hover with n of N; small maps both ways with the note by the strip; a dot click pinning a venue paper with its
  DOI and arXiv links; the address round trip; the keyboard; a busy window change; Clear moving focus to "Bring back
  the starting box". By hand with the real mouse and keys: a drag from the Cluster tab showed Box 405, then 3,488 as it
  grew; Tab out of the picker closed it and focused the next control; Clear by click put focus on the restore button.
- Timings: first render 246 to 269 ms warm (560 ms on the first open after a browser launch); DOMContentLoaded about
  320 ms, first contentful paint about 56 ms. A window change: handler 8 to 15 ms, the map painted by 44 to 52 ms,
  the panel and small maps painted by 47 to 56 ms (each preset and the busy change, last run: 52, 51, 49, 48, 47, 47).

## Known weaknesses

- **Never looked at.** The session's screenshot budget was spent, so colours, density, label legibility and the look
  of the charts are checked by numbers only. The lead should look at it once.
- At full view 16,057 dots at 1.9 px crowd the centre; the wash under orange research dots lowers their contrast.
- At the Clusters level about 28 to 32 of the 64 labels fit in view; the rest are named by hover, the picker and the
  panel.
- A small event (Hatch 2026, 10 talks) can set the top of a cluster chart's axis; it is hollow and lighter but still
  stretches the scale.
- A venue paper and its preprint both appear in the box lists (once as a venue paper, once as an arXiv item), as the
  per-source rows count them; the total and the phrase test count the pair once.
- Change over a one-month window is noisy by nature; nothing smooths it.
- Pinch on a touch screen and the dark theme are written but not tried (the guard blocks phone widths).

## Review and fixes (2 Dec 2026)

Two independent reviews: `atlas/review-data.md` (data and method) and `atlas/review-ui.md` (interaction and design).
Every must-fix and every should-fix is applied. What changed, by item:

Data review, must-fix

1. Change text names its base period: "The share of research papers here is about what it was in Jan 2025 to Mar
   2025." The option reads "Change: the window against the 12 months before, or fewer".
2. Podcasts and every other unranked source come newest first; signal breaks ties only between ranked items. The rule
   moved into the pure block (`CA.byRank`) and the check compares list order.
3. A paper and its preprint count once, at the first appearance: the cluster's source mix bar (`CA.clusterMix`), the
   phrase lines (`CA.quarterShares`, phrases merged) and the timeline under the map (`CA.monthWorks`: 16,057 works, Apr
   2026 research now counts works first seen that month).

Data review, should-fix

1. Quarter small maps show weighted numbers on both lines ("584 weighted", "3.4% in box · 20"), the hover gives both
   weighted and raw counts, and the strip text says the counts are weighted.
2. The box total and the box phrase test count works; a sentence says how many pairs the rows hold.
3. Lit counts (tab, "N items in window", "Where it sits", the cluster labels' shares, the box note) count works.
4. Model names carry the tag everywhere: the box's over-represented list, "Where it sits", the picker's headings, the
   find field, the cluster panel's eyebrow.
5. Typed numbers now come from data.json or code constants: phrases per item by stream, the 30 runs
   (`meta.cur_runs`), 14 regions and 64 clusters, 1.3 and 8 times (`meta.even_ratio`, `meta.far_ratio`), "full at"
   (from the wash constant), the 12 months (`CA.BASE_MONTHS`), the start month, the months the last quarter holds.
6. A guard per source: every `counts.json` row's monthly totals sum to its n and to its 2025 and 2026 counts.
7. The source mix, the timeline totals and the lit counts are pure functions with cases in the node check; the quarter
   dish numbers were already pure (`CA.dishQuarter`) and checked.
8. The first two rolling points are lighter, the line to them dashed, and their hover says "1 month only" or "2
   months only".
9. The hatch says "under 8 weighted items" when a side is pooled.
10. The timeline tooltip writes names as they are ("Hacker News stories, YC companies").
11. YC batches read "YC Spring 2025" in charts and item rows (build.py maps the batch letters as the corpus rows do).

UI review, must-fix

1. Region labels wrap only between phrases (`CA.wrapUnits`); the self-test checks every line holds whole phrases.
2. The box summary follows a drag live: the panel switches to Box when the drag becomes a box, and the box is rounded to
   the data's grid while dragging so the count does not jump on release.

UI review, should-fix

1. The page opens on the starting box with its top items linked (first link at y 738).
2. Phrase lines show the share of the set's items per quarter that carry the phrase (n of N on hover, hollow under 20),
   so a cluster's own bursts no longer make every phrase look like it moves together.
3. The key has its own line: the map stays at 262 to 743 px in all four shade modes; the timeline's instruction sits
   in its head, and the timeline ends at 892 px.
4. The picker closes on focus out and its list is not a Tab stop.
5. The lede is one plain paragraph: what a dot is, what the colour means, drag a box, set a window.
6. Pooled counts are whole weighted items.
7. The chart is 236 px tall (was 176) and its hover lists every point within a few pixels of the nearest one.
8. A window change paints the map first and the panel a frame later; series and phrase lines are cached per set; the
   small maps redraw only when on screen. The self-test times the handler, the next painted frame and the settled
   frame: 47 to 56 ms settled (the review measured 89 to 104 ms to the first frame).
9. The box's count tag takes the first corner clear of the controls over the map; the self-test counts labels and the
   tag under those controls (0 at every level).
10. Phrases-level cells lead with a phrase of two or more words and skip a neighbour's phrase (single-word leads 4 of
    105 and 30 of 268).
11. Clear moves focus to "Bring back the starting box"; that button moves it back to Clear.
12. The picker lists every region, cluster, current and source with nothing typed, under kind headings, and ranks typed
    results by kind, word start and size.
13. A small-map click puts a line by the strip ("Hatch talks lit on the map above: 23 items ...") with a button back to
    the map.
14. "The shaded months are the window"; "(type: topic)" is gone; maps under 100 items say "few items".
15. build.py strips zero-width and direction marks from titles (P141) and guards that none is left.

Also fixed on the way: the picker list and small-map labels printed a stray "null" text node (a native
`replaceChildren` with a null argument); a quarter map's pressed state now follows the window at once.

Declined, with reasons

- **Bigger dots (06 drew 3.8 px).** 06 had about a fifth of these dots; at 16,057 dots, 3.8 px would cover the grounds
  and the centre. Dots still grow with zoom.
- **An "Inspired by" credits section (06).** Not in the spec's foot, and the project rule allows only links opened in
  this run; 06's links would have to be opened again.
- **A colour-mixing figure (06).** Not in the spec, and its method (k nearest neighbours of another lens) would need its
  own check; the foot already says to compare shares within a source.
- **Writing the address sooner than 250 ms.** The review noted a copy within 250 ms misses the last step; that delay
  keeps the history quiet during drags and play, and no reader copies that fast.
- **The data review's tie note** ("authoring system" and "image model" at the same z): not a bug; both orders are
  correct, and the two codes keep their own tie-breaks.

## 3 Dec 2026: rebuilt on the full-text map

- `corpus/map.json` is now the full-text map (corpus/README.md, "The map"); the titles build is in
  `corpus/work/attic-2026-12-03-titles/atlas/`. Names: 14 regions and 63 clusters named again by Claude (Opus 5.5).
- One cluster, 9h ("Mixed: prompting, intent and LLMs in HCI research", 64 items), owns no cell of the grounds, so it
  has no outline; build.py now allows up to two such clusters and prints them (it used to fail).
- The self-test and `checks/cases.json` named cluster 2f, which no longer exists; both now use 2c.
  `checks/recompute.py`: 8,281 checks, 0 fails. `window.atlasSelfTest()` on the box browser: ok, 31 steps, 0 errors
  (`checks/selftest-browser.json`). On the Mac headless Chrome one step fails ("the list stays open after focus leaves the
  picker") for the old titles build too, so it is that browser's focus handling, not this build.
