# 08 Every Event in Words

## Question

Event by event, which words did each AI Engineer conference, HCI venue and news month use more than the rest of its
kind?

## What the page is

A typographic date spine. Down the page run four half-year bands (2025 Jan to Jun ... 2026 Jul to Dec); across, one
column per kind of event: talks (7 AI Engineer conferences), research (13 venue-years: CHI, PACM HCI, UIST, DIS, IUI,
C&C per year, plus arXiv cs.HC) and news (3 months). Each event is a block: its name, size and date, then the five
title words that stand out most against the other events of its kind, set large in Bricolage Grotesque (the first
larger), each with its count of titles and its z printed beside it on a lens-coloured rule. Below: how many terms stand
out against how many shuffled titles give ("15 stand out, about 3 by chance"), a "could be chance" tag where the count
is no higher than 95 in 100 shuffles give, and a "N more" toggle that opens the rest (genre words in grey italics).
Talk blocks carry a names line: words that name a company or speaker rather than a topic ("Names in titles") and the
byline organisations with 2 or more talks ("Most on stage").

Click any word (or press Enter on it) and the panel on the right shows its share at every event of that kind as bars
(share, titles of the event, z; solid when it stands out there), and the titles that use it at the clicked event, with
the word marked in context and each title linked to its source. Click any bar to read that event's titles instead.
The chosen word is highlighted wherever it stands out in its column; the same word standing out in another column is
underlined. The page opens on "mcp" at World's Fair 2025 (computed: the talk word set large at the most conferences),
so the panel is full on load.

## Inspired by

- [The Language of Science (Moritz Stefaner for Scientific American)](https://truth-and-beauty.net/projects/sciam-175-word-trends):
  the word of each period as a spine you scroll, measured as a share of the text, not a raw count.
- [Simon Willison: The year in LLMs](https://simonwillison.net/2025/Dec/31/the-year-in-llms/): one headline per stretch
  of time, each linking back to the dated posts behind it.
- [Word Tree (Wattenberg and Viégas; Jason Davies' version)](https://www.jasondavies.com/wordtree/): words shown inside
  the titles they come from, so every word is readable evidence (the keyword-in-context lists).

## What was computed, and how

`build.py` (project venv; about 8 s) reads `data/derived/items.json`, cross-checks counts against `data/*.jsonl`,
`data/derived/terms.json` and `data/derived/profile.json`, and writes `data.json` (0.89 MB).

- Text: titles only, as in `scripts/build_terms.py` (`feature_title`, `preprocess`, `TOKEN_PATTERN`, `TERMS_STOP` and
  `log_odds` are imported). Counted: 1,319 talk titles, 2,553 paper titles, 820 news titles (731 Hacker News,
  89 newsletter). Left out: 137 Bluesky posts (no title), 20 untitled talks, the 20 multi-talk recordings (their
  titles list tracks or companies; same pattern as `scripts/profile.py`, count asserted against `profile.json`), and the
  38 arXiv preprints whose title is also a venue paper (counted once, as the venue paper; the profile's trap list).
- Events: talks by conference, with the online streams folded into their conference (all 10 online-stream items turn
  out to be untitled or recordings, so nothing is added); research by venue and year, arXiv as one event; news by
  month, the one item of 31 Aug 2026 in September. Each event is placed at the month of its middle (median) title.
- Terms: words, and runs of two or three words adjacent in a title with only white space between (no stop word, no
  punctuation). Plurals fold onto the singular with proposal 01's rule and `KEEP_S` list; genre words are 01's
  (`GENRE_FRAMES` + `GENRE_BY_HAND`, 24 words). Both are imported from `proposals/01-two-vocabularies/build.py`, so the
  two pages count the same way. A term counts once per title.
- Stands out: weighted log-odds with an informative Dirichlet prior (Monroe, Colaresi and Quinn 2008), the event
  against the other events of its kind, prior = 0.1 x that kind's counts (as `terms.json` does per period).
  z >= 1.96 and at least 3 of the event's titles.
- Longer terms win: a term is dropped when a longer standing-out term of the same event contains it and covers at least
  two thirds of its titles ("forward", "deployed", "forward deployed" and "deployed engineering" become "forward deployed
  engineering"; "large", "large language" become "large language models").
- Names (talks only): a word moves to the names line when the byline parse names it as an organisation at least as often
  as titles use it (and at least 3 times), or when it sits after the last dash in at least half of the talk titles that
  hold it. Result: deepmind (Europe 2026, 3 titles, z 2.05) and swyx (NYC 2026, 3, z 2.07). In news, company names are
  the subject of the headline (openai, google, gemini), so the rule does not apply there.
- Chance: event labels are shuffled within each kind 200 times (seed 8, sizes kept) and the whole pipeline (bar, longer
  terms) is run on each shuffle. The page prints the mean; "could be chance" marks events whose count is not above the
  95th percentile (`meta.chance_pct`). The build asserts that this gives the same 23 flags as the plain reading the foot
  uses, "at least 5 in 100 shuffles give as many terms or more" (closest case: PACM HCI 2026, 5.5 in 100).
- z: written as `z` (2 decimals, for checks) and `z1` (rounded once from the unrounded value: what the page prints),
  plus a flag `s` per term and event (stands out there), so the page never re-derives the bar. The build asserts
  that every printed z equals the unrounded z formatted to one decimal.
- Large words: the first 5 non-genre, non-name terms by z. The rest open behind "N more".
- Byline organisations: the `org` field of `items.json`, split on " / ", counted per conference; those with
  `meta.org_min` (2) or more talks, top 4. Spellings are not merged. The page calls this the speaker line.
- Items: every counted title (4,692), with id, kind, title, url, date, source, signal (views, cites or HN points) and its
  event, sorted for the lists (talks most viewed first; venue papers most cited first; arXiv newest first; HN by points,
  then newsletters newest first). Each event carries `post`, all its titles in list order, which its name opens. The
  build asserts that every term's postings split by event equal its per-event counts, that every count a block prints
  equals the term's count there, and that each event's list holds each of its titles once.
- Per event, `left` says why the source holds more items than the event counts (recordings, talks with no title, arXiv
  copies of venue papers, Bluesky posts with no title); the build asserts `n + left = n_source`. `days` counts the days
  from the first to the last date, both included (arXiv: 118).

The page's script computes only formatting and shares from these counts (share, rest of the kind, "1 by chance"), and
the news source mix sentence from `ev.hn` and the sources of the items a word opens.

### The result (all from `data.json`; z as the page prints it, rounded once)

| Event | Kind | Titles | Stand out | By chance (mean, 95th) | Large words (titles, z) |
| --- | --- | --- | --- | --- | --- |
| Summit NY 2025 | talks | 67 | 3 (could be chance) | 1.0, 3 | genai (4, 3.0), work (6, 2.2), enterprise (5, 2.0) |
| World's Fair 2025 | talks | 296 | 15 | 3.2, 7 | evaluation (10, 3.2), mcp (20, 3.1), rag (11, 2.9), graphrag (6, 2.7), reasoning (6, 2.5) |
| CODE 2025 | talks | 17 | 0 | 0.1, 1 | too few titles |
| NYC 2026 | talks | 159 | 16 | 3.6, 7 | days (7, 3.4), bank (6, 3.4), cost (5, 3.0), financial (4, 2.7), cut (4, 2.6) |
| Europe 2026 | talks | 190 | 10 | 4.3, 8 | mcp (14, 2.7), openclaw (4, 2.6), running (4, 2.6), hours (3, 2.2), context (11, 2.1) |
| World's Fair 2026 | talks | 539 | 9 | 1.8, 4 | harness (16, 2.8), layer (11, 2.6), engine (10, 2.5), forward deployed engineering (9, 2.5), memory (12, 2.4) |
| CODE 2026 | talks | 51 | 3 | 0.6, 2 | free (3, 3.0), merge (3, 2.9), software factory (4, 2.7) |
| IUI 2025 | papers | 59 | 2 (could be chance) | 0.6, 2 | intelligent (5, 2.7), engagement (4, 2.0) |
| CHI 2025 | papers | 292 | 29 | 12.3, 19 | different (5, 3.0), llm-powered (12, 2.9), smartphone (5, 2.8), large language models (26, 2.5), integrating (6, 2.4) |
| C&C 2025 | papers | 26 | 1 (could be chance) | 0.1, 1 | creative (6, 2.2) |
| DIS 2025 | papers | 54 | 2 (could be chance) | 0.6, 2 | material (4, 2.9), awareness (3, 2.1) |
| UIST 2025 | papers | 47 | 1 (could be chance) | 0.4, 2 | augmented reality (3, 2.3) |
| PACM HCI 2025 | papers | 116 | 12 | 2.8, 6 | chatgpt (7, 3.3), misinformation (4, 3.3), large language models (17, 2.7), discussions (4, 2.5), social (12, 2.3) |
| IUI 2026 | papers | 110 | 8 | 2.6, 6 | user interfaces (5, 3.0), recommender (3, 2.9), summarization (3, 2.7), visible (3, 2.5), interfaces (12, 2.5) |
| CHI 2026 | papers | 499 | 33 | 17.4, 24 | privacy (18, 3.8), perceptions (23, 3.3), blind (12, 3.2), role (15, 2.8), user perceptions (7, 2.8) |
| DIS 2026 | papers | 115 | 13 | 2.9, 6 | design (31, 4.2), fiction (5, 3.5), design fiction (3, 2.8), co-designing (5, 2.8), embodied (8, 2.8) |
| C&C 2026 | papers | 46 | 3 | 0.4, 2 | creative (12, 4.1), artists (3, 2.6), material (3, 2.2) |
| PACM HCI 2026 | papers | 83 | 4 (could be chance) | 1.3, 4 | teammate (3, 2.4), adaptation (3, 2.1), detection (3, 2.0), communities (5, 2.0) |
| arXiv cs.HC | papers | 957 | 37 | 8.5, 13 | agentic (53, 6.0), benchmark (24, 4.3), measuring (21, 4.1), agents (154, 4.0), evidence (24, 3.9) |
| UIST 2026 | papers | 149 | 16 | 4.6, 8 | steering (7, 3.6), physical (8, 3.2), guidance (8, 3.2), augmentation (4, 2.9), interactive (17, 2.8) |
| September 2026 | news | 283 | 3 (could be chance) | 1.6, 4 | gpt-6 astra (9, 2.9), openai (29, 2.7), openai agents (5, 2.1) |
| October 2026 | news | 244 | 0 | 1.4, 4 | none |
| November 2026 | news | 293 | 3 (could be chance) | 1.1, 4 | gemini (16, 2.6), datasette-charts (6, 2.1), google (11, 2.0) |

The judges' truth check holds: World's Fair 2025 evaluation, mcp, rag, graphrag; World's Fair 2026 harness; CHI 2026
privacy, blind. "skill" at World's Fair 2026 sits just under the bar (15 titles, z 1.90) once the 20 recordings are left
out of the counts; the page names it as a near miss. The build_notes counts for thin events differ a little from mine
(CODE 2026 3 not 2, Summit NY 3 not 4) because my terms include phrases, plurals fold, and recordings are left out.

## What it cannot show

- What a talk said: titles only.
- Time apart from venue: a venue-year is one proceedings date, so the order mixes time with which venue met when. PACM
  HCI is a journal (issues 10 Jan to 16 Oct 2025, 31 Mar to 20 Nov 2026); arXiv covers 2 Aug to 27 Nov 2026 only, and
  its words mix that stretch with the preprint genre (agentic, benchmark, measuring, evidence).
- Change inside an event, or a trend within a year.
- Which single word is real. CHI 2026 has 33 standing-out terms where shuffled titles give about 17. The count against
  chance is the honest unit; the page says to trust the highest z first.
- Small events: under 30 titles one title moves a share by more than 3 points: CODE 2025 (17 titles), C&C 2025 (26).
- Where the news comes from: newsletters are 1 in 5 November titles (59 of 293) against about 1 in 18 in September and
  October (30 of 527), so November's words partly follow that mix (datasette-charts is 6 Simon Willison posts).
- Links between lenses beyond a shared word (the underline echo).
- Synonyms and variants: evals vs evaluation; "llm-gemini" (a plugin name) counts apart from "gemini" (the tokenizer
  keeps hyphenated words whole, as in 01).

## Decisions and why

- **Half-year bands, not month rows.** The spec's spine first went in as one row per month (17 rows). That made the
  spine about 3,300 px tall at 1280 with most cells empty, and the first screen showed only three 2025 events, not the
  default word. The data profile says half-years are the finest grain that holds together, so the spine is four
  half-year bands; inside a band each column keeps date order and every block prints its date. At 1280 the first band
  (Summit NY 2025, World's Fair 2025, IUI 2025, CHI 2025, most of C&C 2025) sits on the first screen by my estimate.
- **Weighted columns** (talks 1, research 1.3, news 0.8): research words are longest ("large language models", "user
  perceptions"); news has three short-worded blocks.
- **Phrases, not only words.** Unigrams alone printed "forward" and "deployed" as two words, and "large" and
  "language" for CHI 2025. Runs of up to three adjacent words plus the two-thirds cover rule make the blocks readable.
  The KWIC component already marks multi-word forms.
- **Chance as a first-class number.** The shuffle test was not in the spec. It is the clearest honesty gain on the
  page: the news months, Summit NY 2025, PACM HCI 2026 and four small 2025 venue-years print no more terms than
  shuffled titles give, and their words are set lighter with a "could be chance" tag. Without it, CHI's 33 words would
  read as 33 findings.
- **Recordings left out.** The 20 multi-talk recordings carry track names (World's Fair 2025 "GraphRAG", "Evals",
  "Retrieval + Search") or lists of companies. They repeat talks that are in the data one by one, so counting them would
  double count and would plant company names.
- **arXiv copies of venue papers dropped** (38), per the profile's trap list; the venue copy stays.
- **Names line.** Judges asked to move organisation names out of the words. The rule is computed (bylines and byline
  tails), the moved words stay clickable on the names line, and "Most on stage" adds the byline organisations (a light
  graft of D17), each clickable to its talks with their shares across conferences.
- **Genre words** are never set large: same list as 01 so the two pages agree. The 7 that stand out (in 5 events) go to
  the end of that event's other words, in grey italics. DIS 2026 "designing" (18 titles, z 3.3) would otherwise rank
  third; PACM HCI 2025 "exploring" and CHI 2026 "understanding" also move.
- **Default selection** is computed: the talk word set large at the most conferences (mcp: World's Fair 2025 and Europe
  2026), opened at the event where its z is highest.
- **No canvas or SVG.** Everything is HTML with token colours, so the theme changes with no redraw and no listener.
- **Keyboard.** The spine is one tab stop with a roving focus: Left and Right move word to word, Up and Down move to
  the next event in the same column, Enter opens, Home and End jump. Bars are buttons; list titles are links.

## How it was checked (builders had no browser because of the box's memory guard; the lead checked the page in a real browser at 1280 through a contact sheet)

- `build.py` asserts: item counts per lens against the three `.jsonl` files; titled counts against `terms.json`
  (1,339 / 2,591 / 820); recordings against `profile.json` (20); 38 arXiv duplicates; every shown count equals its
  term's postings at that event; every item's event index is right. Two runs give the same `data.json` (md5 equal).
- Node, pure code and the copied KWIC against the real `data.json` (scratchpad `p08/pure_test.js`): bands place all 23
  events once and in date order; for all 227 terms at all 2,424 term-event pairs the list length equals the count; all
  5,565 title-word pairs get a mark; every printed word passes the bar; no genre word or name is set large.
- linkedom (a DOM without layout) with small stubs: the assembled page loads with no error and `atlasSelfTest` passes:
  rest state (23 blocks, 80 large words, mcp open with 20 titles, all marked and linked), click a research word (13
  bars, list of 53 marked and linked), click another bar, show more, open and close a block's other words, ArrowRight
  then Enter then ArrowDown, click a byline company; then it restores the start state.
- An independent regex recount of 7 shown numbers (mcp, harness, forward deployed engineering, privacy, agentic,
  gpt-6 astra, gemini) matches, except gemini 16 vs 18: the two extra are "llm-gemini" plugin titles, which the
  tokenizer rightly keeps as one word.
- A height estimate in node with conservative glyph widths at 1280 (spine 872 px, columns 248 / 323 / 199): bands
  about 490, 490, 810 and 700 px; the first band starts near y = 445.
- Lint passes (it warns that 24 source titles carry an em dash; those are the sources' own titles).

## Known weaknesses

- Not seen in a real browser. Heights and wraps above are estimates; the label of the panel bars may still truncate
  with an ellipsis on a narrower panel (the full name is in the title attribute and the tooltip).
- z grows with event size, so big events (arXiv, CHI) rank by z differently from small ones. Ranks are within an event
  only; the page compares counts against chance, not z across events.
- Generic words pass at large venues (CHI 2025 "different", "integrating"; NYC 2026 "days", "cut"). They are what the
  method finds; the titles in context show why.
- The prior (0.1 x counts of the kind) follows `terms.json`; a stronger prior would print fewer words everywhere.
- Speaker parse misses (Summit NY 2025 bylines are often missing) make "Most on stage" thin for that event.
- 2025-H2 has one talk event (CODE 2025, online, 17 talks): the talks column is nearly empty there, as the data is.
- The news column is empty for three of four bands; one note says news covers 31 Aug to 30 Nov 2026 only.

## Requests for the shared system

1. Move 01's `fold` (plural rule with `KEEP_S`) and genre lists into `scripts/` (for example `scripts/words.py`). This
   page imports them from `proposals/01-two-vocabularies/build.py`, which couples two proposals.
2. Move `Kwic` and its CSS into `atlas.js` / `atlas.css` (01's request 1). This page carries an exact copy.
3. Put the `EVENT_RECORDING` pattern in `scripts/common.py`: `scripts/profile.py` runs on import, so this page copies it.
4. `Atlas.itemRow` could accept the event label as `opts.extra` in a standard place; `opts.titleNodes` (01's request 2)
   would also remove the KWIC link rewrite.
5. The scratchpad is shared by all builders in this session: another builder's `pure_test.js` sat at the same path as
   mine. Builders should use a subfolder per proposal (this one used `scratchpad/p08/`).

## Review and fixes

The review (`review.md`, verdict "fix") found the method sound. These changes answer it. After them,
`scripts/verify/verify_08.py` compares 37,567 numbers and fields with 0 mismatches (`verify.txt`), the build gives the
same `data.json` twice (md5 equal), lint passes, and in a DOM without layout (linkedom) the page loads with no error
and `atlasSelfTest` passes all 7 steps. The page has not been seen in a real browser since these changes.

### Must-fix, all four done

1. **z rounded once.** `build.py` writes `z1` (Python `round(z, 1)`, no minus zero) and a pass flag `s` for every term
   and event; the page prints `z1` and reads "stands out there" from `s`. The build asserts that every printed z equals
   `f"{z:.1f}"` of the unrounded z. All 2,424 bar values now match; CODE 2026 "merge" prints 2.9, PACM HCI 2025 "large
   language models" 2.7, "agentic" at CHI 2026 -1.8. The event word triples keep their 2-decimal z: the page never
   prints them (it prints from `terms[].z1`), and the default-word rule sorts on them in the build.
2. **No numbers typed by hand.** The Chance paragraph prints the default event's own line ("15 stand out, about 3 by
   chance" at World's Fair 2025). `meta.chance_pct` (95) feeds `np.percentile` and the page. "September starts on"
   prints `EW.day` of the first news date (31 Aug 2026). `meta.org_min` (2) feeds the build filter and the page.
   "two thirds" and "half" come from `meta.cover_words` and `meta.name_tail_words`, which the build derives from
   `COVER` and `NAME_TAIL_SHARE` through a small fraction table; a threshold with no word there stops the build.
3. **The news source mix is shown.** Each news block has a line "266 Hacker News, 17 newsletters". The news column's
   first empty cell (on the first screen) and "What this cannot show" carry one computed sentence: "Newsletters are 1 in
   5 November news titles (59 of 293), against about 1 in 18 in September and October (30 of 527), so November's words
   partly follow that mix: datasette-charts is 6 Simon Willison posts." The month, the ratios and the words that come
   mostly from newsletters are all computed. The other November words come mostly from Hacker News (gemini 14 of 16,
   google 10 of 11), so the sentence names only datasette-charts.
4. **Counts say titles.** Every block reads "296 titles". Where the source holds more, the count's hover title, the
   block's aria-label and the event-name tooltip say why, from `ev.left`: "296 of 306 talks counted; left out: 8
   recordings of many talks and 2 talks with no title", "957 of 995 preprints counted; left out: 38 copies of venue
   papers", "293 of 430 items counted; left out: 137 Bluesky posts with no title".

### Should-fix

- Done, 1: "1 stands out" agrees. Blocks marked "could be chance" now print the count most shuffles stay under, in
  view: "1 stands out; shuffled titles give up to 1". Other blocks keep "15 stand out, about 3 by chance". The tag's
  title gives both numbers.
- Done, 2: the bars key is two short lines (the swatch pairs sit in `nowrap` spans; the bar rule, the grey italic note
  and "click a row" share the second), and the panel head, bar rows and bar box are tighter. By my estimate this wins
  back about 85 px, so the first one or two titles of mcp should show at 1280 x 900. Not seen in a browser.
- Done, 3: blocks at chance set no word at the top size (genai, intelligent, creative at C&C 2025 and the news words
  are now 18 px). Blocks under 30 titles carry an "under 30 titles" tag in their foot line.
- Done, 4: the foot says "Under 30 titles one title moves a share by more than 3 points: CODE 2025 (17), C&C 2025
  (26)", both numbers from meta.
- Done, 5: every event name is a button that opens all its titles in the panel, with no word marked; the panel then
  says how many titles, the dates, the news mix and why any were left out. `data.json` now holds every counted title
  (4,692, was 3,082), so it grew from 0.60 to 0.89 MB (artifact 0.97 MB). I made every name a button, not only the
  two blocks without words, so the blocks behave the same. The names join the roving keyboard focus; Arrow Down now
  lands on the next event's name. The self-test has a new step for this.
- Done, 6: the foot reads "marked “could be chance” when at least 5 in 100 shuffles give as many terms or more". This is
  a plain reading of the percentile rule, not the same formula; the build asserts they agree on all 23 events.
- Done, 7: under the legend: "Rows are half-years, not dates: a venue-year is one proceedings date, and arXiv covers
  only 118 days (2 Aug to 27 Nov 2026)." The day count is computed and counts both ends (the review's 117 is the gap).
- Done, 8: the research column head reads "12 venue-years and arXiv, 2,553 titles".
- Done, 9: "speaker line" replaces "byline parse" in tooltips, panel and foot; the eyebrow reads "A word in talk
  titles" (or "A name in", "A company in talk speaker lines").
- Done, 10: `aria-live` moved from the panel to a hidden status line that holds only the panel sentence; it stays
  silent on load.
- Done in part, 11: the bar name column is `minmax(6em, 9.8em)`, so it gives way before the z column on a phone. Not
  done: opening the panel under the clicked block on narrow screens. That changes the layout on phones, which we do not
  check; the page still scrolls the panel into view at 960 px and below.

### Not done, and why

- The optional news column on Hacker News titles alone (must-fix 3). It needs a second shuffle test and a switch, a
  new view rather than a fix. The mix line and sentence say what the reader needs.

### Shared helpers

`Atlas.tip.show` now skips null, so the bar tooltip lost its `.filter(Boolean)`. Tested in linkedom: hovering a bar of
a large event (whose small-event line is null) and of CODE 2025 gives the right lines and no "null" text. The page
already used `dataset` and `style` objects. The foot now links "01 Two Vocabularies" with `{{LINK_01}}`.

### Verify script

`scripts/verify/verify_08.py` changed only to follow these fixes (noted at its top): sections 9, 10 and 12 compare what
the page now prints (`z1`) and the flag `s` instead of the 2-decimal z; a new section 14 checks the numbers the fixes
added (source mix, left-out counts per event, arXiv days, each event's full list, the plain reading of the chance rule,
and the new meta values). No check was loosened.
