# Review: 05 Ask the Other Side

Critic who did not build it, 30 Nov 2026. Files: `scripts/verify/verify_05.py`, its output `verify.txt`,
`links-checked.tsv`, the lead's screenshot at 1280 x 900.

## Verdict: fix

The data is right. Every number the page shows matches a fresh recount from `data/*.jsonl` and `data/*.json`,
and that includes the word space rebuilt from the raw texts. The page is quiet, honest about its method and
built from tokens. Six things must change before it passes. The self-test checks bar widths the wrong way. The
caveat that every opening match rests on one word sits below the first screen. Keyboard focus is lost each time
the reader picks a new item. Three ids or years are typed by hand. One sentence in the foot is untrue. Six
newsletter excerpts show raw `**` markdown. None of these needs a new design.

## What was checked (verify.txt: 118 checks, 114 pass)

- **Items, all 4,907.** Id, side, url, date, source label, views, citations or points, article link (HN),
  shown title, speaker line and excerpt all match the raw files. No abstract stored at the 700-character cut is
  shown as if it were complete.
- **Word space, rebuilt from raw texts.** The script uses the space's own tokeniser, stop lists and SVD
  settings, but every text, vocabulary, vector and neighbour list is made here. In 9,654 of 9,666 lists the
  neighbours are the same. The other 12 swap one item at a float tie (gap under 0.002), and all 9,666 page
  lists are a correct top 5. Similarities match within rounding. Shared words match on all 48,330 links, in
  order, and every shared word appears as a token in both items' texts.
- **Meta and foot.** 74 items without neighbours (32 talks, 20 of them untitled; 1 paper; 41 news). 81 never
  offered as neighbours. Candidates 1,283 / 2,590 / 879. Links 10,074 / 32,406 / 5,850 (21%, 67%, 12%).
  Stop lists 318 + 109. Abstracts stop at 700 characters. News runs 31 Aug to 30 Nov 2026. SVD 100.
- **Common neighbour.** All 4,907 in-degrees match. All six thresholds (50, 80, 81, 104, 34, 28) match, and
  each tags 1.0% to 1.2% of listed items, so the legend's "top 1%" holds. 4,769 links point at one. N226 has 117.
- **Bridges.** 2,385 mutual pairs, 813 of 1,327 talks, 1,028 of 2,590 papers, 224 first-to-first, 298 inside
  one current, split 136 / 24 / 13 / 7 / 30 / 22 / 10 / 56. Currents are read from the raw `currents.json` and
  `themes-*.json`. Every pair's ranks, word count and order (words, rank sum, views) match.
- **Shelf and start.** The four "Most watched at ..." talks are the most watched at their conference overall,
  not only among items with neighbours. R12 is the most cited 2026 paper. N623 has the most HN points. T710 is
  the most-watched 2026 talk. All six card strings match the screenshot.
- **Per mark (23 sampled).** T710's ten rows: rank, similarity, "% of the closest", shared words, in-degree,
  source, date and signal. The five screenshot meta lines match. "coding 10 of 10". The five "And near those"
  items with their via counts. The closest rows of R12 and N623. The top bridge of four currents. The foot
  example (T710 finds R2520 through "coding" alone).
- **Links.** 20 opened (`links-checked.tsv`): 15 item urls (5 talks, 5 papers, 5 news), 1 HN article link and
  the 4 inspiration links. All match the raw url and resolve. The four doi.org links redirect to
  `dl.acm.org/doi/<the same DOI>` and get ACM's 403 bot wall, which counts as resolving. All 4 inspiration
  links appear in `research/inspiration.md`.
- **Rules.** No em dashes or emojis in the page's own copy (the 126 source titles keep theirs). No time axis,
  so no raw counts as trends. Bridges carry "currents grouped by a model". Talks are "known by their titles
  only". Abstracts are excerpted with an ellipsis and labelled "the opening of the abstract".

## Must-fix

1. **Self-test fails "closest bars are not full", but the bars are full. The check is wrong.**
   `src/page.html` line 800 compares `i.style.width === '100.0%'`. Chrome stores an inline `100.0%` as
   `100%`, so this can never be true in a real browser. Linkedom keeps the string, which is why the builder's
   run passed. In the screenshot the closest bar on each side measures 58 px, the full track
   (`--as-gut` 64 px minus 6). The second paper, at 96%, measures 55 px. Fix the check, not the bars:
   `[...full].every((i) => Math.abs(parseFloat(i.style.width) - 100) < 0.05)`. A sturdier version compares
   `i.getBoundingClientRect().width` with `i.parentNode.getBoundingClientRect().width` within 0.5 px. Then ask
   the lead to rerun `atlasSelfTest()` at 1280. My own browser run was blocked by the box's memory guard.

2. **Say plainly, next to the lists, when one word drives the matches.** This is the lead's note and BAR
   section 1, which wants the main caveat beside the chart. On load all 10 neighbours of T710 share only
   "coding". The only plain caveat ("Similar wording, not agreement ... Most matches rest on few words") is in
   `#as-caption` under the stage, well below 900 px. The chip "coding 10 of 10" shows the fact but does not
   tell the reader what it means. Fix in `renderMid()`, computed from `AS.shareSummary(k)`:
   - when `sum.words.length === 1` and `sum.none === 0`: "All 10 neighbours match on one word, *coding*. Read
     them as items that also say coding, not as the same topic." (389 of 4,833 items are like this, so it
     must be computed, not typed);
   - when one word is shared by 8 or more of the 10: "8 of 10 match on the one word *X*.";
   - put it in the card just above the chips, in `--ink-2`, not muted.
   Also move the caption's first sentence ("Similar wording, not agreement.") into the legend row, so it sits
   on the first screen.

3. **Keyboard focus is lost on every re-centre.** `pick()` calls `renderAll()`, which replaces the trail,
   the shelf and both sides. The button just pressed (Ask from here, Back, a crumb, a shelf card, a bridge
   title, an "And near those" title, or Enter in search) leaves the DOM, and focus falls to `<body>`. A
   keyboard reader must then tab again from the top of the page (search, trail, six shelf cards) to reach the
   new lists. Fix: give `pick()` a `focus` option. After `renderAll()`, focus the new middle card's title link
   (`.as-card h2 a`) for Ask, shelf, bridge, hop and search. Use `#as-back` after Back while it is still
   enabled, else the card. For a crumb, use the crumb at the same index. Pass `{ preventScroll: true }` when
   `o.scroll` already scrolls. Add a self-test step that checks `document.activeElement` after Ask from here.

4. **Ids and years typed by hand into the page** (the rule: every number comes from data.json).
   - Line 204, placeholder "Part of a title, or an id such as T710": set it in JS from `ITEMS[D.start].id`.
   - Line 758, foot: "the most-watched talk of each 2026 conference, the most-cited 2026 venue paper ... the
     most-watched 2026 talk". Write the year build.py selects on to `meta.shelf_year` and use it.
   - Line 766, foot: "so a 2025 talk is matched with news from that window". Compute the first talk month
     (`meta.talk_first`, `2025-02`) and write "a talk from Feb 2025 is matched with news from that window".

5. **One untrue sentence in the foot.** Line 753 says the 109 added stop words are "words that every item of
   this corpus uses or that only name a format or the research genre". "ai" is in 38% of items, and 69% of
   items hold any of the 15 domain stop words. Reword it with the number computed in build.py: "plus 109
   words: words so common in this AI corpus that they say little about a topic ('ai' is in 38% of items),
   words that only name a format (workshop, podcast) and words every abstract uses (study, participants)".

6. **Six excerpts show raw markdown.** N732 to N737 (AINews) read "\*\*Anthropic\*\* disclosed four cyber
   incidents involving \*\*Claude\*\* ...". build.py strips `**` and `__` only for Bluesky posts (around
   line 251). Strip them from every news body before `excerpt()`. verify.txt then passes the check
   "excerpts carry no raw markdown markers".

## Should-fix

1. **The bars barely differ where the reader looks first.** On load the ten bars are 89% to 100% of the
   closest, which is 52 to 58 px in a 58 px track, so the trail that should widen is invisible. Across all
   9,666 lists the fifth bar is a median 75% of the first (10th percentile 49%, 90th 92%), so many items look
   like this. Either widen the gutter to about 96 px at 1,100 px and up, or print the share in mono at the end
   of the bar for ranks 2 to 5 ("96%"). Keep the raw cosine in the tooltip only.
2. **A stronger opening.** T710 is an item where one plain word does all the work, and one paper (R2520,
   qualitative "coding") is a false friend. The spec asked for the most-watched 2026 talk, and with must-fix 2
   the opening is honest. To make it convincing, consider opening on a talk whose lists share two or more
   words. One example is the first bridge, T60 "How Coding Agents change Software Development", whose paper
   R1886 shares 4 words, ranks 1 and 1. T710 stays on the shelf.
3. **Point to the bridges from the first screen.** The bridges are the page's second way in, and they start
   far below the fold. Extend the shelf head, with numbers from data: "Or start from one of these, or from one
   of 298 bridges between talks and papers below". Link it to `#as-bridges-h`.
4. **Newsletter excerpts repeat their title** (7 items). N738's excerpt begins "Lenny's Podcast: Coding is
   solved ... - Simon Willison", the same text as its title. In build.py, when the flattened body starts with
   the shown title, drop it, as is already done for Bluesky.
5. **"Marked in every title."** in the middle card reads as if the word were in every title. Write
   "Shared words are marked in the titles and excerpts."
6. **Line 684 always says "paper"** (`${int(nv.research)} paper`). Choose singular or plural from the count.
7. **On phones, "And near those" sits between the picked item and its neighbours.** It is inside `.as-mid`,
   which gets `order: -1`. Under 980 px, place it after the two sides: give it its own grid item, or use
   `display: contents` on `.as-mid` with explicit `order`.
8. **"Show 5 more" in a current cannot be undone.** Add "Show fewer" once more than 3 are open.
9. **Shelf story N623** shares a word with 1 of its 10 neighbours, and its closest paper (R1728) shares
   none. The notes keep it as an honest example, which is fair. An alternative is the most-pointed story that
   shares words with at least half its neighbours, labelled that way.
10. **Tab stops.** Each row has two or three (title, article, Ask), and each bridge adds four. Arrow keys
    inside a side list, as in the pilot, would help. This is lower priority than must-fix 3.
11. **Lede.** It could name what is on screen with computed text: "It opens on the most-watched 2026 talk,
    T710, and its 5 nearest papers and news items."

## What is good: keep it

- **Data truth is strong.** Bars are relative to the list's closest item, and the raw cosine appears only in
  the tooltip, labelled "compares within this list only". "No word in common" rows say so. The
  common-neighbour tag uses a printed percentile that really marks about 1%. The 109 added stop words are
  printed. build.py asserts its counts against the sources and imports the space's own settings instead of
  copying them.
- **The first screen is concrete.** A real talk sits in the middle, with five real papers and five real news
  items either side. Shared words are marked in titles and excerpts, real ids, dates and signals are shown, a
  shelf of six real starting items is open, and the legend is in place. Nothing overlaps or clips at 1280.
  The layout is quiet, with one loud thing: the picked title in the middle.
- **Every mark is one or two clicks from its source.** Row titles, the middle title, HN "article" links,
  bridge id links and "source" in "And near those" all open the source in a new tab.
- **The search is a proper combobox** (`aria-activedescendant`, arrows, Enter, Escape). The trail has Back,
  `#T710` hashes open any item, and a polite status line announces each new centre. There is one 360 ms
  motion, skipped under reduced motion.
- **Both themes come from tokens.** The page CSS has no literal colours, and `--as-track` and the
  keyword-in-context washes are built with `color-mix` on tokens. Narrow screens stack by construction:
  `minmax(min(100%, ...))` grids, `min-width: 0` on text, and a 980 px breakpoint that moves the bars into
  each row.
- **The foot is specific to this page.** It names files, method and script, prints the stop list, and uses
  the T710 to R2520 "coding" example to show what the page cannot show. The inspiration links say what was
  borrowed from each source.
