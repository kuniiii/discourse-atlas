# Sketch C: Arrivals

> Shows the corpus before the 2 Dec 2026 chapter fix: its talks still carry YouTube's automatic chapters, and its phrases, map, currents and names are the older build (`research/spoken.md`, "Automatic chapters left"). Not rebuilt.

## Question

When did each phrase take off, and which phrases move together?

## What the page shows

- 52 small panels, one per current from `corpus/currents.json`, ordered by stability (ties by pooled size). Names and
  one-line descriptions are a model's (`corpus/work/names-currents.json`) and carry the model-tag.
- In each panel: the current's share of the chosen source per bin (thick line, in the source's colour; podcasts get
  the talks-blue casing) and up to 6 core phrases (thin grey lines), on one linear scale per panel. Every drawn line
  is shaded with its 95% interval. A switch draws each line against its own peak instead, for shape only.
- A line is drawn only where it has 30 or more items in that source (the current, or the phrase). A current under 30
  shows hollow dots and no line, and its panel is faded; a phrase under 30 is not drawn, and the open view names it
  with its count ("Not drawn, under 30 papers: AI companions (21)").
- A source switch: Talks, Venue papers, arXiv, YC companies, Podcasts, Hacker News, All builder sources. A bins
  switch: Quarters, Half-years, Years. Each source allows what it can carry: venue papers years only (yearly points,
  never joined); podcasts and All builder sources half-years only (no quarter has 30 podcast episodes); the rest
  quarters or half-years. Leaving a source returns to the bins you picked.
- Tiles above the grid give the denominator of every bin, and for bursty sources the event, venue or batch that
  fills it ("2026-Q3 72 talks, Config 2026 100%"; "2026 1,648 papers, CHI 53%"). For Hacker News each tile gives the
  AI share of all stories at 150+ points as a band ("AI share 17 to 19%"). The last bin is marked as short (2026-Q4
  holds two months).
- Under every chart, ticks mark when the source's items arrive: one tick per event, venue edition or YC batch (height
  by square root of the count), plus a thin line across the months a stream (podcasts, arXiv, Hacker News, YC) covers.
- Click a panel (or Enter; arrow keys move between panels): the panel on the right opens it larger. Up to 12 core
  phrases labelled at their last drawn bin with their share, a collision pass, the denominators in words, and the
  current's items in that source grouped by bin and sorted by date, each linked to its source. Each group header says
  "325 of 736 talks, 44%". Click a bin column to list only that bin (the tooltip gives the share, its interval and
  the counts); click a phrase label to list every item in the source that carries the phrase (in the current or not,
  so the list matches the line).
- Venue papers, open view: "edition against edition", the current's share of each venue's papers in 2025 and in 2026
  (CHI against CHI, UIST against UIST), with counts.
- All builder sources (talks, YC companies, podcasts, Hacker News): each source against its own average. For each
  source where the line has 30+ items (two sources at least), its share in the half-year over its share across the
  whole window; the line is the mean of those, so 1x is its own average. Levels never meet across sources.
- It opens on the current with the most talks (Coding agents, harnesses and sandboxes), so the open view is full on load.

## What is computed, and how

`build.py` (standard library) reads `corpus/items.jsonl`, `currents.json`, `phrases.json`, the model's names, the
Hacker News month counts of all 150+ stories (`work/hn-algolia-month-counts.json`), the flag audit
(`work/ai-audit-history.json`: precision 97%, recall 87% on HN titles), `work/currents_stability.json` and
`work/history_checks.json`. It assigns each item one source (research splits into venue papers and arXiv preprints by
`track`), counts every item per source and quarter (the denominators, every item, no cap), the items of each current,
the items carrying each of the 561 core phrases, and each current's venue papers per venue and year.

Guards: the item total, every lens, every source row (n, 2025, 2026) and every lens-month match `corpus/counts.json`;
the half-year denominators match `phrases.json/items_per_lens_period`; every current's `count` per lens and half-year
matches; every core phrase's `by_quarter` matches for all five lenses (research = venue papers plus arXiv); every url
is http(s).

A share is items with the phrase (or in the current) over all items of that source in the bin, with a 95% Wilson
interval. The builder mean's interval is a normal approximation from each source's share. HN's AI share band is
[kept x precision / all, kept x precision / recall / all] per bin. A current's pooled size (shown once, in the open
view, next to the plain total) counts each item by its `pool_weight`: arXiv and Hacker News at 1,500 / stream size,
a preprint of a venue paper 0. Twins otherwise count in their own series at their own date.

`data.json` is 2.65 MB (artifact 2.73 MB): counts per source and quarter for 52 currents and 561 core phrases, item
lists for the 281 core phrases that get a line in some source (the phrase filter), events per source, and 13,816
compact item rows. Urls are stored as a prefix index plus the rest (arXiv, DOI, HN, YouTube, YC) to stay under 3 MB.

## What changed on the final corpus (2 Dec 2026)

- The size guard (6,538 items) is gone; the checks against `counts.json` replace it.
- Hacker News and arXiv are whole streams now: the "history coming" label, the greyed news, the "arXiv covers 120
  days" caveat and the "news joins later" note are gone. News is Hacker News only and joins All builder sources.
- Venue papers are yearly points with whiskers, not quarter lines, and the open view compares editions.
- The 30-item rule (was 3 items per phrase) and an interval on every line, in quarters and half-years.
- All builder sources was the plain mean of three shares; with Hacker News in, a plain mean would let talks (many
  phrases per item) outweigh HN titles (about one), so it is now each source against its own average.
- Pooled counts (the builder panels' item count, the current's pooled size) weight arXiv and HN by `pool_weight` and
  count a preprint of a venue paper once.
- Lines per source now: talks 30 currents and 79 phrase lines, venue 40 currents (as points), arXiv 49 and 191, YC
  18 and 20, podcasts 7 and 2, Hacker News 10 and 12, All builder sources 20 currents.
- Self-test updated: venue years only and no joined lines, editions shown, arXiv line and interval counts, the
  30-item rule on Hacker News phrase lines, HN band in every tile, builder mean present. Ran headless in jsdom: ok.

## What is rough

- No browser check (by brief). The self-test ran in jsdom: ok true, 10 steps. Layout, label collisions at 1280,
  how the shaded intervals look when 6 overlap in a 200 px panel, and the whisker look on yearly points are unchecked.
- Intervals are clamped at the top of the scale (the scale follows the values, not the interval tops), so a wide
  interval on a small series can be cut off. In own-peak mode it is cut more often.
- The builder mean's interval ignores the uncertainty of each source's own average and is zero-width for a source
  with no items in a bin.
- Hacker News phrase shares carry the flag's recall: the denominator misses about 13% of AI stories, so a share may
  run up to about a tenth high. Said in the caveat, not drawn.
- Only core phrases are drawn (the 12 most connected per current); with the 30-item rule many panels are sparse in
  talks, YC, podcasts and Hacker News. Drawing the current's top non-core phrases that pass 30 in the source would
  fill them.
- Labels sit at the last drawn bin; many read low for 2026-Q4 talks (76 talks, 70% of them CODE 2026).
- The Years button shows for every source and is disabled except for venue papers.
- Small panels have no axis text; their peak value is in the tooltip only.

## What it cannot show

- Who said a phrase first. A phrase needs a weighted count of 3 to exist and 30 items in a source for a line, and
  every source samples time its own way.
- A venue trend inside a year: each venue arrives once a year, and a change between years can be a change in the
  venue mix (CHI is 44% of 2025 and 53% of 2026). The edition-against-edition line is the cleaner read, with small
  counts for the small venues.
- A trend in talks across event types: 2026-Q3 is Config 2026 alone, a design conference.
- Whether lines that move together share a cause. Co-movement here is visual, with 2 to 8 points per line and no
  shuffle baseline. Currents are soft (adjusted Rand index 0.72 on 90% resamples of the voters).

## Inspired by

- The Language of Science, Moritz Stefaner (word shares per year, words that trend together):
  https://truth-and-beauty.net/projects/sciam-175-word-trends
- State of Neuroscience, Moritz Stefaner (trend as change in share): https://truth-and-beauty.net/projects/state-of-neuroscience
- What Have Language Models Learned?, Google PAIR (one switch redraws the same picture):
  https://pair.withgoogle.com/explorables/fill-in-the-blank/
- ThemeRiver, PNNL (events on the time axis):
  https://www.pnnl.gov/publications/themeriver-visualizing-thematic-changes-document-collections
