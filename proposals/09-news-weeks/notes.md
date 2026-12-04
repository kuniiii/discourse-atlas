# 09 News Week by Week

## Question

Week by week, which conversations did the news carry, and did any of them jump beyond what chance gives?

## What the page is

One row per conversation: the 9 currents that have Hacker News stories, plus "Fits no current" (the news
"Other" theme, 149 of 729 stories) drawn with the same weight. 13 weekly columns (31 Aug to 23 Nov 2026) and a
grey one-day column for 30 Nov. Every Hacker News story is a dot in its week's cell. Dots fill fixed slots, four to
a line from the bottom, so the stack height is the count; dot size is the story's points in three steps. Behind
each cell a grey stepped wash marks the range chance gives that row in a week of that size. The wash covers
exactly the slots the top dot may land on, so "the top dot sits on grey" is the same test as "inside the band".
Only the 6 cells outside the band carry a label (stories vs expected, and the top story where it fits); the one
cell that survives a correction for 130 tries has an ink ring and the words "beyond chance".

Beside each row, on the same row lines: the row's share of all talks and all papers (whole window, context
only; a click opens that current in 04 Read This First), the sorted week (16 to 30 Nov) as chips shaped by source
family, and a readout of the cursor week's top story per row. The caption sits right under the dot rows. Rows that
only the sorted week has (4 currents with no news theme, 3 candidate currents marked "does not fit yet") follow in
a second grid on the same columns, below the caption.

The main interaction is the week cursor: click or drag across the weeks, or focus the chart and use the arrow
keys. The readout and the full story list below follow at once. The cursor opens on the latest full week
(23 Nov). Hover a dot for its points, title and date; click it to pin it in the readout. A switch adds the 89
newsletter items and 137 Bluesky posts as hollow marks above the dots, kept out of the bands. Hash routing:
`#week-2026-11-02` opens that week.

Below the figure: the cursor week story by story (every story, both links: the Hacker News discussion and the
article), and the sorted week block by block (the model's note, the first 3 items with "Show all N items", each
with its source link and whether the rows agree).

## Inspired by

- [Waves of Interest (Moritz Stefaner)](https://truth-and-beauty.net/projects/waves-of-interest): one row of
  attention per topic, read for where it sits in its cycle and how spiky it is. Here the reading is reversed by the
  data: the rows are mostly steady, and the page says so.
- [ThemeRiver (Havre, Hetzler, Whitney, Nowell)](https://www.pnnl.gov/publications/themeriver-visualizing-thematic-changes-document-collections):
  themes of a news collection as currents on one time axis, with the moments that stand out marked on it.
- [NLP Scholar (Saif M. Mohammad)](http://saifmohammad.com/WebPages/nlpscholar-demo-basic.html): the aggregate is
  made of the items, so every dot is one story you can open.
- [30 Years of American Anxieties (The Pudding)](https://pudding.cool/2018/11/dearabby/): real items one step from
  every chart, and counts read as direction, not measurement.

## What was computed, and how

`build.py` (run with the project venv; scipy for the binomial) reads `data/derived/items.json`,
`data/themes-news.json`, `data/currents.json`, `data/sorted-2026-11-30.json`, `data/news.jsonl` (only to match
the sorted week) and `data/derived/profile.json` (only to cross-check), and writes `data.json` (256 kB).

- Weeks start on Monday. 13 full weeks, 31 Aug to 29 Nov 2026, hold 729 Hacker News stories (45 to 66 a week);
  the week of 30 Nov is one day with 2 stories (asserted).
- Row of a story: the current of its news theme (each theme is in at most one current, asserted). 9 currents
  have Hacker News stories; "Fits no current" is the rest. Row order: Hacker News stories over 13 weeks,
  largest first, "Fits no current" last.
- Band per cell: p = row stories over 13 weeks / 729. In week w with n stories, X ~ Binomial(n, p), expected
  n x p. A count k is inside when P(X >= k) >= 0.025 and P(X <= k) >= 0.025. 6 of 130 cells are outside (3 high,
  3 low). The exact expected number of outside cells under chance is the sum of each cell's outside probability:
  3.42 (130 x 5% = 6.5 only for continuous counts).
- Correction: a cell is "beyond chance" when 2 x min(one-sided tails) x 130 < 0.05 (Bonferroni). One cell
  passes: "100x faster, but not the company", week of 2 Nov, 12 stories against 3.36 expected (one-sided p
  0.0001, "about 1 in 9,700"). build.py asserts this, plus 3 high and 3 low, and the Machines cell (19 vs 11.34,
  one-sided p 0.012) the judges named.
- Sorted week: 114 items matched to news.jsonl by url, by the linked page in `text`, or by title without points,
  the same three keys as `scripts/profile.py` (re-implemented, because profile.py runs its whole profile on
  import). 100 match, 14 Hacker News stories do not. Of 77 matched items in current blocks, the rows agree on
  25, put 37 in no current and 15 in another current. All asserted against `profile.json`.
- Row-end context: items of the current in all talks (of 1,359) and all papers (of 2,591).
- Dot size: points 150 to 499 (527 stories), 500 to 999 (161), 1,000 or more (43).
- An independent recomputation straight from `news.jsonl`, `themes-news.json` and `currents.json` (not via
  items.json) reproduced every cell's k, expected, lo and hi (0 mismatches) and the same 6 outside cells.

The page's script computes only formatting and layout: shares, "1 in N", positions, label fitting.

## What it cannot show

- Anything before 31 Aug 2026.
- Talks and research on the same clock. Their row-end shares pool the whole window and sit beside the rows.
- Hacker News stories under 150 points, or any other site.
- Why a jump happened. Labels name the top story, not a cause, and a row can jump because the model filed a busy
  story there: the "100x faster" row gets all its news from one theme, "Bubble or buildout? IPOs, debt and the
  missing payoff", so its jump in the week of 2 Nov is the Anthropic S-1 and IPO week (the row tooltip names the
  theme).
- Trends. 13 weekly counts of 0 to 19 per row cannot separate a slow rise from noise.

## Decisions and why

- **The truth check is the frame.** The headline under the figure reads "Mostly steady, one real jump" and gives
  the multiple-testing arithmetic in words. The lede says "one jump stands out".
- **Correction instead of a 1% band.** The judges' rule (one-sided p < 0.01) is not a correction: 1 cell against
  1.3 expected by chance is no evidence. A Bonferroni check over 130 cells is, and the same single cell passes.
  It also catches what a one-sided rule misses: in the same week of 2 Nov, "Machines that improve themselves"
  fell to 3 against 11.3 (one-sided p 0.0018). That cell is outside the 95% band and labelled, but does not
  survive the correction. The caption says both.
- **Chance gives 3.4 outside cells, not 6.5.** With whole counts and small n the binomial band is wider than
  nominal. The page prints the exact 3.4 and the foot says why it is not 6.5. 6 outside against 3.4 expected is
  still unremarkable (about a 13% chance of 6 or more under Poisson), which the page does not overstate.
- **Slots, not a free stack.** Points-sized dots stacked freely would make height mean points. Fixed slots keep
  height as count (what the band measures) and leave size for points, in three readable steps.
- **The stepped band.** A smooth band drawn at k/4 lines would let a cell inside its band poke above it (a
  partial top line). The wash over whole slots makes the picture's rule exact; node checks it on all 130 cells.
- **Cursor on click and drag, hover only previews.** If hover moved the cursor, moving the pointer to the readout
  would drag it across later weeks. Hover shows a light column and a tooltip; click, drag and arrow keys move it.
- **Readout aligned to the rows.** The top story of each row sits on the row's own line, so the whole week reads
  across at once. A clicked dot replaces the top story in its row (tinted) until the week changes or Escape.
- **Sorted week as chips, not bars.** Blocks hold 1 to 23 items: too few to rank. Filled chips mark items the rows
  agree on; light ones the rows file elsewhere; a grey ring is not in the corpus. Each chip opens its source.
- **Shape from the corpus.** One item the second pass labelled Hacker News (GLM-5.4) matches a Simon Willison post
  by title; the chip follows the matched item, so families read Hacker News 42, newsletter 32, Bluesky 40 (the
  file's own labels say 43, 31, 40). The foot says so.
- **Rows the sorted week alone has** sit in their own grid below the caption, so the 130-cell grid stays one
  block and the extra rows show the second pass's disagreement: 4 currents that have no news theme at all got items.
- **No lens dot on row labels.** Every row is news; the dot added nothing and cost the width that lets
  "Generation is cheap, understanding is expensive" fit two lines.
- **Self-test** drives the chart by keydown and pointer events on the SVG, clicks the layer switch and a
  sorted-week count, and checks counts against data.json, label overlaps and that every chip and story is a link.

## How it was checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

- Node, with the pure code cut from the page (between PURE START and PURE END) and the real data.json: the
  slot-wash rule equals the statistical verdict in all 130 cells; no stack enters the label strip and every band
  rect stays inside its cell, with and without the layer; all 6 labels place without overlap and inside the chart
  using glyph widths wider than the real faces; 2 of them fit their top story ("12 vs 3.4 beyond chance · I'm not
  convinced the AI bu..." and "8 vs 3.4 · LLM Voice").
- jsdom (a DOM without layout) with stubs for canvas, getBBox, scrollIntoView and PointerEvent: the assembled
  index.html loads with no console error and `atlasSelfTest()` returns ok with 7 steps; all 383 links are http(s).
- Lint passes. It warns that 13 source titles contain an em dash; those are the sources' own titles.

## Known weaknesses

- Not seen in a real browser. The first screen at 1280 x 900 is tight by my arithmetic: bar 53, head about 236
  (2-line question) or 267 (3-line), legend 34, grid header 50, dot rows 492, so the last dot row ends near 865 or
  896 px. If the question wraps to three lines and the legend to two, the bottom of "Fits no current" falls
  below 900. The 7 sorted-week-only rows sit below the fold by design.
- Label widths at 1280 come from canvas with the real fonts; the Machines high label (week of 16 Nov) may show
  "19 vs 11.3 expected" without its story if the title does not fit in the 122 px left after the low label beside it.
- The readout meta line is tight (about 220 px for "19 of 57 · 11.3 expected  above band"); it ellipsizes its
  left side rather than overflow.
- A week cursor of 14 positions is coarse; the drag is mostly a fast way to click.
- On phones the figure scrolls sideways inside its own box. On touch a tap moves the cursor and a swipe scrolls
  (no drag-scrub); below 1100px the label column is sticky. Not tried on a phone.
- The newsletter and Bluesky layer makes "Fits no current" 242 px tall in the last two weeks (all 137 Bluesky
  posts land there). Honest, but loud.

## Requests for the shared system

1. `Atlas.itemRow` could take `opts.dot` (a node to use instead of the lens dot), so the sorted-week list does not
   replace `.lens-dot` after the fact.
2. A shared "anchored label" helper (place a label in a strip, shift within bounds while covering its anchor,
   pick the longest candidate that fits) would serve 01, 08 and this page.
3. `Atlas.tip.show` could accept a pinned mode (pointer-events on, a close button), for pages that want a clickable
   card at a mark.
4. A token for chart label size (10.5 to 11 px) and a halo rule, as 01 asked.

## Review and fixes (30 Nov 2026)

The critic's verdict was "fix". After the fixes, `scripts/verify/verify_09.py` runs 11,141 checks with 0 mismatches
(before: 10,979 checks, 25 mismatches). The page's self-test passes in jsdom with 8 steps. Lint passes.

### Must-fix: all nine applied

1. **Expected values.** build.py now stores `e` at full precision (6 decimals), and the page rounds it once. With
   exact fractions, build.py asserts that every value is far from an x.x5 tie and that its one-decimal form matches
   n x m / 729. The 8 wrong cells now show 4.1, 4.1, 9.0, 2.7, 2.3, 9.7, 2.6 and 11.9.
2. **Coverage.** data.json keeps `cover` for every cell: 1 minus the chance of landing outside the band. The cell
   tooltip prints it. It reads "in 95 of 100" in 1 cell and 96 to 99 in the other 129. The legend now says
   "(at least 95%)".
3. **Row tooltip.** Theme counts now cover the 13 full weeks, the same window as the headline. build.py asserts
   that they add up (Machines 145, No rogue agents 73). The tooltip names the window.
4. **Caption.** It now says "chance gives that many or more about 1 in 9,700 times".
5. **No typed numbers.**
   - The trend sentence computes both ends (0 to 19).
   - The full width of the context bars comes from the data: the largest share (24.1% of talks), rounded up to the
     next 5%, which gives 25%. That one value sets the bar widths, the tooltip ("Bars run to 25%") and the foot.
6. **Readouts clipped.**
   - The readout now has 3px top padding, a 12px meta line and 13px title lines.
   - The title's line clamp comes from the row height: 2 lines need 42px, and taller rows show 3.
   - The self-test checks that no `.nw-read` or `.nw-label` overflows, at rest and in all 14 weeks.
7. **Sorted-week key on the first screen.** A second legend line uses the same glyphs as the chips: shape is the
   source, fill is whether the rows agree.
8. **Context cells link.**
   - Each cell links to `{{LINK_04}}#cN`. Proposal 04 opens a current by `#cN` in currents.json order, the same
     index as the row's current (checked in its code).
   - Each link has an aria-label and a tooltip line, and the 4 sorted-only current rows link too.
   - "Fits no current" stays a plain cell, and its tooltip says why.
9. **Model tag.** The week list header now carries "grouped by a model".

### Should-fix

1. **Lede.** Applied in a shorter form so it stays on two lines: "Each dot is a Hacker News story in the
   conversation a model filed it under. Grey is what chance gives: most weeks stay inside it, one jump stands out.
   Click a week to read it."
   - Measured with the Plex Sans font file, the suggested wording wraps to three lines at the 594px measure. That
     would push the last dot row past 900px.
   - "most" is computed: 6 of 130 cells sit outside.
2. **Caption moved.** The grid is split in two, on the same columns: the dot rows, then the caption, then the rows
   only the sorted week has.
3. **Label strip.** Applied with a different number.
   - A row that carries a label gets an 18px strip, not 16, so the down-tick and the jump ring both sit below the
     text. The baseline is at 12.5px.
   - To pay for it, rows with no label keep 8px of air over their tallest stack (only "Fits no current" changes,
     62 to 57px), and the minimum row is 44px (the readout needs 42).
   - Rows are now 67, 7 x 44, 49 and 57px.
4. **Label anchors.** Each anchor is now a 1.5 x 4px down-tick at the column centre, drawn under the dots. It starts
   at 16.75px, below the descenders (about 15px). The cell that survives the correction keeps its ring instead.
5. **Page length.**
   - Each sorted-week block shows its note and first 3 items, with "Show all N items" when it holds 5 or more.
   - Every item stays in the DOM (hidden), so links and the critic's checks still reach it.
   - The grid's count button opens the block and scrolls to it.
6. **Phone.**
   - The chart uses `touch-action: manipulation` (pan-x, pan-y and pinch-zoom).
   - On touch, a tap moves the cursor and a swipe scrolls. There is no drag-scrub.
   - Below 1100px the label column is sticky. Not tried on a phone.
7. **"What this cannot show"** now says "what scored 150 points or more on Hacker News".
8. **Foot file list.** It names all six files build.py reads.
9. **fam_as_filed.** `stats.sw.fam_as_filed` now comes from the sorted file's own labels: 43, 31, 40 (asserted),
   next to the matched 42, 32, 40.

### Not changed

- **Should-fix 10 ("Rows" to "Conversations").** The label header is 190px wide. "Conversations" plus the 132px model
  tag do not fit on one line. On a second line, the tag would run into "week starting" and "Hacker News stories" on
  the right. "Rows" stays, with its model tag.
- **No must-fix was wrong.** Everything the review lists as good is kept: the frame, the slots and stepped wash,
  the aligned readout, the separate sorted week, equal weight for "Fits no current", and the tokens.

### Shared helpers

Two workarounds are gone because the helpers now cover them. Both were checked in jsdom.
- The svg's grid placement now goes in through the style object of `Atlas.svg`. It renders as
  `grid-column: 2; grid-row: 1 / 12`.
- The row tooltip no longer filters out nulls, since `Atlas.tip.show` skips them. It still renders the same 5 lines.

### First screen

I did not check this in a browser. By arithmetic, the last dot row should end near 882px (it was 868):
- legend 27 + 6 + 18px (was 27);
- grid top near 349px;
- header 50px and rows 481px.

The self-test now measures this at 1280 wide and fails if it is over 900px.

If the real fonts wrap the lede, or the first legend line, onto one more line, the last row lands near 905px. The
self-test would report that. The fix then is to shorten the "outside band" legend item.

### Verify script and self-test

- **Verify script.** It changed only to follow these deliberate changes; the list is at its top. Its
  recomputations are unchanged. New checks: per-cell coverage, in data.json and in every tooltip; theme counts adding
  up, in data.json and in the row tooltips; and `fam_as_filed`.
- **Self-test.** Steps 1 to 7 keep their names, and step 1 gains three checks: no readout or label clips, every
  context cell links to its current, and at 1280 wide the dot rows end above 900px. Step 7 first closes the
  sorted block, checks that it shows 3 items, and checks that its count opens all of them. The new step 8 walks all
  14 weeks by keyboard. The test restores the reader's open blocks afterwards.
