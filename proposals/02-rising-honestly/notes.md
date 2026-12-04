# 02 Rising, Honestly

## Question

Which themes really gained or lost share from 2025 to 2026, measured like for like, and how often does the
model's "rising" label hold?

## What the page is

Two slope charts side by side, on one shared scale: talks on the left, venue papers on the right. Each line
is one theme (grouped by a model), from its share in 2025 to its share in 2026, with a Wilson 95% interval at
each end (faint at rest; the hovered and the selected line show theirs in colour). A line wears its lens colour
only when a two-proportion test gives |z| of 2 or more; every other line is grey. Names sit at the 2026 end (the
model's name cut at the colon, wrapped to two lines where long, dodged with a leader), and the coloured and
selected lines carry their value at both ends. A caption at the top of each name column says the finding in
words ("4 rose and 4 fell beyond noise (coloured); 11 within noise (grey)"; for papers "None of 20 moved beyond
noise. Nearest to it: ..." with that line's values at both ends). The first screen opens with the top riser
("Context is the new code", 3.3% to 7.0% of talks) selected, named under the chance line ("Listed below: Context
is the new code, 13 + 68 talks"), a button that goes to the lists.

- **Switch the comparison.** Talks: all talks (392 vs 967) or World's Fair only (304 vs 544), because each
  year holds a different set of conferences. Papers are always venue papers by year (594 vs 1,002), arXiv
  left out. The switch also re-scores the claim cards and the ranked lists.
- **Show the trap.** Redraws both charts the naive way: raw counts per half-year with arXiv in. A banner
  inside each plot says why it lies ("all 19 talk themes peak in 2026-H1"; "18 of 20 paper themes peak in
  2026-H2, when 995 arXiv preprints arrive"), and a strip of monthly towers under each chart shows the
  sampling (talks in 7 of 22 months; arXiv only 2 Aug to 27 Nov 2026). Never the default. `#trap` opens it.
- **Hover a line** for both shares with n, the verdict with z, the full theme name and the intervals.
  **Click** (or Enter) for the full item list of both years, every item linked to its source; the panel
  scrolls into view and has a "Back to the charts" button. Arrow keys move between lines (Up/Down in a
  chart, Left/Right across charts).
- **The model's claims (14 rows on one shared axis).** Per current: its name and the model's label (rising,
  steady, peaked), the result (rising: Confirmed, Contradicted or Within noise; steady: Consistent or
  Contradicted; peaked: Cannot test), a talks dumbbell and a papers dumbbell (2025 hollow and 2026 filled,
  95% whiskers, a hatched "not grouped here" stub where the model put no theme of that lens in the current,
  never a zero), the measured sentence, and in a details element the model's reason, its summary, theme counts
  per lens and a link to 07 Reading With Receipts. Filter chips by result. A dumbbell click lists the
  current's items in that lens.
- **Every theme, ranked by its test.** The table view, closed at first: per lens, rose / within noise / fell,
  sorted by z, shares with counts, a bar of the change in points. A row click selects the theme.

## Inspired by

- [Map of Science (ETO)](https://sciencemap.eto.tech/) and its [red-hot topics post](https://eto.tech/blog/red-hot-topics-ai-research-insights-map-of-science):
  growth as a cluster's own share of recent work, never its raw count.
- [State of Neuroscience (Stefaner)](https://truth-and-beauty.net/projects/state-of-neuroscience):
  trend measured as change in share, and a few findings computed by code above the picture (here the lede).
- [State of AI predictions](https://www.stateof.ai/predictions): each claim as a card with a verdict badge
  and a short reason, filterable by verdict.
- [Data Stories 134 on uncertainty](https://archive.datastori.es/episode/134): show the uncertainty itself
  (intervals on every point, the chance note), not an asterisk.

## What was computed, and how

`build.py` (project venv) reads `data/derived/items.json`, the theme files and `data/currents.json` through
`scripts/common.py`, and writes `data.json` (0.53 MB).

- Pools: all talks by year; World's Fair 2025 vs World's Fair 2026 (the exact sources, so the 2 and 7
  "online" talks are out); venue papers by year (`source_kind == "venue paper"`: CHI, PACM HCI, UIST, DIS,
  IUI, C&C). arXiv is out, so its 995 preprints fall away, and with them the second copy of the 38 papers
  that exist as both preprint and venue paper; the venue copy stays among the 1,596 venue papers (asserted:
  38 title matches, venue titles all unique).
- Share = theme items in pool and year / all pool items in that year. Wilson 95% intervals. Two-proportion
  z test with a pooled standard error; |z| >= 2 is "beyond noise". P(|Z| >= 2) = 4.6%, so the 39 tests on
  the page (19 talk themes + 20 paper themes, "Other" included) pass about 1.8 times by chance alone.
- A current's share in a lens = items of all its themes in that lens. The label check: rising is confirmed
  when a share rose in a lens and fell in none, contradicted when a share fell (or rose in one lens and fell
  in another), and within noise when nothing moved; steady is consistent when nothing moved and contradicted
  when something did; peaked cannot be tested with two yearly points. The same rule runs in `build.py` and in
  the page (the node test checks they agree).
- Asserts: every denominator (392/967, 304/544, 594/1,002), the sum of theme counts per pool and year,
  every theme and current test (k, n, z, verdict) against `data/derived/profile.json` (written by
  `scripts/profile.py`, a separate computation), half-year and month counts against
  `data/derived/currents_index.json`, every label result with all talks against `profile.json`'s own tally
  (rising 1 confirmed, 1 contradicted, 9 within noise; steady 2 contradicted), the World's Fair scores (2 / 2 / 7;
  steady 2 consistent), and the first-30-second numbers from the selection (3.3 to 7.0, 2.0 to 5.2, 1.5 to
  3.7; four fallers).
- Also computed for the page: the interval coverage `meta.ci_pct` = round(100 erf(1.96 / sqrt 2)) = 95, used
  wherever the page says "95%", and the distinct publication dates per venue and year (10 of 12 venue-years
  have one or two; PACM HCI, a journal, has 7 in 2025 and 9 in 2026).
- Trap: raw counts per half-year (talks 375 / 17 / 914 / 53; research 421 / 173 / 754 / 1,243, of which
  995 arXiv in 2026-H2), the half-year in which each theme peaks, and items per month Jan 2025 to Nov 2026
  (talks; venue papers and arXiv separately).
- Lists: every talk and venue paper, ordered by views or citations (unknown last, then newest first); per
  comparison, theme and year the indices of its items, so each count the page shows is the length of the
  list it opens (asserted in build and in the node test).
- The page formats counts (shares, z text, sentences); it computes no new counts.

Results with all talks: up beyond noise: Context is the new code (3.3% to 7.0%), Trust but verify (2.0% to
5.2%), Stop renting intelligence (1.5% to 3.7%), Generation is cheap, verification is expensive (2.0% to
4.4%); down: Why AI makes you 100x faster (10.7% to 7.3%), From writing code to steering agents (8.4% to
5.4%), Latency is a budget (4.8% to 2.6%), RAG is dead (9.4% to 5.9%). Venue papers: none of 20. Rising
labels: 1 of 11 confirmed (Stop renting intelligence), 1 contradicted (AI in the room), 9 within noise; both
steady labels contradicted. World's Fair only: 2 up (context, self-improving systems), 4 down (evals, voice,
changing craft, Other); rising 2 confirmed, 2 contradicted (Who decides what 'good' means?, AI in the room),
7 within noise; both steady labels consistent.

## What it cannot show

News (no history before 31 Aug 2026); anything finer than a year; why a theme moved; whether a flat small
theme is truly flat (wide intervals: "flat" means not shown to move); whether the two years of talks are
comparable at all (different conferences, hence the World's Fair view); what a talk said (titles only).

## Decisions and why

- Both lenses side by side on one scale, not a switch between them: the picture is the contrast (blue
  lines on the left, an all-grey panel on the right). The switch only changes which talks count.
- Colour only on tested movers; up vs down is read from the slope, so no second hue is needed and colour
  still follows the lens. "Other" is drawn and tested (it is in the 39) but labelled "Other (no topic)" in
  italics. In the World's Fair view it falls beyond noise; the label says what it is.
- Intervals on every point, faint at rest for every line (they merge into a soft column, which is the honest
  picture); the hovered and the selected line show theirs in lens colour with caps. Before the review the
  movers' intervals were coloured at rest and merged into one solid bar on the 2025 column.
- Values at both ends only for coloured and selected lines (and, in a chart with no mover, the line nearest to
  moving), names for all; hover gives the rest. A number on all 78 ends buried the picture.
- Label placement: least-squares block dodging (blocks of colliding labels centre on the mean of their
  targets), gap 13 to 16 px from the plot height, leaders fan across 16 px. The longest leader in the talks
  chart is about 115 px; order is kept, so leaders never cross.
- Plot height fits the first screen (viewport height left below the chart head, 300 to 440 px). The trap
  keeps that plot height and adds its banner and strip, so the trap view is taller.
- The claims follow the talks switch, so the reader sees the results move (rising 1 / 1 / 9 with all talks,
  2 / 2 / 7 with World's Fair only; steady 2 contradicted vs 2 consistent). Rows keep the model's order
  (rising, steady, peaked) so they do not jump when the switch moves.
- The lede follows the switch too ("with all talks" or "with World's Fair talks only"), computed in the page
  from data.json, and names the confirmed currents.
- A chart click scrolls the item panel into view: at 1280 x 900 the charts fill the first screen, so the
  panel sits just below it. Hover is for browsing; click means "show me the items".
- Link to 07: `{{LINK_07}}` (the assembler points it at 07 on the shelf, or its artifact once published), in
  the claims intro and in each row's details.
- `#wf` and `#trap` open those states.

## How it was checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

- Node, pure code cut from the page (`PURE START` to `PURE END`) on the real `data.json`: the dodge keeps
  order, spacing and bounds over 2,000 random cases; at chart widths 584, 480 and 360 and heights 300, 343
  and 440, no name labels overlap, none leave the plot, intervals stay inside the scale, left value labels
  keep 14 px; the trap layout keeps names in its plot and clear of the strip; z text never contradicts its
  verdict after rounding; the page's label check matches `build.py` for every current in both comparisons;
  every list index points at an item of the right lens, year and theme, and list lengths equal the counts.
- linkedom (a DOM without layout) with small stubs: the assembled page loads with no error, every text
  reads as intended (dumped and read), and `atlasSelfTest` passes from three start states (plain, `#wf`,
  `#trap`) and restores each: 19 and 20 lines with 8 and 0 coloured; hover tooltip opens with "10.7% → 7.3%";
  click a paper line, 10 + 29 items all linked; ArrowDown then Enter moves and opens with a focus ring;
  World's Fair redraw (304 / 544, 6 coloured, 10 + 41 items); trap (2 banners, 4 columns, 23 towers, 0
  label overlaps, switch disabled; End on the paper towers shows "359 papers") and back; a claims row
  (95 + 232 items); the Confirmed filter (1 row); the ranked table opened and a row (8 + 50 items). This list
  was rerun after the review's fixes; see Review and fixes for what was added.
- Lint passes (it warns that 47 source titles contain an em dash; those are the sources' own titles).

## Known weaknesses

- The fixes below are not yet seen in a real browser (builders do not open one). Label widths come from canvas
  with the real fonts; at 1280 two research names wrap to two lines and none is cut. In the trap view the
  names are still cut with an ellipsis where long (hover gives the full name).
- Talk labels between 3% and 7% in 2026 pile up, so a few leaders are long (up to about 115 px).
- Several talk movers sit just over the line (z 2.04 to 2.13). The page says any single coloured line
  could be chance; the World's Fair view shows which ones survive: "Context is the new code" rises in both
  views, "From writing code to steering agents" and "Latency is a budget" fall in both.
- The selection named "verification 2.0% to 4.5%"; the code gives 43 of 967 = 4.4% (profile.json rounds
  twice). The page shows 4.4%.
- A current's share partly reflects how many themes the model put in each lens; the card names the counts
  and the tooltip says so, but the dumbbells do not correct for it.
- Talks without view counts (all 304 World's Fair 2025 talks) sort last in the lists.

## Requests for the shared system

1. Met: `{{LINK_07}}` now works and the page uses it. Still open: an anchor per current in 07, so a row
   could open 07 at that current.
2. Met: `Atlas.svg` takes `dataset`; the page now uses it (see Review and fixes).
3. A small shared stats module in `scripts/` (Wilson interval, pooled two-proportion z, the like-for-like
   pools). Today they live in `scripts/profile.py`, which runs everything on import, so this page re-implements
   them and asserts against `profile.json`. Pages 03 and 07 will need the same rules.
4. A shared style for model-written text quoted on a page (the reason or claim text beside a model-tag), so
   02, 07 and 09 show "a model wrote this" the same way.

## Review and fixes (30 Nov 2026)

The critic's verdict was "fix": every computed number matched, one typed sentence was false, and the label
check said more than the test shows. All seven must-fixes are applied, and eleven of the twelve should-fixes;
one was done another way. After the fixes: `build.py`, `assemble.py` and `lint_page.py` pass, and the critic's
`scripts/verify/verify_02.py` gives 1,419 checks and 0 mismatches (`verify.txt`).

### Must-fix, all applied

1. **The label check.** "Does not hold" is gone. Rising is Confirmed (rose beyond noise in a lens, fell in
   none), Contradicted (fell in a lens, or mixed) or Within noise (nothing moved); steady is Consistent or
   Contradicted; peaked stays Cannot test. With all talks: rising 1 / 1 / 9, steady 2 contradicted. With
   World's Fair: 2 / 2 / 7, steady 2 consistent. build.py asserts each of these against the label-to-verdict
   tally in `profile.json` and against the review's numbers. The page's rule, the filter chips (All,
   Confirmed, Contradicted, Within noise, Consistent, Cannot test; a chip with 0 is disabled), the score line,
   the lede and the node test follow.
2. **Cut paper names.** A name that does not fit wraps to two lines (`RH.nameLines` uses `RH.wrap`; a third
   line would be cut). `dodge` takes a height per label (the gap, plus 13 px for a second line), and the chart
   grows rather than clip if names ever overflow. Cutting is kept only below 480 px of chart width. The self
   test now counts cut names and expects 0 at 1280.
3. **Words and numbers inside the plots.** Each slope chart has a computed caption at the top of its name
   column, and the papers chart shows the values at both ends of its line nearest to moving (largest |z|,
   picked in code), so it has numbers at rest. Two choices differ from the review's text:
   - Wording: "Nearest to it: Reshaping professional work, expertise and labor, 4.0% to 2.6% (24 of 594, 26 of
     1,002), z −1.6", not "Largest change". The line is picked by |z|, and by points it is not the largest
     change: Beyond the prompt box moved +2.2 points against −1.4. "Largest change" would be false.
   - Placement: the caption sits in the free band beside the column heads (baselines 14, 27, 40 px), and the
     names start below its last line (4 px lower than before for the three-line papers caption, unchanged for
     talks), rather than 26 px lower in both charts. The papers chart needs 22 name lines; a fixed 26 px would
     push its gap toward 13 px at 1280 x 900, where text boxes start to touch. The node test checks the names
     never start above the caption.
4. **The false foot sentence.** build.py counts distinct dates per venue and year and asserts that only PACM
   HCI has more than two. The foot now prints "10 of 12 venue-years carry one or two proceedings dates; PACM
   HCI, a journal, has 7 in 2025 and 9 in 2026", all from data.json. ("A journal" is a name fact, set in
   build.py as `JOURNALS`.)
5. **"95%" typed five times.** `meta.ci_pct` = round(100 erf(1.96 / sqrt 2)) = 95, asserted in build.py; the
   interval line, legend, how-to, card key and foot all use it.
6. **"Fall away".** The foot and this file now say: the 995 arXiv preprints fall away, and with them the second
   copy of 38 papers that exist as both preprint and venue paper (the venue copy stays).
7. **The lede.** It says "with all talks" and is redrawn when the switch moves ("with World's Fair talks only,
   2 talk themes gained share ... 4 lost it ... 2 show a rise beyond noise"). It names the confirmed currents,
   in quotes.

### Should-fix

- Applied as asked: claim cards became 14 aligned rows on one shared x axis (name and model label, result
  badge, talks dumbbell, papers dumbbell, the measured sentence below, the reason in a details element), and
  the ranked table is closed at first ("Show all 39 themes as a table"); links to 07 via `{{LINK_07}}`,
  labelled "Full prose: 07 Reading With Receipts"; a "Listed below: Context is the new code, 13 + 68 talks"
  button under the chance line that goes to the lists (a long name is cut there with its full text in the
  title, so the toolbar keeps one row); the selected line gets a 5 px surface halo and its values in bold ink
  at both ends; "Venue papers by year, arXiv out" is plain muted text; "not grouped here" rows are no longer
  tab stops; ranked bar titles print "0.0 points" when the change rounds to zero; column heads read "392 talks
  in 2025, 967 in 2026"; below 480 px of chart width the gutter is 46 px and the slope 90 px (names get 197
  px at a 360 px chart instead of about 120), and a y tick label hides where a value label reaches it; in the
  World's Fair view "Other" is labelled "Other: the model's leftover group shrank" and its tooltip says so.
- Applied another way: the merged intervals (should-fix 4). Instead of offsetting the eight movers' whiskers
  by a few px, every interval is faint at rest and only the hovered or selected line shows its own in colour
  with caps. Offsets would have detached the whiskers from their dots.
- The trap's monthly towers (should-fix 8): applied the keyboard option. The strip is one tab stop; Left,
  Right, Home and End step through the months with the same tooltip, a focus ring on the month, and an
  aria-valuetext.

### Shared helpers

- The workaround for `Atlas.svg` and `dataset` is removed: chart lines, towers and dumbbell rows now set
  `dataset` through the helper and read `el.dataset`. The page also passes null into `Atlas.tip.show` for the
  "Other" line. Tested in linkedom: the self test hovers a line (a null in the tooltip list), clicks lines and
  rows, and steps the keyboard through both charts and the towers; it passes from the plain, `#wf` and `#trap`
  start states and restores each.

### What did not change, and why

- The trap view still cuts long names with an ellipsis: it is never the default, its plot is narrower, and
  the review did not ask for it.
- The concept, the two panels on one scale, colour only on movers, the chance line, the trap toggle and its
  in-plot reasons, the World's Fair switch, hover and click, the keyboard model and the foot structure stay as
  they were (the review's "keep" list).

### How the fixes were checked (no browser)

- The node test of the pure code: the new dodge equals the old one when every label has one line, and keeps
  order, spacing by height and bounds over 3,000 random cases; at chart widths 584, 480 and 360 and heights
  300 to 440 no names overlap or start above the caption, and none is cut at 584 or 480; the rule gives the
  review's tallies and every case of rising and steady; no change prints a signed zero.
- linkedom with stubs (glyph widths slightly wider than the real fonts, text boxes per line, the details
  toggle): the self test passes from three start states, with 0 label overlaps, 0 names cut, two research
  names on two lines, both captions as computed, the lede following the switch, Confirmed showing 1 row, and
  the ranked table opening.

