# 04 Read This First

## Question

On one conversation, what should I read or watch first, and why does each item rank where it does?

## What the page is

A reading list per conversation (the model's 14 currents), with an optional narrowing to one of its themes.

- **Four role picks** open it, by fixed rules that do not depend on the weights: the most watched talk (best view
  rank inside its own conference), the most cited venue paper (best cite rank inside its venue and year), the most
  discussed Hacker News story (most points), and the newest arXiv preprint. Each says why in words ("2nd of 499 CHI
  2026 papers by cites (86), top 1%. Now 5th below."), ending with where it sits in the ranked list right now.
- **A ranked list** of every item in the conversation. Each row carries a strip of six labelled mini bars, one per
  signal (Watched, Cited, Discussed, Model, Recent, Central; the Model column wears the violet model-tag diamond),
  a rank, a move marker against even
  weights ("▲4"), a score out of 100 and a stacked score bar whose segments are each signal's share of the score.
  A dotted bar means no count exists (World's Fair 2025 talks, arXiv preprints, newsletter posts); a hairline means
  the signal does not apply to that kind of item; a corner mark means a rank group under 30 (C&C 2025, CODE 2025).
  Clicking the bars (or Enter on them) opens the sum: a table of value, weight and points added per signal, with the
  reason for each value in words. Up and Down move between rows' bars.
- **Your weights**, a sticky column on the left at laptop width (after the picks on narrow screens): six sliders
  (0 to 4, default 2 each), four stances (Even, Attention, Model picks, Newest), a reset, a readout of the top item
  and where it ranked with even weights, a live line on how many of the top 10 are the model's picks, and two strips
  of 20 squares (one tab stop each, arrow keys inside) that show the lens mix of the top 20 now and with even
  weights. The header says "One way to rank, not the best".
- Opened items get an "Opened" mark kept in this browser (localStorage, wrapped in try/catch); "Hide opened" filters them.
- Picks the model made for a conversation but grouped in another one are listed under the ranking, not ranked.
- Hash routing: `#c0` to `#c13` open a conversation.

## Inspired by

- [OECD Better Life Index (Moritz Stefaner with Raureif and Dominikus Baur)](https://truth-and-beauty.net/projects/oecd-better-life-index):
  reader-set weights re-rank a set live, with the weights visible in each item's glyph. Here a switched-off signal
  fades in every row and in the column head, and the score bar shows each signal's weighted share.
- [Arena leaderboard (Internet Archive copy, 28 Nov 2026)](https://web.archive.org/web/20261128221859/https://arena.ai/leaderboard):
  picks named by the job they do for the reader, above the ranked table. Here the four role picks.
- [PaperQuest (Ponsard, Escalona, Munzner)](https://www.cs.ubc.ca/group/infovis/software/PaperQuest): show only what
  the next reading decision needs; a compact glyph that sets one kind of impact beside another. Here impact is a rank
  inside its own group, never a raw count across groups.
- [CiteSee (Chang et al., AI2)](https://openreader.semanticscholar.org/CiteSee): "you have opened this" marks on items.
- Grafted from D18 (Watched against cited, rejected as its own page): rank within group only, ties as mid-ranks.

## What was computed, and how

`build.py` (project venv) reads `data/derived/items.json`, `data/currents.json` and `data/themes-*.json`, and the
meaning space through `scripts/space.py`. It writes `data.json` (1.30 MB): 4,389 items (every item in a
conversation), 20 rank groups, 14 conversations, 56 themes, and the facts the foot prints.

Six signals per item, each in 0..1:

| Signal | Applies to | Value | Group |
| --- | --- | --- | --- |
| Watched | talks | mid-rank percentile of YouTube views | conference series + year (online sessions count with their event): Summit NY 2025 69, World's Fair 2025 306 (0 with views), CODE 2025 17, NYC 2026 161 (160), Europe 2026 202 (195), World's Fair 2026 551 (541), CODE 2026 53 |
| Cited | venue papers (arXiv: no count) | mid-rank percentile of OpenAlex cites | venue + year, 12 groups (CHI 2025 292 ... C&C 2026 46) |
| Discussed | Hacker News (newsletters: no count) | mid-rank percentile of points | all 731 HN stories |
| Model pick | all | 1 if the item is in its conversation's `key_ids` or its id appears in that conversation's `industry` or `research` text, else 0 | per conversation |
| Recent | all | mid-rank percentile of the date | all items of the same lens (talks 1,359, papers 2,591, news 957) |
| Central | all with a vector (18 items in conversations have none) | mid-rank percentile of the cosine to the conversation's centroid | the conversation's items of the same lens |

- Mid-rank percentile = (items below + half of the items tied) / items in the group. The rank shown in words is the
  rank from the top, with tied items sharing the best rank ("Tied 9th").
- Central: TF-IDF of title + abstract (research), title (talks), title + post text (news), the project's stop words
  (level 2), TruncatedSVD to 100 dimensions (seed 0), rows normalised, each lens's mean removed: the same space as
  `data/derived/layout.json` (`DIMS` and `STOP_LEVEL` are imported from `scripts/build_layout.py`). The centroid is
  the mean of all the conversation's item vectors, normalised.
- The page computes only the weighted sum: score = sum(weight x value) / sum(weights). A missing or not-applying
  signal counts 0. Ties go to the more central item, then the newer, then talks, papers, news, then the lower id.
- Role picks are computed in the page from data.json with the rules above; ties in the newest date go to the most
  central preprint.
- Asserted in the build: lens sizes 1,359 / 2,591 / 957 against the jsonl files; 995 preprints, 1,596 venue papers,
  731 HN; 1,035 talks with views; 134 model picks in all, every id exists; each conversation's items equal its themes'
  ids and match `currents_index.json` counts per lens; no item in two conversations; no Bluesky post in a
  conversation; 18 items without a vector; 38 venue/arXiv title pairs; cite medians 18 (2025) and 2 (2026); size
  under 2.5 MB; the opening conversation fills all four roles.

## What it cannot show

- Quality or correctness: a high rank means attention, recency, the model's choice or typical wording, under the
  reader's weights.
- What a talk said: titles only; a talk's Central value rests on its title alone.
- Items outside the chosen conversation: 518 items sit in no conversation, among them all 137 Bluesky posts.
- Attention free of age and platform: older items had longer to collect views and cites (median 18 cites for 594
  venue papers from 2025, 2 for 1,002 from 2026, 330 of those with none). Ranking inside a conference or a venue-year
  removes most of this between groups, not inside a group.
- Fair odds for items without a count: 324 talks without views (all 306 of World's Fair 2025), 995 preprints, 89
  newsletter posts. They score 0 on that signal; dotted bars show it.
- One right order: adding a view rank to a cite rank is a stance.

## Decisions and why

- **Labelled mini bars instead of petals.** The build notes allowed it if petals needed a legend hunt. Without a
  browser look I chose the safer form: six bars in fixed columns under a sticky column head that names each signal
  and shows its weight, so there is nothing to decode. The OECD idea survives in the weights at work: a switched-off
  signal fades in every row and in the head, and the stacked score bar shows each signal's share.
- **Missing counts 0, not skipped.** Skipping would let an item with one strong signal outrank items with many. Counting
  0 is simple to explain, and the dotted bars plus the sum table say exactly what it costs.
- **Even weights as the default** (2 of 4 each): the most neutral start and the easiest to explain. With even
  weights the model's picks rise to the top (the binary pick is worth a full sixth of the score). The readout now says
  it live ("8 of the top 10 are model picks; the model picked 11 items in this conversation"), the Model pick
  definition in the foot says it, and the Attention stance shows the crowd's order instead. A default pick weight of
  1 was considered after the review and not taken: it would make the default a hidden stance ("everything counts the
  same, except the model") and break the Even preset that the page, the move marks and the "Even" strip are built
  around. Saying how much the picks drive the order, next to the order, is the honest fix.
- **Watched groups by series + year,** so the 7 World's Fair 2026 online sessions and the NYC 2026 online talk join
  their event instead of forming groups of 1 or 2.
- **Zero-cite ties sit mid-way.** In UIST 2026, 114 of 149 papers have 0 cites, so each gets percentile 38. The
  tooltip and sum table say so in words ("Tied papers share the middle rank, so this is 38, not 0").
- **Role picks ignore the weights** so they stay a fixed anchor; their "now Nth below" moves with the weights.
- **Recent ranks within the lens across the corpus,** not within the conversation, so it reads the same everywhere.
- **The same paper twice** (38 venue/arXiv pairs): both stay, each row notes "also listed as R… (UIST)" (the
  source label, without the year).
- **Model's picks grouped elsewhere** (10 cases across 6 conversations): listed under the ranking with the
  conversation they sit in, not ranked, because the page ranks only the conversation's own items.
- **Opening state:** conversation 0, "Generation is cheap, understanding is expensive" (586 items, the largest),
  which fills all four roles.
- **Theme narrowing** re-ranks inside the theme (ranks and moves are within the pool shown), and recomputes the roles.
  The lens buttons only hide rows; ranks stay those of the whole pool.

## How it was checked

- `scripts/lint_page.py` passes (it warns that 49 source titles contain an em dash; those are the sources' own).
- Node: the page's PURE block on the real data.json: every conversation's order is non-increasing in score, every
  signal value in 0..1, ordinal and top-share helpers.
- Python, independent of build.py (`indep.py` in the scratchpad): role picks of all 14 conversations recomputed
  from `items.json` with my own mid-rank code: 14 of 14 match (most watched, most cited, most discussed, newest date
  and its tie count). Spot percentiles match (T710 0.9974, R26 0.997 rank 2, N515 0.9733 rank 20). 134 picks.
- linkedom (a DOM without layout) with small stubs: the assembled page loads with no error; `atlasSelfTest` passes
  from the default start and from `#c3`, `#c10`, `#c12`; a sweep over all 14 conversations x every theme x the four
  stances (280 views, 2,339 sum panels, 1,680 cell tooltips) finds no "undefined", "NaN" or "null" in the text.
- The lead's real-browser check before the review (Chrome, 1280 x 900): no script errors, no sideways scroll, page
  3,592 px tall, `atlasSelfTest` ok in 11 steps. The column-head labels fit at 1280 and do not touch.
- After the review fixes: no browser here (builders do not open one). Checked with lint, the critic's verify script
  (0 mismatches), and the linkedom run and sweep again (see "Review and fixes").

## Known weaknesses

- The first screen still shows only about two and a half ranked rows at 1280 x 900 (estimated from the CSS after the
  fixes, not seen), not the 5 or 6 the review aimed for. See "Review and fixes".
- With even weights the model's binary pick dominates the top of every list (4 to 8 of the top 10). The readout now
  says so live, next to the weights, but the default order is still largely the model's.
- Central is word overlap, not meaning, and talks have only titles. Another word space orders items similarly but not
  the same (now said in the foot, with numbers).
- Recent for research is dominated by arXiv (all 995 preprints score 54 to 100, only 202 of 1,596 venue papers are as
  new as the oldest preprint), so "Newest" favours preprints. Now said in the foot, with numbers.
- The row tab order still has two stops per row (title link, bars); Up and Down now move between the bars.

## Requests for the shared system

1. Done in the shared helpers: `Atlas.el` sets custom properties from a style object. This page now uses style
   objects (`{ '--c': ... }`) and no longer passes style strings.
2. `Atlas.itemRow`: skip the source and date spans when they are empty, so a slim row has no stray gaps. Still open:
   the role picks keep their `span:empty { display: none }` rule for this.
3. A shared opened-items helper (`Atlas.seen`: has, add, on change) on one storage key (`atlas-seen`, as here), so all
   nine pages mark the same items (the CiteSee idea, site-wide).
4. A visually hidden utility class (`.sr-only`) in atlas.css; this page defines its own `.rt-sr` (still not shared).
5. Done in the shared helpers: `Atlas.tip.show` skips null and false. This page never passed them, so nothing changed.

## Review and fixes (30 Nov 2026)

The review said "fix". All three must-fixes are applied; none was wrong. Ten of the eleven should-fixes are applied in
full. The first-screen fix is applied as asked but does not reach its 5 or 6 row aim. The pick-weight idea was weighed
and not taken.

### Must fix

1. **Whose pick.** The column head says "Model" (it said "Picked"), its tick is the violet model-tag diamond, and the
   key adds "Violet: picked by a model for this conversation".
2. **Phone width.** At 760 px and below, the signal strip gets its own full-width row. It scales by its viewBox
   (width 100%, at most 284 px). The column-head cells flex to match, and the hover finds the cell from the drawn
   width: `Math.floor((x - left) / width * 6)`. The column head hides its key there, so a copy of the key shows above
   the list on phones. Not seen at phone width (the browser guard blocks it). Reasoned from the CSS: nothing in the
   list keeps a fixed width over 284 px now, and the strip can shrink.
3. **Central text.** The foot now says what `texts_for(..., "full")` reads: talk titles with speaker and event names
   removed, paper titles with their abstracts, and news titles with their post text where there is one. The Files
   line adds `data/derived/abstracts.json`, `data/derived/news_text.json`, and the raw `data/*.jsonl`, which build.py
   now also reads for the second word space.

### Should fix

1. **The picks' weight, said live.** The readout has a new line computed from the current order: "8 of the top 10 are
   model picks; the model picked 11 items in this conversation." It also works for a theme and for no picks. The
   Model pick definition in the foot says the picks crowd the top with even weights. The default weight stays 2
   (see Decisions).
2. **More of the list on the first screen.** All five suggestions are in. "Now 49th below." ends the reason line. The
   roles panel padding is `--gap-3`. The conversation select is `--t-lg`. The question line, the model tag and the
   counts form one wrapping paragraph. Role titles clamp to 2 lines. Two more changes: the theme select and the
   previous and next buttons (now arrows with labels) share the select's row, and role reasons use line-height 1.4.
   Estimated from the CSS, the list now starts near 705 px instead of 771, so about 2.5 rows show instead of 1.6.
   That is not 5 or 6. The limit comes from the shared head (to 265 px), the four picks with their reasons (about
   200 px) and rows of about 80 px with two-line titles. Getting to 5 would mean cutting the picks' reasons or the
   titles, which the review lists as strengths. The lead should check this in the browser.
3. **Small groups.** A cell from a rank group under 30 gets a corner mark. Its tooltip and sum row add "A small
   group: with 17, one place moves the value by about 6 points." The key and the foot name the groups:
   C&C 2025 (26 papers) and CODE 2025 (17 talks). The threshold is `SMALL_GROUP = 30` in build.py, passed in
   data.json.
4. **Two new limits,** computed in build.py, not typed:
   - Recent favours preprints. The 995 preprints are dated 2 Aug to 27 Nov 2026 and score 54 to 100, and only 202
     of the 1,596 venue papers are as new as the oldest one.
   - Central depends on the word space. A second, plain TF-IDF space gives a rank correlation with median 0.73 and
     lowest 0.40, over 31 groups of 20 or more. This is the critic's method from verify_04.py part 7c, rebuilt in
     build.py.
5. **Keyboard path.** Each top-20 strip is now one tab stop, with arrow keys, Home and End inside (roving tabindex).
   Up and Down move between the rows' bars. The DOM order is now conversation, picks, weights, list. So after the
   nav bar the conversation select is the first stop. Before, it came after 6 sliders, 4 stances, Reset and 40
   squares.
6. **Phone order.** The same change fixes this. Below 980 px the page stacks in DOM order: conversation, picks,
   weights, list. At laptop width, grid placement keeps the weights in the sticky left column, spanning all three
   rows. The last row is flexible, so a tall weights column grows the list's row and never the conversation's.
7. **Slider tracks.** The track, fill and thumb are drawn from tokens instead of `accent-color`. The script sets
   `--fill` from the weight, so all six sliders match in both themes.
8. **Two greys.** Recent is now `--muted`. Central is a lighter mix of `--muted` and the well colour, with a solid
   `--muted` top edge so its value still reads. The lens colours and the violet now lead.
9. **Role reasons.** The discussed reason ends with "top 3%" like the other two.
10. **Foot wording.** It now reads: "Of 594 venue papers from 2025 the median has 18 cites; of 1,002 from 2026 the
    median has 2, and 330 have none."
11. **These notes.** They now include the lead's browser check, close the label-width weakness, and correct the
    twin example.

### Shared helpers

`Atlas.el` now sets custom properties from style objects, so the page uses `{ '--c': ... }` instead of the old
style strings. Tested in linkedom: every weight row, column-head cell, sum-table swatch and readout swatch carries
`--c:var(--sig-...)`, and every slider carries its `--fill`. The page never passed null to `Atlas.tip.show`, so that
change needed nothing here. Two workarounds stay because the shared helpers do not cover them yet: `.rt-sr` and the
`span:empty` rule for role rows.

### Checks after the fixes

- build.py, assemble and lint pass. Lint only warns that 49 source titles keep their own em dashes.
- `scripts/verify/verify_04.py` checks 75,769 values with 0 mismatches. The script changed only to follow the page.
  The discussed reason's expected text gained "top 3%". Five new checks cover the readout line, the small groups,
  the preprints' Recent range, the venue papers as new as the oldest preprint, and the second space. The change is
  noted at the top of the script.
- linkedom (a DOM without layout) loads the page with no errors. `atlasSelfTest` passes in 12 steps. The new step
  presses Down between rows' bars, then Home and Right in a top-20 strip. New checks confirm that the column head
  says Model and that the readout line matches an independent sort. The hover maps all six cells from the drawn
  width.
- The sweep covers 14 conversations, every theme and all 4 stances: 280 views, 2,339 sum panels and 1,680
  tooltips. None shows "undefined", "NaN" or "null".
- Not done here: a real-browser look. At 1280, worth checking:
  - whether the select, theme and arrows fit on one row (the longest name, "Machines that improve themselves and
    make discoveries", may clip inside the select);
  - the key in the column head (now six items, likely three lines);
  - the sliders in both themes;
  - how many rows show.

### Not changed, and why

- **Default pick weight of 1.** Not taken. It would turn the default into a hidden stance and break the Even preset,
  which the move marks and the "Even" strip are built on. The live readout line gives the reader the same warning
  without hiding the stance.
- **5 or 6 rows on the first screen.** Not reached (see should-fix 2). Getting there would need a change to the
  concept: shorter picks or one-line rows.
- **Two tab stops per row.** The title link and the bars both stay. The review offered Up and Down as the
  improvement, and that is in.
