# Design directions for the AI canon atlas

Twenty candidate directions for interactive views of the corpus, written on 30 Nov 2026 for the judge panel that picks nine.

| Id | Title | The question it answers | Form | Main interaction |
| --- | --- | --- | --- | --- |
| D01 | Two vocabularies | Which words belong to builders, which to researchers, and which do they share? | Two-sided word scatter: the words are the marks | Swap the pair of sides; click a word for its titles in context |
| D02 | The gap, row by row | For each conversation, how far apart are builders and researchers, and did the gap move from 2025 to 2026? | Dot plot per current, rows sorted by gap | Side-by-side compare with a 2025 / 2026 toggle; open a row for both sides' items |
| D03 | Bridges and open water | Where do builders and researchers already use the same words, item by item, and where is there open water? | Single metaphor: a river with builders on one bank, research on the other, bridges between | Walk along the river; click a bridge for the two items |
| D04 | Rising, honestly | What is really rising when you compare like with like, and how often is the model's "rising" true? | Slope chart 2025 to 2026 per lens, with the model's label beside the measured verdict | Switch the comparison; a "show the trap" toggle that adds arXiv and raw counts |
| D05 | Label against evidence | Do the model's theme names match the words in their items, and which themes share words across lenses? | Seriated term by theme matrix | Select a theme; a slider from "common here" to "only here" |
| D06 | Elastic venues | Which conference or venue carries which conversation? | Elastic facet lists (list as visualization) | Faceted filtering; over-represented values light up |
| D07 | Petri dishes | Which sources cover the same ground, and how widely does each range? | Small multiples: one meaning map repeated per source | Brush a region on one dish, see it in all |
| D08 | The field by meaning | What does the whole field look like, and where do the three lenses overlap? | Map by meaning of all items | Semantic zoom; drag a box to summarise what is inside |
| D09 | Ask the other side | I know this talk or story: which papers and posts use similar words? | Three ranked columns with a similarity trail | Search and query by example |
| D10 | Make your own current | Does my own grouping of the field match the model's? | A canvas of piles | Arranging by hand; the page suggests more items for each pile |
| D11 | Read this first | On one conversation, what should I read first, and why? | Ranked reading list with role picks and signal glyphs | Re-weight the signals; the list re-sorts |
| D12 | This week, filed | How does this week's news fit the larger currents, and what does not fit yet? | A dispatch board: one row per current, news chips in it, anchors beside | Filter by source family; hover a chip to see its anchors |
| D13 | News pulse | Which conversations spike in the news over 13 weeks, beyond chance? | Rows of weekly dot stacks (each dot a Hacker News story) with a noise band | Scrub a week cursor across all rows |
| D14 | The shape of the archive | When and where was each lens sampled, and what does that allow us to say? | Timeline histogram made of the items themselves | Zoom from stacks to readable cards; highlight a current as a share of each stack |
| D15 | Word of each event | What did each conference and venue-year say that the others did not? | Typographic spine of big words, one block per event | Scroll the spine; click a word for its curve and look-alike words |
| D16 | The model's reading, with receipts | How did the field move, in the model's words, and does each claim hold? | Scrolling essay with live citations and a sticky evidence panel | Guided scroll; hover a cited id for the item and its check |
| D17 | Who is on stage | Which organisations and speakers carry which conversation at AI Engineer? | Three tiers: organisations, talks, currents | Pivot on any organisation, talk or current |
| D18 | Watched against cited | Do the most-watched talks and the most-cited papers sit in the same conversations? | Split beeswarm per current: talks above, papers below, by rank in their group | Brush a rank range to read the titles |
| D19 | The whole collection, generously | What is in here at all? | Mosaic of the 59 themes, each tile cycling real titles | Browse; click a tile to slide out its items |
| D20 | Guess the side | Is my sense of who talks about what right? | A short run of question cards, then a summary dot plot | Guess first, then reveal |

## How the twenty spread

Coverage the brief asked for:

- **Typographic or list as visualization:** D01 (words as marks), D06 (elastic lists), D15 (word spine), D09 and D11 (lists as the view), D12 (board of chips).
- **Builders and researchers side by side:** D01, D02, D03, D18, D20. D09 does it for one item at a time.
- **This week's news:** D12 (the sorted week). D13 gives the 13 weeks around it.
- **What to read first:** D11. D09 and D16 are reading paths too.
- **Bold single metaphor:** D03 (the river).

The comparison point is the existing page "AI currents": a long text report with five stat tiles, one scatter of currents by industry share against research share, and one card of paragraphs per current. D02 and D16 sit closest to it. Each says what it adds.

Pairs that share one axis, so a judge does not pick both by accident:

| Pair | What they share | Where they differ |
| --- | --- | --- |
| D06 and D07 | Which venue carries what | Lists and filtering against small maps and brushing |
| D02 and D20 | The builder and researcher split | Reading a chart against guessing first; currents against words |
| D01 and D20 | Title words by lens | A full scatter against a few rounds of cards |
| D03 and D09 | Cross-lens neighbours from `neighbors.json` | Overview of all connections against a lookup for one item |
| D14 and D19 | "What is in here" | Time and sampling against topics |
| D04 and D16 | Checking the model's trajectory claims | A chart of all themes against the model's own prose |
| D15 and D16 | Guided reading down a page | Code-made words per event against model-written paragraphs |

## Rules every direction follows

These hold for all twenty, so the risk lines below only name what is special to each.

- **Shares, not counts, over time.** A share is items of a theme or current in lens L and period P, divided by all items of lens L in period P. Denominators per half-year: talks 375 / 17 / 914 / 53; research 421 / 173 / 754 / 1,243; news only 2026-H2 (957). Print n next to every share. Talks 2025-H2 (17 talks) and 2026-H2 (53) are one-conference samples and get a mark.
- **Like for like across years.** Talks: all talks, 392 in 2025 against 967 in 2026. Research: venue papers only, same six venues both years, 594 against 1,002. arXiv (995 preprints, last 120 days) is shown apart or switched off by default.
- **Grouped by a model.** Themes, currents, key items, the `trajectory` labels and the sorted week are Claude's work from 30 Nov 2026, checked by code for ids only. Every page says so where they appear. The trajectory labels are a reading, not a measurement.
- **Talks are titles only.** Say "talk titles mention", never "talks argue". Abstracts stop at 700 characters, so show a few lines and link out.
- **Popularity is ranked within its group.** Views within a conference, cites within a venue-year, HN points within Hacker News. Never put views, cites and points on one axis. Missing views (324 talks, 304 of them World's Fair 2025) and missing cites (all arXiv) are unknown, not zero.
- **News has its own clock.** It covers 2026-08-31 to 2026-11-30 and never shares the 2025 to 2026 axis. Hacker News alone is a steady weekly series (45 to 66 stories a week); Bluesky and most newsletters start on 16 Nov.
- **"Other" stays visible.** The three "Other" themes (talks 74, research 130, news 313) and R1728 (no theme) are greyed, kept in denominators and named. All 137 Bluesky posts sit in news "Other", so they never reach a theme or a current through the theme route.
- **Every mark leads to items, every item to its `url`.** Lens colours: talks `#2a78d6`, research `#eb6834`, news `#1baf7a`.

Files named below are in `data/` and `data/derived/` (described in `data/derived/README.md`). Every number quoted in this file comes from `research/data-profile.md` (made by `scripts/profile.py`) or from a quick check by code while writing this file, marked "quick check". The builders recompute all of them in their own `build.py`.

---

## D01 Two vocabularies

**Question.** Which words belong to builders, which to researchers, and which do both sides use? Where does the same idea go by two names?

**Form.** A two-sided word scatter, after PAIR's fill-in-the-blank chart. Each term is drawn as text, not a dot. x is the share of talk titles that contain the term, y the share of paper titles that contain it, both on log scales with a floor band for "absent on this side". A diagonal marks "same share on both sides", with plain captions in the corners ("builders' words", "researchers' words", "shared"). Text colour blends from blue to orange by the ratio.

**Interaction.** Swap the pair: talks against research, talks against news, news against research, or research venue papers against arXiv. Hover a word to light it and see both shares with n. Click it for a keyword-in-context list of the titles that contain it, each linked, with the word highlighted.

**Inspiration.** [What Have Language Models Learned? (PAIR)](https://pair.withgoogle.com/explorables/fill-in-the-blank/) for the two-axis word scatter; [Parallel Tag Clouds](https://vialab.ca/research/parallel-tag-clouds) for the hover that links one word across facets; [When Women Make Headlines](https://pudding.cool/2022/02/women-in-headlines/) for real titles with the keyword highlighted as the drill-down.

**Data mapping.** `items.json` `clean_title`, `lens`, `source_kind`. Titles only in every lens, so a short talk title and a paper compare on the same kind of text. Document share = titles containing the term / titles in that lens: talks 1,339, research 2,591, news 820 (the 137 Bluesky posts and 20 untitled talks have no title; same as `terms.json` `n_docs`). Start from `terms.json` `top`, `distinctive` and `shared` for the candidate words, recompute shares for that vocabulary in `build.py`, fold plurals, and use the stop lists of `scripts/space.py`. Show only terms with at least 5 titles on one side.

**Risk.** Genre words dominate: talk titles are formulaic ("building", "deep dive", "workshop") and paper titles have their own ("exploring", "towards"). Stop lists help but are a choice; print them. Synonyms are not merged ("eval" and "evaluation" sit apart), which is partly the point but can mislead. Shares under 1% rest on a handful of titles. No time: this is the whole 2025 to 2026 window.

**Cannot show.** What a talk said. Whether two words mean the same thing. Abstract vocabulary (left out on purpose so the sides compare fairly). Change over time.

**In 30 seconds.** "agent" sits far out on the builders' side (33.5% of talk titles against 12.3% of paper titles), "design" and "generative" sit on the researchers' side (8.2% and 10.1% of paper titles, under 1% of talk titles), and a thin band along the diagonal holds the words both use.

---

## D02 The gap, row by row

**Question.** For each of the 14 conversations, how much of the builders' attention does it hold against the researchers', and did that gap move between 2025 and 2026?

**Form.** A two-group dot plot after the Pew chart of public against experts. One row per current, a blue dot for its share of talks, an orange dot for its share of research (venue papers), an optional aqua dot for its share of news. Rows sorted by the gap. A 95% interval whisker on each dot. When a lens has no theme in a current, the row shows a hatched "not grouped here" stub, not a zero dot.

**Interaction.** Side-by-side compare. A toggle slides every dot from its 2025 share to its 2026 share (like for like; news stays put, with a note that it has no 2025). Clicking a row opens it in place: the model's `gap` sentence, then two columns of items, builders on the left and researchers on the right, key items first, each linked.

**Inspiration.** [How the U.S. Public and AI Experts View AI (Pew)](https://www.pewresearch.org/internet/2025/04/03/how-the-us-public-and-ai-experts-view-artificial-intelligence/) for rows sorted by gap; [Our World in Data: AI](https://ourworldindata.org/artificial-intelligence) for the slope between two moments without implying a trend between them; [Worlds, not stories](https://well-formed-data.net/archives/1027/worlds-not-stories) for putting both sides' contradictions next to the items behind them.

**Data mapping.** `currents_index.json` `currents[].share_of_lens`, `ids`, `key_ids_by_lens`; per-year shares recomputed from `items.json` (`period`, `source_kind`, `currents`) with the like-for-like denominators (talks 392 / 967; venue papers 594 / 1,002). `profile.json` `currents.trajectory_check` has the same test to compare against. `currents.json` `gap`, `industry`, `research` for the open row. Whole-window shares (quick check): "Generation is cheap, understanding is expensive" holds 24.1% of talks and 7.8% of research; "AI in the room" 3.2% of talks and 12.6% of research.

**Risk.** A zero is a property of the grouping, not a measured absence: 3 currents have no talk theme, 3 no research theme and 5 no news theme because the model built them that way. Talks are classified from titles and research from abstracts, so the two shares are not measured with the same ruler. The existing "AI currents" scatter shows the whole-window version of this; this direction earns its place only through the year toggle, the intervals and the items in the open row.

**Cannot show.** Anything inside a year. News before September 2026. Whether the same people or ideas sit on both sides.

**In 30 seconds.** Fourteen rows, blue and orange dots pulled apart or together; the top rows are the conversations builders hold almost alone, the bottom rows the ones HCI holds alone, and the toggle shows that most gaps barely moved from 2025 to 2026.

---

## D03 Bridges and open water

**Question.** Item by item, where do builders and researchers already use the same words, and where does one side talk about a subject in a vocabulary the other never uses?

**Form.** One bold metaphor: a river running left to right. The north bank is lined with talk titles, the south bank with paper titles, each as a small tick that grows into its title when you come close. The river is cut into stretches, one per current (labelled "grouped by a model") plus a stretch for items in no current. A bridge joins a talk and a paper when each is among the other's five nearest cross-lens neighbours ("similar wording"). Bridge width shows the pair's rank, not a raw similarity. A bridge whose two ends sit in different currents crosses the stretch boundary at a slant: a ferry the model's grouping does not see. Where a stretch has many items and few bridges, the water is drawn wide and empty.

**Interaction.** Walk the river: horizontal scroll with a minimap of all stretches and their bridge density on top. Hover a bridge to see both titles and the words they share; click to open both sources. Click a bank tick to see all its neighbours, even those that are not mutual.

**Inspiration.** [Notabilia](https://truth-and-beauty.net/projects/notabilia) for one strong metaphor that reads as a whole in seconds; [A Visual Exploration of Two Museum Collections](https://chrispie.com/projects/smb/) for a similarity thread that is honest about distance; [DiscipLink](https://arxiv.org/abs/2408.00447) for the idea that two fields name one subject in their own terms.

**Data mapping.** `neighbors.json` `items[id].research` and `items[id].talks` (top 5 per other lens, mixed full-text plus titles space). Bridge = mutual pair. Quick check: 2,385 mutual talk to paper pairs; 298 of them have both ends in the same current; median similarity 0.62. `items.json` `currents`, `clean_title`, `url`. Bridge density per stretch = share of the stretch's talks with at least one mutual paper neighbour, with n. Shared words per pair computed in `build.py` from the tokeniser in `scripts/space.py`.

**Risk.** Bridges are word overlap, not influence or citation; some are accidents ("State of the Union" next to a story about union risk). Similarities are not calibrated across items, so the page must not threshold on raw values. Research has about twice as many items as talks, so the south bank is denser by size alone. A metaphor can over-promise: a "bridge" sounds like a real exchange. 74 items have no neighbours. News is left out to keep two banks; say so.

**Cannot show.** Who came first or who read whom. Citations (none link the lenses). News. Any change over time.

**In 30 seconds.** A long river with stretches named by conversation; some stretches are crowded with bridges, where talk titles and paper titles share words, and some are open water, where one side speaks a language of its own.

---

## D04 Rising, honestly

**Question.** Which themes really gained or lost share from 2025 to 2026 when you compare like with like, and how often is the model's "rising" label true?

**Form.** Slope charts, one per lens with history (talks; research venue papers). Two columns, 2025 and 2026; one line per theme, coloured only when the change passes a two-proportion test (|z| >= 2), grey when flat within noise, with interval caps on both ends. Beside it, a ranked list of risers and fallers with n. Below, 14 claim cards for the currents: the model's `trajectory` label as a badge next to the code's verdict per lens ("rises", "flat within noise", "falls").

**Interaction.** Switch the comparison: all talks 2025 against 2026, or the same conference series only (World's Fair 2025, 304 talks, against World's Fair 2026, 544); research venue papers by year. A "show the trap" toggle redraws the chart the naive way (raw counts per half-year, arXiv included), so the reader sees the false rises appear, with the reason written on the chart. Hover a line for three real titles from each year.

**Inspiration.** [Map of Science (ETO)](https://sciencemap.eto.tech/) and its [red-hot topics post](https://eto.tech/blog/red-hot-topics-ai-research-insights-map-of-science) for growth as change in own share; [State of Neuroscience](https://truth-and-beauty.net/projects/state-of-neuroscience) for a trend measured as change in share with three headline findings on top; [State of AI predictions](https://www.stateof.ai/predictions) for claims with a verdict badge; [Data Stories 134 on uncertainty](https://archive.datastori.es/episode/134) for showing how far a number could move.

**Data mapping.** `items.json` `lens`, `period`, `date`, `source_kind`, `source_label`, `theme`, `currents`. Denominators: talks 392 / 967, venue papers 594 / 1,002, World's Fair 304 / 544. `profile.json` `themes.*` and `currents.trajectory_check` hold the same tests to check against. The 38 arXiv and venue duplicates fall away with arXiv off. `currents.json` `trajectory`, `trajectory_why` for the cards.

**Risk.** The two years are different conference sets (2025: Summit NY, World's Fair, CODE online; 2026: NYC, Europe, World's Fair, CODE), so one event's own tilt can look like a trend; the World's Fair only view guards against it. Thirty-nine tests at |z| >= 2 will throw up about two by chance; say so. The trap view must never be the default and must carry its warning inside the plot.

**Cannot show.** News (no history). Anything finer than a year. Why a theme moved.

**In 30 seconds.** In talks, four themes rise (context engineering 3.3% to 7.0%, vertical AI 2.0% to 5.2%, verification 2.0% to 4.5%, open weights 1.5% to 3.7%) and four fall (RAG, "100x faster", the changing craft, voice); in research, none of the 20 themes moves; and only 1 of the 11 currents the model calls "rising" rises when measured this way.

---

## D05 Label against evidence

**Question.** Do the model's theme names match the words actually found in their items, and which talk, paper and news themes share vocabulary?

**Form.** A Termite-style seriated matrix. Columns are the 59 themes, grouped into the 14 currents (a header band, "grouped by a model"), with the three "Other" themes at the end. Rows are 60 to 90 terms chosen by saliency. A circle in each cell, sized by the share of the theme's items that contain the term. Seriation puts related rows and columns together, so shared vocabulary shows as blocks. Above each column, the model's name; below it, the top three terms computed by code.

**Interaction.** Select a theme column: side bars show each term's share in this theme against its share in the rest of its lens. A slider in the style of LDAvis moves the ranking of the selected theme's terms from "common here" to "only found here". Click a cell for the items that contain that term in that theme, each linked.

**Inspiration.** [Termite](https://idl.uw.edu/papers/termite) for the seriated circle matrix; [LDAvis](https://aclanthology.org/W14-3110/) for the relevance slider; [Open Knowledge Maps](https://openknowledgemaps.org/faq) for naming groups by over-represented terms; [Artificial Worldviews](https://kimalbrecht.com/item/artificial-worldviews/) for making a model's taxonomy the subject and saying so.

**Data mapping.** `theme_terms.json` `themes[key].distinctive` (z, log-odds, share, share_rest) and `top`; `themes-talks.json`, `themes-research.json`, `themes-news.json` `name`, `summary`, `ids`; `currents.json` `themes` for the grouping. Cell shares recomputed in `build.py` from `items.json` `clean_title`, `abstracts.json` and `news_text.json`. Seriation (for example optimal leaf order) computed once in `build.py`.

**Risk.** Each lens uses different text (talk titles; paper title plus abstract; news title plus post), so circle sizes are not comparable across lens blocks; normalise within lens and say so. A seriated matrix shows structure even in noise. Low agreement is expected for talks and news (title-only themes); the page must not read that as "the model was wrong".

**Cannot show.** Whether a grouping is right in a human sense. Meaning beyond shared words. Time.

**In 30 seconds.** A grid where diagonal blocks show which themes of different lenses share words, and where a column's model-written name and its code-computed words visibly agree or part ways.

---

## D06 Elastic venues

**Question.** Which conference, venue or news source carries which conversation, and what does each one over-represent?

**Form.** Elastic lists: five facet columns (lens; source: the AI Engineer events, the seven research venues, Hacker News, each newsletter, the Bluesky circles; half-year; current; theme). Each value is a row whose height is its share of the current selection. Values that are over-represented against their own lens glow brighter. Values with no matches stay as flat lines, never vanish. Each row carries a tiny sparkline of its share by half-year within lens. The item list sits underneath.

**Interaction.** Faceted filtering. Click any number of values; every column re-counts, the bright values tell you what this selection over-indexes on, and the list re-sorts by within-group popularity rank. Chips show four states as in the Hamilton piece (selected, lit by another filter, available, impossible). A selection can be inverted to show what it leaves out.

**Inspiration.** [Elastic Lists](https://moritz.stefaner.eu/projects/elastic-lists/) for re-counting facets with a lift highlight; [Every Line in Hamilton](https://www.datasketch.es/project/an-interactive-visualization-of-every-line-in-hamilton) for chip states that show impossible combinations; [SurVis](https://github.com/fabian-beck/survis) for selectors that can be inverted; [Simon Willison's tag search](https://simonwillison.net/search/?tag=llms) for facets that re-count co-occurrence.

**Data mapping.** `items.json` `lens`, `source_label`, `source_group`, `source_kind`, `period`, `theme`, `currents`, `views`, `cites`, `hn_points`, `url`. Lift = share of the value inside the selection / its share in the whole lens (never the whole corpus, so lens size does not drive it); flagged when the cell has fewer than 10 items. Sparkline denominators from `currents_index.json` `denominators.by_period`. Quick check of signal, lift against the whole lens: NYC 2026 talks are 4.4 times as likely as all talks to fall in "Show your work: calibrated reliance" (30 of 160); C&C papers 5.5 times for "Whose voice survives co-creation?" (48 of 72); UIST 3.2 times for "Beyond the prompt box" (46 of 196).

**Risk.** Lift on small cells is noisy; show n and a minimum. A research venue-year is one proceedings date, so the source and half-year facets are tangled; say so on the half-year column. Bluesky circles select only news "Other". Online talk streams have 1 to 7 talks; fold them into their event.

**Cannot show.** Why a venue leans one way. Authors (not in the data). Quality.

**In 30 seconds.** Click C&C and "Whose voice survives co-creation?" lights up; click a current and the conferences and venues that carry it glow, with their items listed below.

---

## D07 Petri dishes

**Question.** Which sources cover the same ground on the map of meaning, which stand apart, and how widely does each one range?

**Form.** Small multiples. One base map of meaning, learned once, repeated as a dish per source with at least 50 items: six AI Engineer events, seven research venues, Hacker News, newsletters, Bluesky. In each dish the source's items show as a density on a hex grid, as a share of that source's own total, over a faint ghost of the whole corpus. Under each dish, a breadth number: how many cells hold 80% of a fixed random sample of 50 items, bootstrapped, with its band.

**Interaction.** Brushing and linking. Brush a region on any dish and the same region lights in every dish with its share and n; the panel lists the items inside, by source. Hover a dish for its top title terms. Click to enlarge one dish next to the overview.

**Inspiration.** [Visual Funding Portfolios](https://truth-and-beauty.net/projects/visual-funding-portfolios) for one base map repeated as petri dishes; [Rappers, sorted by vocabulary](https://pudding.cool/projects/vocabulary/) for a fixed sample size so unequal sources compare; [Embedding Atlas](https://apple.github.io/embedding-atlas/) for brushing that runs between a map and its metadata.

**Data mapping.** `layout.json` `points` (full text, lens-centred, recommended for cross-lens reading) and `unplaced` (46 items, listed beside the grid); `items.json` `source_label`, `source_group`, `lens`. Hex binning and the breadth bootstrap in `build.py` (seeded). Per-dish denominators are the source's placed items. 134 of the 137 Bluesky posts have a position.

**Risk.** UMAP keeps neighbourhoods, not distances; say "near means similar wording, far means little". Lens-centring aligns each lens's average, so a talks dish and a research dish are aligned per lens, not on one absolute scale. Small sources (C&C 72, CODE 2026 53) give spotty dishes. The density bandwidth changes the look; fix it and print it.

**Cannot show.** Time. Why a source sits where it does. The 46 unplaced items on the map.

**In 30 seconds.** Sixteen small maps in one grid: some sources crowd into one corner of the field, others spread across all of it, and you can see at once which ones overlap.

---

## D08 The field by meaning

**Question.** What does the whole field look like as one landscape, and where do talks, papers and news overlap or keep apart?

**Form.** A map by meaning of all 4,861 placed items, coloured by lens, with labels that change with zoom: far out the 14 current names (at the middle of their items, "grouped by a model"); closer, the theme names; closer still, the top terms of each grid cell computed by code; at the bottom, the titles themselves.

**Interaction.** Semantic zoom and pan. Drag a box anywhere to summarise it: counts per lens with each as a share of its lens, the currents and themes over-represented inside against the whole map, the top terms, and the top items by within-group rank, all linked. A current picker dims the map to that current's items without moving anything.

**Inspiration.** [WizMap](https://github.com/poloclub/wizmap) for labels that change by zoom level; [Activation Atlas](https://distill.pub/2019/activation-atlas/) for a gridded map whose detail grows with zoom and a filter that dims instead of re-laying out; [NeurIPS 2024 posters map](https://neurips2024.vizhub.ai/) for drag a box to summarise.

**Data mapping.** `layout.json` `points`, `unplaced`, `check` (mixing numbers to print in the method note); `items.json` `lens`, `clean_title`, `theme`, `currents`, popularity fields; `theme_terms.json` for the middle labels; cell terms by log-odds in `build.py`. The method note states the mixing: about half to three quarters of the cross-lens neighbours a random draw would give.

**Risk.** A one-colour region can be a real difference in wording, not a gap in interest; say it on the map. Talk positions are weaker (titles only). Overplotting at 4,861 points needs canvas and a careful dot size. Positions mean nothing as axes.

**Cannot show.** Time. Causes. The 46 unplaced items (listed in a side drawer).

**In 30 seconds.** One map of everything in three colours with the conversation names floating on it; the regions where colours mix are where builders, researchers and news share words.

---

## D09 Ask the other side

**Question.** I know this talk, paper or story: what on the other two sides uses similar words?

**Form.** A search-first page with three columns: the item you picked in the middle with its title, source, date and link; the five nearest items from each other lens on either side, as rows with a similarity bar and the shared words highlighted. A thin trail from the centre to each row widens as similarity drops. Under each neighbour, "and near it": its own nearest items, so one lookup becomes a short reading path.

**Interaction.** Search and query by example. Type part of a title (any lens) and pick; or click any neighbour to make it the new centre, animated so you see what stays. A shelf of six starting items (the most-watched talk of each 2026 event) fills the first screen so it never opens empty.

**Inspiration.** [vitaLITy](https://vitality-vis.github.io/) for query by example across different terminology; [KeyVis](http://keyvis.org/help.php) for a search whose answer is tinted lists per facet; [Connected Papers](https://www.connectedpapers.com/) for turning a fuzzy neighbourhood into short derived lists.

**Data mapping.** `neighbors.json` `items[id]` (5 per other lens, with similarity); `items.json` `clean_title`, `lens`, `source_label`, `date`, `url`, `ext_url`; `abstracts.json` for a two-line excerpt. A small title index (token to ids) in `data.json` for the search box. Shared words per pair from the `scripts/space.py` tokeniser.

**Risk.** Word overlap, not understanding: say "similar wording" on every list. Similarities compare within one list only. 74 items have no neighbours and must say so instead of showing an empty column. The first screen depends on the default example being good.

**Cannot show.** Citations or influence. Whether the speaker knew the paper. Anything about items outside the five nearest.

**In 30 seconds.** A famous talk in the middle, the five papers and five news stories that use the most similar words on either side, each one click from its source.

---

## D10 Make your own current

**Question.** If I sort a few items into my own groups, does my reading of the field match the model's 14 currents, and what does the model miss?

**Form.** A canvas of piles, the way tldraw users arrange shapes. A drawer on the side holds search results. Each pile shows its items as stacked cards in lens colours and, below it, a bar of how its items split across the model's currents (and "in no current").

**Interaction.** Arranging by hand. Drag three to five items into a pile and name it; the page suggests more items for that pile, graded by how many pile members point to them; accept or reject each. The overlap bar updates as the pile grows. Piles persist in the browser for that viewer only. One example pile is on the canvas at the start.

**Inspiration.** [Apolo](https://poloclub.github.io/polochau/papers/11-chi-apolo.pdf) for starting small with exemplar groups and graded suggestions; [arxiv-sanity-lite](https://github.com/karpathy/arxiv-sanity-lite) for teaching a lens by example with a small local model; [Overview](https://www.cs.ubc.ca/labs/imager/tr/2014/Overview/) for tags that show how much of each branch you have covered.

**Data mapping.** Suggestions: `neighbors.json` for cross-lens, plus same-lens nearest items computed in `build.py` from the same space in `scripts/space.py` (the shipped file has other-lens neighbours only), kept to 10 per item. Overlap: `items.json` `currents`, `theme`. Example pile from a current's `key_ids` in `currents_index.json`, labelled as the model's picks.

**Risk.** It asks for effort; the 30-second read rests on the example pile. Suggestions are word-based. Browser storage can come back empty (private window), so the page must work without it. It is easy to make look like a generic board; the overlap bar is the point.

**Cannot show.** Anything about the corpus by itself, beyond the example. Whether a reader's pile is "right".

**In 30 seconds.** An example pile already on the canvas, its suggested neighbours glowing, and a bar showing that the pile falls across three of the model's currents.

---

## D11 Read this first

**Question.** On one conversation, what should I read or watch first, and why does each item rank where it does?

**Form.** A reading list per current (and per theme). At the top, role picks: the most-watched talk (by rank within its conference), the most-cited venue paper (by rank within its venue-year), the most-discussed Hacker News story, and the newest preprint. Below, a ranked list where each item has a small petal glyph: one petal per signal (watched, cited, discussed, picked by the model, recent, central to the current). A missing signal is a dotted petal, not an empty one.

**Interaction.** Re-weighting. Sliders set the weight of each signal and the list re-sorts with animation, so the ranking reads as a stance; the default weights are shown and can be reset. Items you open get a "seen" mark that lasts in the browser.

**Inspiration.** [OECD Better Life Index](https://truth-and-beauty.net/projects/oecd-better-life-index) for weights set by the reader inside each glyph; [Arena leaderboard](https://web.archive.org/web/20261128221859/https://arena.ai/leaderboard) for role picks instead of one score; [PaperQuest](https://www.cs.ubc.ca/group/infovis/software/PaperQuest) for a compact glyph and a fringe of what to read next; [CiteSee](https://openreader.semanticscholar.org/CiteSee) for "seen" marks.

**Data mapping.** `items.json` `views`, `cites`, `hn_points`, `date`, `source_label`, `currents`, `key_in`. Percentile ranks computed per group in `build.py`: views within conference, cites within venue-year, points within Hacker News, ties as mid-ranks. "Picked by the model": `currents.json` `key_ids` plus the ids cited in `industry` and `research` (134 items in all). "Central": cosine to the current's centroid in the `scripts/space.py` space.

**Risk.** Popularity reflects age and platform: 2026 papers have median 2 cites, World's Fair 2025 talks have no views at all. Combining ranks into one score is a choice; the sliders make it visible but readers may still take the top item as "the best". The model's picks are not neutral; label them.

**Cannot show.** Quality or correctness. What a talk said. Items outside the chosen current.

**In 30 seconds.** Pick a conversation and get four named picks with their reasons, then a short ranked list whose glyphs show why each item is there.

---

## D12 This week, filed

**Question.** How does the news of the last two weeks fit the larger conversations, and what does not fit any of them yet?

**Form.** A dispatch board. One row per current that got items this week (13; "Show your work" got none), then three rows for the model's candidate new currents, set apart. In each row, the week's items as chips, shaped by source family (Hacker News, newsletter, Bluesky) in news aqua. On the left of each row, the current's question (`line`) and its long-run lens mix as three thin bars. On the right, two anchors: the current's key talk and key paper, "what the larger conversation already holds".

**Interaction.** Filter by source family. Hover a chip for its title, source and the model's note for that row, with the anchors lit; click for the source. A small marker on each chip says whether the theme route puts the same item in the same current, in another one, or in none.

**Inspiration.** [PaperWeaver](https://arxiv.org/abs/2403.02939) for new items that say how they relate to what you already hold; [30 Years of American Anxieties](https://pudding.cool/2018/11/dearabby/) for a one-sentence caveat that frames counts as direction; [Task-Completion Time Horizons (METR)](https://metr.org/time-horizons/) for drawing the caveat inside the chart where it applies.

**Data mapping.** `sorted-2026-11-30.json` `sorted[].current`, `note`, `items[title, url, source]` and `new[].name`, `note`, `items`. Matched to `news.jsonl` by url, HN link or title (100 of 114 match, dated 16 to 30 Nov; 14 Hacker News stories come from a pulse file that was not copied and show as "not in the corpus", still linked). Quick check of the week's make-up: Hacker News 43, Bluesky 40, newsletters 31. Anchors from `currents.json` `key`. Lens mix from `currents_index.json` `share_of_lens`. Agreement from `items.json` `currents` against the week's block (`profile.json` `currents.sorted_week`).

**Risk.** The week was sorted by a separate model pass: of 77 matched items in current blocks, the theme route agrees for 25. The board must say "two model passes, often disagreeing", not hide it. Rows hold 1 to 23 items, too few to rank currents by size. This is the only view where Bluesky voices reach a current, and only through that separate pass.

**Cannot show.** A trend. What the week missed. Anything before 16 Nov.

**In 30 seconds.** "Machines that improve themselves and make discoveries" got 23 items this week, more than any other conversation; three candidate currents sit apart at the bottom ("The AI money", "Who owns the training data?", "Own your data"); every chip links to its story.

---

## D13 News pulse

**Question.** Over the last 13 weeks, which conversations spiked in the news beyond what chance would give, and what drove each spike?

**Form.** One row per current with news items, plus a row for stories in no current. Across each row, 13 weekly columns where every Hacker News story is a dot, stacked, sized by its points. Behind the stacks, a band for the count a steady share would give with Poisson noise. The story with the most points in a spike carries its title as a label, so the spike explains itself. At the row end, the current's slow shares in talks and research as static context. Newsletter and Bluesky items appear as a separate, marked layer from 16 Nov, where their sampling begins.

**Interaction.** Scrub a week cursor across all rows; a side list shows that week's top stories per row, linked. Hover a dot for title, date, points and link. A toggle hides the late newsletter and Bluesky layer.

**Inspiration.** [Waves of Interest](https://truth-and-beauty.net/projects/waves-of-interest) for "where are we in the attention cycle" and comparing spikiness; [ThemeRiver](https://www.pnnl.gov/publications/themeriver-visualizing-thematic-changes-document-collections) for events annotated on the time axis; [NLP Scholar](http://saifmohammad.com/WebPages/nlpscholar-demo-basic.html) for bars made of the items themselves.

**Data mapping.** `items.json` where `source_label` is `HN` (731): `date` to Monday weeks, `hn_points`, `currents`, `clean_title`, `url`, `ext_url`. Weekly Hacker News totals are the denominators (45 to 66 stories a week; the last row is one day and is greyed). Expected band per row from the row's overall share times each week's total. Quick check: per current, a median of 2 to 12 Hacker News stories a week; 149 of 731 stories (20%) are in no current.

**Risk.** Weekly counts per row are small, so most wiggles are noise; only rows that leave the band deserve a label. Hacker News stories came in only at 150+ points, so this is the top of the conversation. Currents come to news through the model's themes. Must never share an axis with talks or research.

**Cannot show.** Anything before 31 Aug 2026. Talks and research on the same clock. Why a spike happened beyond its top story.

**In 30 seconds.** Ten rows of dots across 13 weeks; one or two rows clearly leave their noise band, each labelled by the story that drove it, and the rest are steady.

---

## D14 The shape of the archive

**Question.** When and where was each lens sampled, and what does that allow us to say about any conversation?

**Form.** A timeline histogram made of the items: x is the month from Jan 2025 to Nov 2026, three lanes (talks, research, news), and each item a small tile stacked in its month. Conference names label the talk towers; venue names label the research stacks; arXiv tiles carry a preprint mark; empty months are hatched "not sampled", not drawn as zero. Caveats sit inside the chart where they apply.

**Interaction.** Semantic zoom from towers to readable cards (title, source, link). Pick a current and its tiles light inside each stack, with the lit share of that stack printed ("x of n"), so the highlight reads as a share, never as a height.

**Inspiration.** [VIKUS Viewer](https://uclab.fh-potsdam.de/projects/vikus-viewer) for a histogram built from the items; [Explore Australian Prints + Printmaking](https://mtchl.net/explore-australian-prints-printmaking/) for a row that shows what has no date and a segment that is the query; [Task-Completion Time Horizons (METR)](https://metr.org/time-horizons/) for caveats drawn where they apply.

**Data mapping.** `items.json` `month`, `lens`, `source_label`, `source_kind`, `currents`, `clean_title`, `url`. Monthly denominators from `currents_index.json` `denominators.by_month`. Talks exist in 7 of 22 months; research in 17 of 23; news in 4 (from `research/data-profile.md`).

**Risk.** Tower heights are raw counts by construction. The page works only if it says, on the chart, that heights show when sources were sampled, not interest. Monthly highlighted shares rest on small n in thin months. 510 research tiles in April 2026 need small tiles and good zoom.

**Cannot show.** Trends. Topics beyond the highlighted current. Anything the sources did not sample.

**In 30 seconds.** The corpus is a few tall towers (the conferences, CHI) with long gaps between, then a dense strip of arXiv and news in the last four months, so before anything else you know what time can and cannot say here.

---

## D15 Word of each event

**Question.** What did each AI Engineer conference, each venue-year and each news month say that the rest of its lens did not?

**Form.** A typographic spine. Down the page, in date order, one block per event: Summit NY 2025, World's Fair 2025, NYC 2026, Europe 2026, World's Fair 2026, CODE 2026; CHI 2025, CHI 2026 and the other venue-years; arXiv; news September, October, November. In each block, its three to five most distinctive title words set large, sized by strength, in the lens colour, with the event name and n small beside them.

**Interaction.** Scroll the spine. Click a word to open a small panel: its share in every event of that lens as a row of bars with n, the words whose curves rise and fall with it or against it, and its titles in context, linked.

**Inspiration.** [The Language of Science](https://truth-and-beauty.net/projects/sciam-175-word-trends) for a top-peaking word per period and words with similar or flipped curves; [Simon Willison's year in LLMs](https://simonwillison.net/2025/Dec/31/the-year-in-llms/) for one headline per period linked to its evidence; [Word Tree](https://www.jasondavies.com/wordtree/) for keeping the actual words as the evidence.

**Data mapping.** `items.json` `clean_title`, `source_label`, `date`, `lens`. Per-event distinctive words by weighted log-odds against the rest of the lens (Monroe et al., prior 0.1 times the lens counts, as in `terms.json`), z >= 1.96 and at least 3 titles; computed in `build.py`, because `terms.json` has half-years only and those lists are thin. Event names and format words in the stop list. CODE 2025 online (17 talks) and the online streams merged or marked thin.

**Risk.** Events differ in size from 53 to 544 talks and 26 to 499 papers, so small events produce few or noisy words; print n and z. A research venue-year is one date, so "time" here is really venue mix. Titles only in every lens.

**Cannot show.** What talks said. Any link between lenses beyond a shared word. Real trends within a year.

**In 30 seconds.** A column of big words read top to bottom like a table of contents of two years, one cluster per conference and venue, each word one click from its titles.

---

## D16 The model's reading, with receipts

**Question.** How did the field move, in the model's own words, and which of its claims does the data back?

**Form.** A scrolling essay. The `reading` paragraph opens, then one section per current with its `line`, `industry`, `research` and `gap` text. Every item id in the text, like (T729), is a live mention. A sticky side panel keeps a small meaning map with the cited items lit, the current's measured 2025 and 2026 shares, and the model's trajectory claim with the code's verdict next to it. Claims that repeat raw counts carry a margin note with the check.

**Interaction.** Guided scroll: the panel follows the paragraph in view. Hover a mention for the item card (title, source, date, link). "All items" under each section opens the full list for that current.

**Inspiration.** [AI 2027](https://ai-2027.com/) for a sticky panel kept in sync with the paragraph; [Embark (Ink & Switch)](https://www.inkandswitch.com/embark/) and [Malleable software](https://www.inkandswitch.com/essay/malleable-software/) for an essay shell whose mentions become live cards; [Synergi](https://openreader.semanticscholar.org/Synergi) for threads where every line is backed by its evidence; [Explorable Explanations](https://worrydream.com/ExplorableExplanations/) for prose whose numbers are live.

**Data mapping.** `currents.json` `reading`, `line`, `industry`, `research`, `gap`, `trajectory`, `trajectory_why`, `key`; ids parsed from the text (125 distinct ids, all exist; 10 of them belong to another current and become cross-links). `items.json` for the cards; `layout.json` for the small map; measured shares as in D04. Example margin note: the `trajectory_why` of "Generation is cheap, understanding is expensive" says research on agent oversight went from 20 papers in 2026-H1 to 90 in 2026-H2. Quick check on that theme ("Delegating to agents", `research:9`): 81 of the 90 are arXiv preprints; among venue papers it holds 20 of 754 in 2026-H1 and 9 of 248 in 2026-H2 (2.7% and 3.6%).

**Risk.** This is model prose; readers may take a fluent story as fact. The receipts must be prominent, not footnotes. The `reading` paragraph cites no ids, so it carries no receipts at all; say so. It sits close to the existing "AI currents" page, which shows these same texts; it earns its place only through the live mentions and the checks.

**Cannot show.** Anything the model did not write about. Items outside the cited 134.

**In 30 seconds.** The opening paragraph on how the field moved, with each claim underlined, and a margin that says which claims the data backs and which it does not.

---

## D17 Who is on stage

**Question.** Which organisations and speakers carry which conversation at AI Engineer, and how concentrated is the stage?

**Form.** Three tiers after PivotPaths: organisations above, talk titles in the middle row, the currents below ("grouped by a model"), joined by thin curves. Each organisation sits at the average position of its talks; each current at the average of its talks. A second mode swaps the top tier for speakers.

**Interaction.** Pivot. Click an organisation to make it the anchor: its talks gather in the middle, its currents light below, animated so you see what stayed. Click a current to see which organisations carry it, sorted by count with a lift against their share of all talks. Sort the middle row by views rank within conference.

**Inspiration.** [PivotPaths](https://mariandoerk.de/pivotpaths/) for three tiers and the animated pivot; [AI Engineer talks index](https://ai.engineer/talks) for Group by as the main control, and as the bar to beat on the builder side.

**Data mapping.** `items.json` talks: `speakers`, `org` (1,208 of 1,339 titled talks have speakers, 1,087 an organisation; null when the parse was not confident), `source_label`, `currents`, `views`, `url`. Quick check: 74 organisation strings with at least 3 talks, 49 speakers with at least 3; top organisations Google DeepMind 29, Anthropic 22, OpenAI 20, Microsoft 20, AWS 19 (the profile's own parse gives slightly different counts). Organisation strings normalised by a small alias table in `build.py` ("Arize" and "Arize AI").

**Risk.** Stage time is not influence; sponsors get slots. The parse misses many Summit NY 2025 bylines (the profile's parse finds a speaker in 62% of them). One-word bylines can be a person or a company. Research has no authors in the data, so this is builders only; say so. Speakers are public figures in public talks, but the page should still show only names as given in titles.

**Cannot show.** Research authors or institutions. What a talk said. Affiliations beyond the title.

**In 30 seconds.** A band of organisation names over the talk titles, lines running down to the conversations; a handful of labs hold the most stage time, and clicking one shows which conversations they carry.

---

## D18 Watched against cited

**Question.** Do the most-watched talks and the most-cited papers sit in the same conversations, or does attention peak in different places on each side?

**Form.** A split beeswarm per current. Above the axis, the current's talks placed by their views percentile within their conference; below, its venue papers by their cites percentile within their venue-year. Hacker News stories by points percentile as an optional third row. Key items ringed. Items with no count (World's Fair 2025 talks, arXiv preprints) sit in a separate gutter labelled "no count", never at zero. A small number per side: the share of the current's items in the top tenth of their group, against the 10% that chance gives.

**Interaction.** Brushing to text. Drag across a rank range (say the top tenth) on one side and the titles appear in a list beside, linked, so the aggregate is always one move from the items. A switch shows all currents as small multiples or one current large.

**Inspiration.** [655 Frustrations](https://www.datasketch.es/project/655-frustrations-doing-data-visualization) for a split beeswarm and a brush that reveals the actual items; [Science Paths](http://sciencepaths.kimalbrecht.com/) for many thin rows of impact peaks; [Paperscape](https://paperscape.org/) for sizing by an impact measure within its kind.

**Data mapping.** `items.json` `views`, `cites`, `hn_points`, `source_label`, `date`, `currents`, `key_in`, `clean_title`, `url`. Percentiles per group in `build.py`, ties as mid-ranks (C&C 2026 has 83% zero cites, UIST 2026 76%). Denominators per side are the current's items with a count; the "no count" gutter shows the rest.

**Risk.** Views favour older videos and are rounded; cites mostly measure age (median 18 for 2025 papers, 2 for 2026). Percentiles inside small groups are coarse. 2026 venue papers and recent talks are both young, so "attention" here is early attention. Never compare raw views with raw cites.

**Cannot show.** Quality. Absolute attention across lenses. Whether attention on one side caused anything on the other.

**In 30 seconds.** For each conversation, dots above and below a line: where the talks cluster at the top of their conferences but the papers do not, attention peaks on one side only.

---

## D19 The whole collection, generously

**Question.** What is in here at all, before I ask anything?

**Form.** A mosaic of the 59 themes in three equal-width lens blocks. Tile area is the theme's share of its lens, so the blocks compare. Each tile shows its name and cycles through real titles from the theme every few seconds (still for readers who ask for less motion). The three "Other" tiles are hatched and named "items the model did not group". A thin band under each tile marks its current.

**Interaction.** Browse. Hover pauses a tile and shows its code-computed top terms next to the model's name. Click to slide out the theme's items, sortable by date or by rank within group, with the model's summary on top, labelled. A "deal three" button on each tile shows three random items.

**Inspiration.** [Generous Interfaces](https://dhq.digitalhumanities.org/vol/9/1/000205/000205.html) for showing first, tiles that cycle real items, and an honest "others" tile; [Data Items: A Fashion Landscape](https://giorgialupi.com/data-items-a-fashion-landscape-at-the-museum-of-modern-art) for a landscape of everything with capstones; [The Information Flaneur](https://mariandoerk.de/informationflaneur/chi2011.pdf) for an easy step between skimming wide and reading deep.

**Data mapping.** `themes-talks.json`, `themes-research.json`, `themes-news.json` `name`, `summary`, `ids`, `count`; `theme_terms.json` `top`, `distinctive`; `items.json` for titles and links; `currents_index.json` `themes[key].currents` for the band. Tile area = theme count / lens total (1,359; 2,591; 957). R1728 sits with research "Other".

**Risk.** Looks like a generic treemap unless the cycling titles and type are done well. Cycling motion can distract; give a pause. Area by count invites "biggest theme = most important"; it only means most items in this sample.

**Cannot show.** Time. Links across lenses. How themes relate.

**In 30 seconds.** Three blocks of named tiles, each showing a real title right now; you see that a third of news is ungrouped, and one click opens any theme.

---

## D20 Guess the side

**Question.** Is my sense of who talks about what right? Do builders or HCI researchers say this more?

**Form.** A short run of eight to twelve cards, each with one term or one current ("evals", "accessibility", "Context is the new code"). Each card has a line from "only builders" to "only researchers". After the run, a summary dot plot of all rounds, Pew style, with your guesses beside the answers.

**Interaction.** Guess first, then reveal. Drag a marker on the line; the true position slides in with plain words ("1 in 3 talk titles, 1 in 8 paper titles") and n, then three titles from each side, linked. A running tally, and a "show all" link to the full picture in D01.

**Inspiration.** [Communicating with Interactive Articles](https://distill.pub/2020/communicating-with-interactive-articles/) for asking the reader to guess before showing the data; [How the U.S. Public and AI Experts View AI (Pew)](https://www.pewresearch.org/internet/2025/04/03/how-the-us-public-and-ai-experts-view-artificial-intelligence/) for the two-group summary at the end.

**Data mapping.** Term rounds: document shares in `items.json` `clean_title` per lens, as in D01 (talks 1,339, research 2,591 titles). Current rounds: `currents_index.json` `share_of_lens`, only for currents that have a theme in both lenses (8 of 14). Rounds chosen by a rule, seeded, spread across the range of ratios, so the author does not pick the surprises.

**Risk.** It shows a few points, not the whole picture, and a game can feel thin to busy experts. The first screen is one question, not an overview, so it bends the bar's 30-second rule; the summary at the end must make up for it. Titles only.

**Cannot show.** Why the sides differ. Time. Anything beyond the chosen rounds.

**In 30 seconds.** One question on screen, a slider, and a reveal that shows, with real titles, whether your guess about builders and researchers was right.

---

## Quick checks made while writing this file

All computed on 30 Nov 2026 by throwaway Python over `data/derived/items.json`, `neighbors.json`, `currents_index.json` and `sorted-2026-11-30.json`. Nothing was saved to `data/derived/`; each builder recomputes what its page shows.

| Check | Result | Used in |
| --- | --- | --- |
| Share of lens per current | e.g. "Generation is cheap" talks 24.1%, research 7.8%; "AI in the room" talks 3.2%, research 12.6% | D02 |
| Currents with no theme in a lens | no talk theme 3, no research theme 3, no news theme 5 | D02 |
| Highest lift of a current per source (min 5 items) | NYC 2026: "Show your work" 4.4 (30 of 160); C&C: "Whose voice survives co-creation?" 5.5 (48 of 72); UIST: "Beyond the prompt box" 3.2 (46 of 196) | D06 |
| Mutual talk to paper neighbours in `neighbors.json` | 2,385 pairs; 298 with both ends in the same current; median similarity 0.62 | D03 |
| Sorted week by source family | Hacker News 43, Bluesky 40, newsletters 31 (114 items); largest block 23 items | D12 |
| Hacker News stories per current per week | medians 2 to 12; 149 of 731 stories in no current | D13 |
| Talk bylines in `items.json` | 74 organisations and 49 speakers with 3 or more talks; Google DeepMind 29, Anthropic 22, OpenAI 20, Microsoft 20, AWS 19 | D17 |
| Placed items in `layout.json` | 4,861 placed, 46 unplaced; 134 of 137 Bluesky posts placed | D07, D08 |
| "Agent oversight" claim in `trajectory_why` (theme `research:9`) | 20 papers in 2026-H1, 90 in 2026-H2, 81 of them arXiv; venue papers 20 of 754, then 9 of 248 | D16 |
| Employer names in the data | none | all |
