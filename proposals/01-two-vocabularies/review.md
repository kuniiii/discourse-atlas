# Review: 01 Two Vocabularies

Critic: did not build the page. Read BRIEF.md, site/BAR.md, site/DESIGN.md, data-profile section 9, the spec
(selection.json entry 01), notes.md, src/page.html, build.py, and the lead's 1280 x 900 screenshot.

## Verdict: fix

The numbers are right. All 9,481 checks in `scripts/verify/verify_01.py` matched, with 0 mismatches. The
script rebuilt the counts from `data/*.jsonl` without using `data/derived` (output in `verify.txt`). All 19
links resolve and match the data or `research/inspiration.md` (`links-checked.tsv`). The page clears most of the
bar. Six things need fixing. Four are text or wording fixes and two are layout fixes. None of them reopens the
approach.

## What was checked

- **Sides and n.** Recomputed from the raw files: talks 1,339 (20 untitled talks left out), papers 2,591
  (venue 1,596, arXiv 995) and news 820 (731 Hacker News, 89 newsletter, 137 Bluesky posts left out). All match.
- **Every row of every pair.** That is 922 + 306 + 888 + 588 words. For each one the script recomputed both title
  counts, the log-odds z (my own implementation of Monroe et al.), the class and the tier. It also rebuilt kept,
  drawn, class counts, the 11 large words, the default word and the band-tooltip numbers per pair. 0 mismatches.
- **Headline on load.** agents: 1 in 3 talk titles, 34.0%, 455 of 1,339. 1 in 8 paper titles, 12.4%, 320 of
  2,591. 2.8 times as common in talk titles. The first four rows are T1, T514, T2 and T729, matching the
  screenshot. As a second opinion, a plain regex finds 463 / 424. The gap comes from tokens like `multi-agent`,
  which the page rightly counts as their own word.
- **Words, items and postings.** All 975 words: label, forms and genre flag. All 4,750 items match
  `data/*.jsonl` on id, url, date, source, side, shown title and signal. All 975 postings match. The four
  list-order claims hold. Keyword in context marks the word in all 20,589 word-title pairs (run in node).
- **Foot facts.** 798 folds, a 366-word stop list, the genre verb pool, medians 8 / 4 / 5, date ranges, 118 arXiv
  days, 38 venue + arXiv duplicates, evals 45/0/1 and evaluation 14/74/0. All match.
- **Numbers typed by hand.** None. The only digits in the page's strings are font specs, an SVG rotate, the
  citation year 2008 and the script path. "up to three" mirrors the code constant `hit.length <= 3`.
- **Em dashes and emojis** in the page's own copy: 0.
- **27 sampled per-mark numbers** across the four pairs are printed in `verify.txt`.

## Must-fix

1. **Small n behind the "N times as common" ratios.** The tooltip verdict (`TV.verdict`), the panel verdict
   (`.tv-verdict`) and the ratio column of the ranked lists (`.tv-x`) print a precise ratio even when one side has
   1 to 4 titles. Examples: "build" is "120 times as common in talk titles" on 62 vs 1 title, "mcp" is 83 times on
   43 vs 1, and "interaction" is 41 times on 2 vs 157. Drawn words like this per pair: 35, 31, 44 and 21
   (`verify.txt`, "Statements"). The same case reads "1 in 2,600 paper titles (1 of 2,591)", where the rounded
   phrase contradicts the count next to it.
   Fix: when the smaller count is under `M.min_titles`, skip the ratio and the "1 in N". Say
   "62 talk titles, only 1 paper title". In the list's ratio column print "few" or "1 title" in place of "120×".
   This is the spec's "shares under 1% rest on a handful of titles: show n".
2. **Foot sentence on duplicates is wrong for the default pair.** "38 papers appear twice, as venue paper and arXiv
   preprint, and count once on each side." In talks vs papers and news vs papers, both copies sit on the papers
   side: 76 rows inside the 2,591. Each copy counts once on its own side only in venue vs arXiv.
   Fix (`renderFoot`, the "A fair length contest" paragraph): "38 papers appear twice, as venue paper and as arXiv
   preprint. On the papers side both copies count (76 of the 2,591 titles); in venue vs arXiv each sits on its own
   side." Or dedupe; see should-fix 1.
3. **The lede goes wrong after a pair swap.** It is static and says "talk titles across, paper titles up". In 3 of
   the 4 pairs that is false: news vs papers puts news across, and venue vs arXiv has no talks at all.
   Fix: write the lede pair-neutral ("Each word sits where its two shares meet: one side's titles across, the
   other's up."). Or give it an id and set it in `renderAll` from `P.sA.name` and `P.sB.name`.
4. **"Show 25 more of 451" under a head that says 455.** This is the lead's note. It reads as a mismatch, and the
   bar asks for state that is visible at once.
   Fix (`Kwic.list`, the `add` function): put the plain state on the button, for example
   "Showing 4 of 455. Show 25 more". Or, at the end, "Show the last 6". Keep the head count as the total.
5. **Labels of floor-band words spill into the data area. The left band is crowded.** This is the lead's note. In
   talks vs papers the left band is 84 px wide. The labels "human-ai" and "analysis" run past its edge, and
   "communication" and "llm-powered" sit on leaders out at about 0.06 to 0.1% on the talk axis, where a position
   means a share. At the bottom, "company" straddles the band edge. Nine band dots also bunch at about 1.5%.
   Fix (in `TV.layout` / `placeLabels`): give words of class `b0` and `a0` a bounds box equal to their own band,
   so their labels stay inside it. Widen the left band to fit the longest label (about 110 px) or allow two
   columns. Label at most 5 to 6 band words, the most used first. The band tooltip already gives "418 qualify,
   14 drawn", so add "hover a dot for its word" there. Run the self-test overlap check again in all four pairs.
6. **Thresholds missing from the foot.** BAR 5 asks for every threshold to be printed.
   Fix (`renderFoot`):
   - Add "and is in at least `M.genre_min_titles` (10) titles" to the frame-verb rule.
   - Add "prior = `M.prior_scale` (0.1) x the pooled counts of the two sides" to the log-odds sentence.
   - Add "and words ending in ss, us, is or ics" to the never-folded list. The code (`fold`) applies this rule,
     but the foot leaves it out.
   - Say that large type leaves out genre words: "the 4 non-genre words that lean hardest each way".

## Should-fix

1. **Dedupe the papers side** (data-profile section 9: "dedupe by title when counting papers; keep the venue
   version"). Only 2 of the 38 pairs contain "agent", so the effect is small, but the profile asks for it. If you
   do it, n becomes 2,553 for papers, the build's assert against `terms.json` n_docs must change, and the
   headline moves from 320 of 2,591 to 318 of 2,553. Otherwise must-fix 2's honest sentence is enough.
2. **The second list is out of sight on load.** The panel shows 4 talk titles and the button. The paper-title list
   starts below the panel's fold, and nothing shows that it exists. Make the two share bars in `.tv-word-head`
   buttons that scroll the list to each side's head. Or open with 3 rows per side so both heads show at 1280 x 900.
3. **Missing view counts.** The talk list note says "most viewed first", but 304 of 1,339 talks have no view
   count (mostly World's Fair 2025) and sort last. Make the order note "most viewed first; talks without a view
   count (World's Fair 2025) last", computed from data.json.
4. **Plainer legend.** "Large: most telling, by code" is jargon. Try "Large: leans hardest, or most shared
   (computed)".
5. **Axis titles should match.** The x title says "Share of the 1,339 talk titles that use the word"; the y title
   drops "that use the word". Use the same phrase on both.
6. **A small-n zone on the chart.** A faint hairline at 5 titles on each axis, labelled "under 5 titles" once,
   would show where a position rests on a handful of titles. This pairs with must-fix 1.
7. **Search message layout.** `.tv-find` is a non-wrapping flex row. A miss message ("No word ... with 5 or more
   titles on either side") widens it, so the row wraps and pushes the chart down. On phones it squeezes the input.
   Add `flex-wrap: wrap` to `.tv-find` and `flex-basis: 100%` to `.tv-find-msg`.
8. **Screen reader noise.** `aria-live="polite"` sits on the whole aside, so every selection reads out the share
   bars and up to 8 titles. Move it to one short status line, for example "agents: 455 talk titles, 320 paper
   titles".
9. **Date style.** The foot prints month and day ranges side by side ("Feb 2025 to Nov 2026", "10 Jan 2025 to 27
   Nov 2026"). Use months throughout, or days throughout.

## Design and interaction against the bar

- **First screen at 1280 x 900.** Complete, and legible in 30 seconds. It holds the name, question, lede, the pair
  switch, search, legend, the chart with corner captions, the band labels and the equal-band caption, the caveat
  sentence under the plot, and the panel filled with "agents" and real linked titles.
- **Overlaps and clipping.** The screenshot and the lead's self-test show 0 overlaps. The one issue is band labels
  leaving their band (must-fix 5).
- **Main interaction.** It earns its place. The pair switch turns one chart into four comparisons, the venue vs
  arXiv one carrying its time caveat on the axis. The click to keyword in context is the evidence behind each
  position.
- **Two clicks from mark to source.** Every word, drawn or found, reaches its titles in one click (word to panel)
  and its source in a second (title link).
- **Keyboard.** The chart is one tab stop, arrows move from word to word, Enter opens, Escape hides the tip, and
  the focus ring uses `--focus`. The pair switch and list words are real buttons with `aria-pressed` and
  `aria-current`.
- **Both themes.** No literal colours in page.html. Every colour is a token or a `color-mix` of tokens, and the
  label halo uses `--surface`.
- **Phone width, by construction.** The stage stacks at 960 px or less. The chart keeps a minimum width of 600 px
  and scrolls inside `.tv-plot`. The lists use `auto-fit` with `min(100%, 280px)`. The only weak spot is
  `.tv-find` (should-fix 7).
- **Foot.** All three sections are specific to this page. They carry real numbers (eval/evaluation, medians, the
  left-out counts), the printed stop list and genre rule, and links to the inspirations.

## Rules

- No counts over time: met.
- Denominators in words: met. The axis titles and every phrase carry n.
- Small n flagged: not met, see must-fix 1.
- "Grouped by a model": not needed, because no themes or currents appear. The large words are marked as chosen
  by code.
- Talks stay titles only: met.
- Abstracts never shown: met.
- No em dashes or emojis in the page's own copy: met. The 54 source titles that contain em dashes are the
  sources' own.

## What is good (keep it)

- **Type as the material.** Words are the marks, with only 11 large words, so it reads at a glance.
- **Plain-word captions inside the plot.** "Researchers' words / more in paper titles", "Words both use / shares
  within 1.5 times of each other" and "not in any talk title". Absence is explained where it is drawn.
- **The panel.** Two share bars in plain words with n, a one-line verdict, and keyword in context with the word
  marked in every title, each linked to its source. All 20,589 word-title pairs get their mark.
- **Data discipline in build.py.** Stop list and token rules come from the shared code. Counts are asserted
  against the lists they open, and every foot number comes from data.json.
- **The caveat beside the chart.** "Paper titles are longer: a median of 8 counted words against 4 ...". The
  venue vs arXiv time warning sits on the axis title.
- **The self-test,** which drives the real controls, and the pure layout block that node can test.
- **Ranked lists as the table view.** Every kept word is reachable, not only the drawn ones.
