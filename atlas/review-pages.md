# Page check after the 2 Dec rebuild

2 Dec 2026, about 10:00. Checker who did not build the pages. Pages built at 09:46 (data.json, index.html and the
context files all carry that time). Served from the project root with `python3 -m http.server` on 127.0.0.1:58867.
Real Chrome at 1280 x 900 through agent-browser, one session (`atlas-pagecheck-1202`), closed at the end. No
screenshots. Evidence comes from the DOM, the console, a recorder on the map canvas that logs every fillText and
leader line the page paints, and my own recount from `atlas/data.json` in Python.

## Verdict

All three pages load clean and pass their self-tests. The atlas numbers I recounted match data.json exactly. One
must-fix is a method fault, not a crash: the shade compares a source that has no items in the window, and the page
then prints and paints a ratio that comes only from the smoothing prior. The context files read well, with two
should-fixes in now.md.

| Page | Console errors | Page errors | Self-test | undefined / NaN / null | Horizontal scroll |
| --- | --- | --- | --- | --- | --- |
| Cluster Atlas, `atlas/index.html` | 0 | 0 | ok, 29 steps, 0 errors | 0 / 0 / 0 | none (1280 = 1280) |
| Atlas corpus, `corpus/page/index.html` | 0 | 0 | ok, 17 steps, 0 errors | 0 / 0 / 0 | none |
| Corpus table, `corpus/table/index.html` | 0 | 0 | ok, 14 steps, 0 errors | 0 / 0 / 0 | none |

The text checks ran at rest and again after the self-test and my own clicks (atlas in Change mode with a box, table
with T1's panel open). Console and page errors were read after every page's run, not only at load.

## Must-fix

### 1. The shade gives a ratio when one side has no items in the window

Where: `atlas/src/page.html`, `sideStats` sets each cluster's share to (weight + 0.5) / (total + 0.5 x 64). With a
total of 0 every cluster gets 1/64, and `ratioText` and the map wash treat that flat prior as data.

Seen in the browser. Shade "One source against another" (the default pair is UIST main track against AI Engineer
talks), window Apr 2025 to Jun 2025, cluster 11a open. The panel says:

> AI Engineer talks are 5.8 times as common here as UIST main papers, each against its own total.
> UIST main papers, Apr 2025 to Jun 2025: 0 of 0 (0%).
> AI Engineer talks, Apr 2025 to Jun 2025: 30 of 304 (9.9%).

5.8 is (30.5 / 336) / (1/64): the prior, not a comparison. The map does the same. The hatch only covers clusters with
fewer than 8 items on both sides together, so 12 of the 64 clusters are washed "more AI Engineer talks" at 1.8 to 5.8
times against no UIST papers at all (my recount).

How often: UIST items sit in only two months (206 in Sep 2025, 251 in Nov 2026). So 17 of the 21 three-month windows
that Play steps through have no UIST paper, and the default "one source against another" map is wrong in all of them.
The same holds for every event source (each venue, each talk event, each YC batch) and for Change: with Change on
UIST and window Apr to Jun 2025 the panel says "The share of UIST main papers here is about what it was in Jan 2025
to Mar 2025" over "0 of 0" and "0 of 0". A window from Sep 2025 against a base with no UIST would wash every
cluster that has UIST papers as "rising".

Fix: when a side has 0 items (or fewer than a floor, say 8 weighted) in the window or the base, do not compute a
ratio. Leave the map grey, say "No UIST main papers in Apr 2025 to Jun 2025" in the key and the panel, and let the
self-test cover one empty-side window.

## Should-fix

### 2. now.md prints huge ratios for phrases that had no items before

`context/now.md`, "Phrases rising in Hacker News titles": `jev (10, 103.1x), decision models (9, 93.2x)`. My count
of Hacker News titles before 4 Sep 2026: 0 with "jev", 0 with "decision model". The ratio comes from the +0.5 in
`phrase_rise` (`scripts/context/context_feed.py`, line 288). A writing agent will quote "103 times". Print these as
"new: 10 now, 0 before" and sort them apart from the real risers.

### 3. now.md links off-topic papers to the builders' currents

"Recent research inside the builders' top currents" takes the first three arXiv papers by date that list the current
anywhere among their currents (`context_feed.py`, about line 301). Arxiv abstracts carry many phrases, so the picks
often miss:

- Open source, open models and inference: "Smartphone-Aided VR Exergames for HIIT" and "Seeing Is Not Knowing ...
  Mental Health Inference from Youth Social Media Conversations".
- Frontier models, RL and benchmarks: "A Frame-Level View and Image-Quality Annotation Tool for Fetal
  Echocardiography".
- Retrieval, memory and knowledge graphs: the VR exergames paper again.

Rank by how strongly a paper sits in the current (its share of phrases in that current, or its main current only),
not by date.

### 4. "under 1%" is printed for shares below 0.5%

`pct()` in `atlas/src/page.html` (line 859) returns "under 1%" when x < 0.005. So in the 2025 window the box row reads
"2 YC companies, under 1% of 560" (0.36%) while 7 of 1,322 reads "0.5%" and 5 of 762 reads "0.7%". True but
inconsistent. Say "under 0.5%".

### 5. Rank denominators differ from the series totals

The box and panel say "#19 of 876 by citations, CHI 2026" while the cluster timeline tooltip says "CHI 2026: 59 of
880". 4 CHI 2026 papers have no citation count, so 876 is the ranked set. Say "of 876 with a citation count", or rank
against 880 with the unknowns last.

### 6. Talk text after the chapter cut (corpus, not a page bug)

The rebuild did what it set out to do. Talks with chapters went from 1,477 to 778 and podcasts from 163 to 152
(`corpus/work/attic-2026-12-02/items.jsonl` against `corpus/items.jsonl`). T1's old automatic chapters ("When to build
an agent", "Keeping agents simple") are in none of `atlas/data.json`, `corpus/page/data.json`,
`corpus/table/data.json` or `corpus/table/detail.json`. The table panel for T1 now shows no chapters.

What is left is thinner, and for some talks it is mostly a speaker bio. T1 "How We Build Effective Agents" now has
the phrases computer science, agentic systems, applied AI, startups, enterprises and meta, from Barry Zhang's bio. A
rough rule (bio-like sentences such as "Previously", "holds degrees", "is a member of") hits 124 of the 750 talks
that have text and no chapters. Link removal also leaves dangling tails in 15 talks and episodes ("Learn more at 
Barry is ...", "find him at  everywhere"). Worth a look before the talk phrases are trusted for currents: bios are
the channel's words, but they describe the speaker, not the talk.

## What I checked on the atlas, and what came back

**Labels, from the paint.** I wrapped the map canvas's fillText, setTransform and stroke and measured every painted
text run (measureText bounds), then clicked each level button for real.

| Level | Text runs | Leaders | Overlaps | Outside the canvas | Leader crossings | Leaders through text | Under the HTML controls |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Regions | 39 | 1 | 0 | 0 | 0 | 0 | 0 |
| Clusters | 79 | 6 | 0 | 0 | 0 | 0 | 0 |
| Phrases | 28 | 0 | 0 | 0 | 0 | 0 | 0 |
| Titles | 26 | 0 | 0 | 0 | 0 | 0 | 0 |
| Regions, names by a model | 46 | 4 | 0 | 0 | 0 | 0 | 0 |
| Clusters, names by a model | 81 | 9 | 0 | 0 | 0 | 0 | 0 |
| Phrases and Titles, names on | 28, 26 | 0 | 0 | 0 | 0 | 0 | 0 |

The self-test agrees: 0 overlaps, crossings, crowded labels, labels on the box line, labels under the controls and
split phrases at every level.

**Starting box against data.json.** meta.box [0.4675, 0.3725, 0.5675, 0.4725], all months. Page and my recount agree:
342 items (365 rows, 23 venue papers with their preprint), talks 30 of 1,539 (1.9%), venue papers 62 of 2,867 (2.2%),
arXiv 130 of 6,359 (2%), HN 136 of 4,696 (2.9%), YC 7 of 1,322 (0.5%), podcasts 0 of 184. Over-represented: 11a 267
here at 19.3 times (13.86 expected), 11b 63 at 5.1 times; 8c (11 at 1.48) rightly left out. 11a is the largest
cluster with pooled research and builders within 1.3 times (ratio 1.095), as the box's note says.

**Windows against data.json** (box items, then per source n of N):

| Window | Page | My recount |
| --- | --- | --- |
| 2025 | 175; 10/495, 28/1,219, 65/2,922, 81/1,945, 2/560, 0/90 | same |
| 2026 | 172; 20/1,044, 34/1,648, 65/3,437, 55/2,751, 5/762, 0/94 | same |
| Last 6 months | 98; 12/689, 14/621, 38/1,733, 35/1,607, 1/422, 0/56 | same |
| Last 3 months | 46; 0/76, 12/338, 19/919, 14/825, 1/222, 0/30 | same |
| Brushed Apr to Sep 2025 | 107; 7/386, 24/982, 29/1,554, 49/1,025, 2/421, 0/48 | same |

**Cluster panel, 11a, against data.json.** 607 items, 563 dots, 420 inside its outline, 44 preprints on their venue
paper's dot. Source rows 68, 101, 230, 193, 12, 3 with shares 4.4%, 3.5%, 3.6%, 4.1%, 0.9%, 1.6%. Pooled research 152 of
4,367, builders 145 of 4,545. In Apr to Jun 2025: research 24 of 784 weighted (venue 16 of 595, arXiv 33 of 772),
builders 44 of 847 (talks 30 of 386, HN 28 of 471, YC 4 of 287, podcasts 1 of 24), 1.7 times; Change against Jan to
Mar 2025: 21 of 427, 1.6 times smaller. All equal to my recount.

**Timeline.** A real mouse brush from Apr 2025 read "Apr 2025 to Jul 2025" mid-drag and "Apr 2025 to Sep 2025" on
release. Each preset by real click set the window above. Play stepped Jan to Mar, Feb to Apr, Mar to May, Apr to Jun
2025 at about 0.9 s a step, with the label on Pause and aria-pressed true; Pause stopped it. Months are never merged:
every window is whole months, named in the header.

**Shade.** All four modes through the real select. None: "Grey grounds: the 64 clusters, found by code." Research
against builders and One source against another: key with both poles, the window, "full at 8 times" and the hatch for
under 8. Change: "Research papers: Apr 2025 to Jun 2025 against Jan 2025 to Mar 2025, full at 4 times." See must-fix 1
for the empty-side case.

**Self-test timings.** First render 554 ms. Presets: handler 8 to 15 ms, map painted by 45 to 57 ms, panel and small
maps by 48 to 59 ms. A busy window change (box, lit current, Change on): 8, 47 and 50 ms.

## Context files

Both read sensibly. now.md has 9 sections and long-view.md 51, none empty and all with numbers (the "## Currents"
heading in long-view.md holds only its 48 sub-sections, which is fine). Both carry `generated: 2026-12-02T09:46`.
long-view.md lists 48 currents, the same 48 as `atlas/data.json`; the Trust current's 1,911 items match the corpus page.
now.md defines a share and warns that HN counts are a lower bound. Two should-fixes above (2 and 3). The currents
moved with the chapter cut (for example "Coding agents, harnesses and sandboxes" is now "Coding agents, pull requests
and code review", 41 of 884 arXiv papers against 30 of 884 before), which is expected after a rebuild.

## Known and unchanged

- The 304 World's Fair 2025 talks have no view counts, before and after the rebuild (documented in
  `research/youtube-api.md`). Their rows show no rank, which is right: unknown, not zero.
- The corpus table's phrase chips run past the viewport inside a cell that clips them (`td` overflow hidden in
  `.ct-scroll`). No page scroll.
