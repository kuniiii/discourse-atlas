# Review of 09 News Week by Week

Critic who did not build it, 30 Nov 2026. Sources read: BRIEF.md, site/BAR.md, site/DESIGN.md, data-profile section 9,
the spec (selection.json nn 09), notes.md, src/page.html, build.py, the lead's screenshot at 1280 x 900 and the
lead's browser notes.

## Verdict: fix

The method is sound and the frame is honest. The binomial band, the Bonferroni check, "chance gives 3.4 outside,
not 6.5", the one ring and the sorted-week agreement all recompute exactly. Two kinds of problem are left.

- A rounding bug makes 8 cells show the wrong "expected" value.
- A few first-screen bar breaks: clipped readout titles, a column with no legend, and context bars that lead
  nowhere.

All of them are small and local. Nothing calls for a new approach.

## How it was checked

- `scripts/verify/verify_09.py`, output in `verify.txt`: **10,979 checks, 25 mismatches**. All 25 come from must-fix
  1 and 2 below.
  - Recomputed straight from `data/*.jsonl` and `data/*.json`. It reads nothing in `data/derived/` and imports
    nothing from `scripts/`.
  - The binomial uses its own `math.comb` (build.py uses scipy).
  - It checks all 130 cells (k, n, expected, lo, hi, both tails, two-sided p, flag, survives) and every story id
    and its order in every cell.
  - It checks every one of the 957 news rows in data.json against news.jsonl: family, title, url, article url,
    date, points and theme.
  - It checks the sorted-week matching, all 16 blocks and every chip.
- It then renders `index.html` in jsdom (no layout) and compares the rendered text with sentences built from the
  recomputed numbers:
  - the lede, both caption paragraphs, all of "How this was made" and "What this cannot show";
  - the legend, the chart header and the readout of all 14 weeks, plus the week list of all 14 weeks (every
    group head, id and link);
  - all 140 cell tooltips, 14 week tooltips, 31 hovered dots (points, date, row, radius, column), every row and
    context tooltip, every sorted-week count, chip, block head and note.
  - The page's own self-test passes in jsdom too (7 steps).
- The 14 sorted-week items marked "not in the corpus" were searched again with looser keys: url variants, the
  Hacker News item id, and title similarity. No match came up (best title similarity 0.55), so the claim holds.
- Links (`links-checked.tsv`): 15 item urls spread over Hacker News discussions (5), articles (4), newsletters
  (3), Bluesky (2) and one "not in the corpus" story, plus the 4 inspiration links.
  - Every item url equals its row in news.jsonl. The article urls equal the bare url in `text`.
  - All 19 return HTTP 200. The smol.ai newsletter link redirects to the same issue on latent.space.
  - All 4 inspiration links appear in research/inspiration.md.
- Screenshot crops of the readout column, the top row and the "100x faster" row.

## Must-fix

1. **"Expected" is off by 0.1 in 8 cells (double rounding).**
   - Cause: build.py stores `"e": round(n * p, 2)`, then the page rounds again with `NW.e1` / `toFixed(1)`. So
     4.148 is stored as 4.15 and shows as 4.2.
   - The wrong value shows in three places per cell: the readout, the week list head and the cell tooltip.

   | Row | Week of | Page shows | Should show |
   | --- | --- | --- | --- |
   | Generation is cheap, understanding is expensive | 7 Sep | 4.2 | 4.1 |
   | Generation is cheap, understanding is expensive | 28 Sep | 4.2 | 4.1 |
   | Machines that improve themselves and make discoveries | 5 Oct | 8.9 | 9.0 |
   | 100x faster, but not the company | 5 Oct | 2.6 | 2.7 |
   | Whose voice survives co-creation? | 5 Oct | 2.4 | 2.3 |
   | Machines that improve themselves and make discoveries | 19 Oct | 9.8 | 9.7 |
   | Whose voice survives co-creation? | 19 Oct | 2.5 | 2.6 |
   | Fits no current | 9 Nov | 11.8 | 11.9 |

   - Fix: in build.py store `"e"` at full precision, for example `float(f"{n * p:.6f}")`, and keep `toFixed(1)`
     in the page. Since n x p = n x m / 729, it is never an exact x.x5 tie, so the single rounding is always right.
   - The assert `round(sc["e"], 1) == 3.4` still holds. Rerun verify_09.py: these 24 mismatches go away.
2. **The cell tooltip says "Chance gives lo to hi in 95 of 100 such weeks". That is true for 1 cell of 130.**
   - Where: page.html line 582.
   - With whole counts the band covers 96 to 99 of 100 weeks in the other 129 (mean 97.4). The page's own foot
     explains why: chance puts 3.4 cells outside, not 6.5.
   - Fix: keep the cell's coverage in data.json (build.py already computes `p_out`; store `cover = 1 - p_out`)
     and print `in ${Math.round(100 * c.cover)} of 100 such weeks`. Or at least say "in at least 95 of 100".
   - Make the legend item "chance range, in stories (95%)" read "(at least 95%)".
3. **The row tooltip adds up to a different number than its own headline.**
   - Where: `rowTip`, page.html lines 431 to 437.
   - Example: "145 of 729 stories" for "Machines that improve themselves", then its four themes listed as 58 + 44
     + 27 + 17 = 146. "No rogue agents" says 73, and its themes add to 74.
   - Cause: the headline counts the 13 full weeks. The theme counts (build.py `ROWS[...]["themes"]`) count all
     14 weeks, including the one-day week of 30 Nov. Neither window is named.
   - Fix: count theme stories over the 13 full weeks in build.py (`monday(i["date"]) in full`) so they add up.
     Or name the window in the tooltip.
4. **The caption misstates the event behind "about 1 in 9,700".**
   - Where: page.html line 770.
   - It says "chance gives that many about 1 in 9,700 times". That figure is P(12 or more), not P(exactly 12).
   - Fix: "chance gives that many or more about 1 in 9,700 times". The cell tooltip already says "or more".
5. **Two numbers are typed by hand into the copy.**
   - "Trends. ... counts of **0** to ${maxK}" (line 788). Compute `minK` next to `maxK`.
   - "Bars run to **25%**" (line 448), which must also match the `/ 0.25` in line 443. Use one constant (for
     example `const CTX_MAX = 0.25`) for both the width and the sentence, or put it in `data.json` stats.
   - Both are true today; the rule is that no number is typed by hand.
6. **Readout titles clip at 1280** (BAR 2: nothing clips).
   - In the week of 23 Nov the second line is cut off in three rows:
     - "Dario is hyping the dangers so OSS models are illegal ..." (Stop renting intelligence);
     - "Silently degrading the model's capabilities is sabotage" (No rogue agents);
     - "The New York Times warns photographers not to update Photoshop ..." (Who does the thinking?).
   - Cause: a 46 px row needs 1 (border) + 4 + 13 (meta) + 28 (two title lines) + 2 = 48 px.
   - Fix:
     - Set `.nw-read { padding: 3px 8px 0 }`, `.nw-read-meta { line-height: 12px }` and
       `.nw-read-title { line-height: 13px }`. That needs 42 px and fits.
     - Set the title's line clamp per row from the row height, as the row labels already do.
     - Add a self-test step: every `.nw-read` and `.nw-label` has `scrollHeight <= clientHeight + 1`.
7. **The sorted-week column has no legend on the first screen** (BAR 2: the overview with its legend).
   - The chips encode two things. Shape gives the source: circle Hacker News, square newsletter, diamond Bluesky.
     Fill gives agreement: filled = the rows agree, light = they differ, grey ring = not in the corpus.
   - That key exists only in the sorted section header, about 1,300 px down.
   - Fix: add a compact key to the legend row (`#nw-legend`) with the same `.nw-glyph` spans, for example
     "Sorted week: ● filled the rows agree, light they differ, ring not in the corpus; ● Hacker News ■ newsletter
     ◆ Bluesky".
   - Check the "Fits no current" row still ends above 900 px. If it does not, shorten the "outside band" legend
     item.
8. **The context bars at row end lead to no items** (BAR 3: every mark leads to its items).
   - The talk and paper shares (for example 24.1% of talks for "Generation is cheap") only have a tooltip.
   - Fix: make each `.nw-ctx` cell a link to `{{LINK_04}}#c${r.current}`. Proposal 04 Read This First opens a
     current by `#cN` in currents.json order, which is the same index as `r.current`.
   - Give it an aria-label, and add a tooltip line: "Click to see this conversation's talks and papers in Read
     This First."
   - Leave "Fits no current" unlinked and say why in its tooltip. This also covers the 4 sorted-only current rows.
9. **The week list below has no "grouped by a model" tag.** The section "Week of ..., story by story" groups stories
   by current, but its header has no model tag (the sorted section next to it has one). Add
   `el('span', { class: 'model-tag', text: 'grouped by a model' })` to that header in `renderWeek`.

## Should-fix

1. **The lede lost its instruction and the frame.**
   - `renderText` replaces the static lede and drops "Click a week to read its stories". The first screen never
     says "mostly steady", which is the page's main result.
   - Suggested lede: "Each dot is a Hacker News story, by week and by the conversation a model filed it under. Grey
     is the range chance gives: most weeks stay inside it, and one jump stands out. Click a week to read its
     stories."
2. **Move the caption up.** "Mostly steady, one real jump ..." sits below the 7 sorted-only rows, about 290 px
   after the cells it explains. Put `#nw-caption` right after the 10 dot rows, before "Only in the sorted week".
   For example, split the grid in two, or move the sorted-only rows into the sorted section below.
3. **Cell labels crowd the row above.**
   - The label text starts 1 to 2 px under the row rule, and its surface halo erases the rule.
   - "3 vs 11.3 expected" and "19 vs 11.3 expected" nearly touch the week counts in the header.
   - "0 vs 3.7 expected" sits about 6 px under the dots of "Whose side is the assistant on?".
   - Fix: give a taller strip only to rows that carry a label. In `rowHeight`, use `STRIP + 3` when a cell has a
     flag, and set the baseline at `rr.y + 12.5`. Only 3 rows have labels, so this adds 9 px.
4. **The label anchors read as text underlines.**
   - The 1.5 px bar at `rr.y + 11.5` runs under the text: under "11.3" in "3 vs 11.3" (the label is shifted
     left), and under "0 vs 3." of the low labels. It looks like a link or a typo.
   - Fix: use a short down-tick (2 x 4 px) at the column centre, or a hairline bracket at the top of the cell's
     stack, at least 2 px below the text.
5. **The lower part makes the page 12,114 px long, mostly from the sorted-week list.**
   - That list shows 114 items and 16 notes, does not change with the cursor, and runs about 4,000 px past the
     week list in the left column. That leaves a long empty left side.
   - Fix: collapse each block to its note and first 3 items, with a "Show all N" button. The grid's count button
     should expand the block and scroll to it.
   - Or: lay the sorted week out full width after the week list, two blocks across.
   - The week list itself earns its place: it is the cursor's index.
6. **Phone width.**
   - `touch-action: pan-y` on the 596 px SVG turns any horizontal swipe on the chart into a scrub. On a phone
     most of the visible `.nw-scroll` box is the chart, so the box hardly scrolls sideways.
   - Fix: for `e.pointerType === 'touch'`, move the cursor on tap only, with no drag-scrub. Use
     `touch-action: pan-x pan-y`. Consider `position: sticky; left: 0` on the label column.
7. **An unstated fact in "What this cannot show".** It says the rows are "what reached the Hacker News front page".
   The data only says 150 points or more. Write "what scored 150 points or more on Hacker News".
8. **The foot's file list is incomplete.** build.py also reads `data/currents.json`, `data/news.jsonl` and
   `data/derived/profile.json`. Add them to "Files:".
9. **A wrong stat in data.json.** `stats.sw.fam_as_filed` is computed from the matched item's label, so it equals
   `fam` (42, 32, 40). The sorted file's own labels give 43 Hacker News, 31 newsletter, 40 Bluesky, as notes.md
   says. The page does not show it, but fix it or drop it so data.json and notes.md agree.
10. **The header "Rows" says nothing.** "Conversations" is the plain word for what the rows are; keep the
    model tag.

## What is good (keep it)

- **The truth check is the frame.** These are all exact, with an independent binomial:
  - 6 of 130 cells outside the band (3 high, 3 low), against 3.42 by chance, not 6.5;
  - one cell beyond chance after Bonferroni: 100x faster, week of 2 Nov, 12 vs 3.36, about 1 in 9,700;
  - the Machines low cell (3 vs 11.3, x 130 = 0.47) said plainly not to survive;
  - "Neither is a trend".
  This is the most honest page about time in the set.
- **Slots, not a free stack.** Height means count and size means points (527, 161, 43 stories in three steps). The
  stepped grey wash is exactly the test: a top dot on grey means inside the band.
- **The readout is aligned with the rows.** It opens on the latest full week, so the first screen is filled with
  real stories. Click, drag and arrow keys move the cursor, hover only previews, Escape clears a pin, and
  `#week-YYYY-MM-DD` works. All 14 weeks were checked in jsdom.
- **The sorted week is kept apart and labelled as a second model pass.**
  - 100 of 114 items are matched, and the rows agree on 25 of 77.
  - The 14 "not in the corpus" items really are absent.
  - Blocks are not ranked ("too few to rank").
  - The candidate currents are marked "does not fit yet".
- **"Fits no current" carries the same weight** as the other rows (149 of 729). The one-day week is greyed, and
  the newsletter and Bluesky layer stays out of the bands.
- **The marks and type follow the shared system.**
  - Every colour comes from tokens and works in both themes.
  - Lens colour is used on marks only, and violet only for the model pass.
  - There are no em dashes or emojis in the page's own copy.
  - Every tooltip leads with the value.
  - Every chip, readout title and listed story links its source in a new tab (checked in jsdom against
    news.jsonl).
- **The foot is specific to this page:** method, thresholds, the 3.4 vs 6.5 explanation and the relabelled GLM-5.4
  item. The four inspirations are linked and each names what was borrowed.

## Files

- `/home/pk/Development/ai-canon-atlas/scripts/verify/verify_09.py`: the independent check. Run:
  `.venv/bin/python scripts/verify/verify_09.py > proposals/09-news-weeks/verify.txt`. It needs jsdom; it looks in
  `$JSDOM_PATH`, `/tmp/claude-1000/jsd/node_modules` and `~/.hermes/hermes-agent/node_modules`.
- `/home/pk/Development/ai-canon-atlas/proposals/09-news-weeks/verify.txt`: its output.
- `/home/pk/Development/ai-canon-atlas/proposals/09-news-weeks/links-checked.tsv`: 19 links with status and
  final url.
