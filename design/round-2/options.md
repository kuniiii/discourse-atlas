# AI Discourse Atlas: nine options (round 2)

Written 2 Dec 2026, at night, by an agent. Nothing here is Peter's decision unless it is in quotation marks. The
design space (dimensions and layers) is in SPACE.md; the bar every option is judged against is research/hn-bar.md
(short form on the Main board). "AI Discourse Atlas" is a working name.

All nine are drawn on the real data: 16,057 works (16,967 items; a preprint sits on its venue paper),
14 regions from the written codebook v1 with Jev's membership (names are a draft), Jan 2025 to Nov 2026.
"Change" everywhere means a share in Jun to Nov 2026 against the share in Jun 2025 to May 2026, pooled (arXiv and
Hacker News count as 1,500 works each). Every number on a board is in numbers.json, recomputed by build_numbers.py.

Each option takes one position on each of the nine dimensions, written in the same words, so two options compare row
by row. They differ in stance, not in colour.

What every option must carry whatever its stance (from the HN bar, not repeated below): a title search on every
page (A5), a maker and credits line (C5, E4; the wording of the maker line is Peter's call), data, code and method
links (E1 to E3), "near means similar in meaning, the axes mean nothing" on the map (A3), no ids or pipeline notes
in visitor copy (C1, C2), and a hand-checked error rate for Jev's membership (B4), which the project does not have
yet: today it has agreement on a second asking (98.7% same top region), not accuracy.

## 01 The Plate

A cartographer's plate: one quiet, beautiful map with soft region tints, names set in the land, a legend and an index.

| Dimension | Position |
| --- | --- |
| S1 Front door | The full map as a plate, one plain sentence above it |
| S2 Soft regions | Soft tints that blend where works are split |
| S3 Time | A monthly strip under the plate, with presets |
| S4 Method shown | A legend beside the map; the full method one link away |
| S5 Tool or publication | Reference atlas: legend, index of regions |
| S6 Identity and voice | Cartographer's atlas: serif, paper, small capitals |
| S7 Phone | The plate as a still image, then the region index |
| S8 Shared link | The whole state in the address (as today) |
| S9 Weight, first paint | The plate as a picture first, dots after |

- **Meets the HN bar:** says what a dot, near and the sources are in the first screen (A1); a still picture paints at once (D1).
- **Risks failing:** no finding up front (A4): a beautiful map that leaves the visitor asking so what.
- **Effort:** M: today's page re-skinned on codebook regions, plus a pre-rendered plate.
- **Keeps from today's page:** map, semantic zoom, box summary, light-up, timeline, address.
- **Drops:** research-against-builders default, cluster codes, small maps on the first screen.
- **Boards:** `01-plate.dc.html`, `01-plate-region.dc.html` (a region opened)

## 02 What Moved  (lead)

The map shaded by change, with the phrases that rose and fell set where they live, under a headline computed from the data; a new edition each month.

| Dimension | Position |
| --- | --- |
| S1 Front door | A computed headline over the map shaded by change |
| S2 Soft regions | No region shapes; regions as a table of shares |
| S3 Time | Change is the default: last 6 months against the 12 before |
| S4 Method shown | One line under each list; rules in one foot line |
| S5 Tool or publication | Editorial: few controls, one story per screen |
| S6 Identity and voice | News desk with dated editions |
| S7 Phone | Headline, the two lists, then a still map |
| S8 Shared link | A dated edition, then a page per phrase |
| S9 Weight, first paint | One shaded picture plus labels; works per phrase |

- **Meets the HN bar:** opens on findings computed by code, each with its works (A4); phrases, not words; a dated link per edition (E1).
- **Risks failing:** change swings with event months and thin phrases (B6); the lists pull toward a first layer that is not the map.
- **Effort:** M: the Change shade exists today; needs editions, phrase pages and a minimum-weight rule argued on the page.
- **Keeps from today's page:** Change shade, phrase lines, timeline, light-up, address.
- **Drops:** box summary on the first screen, research-against-builders default, small maps.
- **Boards:** `02-what-moved.dc.html`, `02-what-moved-phrase.dc.html` (a phrase opened)

## 03 Sure and Unsure

Each region drawn only where the model is sure of it: contour lines at 50 and 80 percent membership, the split and homeless works left visible.

| Dimension | Position |
| --- | --- |
| S1 Front door | The map plus three numbers: clear, split, no clear home |
| S2 Soft regions | Contour lines at 50% and 80% membership |
| S3 Time | Inside a region and on its borders only |
| S4 Method shown | Uncertainty drawn into the marks; method one line under |
| S5 Tool or publication | Scientific figure: white, dense legend |
| S6 Identity and voice | Neutral data lab |
| S7 Phone | The three numbers and the region table; map as a still |
| S8 Shared link | One page per border and per region |
| S9 Weight, first paint | Contours as vectors, dots after |

- **Meets the HN bar:** answers the sceptic first: soft regions admitted, agreement measured, borders with both probabilities (B3, B4).
- **Risks failing:** reads as a methods figure with no finding about AI itself (A4); contours look busy across the whole map.
- **Effort:** M: the codebook data exists (Codebook Map); contours and border pages are new.
- **Keeps from today's page:** box summary, light-up, item card, address.
- **Drops:** cluster grounds and outlines, shade modes, small maps.
- **Boards:** `03-sure-unsure.dc.html`, `03-sure-unsure-border.dc.html` (a border opened)

## 04 The Words Map  (runner-up)

The phrases are the map: every two- and three-word phrase set where its works sit, sized by use, coloured by change; dots only when you zoom in.

| Dimension | Position |
| --- | --- |
| S1 Front door | A map made of phrases, no dots until zoom |
| S2 Soft regions | Region names only, small and pale; no shapes |
| S3 Time | Colour and weight of type carry change |
| S4 Method shown | A one-line key; method in the foot |
| S5 Tool or publication | Typographic publication, almost no chrome |
| S6 Identity and voice | Typographic, after the State of Neuroscience map |
| S7 Phone | A ranked phrase list per region |
| S8 Shared link | One page per phrase |
| S9 Weight, first paint | Phrase positions first (small), works on zoom |

- **Meets the HN bar:** gets it in one look (A1); phrases are the unit Peter asked for; a tiny first payload (D1).
- **Risks failing:** no finding stated (A4); can read as a word cloud (which words are hidden?); phrase positions move with every refit (B3).
- **Effort:** M: phrase placement and zoom levels exist; the typographic layout and change colours are new.
- **Keeps from today's page:** semantic zoom labels, light-up, phrase timelines.
- **Drops:** dots on the first layer, shades, box summary up front, small maps.
- **Boards:** `04-words-map.dc.html`

## 05 Eight Quarters

The same map eight times, one per quarter, so time is the layout and nothing animates.

| Dimension | Position |
| --- | --- |
| S1 Front door | Eight small maps, one per quarter |
| S2 Soft regions | A faint outline of the whole map; region shares in a table |
| S3 Time | Time is the layout: small multiples |
| S4 Method shown | A note on why quarters differ in size |
| S5 Tool or publication | Data lab grid |
| S6 Identity and voice | Neutral data lab |
| S7 Phone | Quarters stack in one column |
| S8 Shared link | A quarter, opened |
| S9 Weight, first paint | Eight small pictures first |

- **Meets the HN bar:** honest time: every quarter drawn, shares not counts (B5).
- **Risks failing:** small maps are hard to read (A1); quarters are event-shaped (a conference, a proceedings) and can be misread as trends.
- **Effort:** S: the atlas already has small maps by quarter; this promotes them.
- **Keeps from today's page:** small maps by quarter, timeline, region shares.
- **Drops:** the big map as front door, box summary, shades.
- **Boards:** `05-eight-quarters.dc.html`

## 06 Neighbourhoods

An equal-tile map: hexagon neighbourhoods coloured by the region most of their works belong to, light to load and built to reflow on a phone.

| Dimension | Position |
| --- | --- |
| S1 Front door | A tile map of neighbourhoods |
| S2 Soft regions | Each tile takes the region on top, paler when mixed |
| S3 Time | Per tile, a monthly line when opened |
| S4 Method shown | The tile rule in one line; method page |
| S5 Tool or publication | Product UI, middle density |
| S6 Identity and voice | Modern civic data site |
| S7 Phone | Tiles turn to portrait; the same tiles |
| S8 Shared link | One link per tile and per region |
| S9 Weight, first paint | 487 tile summaries first, works per tile |

- **Meets the HN bar:** works on a phone by design (D8); light and fast (D1); legible at a glance (A1).
- **Risks failing:** tiles hide single works and outliers; the tile size is a constant to argue (B6); tile maps can look generic.
- **Effort:** M: a new tile build and tile pages; reuses phrases and items.
- **Keeps from today's page:** light-up, item card, phrases, address.
- **Drops:** dots on the first layer, semantic zoom, box drag.
- **Boards:** `06-neighbourhoods.dc.html`, `06-neighbourhoods-phone.dc.html` (390 px)

## 07 Start Here

A guidebook: fourteen numbered pins on the map, each with the one work that sits most squarely in its region, and a reading list per region.

| Dimension | Position |
| --- | --- |
| S1 Front door | The map with 14 numbered pins and a start-here work each |
| S2 Soft regions | Pale dots by region; pins at region centres |
| S3 Time | In the reading list only: share before and after |
| S4 Method shown | One line on how a start-here work is picked |
| S5 Tool or publication | Guidebook: a map with a numbered key |
| S6 Identity and voice | A reading list with a point of view |
| S7 Phone | The key as a list, the map as one figure |
| S8 Shared link | One page per region's reading list |
| S9 Weight, first paint | Map picture and 14 works first |

- **Meets the HN bar:** leads back to the papers, the project's purpose; every link is real (C3).
- **Risks failing:** the pick reads as an editor's taste, and most typical is not best (B6); time is thin.
- **Effort:** S: typical works exist in the codebook build; needs a reading-list page.
- **Keeps from today's page:** item card, region panel, links.
- **Drops:** shades, box summary, small maps, the timeline on the front.
- **Boards:** `07-start-here.dc.html`, `07-start-here-region.dc.html` (a reading list)

## 08 Field Guide

An essay first: four computed findings, each a figure you can open, then the whole map is yours.

| Dimension | Position |
| --- | --- |
| S1 Front door | An essay opening with four computed findings |
| S2 Soft regions | Dots by region in the first figure; regions explained in words |
| S3 Time | A slope chart and co-moving lines inside the essay |
| S4 Method shown | The essay teaches the method by showing it |
| S5 Tool or publication | Long-form publication |
| S6 Identity and voice | Editorial, with a byline |
| S7 Phone | The essay scrolls; figures are stills |
| S8 Shared link | A section anchor, then the open map |
| S9 Weight, first paint | Text and four pictures first, map on request |

- **Meets the HN bar:** findings up front with numbers (A4); a person's byline (C5); reads well on a phone (D8).
- **Risks failing:** prose invites the generated-text charge (C1) unless Peter writes it; the map becomes a second page, against map first.
- **Effort:** M: the four figures exist here; the words have to be Peter's.
- **Keeps from today's page:** the map, as the last section; computed charts.
- **Drops:** the map as front door, most controls on first view.
- **Boards:** `08-field-guide.dc.html`, `08-field-guide-phone.dc.html` (390 px)

## 09 Console

An engineer's instrument: a query field over a dark map, counts and works at once, the address is the query, the payload shown in a status line.

| Dimension | Position |
| --- | --- |
| S1 Front door | A query field over a dark map |
| S2 Soft regions | Regions only as a filter; dots by source |
| S3 Time | Bars by month for the query |
| S4 Method shown | The query grammar and payload numbers in a status line |
| S5 Tool or publication | Dense instrument, keyboard first |
| S6 Identity and voice | Engineer's console, mono |
| S7 Phone | The query field and the result list; map hidden |
| S8 Shared link | A query string anyone can read and edit |
| S9 Weight, first paint | Binary columns, works streamed per query |

- **Meets the HN bar:** find yourself in one keystroke (A5); every view a readable link (E1); performance shown, not claimed (D1).
- **Risks failing:** says little to a newcomer (A1); reads as a developer tool, not a map of design; no finding.
- **Effort:** L: a query parser, binary data and a new layout.
- **Keeps from today's page:** light-up (as a query), item lists, address, timeline.
- **Drops:** semantic zoom labels, shades, box summary, the light theme.
- **Boards:** `09-console.dc.html`, `09-console-query.dc.html` (a second query)

## Lead pick and runner-up (an agent's, not Peter's)

**Lead: 02 What Moved.** It closes the bar's second-ranked gap, a finding up front (A4), without giving up the map:
the map is the front door, shaded by change, with phrases (two and three words, his unit) set where their works sit.
It makes time the default reading rather than a control, which is his "time first class" verdict, and it gives a
shared link something to be: a dated edition, then a page per phrase with its works and the phrases that move with it
(co-movement, not who came first). The headline is computed: in Jun to Nov 2026 against the year before,
software factory, claude opus and physical AI rose fastest; LLM chatbots, qualitative analysis and participatory design faded. It is also light to paint (one shaded picture and labels).

What would make me revise it: if the change ratios did not hold when the window moves by a month or the minimum
weight changes (B6), the headline would be noise and 04 or 01 should lead. Tested tonight (robustness.py, 9 runs:
windows ending Sep, Oct and Nov 2026, minimum weights 10, 15 and 25): 11 of the 16 rising and
6 of the 9 falling phrases stay in their list in at least 5 of the 9 runs. The six phrases in the
headline stay in 6 or more. Weakest: model training (2 of 9), closed loop (2 of 9), code generation (3 of 9), frontier labs (4 of 9). So the
headline holds; the tail of each list does not, and the page should show only phrases that pass this test. Event months matter: coding agents had 104 works in Jun 2026,
94 of them talks from World's Fair 2026, so every phrase page should show the source split.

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
