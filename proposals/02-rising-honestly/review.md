# Review: 02 Rising, Honestly

Critic's review, 30 Nov 2026. I did not build this page. Sources: the screenshot at 1280 x 900, `src/page.html`,
`build.py`, `notes.md`, the spec (selection.json nn 02), BAR.md, DESIGN.md, data-profile section 9, and the
lead's browser report.

## Verdict: fix

The numbers are right. All 1,407 recomputed values match what the page shows. The one mismatch is a typed
sentence in the foot. Every link resolves. The first screen is the strongest of its kind so far: a computed
lede, two slope panels on one scale, colour only on tested movers, a chance line, and the trap toggle.

What keeps it from passing:
- The claim cards say "Does not hold" for labels the test only failed to confirm. That contradicts the page's
  own caveat.
- Two paper names are cut off at 1280.
- The plots carry no plain-word annotation, and the papers chart shows no numbers at rest.
- Four small items in the copy need fixing (must-fix 4 to 7).

None of these needs a new approach.

## Data truth (what was checked)

- `scripts/verify/verify_02.py` recomputes from `data/*.jsonl`, `themes-*.json` and `currents.json` only. It
  reads no `data/derived/` and imports neither build.py nor common.py. Output: `verify.txt`. 1,408 checks, 1
  mismatch (must-fix 4). It rebuilds each shown string with the page's own JS formatting (toFixed emulated
  exactly) from both sources and compares the strings.
  - Pools: 392 / 967 talks, 304 / 544 World's Fair, 594 / 1,002 venue papers. Also the events and counts
    in the foot, the 995 arXiv preprints dated 2 Aug to 27 Nov 2026, and the 38 papers that exist as both
    preprint and venue paper (venue titles all unique).
  - All 58 theme rows across the three comparisons: k, Wilson 95% intervals (within 1e-5), z (within 0.006),
    verdict, and the ids behind every list. Each list length equals its count.
  - Shown text checked: the lede sentence, the chance line ("39 tests, about 2, 8 did"; 6 with World's
    Fair), "4.6%" and "1.8", the y ticks, all 14 value labels on mover lines, the item panel on load
    (3.3% (13 of 392) to 7.0% (68 of 967); z 2.6; intervals 1.9% to 5.6% and 5.6% to 8.8%), and all 58
    ranked rows (shares, counts, z, change in points).
  - Claim cards: all 14, in both comparisons. That covers the label tallies, the score line, the filter
    chip counts, every measured line, every dumbbell value and interval, and the hatched stubs. Also the
    "All 14 reasons quote raw counts" claim, rechecked with a stricter rule that ignores years and
    half-years.
  - Trap: half-year counts, all 39 theme tooltips, the peak tallies (no ties), both banners, all 23 months
    of the three tower series, and "7 of 22 months".
  - Foot: news dates, 304 of 304 World's Fair 2025 talks without views, 324 of 1,359 and 309 of 848, and 0
    venue papers without citations.
  - All 2,955 list items: id exists, url, date, source label, views or citations, theme, and title
    (venue papers exact; talk titles are a part of the source title). The list order follows the stated
    rule.
- Links (`links-checked.tsv`): 21 opened, all good.
  - 15 item urls (6 talks from 6 events; 9 papers from all 6 venues) equal the url of that id in
    `data/*.jsonl`. The 6 YouTube links return 200.
  - The 9 doi.org links redirect to the matching `dl.acm.org/doi/...` and get 403 from ACM's bot wall. I
    count them as resolving.
  - The 5 inspiration links return 200, and each appears in `research/inspiration.md`. The home link
    returns 200.
- Numbers typed by hand in `src/page.html`:
  - "95%" appears five times (must-fix 5).
  - Acceptable: the years in the question come from the spec. "Proposal 02 of 9" and "07 Reading With
    Receipts" are names. "Data Stories 134" is a title. "Claude Opus, 30 Nov 2026" matches `currents.json`
    meta (claude-opus-5-5, made 2026-11-30) and the wording DESIGN.md prescribes.
- Rules:
  - No raw count over time is drawn as a trend, except in the trap. The trap is never the default and
    carries its warning inside the plot.
  - Denominators are in words everywhere. "Grouped by a model" appears in every view (legend, item panel,
    cards, ranked table, trap legend).
  - Talks are shown as titles only, and no abstracts are shown. No em dashes or emojis in the page's own
    copy; lint counts 47 em dashes, all in source titles.

## Must-fix

1. **The label check overclaims. "Does not hold" is not what the test shows.**
   - Where: build.py `outcome()`; page.html `RH.outcome` (line 372), `RES_WORD` and `FILTERS` (951),
     `renderClaimsHead` (955), `renderLede` (434).
   - Problem: with all talks, 12 cards wear "Does not hold": 10 rising and 2 steady. Of the 10 rising
     labels, only one is actually contradicted: "AI in the room" fell in talks, z −2.1. The other nine are
     within noise. The foot itself says "Flat means
     not shown to move, not shown to stay". So the badge says the model is wrong where the data only fails
     to confirm it. The mirror case: in the World's Fair view, "steady" gets "Holds" when nothing moved,
     which is also absence of evidence. On a page named "Honestly" this is the claim a reader carries away.
   - Fix: three results for rising:
     - **Confirmed:** rose beyond noise in a lens and fell in none.
     - **Contradicted:** fell beyond noise in a lens, or mixed.
     - **Within noise:** nothing moved.

     Steady gets "Consistent" (nothing moved) or "Contradicted" (something moved). Peaked stays "Cannot test".

     Score line, from the data: with all talks, rising is 1 confirmed (Stop renting intelligence),
     1 contradicted (AI in the room) and 9 within noise; steady is 2 contradicted. With World's Fair only,
     rising is 2 confirmed, 2 contradicted (Who decides what 'good' means?, AI in the room) and 7 within
     noise; steady is 2 consistent.

     Lede: "Of the 11 currents a model labels rising, 1 shows a rise beyond noise when measured like for
     like, 1 a fall, and 9 stay within noise." Name the confirmed one, computed.

     Keep build.py and the page on one rule. Keep the asserts: `rising|confirmed == 1` against profile.json.
     Update the filter chips and the node test.

2. **Two paper names are cut with an ellipsis at 1280.**
   - Where: `drawSlope`, line 600 (`RH.truncate`).
   - Problem: the cut names are "Authorship, ownership and homogenization in creative co-cre…" (research:0)
     and "Generative AI as access technology and its sighted, neurotypi…" (research:7). Both have no colon,
     so the short name is the full name. BAR §2 says nothing clips at 1280.
   - Fix: wrap a name that does not fit `G.nameW` to two lines with `RH.wrap` (a second tspan, dy 13).
     Give each label a height of 1 or 2 slots, and let `dodge` take per-label heights: a block's length is
     the sum of its heights times the gap. The papers chart has room: 22 slots × 13 px is less than the
     300 to 440 px plot. Keep `truncate` only as the phone-width fallback. Add to self-test step 1: count
     chart names that end in "…" and expect 0 at 1280.

3. **No plain-word annotation inside either plot, and the papers chart shows no numbers at rest.**
   - Where: `drawSlope`, `paintSel` (the `show` filter, line 733).
   - Problem: BAR §2 asks for plain-word annotations inside the plot, like the pilot's corner captions.
     Here the result sits in the lede and the toolbar, not on the charts. The papers panel is all grey
     with names only, so its finding (nothing moved) has no number on the chart. The lead noticed this.
   - Fix:
     - Put a computed caption at the top of the name column in each plot, and start the name dodge two
       lines lower (`lo = top + 6 + 26`).
     - Talks: "4 rose and 4 fell beyond noise (coloured); 11 within noise (grey)."
     - Papers: "None of 20 moved beyond noise. Largest change: Reshaping professional work, 4.0% to 2.6%
       (24 of 594, 26 of 1,002), z −1.6."
     - In a chart with no movers, also give the largest-|z| line its values at both ends in grey, so the
       papers chart shows numbers at rest.
     - All values come from data.json. Pick the largest line by |z| in code.

4. **A typed claim in "What this cannot show" is false for PACM HCI.**
   - Where: `renderFoot`, line 1158: "each venue-year is one or a few proceedings dates".
   - Problem: true for CHI, UIST, DIS, IUI and C&C (1 or 2 dates per year). PACM HCI has 7 dates in 2025
     and 9 in 2026 (journal issues). See verify.txt.
   - Fix: compute distinct dates per venue-year in build.py, and print "most venue-years carry one or two
     proceedings dates; PACM HCI, a journal, has 7 in 2025 and 9 in 2026".

5. **"95%" is typed by hand five times.**
   - Where: lines 430 (`ciLine`), 460 (legend), 486 (how-to), 976 (card key), 1148 (foot).
   - Fix: in build.py write `meta.ci_pct = round(100 * math.erf(Z95 / math.sqrt(2)))` (= 95), and use
     `${M.ci_pct}%` in all five places. This is trivial, but the rule is literal.

6. **The method sentence says 38 papers "fall away". Their venue copies stay.**
   - Where: `renderFoot`, line 1146–1147: "so the 995 arXiv preprints and the 38 papers that appear both as
     preprint and venue paper fall away".
   - Problem: the 38 are in the 1,596 venue papers. Only their arXiv copies leave with the 995.
   - Fix: "so the 995 arXiv preprints fall away, and with them the second copy of 38 papers that exist as
     both preprint and venue paper (the venue copy stays)." notes.md has the same wording.

7. **The lede does not say which talks it counts, and it stays put when the switch moves.**
   - Where: `renderLede` (434), `setComp` (495).
   - Problem: in the World's Fair view the chart shows 2 up and 4 down, and the cards say 2 of 11. The
     lede above still says "4 ... and 4", "1 rises", with no "all talks". A number on screen then
     contradicts the view below it.
   - Fix: add "with all talks" to the lede's first sentence. Better: re-render the lede in `setComp`, so it
     reads "with World's Fair talks only, 2 ... 4" in that view.

## Should-fix

1. **The lower half: the claim cards take about a third of the page.**
   - Problem: 14 cards in a 3-column grid make 5 rows of tall cards. By construction that is roughly
     2,200 px of the 6,246. Each card repeats the same frame: model tag, badge, name, question, two-row
     dumbbell, measured line, quoted reason, foot. Cards in a grid also cannot be compared with each
     other, even though their dumbbells share a scale. This borders on BAR §4 "no card soup".
   - Fix: turn them into a claims table of 14 aligned rows with one shared x axis at the top.
     - Columns: current name with its model-tag label; the result badge; the talks dumbbell; the papers
       dumbbell. Keep hatched stubs where a lens has no theme.
     - A second line shows the measured sentence. The model's reason opens on row click or Enter, inside a
       `<details>`. Keep the filter chips and the row click that lists items.
     - That is about 14 × 56 px, roughly 800 px. The result column becomes a scannable "1 of 11", and
       current sizes become comparable at a glance.
   - The rest of the lower half: the item panel earns its length (full linked lists). The ranked table
     repeats the charts as text. Keep it as the accessible table, but consider closing it by default
     under "Show every theme as a table".

2. **Link the cards to 07 directly.**
   - Problem: each card links to the atlas home, labelled "on the atlas home". `scripts/assemble.py` now
     supports `{{LINK_07}}` (`link_for` falls back to the shelf page).
   - Fix: use `href="{{LINK_07}}"`, labelled "Full prose: 07 Reading With Receipts". The spec asks for
     this, and notes.md request 1 is now met. Since `home` is read from `#rh-home`, put the placeholder in
     a hidden anchor or a constant the assembler fills.

3. **The open selection is invisible on the first screen.**
   - Problem: at 1280 x 900 the item panel starts just below the fold. The only sign of it is an underline
     on "Context is the new code".
   - Fix: add one computed line under the toolbar or beside the chance line, for example "Listed below:
     Context is the new code, 13 + 68 talks", as a button that scrolls to `#rh-sel`.

4. **The 2025 column of the talks chart turns into a solid blue bar.**
   - Problem: the intervals of the 8 movers all sit on x0, at 0.6 opacity with caps, so they merge into
     one bar from about 1% to 14.5% (see the screenshot).
   - Fix: offset each mover's interval by a few px, ordered by its 2025 value (±2 to 6 px). Or draw movers'
     intervals at the faint flat style, and only the hovered or selected line's interval at full lens
     colour.

5. **The selected line is hard to tell from the other movers.**
   - Problem: it is the same blue, only 1 px thicker.
   - Fix: give the overlay copy a 5 px `var(--surface)` halo under it, and put its values in ink at both
     ends. Colour still follows the lens.

6. **"Venue papers by year" looks like a button.**
   - Problem: `.rh-fixed` has the same border as the segmented control on the left, but nothing happens on
     click.
   - Fix: make it plain muted text without a border, or a one-item `seg` that is visibly not a switch
     ("Venue papers by year, arXiv out").

7. **Disabled dumbbell rows are tab stops.**
   - Problem: the six "not grouped here" rows have `tabindex="0"` and do nothing.
   - Fix: set `tabindex="-1"` when `aria-disabled` is true.

8. **The trap's monthly towers are hover only.**
   - Problem: no keyboard focus, no click.
   - Fix: give the strip one tab stop with Left and Right arrows between months, showing the same
     tooltip. Or say in the strip label that it is a count of items, not a mark to open.

9. **"−0.0 points" in the bar titles of the ranked table.**
   - Problem: it shows for Beyond text and for Vibe coding.
   - Fix: when `|d × 100| < 0.05`, print "0.0 points" with no sign.

10. **Grammar in the ranked column heads.**
    - Problem: "392 in 2025 and 967 in 2026 talks".
    - Fix: "392 talks in 2025, 967 in 2026". `nWords` puts the unit at the end; add a variant.

11. **Phone width leaves little room for names.**
    - Problem: the chart keeps a minimum of 340 px with a 74 px left gutter and a 120 px slope, so names
      get about 120 px and most are cut.
    - Fix: below 480 px, set `x0` to 46 and the slope span to 90.

12. **"Other" is coloured as a mover in the World's Fair view.**
    - Problem: it falls 7.2% to 2.4% (z −3.4) and, coloured blue, reads like a topic.
    - Fix: add to its tooltip and label "the model's leftover group shrank". The notes already decide to
      keep it drawn and tested.

## What is good: keep it

- **First screen:** a lede with computed numbers. Two slope panels on one shared scale, the contrast
  between them is the finding (blue movers left, an all-grey panel right). Colour only on lines that pass
  the test. Direct labels with a dodge that keeps order and never crosses leaders. Values at both ends
  for movers only.
- **The chance line:** "39 tests: by chance about 2 would pass; 8 did." It is the best single honesty
  device in the atlas so far. Keep it in the toolbar and keep it live with the switch.
- **The trap toggle:** never the default, with its reason written inside the plot. The monthly towers
  show why raw counts lie. The banners are computed. It teaches the data's biggest pitfall on the chart
  itself.
- **The World's Fair switch:** the reason sits beside it ("each year has a different set of conferences").
  It re-scores the cards, so the reader sees which verdicts survive.
- **Hover and click:** hover leads with the value ("3.3% → 7.0%"), then the counts with their
  denominators, then the verdict with z. A click opens the full lists of both years, every item linked,
  and the counts are the list lengths. "Back to the charts" returns focus to the line.
- **Keyboard:** one tab stop per chart, Up and Down within a chart, Left and Right across charts, Enter
  opens, with a visible focus ring.
- **Hatched stubs:** "not grouped here" instead of a zero dot, with the tooltip explaining why.
- **Labels and caveats:** "grouped by a model" in every view. The model's reasons are set off as quotes,
  with a note that all 14 quote raw counts.
- **build.py:** it asserts every denominator and every test against `profile.json`, and the page computes
  no new counts.
- **The foot:** all three sections are specific to this page, with numbers. "What this cannot show" names
  the two sets of conferences, the wide intervals of small themes and the missing views. Inspiration links
  come from inspiration.md, each with what was borrowed.
- **Tokens only:** no literal colour anywhere in the page. Phone-sound grids (`auto-fit` with
  `min(100%, …)`), and charts that scroll inside their own box.

## The lead's notes, answered

- Long paper names cut at the 2026 end: must-fix 2 (wrap to two lines with a variable-height dodge).
- The papers chart shows no numbers at rest: must-fix 3 (in-plot caption plus values on the largest-|z|
  line).
- Does the lower half earn its length? The item panel does. The claim cards are the bulk and should become
  aligned rows (should-fix 1), which also fixes how the result reads (must-fix 1). The ranked table can
  close by default.
