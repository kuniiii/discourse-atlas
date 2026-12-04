# 01 Two Vocabularies (pilot)

## Question

Which words belong to builders, which to researchers, and which do both sides use?

## What the page is

A word scatter set in type. Each word sits where its two shares meet: across, the share of talk titles
that use it; up, the share of paper titles (log scales). Builders' words fall lower right, researchers'
words upper left, words both use along a grey diagonal band. Words in no title on one side sit in a
hatched floor band, labelled inside the plot ("not in any talk title"). A segmented control swaps the
pair: talks vs papers (default), talks vs news, news vs papers, venue papers vs arXiv.

Hover or keyboard focus gives both shares in plain words with n ("1 in 3 talk titles (455 of 1,339)").
A click or Enter opens the word in the side panel: two share bars, a verdict ("2.8 times as common in
talk titles") and two keyword-in-context lists, one per side, with the word marked in each title and each
title linked to its source. Below the chart, every kept word sits in three ranked lists (builders' words,
words both use, researchers' words), which double as the table view. A search box finds any kept word,
also one the chart does not draw.

## Inspired by

- [What Have Language Models Learned? (Adam Pearce, Google PAIR)](https://pair.withgoogle.com/explorables/fill-in-the-blank/):
  the two-sided word scatter with words drawn as text, a diagonal for "equal", corner captions in plain words.
- [Parallel Tag Clouds (Collins, Viégas, Wattenberg)](https://vialab.ca/research/parallel-tag-clouds):
  absence is as telling as presence (here the floor bands), and a click opens the documents with the word
  in context.
- [When Women Make Headlines (Nicoletti, Sarva, The Pudding)](https://pudding.cool/2022/02/women-in-headlines/):
  ranked words side by side (the three lists) and real headlines with the word highlighted as the drill-down.
- Grafted from D20 (Guess the side): the hover phrasing in plain words.

## What was computed, and how

`build.py` (run with the project venv) reads `data/derived/items.json`, checks its sizes against
`data/derived/terms.json`, and writes `data.json` (1.0 MB).

- Text: titles only on every side, so the sides compare on the same kind of text. The title text
  (`feature_title`), the token pattern, the lower-casing (`preprocess`), the stop list (`TERMS_STOP`, 366
  words) and the log-odds function are imported from `scripts/build_terms.py`, the code behind `terms.json`.
  The `scripts/space.py` stop lists are not used (they drop generative, llm, model, evaluation, user).
- Sides and n: talks 1,339 (20 untitled talks left out), papers 2,591 (venue papers 1,596, arXiv 995),
  news 820 (731 Hacker News, 89 newsletter; the 137 Bluesky posts have no title). These match
  `terms.json` n_docs (asserted).
- Counting: a word counts once per title (document share). Share = titles with the word / titled items on
  that side. Plurals fold onto the singular when the singular also occurs in the corpus (798 folds,
  agents onto agent, evals onto eval). Never folded: canvas, cerebras, commons, lives, means, news, series,
  species, and words ending in ss, us, is or ics. The label shown is the form titles use most ("agents").
  Synonyms are not merged.
- Kept: words in at least 5 titles on one side of a pair (talks vs papers 922, talks vs news 306,
  news vs papers 888, venue vs arXiv 588). All kept words are in the lists and the search.
- Drawn: per pair the 40 most used words on each side, the 40 that lean hardest each way (weighted
  log-odds with an informative Dirichlet prior, prior = 0.1 x pooled counts of the two sides, z of 1.96 or
  more; Monroe, Colaresi and Quinn 2008) and the 40 with the highest smaller share. That gives 111, 105,
  116 and 92 words.
- Large type ("most telling"): the 4 non-genre words that lean hardest each way and the 3 most used
  non-genre words inside the equal band. Talks vs papers: agents, engineering, code, build | generative,
  design, language, interaction | models, data, agentic.
- Classes: about equal when neither share is more than 1.5 times the other; otherwise the word leans to the
  side with the larger share; absent when one side has 0 titles.
- Genre words (grey italics, labelled): chosen by hand, printed in the foot. Frame verbs come from the -ing
  words that open at least half of the titles they are in (computed); the vague frames are greyed (exploring,
  understanding, designing, supporting, building, ...), method verbs stay ink (evaluating, measuring,
  benchmarking, ...). Talk and news frames: dive, guide, intro, introduction, lesson, say, scratch, stop. The
  build asserts each frame verb is in the computed pool.
- Items: every titled item with id, title, url, date, source and its signal (views, cites or HN points),
  ordered the way the lists show them. Postings map each word to its titles; the build asserts that every
  count the page shows equals the length of the list it opens.
- Facts for the notes on the page: date ranges per side, median counted words per title (papers 8,
  talks 4, news 5), 38 papers that appear both as venue paper and arXiv preprint, the eval/evaluation counts.

The page's script computes only formatting from these counts: shares, "1 in N", ratios, positions.

## What it cannot show

- What a talk said: titles only.
- Whether two words mean the same: "evals" is in 45 talk titles and no paper title, "evaluation" in 14
  talk titles and 74 paper titles. Not merged.
- Abstract vocabulary: left out on purpose.
- Change over time: each side pools its whole window.
- A fair length contest: paper titles hold a median of 8 counted words, talk titles 4, so any word has more
  chances to land in a paper title. The chart says so under the plot and does not correct for it.
- The standard English stop list drops a few content words (system, show, find, toward), so "systems"
  counts only the plural.

## Decisions and why

- Unigrams only. Bigrams ("language model", "coding agent") double-count with their words and muddle the
  scatter; the titles in context show the phrases.
- Words are drawn from a candidate set, not all kept words: all 922 would bury the type. The caption says how
  many are drawn of how many kept, and the lists and search reach the rest. The band tooltip says how many
  absent words qualify against how many are drawn (talks vs papers: 418 paper-only words, 14 drawn), and
  that more and longer titles on one side put more words there.
- Dots carry the lens colour (the side the word leans to; a split dot for "about equal"; arXiv a hollow
  ring so the venue vs arXiv pair still reads). Label text stays in ink, as the system asks.
- Label placement is greedy and collision-free by construction: tier by tier, first eight spots touching
  the dot, then spots up to 44 px away (68 px for large words) joined by a thin leader that crosses no label
  or dot. Since the review, each label stays in its own area: a floor band word in its band, every other word
  in the plot (see "Review and fixes"). Words with no room keep their dot (hover, focus, lists and search still name them). As a last
  resort a large word may push out up to three small unlabelled dots (never the selected word); the caption
  then says how many made room.
- Dots that would sit exactly on top of each other move a few pixels apart in the log area (at most about
  11 px, under one title's step at small counts); in a floor band they move along the band's own axis,
  which carries no data.
- Chart height fits the first screen: it takes the viewport height left below the legend (between 430 and
  640 px), so at 1280 x 900 the whole plot, its axes and legend show without scrolling.
- Default word: the word both sides use most (geometric mean of the shares). It is "agents" in every pair,
  so the panel is filled on load and the selection carries across pair swaps.
- Hash routing: `#talks-news` and the other pair ids open that pair.
- The keyword-in-context code (`Kwic`) is self-contained in the page between `KWIC START` and `KWIC END`:
  `Kwic.spans(title, forms)`, `Kwic.row(item, forms)` (Atlas.itemRow with the matches wrapped in
  `mark.kwic-hit`) and `Kwic.list({...})` (head with lens dot, count, order note, "show more"). It accepts
  multi-word forms, so 08 can mark phrases. Its CSS is the `.kwic*` block.

## How it was checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

- Node, with the pure layout code cut from the page and the real `data.json`, at the 1280 chart size
  (846 x 482, also 780 and 900 wide) with conservative glyph widths: 0 label overlaps, 0 labels on dots, 0
  labels out of bounds in all four pairs at every size; at 846 all 11 large words are labelled in three pairs
  and 10 of 11 in venue vs arXiv ("generative" keeps its dot: four large words share the top right corner);
  52 to 71 of the drawn words carry a label; the class of every word matches the page's own rule.
- Node: every one of the 66,506 title-word pairs the lists can show gets at least one highlight.
- linkedom (a DOM without layout, in the scratchpad) with small stubs: the assembled page loads with no
  error, and its `atlasSelfTest` passes (click a word, lists match the counts, every row marked and linked,
  show more, arrow keys and Enter, all four pairs with 0 overlaps, a click in the ranked lists). Hover, the
  band explanation, search hits and misses and empty lists were exercised too.
- A PIL drawing of the computed geometry (dots, label boxes, leaders, bands, captions) for the four pairs,
  to judge density. It uses stand-in fonts, so it is not a screenshot of the page.
- Lint passes. It warns that 54 source titles contain an em dash; those are the sources' own titles.

## Known weaknesses

- Not yet seen in a real browser. Label widths come from canvas measureText with the real fonts, so the
  label count at 1280 will differ a little from the node estimate; overlaps stay at zero by construction.
- The upper left of talks vs papers is dense: about 40% of drawn words there keep only a dot. Hover,
  focus and the lists name them, but a reader scanning the type sees fewer research words than builder words.
- Document shares favour longer titles (papers). Said on the page; not corrected.
- "1 in N" rounds (2,591 / 320 = 8.1 becomes "1 in 8"; above 100 it keeps two figures). The exact counts
  always follow in brackets.
- The panel lists titles in signal order (views, cites, points). Cites favour older papers; arXiv has none,
  so preprints come after venue papers.
- Genre words are an editorial call, though printed in full with the rule behind them.
- The selection.md headline numbers (agent 33.5% / 12.3%) came from `scripts/profile.py`'s own tokenizer;
  this page uses the `build_terms.py` tokens and finds 455 of 1,339 (34.0%) and 320 of 2,591 (12.4%).

## Bar to carry forward

Stop lists and n printed; genre words labelled, never dropped; absence explained inside the plot; type as
the material; every mark two clicks from its source; the first screen fits the overview and its legend; the
pure layout code fenced so a node test can run it on the real data; a self-test that drives the real
controls.

## Requests for the shared system

1. Move `Kwic` (and the `.kwic*` CSS) into `atlas.js` / `atlas.css` as `Atlas.kwic`, so 08 and others use one copy.
2. `Atlas.itemRow` could take `opts.titleNodes` (nodes for the title link), so callers do not replace the
   link's children after the fact.
3. `Atlas.tip.show` turns `null` entries into the text "null". Skip null and false, as `Atlas.el` does.
4. A chart label size token (11 to 12 px) and a "label halo" rule (`paint-order: stroke` in the surface
   colour) in atlas.css, so SVG labels read the same on every page.
5. `Atlas.fmt.month` prints days for day dates and months for month dates; a `fmt.date(s, 'month')` option
   would let pages print ranges in one style.
6. A shared `.seg` that wraps (`flex-wrap: wrap`) for four or more options on narrow screens.

## Review and fixes (30 Nov 2026)

The review (`review.md`) found every number right and asked for six fixes and nine smaller ones. All six
must-fixes are in. Seven of the nine should-fixes are in; two are not, for the reasons below.

### Must-fix, all applied

1. **Small n.** Where one side has fewer than `min_titles` (5) titles, the page gives counts, not a ratio and
   not a "1 in N". Hover and panel: "only 1 paper title (1 of 2,591)" and "62 talk titles, only 1 paper title:
   too few for a ratio." Words both use on few titles: "About the same share on both sides, on few titles: 4
   talk titles, 11 paper titles." The ranked lists print "few" in the ratio column, and the line above the lists
   says what "few" and "only" mean. `TV.sharePhrase` and `TV.verdict` take the threshold as an argument; the page
   passes `M.min_titles` everywhere. The verify script now runs these two functions in node on every row of every
   pair: 1,078 rows give counts only, 513 give a ratio, 0 mismatches.
2. **Duplicate papers.** The foot now says: "38 papers appear twice, as venue paper and as arXiv preprint. On the
   papers side both copies count (76 of the 2,591 titles); in venue papers vs arXiv each copy sits on its own
   side." The 76 is computed in build.py (`meta.dups_rows`) and checked by the verify script.
3. **Lede.** The axes part of the lede is set per pair ("news titles across, paper titles up"). The self-test
   checks it after each pair switch.
4. **List button.** It now reads "Showing 3 of 455. Show 25 more", and for the last batch "Show the last N"
   (for agents in talk titles: "Show the last 2").
5. **Floor-band labels.** Each word's label now stays inside its own area: a word one side never uses labels
   inside its band, every other word inside the plot (`p.area` in `placeLabels`; data labels no longer reach into
   the bands either). The left band takes the width its longest label needs (84 to 128 px; 114 px in talks vs
   papers with the node test's wide glyphs, less with the real font, which canvas measures in the browser). Its dots sit in a column near the
   band's left edge and its labels are stacked to their right in the order of the dots, nudged apart with a
   short leader where they would touch (`stackColumn`). The bottom band keeps its labels in two rows along its
   top and bottom edge. Each band labels at most 6 words, the most used; the band tooltip now says how many are
   labelled and "Hover a dot for its word". Node test at 846 x 482 with wide glyphs, all four pairs and four other
   sizes: 0 overlaps, 0 labels on dots, 0 labels outside their area. Band labels per pair (left / bottom): talks vs
   papers 5 / 3 (exploring, human-ai, social, analysis, collaboration / evals, stop, day), talks vs news 5 / 2,
   news vs papers 4 / 4, venue vs arXiv 3 / 2. The self-test now also checks, in the real browser, that no label
   leaves its area in any of the four pairs.
6. **Thresholds in the foot.** Added: frame verbs are in at least 10 titles (`genre_min_titles`); the prior is
   0.1 times the pooled counts of the two sides (`prior_scale`); words ending in ss, us, is or ics are never
   folded (now `meta.keep_suffix`, the same list `fold` uses); large type is the "non-genre" words. A new
   paragraph states the label rules (own area, at most 6 per band) and the small-n rule.

### Should-fix

- Applied: (2) the panel opens 3 titles per side, so both list heads fit the first screen, and the two share bars
  are buttons that bring that side's titles to the top of the panel (the self-test clicks the second one).
  (3) The talk order note counts, per list, the talks without a view count and names the event: "most viewed
  first; 79 without a view count come last (all World's Fair 2025)". (4) Legend: "Large: leans hardest, or most
  shared (computed)". (5) Both axis titles end in "that use the word"; the arXiv window on the y axis is now in
  months ("Aug to Nov 2026 only") so it fits, and the y title drops "that use the word" only if it would not fit
  the chart height. (7) The search row wraps and the miss message takes its own line. (8) `aria-live` moved from
  the whole panel to one hidden status line ("agents: 455 talk titles, 320 paper titles"). (9) Dates in months
  in the foot and the pair notes; the venue vs arXiv note keeps days, because it counts the arXiv window in days.
- Not applied: (1) **Dedupe the papers side.** Six other proposals print papers as 2,591, and the papers side
  equals venue papers plus arXiv, which the pair switch relies on. Deduping only here would make this page
  disagree with the rest of the atlas for a change of 2 titles in the headline (320 of 2,591 would become 318 of
  2,553, 12.4% to 12.5%). The foot now says plainly how the duplicates count (must-fix 2). If the atlas dedupes
  papers everywhere, this page should follow.
- Not applied: (6) **Hairlines at 5 titles.** At the 1280 layout three of the eight lines would fall 0.4 to 2.3 px
  from an existing grid line (0.19% next to the 0.2% line in talks vs papers and news vs papers; 0.50% on the 0.5%
  line in venue vs arXiv), so they read as doubled grid lines, not as a zone. Small n is now flagged wherever a
  number is printed (hover, panel, lists), which is what the spec asks for.

### Shared helpers

`Atlas.tip.show` now skips null, so `tipFor` no longer filters its list; the hover test in the DOM harness shows
no "null" text. `Atlas.svg` takes `dataset` and `text`, so the word marks no longer patch `data-w` after creation.
Request 3 under "Requests for the shared system" is done.

### What it costs

- Fewer labels in the plot. With wide glyphs at 846 x 482 the data labels go from 59 to 54 (talks vs papers),
  55 to 54, 60 to 56 and 47 to 46, because data labels no longer reach into the bands and the left band is wider.
- In talks vs papers at 846 x 482 the large word "interaction" (2 talk titles) can now push out two small dots,
  "large" and "study" (3 talk titles each), to fit its label. The caption reports it ("2 more made room for a
  large label"). Real glyphs are narrower than the test's, so the browser may not need to.
- The bottom band in talks vs news holds 14 drawn dots within about 60 px, so only 2 carry a label there; the band
  tooltip and hover name the rest.

### Checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

build.py, assemble, lint (ok; it still warns about the 54 source titles with em dashes). `verify_01.py`: 9,491
checks, 0 mismatches; changes to that script only follow the page's changes and are listed at its top. Node
layout test on the real data.json (four pairs, five chart sizes). The assembled page in linkedom: loads with no
error, `atlasSelfTest` returns ok, hover, band tooltip and search hits and misses behave. The lead's run of
`atlasSelfTest` in a real browser at 1280 is the check that remains.
