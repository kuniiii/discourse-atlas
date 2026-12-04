# The nine: selection from the judge panel

30 Nov 2026. Three judges (reader, data truth, design range) scored the 20 directions in `directions.md`
and each picked nine. This file is the final choice. The page names here are the page titles
(`site/DESIGN.md` points builders to them). Build order follows `nn`; 01 is the pilot.

## The nine

| nn | Title | From | Question | Form | Main interaction | Inspiration |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | Two Vocabularies | D01 | Which words belong to builders, which to researchers, and which do both sides use? | Word scatter drawn in type: share of talk titles vs share of paper titles, log scales, an "absent on this side" floor band, an equal-share diagonal | Swap the pair of sides; click a word for its titles in context, linked | [PAIR fill-in-the-blank](https://pair.withgoogle.com/explorables/fill-in-the-blank/), [Parallel Tag Clouds](https://vialab.ca/research/parallel-tag-clouds), [When Women Make Headlines](https://pudding.cool/2022/02/women-in-headlines/) |
| 02 | Rising, Honestly | D04 | Which themes really gained or lost share from 2025 to 2026, measured like for like, and how often does the model's "rising" label hold? | Slope charts per lens with interval caps, colour only where the test says so; claim cards with the model's label next to the code's verdict | Switch the comparison; "show the trap" toggle redraws it the naive way, with the reason inside the plot | [ETO Map of Science](https://sciencemap.eto.tech/), [State of Neuroscience](https://truth-and-beauty.net/projects/state-of-neuroscience), [State of AI predictions](https://www.stateof.ai/predictions), [Data Stories 134](https://archive.datastori.es/episode/134) |
| 03 | Who Carries What | D06 | Which conference, venue or news source carries which conversation, and what does each over-represent? | Elastic lists: five facet columns whose rows are bars, glowing where a value is over-represented | Faceted filtering: every column re-counts on each click; items listed below | [Elastic Lists](https://moritz.stefaner.eu/projects/elastic-lists/), [Every Line in Hamilton](https://www.datasketch.es/project/an-interactive-visualization-of-every-line-in-hamilton), [SurVis](https://github.com/fabian-beck/survis), [Simon Willison's tags](https://simonwillison.net/search/?tag=llms) |
| 04 | Read This First | D11 | On one conversation, what should I read or watch first, and why does each item rank where it does? | Reading list: four role picks, then a ranked list with a small glyph per signal | Re-weighting sliders re-sort the list, so the ranking reads as a stance | [OECD Better Life Index](https://truth-and-beauty.net/projects/oecd-better-life-index), [PaperQuest](https://www.cs.ubc.ca/group/infovis/software/PaperQuest), [CiteSee](https://openreader.semanticscholar.org/CiteSee), [Arena leaderboard (archived)](https://web.archive.org/web/20261128221859/https://arena.ai/leaderboard) |
| 05 | Ask the Other Side | D09 | I know this talk, paper or story: what on the other two sides uses similar words? | Three columns: the picked item in the middle, its nearest items from each other lens either side, with similarity bars and shared words | Search and query by example; click a neighbour to re-centre | [vitaLITy](https://vitality-vis.github.io/), [KeyVis](http://keyvis.org/help.php), [Connected Papers](https://www.connectedpapers.com/), [Notabilia](https://truth-and-beauty.net/projects/notabilia) |
| 06 | The Field by Meaning | D08 | What is in this corpus, laid out by meaning, and what sits near what? | Map by meaning of 4,861 items in lens colours, labels that change with zoom, a strip of small per-source maps | Semantic zoom and pan; drag a box to summarise it, linked to the per-source strip | [WizMap](https://github.com/poloclub/wizmap), [Activation Atlas](https://distill.pub/2019/activation-atlas/), [NeurIPS 2024 posters](https://neurips2024.vizhub.ai/), [Visual Funding Portfolios](https://truth-and-beauty.net/projects/visual-funding-portfolios) |
| 07 | Reading With Receipts | D16 | How did the field move in the model's own words, and which of its claims does the data back? | Scrolling essay with live item mentions, margin checks and a sticky evidence panel | Guided scroll: the panel follows the paragraph in view | [AI 2027](https://ai-2027.com/), [Embark](https://www.inkandswitch.com/embark/), [Synergi](https://openreader.semanticscholar.org/Synergi), [Explorable Explanations](https://worrydream.com/ExplorableExplanations/) |
| 08 | Every Event in Words | D15 | Event by event, which words did each AI Engineer conference, venue-year and news month use more than the rest of its lens? | Typographic spine: down the page by date, each event's most distinctive title words set large, one column per lens | Scroll the spine; click a word for its share in every event and its titles in context | [The Language of Science](https://truth-and-beauty.net/projects/sciam-175-word-trends), [Simon Willison: The year in LLMs](https://simonwillison.net/2025/Dec/31/the-year-in-llms/), [Word Tree](https://www.jasondavies.com/wordtree/) |
| 09 | News Week by Week | D13 | Week by week, which conversations did the news carry, and did any of them jump beyond what chance gives? | One row per conversation, 13 weekly columns of Hacker News dots, a noise band behind; the sorted week set apart at the right edge | Scrub a week cursor; the side list shows that week's top stories per row | [Waves of Interest](https://truth-and-beauty.net/projects/waves-of-interest), [ThemeRiver](https://www.pnnl.gov/publications/themeriver-visualizing-thematic-changes-document-collections), [30 Years of American Anxieties](https://pudding.cool/2018/11/dearabby/) |

## Why this set

- **Nine questions:** words by side, what really rose, where a conversation is carried, what to read first, what
  on the other side matches one item, whether the model's reading holds, what is in here, what each event
  added, and what the news did week by week.
- **Nine interactions:** swap with keyword in context, compare toggle with a trap, faceted filtering,
  re-weighting, query by example, semantic zoom with a box summary, guided scroll, a spine with a word panel,
  and a week scrub.
- **Nine forms:** typographic scatter, slope charts with claim cards, elastic lists, a glyph-ranked list,
  neighbour columns, a map by meaning, an essay with sticky evidence, a typographic date spine, and weekly
  dot rows with a noise band.
- **Agreement first.** D01, D04, D06 and D11 were picked by all three judges, and D09 by two. They form the
  core. D16 and D13 were each picked by two judges. D15 is the highest-scoring direction left (20.5); the
  reader picked it, and the design judge named it as first alternate.
- **D08 is the one-judge pick.** It is here because an atlas needs one map of everything, and it is the only
  page with semantic zoom. The design judge called it generic, so it takes the per-source small maps from
  D07 and the real titles from D19.
- **D13 stays, reframed.** Two judges picked it for its steady series and its week scrub, the only time scrub
  in the set. The truth check showed its "spikes" are mostly noise. So the page now leads with that honest
  result and takes D12's sorted week as its timely hook.
- **D14 is not one of the nine but is not lost.** Reader and design both said it belongs in the site's
  "about the data" intro, and that is where it goes.
- **Code checks the model.** Three pages need no model grouping (01, 05, 08), so they can check the six that
  use it. Seven pages use all three lenses. D13 is news only and D04 has no news, on purpose.
- **Two pairs are near on purpose.**
  - 01 and 08 both use title words. 01 is about sides, 08 about events, and they share the
    keyword-in-context component.
  - 03 and 08 both touch "where". 03 counts through the model's currents; 08 uses words found by code and is
    about time.

## Pilot: 01 Two Vocabularies

Reader and design chose it as pilot and it has the top total (26 of 30). It answers the site's core question in
five seconds ("agent" in 33.5% of talk titles vs 12.3% of paper titles; "design" 8.2% of paper titles, under 1% of
talk titles). Every mark is readable evidence, and word, then titles, then source takes two clicks. It sets the bar
for typographic craft and for the drill-down that 04, 05 and 08 reuse.

**Revise if** the scatter is still dominated by genre words after the printed stop list, or the shared diagonal is
too sparse to read. Then 02 Rising, Honestly becomes the pilot. It was the truth judge's pilot and sets the
statistical rules: denominators, intervals, venue papers only, arXiv off by default, and the model's label next
to the code's verdict. Those rules apply to all nine whichever page goes first.

## Build notes, short

The full notes per page are in the run's structured selection. The points a builder must not miss:

- **01 Two Vocabularies.**
  - Use `TERMS_STOP` from `scripts/build_terms.py` and print it.
  - Do not use the `scripts/space.py` lists. Its DOMAIN_STOP and GENRE_STOP drop "generative", "llm", "model",
    "evaluation", "exploring" and "user", which would erase the page's own headline words. The truth judge
    found this and it was confirmed in the scripts.
  - Write shares as document shares with n, in plain words ("1 in 3 talk titles").
  - Grey out genre words and label them; never drop them silently.
  - Explain the floor band on the chart.
- **02 Rising, Honestly.**
  - Denominators: talks 392 / 967, venue papers 594 / 1,002, World's Fair 304 / 544.
  - Print the multiple-testing note: 39 tests give about 2 false positives.
  - The trap view is off by default and carries its warning inside the plot.
  - Clicking a line gives the full item list of both years.
  - Claim cards take D02's dots, with a hatched "not grouped here" stub and never a zero.
- **03 Who Carries What.**
  - Light a default selection on load (C&C, so "Whose voice survives co-creation?" glows at 48 of 72).
  - Compute lift within the lens only, with n, and no glow under 10 items.
  - Print that a research venue-year is one proceedings date.
  - Selecting a current splits the items into builders and researchers columns (from D02).
- **04 Read This First.**
  - Rank by percentile within group, with ties as mid-ranks (from D18).
  - Show a dotted petal where there is no count, and say that cites mostly measure age.
  - If the petals need a legend hunt, replace them with labelled mini bars.
- **05 Ask the Other Side.**
  - Write "similar wording" on every list.
  - Say plainly when an item has no neighbours (74 items).
  - The first screen comes with a talk already picked.
  - Graft from D03: a "bridges" list of the strongest mutual talk and paper pairs as starting points. Do not
    draw bridge density as "open water". In this step's check, 53% to 82% of talks in each two-lens current
    have a mutual paper, and the spread follows the talk-to-paper ratio.
- **06 The Field by Meaning.**
  - Lead with what is where, not with where colours mix. Lenses mix at about half to three quarters of
    random (`layout.json` check), and a one-colour region can be a difference in kind of text, not in interest.
  - Say on the page that the axes mean nothing.
  - The labels decide the page. If they fail at 1280, use D19's named mosaic instead.
- **07 Reading With Receipts.**
  - Receipts must be prominent: 125 cited ids, all of which exist.
  - Margin checks wherever the prose repeats raw counts (for example, 81 of the "90 papers" are arXiv).
  - Mark the opening "reading" paragraph as having no receipts in the text.
  - Link to 02 for slopes instead of redrawing them.
- **08 Every Event in Words.**
  - Weighted log-odds within lens, z >= 1.96 and at least 3 titles, with n and z printed.
  - Show thin events as thin: CODE 2025 gives 0 words, CODE 2026 2, Summit NY 2025 4, C&C 2025 1.
  - Move organisation names (deepmind, google) out of the words into a marked names line.
  - Say that the order mixes time and venue.
- **09 News Week by Week.**
  - The truth check is the frame. Of 130 week-by-row cells, only 1 leaves a p<0.01 band: "100x faster",
    week of 2 Nov 2026, with 12 stories against 3.4 expected, where chance gives 1.3. At a 95% band, 3 cells
    sit high and 3 low, about what chance gives.
  - Label only cells outside the band.
  - Grey out the one-day last week.
  - The sorted week (from D12) sits set apart at the right edge, with the 25 of 77 agreement printed.

## The judges' scores

R = reader, T = data truth, D = design range. Picked = which judges put it in their nine (P = their pilot).

| ID | Direction | R | T | D | Total | Picked | Outcome |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D01 | Two vocabularies | 9 | 8 | 9 | 26 | R (P), T, D (P) | 01, pilot |
| D04 | Rising, honestly | 8 | 9 | 8 | 25 | R, T (P), D | 02 |
| D06 | Elastic venues | 7 | 8 | 8 | 23 | R, T, D | 03 |
| D11 | Read this first | 8 | 7 | 8 | 23 | R, T, D | 04 |
| D09 | Ask the other side | 8 | 8 | 6.5 | 22.5 | R, T | 05 |
| D15 | Word of each event | 7 | 6 | 7.5 | 20.5 | R | 08 |
| D14 | The shape of the archive | 5 | 8 | 7 | 20 | T | site intro |
| D16 | The model's reading, with receipts | 6 | 7 | 7 | 20 | T, D | 07 |
| D19 | The whole collection, generously | 6 | 7 | 6.5 | 19.5 | T | grafted into 06 |
| D12 | This week, filed | 6 | 7 | 6 | 19 | T | grafted into 09 |
| D02 | The gap, row by row | 7 | 6 | 5 | 18 | R | grafted into 02, 03, 07 |
| D08 | The field by meaning | 7 | 6 | 5 | 18 | R | 06 |
| D13 | News pulse | 7 | 4 | 7 | 18 | R, D | 09, reframed |
| D17 | Who is on stage | 5 | 6 | 7 | 18 | D | rejected |
| D03 | Bridges and open water | 6 | 4 | 7 | 17 | D | grafted into 05 |
| D07 | Petri dishes | 5 | 5 | 7 | 17 | D | grafted into 06 |
| D05 | Label against evidence | 4 | 5 | 6 | 15 | | rejected |
| D18 | Watched against cited | 5 | 5 | 5 | 15 | | grafted into 04 |
| D20 | Guess the side | 5 | 5 | 4.5 | 14.5 | | grafted into 01 |
| D10 | Make your own current | 4 | 4 | 5.5 | 13.5 | | rejected |

## Rejected, one line each

- **D02 The gap, row by row:** closest to the existing currents scatter, its year toggle repeats D04, and its gap
  is partly made by how many themes the model put in each lens. Its dots go into 02 and 07, and its two item
  columns into 03.
- **D03 Bridges and open water:** the one bold metaphor, but its claim fails the check. Open water is mostly a
  size artefact (53% to 82% of talks in every two-lens current have a mutual paper). Its bridges become the
  starting list in 05.
- **D05 Label against evidence:** a 59-column matrix with 60 to 90 rows is a tool for vis researchers, not a
  30-second read, and the check is partly circular.
- **D07 Petri dishes:** a strong form, but lenses mix weakly on the lens-centred map, small sources make spotty
  dishes, and it asks 03's question. Its per-source dishes become 06's linked strip.
- **D10 Make your own current:** asks for work before it teaches anything, needs same-lens neighbours the data
  lacks, and rests on one example pile.
- **D12 This week, filed:** timely, but it rests on a separate model pass that agrees with the theme route for only
  25 of 77 items, and its interaction is thin. Its sorted week and candidate currents become 09's right edge.
- **D14 The shape of the archive:** the most sampling-honest picture, but it answers the method question. It
  becomes the site's "about the data" intro.
- **D17 Who is on stage:** the only "who" view, but it covers talks only, the byline parse is partial (Summit NY
  62%), and stage time is not influence. Speakers and orgs show in 04's rows and 08's names line.
- **D18 Watched against cited:** zero-heavy cite groups make top-tenth cuts coarse, and World's Fair 2025 has no
  views. Its percentile rules go into 04.
- **D19 The whole collection, generously:** asks 06's question in a form that risks a generic treemap. Its real
  titles and "not grouped" naming go into 06, and it is the fallback if 06's labels fail.
- **D20 Guess the side:** one question per screen fails "overview first" and it is a thinner D01. Its
  plain-words phrasing goes into 01's hover.

## Checks run in this step

- The stop lists in `scripts/space.py` and `scripts/build_terms.py` were read: the truth judge's D01 finding holds.
- News bands, recomputed from `data/derived/items.json` (HN, 13 full weeks from 31 Aug 2026, 10 rows): 1 cell
  above a one-sided p<0.01 band; 3 above and 3 below a two-sided 95% band, against about 6.5 by chance.
- Bridge density, from `data/derived/neighbors.json`: 2,385 mutual talk-paper pairs. In each of the 8 currents with
  both talk and research items, 53% to 82% of the talks have a mutual paper. The spread follows how many talks and
  papers a current holds.
- Script: `/tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/scratchpad/sel_check.py` (scratchpad, not kept in the project).
