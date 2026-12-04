# Sketch B, Cluster Atlas

> Shows the corpus before the 2 Dec 2026 chapter fix: its talks still carry YouTube's automatic chapters, and its phrases, map, currents and names are the older build (`research/spoken.md`, "Automatic chapters left"). Not rebuilt.

**Question.** What sits near what, and where does HCI research sit inside what builders talk about?

**First look.** The map is the first screen: 16,967 items as 16,057 dots in their source colours (an arXiv preprint
of a venue paper sits on its paper's dot) over 64 soft cluster grounds, with 14 region outlines and labels. Cluster
labels are a code ("4b" = region 4, its second largest cluster) plus the cluster's top phrases by code; a switch turns
them into a model's names (model-tagged). The page opens with research papers lit against builder sources, both
pooled, so the grounds are shaded orange where papers are relatively more common, slate where builder sources are,
and pale grey where the two meet. The panel opens on 10a (LLMs, language models, peer review; 851 items), the larger
of the only two clusters where the two sides are within 1.3 times of each other.

## Update to the final corpus (2 Dec 2026)

What changed against the sketch built on 6,538 items:

- **Guards.** The `6538` size guard is gone. `build.py` checks against `corpus/counts.json`: the total, every lens,
  each venue row (UIST 457, of which 251 about AI and 206 not; CHI 1,417; PACM HCI 416; DIS 218; IUI 198; C&C 161),
  arXiv 6,359, Hacker News 4,696, YC and podcasts against their rows, talks split into AI Engineer, Config (with
  Schema) and Hatch, venue plus arXiv equals research. It also checks the cap: arXiv and Hacker News each pool as
  1,500 items, research pools as venue papers plus 1,500, both sides together pool as the fitted set (8,912), the
  fitted set matches map.json's `fit`, and every preprint of a venue paper sits on its paper and in its cluster.
- **Light-up list.** "Newsletter posts", "UIST posters and demos" and the second Hacker News entry (news is Hacker
  News only now, so it lit the same set as "News") are gone. "arXiv cs.HC, last 120 days" is now "arXiv cs.HC
  preprints, Jan 2025 to Nov 2026". IUI and DIS lose "main and companion". News is "Hacker News stories, 150+ points".
- **Research against builders uses rule 2.** A side that pools sources of different sizes (research, builder
  sources, all items) weighs each item by `pool_weight`: arXiv 1,500 / 5,449 = 0.2753 per paper, Hacker News 1,500 /
  4,696 = 0.3194 per story, a preprint of a venue paper 0 (it counts once, as its venue paper), every other item 1.
  Research pools as 4,367, builders as 4,545, all items as 8,912. A single source counts every one of its items
  (arXiv alone counts its 910 preprints of venue papers too: within its own series they are arXiv papers). The old
  builder side was the plain mean of four source shares; now both sides follow the same pooled rule. The panel line
  shows the pooled share and, under it, each stream's raw count of its own total.
  How much the choice moves the picture: against the old equal-weight builders, or against unweighted research, the
  cluster ratios rank the same (Spearman 0.995 and 0.996) and no cluster changes side. The map is strongly split:
  2 of 64 clusters are within 1.3 times, 34 lean 8 times or more to one side.
- **Source mix.** The bar in the panel and the tooltip is pooled (same weights). The rows below it split research
  into venue papers and arXiv preprints and show each as a share of its own source's total (rule 1).
- **Grounds.** Each cluster's items are binned with their pooled weight, so arXiv and Hacker News do not set a
  ground's size by stream size. 12,537 of 16,057 dots (78%) sit inside their own cluster's outline (was 80%); per
  cluster from 8% (4g, rust and self-improvement: most of its dots are placed items that scatter) to 99%.
- **Thin clusters.** Hatched when the two sides together have fewer than 8 pooled items.
- **Dots switch.** "Every item" (default) or "Fitted set" (the 8,912 items the map was fitted on, with arXiv and
  Hacker News at 1,500 each). Every item shows the streams at their real size; the fitted set shows the balance the
  wash uses.
- **Twins.** A venue paper with an arXiv preprint is one dot and one row; the row links the preprint, and the dot
  lights when either is lit. The preprints ship without titles to save space.
- **Phrases.** The chips' counts and the log-odds come from map.json, which counts them in the fitted set; the panel
  says so.
- **Time and Hacker News.** The "news has only Sep to Nov 2026, arXiv only 120 days" text is gone. The footer says the
  map pools Jan 2025 to Nov 2026, that HN and arXiv run evenly, and that the map cannot say whether a cluster is
  rising. It also says the HN flag finds about 87% of AI stories by title. The page shows no AI share, so no band is
  needed here.
- **Data.** `data.json` is 2.54 MB (links stored as a prefix plus suffix, titles cut at 150 characters); the page is
  2.61 MB.

## What is computed and how

`build.py` (venv: numpy, scipy, contourpy) reads `corpus/map.json`, `items.jsonl`, `phrases.json`, `counts.json`
and `work/names-map.json`, runs the guards above and writes `data.json`.

- **Grounds (cluster territories).** Each cluster's items, weighted as above, are binned on a 212 x 212 grid over the
  map and smoothed with a Gaussian (sigma 2 cells). A cell goes to the cluster that is densest there, if the total
  density is above a floor. Each cluster's cells are smoothed again and traced at 0.5 with contourpy, so neighbours
  share an edge. Regions are traced the same way from the union of their clusters. The clusters come from a 10D UMAP
  and Ward fitted on the capped set; the map is a separate 2D UMAP; the other 8,055 items were placed on it.
- **Cluster codes.** Region number (1 to 14) plus a letter by size within the region.
- **Labels by code.** The top phrase by log-odds (from `map.json`), then the next phrases that share no word stem with
  those picked, multi-word phrases first.
- **The comparison (the fill-in-the-blank sentence).** "Light up [A] and shade each cluster by how common they are,
  against [B]." For each cluster, A's share in it divided by B's share in it, each against its own total, pooled
  sides weighted. Each share adds half an item per cluster. The wash is diverging: A's source colour, a neutral grey at
  even, slate for B (or B's colour when it is a different source family); full strength at 8 times.
- **Share per cluster.** When something is lit, each placed label carries the share of all lit items (pooled when the
  side is pooled) that sit in that cluster (for UIST main: 82 of 457 sit in 6f).
- **Panel.** Cluster code, phrases by code, the model's name and line (tagged), the source mix, the A against B lines
  with numerators and denominators, the top 14 phrases with counts, central items per source (from `map.json`, 3 per
  source, linked), then the cluster's items with the lit ones first (12, or all).
- **Default selection.** The largest cluster where pooled research and builder shares are within 1.3 times (10a).

## What is rough

- Label fit: in the headless run with estimated text widths 53 of 64 cluster labels were placed and 11 left off, 0
  overlaps (hover and keyboard still name them). The lead's browser run gives the real number in
  `atlasSelfTest().labels`.
- With every item drawn, arXiv's 6,359 orange dots fill the research regions; the wash is weighted but the dots are
  not. The "Fitted set" switch is the counterweight, not a fix.
- The orange wash under orange research dots lowers their contrast on research-heavy ground.
- The extremes are extreme: only 2 of 64 clusters are within 1.3 times, 34 are 8 times or more one-sided. That is
  partly real and partly the per-source centring of the embedding space.
- No zoom; on an 880 px map 16,057 dots crowd and small clusters are hard to hit.
- Single podcast shows and single AI Engineer events are not in the light-up list.
- Not opened in a browser by the builder (as briefed). A headless DOM run (linkedom with canvas stubs) ran all page
  scripts and `atlasSelfTest()`: ok, 11 steps, 0 errors, 0 label overlaps. Steps: at rest, the pooled totals (4,367,
  4,545, 8,912), UIST lit, names, a label click, ground hover and click, a dot click, show all, the dots switch, the
  keyboard, the other blank and the plain map.

## What it cannot show

- Time. The map pools Jan 2025 to Nov 2026. HN and arXiv run evenly, but talks come in conference bursts, YC in
  batches, venue papers once a year, podcasts capped per show and quarter. A source's position mixes its topics with
  its sampling. A last-three-months view would need the placed items filtered by date, which this sketch does not do.
- Exact borders. 22% of dots sit outside their own cluster's ground.
- Meaning beyond wording: near means a similar one line (title, YC one-liner, HN title).
- What a talk said. Talks are titles plus the channel's description.

## Method questions for publishing

- Cluster stability is unknown (membership under resampled UMAP and Ward runs, and under other arXiv and HN draws for
  the fitted set), as was measured for the currents. The grounds would be more honest with it.
- 4g shows that placed items can scatter far from their cluster's ground: 5 of 59 dots sit inside it. A placed
  item's cluster is the majority of its 10 nearest fitted items in 10D; its 2D place comes from a separate transform.
- Pooled against equal-weight builder sides gave the same picture here (above). If a later map is less split, the
  choice may matter and both should be shown.
