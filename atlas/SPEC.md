# Cluster Atlas: build spec (2 Dec 2026)

## Why this page

Peter chose the direction on 2 Dec 2026, in his words:

> cluster atlas is the direction i want. making HN into ranges and decisions like that dilute anything temporal
> the atlas concept from the first round was nicer UI and feature set, it became more limited

Purpose (his, from round 1): an industry-friendly literature review. Show where HCI research on AI sits inside what
AI builders talk about, and lead back to the papers. It may be published online later, so the method must hold up,
but the page should not carry more explanation than it needs. Audience: designers and engineers who build AI
products, and HCI researchers.

His standing verdicts (memory `canon-atlas-direction`): the map comes first; phrases (bigrams, trigrams) not single
words; time must be real and show co-movement (concepts growing together), not who was first; lists and facets
are tools inside a cluster, never the first layer; currents read as phrases moving together over time; anything a
model grouped or named is labelled as a model's work.

## What to build

One page, `atlas/` (build.py, src/page.html, data.json, index.html), title **Cluster Atlas**. Start from the UI and
interaction code of round 1's **06 The Field by Meaning** (`proposals/06-field-by-meaning/`: its look, header,
panel, semantic zoom, label placement with leaders and no overlaps, drag-a-box summary, light-up that dims without
moving, small maps strip, keyboard, self-test) and bring in the data, guards, grounds and comparison wash of
**sketch B** (`sketches/b-cluster-atlas/`, built on the final corpus). Use the shared system in `site/system/`.
Read both pages' notes.md, build.py and src/page.html before writing anything. Where 06 and B disagree, 06's UI
wins and B's data rules win.

### Features (all required)

1. **Map.** All 16,967 items as 16,057 dots (a venue paper and its arXiv preprint are one dot) on `corpus/map.json`
   positions, coloured by source family, over B's cluster grounds and region outlines. Zoom and pan as 06 (buttons,
   pinch, Ctrl/Cmd-wheel, double click, keys; a plain wheel scrolls the page). Drag draws a box by default; Pan is a
   mode and Space-drag. Dots grow a little with zoom (06's sizes).
2. **Semantic zoom labels**, level shown and clickable in the map's corner: Regions (14) then Clusters (64) then
   Phrases (code-built: per grid cell, 12 x 12 then 24 x 24, the cell's phrases that set it apart, by log-odds on
   `corpus/item_phrases.json` against the rest, as 06 did with words) then Titles. Labels by code by default (B's
   cluster codes and top phrases); a switch shows the model's names, tagged "named by a model". 06's placement rules:
   no overlaps, no crossed leaders, nothing on the box edge.
3. **Time, first class (new).** A timeline under the map: one column per month, Jan 2025 to Nov 2026, stacked by
   source family, brushable to set a window, with presets All, 2025, 2026, Last 6 months, Last 3 months, and a play
   button that steps a 3-month window month by month. Outside the window dots fade (never vanish, never move). The
   box summary, the panel counts and the small maps follow the window.
4. **Shade** (B's fill-in-the-blank wash, extended): None; Research against builders (default, B's pooled rule);
   any source against any source; **Change**: each cluster's share inside the window against its share in the 12
   months before the window (or all earlier months if fewer), for the chosen side or source, diverging (rising /
   falling) with a grey middle. Pooled sides use `pool_weight` as in B.
5. **Cluster panel** (B's panel: code, phrases by code, model name tagged, source mix, the comparison lines with
   numerators and denominators, top phrases, central items per source, the items with lit ones first) plus a
   **timeline chart**: x = month, y = the cluster's share of each source's items (each against its own total), one
   axis in percent. Even streams (Hacker News, arXiv) draw lines of a rolling 3-month share, one point per month.
   Event sources draw dots at their event: each talk event, each YC batch, each venue's proceedings, each podcast
   quarter. Hover gives n of N. Also the cluster's top phrases, each with a small per-quarter count line, so phrases
   moving together are visible.
6. **Box summary** (06's): counts per source with the share of that source's items (inside the window), the top
   item per source, clusters over-represented in the box (lift, at least 10 items and 1.5 times), phrases that set
   the box apart (log-odds, from item_phrases), the box's own small timeline, and the items ranked within their own
   group (views within a talk event, citations within venue and year, points within Hacker News). Buttons Items,
   Zoom into it, Clear.
7. **Light up**: one type-ahead picker over regions, clusters, the currents (code-built phrase communities,
   `corpus/currents.json`, named by their top phrases), every source (each venue, each talk family, Hacker News,
   arXiv, YC, each podcast show) and every kept phrase. Dims the rest without moving; item lists filter to the lit
   items; a lit current or phrase shows its timeline in the panel.
8. **Small maps strip** (06's hexagon small multiples, with the box drawn on each and the share inside the box with
   its n), switchable: **by source** (AI Engineer, Config, Hatch, YC, Hacker News, podcasts, CHI, UIST, DIS, IUI,
   C&C, PACM HCI, arXiv) or **by quarter** (2025 Q1 to 2026 Q4, Q4 marked as Oct and Nov only; one row for builders,
   one for research). A click lights that source or sets the window to that quarter.
9. **Item card**: click a dot to pin title, source, date, link (and the preprint link for a venue paper with one),
   points/views/citations, cluster, phrases.
10. **Link state** in the URL hash (cluster, window, lit, shade, zoom box), so a view can be shared.
11. **Foot**: a short "How this map is made" (what near means, clusters by code: UMAP and Ward on the capped set,
   names by a model are tagged, arXiv and Hacker News count as 1,500 each when sides are pooled, the about-AI flag
   finds about 87% of Hacker News AI stories by title). No bands or intervals on the page. Link the Atlas corpus page
   (`https://private-shelf.invalid/pages/canon-atlas-corpus/`) and the Corpus table
   (`.../pages/canon-atlas-table/#item=ID` opens one item) for the method.

### Data rules

- Every number comes from `corpus/` (items.jsonl, map.json, phrases.json, item_phrases.json, currents.json,
  counts.json, work/names-map.json) through build.py or the page's pure functions. No invented facts.
- Time: an item's month is `month` in items.jsonl. A venue paper with a preprint (`twin_of` on the preprint) counts in
  the research side and in pooled views once, at the earlier of the two dates (its first public appearance); in
  arXiv's own series the preprint counts at its own date (as B does).
- **No dilution of time.** No confidence bands, no Wilson intervals, no minimum-n rule that hides a point. A point
  with a denominator under 20 is drawn hollow and lighter, and its n shows on hover. Hacker News shares are point
  values; its flag recall is stated once in the foot.
- Pooled sides weigh items by `pool_weight` (arXiv and Hacker News at 1,500 each, preprint twins 0) exactly as B;
  single sources count their items.
- Guards in build.py (keep B's against counts.json, add: monthly totals per source sum to the source totals; every
  item has a month in Jan 2025 to Nov 2026; every lit set in the picker is non-empty; data.json size). The page
  stays under 6 MB.

### Checks the build must pass

- `python3 atlas/build.py` (project venv) passes every guard.
- Node on the page's pure block and the real data.json: box summary, change shading and timeline shares equal an
  independent Python recomputation on three fixed boxes, three clusters and two windows.
- A real browser at 1280 (agent-browser, no screenshots: the session's budget is used): the page loads with 0 console
  errors; `window.atlasSelfTest()` passes steps covering every feature above (zoom levels with 0 overlaps and 0
  crossings, box drag, light-up of each kind, window presets and brush, play for 3 steps, every shade mode, panel
  timeline, small maps both ways, item card, hash round trip, keyboard); first render under 2 s; a window change
  redraws in under 100 ms.
- On the shelf: `page add canon-cluster-atlas atlas --title "Cluster Atlas" --group projects ...`; the sketch's
  entry is renamed "Cluster Atlas sketch".
