# Review: 06 The Field by Meaning

Critic who did not build it, 30 Nov 2026. Read with `verify.txt` (numbers), `links-checked.tsv` (links) and
`screenshot.png` (the lead's first screen at 1280 x 900).

## Verdict: fix

The data is right. `scripts/verify/verify_06.py` recomputes the page from `data/*.jsonl` and `data/*.json` with
its own code and gets 140 of 140 checks equal. All 20 links resolve. The rules hold. What fails the bar is the label
layer on the first screen: two leaders cross so two current names point at the wrong diamonds, a label runs over the
starting box, two labels read as one line, and the "Not grouped by the model" label is missing. One panel bar
misleads, and one sentence leaves out 18 talks. All are local fixes. Keep the design.

## Must fix

1. **Two far-zoom labels are swapped, and their leaders cross.** In the screenshot, the "Context is the new code"
   diamond (current 9, page x 446, y 626) has its label up and to the left. The "100x faster, but not the company"
   diamond (current 5, x 423, y 615) has its label up and to the right. The two leaders cross, so each name seems to
   belong to the other diamond. Cause: `FM.place()` in `src/page.html` (PURE block, lines 348 to 366) tests a leader
   against label boxes, but never against other leaders. Fix: add a segment-intersection test and reject any far
   spot whose leader crosses a placed leader. Add `countCrossings` next to `countOverlaps` and assert 0 in the
   self-test at the Currents and Themes levels. I ran the page's own `place()` in node with glyph widths taken from
   the screenshot. It reproduces this crossing: 1 crossing among 7 leaders at far zoom.

2. **A label sits on the starting box.** "Generation is cheap, understanding is expensive" starts inside the box and
   runs over its right edge. Its halo cuts the box line. `computeLabels()` reserves only the "205 items" tag, not
   the box. Fix: at every level, reserve the box's four edges as thin rectangles (about 4 px thick). A label then
   sits fully inside or fully outside the box. At far zoom the box's own current goes outside on a leader. The
   same thing happens at the Themes level after "Themes" zooms onto the box: in my simulation, 2 to 5 theme labels
   cross the box edges.

3. **Two labels read as one line.** "Context is the new code" and "100x faster, but not the company" sit about 9 px
   apart on the same two baselines. You read "Context is the new 100x faster, but not the" and then "code company".
   The pad is 3 px in every direction. Fix: when two label boxes share rows, require a horizontal gap of at least
   16 px (about 1.2 em). Keep the small vertical pad.

4. **"Not grouped by the model" is missing at rest.** The screenshot shows 14 of 15 far labels. The hollow grey
   diamond near page x 394, y 591 is absent because the label sorts last and finds no room. `notes.md` says "Far
   zoom places 15 of 15 current labels", and the spec says leftovers are "named as such, never hidden". Fix: give it
   room before the smaller currents (place it right after the five largest, or give it the full ring of spots). Add
   a self-test check that the far level places all `CUR.length + 1` labels. Correct the counts in `notes.md` under
   "How it was checked" from the real browser.

5. **The lens share bars in the panel mislead.** Each row draws a grey track with a fill, which reads as part of a
   whole. But each fill is scaled to the largest share, so "7.4% of 1,330" fills the whole track and looks like all
   talks (`renderPanel`, `width: 100 * shares[l] / mx`). Fix: drop the track background so the bars only compare
   the three shares. Or draw the track as a fixed scale and label its end (for example 0 to 10%).

6. **A sentence leaves out 18 talks.** The items sub-line says "Items with no views, citations or points (arXiv,
   newsletters, Bluesky, World's Fair 2025) come last". 18 more talks also have no view count and come last,
   unranked: World's Fair 2026 has 10, Europe 2026 has 7 and NYC 2026 has 1 (`verify.txt`, section 5). Fix:
   compute the unranked counts per source in `build.py` and write the sentence from `data.json`. For example:
   "... World's Fair 2025, and 18 talks from other events with no view count".

## Should fix

1. **No real item in the first view.** At 1280 x 900 the panel shows counts and group names but no title and no
   id. The items start below the panel's fold. The bar asks for real items and ids in the first view. Fix: under
   the lens bars, add one compact line of three linked titles, the best-ranked talk, paper and news item in the
   box. Or cut the two grey caveat paragraphs (about 110 px) to one line so the item list shows without scrolling.
2. **Say what the starting box is.** The panel says "In your box" before the reader has drawn one. Add one line
   written from data: "Starting box: where 'Generation is cheap, understanding is expensive' gathers most. Drag on
   the map to draw your own."
3. **A label far from the box takes three clicks to reach a source.** Click a current label, read "0 of its N items
   are in the box", click "Box where it gathers most", then click a link. Fix: when a lit group has few items in
   the box (under 5), list its top-ranked items from the whole map under the lit note, marked "outside your box".
   That makes label, item, source two clicks. Do the same for clicks on small maps.
4. **Currents and themes look the same in "More here than across the map".** "Generation is cheap..." is a current.
   "Vibe coding and the shifting work of software" is a paper theme inside it. They sit as equals. Add small
   visible sub-heads "Currents" and "Themes". The lists already have aria-labels.
5. **Themes level, zoomed on the box.** Theme labels are placed in order of size. So the box's own top themes in the
   panel ("Vibe coding..." at 12.9x, "The harness is the product" at 7.3x) can lose their label. My simulation with
   estimated glyph widths drops both. Fix: place the lit theme and the themes in the panel's "More here" list first.
6. **Leaders are hard to follow over dense dots.** One px of `--muted` over the orange cloud fades, for example the
   leader of "Whose side is the assistant on?". Use `--ink-2` at 1.25 px. At the Currents level, consider drawing
   the dots at about 60% so the names and diamonds read first, as WizMap does.
7. **Phone.** The canvas has `touch-action: none`, so a swipe on the near full-width map draws a box instead of
   scrolling the page. The notes list this as known. On coarse pointers, use `touch-action: pan-y` unless "Draw a
   box" is pressed, or start in a third "Scroll" mode.
8. **Keyboard.** Arrows pan and Enter picks the dot under the cross, which is fair for 4,861 dots. But the names on
   the map can only be reached through "Light up". Add `[` and `]` to step through the placed labels with a visible
   ring, and Enter to light the one in focus.
9. **Self-test.** Add the checks that would have caught must-fix items 1 to 4: leader crossings 0, label boxes
   against the box edges 0, far labels placed `CUR.length + 1`. Update `notes.md` "Known weaknesses", which still
   says "Not yet seen in a real browser".

## What is good, keep it

- **Data truth is complete.** 140 of 140 checks match (`verify.txt`). They cover every one of the 4,907 item rows
  (lens, url, date, source, views, citations or points, theme, current and position, all against `data/`), the
  counts for 14 currents, "Not grouped" and 59 themes, and the 17 small maps with their hexagons, rebuilt by an
  independent nearest-centre binning. They also cover 19 rank groups with every item's rank, every current and
  theme anchor (rebuilt by brute force, 5 spread themes), the starting box (205: 99 / 81 / 25, 7.4%, 3.1%, 2.7%,
  11 not grouped), the lift rows in the screenshot (3.5x 112, 12.9x 33, 7.3x 11, 3.7x 34), all 230 word cells,
  the box words, and the neighbour mixing (62%, 53%, 71%) and theme agreement (20%, 29%, 13%) recomputed from the
  positions. No number is typed into the HTML. Words listed for an item always appear in its source title.
- **Links.** 15 item urls across talks, venue papers, arXiv, HN, newsletters and Bluesky equal `data/*.jsonl`
  and open. The 4 DOIs redirect to dl.acm.org with the same DOI and get ACM's bot wall 403, which counts as
  resolving. YouTube titles from oEmbed and HN page titles match the data. All five inspiration links are in
  `research/inspiration.md` and open.
- **Honest by construction.** "Near means similar wording. The axes, and distances between far regions, mean
  nothing" sits on the map. The mixing caveat comes with every box. The anchor tooltips give "obs of n items, lift"
  and say which themes are too spread. "Not grouped by the model" is a named group everywhere else, and the 46
  unplaced items have their own drawer, with the 20 untitled talks counted.
- **The box is the right main move.** Shares carry their denominators, lift needs at least 10 items and 1.5x,
  the words come from code with their counts, and items are ranked within their own event, venue-year or HN.
  It answers "what sits here" better than any static map would.
- **The small-map strip.** It uses one base map and per-source shares with "few items" flags, says that lens
  centring aligns per lens, and lights the source from a click.
- **The semantic zoom levels are visible and clickable** (Currents, Themes, Words, Titles, with the violet model
  mark on the first two). Plain scroll is not hijacked. Ctrl or Cmd with the wheel zooms, with a hint.
- **Colours come from tokens**, resolved through a probe so `color-mix()` works on canvas, and redraw on a theme
  change. No literal colours. No em dashes or emojis in the page's own copy. Lint ok.
- **The foot is specific to this page**, from method to stop rules to numbers, all written from `data.json`.

## Evidence

- Numbers: `scripts/verify/verify_06.py`, output in `verify.txt` (140 checks, 0 mismatches).
- Links: `links-checked.tsv` (20 links, 0 failing, 0 differing from the data).
- Labels: the screenshot, plus a node run of the page's own `FM.place()` on `data.json` at the screenshot's map
  size (832 x 501) with glyph widths taken from the screenshot. The run is approximate, so confirm every label
  fix in the real browser at 1280.
