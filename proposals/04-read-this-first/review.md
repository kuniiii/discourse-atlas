# Review: 04 Read This First

Critic who did not build the page. 30 Nov 2026. Read with BRIEF.md, site/BAR.md, site/DESIGN.md, data-profile
section 9, the spec (selection.json, nn 04), notes.md, src/page.html, build.py and screenshot.png (1280 x 900,
rendered by the lead).

## Verdict: fix

The data is right. `scripts/verify/verify_04.py` recomputes the page from `data/*.jsonl` and `data/*.json`
without build.py or `data/derived`: 75,764 values checked, 0 mismatches (output in `verify.txt`). All 19 links
checked resolve to the right item (`links-checked.tsv`). The page answers its question well: four role picks
that say why in words, then a ranked list whose bars and sum table show why each item sits where it does.

Three things need a fix before it passes:
- the list's column head says "Picked" without saying it is the model's pick;
- the signal strip overflows the screen below about 368 px;
- the foot describes the Central signal's text wrongly for news.

None of the fixes changes a number.

## What was checked, and what came out

Data (verify.txt, parts 1 to 8):
- **Sizes, kinds, groups.** 1,359 / 2,591 / 957 items. 995 preprints, 1,596 venue papers, 731 HN stories,
  89 newsletter posts, 137 Bluesky posts. All 20 rank groups match on items and items with a count (for example
  Europe 2026 195 of 202, World's Fair 2025 0 of 306, CODE 2025 17 of 17).
- **Every one of the 4,389 items in data.json.** Field by field against the raw files: lens, kind, date, url,
  source label, theme, conversation, views, cites, HN points (parsed from the raw title), attention percentile,
  rank and tie count, Recent percentile, model pick code, venue/arXiv twin. No mismatch. Titles are the sources'
  own text. Every speaker and org name appears in the raw talk title.
- **A sample of 24 marks**, spread over talks, papers, preprints, HN and newsletters in 11 conversations, is
  printed with page value next to the recomputed one.
- **The 14 conversations.** Counts per lens and per kind match. All match `currents.json` counts. The 56 theme
  option sizes match. Picks inside a conversation and picks grouped elsewhere match: 10 cases in 6 conversations.
- **Foot facts.** All match: 4,389 of 4,907 items in a conversation, 518 outside, 137 Bluesky (none in a
  conversation), 1,035 of 1,359 talks with views, 324 without (306 of them World's Fair 2025: 304 in person plus
  2 online), cite medians 18 (594 papers from 2025) and 2 (1,002 from 2026), 330 of the 2026 papers with none,
  134 model picks, 126 in their own conversation, 38 twins, 100 dimensions.
- **The page's own JS.** The PURE block, run in node on data.json, gives the same order as an independent Python
  ranking in all 14 conversations, under even weights and under the Attention stance, and the same four role picks.
- **The first screen, read off the screenshot**, recomputed exactly:
  - "586 items: 327 talks, 202 papers (79 venue, 123 arXiv), 57 news items (56 Hacker News, 1 newsletter post)",
    "All 7 themes", "1 of 14".
  - T710 "1st of 195 Europe 2026 talks by views (2.2M)", now 49th.
  - R26 "2nd of 499 CHI 2026 papers by cites (86), top 1%", now 5th.
  - N515 "20th of 731 Hacker News stories by points (1,310), 4 Nov 2026", now 187th.
  - R1597 "Posted 27 Nov 2026, the newest of 123 preprints", now 225th.
  - Lens buttons 586 / 327 / 202 / 57.
  - Row 1 R54 (CHI, 13 Apr 2026, 60 citations, score 56) and row 2 T1319 (CODE 2026, Nov 2026, 309k views, Dex
    Horthy, Factory, score 56).
  - The readout "R54, score 56, also 1st with even weights".
- **Central** (derived, so checked as far as it can be).
  - Each percentile follows its rank inside its conversation and lens. 18 items have no value.
  - Re-running the documented method (`scripts/space.py`, 100 dimensions, stop level 2) gives the same values to
    4 decimals for 4,369 of 4,371 items. In the other 2, neighbours swap by half a rank step, because randomized
    SVD in float32 is not bit-stable.
  - An independent plain TF-IDF space orders the items similarly but not the same: Spearman median 0.73 over 31
    pools, lowest 0.40.
- **Numbers typed by hand.** None. The page's digits are UI constants: "Proposal 04 of 9", "0 to 100",
  "counts 0", page size 25, and the archive date in the Arena credit.
- **Em dashes and emojis.** None in the page's own copy. 49 item titles carry the sources' own em dashes, which
  is allowed. The ▲ and ▼ move marks are geometric shapes, not emojis.

Links (links-checked.tsv):
- **Items.** 15 item urls from data.json across lenses and 6 conversations: 4 talks, 4 venue papers, 2 preprints,
  3 HN, 2 newsletters. They include the four role picks and the first two rows.
  - Every url equals the url of that id in `data/*.jsonl`.
  - 11 return 200, and the content matches: YouTube oEmbed titles, HN item titles and arXiv page titles.
  - The 4 doi.org links redirect to dl.acm.org with the same DOI and get 403 from ACM's bot wall. They count as
    resolving.
- **Inspiration.** All 4 links (OECD Better Life Index, Arena archive copy, PaperQuest, CiteSee) are in
  research/inspiration.md and return 200.

## Must fix

1. **The model pick column does not say whose pick it is.**
   - Where: `renderColHead()` in src/page.html (about line 681), `s.key === 'pick' ? 'Picked' : s.label`. In the
     screenshot the column reads "Picked ×2".
   - Why it breaks the rule: the spec says to label the 134 picks as the model's, not neutral, and the brief says
     key items carry "by a model". The slider and the tooltip say it ("Model pick", "Picked by a model"). The
     list, which a reader scans most, does not.
   - Fix: change the label to "Model". Draw its tick as the violet diamond the `model-tag` uses
     (`.rt-ch-sig[data-k=pick] .tick` as a 6 px rotated square in `--model`), so it echoes the "grouped by a
     model" tag above. Add one item to the key in `renderKey()`: a violet swatch with "Violet: picked by a model
     for this conversation". "Model" fits the 44 px cell at 10.5 px.

2. **The signal strip overflows the screen at phone width.**
   - Where: the `@media (max-width: 760px)` block. `.rt-colhead { grid-template-columns: 40px var(--rt-strip) }`
     needs 40 + 12 + 284 = 336 px. The row strip (`.rt-strip`, fixed `width: var(--rt-strip)` = 284 px, spanning
     columns 2 to -1) gets only 276 px when the viewport is 360 px wide (328 px after the 16 px gutters).
   - Effect: the page body scrolls sideways by 8 px at 360 px and by 48 px at 320 px. DESIGN.md: "The page body
     never scrolls sideways". BAR 4: charts scale or scroll inside their own box.
   - Fix: at 760 px and below, place the strip on its own row across the full width (`grid-column: 1 / -1`).
     Make it scale: `.rt-strip { width: 100%; max-width: var(--rt-strip) }` and `.rt-strip svg { width: 100%;
     height: auto }` (the viewBox is already set). Do the same for `.rt-ch-sigs` (cells `flex: 1 1 0;
     min-width: 0`). In the pointermove handler, compute the cell from the drawn width, not the fixed 48 px pitch:
     `i = Math.floor((e.clientX - r.left) / r.width * 6)`, and draw the hot rect in viewBox units as now.
   - While there: the same media query hides `.rt-ch-item`, which is the only key for bar, dotted and hairline.
     Keep the key on phones by moving it above the list (for example `display: flex` in its own row, under the
     list head).

3. **The foot describes the Central text wrongly for news.**
   - Where: `renderFoot()`, the Central `dd`: "a TF-IDF and 100-dimension SVD space of titles and abstracts".
   - What the method really reads (`texts_for(..., "full")` in scripts/space.py):
     - talk titles, with speaker and event names removed;
     - paper titles plus abstracts;
     - news titles plus post text, for the 226 news items that have text.
   - The "Files" line also leaves out `data/derived/abstracts.json` and `data/derived/news_text.json`, which that
     space reads.
   - Fix: "... a TF-IDF and 100-dimension SVD space of talk titles (speaker and event names removed), paper
     titles with abstracts, and news titles with their post text ..." Add the two files to the Files line.

## Should fix

1. **Say how much the model's picks drive the default order.**
   - With even weights, the binary pick is worth a sixth of every score. Model picks fill 8 of the top 10 in the
     opening conversation, and 4 to 8 of the top 10 in every conversation (verify.txt part 6; in "Care without a
     clinic" all 4 of its picks are in the top 10). A reader can take "Read This First" as a neutral list.
   - Fix: add a live line to the readout, computed from `st.R`: "8 of the top 10 are the model's picks (11 in
     this conversation)."
   - Also consider a default pick weight of 1. That is a stance call, so say it in notes either way.
2. **More of the ranked list on the first screen.**
   - At 1280 x 900 only two ranked rows show under the head, the conversation block and the four picks. The lead
     calls the screen dense. The list with its bars is the page's one loud thing.
   - Fix, aiming for 5 or 6 rows:
     - move "now 49th below" into the reason line, so the picks lose a line;
     - cut the roles panel padding to `var(--gap-3)`;
     - set the conversation select to `--t-lg`;
     - put the question line and the counts on one wrapping line;
     - clamp role titles to 2 lines.
3. **Flag small rank groups.**
   - CODE 2025 has 17 talks with views and C&C 2025 has 26 papers. Their percentiles move in steps of 6 and 4
     points, so "1st of 17" fills the bar almost like "1st of 541".
   - The n is given in words in the tooltip and the sum table, but nothing marks it on the bar.
   - Fix: for groups under 30, add "small group" to `whyText` and a faint corner tick on the cell.
4. **Add two limits to "What this cannot show".**
   - (a) Recent favours preprints. All 995 preprints score 54 to 100 on Recent, and only 202 of the 1,596 venue
     papers reach 54. Add these facts in build.py, not as typed numbers.
   - (b) Central depends on the word space chosen: another reasonable TF-IDF space orders items similarly but not
     the same. The notes list (a) as a known weakness; the page does not.
5. **Keyboard path.**
   - The two top-20 strips are 40 separate buttons. They sit in the side column, which comes first in the DOM, so
     a keyboard reader tabs through 6 sliders, 4 stances, Reset and 40 squares before reaching the conversation
     select.
   - Fix: make each strip one tab stop with arrow keys (roving tabindex), as the pilot does for its marks.
   - The list has two stops per row (title link, bars). Up and Down arrows between strips would make it quicker.
6. **Order at phone width.** At 980 px and below the weights column stacks first, so a phone reader scrolls past
   six sliders before seeing the conversation and its picks. Put `.rt-main` first at that width (`.rt-side
   { order: 2 }`), or move the weights between the picks and the list.
7. **Slider tracks.** Chrome's `accent-color` draws the unfilled track dark for Cited and Discussed but light for
   the other four (visible in the screenshot). Style the track and thumb from tokens
   (`::-webkit-slider-runnable-track`, `::-moz-range-track`, thumb in `var(--c)`), so all six match in both themes.
8. **Two greys.** Recent (`--ink-2`) is the darkest, heaviest bar in the row, though it is the plainest signal
   (row 2 in the screenshot). Lighten Recent to `--muted` and give Central a lighter tone or a thin pattern, so
   the lens colours and the violet lead.
9. **Role reasons are uneven.** The watched and cited reasons end with "top N%", but the discussed reason does not
   ("20th of 731 Hacker News stories ..." could say "top 3%"). Use the same `RT.topPct` in `roleReason`.
10. **Foot wording.** "the median 594 venue papers from 2025 have 18 cites, the median 1,002 from 2026 have 2"
    reads as if "median" belongs to 594. Rewrite as "Of 594 venue papers from 2025 the median has 18 cites; of
    1,002 from 2026 the median has 2, and 330 have none."
11. **notes.md is out of date.** It still says "not seen in a real browser".
    - Add the lead's check: 1280, no script errors, no sideways scroll, 3,592 px tall, self-test ok in 11 steps.
    - Close the weakness about column-head label widths: at 1280 the labels fit and do not touch.
    - Correct the twin example: rows show "(UIST)", not "(UIST 2026)".

## What is good: keep it

- **The data discipline.** Every signal is ranked inside its own group, ties are mid-ranks, and the words say so
  ("Tied papers share the middle rank, so this is 38, not 0"). build.py asserts its key counts against the
  sources. The foot's numbers all come from `data.json` facts, and no number is typed by hand. A full independent
  recompute found nothing wrong.
- **The four role picks** are a strong opener. Each one says why in words, with its group and n, and says where it
  sits in the ranked list right now ("now 187th below"). That one phrase shows that the fixed rules and the
  weighted list disagree, which is the page's point.
- **Dotted and hairline marks.** Dotted means "no count, counts 0" and hairline means "does not apply". The key
  sits in the column head. It is honest about World's Fair 2025, arXiv and newsletters without hiding them.
- **The sum table per row:** value, weight, points added and why, in words. It answers "why does each item rank
  where it does" directly, and it works by keyboard (Enter on the bars).
- **The ranking reads as a stance:**
  - the stances, Reset, and "(default 2)" on changed sliders;
  - the move marks against even weights;
  - the readout of the top item's even-weight rank;
  - the two top-20 strips;
  - the header line "One way to rank, not the best".
- **Picks the model grouped elsewhere** are listed under the ranking, not dropped.
- **The craft.**
  - Every colour comes from tokens, with no literal colours, so both themes follow.
  - The FLIP re-sort respects reduced motion. "Opened" marks are wrapped in try and catch.
  - Hash routing goes to each conversation.
  - The self-test drives the real slider, stance, Enter, hover, Reset, lens, more, theme, conversation and open.
- **The foot** is specific to this page: six signals defined with their groups and n, limits with numbers, and four
  inspirations, each with what was borrowed.
