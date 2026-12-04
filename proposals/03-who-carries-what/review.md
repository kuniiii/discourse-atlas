# Review: 03 Who Carries What

Critic, 30 Nov 2026. I did not build this page. Evidence: `scripts/verify/verify_03.py` (output in `verify.txt`),
`links-checked.tsv`, the lead's screenshot at 1280 x 900, and my own measurements in Chrome at 1280 x 900 (light and dark).

## Verdict: fix

The counting is right everywhere I looked. 74,661 checks against an independent recount from the raw files found
one wrong sentence and no wrong number. The elastic lists answer the question, and the page works by mouse and keyboard.
Four things must change before it ships:

1. The copy says every venue-year is one proceedings date. That is false.
2. Half-year and Source light each other. For 5 of the 6 venues, the top "Stands out" finding is a proceedings date, not a topic.
3. The first screen clips the names it is about.
4. The legend shows the glow in orange, but rows glow blue for talks and aqua for news.

## Data truth (the most important part)

`verify_03.py` reads `data/*.jsonl`, `data/themes-*.json` and `data/currents.json` only. It does not use `common.py`
or `data/derived`. It rebuilds the source folding, themes, currents, half-years, HN points and mid-ranks itself.

- **data.json against the raw files:** 59,269 checks. That covers meta, all 27 sources, 15 current rows, 60 theme rows,
  19 rank groups and every field of all 4,907 item rows: id, side, url, date, source, half-year, current, theme,
  signal, rank and key items. 0 differences.
- **The page itself:** the script runs `index.html` in jsdom and drives it like a reader, using the preset chips,
  row clicks, the is / is not switch and Clear, across 12 selections. Every row of the five lists matches an
  independent recount: count, flat, lit, glow step, lift, the "x of n" line, tags, the bar split by side, the aria
  label, and the glow colour (= side). The other checks also match: "Stands out", the item list heads and counts, the
  first rows (order, url, date, signal, rank text, key tag) and 187 tooltips line by line. That is 15,371 checks,
  0 mismatches, and 928 per-mark numbers.
- **Headline numbers:** 72 of 4,907 at rest, "48 of 72 papers 5.4×" (5.449, so 5.4 is correct; the spec's 5.5 was
  rounded), the theme at 7.5×, NYC 2026 30 of 161 talks 4.4×, UIST 46 of 196 3.2×. All match.
- **Foot and notes:** 4,907 / 1,359 / 2,591 / 957, 7 events with folded streams (NYC 2026 1, World's Fair 2025 2,
  World's Fair 2026 7), 7 research and 13 news sources, 59 themes and 14 currents, 74 / 131 / 313 in no current,
  118 days of arXiv, "2026-H2 papers are 80% arXiv", news 31 Aug to 30 Nov 2026, all 137 Bluesky posts in Other.
  All match.
- **Numbers typed by hand:** none in reader-facing text. The only typed numbers are in the self test.
- **Self test:** ok, 8 steps, in jsdom and in Chrome.
- **Links:** 15 item urls (5 talks over 5 events, 4 DOIs over 4 venues, 2 arXiv, 2 HN, 1 newsletter, 1 Bluesky) equal
  their ids' urls in the jsonl files and resolve. The 4 ACM DOIs redirect to the same DOI on dl.acm.org and get ACM's
  bot-wall 403, so they count as resolving. All 4 inspiration links are in `research/inspiration.md` and return 200.

## Must-fix

1. **False claim: "A venue-year is one proceedings date".** It appears in three places in `src/page.html`:
   - the note under Half-year (`renderNotes`, line 744);
   - the foot "What this cannot show" (line 765, "Each is one proceedings date");
   - the "all of them" tooltip (line 569, "a venue-year one date").

   The data says otherwise: PACM HCI has 7 dates in 2025 and 9 in 2026, and they cross both halves of each year.
   DIS 2025 and UIST 2026 have 2 dates each. 4 of the 12 venue-years have more than one date, and PACM HCI is one
   of the six presets.

   Fix: in `build.py`, count the distinct dates per venue-year into `meta`. Write the sentence from those counts, for
   example "Most venue-years fall on one or two proceedings dates; PACM HCI, a journal, has 16 issue dates, so a
   source also picks its half-years." Change the tooltip to "an event is one month, a venue-year one or a few dates".

2. **Half-year and Source light each other, and that leads "Stands out".** A venue's papers sit on its proceedings
   dates. Paper denominators per half-year are 421 / 173 / 754 / 1,243, and 995 of the 1,243 are arXiv. So any venue
   pick makes some half-year look over-represented. Pick any single venue and a half-year lights:

   | Pick | Half-year that lights | Rank in "Stands out" |
   | --- | --- | --- |
   | PACM HCI | 2025-H2 at 5.4× | #1 |
   | DIS | 2025-H2 at 4.8× | #1 |
   | UIST | 2025-H2 at 3.6× | #1 |
   | CHI | 2025-H1 at 2.3× | #1 |
   | IUI | 2026-H1 at 2.2× | #1 |
   | C&C, the first screen | 2025-H1 at 2.2× | #3 |

   The reverse also happens: picking 2026-H1 lights CHI, DIS and IUI as all three standouts. These say when a venue
   met, not what it carries. That is the sampling trap in `research/data-profile.md` section 9, and it breaks the
   page's own rule that rows the pick implies never glow.

   Fix in `WC.state` / `rowState` (lines 265 to 283, 470 to 477):
   - When the Source list has picks (not inverted), Half-year rows do not glow.
   - When the Half-year list has picks, Source rows do not glow.
   - Tag those rows "set by the dates". The tooltip explains why.
   - Keep them out of `renderReading`.
   - Extend the foot sentence on implied rows to cover this.

   Also flag the thin talk half-years on the Half-year row itself, as the sparkline already does. The current "Generation
   is cheap" lights talks 2026-H2 at 2.0× on 26 of 327 talks. That is CODE 2026 alone (53 talks). Show it as "thin"
   like "few", not as a glow.

   Add to the self test: the PACM HCI preset lights no Half-year row, and the C&C start shows 2 standouts.

3. **The first screen clips the names it is about.** The bar says nothing clips at 1280. Measured in Chrome at
   1280 x 900:
   - "Stands out" clips 2 of 3 chips at rest ("Authorship, ownership and homogenization…", "Whose voice survives
     co-creat…") and 2 of 3 at NYC 2026.
   - The lit theme row "Authorship, ownership and homogenization in creative co-…" is clamped.
   - 7 of 12 non-empty Theme rows are clamped at rest, and 8 of 19 at UIST.

   Fix:
   - (a) Remove `max-width: 24ch` from `.wc-stand-v` (line 40). Let the chips wrap; the reading line already has
     `flex-wrap`.
   - (b) In `build.py`, make a real short name of about 34 characters at most. Cut at the first colon, else at the
     first comma or " in ". For example: "Authorship, ownership and homogenization", "Situated, embodied and proactive
     assistants". Keep the full name in the tooltip and the aria label.
   - (c) Lit rows always get 3 lines. Unlit Current and Theme rows get up to 2 (`linesFor`, line 299).
   - (d) Print the lift once per lit row. It shows today in the top line (`.wc-lift`) and again in the "x of n" line.
     Dropping the top-line copy frees about 40 px of label width.

   Then check in the self test that no `.wc-stand-v` overflows at rest.

4. **The legend shows the glow in the wrong colour for talks and news.** `.lg-glow i` (line 50) always uses
   `--research`. Rows glow in the colour of their side: blue at NYC 2026 and aqua at Import AI (measured, and seen in
   dark mode). At those presets the legend contradicts the chart. This is also why the glow can read as "research"
   (the lead's note).

   Fix: call `renderLegend` from `render` and colour the swatches with the `--lc` of the strongest lit row. Fall back
   to ink when nothing is lit. Change the text to "glows in the colour of the side it is over-represented in: 1.5×,
   2×, 3×+".

## Should-fix

1. **Plain words.** "against its whole side" (lede) and "its share in the whole side" (legend) make readers decode
   "side". Write "compared with all papers (or all talks, all news)". The foot's "One list per facet" can become "One
   list for each way to slice the items".
2. **The lists slide below the first screen after a preset.** The panel bottom is at 895 px at rest, 967 at NYC 2026
   and 973 at Beyond the prompt box. `render()` measures `bodyHeight()` before `renderStatus` and `renderReading`
   change the height of the lines above. "and 2 more lit rows" wraps to its own line. Render status and reading
   first, then measure, then the lists. Shorten the overflow note to "+2 more".
3. **`revealPicked` scrolls to the first lit row, not the strongest.** At NYC 2026 the Theme list shows "The lethal
   trifecta 1.7×", and "Trust but verify 4.4×" (named in Stands out) is cut off at the bottom. Reveal the lit row with
   the highest lift.
4. **19 flat lines under "Talk themes (19)" read as a hatch texture** and take about 76 px at the top of the Theme
   list at rest (the lead's note). When every value in a group is empty, collapse the group to one line: "19 talk
   themes, none in this selection". Keep them reachable by arrow key or a click that expands the group.
5. **The Kind list holds one non-empty row for any single source pick** but takes about 140 px with its header. A
   single line with the three counts and their bars (Talks 0, Papers 72, News 0) gives that height back to Half-year.
6. **The lede says "C&C papers are picked to start"** even when the page opens at `#nyc-2026` and the other preset
   hashes. Write that sentence from the start preset.
7. **Phone width.** Below 560 px every list keeps `max-height` (minimum 360 px) and `overscroll-behavior: contain`.
   That stacks five full-width scroll traps. At that width, give every list `is-short` (no inner scroll) or drop
   `contain`.
8. **Small picks.** Import AI gives "12 of 12 news items 20×". The n is printed, which is right, but 20× from a
   12-item pick reads as strong. Mark picks under about 30 items of a side with "small pick" beside the count.
9. **The items start at 927 px**, just under the first screen. "See them below" works. A one-line peek of the top item
   under "Stands out" would make the "two clicks to a source" path visible without scrolling.

## What is good (keep it)

- **Data:** counting, lift and ranks are exactly right across 12 selections and every item row. The checks live in
  `build.py`, and the page's JS computes only from `data.json`.
- **Lift:** it is within one side, never against the whole corpus. The n is printed beside every lit value, and there
  is a 10-item threshold with a visible "few" tag. Rows the pick implies ("in the picked current", "all of them") do
  not glow. That principle is right: extend it (must-fix 2), do not replace it.
- **Interaction that earns its place:** disjunctive counting, so a second value can be added. Undo, Clear, invert
  (is / is not), a flat row that starts a new selection instead of landing on zero, and presets with hash links.
- **Items:** ranks within their own group, with the group named ("top 3% of C&C 2026 by cites"). Key items carry
  "key item, picked by a model". With one current picked, the list splits into builders and researchers.
- **Tooltips:** the value comes first, denominators are in words, and thin half-years are marked "(thin)" and "(mostly
  arXiv)".
- **Keyboard:** one tab stop per list, arrows, Home and End, Enter or Space. Focus opens the tooltip. Even a 2 px flat
  row shows a visible blue focus line.
- **Visual system:** both themes come from tokens, with no literal colours, and dark mode renders cleanly. The page
  has 0 label overlaps (measured across six presets), no sideways scroll, and no em dashes in its own copy.
- **Foot:** specific to this page, with files, script, thresholds and folded streams. The limits are concrete, and
  four inspirations say what was borrowed. All of them are in `inspiration.md` and open.
