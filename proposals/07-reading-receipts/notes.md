# 07 Reading With Receipts

## Question

How did the field move in the model's own words, and which of its claims does the data back?

## What the page is

A scrolling essay of the model's own text from `data/currents.json`, unchanged: the opening reading paragraph, then
one section per current (its question, industry, research, gap and trajectory paragraphs). Every claim the data can
speak to is underlined and carries a small verdict glyph; beside it, in the margin, a receipt note gives the verdict
and the deciding count with its n ("41 of 375 talks, then 66 of 914: share fell"). Where a paragraph has several
claims, each mark and its note carry the same small number. Clicking a note (or the glyph after the claim) opens the
receipt under the paragraph and moves focus to its heading: a "text says / data has" table for counts, the tests,
and the items themselves, each linked to its source. Every id in the text (T729, R26, N154) is a live mention: hover
or focus shows the item card, click opens the source; the 10 ids grouped in another current carry a small arrow to
that current.

A sticky panel starts beside the page head and follows the section in view (guided scroll). On top: the tally, one
plain caveat sentence, and the five verdict chips, which also filter. Then an index of the opening reading and the
14 currents, each with one glyph button per checked claim and the model's trajectory label next to the code's
verdict on it. Below: the section in view, with the model's label against the code's test (linking to 02 Rising,
Honestly), the current's share of talks and of venue papers in 2025 and 2026 as dots with 95% intervals (a hatched
"not grouped here" stub where a side has no theme, never a zero dot), and the first items the section cites, linked.
For the opening reading, which cites none, the panel shows the label summary and the first item behind each receipt.

A view switch under the lede, "Full text / Receipts only", folds the 29 of 57 paragraphs that make no checkable claim
behind one-line toggles ("Show the model's industry paragraph, no claim to check, cites 3 items").

First screen at 1280 x 900 (estimated from the CSS, not seen): name, question, lede, view switch, the opening
paragraph with its 8 numbered claims and their margin verdicts; beside them the panel with the tally, caveat,
legend and the full 15-row index of glyphs.

## Inspired by

- [AI 2027](https://ai-2027.com/): the sticky side panel that keeps a chart in step with the paragraph in view.
- [Embark (Ink & Switch)](https://www.inkandswitch.com/embark/): a written text whose item mentions are live cards.
- [Malleable software (Ink & Switch)](https://www.inkandswitch.com/essay/malleable-software/): the essay shell with
  each live figure in place.
- [Synergi](https://openreader.semanticscholar.org/Synergi): threads where every line is backed by its evidence.
- [Explorable Explanations (Bret Victor)](https://worrydream.com/ExplorableExplanations/): prose whose numbers and
  items are live, looked up without leaving the text.

## What was computed, and how

`build.py` (project venv) reads `data/currents.json`, `data/derived/items.json`, `abstracts.json` and
`currents_index.json` (cross-check only) and writes `data.json` (1.0 MB; artifact 1.1 MB).

- **The claims.** A table in `build.py` (CLAIMS) lists the 60 spans of the model's text that make a checkable claim
  and what each is about (a theme and half-years, a title word, a cited talk). That table was written by the model
  that built this page (Claude), from the text and the theme names. No person checked it, and the page says so in
  the panel caveat, the receipts and the foot. The build asserts that every span occurs exactly once in its field,
  that every number the table says the span states really is in the span, and that the span states no other number.
- **Kinds** (60): 25 counts over half-years, 6 news counts, 7 numbers taken from talk titles (6 cited, 1 found by
  searching titles for "40x": T1327), 8 absences that only restate the grouping, 2 absences checked by a word search
  ("friction" in talk titles: 1 of 1,339; "permission" in paper titles and abstracts: 6 of 2,591), 3 rankings, and 9
  broader checks on the opening reading (title words 2025 vs 2026, theme shares 2025 vs 2026, the current's shares,
  where the news "voices" sit in the grouping, the sampling caution).
- **Tests** (the same as `scripts/profile.py` and 02): share = items in the theme / all items of that lens and period;
  two-proportion z, |z| >= 2 is a change beyond noise; Wilson intervals at z 1.96 (the 95 in captions is computed
  from that z). `wilson` and `two_prop` are copied from `scripts/profile.py` (importing it reruns the profile).
  - Talks: the shares in the half-years the claim names (375, 17, 914, 53 talks).
  - Research: every receipt shows the count, how many of the later half-year's papers are arXiv preprints, and the
    venue-only shares of the named half-years (the spec's example: 20 of 754, then 9 of 248). The verdict uses the
    like-for-like test, venue papers 2025 against 2026 at the same 6 venues (594 and 1,002), because each half-year
    holds different venues (2026-H1 mostly CHI, 499 of 754; 2026-H2 mostly UIST, 149 of 248) and arXiv preprints were
    collected only from 2 Aug 2026.
  - News: counts only (92 days, 31 Aug to 30 Nov 2026). The text's "90 days" is read as approximate.
  - The trajectory labels: like-for-like 2025 vs 2026, talks (392 / 967) and venue papers (594 / 1,002), as 02.
- **Verdict classes** (five, each a different ink shape):
  - Holds (filled): the counts agree and the share moves the way the words say.
  - Partly holds (half filled): one part agrees and one does not.
  - Not shown like for like (circle with a bar): the counts are right, but the rise they suggest is not there in
    shares (within noise among venue papers or all talks, or mostly arXiv preprints).
  - Not as written (empty): the data contradict the words (the share moved the other way beyond noise, or a stated
    fact is wrong).
  - Cannot be checked (dashed): a reading no count can test, a number from a talk title, a grouping, news with no
    earlier period, a peak.
- **Verdict rules** (`check_*` and `count_rule` in `build.py`). Up-claims: holds if the share rises beyond noise;
  research otherwise "Inflated by arXiv" when arXiv makes at least half of the later count, else "Share flat";
  talks otherwise "Inflated by more talks" (count rose with the total). All three are "not shown like for like". A
  share that falls beyond noise against an up-claim, or moves against a flat claim, is "not as written", with the
  chip "Counts right, share fell" when the counts are right. Flat-claims hold when within noise. A count that is off
  moves a verdict one step down: holds becomes partly, not shown becomes not as written. Several themes or words in
  one claim combine to "Partly holds" when mixed; a contradiction outweighs a trend not shown. Absences checked by
  search hold at 1 in 100 or fewer; presence at 1 in 100 or more. "Almost none" / "nearly absent" = 2 or fewer.
  Labels: rising holds if up in a side and down in none; steady holds if flat in all; peaked cannot be tested.
- **Result**: 60 claims: 18 hold, 5 partly hold, 16 not shown like for like, 3 not as written, 18 cannot be checked.
  Labels: 1 holds ("Stop renting intelligence", talks up), 9 not shown like for like (rising but flat), 3 not as
  written (1 rising but fell, 1 steady but rose, 1 steady but fell), 1 cannot be checked (peaked). Together: 19, 5,
  25, 6, 19 (74). Asserted in the build.
- **Mentions**: 127 references to 125 distinct ids (77 in industry paragraphs, 50 in research), all exist, 10 in
  another current (asserted). Abstract first lines (up to 240 characters) for cited and key papers go to the cards.
- **Abstract length**: the longest abstract in the data is 700 characters, and 2,539 of 2,572 reach it; both numbers
  are computed and shown where the page says a word search may miss a later mention.
- Spot checks in the build: research:9 gives 81 of 90 arXiv, 20 of 754 and 9 of 248 venue; 11 rising labels with
  exactly 1 holding; the five-class tally; claims 28 and 35 chip "Counts right, share fell"; labels 3, 6, 8 contradicted.

The page's script only formats: it reads every number from `data.json`.

## What it cannot show

- Anything the model did not write about; items beyond the cited and key ones show only in the full lists
  ("All N items" per current).
- Whether a claim is true beyond what counts can check. "Holds" means the counts agree, not that the reading is right.
- What a talk said: the model read titles only. Numbers quoted from talk titles are the speakers' own ("From the title").
- Trends in news: 92 days, no earlier period.
- Half-year trends in research: the verdict compares 2025 with 2026; the receipt prints the half-years beside it.
- Whether the grouping is right: "Grouping only" verdicts restate the model's own grouping. Which theme a phrase
  means was picked by the model that built this page.
- Topics under other words: a word search finds "friction" or "permission", not every paper on the idea; abstracts
  stop at 700 characters.

## Decisions and why

- **Margin receipts, not footnotes.** The judges asked for prominent receipts. Each note sits beside its claim
  (a push-down pass so notes never overlap, `RR.placeNotes`), and a glyph follows the claim in the text (after any
  comma or full stop, so no gap opens before the punctuation), so the verdict is visible without hovering. Below
  1100 px the notes flow under their paragraph.
- **Verdicts as shape, not colour.** Filled, half, barred, empty and dashed circles in ink (Harvey-ball style). The
  lens colours stay with items; there is no status palette in the system, and a red/green verdict would fight the lenses.
- **One test decides each verdict; the rest is shown.** For research, showing only the venue-only H1/H2 shares
  would credit UIST's systems papers to a topic (Beyond the prompt box goes 8.1% to 16.9% that way; 8.1% to 10.3%,
  within noise, like for like). The receipt prints both and says which decides.
- **A trend not shown is not a contradiction.** "Within noise" is no evidence of no rise, so a claim whose counts
  are right but whose rise is not there in shares gets its own class, apart from the 6 the data contradict.
- **The opening reading cites no ids**, so it is tagged "cites no items: the receipts come from code" and carries 8
  checks that bear on it instead. The panel says so and shows the first item behind each receipt.
- **The trajectory label is a claim too**: rendered as "The model labels this current rising" with its own receipt,
  and as the last column of the index. The panel links to 02 for slopes instead of redrawing them.
- **No map in the panel.** The 140 px map by meaning was fiddly, its axes mean nothing, and it did not help answer
  which claims the data back. Its space went to the cited items (real rows on load) and a panel that starts higher.
- **Guided scroll**: an IntersectionObserver band at 30% of the viewport picks the section; a click in the index, a
  cross-link or the filter stepper holds the panel on its target while the page scrolls. When the panel is taller
  than the window it scrolls itself so the section in view stays visible. Reduced motion scrolls instantly.
- **Verdict filter** in the legend: dims every note, mark and index glyph of the other verdicts and opens a stepper
  (Previous, Next, Show all verdicts) that walks through the matching receipts in reading order.
- **Short sections**: the model's text is all the text there is; the page adds only receipts, never paraphrase.
- Hash routing: `#c1` to `#c14` and `#reading`.

## How it was checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

- `scripts/verify/verify_07.py`, the critic's independent recount from the raw files: 52,275 checks, 0 mismatches
  (`verify.txt`). Its audit (section J) now also checks that every verdict sits in the class it should: 6
  contradicted, 25 counts right but trend not shown, 2 readings or groupings.
- Node: `RR.placeNotes` on 2,000 random cases (never overlaps, never above its claim), `splitPunct`, `step`, `day`,
  `niceMax`; 50 of 60 marks move after punctuation, and the text itself is unchanged (verify B rebuilds it).
- jsdom (an existing install, read-only) with stubs for canvas, scrolling and media queries: the assembled page loads
  with no errors and `atlasSelfTest` passes 12 steps: rest state (15 sections, 74 notes, 127 live ids, 74 index
  buttons each with a name, legend 19 / 5 / 25 / 6 / 19, 0 overlapping notes, 4 linked items in the panel), open a
  receipt from its note (focus on its heading, set counts equal the list heads, every row linked), show more,
  Escape (focus back on the note), the inline mark, hovering a mention, an index jump (panel follows with 4 linked
  cited items), a share row opening all items, the verdict filter with Next twice ("2 of 6"), receipts only (29
  folded, one opened, all back), a cross-current arrow, an index glyph button opening its receipt.
- The self-test waits for scrolling to settle (scrollY unchanged for 3 frames, at most 2 s) before each hover and
  before the steps after a scroll, so a smooth scroll still running cannot hide a card.
- Lint passes; it warns that 58 source titles carry an em dash (the sources' own).

## Known weaknesses

- Not yet seen in a real browser after the review fixes. Estimated from the CSS at 1280 x 900: the panel starts at
  about y 86; the tally, caveat, five chips and the index (names now wrap, about 480 px) fill it to about y 845, so
  the "Now reading" detail starts just at the fold. The panel scrolls inside itself, and on a section change it
  scrolls to keep the detail in view.
- Some margin notes run to three lines (the presence checks print their 1% bar). The numbering keeps each note
  paired with its claim when the notes run below a dense paragraph.
- The span-to-theme reading is editorial and was done by a model. "Research on agent oversight" could be argued to
  include other themes; the receipt names the theme it used, so a reader can disagree.
- "Grouping only" (9 claims now) is weak evidence by design; only two absences got a word search, because only those
  name a concrete word.
- The like-for-like test answers "did the topic grow from 2025 to 2026?", while many claims are about 2026-H1 vs
  2026-H2. The receipt shows the half-year numbers too, but the verdict uses years.
- Talk titles are matched with simple word patterns on the speaker-free title (agent, RAG, MCP, harness, factory,
  fleet, with plurals); "GraphRAG" does not count as RAG.
- Below 860 px the section detail and the filter stepper are left out (head, then tally, legend and index, then the
  essay); receipts and full item lists stay inline under each section.

## Requests for the shared system

1. Done by the shared system: `{{LINK_NN}}` links (the 02 links use it now) and `Atlas.tip.show` skipping null. The
   page had no workaround for either, so nothing was removed.
2. The verdict glyphs (now five) could become a shared `.g` set in atlas.css if 02 or 04 show claim checks too, so
   the shapes mean the same everywhere.
3. A shared `two_prop` and `wilson` in `scripts/common.py` (they live inside `scripts/profile.py`, which cannot be
   imported without rerunning the profile).

## Review and fixes

Review of 30 Nov 2026 (`review.md`), verdict "fix". All 12 must-fixes are applied; none was wrong. Most
should-fixes are applied; three are done another way than the review proposed, said below.

### Must-fixes, what changed

1. **Fairer verdicts.** A fifth class, "Not shown like for like" (a circle with a horizontal bar), for the 25 where
   the counts are right and only the trend is not shown: claims 3, 12, 15, 17, 20, 24, 25, 31, 32, 33, 34, 41, 43,
   47, 51, 58 and 9 rising labels. "Not as written" keeps the 6 the data contradict: claims 28, 30, 35 and labels 3,
   6, 8. Claims 28 and 35 now chip "Counts right, share fell". The asymmetric rule is replaced by one rule: a count
   that is off moves a verdict one step down (holds to partly, not shown to not as written). Tally 19 / 5 / 25 / 6
   / 19 (74), asserted in `build.py`. Panel sentence, legend, filter, foot and these notes updated.
2. **Claim 4** ("both arrived at the same bottleneck") is "A reading, not a count" (cannot be checked). Its receipt
   keeps the two shares under "Context, not a test".
3. **Claim 6** ("which neither the conference stage nor the papers yet fully reflect") is "Grouping only". Its
   receipt says it restates the grouping and that "yet fully" is a reading.
4. **Self-test step 9.** The failing step was the map hover. The map is gone (see should-fixes), and the self-test
   now waits for scrolling to settle before the hover, the filter, the fold, the cross-link and the index steps.
   The jsdom run passes; the real-browser run is the lead's.
5. **Index header overlap.** The model tag moved to the "Receipts" row; the header is "Current / Claims / Label".
6. **Clipped names.** Names wrap (no ellipsis). The glyph column went from 88 to 66 px (the reading's 8 glyphs wrap
   to two lines) and the label column from 60 to 54 px; by the CSS, the longest name should take three lines and most two.
7. **Keyboard.** Every index glyph is a button with a name ("Claim: ... Verdict: Inflated by arXiv, not shown like
   for like. Open the receipt."), 74 in all, with the shared focus ring. `.rr-glyphs` is a named group.
8. **Typed numbers.** `meta.abstract_cap` (700), `abstract_cap_n` (2,539), `abstracts_n` (2,572) and `ci_level` (95,
   from z 1.96) are computed in `build.py`; the foot, the claim 46 receipt, the dots caption and tooltip read them.
   The years in captions come from `meta.years`. The lede no longer names T729.
9. **Method.** "Read by hand" is gone everywhere (foot, receipts, notes, build.py): the claim table was "picked by
   the model that built this page (Claude), typed into a table in build.py, not checked by a person", tagged in the
   foot. The foot now says arXiv preprints "were collected only from 2 Aug 2026".
10. **Caveat beside the tally**: "Holds means the counts agree, not that the reading is right. Which theme each
    phrase means was picked by the model that built this page. Research trends are judged on venue papers, 2025
    against 2026."
11. **n in the notes.** Every margin note gives counts with their n and no bare percentages, for example "41 of 375
    talks, then 66 of 914: share fell" and "Of 390 titles in 2025: agent 122, RAG 13, MCP 17 (each 1% or more)".
    Receipt test lines now read "41 of 375 (10.9%) to 66 of 914 (7.2%), a fall beyond noise (z -2.2)". Built in
    `build.py`.
12. **02 links** use `{{LINK_02}}` (three places) and no longer say "on the atlas home". The reading panel says
    "Cites no items (the 14 currents cite 125). 8 claims checked here."

### Should-fixes

- Done: numbered marks and notes; the panel starts beside the page head; the lede leads with "Click a verdict in the
  margin for its receipt"; real item rows in the panel on load (cited items per current, the first item behind each
  receipt for the reading); dots sublabel "of 392 and 967"; "90 days" read as approximate, said in the receipt and
  the foot; the 1% presence bar printed in the notes and receipts; the mark follows the punctuation; focus moves to
  the receipt heading, and Escape returns it to the note; a "Receipts only" view.
- Done another way:
  - **Filter**: a stepper (Previous, Next, "2 of 6, in current 6: ...") instead of a list of all matches in the
    panel; a list of 25 would push the index out of view. The review offered either.
  - **The map**: dropped, not enlarged (the review offered either). That also removes the map-legend count
    mismatch (584 against 586) and the self-test's failure point.
  - **Below 860 px**: the section detail and the stepper are left out rather than moved inline; head, then tally,
    legend and index, then the essay, so the panel no longer comes before the page title.
- Partly: **notes to two lines**. With the counts in words, some notes take three lines. The margin went from 216
  to 236 px to keep most at two.
- "Receipts only" folds every paragraph with no checked claim (29 of 57), not only the 12 with neither a claim nor
  an id; the fold says how many items the paragraph cites, one click away.

### Verify script changes (`scripts/verify/verify_07.py`, noted at its top)

Followed the deliberate changes only: five classes and the new count rule in CLS, combine and the re-derived
verdicts; the expected legend tally (19, 5, 25, 6, 19); the presence bar "1%" allowed in the word claims; map checks
run only when item rows carry map points; the typed-by-hand line computed from the source; the audit (J) now also
checks each audited verdict's class. New checks were added for `meta.abstract_cap`, `abstract_cap_n`, `abstracts_n`
and `ci_level`. Result: 52,275 checks, 0 mismatches.
