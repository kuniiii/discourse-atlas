# Review: 08 Every Event in Words

Critic: did not build the page. Read BRIEF.md, site/BAR.md, site/DESIGN.md, data-profile section 9, the spec
(selection.json entry 08), notes.md, src/page.html, build.py, and the lead's 1280 x 900 screenshot.

## Verdict: fix

The method is sound and the numbers hold. `scripts/verify/verify_08.py` rebuilt the page from `data/*.jsonl`
without `data/derived` or the 08 build. It made 26,193 comparisons. Every count, share, standing-out list, large
word, name, byline organisation, item and posting matches. The shuffle test came out the same twice: once with the
same seed and once with 400 new shuffles, which agree on all 23 "could be chance" flags. All 18 links resolve
(`links-checked.tsv`).

What needs fixing is small and local. A z rounded twice prints one tenth off on 8 spine words. Six numbers are
typed into the copy by hand. The November news words follow a change in the source mix that the page does not
show. The block counts say "talks" and "preprints" where they mean titles counted. None of this reopens the
approach.

## What was checked

- **Which titles count.** Counted: talks 1,319, papers 2,553 and news 820 (731 Hacker News, 89 newsletters). Left
  out: 137 Bluesky posts, 20 untitled talks, 20 recordings and 38 arXiv copies of venue papers. Titled counts are
  1,339 / 2,591 / 820 and the stop list has 366 words. All match the column heads, the foot and the panel
  denominators.
- **Events.** 7 conferences, 13 venue-years with arXiv, and 3 news months. For each one I checked size, first and
  last date, the date text, median month and half-year band, and n in the source. All 23 match.
- **Every block.** For all 23 events I recomputed the full standing-out list in order. That covers: z >= 1.96 and
  at least 3 titles, the two-thirds longer-term rule, genre words last, names moved out, and the large count. All
  match. That is 446 per-word counts and z values.
- **Every shown term (227).** I checked counts per event (the panel bars), z per event, the genre and name flags,
  and the postings. All 5,750 term-title pairs equal the recomputed sets.
- **Every item a list can show (3,082).** Checked id, lens, url, date, shown title, source, signal (views, cites
  or HN points) and event, against the raw files. 0 mismatches.
- **"Most on stage"** for all 7 conferences (for example World's Fair 2025: Microsoft 10, AWS 6, OpenAI 6,
  Braintrust 5). All match.
- **Shuffle test.** Same seed: all 23 means and 95th percentiles match. 400 new shuffles (seed 20261130): every
  "could be chance" flag is the same. The rule is computed as described.
- **First screen.** The default is mcp at World's Fair 2025. The rule "large at the most conferences" picks mcp,
  which is large at World's Fair 2025 and Europe 2026. The panel reads "20 of 296 (6.8%)", "22 of 1,023 (2.2%)"
  and "z 3.1", and all 7 bars match.
- **24 sampled per-mark numbers** across the three columns, plus all 13 bars of "agentic". The judges' check words
  are there: evaluation, mcp, rag and graphrag at World's Fair 2025; harness at World's Fair 2026; privacy and
  blind at CHI 2026. The near miss "skill" (15 titles, z 1.90) holds.
- **Foot.** Checked the small events, the events with no word, the 8 "could be chance" events, CHI 2026 (33
  terms, about 17 by chance), the PACM HCI and arXiv date ranges, and "31 Aug 2026 to 30 Nov 2026". All match.
- **Rules.** No themes, currents or model grouping are used. The legend says "not grouped by a model", which is
  right. No raw counts per period are drawn as a trend: the bars are shares within each event, with n. No
  abstracts are shown. Talks are described as titles only. No em dashes or emojis in the page's own copy.
  Colours all come from tokens, and every token used is defined in atlas.css.

## Must-fix

1. **z is rounded twice and prints one tenth off on 150 of 2,424 bar values. 8 of those are on spine words.**
   - Where: `build.py` writes `z` with 2 decimals, and `EW.zText` prints `Math.abs(z).toFixed(1)` of that value.
   - Spine examples: CODE 2026 "merge" prints z 3.0 where the true value is 2.9457 (2.9). PACM HCI 2025 "large
     language models" prints 2.8 for 2.7492. NYC 2026 "models" prints 2.1 for 2.1533. The others are CHI 2025
     "reading" and "educational", arXiv "preferences", and UIST 2026 "demonstration" and "vision". In the panel
     bars: "agentic" at CHI 2026 prints -1.9 for -1.8496.
   - Fix: round once.
     - In `build.py`, also write a one-decimal `z1` (Python `round(z, 1)`) for every z the page prints: in the
       event word triples and in `terms[].z`.
     - Print `z1` in `zText`. Keep the 2-decimal z only for `passes()` and sorting.
     - Better still, write a per-event pass flag from build.py so the page never re-derives the bar.
     - Add an assert in build.py that the printed text equals `f"{z:.1f}"` of the unrounded z.
   - Full list: `verify.txt` section 12.

2. **Six numbers are typed into `src/page.html` by hand.** Their values are right today, but none of them comes
   from data.json. Make the build produce each one:
   - `renderFoot`, Chance paragraph: "“About 3 by chance” is the average." Use the default event:
     `EW.chanceText(EVENTS[DEF.e].chance)`, which gives "about 3 by chance".
   - "95 of 100 shuffles" (`renderFoot`) and "in 95 of 100 tries" (the `ew-tag` title in `block()`). In build.py,
     add `meta.chance_pct = 95` and use it in `np.percentile`. The page prints `M.chance_pct`.
   - "(September starts on 31 Aug)" (`renderFoot`, Events paragraph). Print `EW.day(BY.n[0].d0)`, as `emptyNote`
     already does.
   - "“Most on stage” counts byline organisations with at least 2 talks". The `c >= 2` lives only in build.py. Add
     `meta.org_min` and use it both in the build filter and on the page.
   - "covers two thirds of its titles". `meta.cover` is in data.json and unused. Print it from meta, for example
     `Math.round(M.cover * 100)` percent, or a fraction word picked from meta.
   - "in at least half of its titles" (Names paragraph). Print it from `M.name_tail_share`.

3. **The November news words follow a change in the source mix, and the page does not show it.**
   - The numbers: newsletters are 17 of 283 September titles (6%), 13 of 244 in October (5%) and 59 of 293 in
     November (20%).
   - "datasette-charts", set large in November, comes from 6 titles, and all 6 are Simon Willison posts. It stands
     out because the source mix changed, not because the topic did.
   - Data-profile section 9 names this trap ("News source mix changes week by week ... show the mix").
   - `ev.hn` is already in data.json but never printed.
   - Fix:
     - Add a sub-line to each news block: "266 Hacker News, 17 newsletters". Use `ev.hn` and `ev.n - ev.hn`.
     - Add one plain sentence in the news column (next to the empty-band note) and in "What this cannot show":
       "Newsletters are 1 in 5 November titles against about 1 in 18 before, so November's words partly follow that
       mix: datasette-charts is 6 Simon Willison posts." Compute the numbers.
     - Optionally, offer the news column on Hacker News titles alone.

4. **The block counts call titles "talks" and "preprints".**
   - `unit()` in `block()` prints "296 talks" for World's Fair 2025, but the data holds 306 there. It prints "957
     preprints" for arXiv, but the data holds 995 arXiv preprints, and data/README.md says 995. Other
     examples: Summit NY 2025 67 of 69, Europe 2026 190 of 202, World's Fair 2026 539 of 551.
   - The column heads and the panel already say "titles". BAR 1 asks for denominators in words.
   - Fix: print "296 titles" (or "296 talk titles"). Where `ev.n_source` differs, add it to the block aria-label
     and to a hover title, for example "296 of 306 talks counted: untitled talks and multi-talk recordings left
     out". Do the same in the "Which titles count" note for arXiv (38 copies of venue papers).

## Should-fix

1. **"1 stand out" and the chance line that reads as a contradiction.** C&C 2025 and UIST 2025 show "1 stand out,
   fewer than 1 by chance" next to a "could be chance" tag. This is on the first screen. Fix the agreement: "1
   stands out". Then make the tag explain itself. The rule uses the 95th percentile, not the mean, so print it for
   at-chance events: "1 stands out; shuffled titles give up to 1". Do not leave that only in a `title` attribute,
   which keyboard and touch users never see.
2. **Show some titles in the panel on the first screen.** At 1280 x 900, the panel ends with the heading "World's
   Fair 2025 talk titles with “mcp” 20" at the fold, with no title visible. BAR 2 wants the detail view filled
   with real items. Two ways to win back about 90 px:
   - Make the bars key one line: put each swatch and its label in a `white-space: nowrap` span. At present the
     second swatch is orphaned at the end of a line and "does not" wraps below it (see the screenshot).
   - Tighten `.ew-ph` and `.ew-bars` padding.
   The legend's second line ("Words found by code ...") could also join the first line.
3. **Thin blocks still use the top type size.** At-chance blocks set their first word at the r1 size (26px),
   only greyed. "creative" at C&C 2025 (26 titles, 1 term) and "genai" at Summit NY 2025 compete with real
   findings. Set at-chance words at the r2 size with no r1. Add a small "26 titles" tag on blocks under
   `M.small_event`: the spine is the chart, and BAR 1 wants small n flagged on it, not only in the panel bars.
4. **The foot calls C&C 2025 "too small to have its own words", but its block shows one.** Say instead "Events
   under 30 titles, where one title moves a share by more than 3 points: CODE 2025 (17), C&C 2025 (26)."
5. **Blocks with no words lead nowhere.** CODE 2025 (17 talks) and October 2026 news (244 titles) have no
   clickable mark, so their titles cannot be reached. Make the event name (`h3.ew-bname`) a button that opens
   the event's titles in the panel, with no word marked. Add those items to data.json (about 260 rows).
6. **Wording of the chance rule.** The foot says "marked “could be chance” when no more terms stand out than in
   95 of 100 shuffles". That reads backwards. Say instead "when at least 5 in 100 shuffles give as many terms or
   more".
7. **Put the main caveat next to the chart, not only in the foot.** Add one sentence under the legend: "Rows are
   half-years, not dates: a venue-year is one proceedings date and arXiv covers only the last 120 days." Compute
   the day count from the arXiv range.
8. **"venue-years" on the research column head counts arXiv too.** "13 venue-years" is really 12 venue-years plus
   arXiv. Print "12 venue-years and arXiv, 2,553 titles".
9. **Plain words in the tooltips.** Change "Byline parse: 211 of 296 talks name an organisation" (`tipFor`,
   `renderPanel`) to "The speaker line of 211 of 296 titles names a company". The eyebrow "TALK TITLES, A WORD"
   reads better as "A word in talk titles".
10. **Screen reader noise.** `aria-live="polite"` sits on the whole `aside#ew-panel`. Every click re-reads the
    heading, the sentence, 7 to 13 bars and the list. Move `aria-live` to a small status node that holds only the
    panel sentence ("20 of 296 World's Fair 2025 talk titles use it").
11. **Phone width.** The bar grid is about 290 px wide (`9.8em` name column plus fixed number columns) inside
    `.ew-panel { overflow: hidden }`, so a 320 px screen clips the z column. Use `minmax(6em, 9.8em)` for the name
    column. On narrow screens the panel also sits below a 3,800 px spine. Consider opening it under the clicked
    block there.

## What is good (keep it)

- **The honesty layer.** The shuffle test is real, replicates exactly, and is stable under a new seed. Each block
  prints "N stand out, about M by chance", and 8 events wear "could be chance". This is the most honest treatment
  of "distinctive words" in the atlas so far. Keep it as a first-class number.
- **The data path.** Every count equals the list it opens. The build asserts this, and the critic recomputed
  5,750 term-title pairs and 3,082 items with 0 mismatches. The recordings and arXiv duplicates are left out by
  rule, and the foot prints the counts.
- **The first screen.** It reads in 30 seconds: name, question, a plain lede, a worked legend sample (mcp 20, z
  3.1), and the first half-year band. That band shows Summit NY, World's Fair 2025 (evaluation, mcp, rag,
  graphrag, reasoning), IUI, CHI and C&C 2025. The panel is already open on mcp, with 7 bars carrying share, n and
  z. Type is the material, as the bar asks.
- **The panel bars.** Each bar shows share, n and z, small events are grey italic, and each bar is clickable to
  that event's titles. They answer "is this word specific to this event?" better than any static picture would.
  The interaction earns its place.
- **Keyboard.** The spine is one tab stop with a roving focus. Arrows move between words and between events in a
  column, Enter opens, Home and End work, and the tooltip shows on focus. The global focus ring applies.
- **Phrases and names.** "forward deployed engineering" and "large language models" read as one term. deepmind
  and swyx move to a names line by a computed rule.
- **The foot** is specific to this page: files, method, thresholds printed from meta, the genre list, and real
  limits with numbers.
- **Theming.** All colours come from tokens, there is no canvas, and the theme changes with no redraw.
