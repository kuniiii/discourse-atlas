# Sketch A: Phrase Terrain

> Shows the corpus before the 2 Dec 2026 chapter fix: its talks still carry YouTube's automatic chapters, and its phrases, map, currents and names are the older build (`research/spoken.md`, "Automatic chapters left"). Not rebuilt.

**Question.** What does the field talk about, in its own phrases, and who says each?

**First look.** 480 phrases set as type at their `phrase_map.json` positions (the mean meaning of their items).
Type size is the phrase's weighted count (arXiv and Hacker News scaled so each stream counts as 1,500 items, a
preprint of a venue paper counts 0). Colour is who uses it more, each source against its own average. At the
whole-map view about 175 get type with no overlaps; the rest are dots with a hover, and zooming in gives them type.
The panel opens on "coding agents". A caption computed from the data says where each side gathers (on this map:
builder phrases down, research phrases up).

**The switch (PAIR style).** One control recolours the same picture as "What moved, 2025 to 2026". Nothing
moves: only the colour, the legend and the panel's order change. All six sources now take part.

**Click a phrase.** The panel shows its family (weighted counts), its count per source with the denominator and
how it stands against that source's own average, its 2025 and 2026 shares per source with 95% intervals, and up to
3 items per source linked to their sources.

## What changed for the final corpus (2 Dec 2026)

- **Builds again.** The old guard (6,538 items, 2,295 map phrases) is replaced by checks against
  `corpus/counts.json`: the total, items per lens, and n, 2025 and 2026 for every row (each venue and track, each
  talk event, each YC batch, each show, Hacker News), plus the half-year counts in `phrases.json`, the pool weights
  (arXiv and Hacker News each sum to 1,500, 1,500 `in_fit` items each, every `twin_of` preprint at weight 0 and
  linked both ways), and every map phrase's ids against its counts.
- **Six sources, not five lenses.** Research is split into venue papers (2,867) and arXiv preprints (6,359), so
  neither hides the other. The panel rows and the items list follow that split.
- **Rule 1, levels.** The panel no longer draws rates side by side as if they were comparable. Each source's bar is
  the phrase's share of that source's items over the share of the average map phrase there (1 = average for that
  source), labelled "times its average phrase", with a note that rows are not compared with each other. Map-phrase
  uses per item: talks 11.6, podcasts 12.6, arXiv 10.4, venue papers 9.8, YC 4.8, news 1.0.
- **Rule 2, who says it.** The builder side (talks, YC, podcasts, Hacker News) is pooled against research (venue
  papers, arXiv) per map-phrase use with `pool_weight`: arXiv items count 0.28, Hacker News 0.32, a preprint of a
  venue paper 0. The z test uses those weighted counts scaled by Kish's design effect (1.29 builders, 1.33 research),
  so the weights neither inflate nor deflate the evidence. The builder hue is the builder source where the phrase
  stands highest against its own average (Wilson lower bound). Type size and which phrases get drawn also use the
  weighted count, so arXiv does not decide what is big.
- **What moved, all sources.** Whole years 2025 against 2026, Mantel-Haenszel over 12 strata: AI Engineer talks,
  design talks (Config, Hatch), each of the six venues (CHI, UIST, PACM HCI, DIS, IUI, C&C), arXiv, Hacker News,
  YC, podcasts. arXiv and Hacker News tables are scaled by `pool_weight` (each weighs as 1,500 items in the test),
  and arXiv leaves out the 910 preprints of venue papers, so a work counts once. Splitting talks and venues means a
  venue or event that grew (CHI 537 to 880, PACM HCI 249 to 167) does not show up as a phrase rising or falling.
  The "news has no 2025" and "arXiv only 120 days" special cases are gone.
- **Rule 4, time.** The panel shows each source's 2025 and 2026 share with the denominator and a 95% interval, each
  row on its own scale from 0 (read the change within a row). A line joins the two years only where the phrase has
  30 or more items in that source; otherwise points only, muted. Venue papers are yearly points. The page says 2026
  holds 11 months and that venue changes lag arXiv.
- **Rule 3** does not touch this sketch: it shows no AI share. The page says news is the stories the flag finds by
  title and that the flag misses some.
- **Colour cut by a false discovery rate.** With 3,527 phrases tested, |z| >= 2 would colour 375 as moved when about
  160 would pass by chance. Both colourings now colour a phrase only when it passes Benjamini-Hochberg at 5% across
  all map phrases (who: about |z| >= 2.2, which drops 6 drawn phrases; moved: about |z| >= 3.4). Strong colour still
  means 3 times or more (who) and odds doubled or halved (moved).

## What the data says now (drawn phrases)

- Who: 170 lean to builders (talks 76, YC 41, Hacker News 27, podcasts 26), 226 to research, 84 shared.
- What moved: 17 rose, 23 fell, 440 within noise. Rose: harness, coding agents, tokens, Codex, frontier models,
  Claude Code, agent harness, pull requests, sandbox, tool calls, agent skills. Fell: machine learning, startups,
  university, AI apps, LLMs, artificial intelligence, RAG, AI products. At |z| >= 2 alone, 136 drawn would be coloured.

## Self-test

`window.atlasSelfTest()` reads the labels at rest (real text widths from `getBBox`), counts overlaps and labels
outside the plot, clicks a label, checks that the panel's six source rows add up to the phrase's count and every
item links out in a new tab, clicks a family chip, flips the switch (labels keep their places, a probe label changes
colour, the legend says how the colour is cut, six year rows, a line only on rows with 30+ items, two intervals per
row), drives ArrowRight and Enter, zooms in twice (more type, no overlaps) and back. Expectation updated: at least
150 labels at rest (was 180). Run headless in jsdom with shimmed text widths (no real browser): ok, 6 steps,
176 labels at rest, 0 overlaps, 0 outside, 90 of 118 in view labelled at zoom 2.56. Real-browser numbers will differ
a little.

## What is rough

- The moved view is mostly grey now (40 of 480 coloured). That is the honest picture after testing 3,527 phrases,
  but it looks thin next to the old 130. A middle tier ("|z| >= 2, may be noise") is one option; I left it out.
- **The builder hue still leans to news for top topics.** "coding agents" stands at 49 times its average phrase in
  Hacker News against 38 in talks (63 of 4,696 stories against 190 of 1,539 talks), so it takes the news hue. Measured
  against its own average, a title's one phrase is its topic, while a long talk text has many. Checked: choosing the
  hue by each source's rank of the phrase instead changes 12 of 170 builder hues; by plain share of items, 48.
  The side (builders or research) does not depend on this; the hue does.
- The z tests treat phrase uses (who) and items (moved) as independent; talks from one event or papers from one lab
  are not, so the intervals are a little too narrow.
- Family chips show weighted counts (sorted by them); the header shows both raw and weighted.
- The type is coloured, which bends the "text wears ink" rule: here the type is the mark (as in State of
  Neuroscience). arXiv shares the research hue in the panel, as a paler swatch with a ring. Check both themes.
- About 175 of 480 get type at the whole-map view. No density shading, no search, no sharable link state.
- Item titles in the panel are cut at 160 characters to keep `data.json` at 2.6 MB.

## What it cannot show

- Anything outside the corpus: a colour describes these sources, not the field.
- Order or precedence: "rose" is a change in share between two years, not who said it first. Venue papers lag
  their preprints, so arXiv is the research clock.
- Phrases in fewer than 5 items (not on the map) or under a weighted count of 3 (not phrases at all).
- What a talk or episode said beyond its channel's own description and chapters.
