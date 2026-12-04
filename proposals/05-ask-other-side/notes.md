# 05 Ask the Other Side

## Question

I know this talk, paper or story: what on the other two sides uses similar words?

## What the page is

A search-first page in three columns. One picked item sits in the middle: its title, linked to the source,
its id, source, date and signal, the opening of the abstract or post, and the words it shares with its ten
neighbours, counted ("coding 10 of 10"). Left and right sit its five nearest items on each of the two other
sides, in the fixed order talks, papers, news (a talk in the middle has papers left and news right; a paper
has talks left and news right; a news item has talks left and papers right). Each row is the standard item
row: title linked to the source with the shared words marked, id, source, date, signal, a two-line excerpt
for papers and news posts, the shared words in a line, and an "Ask from here" button. Hacker News rows also
link the article.

Each row has a bar in the gutter between its column and the middle. The bar starts at the row and reaches
toward the middle. Its length is the similarity divided by the closest item's similarity in the same list,
so the closest item's bar is full and touches the middle. As similarity drops down the list, the bars stop
shorter and the gap to the middle widens. That gap is the spec's "thin trail that widens as similarity
drops", drawn with one encoding.

Under the picked item, "And near those" lists up to five items that two or more of the ten neighbours list
among their own nearest. It is a second step that can come back to the picked item's own side, for example
other talks near the same papers.

Above the stage: a search box (type part of a title or an id, arrow keys and Enter), the trail (a
breadcrumb of everything visited, with Back), and a shelf of six starting items. Below the stage: a caption
on how to read the page, then "Bridges between talks and papers", grouped by the model's currents. The page
opens on the most-watched 2026 talk, T710 "Full Walkthrough: Workflow for AI Coding" (rank 1 at Europe 2026).
`#T710` style hashes open any item.

## Inspired by

- [vitaLITy](https://vitality-vis.github.io/) (Narechania, Wall and colleagues): query by example. Pick one
  item and see its nearest items across work that uses different terms.
- [KeyVis](http://keyvis.org/help.php) (Isenberg, Isenberg, Sedlmair, Chen, Möller): the answer to a lookup
  is a ranked list with the shared terms shown, then the documents.
- [Connected Papers](https://www.connectedpapers.com/): one seed with its neighbours around it, plus a
  derived list of what the neighbourhood as a whole points to (here "And near those").
- [Notabilia](https://truth-and-beauty.net/projects/notabilia) (Stefaner, Taraborelli, Ciampaglia): two
  sides drawn left and right of one shared root, each step shorter than the one before. Here the bars
  reach toward the middle and fall shorter as the wording drifts.
- Grafted from D03 (Bridges and open water): the bridges list as starting points. "Open water" is not
  drawn, as the judges asked.

## What was computed, and how

`build.py` (project venv) reads `data/derived/items.json`, `abstracts.json` and `news_text.json` (through
`scripts/space.py` `load_derived`), `neighbors.json` and `currents_index.json`, and writes `data.json`
(2.19 MB). It imports the space's own settings (`STOP_LEVEL`, `TFIDF`, `NB_K`, `NB_MIN_TERMS` from
`scripts/build_layout.py`; the tokeniser, stop lists and texts from `scripts/space.py`) rather than copying
them.

- **Neighbours** come unchanged from `neighbors.json`: 5 per other side, cosine similarity in the ensemble
  space (full-text TF-IDF + SVD and titles-only TF-IDF + SVD side by side). The build asserts that each list
  has 5 items of the right side, that they are sorted, and that every neighbour is a candidate.
- **Items without neighbours:** the build refits the two TF-IDF vectorisers (no SVD needed) and checks that
  the items with no vector are exactly the 74 that `neighbors.json` leaves empty (32 talks, 20 of them
  untitled; 1 paper; 41 news items). It also recomputes the candidates (a vector and at least 2 distinct
  vocabulary words): 81 items with a vector are never offered as neighbours, as `neighbors.json` says.
  Candidates per side: talks 1,283, papers 2,590, news 879 (the "5 nearest of N" in each column head).
- **Shared words:** for each of the 48,330 neighbour links, the unigrams that both items' full texts contain
  after the space's tokeniser and stop lists, ordered by `fa*fb + ta*tb` (their weights in the full-text
  and titles TF-IDF rows), largest first. That is how much each word adds to the two raw cosines before
  the SVD step. Of the 48,330 links, 10,074 (21%) share no word, 32,406 (67%) share one, and 5,850 (12%)
  share two or more. The page's own count from `data.json` gives the same numbers (node test). Word sets are
  symmetric: for all 12,760 links that exist in both directions, the sets match.
- **Stop words:** the standard English list (318) plus the 109 words the space adds that the English list
  lacks (domain, format and research-genre words; printed in the foot).
- **Common neighbour:** for each pair of sides, the in-degree of each item (how many items of the picked
  side list it), and the 99th percentile among listed items, rounded up. Thresholds: papers listed by talks
  50, news by talks 80, talks by papers 81, news by papers 104, talks by news 34, papers by news 28. 4,769
  of the 48,330 links point to such an item. Example: "Unreal Agent" (N226) is in the five nearest of 117
  talks.
- **Bridges:** talk and paper pairs that list each other (mutual): 2,385, covering 813 of the 1,327 talks
  that have a vector and 1,028 of the 2,590 papers that have one (asserted against selection.json's truth
  check). 224 are each other's first. 298 sit inside one current (both themes in the same current, grouped
  by a model), spread over the 8 currents that hold both talks and papers: 136, 24, 13, 7, 30, 22, 10, 56.
  Within a current the order is shared words (more first), then the two ranks added, then the talk's
  views. Raw similarity is never compared across pairs. Ranking by it surfaced accidents, for example a
  0.858 pair "AI Engineers: The Next Generation" and "Varif.ai to Vary and Verify...", which share one word.
- **Shelf:** the most-watched talk with neighbours at each 2026 conference, in date order: T485 (NYC
  2026), T710 (Europe 2026), T1098 (World's Fair 2026), T1332 (CODE 2026). Then the most-cited 2026 venue
  paper (R12) and the Hacker News story with the most points (N623). The online recordings are left out.
  Views are compared only inside one conference, except that the opening item is the most-watched 2026
  talk overall, which is also rank 1 at its own conference.
- **Excerpts:** the first 240 characters of the abstract (papers) or post text (news with text), cut at a
  word. Markdown bold markers (`**`, `__`) are dropped from every news post. When a post starts with its own
  title (Bluesky posts, whose title is the first line, and 7 Simon Willison posts), the excerpt starts after it.
- The page's script computes only from `data.json`: the decoded lists, bar fractions, the share summary,
  "And near those" (items listed by 2 or more of the ten, then by mean rank there), the search, and the
  caption shares.

## What it cannot show

- Meaning beyond shared words. The opening item shows it at once: "coding" in "Workflow for AI Coding" also
  finds "Codebook-Guided Coding of Students' Mathematics Metaphor Responses" (qualitative coding).
- Citations, influence or agreement. Whether a speaker knew a paper.
- Anything beyond the five nearest per side, or how near is near across items (no calibration).
- What a talk said (titles only); abstracts stop at 700 characters.
- Time: neighbours ignore dates, so a talk from Feb 2025 is matched with autumn 2026 news.
- 74 items have no neighbours; 81 are never offered as one.

## Decisions and why

- **Bars relative to the list's closest, not on a 0 to 1 axis.** The truth note says similarities compare
  within one list only. A shared 0 to 1 axis would invite reading "news is closer than papers", which is
  mostly a text-length effect (short headlines against long abstracts). The raw cosine appears only in the
  tooltip, labelled as comparable within the list.
- **The bar lives in the gutter between column and middle.** It points at the picked item and makes the
  widening gap visible without moving the text rows. On narrow screens the stage stacks (middle first) and
  every bar sits at the row's right.
- **Shared words are unigrams.** Bigrams in the space are formed after stop words are removed ("coding of
  agents" becomes "coding agents"), so they often do not appear in the text and could not be marked.
- **Common-neighbour tag.** The data shows strong hubs: short titles with one common word that land in
  100+ lists. Marking them lets a reader discount such a match. The rule is a percentile, printed.
- **Bridges grouped by current** (model tag in the heading), as the spec asks. Only 24 of the 224 "first
  to first" pairs share a current, so grouping by current keeps 298 of the 2,385 mutual pairs. The rest
  are reachable through the stage.
- **Shelf of six across all three sides.** There are four 2026 conferences with real talks (the two online
  labels are recordings or untitled), so the shelf adds the most-cited 2026 paper and the top Hacker News
  story. The question says "talk, paper or story". The top story (N623, the Riemann hypothesis claim) shares
  a word with only 1 of its 10 neighbours. It stays as an honest example of what "close in the space" can
  mean.
- **Rows are tall** (title, meta, two-line excerpt, shared words). At 1280 x 900 the first screen shows
  the head, the search and trail, the shelf, the legend, the picked item, and the first two or three rows
  of each side. The rest of the five are one short scroll away. The bridges are directly under the stage.
  This follows the build note ("beside or under the columns"), not the interaction line ("fill the first
  screen"), because both did not fit with readable rows.
- **One motion:** on re-centre the clicked title travels to the middle (Web Animations, 360 ms), and the
  sides fade up from 25% opacity. Skipped under reduced motion. Nothing waits at opacity 0.
- **Colours** are CSS tokens only (no canvas or SVG fills), so both themes follow without a redraw.
- **Keyword in context:** the `Kwic` block from 01 is copied between KWIC START and KWIC END, with
  `marked` exported for excerpts and the middle card.

## How it was checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

- `lint_page.py` passes (it warns that 126 source titles contain an em dash; those are the sources' own).
- Node, with the PURE block cut from the page and the real `data.json`. All 48,330 links decode to the
  same ids and similarities as `neighbors.json`. Every closest bar is 1. The link word counts equal the
  caption's. In-degree recounted from the lists equals `indeg` for every item and side. All 298 bridges
  are mutual, with the stated ranks and word counts. Word sets are symmetric. Search for "sycophancy",
  "T710", "coding agents", "Monetizing AI" and nonsense behaves. 1 of 4,833 items with neighbours has an
  empty "And near those".
- linkedom (in the scratchpad) with small stubs: the assembled `artifact.html` runs without error, and
  `atlasSelfTest` passes 10 steps with 0 errors. The steps: rest state (10 rows, all linked, all with a
  word marked), Ask from here, Back, keyboard search with ArrowDown and Enter, an item with no neighbours,
  a shelf pick, a bridge (its paper marked in the list), an "And near those" item, a trail crumb, and Show
  more. It restores the start (T710, trail of 1).

## Known weaknesses

- The fixes after the review were not seen in a real browser (builders do not open one). The first-screen
  estimate below is read from the CSS and the lead's screenshot, not measured.
- Most matches rest on one word (67% of links), so many lists read as "every item with the word X". The
  page now says so in the middle card when it holds for 8 or more of the 10, and shows the words. It cannot
  do better with this space.
- "Common neighbour" marks about 1 link in 10. That is the data (hubs are real), but it is a lot of tags on
  some items.
- The shelf's news item is a weak example (9 of 10 neighbours share no word). The card now says so in plain
  words, which makes it an honest teaching example rather than a silent one.
- Bridges rank by shared words first, so long paper abstracts with many common words can outrank a pair
  that is each other's first. Ties fall back to ranks.
- The trail keeps the last 12 steps.

## Requests for the shared system

1. Same as 01: move `Kwic` into `atlas.js` as `Atlas.kwic`, and export `marked` (this page needed it for
   excerpts).
2. `Atlas.itemRow` could take `opts.after` (nodes appended after the abstract), so pages do not append
   children to the returned `li` after the fact.
3. A shared `.sr-only` class in `atlas.css` for live status lines.

## Review and fixes (30 Nov 2026)

The critic's verdict was "fix": every number matched, six things had to change. After the fixes,
`verify.txt` reads 123 checks, 0 failed (it was 118 checks, 4 failed). The linkedom run of
`atlasSelfTest` passes 11 steps with 0 errors, opened on T710 and also through the hash on N623, R12, T6,
N738 and T60. The lead still needs to run it in a real browser at 1280.

### Must-fix, all applied

1. **Self-test bar check.** The check compared `style.width === '100.0%'`, which Chrome stores as `100%`.
   It now compares the number (`parseFloat(width)` within 0.05 of 100) and the drawn width of each closest
   bar with its track (within 0.5 px), and checks that there are two of them. The bars were always right.
2. **The caveat beside the lists.** The middle card now says it in plain words, in `--ink-2`, between the
   heading "Words it shares with its 10 neighbours" and the chips. It is computed by `AS.caveat(k)` (in the
   pure block): "All 10 neighbours match on one word, coding. Read them as items that also say coding, not
   as the same topic." when every neighbour shares exactly that one word (389 of the 4,833 items with
   neighbours, as the review counted), or "8 of 10 neighbours match on the one word X alone. ..." when 8 or
   9 do (726 more items). The status line reads the same sentence out. "Similar wording, not agreement."
   moved from the caption into the legend row, in ink and bold, so it is on the first screen. I also added
   the matching case the review did not ask for: when 8 or more of the 10 share no word at all (294 items,
   N623 among them), the card says "9 of 10 neighbours share no word with it. They sit close through words
   that tend to appear together in other items, so read them as loose matches." The muted note then drops
   its own version of that sentence.
3. **Keyboard focus after a re-centre.** `pick()` takes `o.focus`. After the redraw, focus goes to the new
   middle title link for Ask from here, a row click, a shelf card, a bridge, an "And near those" item and a
   search pick; to Back after Back while Back is still enabled (else the middle title); to the crumb at the
   same index after a crumb. It passes `preventScroll` when the pick scrolls the stage itself (search and
   bridges). A hash change moves no focus. The search box's blur timer now closes the results only if focus
   really left the box. The self-test checks `document.activeElement` after Ask, Back, search, shelf,
   bridge, "And near those" and a crumb.
4. **Ids and years typed by hand.** The search placeholder's id comes from `ITEMS[D.start].id` (the HTML
   keeps "Part of a title, or an id" without a number). build.py writes `meta.shelf_year` (the latest year
   with talks, which it now also uses to select the shelf) and `meta.talk_first` (`2025-02`); the foot
   reads "the most-watched talk of each 2026 conference ..." and "a talk from Feb 2025 is matched with news
   from that window" from them. I also moved the foot example's word "coding" to `meta.example.word`.
5. **The untrue stop-word sentence.** It now reads, with every number from data.json: "plus 109 more in
   three groups: 15 words so common in this AI corpus that they say little about a topic (ai alone is in
   1,866 of the 4,907 items, 38%), 41 words that only name a format or fill a title (such as podcast,
   keynote, make) and 53 words of the research genre (such as study, participants)." build.py counts the
   groups, finds the most common domain stop word with the space's tokeniser, and asserts that the example
   words belong to their group. I did not use the review's "words every abstract uses", because that would
   be a second "every" that is not true either.
6. **Raw markdown in excerpts.** build.py drops `**` and `__` from every news post before the excerpt, not
   only Bluesky posts. N732 to N737 now read "Anthropic disclosed four cyber incidents involving Claude ...".
   No news post holds `__`, so nothing else changes.

### Should-fix

- **Applied: the bars barely differ.** Under bars 2 to 5 the share is printed in mono ("96%", "90%", "89%"),
  at the bar's base in the gutter. I did not widen the gutter: 32 px less text width on each side makes the
  rows taller and pushes the first screen down, and the number says what a few pixels cannot.
- **Applied: point to the bridges from the first screen.** The shelf head reads "Or start from one of these,
  or from one of 298 bridges between talks and papers below", the number from data. The link scrolls to the
  bridges heading and moves focus there, without changing the hash (the hash names the picked item).
- **Applied: newsletter excerpts that repeat their title.** For the 7 Simon Willison posts (N738 and six
  more) the excerpt now starts after the title, as for Bluesky. verify.txt's note now counts 0.
- **Applied: "Marked in every title."** now reads "Shared words are marked in the titles and excerpts."
- **Applied: "1 paper" and "N papers".** The empty-sides text and the foot choose singular or plural from
  the count.
- **Applied: phones.** Under 980 px `.as-mid` is `display: contents`, the card has `order: -1` and "And near
  those" has `order: 1`, so it comes after the two sides.
- **Applied: "Show fewer".** A current with more than 3 bridges open has "Show fewer". After Show more or
  Show fewer, focus stays on that current's button. The self-test clicks both.
- **Applied: arrow keys.** ArrowUp, ArrowDown, Home and End move between the rows of one side, from a title to
  the next title or from Ask to the next Ask. The tab stops stay as they were. The self-test presses
  ArrowDown and ArrowUp.
- **Applied: the lede.** It names the opening item from data: "In the middle, one item (at first T710, the
  most-watched 2026 talk). Left and right, its 5 nearest on each other side, shared words marked. Click
  one to ask from there." It keeps the old wording when the page opens on another item through the hash.
  It is about as long as before, so it should still take two lines at 1280.
- **Not applied: a stronger opening (T60).** The spec asked for the most-watched 2026 talk, and the review
  says the opening is honest with the new caveat. With the caveat, T710 now shows the page's main limit in
  the first screen, which is worth more than a better-looking first match. T60 is the first bridge.
- **Not applied: replace N623 on the shelf.** With the new "share no word" caveat the card explains itself,
  and "the story with the most points" is a simpler rule to state than "the most-pointed story that shares
  words with half its neighbours".

### Kept as the review asked

The data, the method (bars relative to the list's closest, raw cosine only in the tooltip), the
common-neighbour rule, the combobox, the trail and hash routing, the one motion, the tokens and the foot are
unchanged except for the sentences above. No shared-helper workaround needed removing: the page already
passed `style` and `dataset` objects to `Atlas.el` and never passed null to `Atlas.tip.show`.

### First screen at 1280 x 900, estimated from the CSS

The legend gains "Similar wording, not agreement." but should stay on one line (about 1,150 of 1,240 px).
The caveat adds about three lines (60 px) to the middle card, above the chips, so it sits at about 760 to
820 px, inside the first screen. The chips and the note below it move to about 830 to 880 px. Rows on the
two sides do not move.

### Verify script

`scripts/verify/verify_05.py` changed only to follow these fixes, noted at its top: the hard-wired FAIL
for the old stop-word sentence became checks of the new one (the old claim is gone; the group sizes, the
most common domain stop word with its item count and the example words are recounted from raw), and new
checks recount `meta.shelf_year`, `meta.talk_first` and `meta.example.word`. Every other check and
expected value is the critic's.

