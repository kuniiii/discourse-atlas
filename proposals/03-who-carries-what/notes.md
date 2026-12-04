# 03 Who Carries What

## Question

Which conference, venue or news source carries which conversation, and what does each one over-represent?

## What the page is

Elastic lists. Five facet lists of the same 4,907 items sit side by side in one panel: Kind (talks, papers, news; one
compact line of three counts), Half-year (stacked under Kind), Source (7 AI Engineer events, 6 HCI venues, arXiv, Hacker News, 6 newsletters,
6 Bluesky circles), Current and Theme (both grouped by a model, with the tag). Each value is a row, and the rows are the marks:

- a row grows with its count (elastic height), and a thin bar along its bottom splits that count by side, in lens colours;
- a row glows, in the colour of its side, where the selection over-represents it (lift of 1.5, 2 or 3 and more, with at
  least 10 items of that side); a second line on a lit row prints the lift once, with its n: "48 of 72 papers 5.4×",
  plus "small pick" when the pick has under 30 items of that side;
- a value with no item in the selection stays as a flat line (Stefaner's rule), so empty combinations look empty;
- "few" marks a value that would glow but has under 10 items; "thin" or "mostly arXiv" marks a half-year that would glow
  on a thin side-half; "set by the dates" marks a half-year (or source) that would glow only because a source sits on its
  own dates; current and theme rows carry a 40 x 14 sparkline of their share of the side per half-year;
- a group whose values are all empty folds into one line ("Talk themes (19): none in this selection"); a click opens it.

C&C is picked on load, so the first screen already shows a pattern: "Whose voice survives co-creation?" glows at 5.4×
(48 of 72 papers) and its theme "Authorship, ownership and homogenization in creative co-creation" at 7.5×. A line above
the lists names the strongest lit rows in words ("Stands out"), and each name jumps to its row. Six presets (C&C, NYC 2026,
UIST, PACM HCI, Import AI, Beyond the prompt box) start other readings in one click; `#cc`, `#nyc-2026`, `#uist`,
`#pacm-hci`, `#import-ai` and `#prompt-box` open them.

Clicking any row adds it to the selection (values in one list combine with or, lists with and). The pick shows as a chip
above the lists, where it can be removed or inverted ("is" / "is not", from SurVis); Undo and Clear sit beside it.
Clicking a flat row starts a new selection with that value alone, so the reader never lands on zero items by accident.
Below the lists, the items of the selection, one list per side, each item linked to its source and ranked within its own
group ("top 3% of C&C 2026 by cites"). With one current picked, the lists split as in D02: builders (talks) left,
researchers (papers) right, key items first with the tag "key item, picked by a model", news below.

## Inspired by

- [Elastic Lists, Moritz Stefaner](https://moritz.stefaner.eu/projects/elastic-lists/): row size by share, brightness by
  how characteristic a value is in the filter (lift), empty values as flat lines, sparklines per value.
- [Every Line in Hamilton, Shirley Wu](https://www.datasketch.es/project/an-interactive-visualization-of-every-line-in-hamilton):
  chips with visible states. Here: picked (ink), lit by another filter (glow), available (plain), impossible (flat line).
  The presets stand in for her guided intro.
- [SurVis](https://github.com/fabian-beck/survis): every view re-counts for the selectors, and a selector can be inverted.
- [Simon Willison's tag search](https://simonwillison.net/search/?tag=llms): pick one facet value and every other facet
  re-counts what goes with it.

## What was computed, and how

`build.py` (project venv) reads `data/derived/items.json`, `data/derived/currents_index.json`, `data/currents.json`,
`data/themes-*.json` and the raw `data/*.jsonl`, and writes `data.json` (0.86 MB). It imports `source_info`, `load_themes`,
`load_currents`, `LENSES`, `PERIODS` from `scripts/common.py`.

- Facets per item: lens; source; half-year (`period`); current (`currents[0]`, or "In no current"); theme (or "Not grouped by
  the model" for R1728). Sources: talk events with their online streams folded in (World's Fair 2025 +2, NYC 2026 +1,
  World's Fair 2026 +7; CODE 2025 online is an event of its own, 17 talks); the six venues and arXiv; Hacker News; the six
  newsletters; Bluesky posts grouped by the circle in their source label (`source_group`: What the crowds read 100, Wider
  circle 21, Ink & Switch 11, Observable 3, GitHub Next 1, tldraw 1).
- Asserted in the build: 4,907 items, 1,359 / 2,591 / 957 per lens and the per half-year counts equal
  `currents_index.json` denominators; source labels count the same as the raw jsonl sources; venue counts (CHI 791,
  PACM HCI 199, UIST 196, DIS 169, IUI 169, C&C 72, arXiv 995); 137 Bluesky posts, every one in news Other; 89 newsletter
  and 731 HN items; every theme count equals both the theme file and the index; every current's count and half-year counts
  per lens equal the index; the outside-current counts (74 / 131 / 313); 60 theme rows summing to 4,907; the quick checks
  of the spec (48 of 72 C&C papers in "Whose voice", lift between 5.44 and 5.45; 30 of 161 NYC 2026 talks in "Show your
  work"; 46 of 196 UIST papers in "Beyond the prompt box"); World's Fair 2025 talks have no views, arXiv no cites,
  newsletters and Bluesky no points (the page says so); `data.json` under 2.5 MB.
- Counting happens in the page, from the items (`WC.count`, one pass): an item matches when every list passes (a list
  with picks passes when the item's value is picked, or not picked when the list is inverted). Each list counts its values
  over the items that pass every other list (disjunctive faceting), so a second value from the same list can be added.
- Lift (`WC.state`) = (count of the value among the base's items of side L / base size of side L) / (count of the value in
  all of side L / size of side L). Lit when lift >= 1.5 and count >= 10 for some side; glow step = how many of
  `glow_steps` [1.5, 2, 3] it reaches. Never lit: the Kind list, the Other rows ("In no current", the three Other themes,
  "Not grouped"), rows implied by the pick (a theme inside the picked current, the current holding a picked theme: violet
  stripe and the tag "in the picked current"), a half-year that holds every item of a side in the base when the base is
  smaller than the side (an event is one month: tagged "all of them"), every half-year while a source is picked and every
  source while a half-year is picked (tagged "set by the dates"), and the thin side-halves of the Half-year list (talks in
  2025-H2 and 2026-H2, papers in 2026-H2: pill "thin" or "mostly arXiv").
- Heights (`WC.heights`): base 26 px a row, 60 px a lit row (two label lines plus the "x of n" line), 2 px a flat line, plus
  k x count, with k chosen to fill the list's height but the largest row growing by at least 14 and at most 96 px. The list
  height is fitted to the first screen (window height minus the top of the lists, 360 to 620 px); lists scroll inside.
- Sparklines (`WC.spark`): share of the side per half-year from `byp` counts over `meta.den` (the `currents_index.json`
  denominators). Talks 2025-H2 (17 talks) and 2026-H2 (53) and papers 2026-H2 (80% arXiv) are hollow points, not joined
  into the line. News has one half-year, so news themes get none; the tooltip gives the news share in words.
- Item ranks: groups are talk events (views; World's Fair 2025 has none), venue-years (cites), Hacker News (points). Mid-rank
  for ties: (items above + (ties + 1) / 2) / items in the group. Shown as "top N% of G by unit" up to 0.5, else "lower half
  of G". Items without a count come after, newest first. Lists open 8 items (12 when one side fills the width), then 25 more.

The page's script computes only from `data.json`. Its self test checks that its own corpus counts equal the build's.

## What it cannot show

- Why a venue or event leans one way (a call for papers, a track, a committee, a sponsor).
- Anything inside one venue-year, or time apart from source. 10 of 12 venue-years fall on one or two proceedings dates;
  PACM HCI, a journal, has 7 dates in 2025 and 9 in 2026; each AI Engineer event is one month. So source and half-year are
  tangled, and the page never lets one light the other. The note under Half-year says so (written from `meta.venue_years`).
- Authors, speakers, quality. Talks are titles only.
- The field as a whole: lift compares with this corpus (AI papers at six HCI venues, 118 days of arXiv cs.HC, the AI
  Engineer events, 90 days of news), not with all of HCI or AI.
- The Bluesky circles inside a conversation: all 137 posts sit in news Other. The group header and each circle's row say so.

## Decisions and why

- Kind and Half-year share one column (both short), so the three long lists get the width they need at 1280.
- Disjunctive counting: without it, picking C&C would collapse the Source list to one row, and the reader could not add a
  second venue to compare. With it, the picked list keeps its own shape and the other lists light up.
- Lift is per side, never against the whole corpus, so a talk event is compared with all talks and a venue with all papers.
  Multi-side rows (Half-year, Current) name the side in the lit line, and the glow takes that side's colour.
- Implied rows do not glow. Selecting a current would otherwise light its own themes at 8 to 36 times, which says nothing.
  Same for "In no current" when a Bluesky circle is picked (true, but it is the Other bucket, not a topic).
- The spec's quick check said "C&C 5.5x". The exact lift is 5.449, which one decimal makes 5.4×; the page and the build use
  the exact value. NYC 2026 has 161 talks after its one online talk is folded in (the spec said 160); the lift stays 4.4×.
- The lists keep a fixed order (events by date, venues and themes by size, Other last) so rows do not jump when they re-count.
- Items in the C&C list come ordered by rank within group, so a 2-citation C&C 2026 paper (top 3% of its venue-year, where
  83% have no cites) sits above an 82-citation C&C 2025 paper (top 4%). That is the rule the spec asks for, and the item
  line says which group it was ranked in.
- Presets are source picks with a clear glow, plus one current to show the split item lists. Hacker News and most
  newsletters light nothing (HN is 76% of news), so the one news preset is Import AI (all 12 items in one theme).

## How it was checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

- `build.py` asserts every count named above.
- Node, with the page's pure code (`PURE START` to `PURE END`) and the real `data.json`: 40 random multi-list selections
  (with or-values and inverted lists) against a brute-force filter: 0 mismatches in the matches and in every per-value,
  per-side count. Sparkline points all inside their 40 x 14 box.
- An independent Python recount from `items.json` (its own source folding and lift code) of the lit rows for the 6 presets,
  every single source (27) and every single current (15): 48 selections, the same lit rows, counts, bases and lifts (one
  differs in the fourth decimal of a rounding).
- jsdom (no layout) with the assembled `index.html`: no errors at load; at rest 72 of 4,907 items, C&C picked, three lit rows
  (2025-H1 2.2×, the current 5.4×, the theme 7.5×), 57 flat rows, 12 linked item rows, one tab stop per list. The
  `atlasSelfTest` passes: corpus counts equal the build's, preset NYC 2026 (Show your work 4.4×, 30 of 161 talks), a click on
  that lit row (30 items, list "Builders: talks"), invert (271 = 301 - 30), Undo, ArrowDown and activate in the theme list,
  a flat source row starts over (791 CHI papers), Clear (4,907 items, 0 lit). It restores the C&C start.
- Simulated list heights at the budget a 1280 x 900 screen gives (about 384 px): the picked or lit row of every list is in
  view for C&C, NYC 2026, Beyond the prompt box and Import AI, except the 27-row Source list, which scrolls itself to
  centre its picked row.
- Lint passes. It warns that 55 source titles contain an em dash; those are the sources' own titles.

## Known weaknesses

- Not seen in a real browser. The first-screen budget is computed from CSS, not measured. The question takes three lines at
  1280, so the lists get about 380 px and the Source list (27 rows, about 900 px) scrolls inside. Its news rows sit below
  the fold of the list on load.
- At that height the elastic effect is modest: most rows sit near their 26 px base, and the bottom bars carry the precise
  counts. On a taller screen the lists grow (up to 620 px) and the heights spread more.
- 16 of 60 short theme names stay between 35 and 49 characters (no natural break), so those rows take two lines.
- Paper half-years still mix venues and arXiv: arXiv sits only in 2026-H2, so a topic that is rare on arXiv looks a little
  heavier in the venue half-years. One single topic crosses the line because of it ("Privacy, platform governance" lights
  2026-H1 papers at 1.51×; 1.31× against venue papers only). Left as is; a venue-only denominator would change the concept.
- Sparklines are small. They are a cue, the tooltip has the numbers with their denominators.
- The item list sits below the lists; "See them below" scrolls to it. The count above the lists updates at once.
- Clicking a flat row replaces the whole selection (Undo brings it back). A reader who expected "add" may be surprised;
  the tooltip says what will happen.

## Requests for the shared system

1. Done in the shared system: `Atlas.el` style objects take custom properties. The page now uses it for the "Stands out"
   chips and the legend swatches (its own `withLc` workaround is gone; the verify script checks the colours).
2. Done in the shared system: `Atlas.tip.show` skips null and false.
3. `Atlas.fmt.pct` with adaptive decimals (whole percent at 10% and over, one decimal under) would save each page its own.
4. A shared `lift` and "n beside every lit value" helper (and the 1.5 / 10 thresholds) if other pages light values too.

## Review and fixes

The critic's verdict was "fix": 74,661 checks, no wrong number, one false sentence, four must-fixes and nine should-fixes
(`review.md`). After the fixes, `scripts/verify/verify_03.py` gives 80,344 checks and 0 mismatches over 14 selections
(`verify.txt`), the self test passes 10 steps in jsdom, and lint is ok. Not seen in a real browser by me (the lead runs it).

### Must-fix, all applied

1. **False claim "a venue-year is one proceedings date".** `build.py` now counts distinct dates per venue-year
   (`meta.venue_years`, `sources[].dates_by_year`) and asserts them. The note under Half-year, the foot and the
   "all of them" tooltip are written from those counts: "10 of 12 venue-years fall on one or two proceedings dates;
   PACM HCI, a journal, has 7 dates in 2025 and 9 in 2026." The same claim in these notes is fixed too.
2. **Half-year and source light each other.** In `WC.state`, with any Source pick no Half-year row glows, and with any
   Half-year pick no Source row glows. Rows that would have glowed carry the tag "set by the dates" and a tooltip line,
   and stay out of "Stands out". I applied it to inverted picks too (the review said "not inverted"): "Source is not
   arXiv" would light 2025-H1, 2025-H2 and 2026-H1 papers at 1.6× for the same date reason. Thin side-halves (talks 2025-H2 and
   2026-H2, papers 2026-H2) never glow and show a "thin" or "mostly arXiv" pill, the same rule as the hollow sparkline
   points. "Generation is cheap" no longer lights talks 2026-H2 (26 of 327, CODE 2026 alone). The C&C start now shows 2
   standouts (the theme 7.5×, the current 5.4×), and PACM HCI, UIST, DIS, CHI and IUI lead with topics. The foot's
   implied-rows sentence covers both rules. Self test: C&C start has 2 standouts and no lit half-year; PACM HCI lights
   no half-year and tags 2025-H2 "set by the dates".
3. **Names clipped on the first screen.** `.wc-stand-v` lost its 24ch cap and ellipsis; a chip wraps instead of
   clipping. `build.py` cuts long theme names at a natural break (colon, question mark, then " in ", " and its ",
   " and the "), so "Authorship, ownership and homogenization". Lit rows get 3 label lines, unlit Current and Theme rows
   at least 2 (a clamp, so short names stay on one line). The lift is printed once per lit row, in the "x of n" line. The
   self test checks that no "Stands out" name overflows.
4. **Legend glow in the wrong colour.** The legend is rendered in `render()`; its swatches take the side colour of the
   strongest lit row, ink when nothing is lit. Text: "glows in the colour of the side it is over-represented in: 1.5×,
   2×, 3×+". The self test checks research at rest, talks at NYC 2026, ink after Clear; the verify script checks it in
   every selection.

### Should-fix

- Applied: plain words ("compared with all talks, all papers or all news"; "one list for each way to slice the items").
- Applied: `render()` now computes every row state, draws the count, "Stands out" and legend, then measures the list
  height, then draws the lists, so a two-line "Stands out" no longer pushes the panel below the first screen. The overflow
  note reads "+2 more".
- Applied: a list reveals its picked row, else its strongest lit row (NYC 2026 shows "Trust but verify 4.4×").
- Applied: a group whose values are all empty folds into one line with "show"; it is reachable by arrow keys, and Enter
  or a click opens it until the selection changes.
- Applied: Kind is one compact line of three counts with bars (a 0 keeps its label), which gives the height to Half-year.
- Applied: the lede's last sentence comes from the start preset ("NYC 2026 talks are picked to start.").
- Applied: below 560 px the lists open out (no inner scroll, no overscroll containment).
- Applied: "small pick" beside the n when a lit row's pick has under 30 items of that side (Import AI: "12 of 12 news
  items 20× small pick"), also on its "Stands out" chip. The threshold is in `meta.small_pick` and the foot.
- Not applied: a one-line peek of the top item under "Stands out". It costs a line of the first screen, which must-fix 3
  and the height fix just won back, and "See them below" already leads to the ranked items in one click.

### Kept as the review asked

Counting, lift within a side, the 10-item threshold and "few", implied rows that never glow, disjunctive counting, Undo,
Clear, is / is not, flat rows that start over, presets with hash links, ranks within group, key items, the builders and
researchers split, tooltips with the value first, the keyboard model (one tab stop per list; Left and Right now also move,
for the Kind line), tokens only, and the foot.

### Verify script changes (`scripts/verify/verify_03.py`, noted at its top)

It follows the changes above and adds checks for them: the short-name rule, "set by the dates" and thin rows (state, tag,
pill, tooltip), the lift printed once, "small pick", "+N more", chip and legend colours, folded groups and hidden rows, the
dates sentence rebuilt from the raw dates, the thin and small-pick sentences in the foot, and the lede. Two selections
were added to reach the thin half-years ("Generation is cheap" alone, "Delegating to agents" alone). Section G now reports
no row lit by dates.
