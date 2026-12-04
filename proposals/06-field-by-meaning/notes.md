# 06 The Field by Meaning

## Question

What is in this corpus, laid out by meaning, and what sits near what?

## What the page is

One map of every item that has words the map can use (4,861 of 4,907: 1,330 talks, 2,591 papers, 940 news
items), drawn on canvas in lens colours. Labels change with the zoom (semantic zoom), and the current level is
shown and clickable in the map's top left corner:

1. **Currents** (far out, grouped by a model): the 14 currents plus "Not grouped by the model", each at the spot
   where its items gather most, marked with a violet diamond and a leader where the name had to move.
2. **Themes** (grouped by a model): the 59 themes the same way, with a lens dot; the three "Other" themes are
   named "Not grouped by the model".
3. **Words** (found by code): per cell of a 12 x 12, then 24 x 24 grid, up to two words that set the cell's titles
   apart, set in mono.
4. **Titles**: real titles beside their dots, in order of their rank within their own event, venue-year or HN.

The page opens with a box already drawn (around the spot where the largest three-lens current gathers most):
205 items, 99 talks, 81 papers, 25 news. Beside the map, the box summary: one line saying what the starting box is,
counts per lens as a share of that lens on the map, the top talk, paper and news item in the box (linked, with ids),
over-represented currents and themes with lift and n (under "Currents" and "Themes" sub-heads), words that set its
titles apart, and the items ranked within their own group, each linked to its source. Drag anywhere on the map to draw a new box; the summary,
the words and the small maps follow while you drag.

"Light up" (a select with every current, theme and source), a click on a current or theme label, a row in the
"More here" list, or a click on a small map dims the rest of the map without moving it, and filters the item lists
to the lit items in the box. When fewer than 5 of the lit items are in the box, the note on the lit group lists its
top 5 items outside the box, linked, so a name on the map is two clicks from a source. Hovering a current or theme
label previews where all its items sit.

Below the map, a strip of 17 small maps on the same positions, one per source (7 talk events, 6 venues and arXiv,
Hacker News, newsletters, Bluesky): each source's items in hexagons over a grey ghost of all items, the box drawn
on each, and the share of the source inside the box with its n. Sources with fewer than 100 placed items say
"few items". Under the strip, a drawer lists the 46 items with no place on the map, linked.

## Inspired by

- [WizMap](https://github.com/poloclub/wizmap) (Wang, Hohman, Chau): labels that change with the zoom level.
- [Activation Atlas](https://distill.pub/2019/activation-atlas/) (Carter et al., Distill): a grid whose cells are
  labelled by what they hold, finer as you zoom, and a filter that dims rather than moves the map.
- [NeurIPS 2024 posters map](https://neurips2024.vizhub.ai/) (Strobelt, Hoover): drag a rectangle to summarise it.
- [Visual Funding Portfolios](https://truth-and-beauty.net/projects/visual-funding-portfolios) (Stefaner): one base
  map repeated per source as small multiples ("petri dishes").
- [Generous Interfaces](https://dhq.digitalhumanities.org/vol/9/1/000205/000205.html) (Whitelaw): show the whole
  collection with real items first, and name the leftovers ("not grouped by the model", the 46 unplaced) instead of
  hiding them.

## What was computed, and how

`build.py` (project venv) reads `data/derived/items.json`, `data/derived/layout.json`, `data/themes-*.json`,
`data/currents.json` and, to cross-check counts, `data/derived/currents_index.json`. It writes `data.json` (1.1 MB).
It asserts: 4,907 items (1,359 / 2,591 / 957), 4,861 placed plus 46 unplaced, every item's current follows from its
theme, current counts match `currents_index.json`, theme sizes match the theme files, the 17 sources add up to each
lens, 731 HN items ranked, the default box holds more than 100 items, and data.json stays under 2.5 MB.

- **Positions**: `layout.json` as it is (full text, lens-centred, TF-IDF 19,795 terms, 100 SVD dimensions, UMAP
  cosine, 30 neighbours, min_dist 0.1, seed 42; see `data/derived/README.md`).
- **Label anchors** (currents and themes): a label goes where the group's items gather most, not at their mean
  (a current's items spread over the map; the mean often falls in empty space, and the plain density peak often
  falls on a small far island). Candidate spots are discs of radius R around a G x G grid of centres. In each disc:
  expected = sum over lenses of (items of that lens in the disc x the group's share of that lens), lift = observed /
  expected, score = observed x ln(min(lift, 3)). The label sits at the mean of the group's items inside the best
  disc. Currents: R 0.07, G 50, at least 15 items. Themes: R 0.055, G 70, at least 5 items. Five news and talk
  themes (Agentic commerce, Sandbagging, Slop, Inference economics, Scraping as theft) never reach 5 items in one
  disc; they fall back to the fullest disc and their tooltip says so.
- **Cell words**: titles only (the `feature_title` text and the token pattern of `scripts/space.py`, the stop list
  `TERMS_STOP`, the log-odds function and prior scale of `scripts/build_terms.py`), unigrams and bigrams, min_df 3,
  binary, on the 4,727 placed items that have a title (134 placed Bluesky posts left out). 2,627 terms. Each cell
  with at least 8 such titles gets up to three terms with z >= 1.96 and at least 3 titles in the cell, cell against
  all other titles, prior 0.1 x pooled counts; a term is dropped when its singular or plural is already listed, or
  when it is a single word inside a listed pair. 75 cells at 12 x 12, 155 at 24 x 24. The map shows two per cell;
  the tooltip shows all, with "in n of N titles here".
- **Box summary** (computed in the page from data.json, pure functions between `PURE START` and `PURE END`):
  counts per lens / placed items of that lens; "not grouped" = items in no current. Lift: observed / expected with
  expected = sum over lenses of (box items of that lens x group's placed items of that lens / placed items of that
  lens); listed when at least 10 items and at least 1.5 x expected; top 3 currents and top 5 themes. Words: the same
  log-odds test as the cells, box against the rest, top 8. Item order: rank / group size ascending (rank = 1 +
  number of items in the group with a strictly larger signal), then signal, then newest; items with no rank last.
- **Ranks**: views within each talk event (online recordings merged into their event; World's Fair 2025 has no
  views), citations within venue and year, points within Hacker News. arXiv, newsletters and Bluesky have none,
  nor do 18 talks of other events with no view count (World's Fair 2026 10, Europe 2026 7, NYC 2026 1).
  19 rank groups. `meta.unranked` counts the items with no rank per source; the panel's sentence is written from it.
- **Small maps**: pointy-top hexagons one 20th of the map's width (flat side to flat side), axial coordinates,
  the same formula in Python and JS; per source counts, shaded by the share of that source's placed items in the
  hexagon (steps 0.5%, 1%, 2%); the ghost is all placed items.
- **Default box**: the current with items in all three lenses and the most placed items is current 0 ("Generation
  is cheap, understanding is expensive", 584); the box is its anchor +- 0.07.

## What it cannot show

- Time: the map pools Jan 2025 to Nov 2026.
- Real distances or causes: UMAP keeps neighbourhoods; axes, gaps between far regions and empty space mean nothing
  (said on the map itself).
- Whether a gap between colours is a gap in interest: lenses mix at 0.62 (talks), 0.53 (papers) and 0.71 (news) of
  what a random draw gives (`layout.json` check, 15 nearest neighbours in 2D). Talk titles, paper abstracts and
  headlines are different kinds of text; lens-centring removes each lens's average style and its average topic.
  Said in every box summary and in the foot.
- What a talk said (titles only); the words of Bluesky posts (no titles).
- The 46 unplaced items on the map (listed in the drawer).
- Themes as places: theme agreement among 15 nearest same-lens neighbours is 0.20 (talks), 0.29 (papers), 0.13
  (news), so a theme label marks where most gather, not a border.

## Decisions and why

- **Anchors by concentration, not centroid or peak.** Tried centroid (falls in empty space), density peak (three
  currents peaked on far islands of near-identical titles at the map's edge, for example "Who decides what 'good'
  means?" at the left edge, where only 8% of its items lie within 0.1) and region plurality (the biggest current "wins" half the map at 16% share). The
  capped lift score keeps a large concentration ahead of a tiny pure island.
- **One label per current and theme.** Region labels repeated "Generation is cheap" five times; one label each,
  with a hover preview of all items, says "most gather here, the rest spread" honestly.
- **Not grouped is a label, not a gap.** "Not grouped by the model" gets a far-zoom label (grey hollow diamond),
  theme labels for the three "Other" themes, a "Light up" entry, a count in every box, and lift rows when it
  qualifies.
- **Drag draws a box by default; Pan is a mode, plus Space held.** The box is the main question-answering move.
  Plain scroll wheel scrolls the page (a hint says to hold Ctrl or Cmd); pinch and Ctrl-wheel zoom; double click
  zooms in; + and - and Fit sit on the map.
- **Dots are 3.8 px at full view** (growing to 9 px when zoomed), below the 6 px of the system, because 4,861 dots
  at 6 px blot the centre; the build note asked for dots sized so they do not blot.
- **Lift floor 1.5.** Without it the default box listed "Who does the thinking?" at 1.14 x, which is noise.
- **Hexagons at 1/20.** At 1/30 a small map showed 3 px speckle; at 1/20 the large sources spread over all four
  shades and the shape reads.
- **Colours on canvas** are resolved through a hidden probe element (`getComputedStyle(probe).color`), so the
  page's `color-mix()` tokens work on canvas; redrawn on `prefers-color-scheme` and `data-theme` changes.
- Titles are shown as in `items.json` (`clean_title`), with emoji removed (one Bluesky post is only an emoji; it is
  unplaced and shows as "Post without words"). 55 source titles keep their own em dashes.

## How it was checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

- Node, the pure block cut from the page, on the real `data.json`: the default box gives 99 / 81 / 25 as build.py;
  the JS log-odds words equal build.py's on the default box and on all 230 cells; the lift of current 0 equals a
  hand computation; every placed item falls in the hexagon build.py counted.
- Label placement at the 1280 map size (834 x 501) with conservative glyph widths and the overlay controls
  reserved: 0 overlaps, 0 out of bounds, 0 on controls at every level tested. This first run claimed 15 of 15 far
  labels; the real browser showed 14 (see "Review and fixes" for the corrected counts).
- linkedom (scratchpad) with a stub canvas: the assembled page loads with no error and `atlasSelfTest` passes:
  reads the map at rest, drags a box with pointer events, lights a current from the panel (list counts match), the
  picker and a small-map click light sources, the three deeper label levels have 0 overlaps, a title-label click
  pins the item with its link, Zoom into it, keys 0, +, B and Enter, Clear, then restores the start.
- PIL drawings of the computed geometry (stand-in fonts) for the far, theme and title levels and the small-map
  strip, to judge density.
- Lint passes (warns only about the 55 source titles with em dashes).

## Known weaknesses

- Seen once in a real browser, by the lead (screenshot.png at 1280 x 900, before the fix pass). The fixes below are
  checked in node with real glyph widths and the screenshot's geometry, not yet in a browser.
- The far-zoom centre is busy: eight current anchors sit in the middle third of the map, so 8 of the 15 names hang
  on leaders, one of them long ("Stop renting intelligence", about 190 px). Hover and "Light up" show where each
  current's items really are.
- Many theme labels for news and talk themes stand on few items (3 to 7 in their best disc), because those themes
  are spread by titles-only wording. The tooltip says how many.
- On a phone a vertical swipe over the map now scrolls the page until the reader presses "Draw a box" or "Pan";
  a sideways drag still draws a box. There is no pinch zoom; the buttons work. Not tried on a real phone.
- Keyboard: [ and ] step through the names placed on the map (a focus ring, the tooltip, a live-region line) and
  Enter lights the one in focus. Names left out for lack of room are reached through "Light up" and the panel.
  Arrows, +, -, 0, 1 to 4, B and Enter cover pan, zoom, levels, box and pick.
- Lift compares with the box's own lens mix; it says nothing about time, and a box over a far island of
  near-identical titles can show very high lift on few items (the floor of 10 items limits this).

## Requests for the shared system

1. `Atlas.cssVar` returns the raw token text, so `color-mix()` tokens cannot be used on canvas. An
   `Atlas.color(name)` that resolves through a probe element (as this page does) would let every canvas page use
   derived tokens.
2. `Atlas.tip.show` could accept an anchor element (for keyboard focus) as well as x, y.
3. A shared `.visually-hidden` class (this page adds `.fm-sr`) for live regions.

## Review and fixes (30 Nov 2026)

The review (`review.md`) found the data right (140 of 140 checks) and asked for six fixes to the label layer and
the panel. All six are applied, and all nine should-fixes. `verify.txt` is rerun: 145 of 145 checks match
(the 140, plus 5 new ones for the new sentence and the new panel lines). Lint ok.

How the fixes were checked: the assembled page runs in linkedom (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet) with glyph widths
measured from the real Bricolage Grotesque and IBM Plex Sans files, which match the screenshot to within 2 px per
line, and the overlay geometry measured from the screenshot. Before the fixes this run reproduced the screenshot
exactly: 14 of 15 far labels, "Not grouped by the model" missing, 1 leader crossing, "Context is the new code" and
"100x faster, but not the company" 7.6 px apart on the same rows, one label on the box line.

### Must fix (all applied)

1. **Crossed leaders.** `FM.place()` now rejects a far spot whose leader crosses a placed leader, or passes within
   3 px of one. New `FM.countCrossings()` counts leader crossings and leaders through labels; the self-test asserts
   0 at rest and at every label level.
2. **Labels on the box line.** At every level the box's four edges are reserved as 4 px strips. A label must sit
   fully inside or fully outside the box; leaders may cross the line (the strips are marked `thru`), so the box's
   own current sits outside on a leader. New `FM.countOnEdges()`; the self-test asserts 0 at rest and at every level.
3. **Two labels read as one line.** Two labels that share rows now keep at least 16 px between them (the vertical
   pad stays 3 px). New `FM.countCrowded()`; the self-test asserts 0.
4. **"Not grouped by the model" missing.** It is now placed right after the five largest currents. The far level
   also tries other line breaks (112 and 205 px besides 150) and 24 angles instead of 16, and if a name still finds
   no room it moves to the front and the pass runs again (up to 8 times). The self-test asserts `CUR.length + 1`
   far labels. Counts at the screenshot's geometry: 15 of 15 far labels, 8 on leaders, 0 overlaps, 0 crossings,
   0 on the box line, 0 pairs closer than 16 px. The same holds in all 100 variants tried (map width -24 to +12 px,
   map top -30 to +60 px, glyph widths 97% to 110%). Themes on the starting box: 18 labels, 4 of the 5 themes the
   panel lists (all but "Context is the new code"). Words 11, titles 25 per view. The lead should confirm these in
   the browser.
5. **Lens share bars.** The grey track is gone, so no bar reads as a whole; the sub-line says the bars compare the
   three shares.
6. **The sentence on unranked items.** `build.py` now writes `meta.unranked` (per source: items with no rank,
   items). The page writes the sentence from it: "all of World's Fair 2025, arXiv, Newsletters and Bluesky posts,
   and 18 talks with no view count from NYC 2026 (1), Europe 2026 (7) and World's Fair 2026 (10)."

### Should fix

- Applied: (1) the top talk, paper and news item in the box, linked with their ids, right under the share line, so
  real titles show in the first screen (starting box: T710, R54, N72); (2) "In the starting box" with a line written
  from data saying it is where the current "Generation is cheap, understanding is expensive" gathers most, and to
  drag for your own; (3) a lit group with fewer than 5 items in the box lists its top 5 items outside the box,
  linked, and a click on a map label or a small map scrolls the panel to that note; (4) "Currents" and "Themes"
  sub-heads in "More here"; (5) at the Themes level the lit theme and the panel's themes are placed first and may
  reach further (rings up to 125 px, or narrower lines); (6) leaders in `--ink-2` at 1.25 px, and dots at 62%
  opacity at the Currents level (88% deeper in); (7) on coarse pointers the map uses `touch-action: pan-y` until
  "Draw a box" or "Pan" is pressed, and a drag the browser cancels to scroll keeps the old box; (8) [ and ] step
  through the placed names with a focus ring, Enter lights the one in focus; (9) the self-test checks all of the
  above and drives ] and Enter.
- Changed to fit: the keys line under the map is shortened so it still fits on one line with the new keys.
- Not changed: nothing on the list was left out. The concept, the data, the anchors and the foot are as before.

### Kept as the review asked

All numbers still come from `data.json` or `build.py`; no number is typed into the HTML. The map caveat, the
mixing caveat in every box, the anchor tooltips, the drawer of 46 unplaced items, the small maps, the visible
zoom levels, the colours from tokens and the foot are unchanged.

### Shared helpers

`Atlas.tip.show` now skips null, so the page no longer filters its tooltip parts (`tipItem`, the current tooltip,
the small-map tooltip). Tested in the node run: an item with no rank, a current with no news items and a small map
that is not thin all show tooltips with no "null" text. The canvas colour probe stays: `Atlas.cssVar` still returns
the raw token, so `color-mix()` tokens still need it.
