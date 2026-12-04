# Inspiration for the AI canon atlas

This is a working list of 83 visualizations, tools, papers and essays that can shape the nine
design proposals for the AI canon atlas. Six research agents found them on 30 Nov 2026. Each
entry says what the work does, the one idea worth borrowing, and how it could map onto this
corpus: 1,359 AI Engineer talks known by title only, 2,591 HCI papers with abstracts, 957 news
items from 90 days, and 59 themes and 14 currents grouped by a model.

**How the links were checked.** On 30 Nov 2026 every find page and every preview image was
opened again with `curl` (a normal browser user agent, a 20 second timeout, redirects followed).
Anything that did not answer 200 was tried again with WebFetch. All 83 find pages and all 57
image URLs answered 200, so no find was dropped for a dead link. The links inside the
descriptions and in "Leads not followed" were checked the same way. The full log, 260 rows, is
in [links-checked.tsv](links-checked.tsv).

**Read with these in mind.**

- Two finds turned up in two clusters (Parallel Tag Clouds and vitaLITy). Each appears once,
  with a pointer from the other cluster.
- A few pages are JavaScript apps that a text fetch cannot render (Architecture Archive, Places &
  Spaces, the NeurIPS map). The researchers read their code or data files instead, and say so.
  No browser was used in this run. Arena is the Internet Archive copy from 28 Nov 2026, because
  the live site served a bot check.
- 24 preview images are saved under `img/` for reference. The rest link to the maker's own
  preview image. All images belong to their makers.
- "Fit" lines are ideas, not findings. Where a Fit line quotes the corpus (an item id, a count,
  a view number), it was checked against `data/` on 30 Nov 2026.

| Cluster | Finds |
| --- | --- |
| 1. Moritz Stefaner and studio practice near him | 14 |
| 2. Generous interfaces and collection browsing | 14 |
| 3. Explorable explanations and interface essays | 14 |
| 4. Tools for exploring literature | 14 |
| 5. HCI and VIS research on exploring scholarly and text corpora | 14 |
| 6. How the AI field charts itself | 13 |

At the end: [Patterns worth borrowing](#patterns-worth-borrowing) (15 ideas that cut across the
finds) and [Leads not followed](#leads-not-followed).

---

## 1. Moritz Stefaner and studio practice near him

### 1.1 State of Neuroscience (semantic trend map)

[State of Neuroscience, by Moritz Stefaner with The Transmitter and World Wide Neuro](https://truth-and-beauty.net/projects/state-of-neuroscience). 2025. Project.

![State of Neuroscience: a terrain of terms with a trend overlay](img/stefaner-state-of-neuroscience.jpg)

Maps about 346,000 neuroscience abstracts from 1975 to 2024. An LLM pulled up to 10 keywords
from each abstract. UMAP places terms that often appear together near each other, on a
topographic "hill" terrain where height and type size show publication count. A colour overlay
marks trending areas: how a term's share of publications changed in the past five years against
the five before. The [live site](https://stateofneuroscience.thetransmitter.org/) leads with
three computed findings (most prevalent, steepest rise, newest keyword) and offers search, a
Trends page with ranked lists, and a stream of term shifts. Its methods page states caveats, for
example that umbrella terms group their subterms.

**Borrow:** a meaning-based terrain of terms with a "trend heat" layer measured as change in
share, not raw counts, plus three headline findings computed by code above the map so the page
reads in 30 seconds.

**Fit:** the closest existing analogue to our corpus: abstracts plus model-made structure.
Extract terms from the 2,591 abstracts and 1,359 talk titles with local TF-IDF or noun phrases,
then lay them out by co-occurrence. Draw talks (blue) and research (orange) as two density
overlays on one terrain, so readers see where builder and HCI vocabulary overlap or sit apart.
Colour the trend as change in share within a lens between 2025 and 2026 venue papers. Leave
arXiv out or label it separately, because it inflates 2026-H2. Lead with three headline facts
such as "steepest rise in talks" and "newest term in research".

### 1.2 Elastic Lists

[Elastic Lists, by Moritz Stefaner](https://moritz.stefaner.eu/projects/elastic-lists/). 2007. Tool.

![Elastic Lists facet browser on Nobel Prize data](img/stefaner-elastic-lists.gif)

A facet browser. Each facet is a list, and clicking any number of entries filters the data to
that combination, so you never reach zero results. Row size shows each value's share.
Brightness marks "characteristic" values that are more frequent in the current filter than
overall. Filtering is animated, filtered-out values stay visible as flat lines, and optional
sparklines show each value over time. The Nobel Prize demo is described in the
[2007 blog post](https://well-formed-data.net/archives/54/elastic-lists).

**Borrow:** show which values are over-represented. Once a filter is set, light up the facet
values whose share is higher than in the whole corpus (a lift ratio), and give each value a
small sparkline over time.

**Fit:** facets are lens, source (CHI, UIST, CSCW, DIS, IUI, C&C, arXiv, each AI Engineer event,
HN, each newsletter, Bluesky), half-year, theme and current (both grouped by a model). Click a
current such as "Generation is cheap, understanding is expensive" and the venues, conferences and
themes that over-index on it light up. Sparklines show shares within lens and period, not counts.
The item list underneath links each row to its source. This answers "which venue or conference
carries what".

### 1.3 The Language of Science (175 years of Scientific American)

[The Language of Science, by Moritz Stefaner for Scientific American (art direction Jen Christiansen)](https://truth-and-beauty.net/projects/sciam-175-word-trends). 2020. Project.

Image: [project preview](https://truth-and-beauty.net/og/projects/sciam-175-word-trends.jpg)

Analyses 5,107 issues (about 110 million words) using each word's share of the text per year,
not raw counts. In print it is a stacked "sediment layers" overview, small line charts of each
year's top-peaking word, and curated pairs of words that trend together or in opposite
directions. The interactive version lists the top-peaking word for each year as you scroll,
searches more than 4,000 terms, and tapping a term reveals words with similar or flipped curves.

**Borrow:** "show words with a similar or flipped curve": picking a term surfaces its look-alikes
and opposites. Also one top-peaking word per period as a quick, scannable spine.

**Fit:** for each AI Engineer conference, and each venue-year in research, compute the title or
abstract word that peaks most against the corpus baseline, giving a scrollable spine of "the word
of each event". Clicking a term shows terms whose share curve matches or opposes it, across
lenses: a term rising in talks while it stays flat in HCI. Use per-conference buckets, not
months, because talks cluster at event dates.

### 1.4 Well-formed eigenfactor

[Well-formed eigenfactor, by Moritz Stefaner with the Bergstrom Lab (Rosvall, West, Bergstrom)](https://truth-and-beauty.net/projects/well-formed-eigenfactor). 2009. Project.

Image: [project preview](https://truth-and-beauty.net/og/projects/well-formed-eigenfactor.jpg)

Four views of citation flow between 400 journals (about 13,000 citation edges): a radial view
with hierarchical edge bundling; an alluvial diagram of how journals' scores and cluster
membership change year to year, where clicking a journal highlights its path through all its
clusters; a treemap with "magnetic pins" for citation flow; and a map that places journals that
cite each other close together, with a draggable magnification lens.

**Borrow:** the alluvial diagram with click-to-trace: select one thing and its path through the
groupings over time lights up. Second, the draggable magnifier lens over a dense map.

**Fit:** an alluvial view from half-year to theme to current, or lens to theme to current. Click a
current and its themes and items light up across 2025-H1 to 2026-H2. Bar heights are shares
within lens and period, with the denominator stated. A magnifier lens suits a dense 2D layout of
all 4,907 items, letting readers read titles without zooming the whole page.

### 1.5 Visual Funding Portfolios

[Visual Funding Portfolios, by Moritz Stefaner for Uberresearch](https://truth-and-beauty.net/projects/visual-funding-portfolios). 2014. Project.

![Visual Funding Portfolios: one base map repeated per funder](img/stefaner-visual-funding-portfolios.jpg)

One base map of the 50 most-used funding categories. Bubble size is the grant amount, and
position comes from multidimensional scaling, so topics backed by the same funders sit together:
general topics in the centre, specific ones at the edge. The same base map is repeated as small
multiples ("petri dishes"), one per funder, to compare funding profiles at a glance.

**Borrow:** one fixed base map of topics, repeated as small multiples per source, so each
source's centre of gravity and spread can be compared by eye.

**Fit:** lay out the 59 themes (or 14 currents) once, then draw one dish per source: CHI, UIST,
CSCW/PACM, DIS, IUI, C&C, arXiv cs.HC, each AI Engineer event, HN, newsletters, Bluesky. Readers
see which venue concentrates where and which themes no venue touches. Bubble area is the share of
that source's items. Lens colours stay fixed, so rely on position and labels, not colour.

### 1.6 Waves of Interest

[Waves of Interest, by Moritz Stefaner with Google News Initiative (Simon Rogers, Alberto Cairo), Destry Sibley, Philippe Riviere](https://truth-and-beauty.net/projects/waves-of-interest). 2020, updated 2024. Project.

Uses 17 years of Google Trends data to ask which political topics rise in US election years and
when. A list of top rising topics sits next to a chart of how each one unfolded, so you see
"where we are in the attention cycle". It contrasts the flat issue curves of 2008 and 2012 with
the spikiness of 2020 to show that attention shifts faster now.

**Borrow:** a list of top rising topics, each row opening its full curve, framed as "where are we
in the attention cycle". Second, compare how spiky attention is between sources, not just its
level.

**Fit:** news is daily and spiky (HN points as amplitude), talks move per conference, research per
venue-year. For each current, show the news wave next to the slower talk and research shares and
ask where the current sits in its cycle. A "spikiness" measure per lens, computed by code, shows
the different paces. State plainly that news covers only 2026-H2.

### 1.7 Notabilia

[Notabilia, by Moritz Stefaner with Dario Taraborelli and Giovanni Luca Ciampaglia](https://truth-and-beauty.net/projects/notabilia). 2011. Project.

Shows the 100 longest Wikipedia deletion discussions as threads growing from one shared root.
Each "keep" vote adds a green segment leaning left and each "delete" vote a red segment leaning
right, with segment length and angle shrinking as the discussion goes on. The result is a forest
of curling threads whose shapes show how each debate swung.

**Borrow:** one thread per conversation, whose direction is the running balance between two
sides. A single strong metaphor that reads as a forest in seconds.

**Fit:** one thread per current (14). Walk its items by half-year and lean each segment toward
industry (talks and news) or research by the lens share in that step. The ends show which
currents drifted toward builders and which toward HCI. Compute lean from shares within lens and
period, and link each thread to the current's key items.

### 1.8 OECD Better Life Index

[OECD Better Life Index, by Moritz Stefaner with Raureif and Dominikus Baur](https://truth-and-beauty.net/projects/oecd-better-life-index). 2010. Project.

Image: [project preview](https://truth-and-beauty.net/og/projects/oecd-better-life-index.jpg)

Each country is a flower and each of 11 well-being topics is a petal, with petal length showing
the score. Readers set a weight for each topic: the weighted petal grows broader, totals change,
and the flowers re-rank by height. Personal indexes can be shared.

**Borrow:** weights set by the reader re-rank a set live, with the weights visible inside each
item's glyph so the ranking explains itself.

**Fit:** a "what to read first" view for a current or theme. The reader weights signals computed
by code: talk views, paper cites (where they exist), HN points, recency, closeness to the theme,
and whether the model chose it as a key item. Each item is a small glyph whose petals are those
signals, and the list re-sorts. Rank within each lens, since views and cites are different scales
and arXiv has no cites.

### 1.9 Worlds, not stories

[Worlds, not stories, by Moritz Stefaner](https://well-formed-data.net/archives/1027/worlds-not-stories). 2014. Essay.

Argues that visualization's greatest value is as a "macroscope": new glasses for seeing complex
systems. The designer is always an author making editorial choices. Rather than over-stressing
storytelling, a serious visualization should expose "the complexity, the inner contradictions,
the manifold nature" of a topic, and turn the audience into "fellow travellers". It ends: "Let's
tell worlds, not stories."

**Borrow:** a stance for the whole site. Open each page with one authored view, but make it a
world to explore, and show the contradictions instead of smoothing them over.

**Fit:** every current in `currents.json` carries `industry`, `research` and `gap` text, which
are its contradictions. Put them side by side with the items behind each side, so readers can
check the model's claim. Name the authorship plainly ("grouped by a model", "computed by code").

### 1.10 Data Stories 134: Visualizing Uncertainty with Jessica Hullman and Matthew Kay

[Data Stories episode 134, by Moritz Stefaner and Enrico Bertini](https://archive.datastori.es/episode/134). Year not stated on the page. Podcast with transcript.

Stefaner asks why we should show uncertainty at all rather than "the best estimate … in a nice
and crisp way" with an asterisk. Examples include unemployment changes reported without their
error, and an election "needle" that acted as a hypothetical outcome plot. The conclusion: the
right technique depends on the task and the metaphor.

**Borrow:** show what kind of uncertainty there is, not an asterisk: hypothetical outcome plots or
resampled ranges that let readers feel how much a number could move.

**Fit:** two uncertainties matter here. First, thin periods: the "Generation is cheap" current
has only 9 talks in 2025-H2, so bootstrapped share ranges would show how much small periods can
swing. Second, the model's clustering: compute how well each item fits its theme (similarity to
its theme's centre against the nearest other theme) and draw borderline items as fuzzy or shared.

### 1.11 Dive into Intangible Cultural Heritage

[Intangible Cultural Heritage, by Nadieh Bremer (Visual Cinnamon) for UNESCO](https://www.visualcinnamon.com/portfolio/intangible-cultural-heritage/). 2018. Project.

Image: [project preview](https://www.visualcinnamon.com//img/portfolio/2018/intangible-cultural-heritage/intangible_cultural_heritage_feature.png)

Four interactive views of UNESCO's list of cultural elements and how they connect through
regions, countries, sites and concepts. The main "Constellation" untangles a network of 2,000
elements and 15,000 connections with community detection and a multi-step layout. Three sibling
views (Biome, Domain, Threats) share the same circular style. The
[UNESCO page](https://ich.unesco.org/en/dive) also offers plain listings.

**Borrow:** a constellation of items and concept nodes, untangled into a readable layout, with
sibling views in one shared style and a plain list for readers who want text.

**Fit:** currents and themes as concept nodes, items as small dots in lens colours, edges from
item to theme to current, laid out by current, so cross-lens currents visibly pull talks, papers
and news together. Sibling views: "by venue" and "by half-year". Show key items first to avoid a
hairball, and keep a list one click away.

### 1.12 An Interactive Visualization of Every Line in Hamilton

[Every Line in Hamilton, by Shirley Wu (Data Sketches, published by The Pudding)](https://www.datasketch.es/project/an-interactive-visualization-of-every-line-in-hamilton). 2017. Project.

![Every Line in Hamilton: dots per line grouped by song](img/stefaner-hamilton-wu.png)

Groups every line of the musical by singer into dots, with songs as small-multiple clusters.
Readers filter by characters, conversations and recurring themes. Each filter chip has four
states, including "can no longer be selected" (dotted outline), so you see which combinations
still exist. A guided story eases readers in before free filtering, and the page says that what
disappears is "just as interesting as the songs that are left". The published piece is on
[The Pudding](https://pudding.cool/2017/03/hamilton/).

**Borrow:** filter chips with visible states (selected, highlighted by another filter, available,
impossible), so readers see co-occurrence while they filter. Also a short guided intro that
hands over to free exploration.

**Fit:** the 14 currents (or 59 themes) as small-multiple clusters of item dots in lens colours.
Filters: source or venue, lens, half-year, title words. When a filter leaves a theme or venue
empty, its chip goes dotted, which shows what the two sides do not share. That gap is itself a
finding. Each dot opens its source link.

### 1.13 655 Frustrations Doing Data Visualization

[655 Frustrations, by Shirley Wu (Data Sketches)](https://www.datasketch.es/project/655-frustrations-doing-data-visualization). 2017. Project.

Image: [project banner](https://cdn.prod.website-files.com/5fa9d88da1855554db37b1e1/5fc6300c44a903f1ae3c199c_10%20banner.png)

Explores 981 responses to a data visualization community survey. Bar charts of open answers
taught her nothing, so she drew each respondent as a dot in a split beeswarm: those reporting a
frustration "drip down" below a central box plot, those without rise above it. A dropdown changes
the question, and a brush filters respondents so their written answers can be read.

**Borrow:** one dot per item in a beeswarm split by a yes/no attribute, with a brush that reveals
the actual text of the selected items, not another aggregate.

**Fit:** one dot per paper along cites (the 1,596 venue papers with `cites`) or per talk along
views (log scale). Split above or below by whether the item belongs to a chosen current, or by
lens. Brushing lists the titles and abstracts with links. This keeps the review grounded in items
while still showing distributions.

### 1.14 Architecture Archive (Het Nieuwe Instituut)

[Architecture Archive, by Jan Willem Tulp (TULP interactive)](https://data.hetnieuweinstituut.nl/jwtulp/). Year not stated. Project.

The [TULP interactive](https://tulpinteractive.com/) portfolio calls it "an interactive
visualization of the contents and structure" of a large architecture and urban planning archive.
The app is a JavaScript shell with two linked parts: "Inhoud" (contents), a selected-word view,
and "Structuur" (structure), the archive's network. Its code and data, read without rendering,
split terms into "begint met…" (starts with) and "eindigt op…" (ends with) fragments, list top
terms per archive, and say "click the line to select another archive".

**Borrow:** a word explorer that splits terms into what comes before and after a chosen
fragment, linked to a structure view showing where those words live in the collection.

**Fit:** talk titles are formulaic ("Building X with Y", "X for agents"). Pick "agents" and see
the "… agents" and "agents …" phrases, each linking to its talks. A second pane shows which
conference, theme or current those talks belong to, and the same phrase can be checked in
research titles. It works on titles only, so it claims nothing about what a talk said.

---

## 2. Generous interfaces and collection browsing

### 2.1 Generous Interfaces for Digital Cultural Collections

[Generous Interfaces, by Mitchell Whitelaw (Digital Humanities Quarterly 9:1)](https://dhq.digitalhumanities.org/vol/9/1/000205/000205.html). 2015. Paper.

Argues that search is "ungenerous: it withholds information, and demands a query", and that
collections need rich, browsable overviews that show their scale and texture. It documents Manly
Images (about 7,000 photos grouped by decade and title terms into a mosaic of tiles sized by
count, with previews that change over time), Australian Prints + Printmaking and Discover the
Queenslander.

**Borrow:** show first, don't ask. The first screen is a mosaic of the whole corpus. Each tile is
a group sized by its count and cycles through real items from that group. The leftover group is
shown and named honestly: Whitelaw calls his "others" tile "a false unity".

**Fit:** open the atlas on a mosaic of all 59 themes. Tiles use the three lens colours, area
equals item count, and each tile cycles real titles. A click slides out the items with source
links. The "Other" themes (news 313 items, research 130, talks 74) get their own labelled tiles,
flagged as catch-alls instead of hidden. Labels say "grouped by a model".

### 2.2 Explore Australian Prints + Printmaking (Decade Summary)

[Explore Australian Prints + Printmaking, by Mitchell Whitelaw with Ben Ennis Butler, for the National Gallery of Australia](https://mtchl.net/explore-australian-prints-printmaking/). 2013. Project.

![Decade Summary: one row per decade, split by print type](img/generous-prints-decade-summary.jpg)

Generous interfaces to about 40,000 prints by 4,000+ artists (the
[live explorer](https://www.printsandprintmaking.gov.au/explore/) still opens). Decade Summary
shows one row per decade, a bar split into print types, plus an "ND" (no date) row. Clicking a
segment fills a side grid with thumbnails of those works, and the hovered work appears large, so
three scales show at once.

**Borrow:** the bar segment is the query. One row per period, split by category. Clicking a
segment opens the actual items beside it, with a large preview of the one under the cursor, so
overview, list and item share one screen.

**Fit:** rows are half-years per lens, segments are themes or currents. Segment length is the
share within that lens and period, with the denominator printed on the row. A click lists titles
with source, venue and date. An explicit "not covered" row, like their ND row, shows where a lens
has no data (news exists only in 2026-H2).

### 2.3 Asia Art Archive Bibliography Interfaces (People, Places, Clusters)

[Asia Art Archive Bibliography, by Mitchell Whitelaw for Asia Art Archive](https://mtchl.net/asia-art-archive-bibliography/). 2015. Project.

Image: [Places view](https://mtchl.net/assets/aaa-bibliography-places.jpg)

Generous interfaces to a multilingual, annotated bibliography of 12,000+ entries on South Asian
art writing. Three views (the [live page](http://aaabibliography.org/explore/) still opens, over
http only): People (authors, their periodicals, keywords by language), Places (a map filtered by
location or decade), and Clusters (a faceted timeline you can slice by language, place or
publication type; selecting a segment shows the entries).

**Borrow:** a bibliography seen through linked views of who, where and when. The timeline can be
re-sliced by any facet, and any segment drops you into the entries. The closest existing
precedent to a literature review you can play with.

**Fit:** "People" becomes venues and sources (CHI, UIST, arXiv cs.HC, the AI Engineer events,
Hacker News, the newsletters). "Clusters" becomes a faceted timeline re-sliced by lens, venue,
theme or current, each segment listing items and links. "Places" does not apply; currents take
its slot as the third view.

### 2.4 The Information Flaneur: A Fresh Look at Information Seeking

[The Information Flaneur, by Marian Dörk, Sheelagh Carpendale, Carey Williamson (CHI 2011)](https://mariandoerk.de/informationflaneur/chi2011.pdf). 2011. Paper.

Uses the urban flaneur as a model for "curious, creative, and critical" information seeking, as
opposed to task-driven search. It frames seeking as "a continuum between horizontal exploration
and vertical immersion" and proposes "explorability" as a design principle.

**Borrow:** two explicit modes and an easy step between them. Horizontal: skim across the whole
space, wide and shallow. Vertical: sink into one item or group, narrow and deep. Neither mode is
a dead end.

**Fit:** horizontal is the overview across lenses, themes and currents. Vertical is one current's
`reading` paragraph, its key items and their abstracts. This fits "grasp in 30 seconds, then dig"
and can frame the site intro: each proposal says which mode it serves and how you move to the
other.

### 2.5 PivotPaths: Strolling through Faceted Information Spaces

[PivotPaths, by Marian Dörk, Nathalie Henry Riche, Gonzalo Ramos, Susan Dumais (Microsoft Research; IEEE InfoVis 2012)](https://mariandoerk.de/pivotpaths/). 2012. Project.

![PivotPaths: authors above, papers in the middle, keywords below](img/generous-pivotpaths.png)

A faceted view, tested in a two-week deployment on a large database of academic publications.
Papers sit in a middle row, authors above and keywords below, joined by curved paths. Each facet
value sits at the average position of its papers. Clicking any author, keyword or paper "pivots"
to it with an animated transition, and a dropdown sorts papers (for example "most cited").

**Borrow:** three tiers (people above, items in the middle, concepts below) joined by curves, plus
the pivot: click any value to make it the new anchor, animated so you see what stayed and what
moved.

**Fit:** the middle row holds the items of one current or theme. Above are sources and venues;
below are themes from the three lenses. Pivoting on a theme shows its items and the currents that
touch it; pivoting on a venue shows what it carries. Sort by cites or views. The data has no
authors or citation links, so venues and themes stand in for authors and keywords.

### 2.6 Monadic Exploration: Seeing the Whole Through Its Parts

[Monadic Exploration, by Marian Dörk, Rob Comber, Martyn Dade-Robertson (CHI 2014; UCLAB)](https://uclab.fh-potsdam.de/projects/monadic-exploration). 2014. Paper.

Image: [project preview](https://uclab.fh-potsdam.de/media/pages/projects/monadic-exploration/9be795be95-1749563876/screenshot-2025-06-04-alle-10.51.39-1200x630-crop-q90.png)

An interface to a highly cross-referenced book (Beautiful Trouble) that drops the split between
overview and detail. Well-connected elements shift toward the centre. A search term moves
elements by relevance, hovering highlights neighbours, and selecting an element rearranges the
rest of the collection by how strongly each part is attracted to it.

**Borrow:** no separate detail page. Selecting one element re-lays the whole collection around
it, so you always see the whole from the point of view of one part.

**Fit:** select a current or a key item, and all 59 themes and their items rearrange radially by
how strongly they tie to it, using real links in the data (current to themes in
`currents.json`, theme to item ids). No invented similarity.

### 2.7 VIKUS Viewer (grown out of Past Visions)

[VIKUS Viewer, by Christopher Pietsch with Katrin Glinka and Marian Dörk, UCLAB FH Potsdam (open source)](https://uclab.fh-potsdam.de/projects/vikus-viewer). 2016 to 2018. Tool.

![VIKUS Viewer: a timeline histogram built from the items](img/generous-vikus-viewer.png)

Sets thousands of items on a zoomable canvas by date, so you see the collection "as a whole in
the form of a histogram comprised of the very items in the collection". Historical events
annotate the timeline. A keyword list along the top shows how often each theme occurs and works
as a filter. Zooming in reaches high-resolution detail. Instances include 6,905 drawings by
Frederick William IV, Goethe's library, and 5,949 Women's March protest signs.

**Borrow:** a histogram built from the items themselves. Each bar is a stack of real items, so the
overview is also the navigation. A keyword bar with counts filters the stacks in place, and zoom
goes from bars to readable cards.

**Fit:** x is the month for talks and the week for papers and news, one small card per item in
lens colour. The keyword row lists themes or currents with counts. Event labels mark the
conference dates (Summit NY 2025, World's Fair 2025 and 2026, CODE, Europe 2026), which explains
why talks cluster and makes the sampling caveat visible. Title-only talks still work as cards.

### 2.8 COINS: a journey through a rich cultural collection

[COINS, by Flavio Gortana, Franziska von Tenspolde, Daniela Guhlmann, Marian Dörk (UCLAB with Münzkabinett Berlin)](https://uclab.fh-potsdam.de/projects/coins). 2017 to 2018. Project.

Image: [project preview](https://uclab.fh-potsdam.de/media/pages/projects/coins/810701fdc2-1749563845/coins1-1200x630-crop-q90.png)

Takes a coin collection off the usual grid and lays it out by origin, material, period, weight
and size. Coins form piles (one per metal or country) or a stream over time, which a second
dimension can split. Every layout is built from the coin images, and changing a parameter makes
every coin glide to its new place. Silver at the Information is Beautiful Awards 2018.

**Borrow:** the same marks in many arrangements: piles by category and streams over time, built
from the items and animated between layouts, so a reader can follow one item from view to view.

**Fit:** all items as dots, piled by lens, then venue, then current, or streamed by half-year and
split by lens. A selected current's items stay highlighted as they move. Streams use shares
within lens and period.

### 2.9 Visualizing the German Digital Library ("One view is not enough")

[DDB visualisiert, by Christopher Pietsch with Christian Bernhardt, Gabriel Credico, Marian Dörk (UCLAB)](https://chrispie.com/projects/ddb/). 2014, paper 2017. Project.

Image: [timeline view](https://chrispie.com/_astro/timeline.CemHaTlc_Z2d4iam.jpeg)

Lays out millions of digitized objects by era and heritage sector instead of behind a search box.
Selecting a time span brings up the most common keywords, places, people and organizations of
those years: "patterns of an era rather than a page of search results". The related
[GEI-Digital Visualized](https://uclab.fh-potsdam.de/projects/gei-digital-visualized) adds a
timeline that shrinks into a small sticky widget whose filter carries into a map, a comparison
table and a tag view.

**Borrow:** brush a time span and get a profile of that period (top terms, sources, standout
items) instead of a result list. Several partial views share one sticky time filter.

**Fit:** brush any span, such as 2026-H2 or the last 90 days, to get top themes per lens, top
sources, most-cited papers, most-viewed talks and highest-point HN stories in that window, each
linked. Rankings must say what the denominator is in each window.

### 2.10 A Visual Exploration of Two Museum Collections

[Two Museum Collections, by Christopher Pietsch with Mark-Jan Bludau, Viktoria Brüggemann, Marian Dörk et al. (UCLAB with SMB Berlin, museum4punkt0)](https://chrispie.com/projects/smb/). 2020. Project.

![Two museum collections in one similarity space, with hand-drawn labels](img/generous-smb-two-collections.jpg)

Puts 5,140 objects from two Berlin museums into one space arranged by visual and textual
similarity (image features joined with multilingual sentence embeddings of titles, reduced to 2D
with UMAP). Keywords hand-drawn by collection experts float over the machine-made layout.
Selecting an object opens a trail of the most similar objects whose connecting thread swings
wider as similarity drops.

**Borrow:** first, human-written labels over a machine layout, so readers can tell an algorithm's
arrangement from an annotation. Second, a similarity trail whose line visibly widens as
neighbours get less similar, which is honest about distance.

**Fit:** embed research abstracts and talk and news titles with a free local model and run UMAP.
All three lenses share one space, so a talk lands next to papers on the same subject. Theme and
current names float as labels marked "grouped by a model". Clicking a talk shows a trail of the
nearest papers and news. Risk: talks have titles only, so their positions are weaker; the page
must say so.

### 2.11 Science Paths (Career Paths)

[Science Paths, by Kim Albrecht with Roberta Sinatra, Dashun Wang, Pierre Deville, Chaoming Song, Albert-László Barabási](http://sciencepaths.kimalbrecht.com/). 2016. Project.

Image: [project preview](https://kimalbrecht.com/img/projects/kim-albrecht-visualization-science-paths.jpg)

Shows the citation records of thousands of scientists from seven fields, behind the "random
impact rule" paper in Science. Each career is a row, each paper an arc whose height is its
impact, so careers stack into a "sea" of peaks. Controls switch the discipline, sort by
citations, h-index or number of papers, and filter the range of each measure.

**Borrow:** many thin rows stacked into one dense field, each item an arc as high as its count,
with sort-by and range filters, so the texture of the peaks is readable at a glance.

**Fit:** one row per research theme (20) or venue (7), each paper an arc at its date with height
set by cites on a log scale. A separate talks panel uses YouTube views. Captions must say that
cites for 2025 and 2026 papers mostly reflect age, that arXiv items have none, and that views and
cites are different units, never on one axis.

### 2.12 Artificial Worldviews

[Artificial Worldviews, by Kim Albrecht, metaLAB (at) Harvard & Berlin](https://kimalbrecht.com/item/artificial-worldviews/). 2022 to 2025. Project.

Image: [full map](https://kimalbrecht.com/img/projects/artificial-worldviews-full-map-kim-albrecht.jpg)

Asked GPT-3.5 about its own knowledge in 1,764 recursive prompts, starting with "Create a dataset
in table format about the categories of all the knowledge you have", and mapped the fields,
people, objects and places it returned as a network. The
[project site](https://artificial-worldviews.kimalbrecht.com/) and a
[Nightingale essay](https://nightingaledvs.com/visualizing-chatgpts-worldview/) explain that field
labels sit on curves fitted to each group's points, and that t-SNE, LDA and UMAP were "rather
unsuccessful". The project states that the data "does not represent an unbiased picture".

**Borrow:** make the model-made taxonomy the subject and say so on the map. Labels follow the
shape of each group, and the framing text names what shaped the data.

**Fit:** a close match, because the 59 themes and 14 currents are Claude's clustering. Present the
themes as "how a model sorted this field" with the same honesty: the legend says "grouped by a
model", the one unassigned research item and the "Other" themes are visible, and every region
opens to its real items and links.

### 2.13 Data Items: A Fashion Landscape

[Data Items, by Giorgia Lupi / Accurat for MoMA's "Items: Is Fashion Modern?"](https://giorgialupi.com/data-items-a-fashion-landscape-at-the-museum-of-modern-art). 2017. Project.

Image: [the wall piece](http://static1.squarespace.com/static/550de105e4b05c49fa2bba03/t/5c8a7001b208fc82afe912d7/1552576519254/_DSC0538.jpg?format=1500w)

A hand-drawn, wall-sized visualization of the exhibition's 111 items. The team read each item's
story and coded its attributes, and "each item became a symbol" whose parts encode them, read
through a legend. Two points of view: the Landscape (all 111 items) and the Capstones (eight key
items whose stories are exploded in detail).

**Borrow:** landscape plus capstones. One map of everything, with a handful of key items blown up
into full stories beside it. Each item is a glyph whose parts encode several attributes from a
legend that comes first.

**Fit:** the Landscape shows every item as a glyph: lens as colour, source as shape, cites or
views as size, current membership as a tick. The Capstones are each current's key items (for
"Generation is cheap": T729, R26, N116), shown large with title, source, date and link, next to
the current's `industry`, `research` and `gap` lines.

### 2.14 Data Humanism manifesto and the La Lettura series

[Data Humanism, by Giorgia Lupi; Accurat for Corriere della Sera's La Lettura](http://giorgialupi.com/data-humanism-my-manifesto-for-a-new-data-world). 2017 (La Lettura work 2011 to 2013). Essay.

Image: [essay header](http://static1.squarespace.com/static/550de105e4b05c49fa2bba03/t/5c8a716c9140b72e94d457b9/1552576877716/datahumanism.jpg?format=1500w)

A manifesto for embracing complexity, context, sketching and imperfection. It describes the
[La Lettura series](https://giorgialupi.com/lalettura), where "we layered multiple visual
narratives over a main construct that served as the jumping-in point for readers", so "people can
get happily lost exploring individual elements, minor tales and larger trends". Related:
[The Life Cycle of Ideas](https://giorgialupi.com/the-life-cycle-of-ideas), which maps the
citation patterns of over 12 million articles to show how fast fields rose and faded.

**Borrow:** nonlinear storytelling. One strong main construct as the entry point, with secondary
tales layered on top as annotations and side stories that readers follow in any order.

**Fit:** the main construct is the 14 currents across three lenses. The side tales are each
current's `gap` and `trajectory_why` lines, and the bracketed ids in `reading` (like T729) become
live pointers to items. The Life Cycle of Ideas is a precedent for drawing a field's arc, which
our sampling allows only as shares, not raw counts.

---

## 3. Explorable explanations and interface essays

Parallel Tag Clouds (Collins, Viégas, Wattenberg) was also found here; it is described once, as
[5.1](#51-parallel-tag-clouds).

### 3.1 What Have Language Models Learned?

[What Have Language Models Learned?, by Adam Pearce, Google PAIR](https://pair.withgoogle.com/explorables/fill-in-the-blank/). 2021. Interactive essay.

![PAIR explorable: a two-sided word scatter](img/explorable-pair-fill-in-the-blank.png)

Probes BERT with fill-in-the-blank sentences. The reader edits two sentences side by side ("In
Texas, they like to buy _" / "In New York...") and sees every predicted word in one scatter: x is
its likelihood in sentence A, y in sentence B, with a diagonal and labelled corners. Buttons
switch the number of tokens and between Likelihoods and Differences charts. Prose and live charts
alternate.

**Borrow:** the two-sided word scatter: one axis per side, a diagonal for "equal", corner captions
in plain words, words drawn as text labels, not dots. The reader changes the comparison by
editing the two inputs.

**Fit:** x is the share of talk titles containing a term, y the share of HCI abstracts containing
it (or news against research), computed on document presence so titles and abstracts compare
fairly. Above the diagonal is builder vocabulary, below is researcher vocabulary. The reader
swaps the pair (talks against CHI, news against arXiv) and clicks any word to list its items.

### 3.2 History Flow

[History Flow, by Fernanda Viégas, Martin Wattenberg (with Kushal Dave, Jonathan Feinberg), IBM](https://www.bewitched.com/historyflow.html). 2003. Project.

![History Flow: strands of a Wikipedia article over time](img/explorable-history-flow.jpg)

Turns a Wikipedia article's edit history into one coloured picture. Patterns you can read at a
glance reveal behaviour: a zigzag in "chocolate" is an edit war, and black gashes in "abortion"
are mass deletions by vandals. It led to the CHI 2004 paper, the first CS paper on Wikipedia.

**Borrow:** time runs left to right as a sequence of states, and coloured strands show what
carries over, grows and disappears. The shape (zigzags, gaps, thinning) is the finding, readable
before any text.

**Fit:** one band per current across 2025-H1 to 2026-H2, its strands being its themes coloured by
lens, widths as share within lens and period. Periods where a lens has no data (news before
2026-H2, the thin 2025-H2 talks) are drawn as hatched "not sampled", not as zero. Click a strand
segment to list its items.

### 3.3 Word Tree (Jason Davies' web version)

[Word Tree, technique by Martin Wattenberg and Fernanda Viégas; implementation by Jason Davies](https://www.jasondavies.com/wordtree/). 2007. Tool.

![Word Tree: phrases branching from one root word](img/explorable-word-tree.png)

A word tree "shows every phrase that follows a word in a text, branching wherever the phrases
differ". You load a text, shift-click any word to make it the root, reverse the tree to see what
precedes it, and font size shows frequency. Wattenberg's
[text visualization page](https://www.bewitched.com/text-vis.html) states the view behind it:
the best text visualizations bring individual words and phrases forward rather than aggregating.

**Borrow:** keyword-in-context as a branching tree with a re-rootable word and a reverse toggle.
The visualization is made of the actual words, so every leaf is readable evidence.

**Fit:** ideal for data that is titles only. Over the 1,359 talk titles plus news headlines, root
"agents" (or "evals", "context", "MCP") shows how the industry phrases things; reversed, "…
agents" shows the modifiers. Each leaf is a title linking to YouTube or the story. A second tree
over abstract sentences gives the research phrasing for the same root.

### 3.4 Name Voyager

[Name Voyager, by Martin Wattenberg with Laura Wattenberg](https://www.bewitched.com/namevoyager.html). 2005. Project.

A stacked graph of a century of US baby name popularity. You type a name and, letter by letter,
the graph narrows to names that start with what you typed, so sound-alike waves of fashion appear
while you type. It drew millions of visits and led to Wattenberg's work on social data analysis
(InfoVis 2005). The live tool is gone (its address failed on 30 Nov 2026); this page documents
it.

**Borrow:** search and overview are one gesture. Every keystroke prunes a stacked chart to the
matching series, so the reader never leaves the overview to search.

**Fit:** stacked shares of title and abstract terms (or themes) per half-year within each lens.
Typing "eval" narrows to eval, evals, evaluation; typing "ag" shows the agent family. Shares
within lens and period only, with the denominator stated. Click a band to list its items.

### 3.5 Wind Map

[Wind Map, by Fernanda Viégas and Martin Wattenberg](https://www.bewitched.com/windmap.html). 2012. Project.

Image: [Wind Map at MoMA](https://www.bewitched.com/windmap/moma3.png)

"A living portrait of the wind currents over the U.S.", drawn from live forecast data as moving
trails, shown at [hint.fm/wind](http://hint.fm/wind/). It conveys air movement "in the most basic
way: with visual motion", and became the first web artwork in MoMA's permanent collection.

**Borrow:** one strong, honest metaphor carried by motion: direction and strength of flow shown
directly.

**Fit:** the corpus literally has "currents". Use motion only where it is true: this week's news
items (`sorted-2026-11-30.json`) drift as particles into the current they were sorted into, with
the 3 candidate new currents as eddies at the edge. Each particle is a link. Risk: motion can
suggest trajectories the data does not have; label the sorting as a model's.

### 3.6 Up and Down the Ladder of Abstraction

[Up and Down the Ladder of Abstraction, by Bret Victor](https://worrydream.com/LadderOfAbstraction/). 2011. Interactive essay.

Built on a car-steering algorithm. The reader first controls time and turning rate directly, then
steps up to views that abstract over a variable (the whole trajectory, bundles of trajectories,
small multiples, a heat map over two parameters), and steps back down by hovering any point to
see the single concrete case. "The most powerful way to gain insight into a system is by moving
between levels of abstraction."

**Borrow:** every aggregate view has a step-down: hover a heat-map cell or an axis and the
concrete instance it summarizes appears in place. Plus "unbend the road": move each case to a
common baseline so unlike things compare.

**Fit:** a heat map of currents by half-years, cells as share within lens. Hover a cell to step
down to its themes; hover a theme to step down to titles and abstracts with links. "Abstract over
a variable" becomes a toggle (over lens, period, venue). "Unbending" is normalizing each lens to
its own total so talks, papers and news sit on one scale.

### 3.7 Explorable Explanations

[Explorable Explanations, by Bret Victor](https://worrydream.com/ExplorableExplanations/). 2011. Essay.

Image: [essay illustration](https://worrydream.com/ExplorableExplanations/Media/IntroTenBrighterIdeas.png)

Proposes text as "an environment to think in" through three devices: reactive documents (drag an
underlined number in the prose and the paragraph recomputes), explorable examples (adjustable
parameters that reveal behaviour the author did not mention), and contextual information (look
things up without leaving the page). A 2024 postscript adds that "the author's role here is not
just to teach, but to convince".

**Borrow:** reactive prose: a written summary whose numbers and named items are live, so the
reader adjusts an assumption inside the sentence and the sentence updates.

**Fit:** an opening paragraph in which every number is computed live from `data/` ("In [2026-H1],
[x%] of talk titles fall in themes about [agents], against [y%] of HCI abstracts"); change the
period or lens and it rewrites. The current `reading` paragraphs already cite items as (T729):
render those as hover previews with title, source and link.

### 3.8 LLMs are a tool for thought (the "fish eye" essay)

[LLMs are a tool for thought, by Amelia Wattenberger](https://wattenberger.com/thoughts/fish-eye). No date on the page. Essay.

Argues that information loses meaning when stripped of context, and proposes "fish eye" views
that show a focus with its surroundings, so "we experience both simultaneously". It shows a
paragraph of The Metamorphosis at several levels (original, condensed, one sentence), and
sketches a layout where "clicking on another topic shifts it to the center". Most devices are
sketches rather than working tools.

**Borrow:** zoom changes the level of summary, not the pixel size. The item in focus is shown in
full while its neighbours collapse to one line, and clicking a neighbour re-centres.

**Fit:** the levels already exist in the data: a current's one-line question (`line`), its
`reading` and theme `summary` paragraphs, then the items. A fish-eye list of the 14 currents: the
focused one opens to its themes and key items, the others shrink to their question. Label every
summary as model-written.

### 3.9 Communicating with Interactive Articles

[Communicating with Interactive Articles, by Fred Hohman, Matthew Conlen, Jeffrey Heer, Duen Horng (Polo) Chau (Distill)](https://distill.pub/2020/communicating-with-interactive-articles/). 2020. Paper.

Image: [article thumbnail](https://distill.pub/2020/communicating-with-interactive-articles/thumbnail.jpg)

A review of about sixty interactive articles tied to research in education, HCI, visualization
and journalism. It names five affordances (connecting people and data, making systems playful,
prompting self-reflection such as NYT "You Draw It", personalizing reading, reducing cognitive
load) and the costs (authoring effort, tooling, preservation, accessibility). Its advice: "not
everything needs to be interactive".

**Borrow:** ask the reader to guess before showing the answer, then reveal the data against the
guess. And the five affordances as a test of whether an interaction earns its place.

**Fit:** "guess first" per current: before showing the builder and researcher split, the reader
sets a slider for which side talks more about, say, evaluation; then the computed share appears
against the guess, with the items one click away. The critics can use the five affordances as a
checklist.

### 3.10 Activation Atlas

[Activation Atlas, by Shan Carter, Zan Armstrong, Ludwig Schubert, Ian Johnson, Chris Olah (Distill)](https://distill.pub/2019/activation-atlas/). 2019. Paper.

Image: [article thumbnail](https://distill.pub/2019/activation-atlas/thumbnail.jpg)

A 2D UMAP layout of a vision model's activations with a grid laid over it. Each cell shows an
averaged feature visualization, cell size reflects density, and "grid cells are labeled with the
classification they most support". Grid size is bound to zoom, so detail grows as you zoom in. A
class filter dims cells by how much they support a chosen class.

**Borrow:** a gridded map by meaning with zoom-bound detail: coarse labelled cells at overview,
finer cells as you zoom, single items at the bottom. Plus a filter that dims the map by relevance
to one category instead of re-laying it out.

**Fit:** a local embedding plus UMAP of the 2,591 abstracts (and, weaker, talk and news titles),
binned into a grid; each cell labelled with its top terms by code and coloured by majority lens.
Pick a current and the map dims to show where its items sit. Say on the page that positions come
from an embedding.

### 3.11 30 Years of American Anxieties

[30 Years of American Anxieties, by Ilia Blinderman, Caitlyn Ralph, Russell Samora (The Pudding)](https://pudding.cool/2018/11/dearabby/). 2018. Project.

Image: [share image](https://pudding.cool/2018/11/dearabby/assets/img/facebook.png)

Explores 20,000+ Dear Abby letters from the mid-1980s to 2017: topic charts over time, t-SNE
clusters of letters, and "The Letters" sections where a Shuffle button deals real letters. It
states its limits plainly (only a fraction of letters were published, readers skew female) and
claims only "a sufficient directional sense of broad trends".

**Borrow:** a Shuffle button under every chart that deals real items from the selection, so each
aggregate is one click from a concrete example. And a one-sentence caveat that frames counts as
direction, not measurement.

**Fit:** under each theme or current view, a "deal me three" card showing random items from that
cell (title, source, date, link), across lenses. A caveat in their style: talks cluster at
conference dates, arXiv covers 120 days, news covers 90 days; read shapes as direction within a
lens.

### 3.12 When Women Make Headlines

[When Women Make Headlines, by Leonardo Nicoletti, Sahiti Sarva (The Pudding)](https://pudding.cool/2022/02/women-in-headlines/). 2022. Project.

![When Women Make Headlines: ranked words side by side](img/explorable-women-in-headlines.jpg)

A visual essay over 382,139 headlines (2005 to 2021) from 186 outlets in four countries. It ranks
the 1,231 most frequent words per country side by side, groups words into themes (a word joins a
theme only if it fits in 90% of its uses), shows word use over time with world events marked as
bubbles, and lets you hover outlets to see their headlines. Sample headlines show the keyword
highlighted.

**Borrow:** words as ranked blocks side by side across facets, with hover highlighting the same
word in every column; real headlines with the keyword highlighted as the drill-down. Event
markers on the timeline explain spikes.

**Fit:** ranked term lists for talk titles, HCI abstracts and news headlines side by side; hover
"agent" and it lights up in all three, then a list of titles with the term highlighted, each
linked. On any time axis, mark the AI Engineer conference dates as events so readers see why talk
counts spike.

### 3.13 Rappers, sorted by the size of their vocabulary

[Rappers, sorted by vocabulary, by Matt Daniels (The Pudding)](https://pudding.cool/projects/vocabulary/). 2014, updated 2019. Project.

Image: [share image](https://pudding.cool/projects/vocabulary/assets/social/social-facebook-2.png)

Ranks rappers by the number of unique words in their first 35,000 lyrics, a cap chosen so
prolific veterans and newer artists compare fairly, with the counting rules spelled out ("pimps,
pimp, pimping and pimpin are four unique words"). It warns against the easy reading that hip hop
has "dumbed down".

**Borrow:** fix the sample size so unequal sources become comparable, and state the cap and the
counting rule in one line next to the chart.

**Fit:** the corpus is very unequal (1,359 short titles, 2,591 abstracts, 957 news items; venues
from 72 to 791 papers). Compare vocabulary breadth or theme spread per venue on equal random
samples (say 70 items each, bootstrapped, band shown), sorted into one strip. Answers "which venue
covers the widest ground" without letting size decide.

### 3.14 Ink & Switch essays (Malleable software; Embark)

[Malleable software, by Ink & Switch (Geoffrey Litt, Josh Horowitz, Peter van Hardenberg, Todd Matthews)](https://www.inkandswitch.com/essay/malleable-software/). 2025. Essay.

Image: [essay figure](https://inkandswitch.com/essay/malleable-software/guitar.jpg)

Long-form research essays in a stable shell: title, authors and date at the top, a "Please cite
this work as" block, a nested table of contents, inline figures and videos each with a short
caption, references as inline links, acknowledgments at the end.
[Embark](https://www.inkandswitch.com/embark/) (Nov 2023, Paul Sonnentag, Alexander Obenauer,
Geoffrey Litt) applies "dynamic documents": a text outline whose mentions gain live views such as
maps and calendars.

**Borrow:** the essay shell as the site frame: byline, date, cite block, contents, and each live
visualization as a captioned figure. From Embark: a written list whose item mentions become live
cards.

**Fit:** the site as an essay that readers at Ink & Switch, tldraw and GitHub Next already
recognise: a short intro on the data and its limits, then the nine proposals as numbered,
captioned live figures, each caption giving the one question it answers and what it cannot show.
Item ids like (T729) in written text render as live cards with source links.

---

## 4. Tools for exploring literature

### 4.1 SurVis

[SurVis, by Fabian Beck, Sebastian Koch, Daniel Weiskopf (University of Stuttgart)](https://github.com/fabian-beck/survis). 2015. Tool.

![SurVis literature browser with selectors](img/littools-survis.png)

A static literature browser that survey authors build from a BibTeX file plus tagged keywords. It
shows a publications-per-year timeline, keyword clouds by category with counts, authors, series,
clusters, and a paper list "sorted by selector agreement". Each paper has "select similar",
"cited by this" and "citing this".

**Borrow:** selectors. Clicking a tag, author, year or search term turns it into a coloured chip
in a bar at the top. Every view then shows how much of each keyword and year matches each chip,
and the list sorts by agreement. The source shows each chip can be inverted ("identify
non-matched entries") or locked. This makes it cheap to compare two or three queries across every
facet, and to find what matches nothing.

**Fit:** currents, themes, sources and free-text terms as selectors. The half-year timeline and
theme lists show each selector's share within lens and period; the item list sorts by agreement.
Inverting a current shows the items no current claims, which reveals gaps. Use neutral or
patterned chips so they do not clash with the lens colours.

### 4.2 KeyVis

[KeyVis, by Petra Isenberg, Tobias Isenberg, Michael Sedlmair, Jian Chen, Torsten Möller](http://keyvis.org/help.php). 2015. Tool.

Search over 3,952 cleaned author keywords from 2,433 IEEE VIS papers (1990 to 2015). A search
returns the keywords used with it, shaded blue by how often; the keyword's topic cluster (180
hand-made clusters), shaded green; partial matches in grey; and the list of papers.

**Borrow:** the answer to a search is a shaded word list rather than a chart: co-occurring terms
ranked and tinted by strength, then the papers. "What goes with X" becomes a one-step lookup.

**Fit:** type a term and get three columns (talks blue, research orange, news aqua) of terms that
co-occur with it in each lens, tinted by strength, then the matching items with links. Talks have
titles only, so compute co-occurrence on titles for all three lenses, or say that research also
uses abstracts.

### 4.3 vitaLITy (v1 and v2)

[vitaLITy, by Arpit Narechania, Emily Wall and colleagues (Georgia Tech, UNC Charlotte, Northwestern, Emory, Nottingham)](https://vitality-vis.github.io/). 2021 (v1), 2024 (v2). Tool.

v1: 59,232 articles from 38 visualization venues, embedded with transformer models and shown as
an interactive 2D scatterplot, built for serendipitous discovery when related work uses different
terminology. A similarity search takes a list of input papers or a working abstract. It
summarises keywords and co-authors and lets you save and export. v2: 66,692 papers with a RAG
chat that can summarise a collection.

**Borrow:** query by example. Paste an idea or pick a few seed papers, and the nearest papers
light up on the map and in a list, with a "saved" pile that grows into a reading list.

**Fit:** a UMAP of the 2,591 abstracts made with a free local model, with talk and news titles
projected onto it. The reader picks a talk title or types a phrase and sees the nearest HCI
abstracts and news, which bridges builder vocabulary to research vocabulary. Titles and abstracts
embed differently, so show distances as rough and show the matched terms.

### 4.4 Connected Papers

[Connected Papers](https://www.connectedpapers.com/). 2020. Tool.

From one seed paper it builds a graph of similar papers. Its about text says "Our similarity
metric is based on the concepts of Co-citation and Bibliographic Coupling" and "Connected Papers
is not a citation tree". The layout is force-directed. Two extra views, "Prior works" and
"Derivative works", list what the neighbourhood builds on and what came after.

**Borrow:** two derived lists next to the graph. Prior works are what the neighbourhood commonly
builds on (the foundations); derivative works draw on many papers in it (recent syntheses). A
fuzzy neighbourhood becomes "read first" and "what came after".

**Fit:** no citations link the lenses, but the same move works with ranks and dates. For each
current or theme, "read first" lists the most-cited venue papers and most-viewed talks, ranked
within each lens; "latest" lists the newest arXiv preprints and news. Two short lists under the
current's map, every row linked.

### 4.5 Litmaps (map views and axes)

[Litmaps map views](https://docs.litmaps.com/en/articles/17702023-map-views-semantic-map-co-citation-and-co-author-networks). 2026. Tool documentation.

![Litmaps semantic map view](img/littools-litmaps.png)

A literature map grown from seed articles: dots are articles, lines are citations. Per its docs
(also [Use and edit Litmaps visualization](https://docs.litmaps.com/en/articles/9181490-use-and-edit-litmaps-visualization)),
you click an axis label to switch it between cite count, publication date, momentum, connectivity
and content similarity. Semantic, co-citation and co-author views shade and name the groups.
"Keep the timeline" holds dates on x and groups related articles vertically.

**Borrow:** the "keep the timeline" layout: x is date, y is content similarity, groups are shaded
hulls with a short name, and a three-line plain legend sits below. Plus click-the-axis-label to
change what x or y means.

**Fit:** x is date by month, y a 1D ordering of a local text embedding, themes as shaded named
hulls labelled "grouped by a model", dots in lens colours. The y axis can switch to within-lens
rank of views, cites or HN points. Shade the sampling gaps on x (few talks in 2025-H2, news only
in 2026-H2, arXiv only the last 120 days) so nobody reads density as a trend.

### 4.6 Paperscape

[Paperscape, by Damien George and Rob Knegjens](https://paperscape.org/). Year not stated. Tool.

An interactive map of all arXiv papers. Each paper is a circle sized by how often it has been
cited, placed by a physics simulation in which references attract. Colour switches between arXiv
category and age. It has search and category filters, and each paper links to arXiv, its
references, citations and abstract.

**Borrow:** every item on screen at once, sized by an impact measure, with one toggle that
recolours by kind or by age.

**Fit:** all 4,907 items as circles laid out by text similarity, since the corpus has no citation
links. Size each by its within-lens percentile of views, cites or HN points, never raw values
across lenses. Colour by lens, with a toggle to date. Clicking a circle opens the item and its
source.

### 4.7 Places & Spaces: Mapping Science ("Timeline of 60 Years of Anthrax Research Literature")

[Places & Spaces, by Katy Börner and CNS, Indiana University; map by Steven A. Morris](https://scimaps.org/). 2005. Exhibit.

The site holds 100 science maps. The page is a JavaScript shell, so the text was read from its own
[map index](https://scimaps.org/assets/indexes/maps.json). In Morris's map, papers that share many
references are clustered and each topic group is a horizontal track by date. A clustering tree
sits on the left, topic labels on the right, and highly cited papers are marked. New tracks at
the bottom show the field responding to the 2001 anthrax attacks. The same index includes
"Science Phylomemy" (Chavalarias, Cointet, 2013), which draws fields emerging, merging and
splitting.

**Borrow:** one horizontal track per topic with items as ticks along time, a tree at the side
showing which topics are kin, and key items marked.

**Fit:** the 59 themes as tracks, grouped by current, so the currents play the role of the tree
(labelled as a model's grouping). Items are ticks by date in lens colour, with top-viewed talks
and top-cited papers marked and linked. Grey out periods where a lens has no data, and give each
track's share within its lens and period.

### 4.8 NLP Scholar

[NLP Scholar, by Saif M. Mohammad (National Research Council Canada)](http://saifmohammad.com/WebPages/nlpscholar-demo-basic.html). 2020. Tool.

![NLP Scholar dashboard](img/littools-nlpscholar.png)

A Tableau dashboard over 52K+ ACL Anthology papers with citations (June 2020 data). Linked panels
for papers per year, citations per year, a citation box plot, a paper list, top authors, a venue
treemap, and search by author or title word, with date and citation sliders. "Click on an item to
filter all visualizations." In the citations-by-year chart, each coloured segment is one paper,
its height proportional to its citations, and clicking it opens the paper.

**Borrow:** stacked bars whose segments are the individual items, so the aggregate chart doubles
as an index. Plus click-anything-to-filter-everything across linked panels.

**Fit:** for each half-year, one bar per lens made of item segments: talks sized by views, papers
by cites, news by HN points, each segment linked. Label the bars as attention, not output, and
note that older talks have had longer to gather views. A source treemap acts as the filter.

### 4.9 VOSviewer

[VOSviewer features, by Nees Jan van Eck and Ludo Waltman (CWTS, Leiden University)](https://www.vosviewer.com/features). Year not stated. Tool.

Builds and shows bibliometric networks and term co-occurrence maps made by text mining. It offers
network, overlay ("can for instance be used to show developments over time") and density ("a
quick overview of the main areas") views. "A smart labeling algorithm prevents labels from
overlapping", and zoom works like an online map.

**Borrow:** overlay mode: keep one layout fixed and recolour every term by a second variable.
Density mode gives a heat overview of the same layout. Readers never relearn the layout.

**Fit:** one term co-occurrence map from titles (plus abstracts for research). The overlay toggle
recolours each term by how its use splits between talks and research (a blue to orange scale) or
by its news share. Prefer lens share to "average date", because the sampling in time is uneven.

### 4.10 Open Knowledge Maps

[Open Knowledge Maps FAQ](https://openknowledgemaps.org/faq). Year not stated. Tool.

Image: [share card](https://openknowledgemaps.org/img/cardfb3.png)

Search a topic and get a knowledge map of the top 100 resources. Bubbles are subject areas, each
paper belongs to one bubble, and "Closeness of areas implies subject similarity". Area titles are
the top three subject keywords by how often they appear in one area compared with the others.

**Borrow:** labels computed from evidence: name each cluster by the three terms most
over-represented in it. With a fixed cap of 100 items per query, the map stays readable and shows
why a group is called what it is.

**Fit:** next to each model-made theme or current name, show three distinctive title terms
computed by code, so readers can check the model's label against the evidence. A search mode
could draw a bubble map of the top 100 matching items across the three lenses.

### 4.11 NeurIPS 2024 Posters map (and the MiniConf paper explorers)

[NeurIPS 2024 posters map, by Hendrik Strobelt and Benjamin Hoover (MIT-IBM Watson AI Lab)](https://neurips2024.vizhub.ai/). 2024 (MiniConf 2020). Tool.

Image: [map screenshot from IBM's blog](https://research.ibm.com/_next/image?url=https%3A%2F%2Fresearch-website-prod-cms-uploads.s3.us.cloud-object-storage.appdomain.cloud%2FNEUR_IPS_2024_3a0c0450a5.png&w=3840&q=85)

A similarity map of NeurIPS 2024 posters; [IBM's blog](https://research.ibm.com/blog/visualizing-neurips-2024)
says it covers 4,543 papers, laid out with UMAP. You can zoom, filter by author or title, and
filter by topic. "Shift-drag to select a cluster" opens a Cluster Summary. The MiniConf explorers,
such as [ICLR 2020](https://iclr.cc/virtual_2020/paper_vis.html), say the same: "Drag a rectangle
to summarize an area of the plot."

**Borrow:** rectangle-select to summarise. Draw a box anywhere on the map and get a panel
describing what is inside, so readers need not trust predefined clusters.

**Fit:** on a map of all items, a dragged box returns counts per lens, the share of each current
and theme inside it, its top title terms, and its top items by within-lens rank, all linked.
Readers test the model's clusters against regions they choose.

### 4.12 WizMap

[WizMap, by Zijie J. Wang, Fred Hohman, Duen Horng (Polo) Chau (Georgia Tech)](https://github.com/poloclub/wizmap). 2023. Tool.

![WizMap: density map with keyword labels per region](img/littools-wizmap.png)

An in-browser tool for exploring large embeddings with "a novel multi-resolution embedding
summarization method and a familiar map-like interaction design" (ACL 2023 demo). Features
include fast search, "animated embedding evolution", and shareable URLs. One demo maps 63k ACL
abstracts. The screenshot shows search results on the left, a density contour map, three-keyword
labels per region, and Contour, Point, Grid, Label and Time toggles.

**Borrow:** semantic zoom with labels that change by level: short labels for big regions at
overview, finer ones as you zoom in. Plus a Time control that animates how the cloud fills in,
and search hits lit on the map beside a result list.

**Fit:** one map of abstracts and talk titles with labels at three levels: currents zoomed out,
themes in the middle, code-computed keywords up close. A half-year control shows each period's
items as a share. Search lights up matching items in all three lens colours.

### 4.13 Embedding Atlas

[Embedding Atlas, by Apple (open source, MIT)](https://apple.github.io/embedding-atlas/). 2025. Tool.

Image: [product screenshot](https://apple.github.io/embedding-atlas/assets/embedding-atlas-light.png)

"Visualize, cross-filter, and search embeddings and metadata." Automatic clustering and
labelling, real-time search and nearest neighbours, density contours for up to a few million
points, linked charts with cross-filtering, and viewers for text, numeric, categorical and time
columns.

**Borrow:** the embedding map is one panel among linked metadata charts. Brushing any chart
filters the map, and selecting on the map filters the charts.

**Fit:** pair the map of items with small charts for lens, source (CHI, UIST, CSCW, arXiv, HN,
newsletters, each AI Engineer event), half-year and theme. Brushing "UIST" shows where it sits
among the talks; brushing a talk region shows which venues are near it.

### 4.14 arxiv-sanity-lite

[arxiv-sanity-lite, by Andrej Karpathy](https://github.com/karpathy/arxiv-sanity-lite). 2021. Tool.

Image: [screenshot](https://raw.githubusercontent.com/karpathy/arxiv-sanity-lite/master/screenshot.jpg)

Polls the arXiv API for new papers. You tag papers you like, and for each tag an SVM over TF-IDF
features of the abstracts ranks every paper. The UI lets you search, rank and sort, with an
optional daily email per tag.

**Borrow:** teach a lens by example. Tag a handful of items and the whole corpus re-ranks with a
small local classifier, so readers build their own "current" without a predefined taxonomy.

**Fit:** the reader stars three to five items from any lens. The page re-ranks the corpus in the
browser with a linear model over TF-IDF (no API) and shows the top matches per lens side by side,
with their overlap against the model's currents: "which current is my interest closest to, and
what does it miss?"

---

## 5. HCI and VIS research on exploring scholarly and text corpora

vitaLITy was also found here; it is described once, as [4.3](#43-vitality-v1-and-v2).

### 5.1 Parallel Tag Clouds

[Parallel Tag Clouds, by Christopher Collins, Fernanda Viégas, Martin Wattenberg (vialab)](https://vialab.ca/research/parallel-tag-clouds). 2009. Paper (VAST 2009, Test of Time award 2019).

![Parallel Tag Clouds: one word column per court](img/hcischolar-parallel-tag-clouds.png)

Shows how a large faceted text corpus (600,000+ US Circuit Court decisions over 50 years) differs
by facet. It "combines graphical elements from parallel coordinates and traditional tag clouds":
one column of distinctive words per court, sized by significance. The same word in different
columns is joined by faded "edge stubs". Selecting a word links it across columns and opens a
panel of matching documents over time, with snippets of the word in context. A second
screenshot: [Parallel Tag Clouds with the document panel](https://vialab.ca/wp-content/uploads/2012/01/Parallel-Tag-Clouds-1024x596.png).

**Borrow:** parallel ranked word columns, one per facet. Hover a word and it lights up across
every column where it appears; click it for the documents with keyword-in-context snippets. Edges
that skip a column show where a word is absent, which is as telling as where it is present.

**Fit:** two versions. Three columns (talk titles, research abstracts, news titles) with
distinctive terms per lens, or one column per source (talks, CHI, CSCW, UIST, DIS, IUI, C&C,
arXiv, HN, newsletters, Bluesky) with terms scored by log-odds or TF-IDF against the rest.
Clicking a word lists the T/R/N items with links. It shows which words builders use that HCI
lacks, and the reverse, and answers "which venue carries what". Talks are titles only, so
normalise term scores per lens and say so on the columns.

### 5.2 Termite

[Termite, by Jason Chuang, Christopher D. Manning, Jeffrey Heer (Stanford; page at UW Interactive Data Lab)](https://idl.uw.edu/papers/termite). 2012. Paper.

![Termite: a seriated term-by-topic matrix](img/hcischolar-termite.png)

A tool for judging a topic model. It draws a term-by-topic grid with circles sized by term
weight. A saliency measure picks which terms to show, and a seriation ordering puts related terms
next to each other so clusters read as blocks. A side bar chart compares each term's frequency in
the selected topic with its frequency overall.

**Borrow:** a seriated circle matrix. Selecting one column highlights it, and side bars show
"share in this topic" against "share overall" per row. Groups of themes that share vocabulary
show up as diagonal blocks.

**Fit:** columns are the 59 themes, grouped by lens; rows are distinctive terms computed by code.
Seriation shows which talk themes and research themes share words. A second version: currents
(14) by themes (59), filled from `currents.json` `themes`, showing which themes each current
pulls together. Label the themes as a model's clustering.

### 5.3 LDAvis

[LDAvis, by Carson Sievert, Kenneth Shirley (ACL workshop 2014)](https://aclanthology.org/W14-3110/). 2014. Paper.

Image: [paper thumbnail](https://aclanthology.org/thumb/W14-3110.jpg)

Two linked panels for reading a topic model. Left, a map places topics as circles by intertopic
distance and sizes them by prevalence. Right, a bar chart lists the most useful terms for the
selected topic, ranked by "relevance". A slider λ moves that ranking between plain term
probability and lift (how distinctive a term is for the topic).

**Borrow:** the λ slider ("common here" against "distinctive to here") next to a linked topic map.
Backed by a study: 29 subjects tried different λ values, and about 0.6 gave the best topic
interpretation (around 70% correct).

**Fit:** a map of the 59 themes placed by text similarity and sized by share within their lens.
Clicking a theme lists its terms and items. The slider re-ranks terms, or items, from "most
typical of this theme" to "only found here".

### 5.4 ThemeRiver

[ThemeRiver, by Susan Havre, Beth Hetzler, Paul Whitney, Lucy Nowell (Pacific Northwest National Laboratory)](https://www.pnnl.gov/publications/themeriver-visualizing-thematic-changes-document-collections). 2000 / 2002. Paper.

Image: [ThemeRiver example](http://euclid.psych.yorku.ca/datavis.ca/gallery/images/timelines/themeriver675.gif)

Shows how themes in a document collection change over time as a river flowing left to right. The
river's width is the combined strength of the selected themes; coloured "currents" inside it
widen and narrow with each theme's strength. The river sits against a timeline of external
events, so a sudden change after an event suggests a relationship.

**Borrow:** a stream of themes with external events annotated on the time axis. The river shows
composition and change; the events give reasons to look at a moment.

**Fit:** ThemeRiver uses our word "currents". One river per lens could show each current's share
within that lens per half-year (from `by_period`), with conference dates marked as events. A
better use: the 957 news items over 90 days, weekly, sorted into currents, with big news days
annotated. Risk: only four half-years and uneven sampling, so the river must state its
denominator.

### 5.5 Overview

[Overview, by Matthew Brehmer, Stephen Ingram, Jonathan Stray, Tamara Munzner (UBC / Associated Press)](https://www.cs.ubc.ca/labs/imager/tr/2014/Overview/). 2014. Paper.

Image: [paper figure](https://www.cs.ubc.ca/labs/imager/tr/2014/Overview/figures/figure1-sm.png)

A document-mining tool for investigative journalists. It clusters documents into a topic tree
with keyword lists, a scatterplot, a document list and a full-text viewer. Journalists tag
documents and clusters, and the tags light up where they fall in the tree. The paper is a design
study "in the wild": six case studies of journalists who published stories with it.

**Borrow:** a prunable cluster tree plus tags the reader adds; as you tag, the tree shows how much
of each branch you have covered. The paper's lesson: "exploring" was too vague a task, and real
use was about specific jobs.

**Fit:** a tree from lens to theme to item, or current to theme to item, with honest counts, so
the news "Other" theme (313 items) shows as one big unsplit branch. The reader tags items ("read",
"worth citing") and sees coverage across currents. And each proposal should name the one task it
serves instead of "explore".

### 5.6 PaperQuest

[PaperQuest, by Antoine Ponsard, Francisco Escalona, Tamara Munzner (UBC InfoVis group)](https://www.cs.ubc.ca/group/infovis/software/PaperQuest). 2015. Tool.

![PaperQuest: Read, To Read and Fringe zones](img/hcischolar-paperquest.png)

A literature-review tool that shows only what the next reading decision needs. Papers sit in
three zones: Read, To Read, and a "Fringe" of related papers ranked by how strongly each connects
to the papers you marked interesting, and by citations. In the [demo](https://paperquest.github.io/),
two circles per paper show total citations next to CHI/UIST-only citations.

**Borrow:** three reading zones where the Fringe is recomputed from what you picked. Each paper
gets a compact two-dot glyph that sets global impact beside in-community impact.

**Fit:** "what to read first on a current". The reader picks a few seed items; the fringe is the
other items in the same themes and currents, ranked by co-membership and by cites (1,596 research
items have them) or views (talks), on separate scales.

### 5.7 Apolo

[Apolo, by Duen Horng (Polo) Chau, Aniket Kittur, Jason I. Hong, Christos Faloutsos (Carnegie Mellon, CHI 2011)](https://poloclub.github.io/polochau/papers/11-chi-apolo.pdf). 2011. Paper.

A mixed-initiative system for making sense of a large network such as a citation graph. Instead
of starting from an overview, the user starts small: they put exemplar papers into named groups,
and Belief Propagation infers which other nodes likely belong to each group.

**Borrow:** "start small, not big". Drop two or three exemplar items into a named group, and the
tool suggests neighbours with graded membership to accept or reject. Backed by a study: with 12
participants updating a survey paper, Apolo users found significantly more relevant papers, as
rated by expert judges.

**Fit:** a "make your own current" proposal. The reader drags a few talks, papers or news items
into a group; the page propagates over an item graph computed locally (shared themes, shared
currents, TF-IDF similarity) to suggest more. The reader's groups can then be compared with the
model's 14 currents, which shows where the model's clustering and a human reading differ.

### 5.8 CiteSee

[CiteSee, by Joseph Chee Chang, Amy X. Zhang, Jonathan Bragg, Andrew Head, Kyle Lo, Doug Downey, Daniel S. Weld (AI2, Semantic Reader)](https://openreader.semanticscholar.org/CiteSee). 2023. Paper.

Image: [project figure](https://openreader.semanticscholar.org/_next/static/media/citesee.28f365ba.jpg)

A paper reader that augments inline citations using the reader's history. It marks citations the
user has already cited or opened, and highlights relevant but unknown citations based on what the
user saved and read. Best Paper Award.

**Borrow:** persistent personal marks on every item reference: "you have seen this" and
"relevant, not yet opened". Backed by a lab study (more effective for discovery than three
baselines) and a field deployment.

**Fit:** a site-wide layer rather than one proposal. Item ids recur across the currents'
`reading` text, key-item lists and every view. Each viewer's opened and saved items are kept in
`localStorage`, so all nine proposals mark the same items as seen, and each current's unopened
key items stand out.

### 5.9 Synergi (with its predecessor Threddy)

[Synergi and Threddy, by Hyeonsu B. Kang, Sherry Tongshuang Wu, Joseph Chee Chang, Aniket Kittur (CMU / AI2)](https://openreader.semanticscholar.org/Synergi). 2023 (Threddy 2022). Paper.

![Synergi: a threads and sub-threads outline](img/hcischolar-synergi.jpg)

Threddy lets scientists clip research "threads" from related-work sections while reading.
Synergi takes such seed clips, runs Loopy Belief Propagation over a local citation graph to
retrieve references, and uses GPT-4 to cluster and summarise them into a threads-and-subthreads
outline that the user reviews and edits by drag and drop.

**Borrow:** an editable outline of threads and sub-threads where every line is backed by clipped
evidence and its source. Backed by a study with 12 participants: better sensemaking, broader
perspectives and more curiosity than a baseline.

**Fit:** the 14 currents become threads, their themes sub-threads, their key items the evidence
clips with ids and links. The current's `industry`, `research`, `gap` and `trajectory` texts are
the summaries at each level. Label the outline as model-made and keep every line one click from
its items.

### 5.10 Relatedly

[Relatedly, by Srishti Palani, Aakanksha Naik, Doug Downey, Amy X. Zhang (UCSD / AI2 / UW)](https://arxiv.org/abs/2302.06754). 2023. Paper.

Helps a scholar read many related-work paragraphs on one topic at once. It re-ranks and
highlights them so unexplored, dissimilar information comes forward, writes headings for the
paragraphs, and low-lights redundant information.

**Borrow:** low-light what you have already covered, and re-rank so the unexplored rises. Backed
by a within-subjects study (n=15): scholars wrote more coherent and comprehensive outlines than
with a plain list.

**Fit:** a current page that sets its `industry`, `research` and `gap` paragraphs next to item
lists from each lens. As the reader opens items, items from the same theme dim and items from
other lenses or themes move up. Answers "what am I missing on the other side".

### 5.11 Paper Plain

[Paper Plain, by Tal August and colleagues (UW / AI2, Semantic Reader)](https://openreader.semanticscholar.org/PaperPlain). 2023. Paper.

A reader that makes medical papers approachable: definitions of unfamiliar terms, plain-language
"gists" of each section in place, a set of key questions that guide readers to the passages that
answer them, and plain summaries of those passages.

**Borrow:** a question index as the way in: a short list of plain questions, each jumping to the
passages that answer it, with a one-line gist beside the original. Backed by a study with 24
participants: easier reading and higher confidence, with no loss in comprehension.

**Fit:** each current has a `line` (its question). A question-first front door lists the 14
questions, each opening the answering items grouped by lens (what builders say, what research
says, the gap), one click from the source. Questions and gists are model-written; label them.

### 5.12 Knowledge Navigator

[Knowledge Navigator, by Uri Katz, Mosh Levy, Yoav Goldberg (Bar-Ilan University / AI2)](https://knowledge-navigators.github.io/). 2024. Paper.

Takes the documents retrieved for a broad scientific query and organises them into a two-level
hierarchy of named topics and subtopics, combining an LLM with clustering. Picking a subtopic
refines the search and retrieves more documents. Evaluated on two new benchmarks, not with users.

**Borrow:** a named two-level map in place of a ranked list, where choosing a subtopic becomes a
new query.

**Fit:** currents (14) over themes (59) is already a model-made two-level hierarchy. It can be a
table of contents with per-lens counts. A search box filters items and shows which currents and
themes the hits fall into, so "evals" becomes a small map instead of a list. State that the
hierarchy is a model's clustering checked only by code.

### 5.13 DiscipLink

[DiscipLink, by Chengbo Zheng, Yuanhao Zhang, Zeyu Huang, Chuhan Shi and colleagues (UIST 2024)](https://arxiv.org/abs/2408.00447). 2024. Paper.

Image: [system figure](https://arxiv.org/html/2408.00447v1/system.png)

Human-AI co-exploration for interdisciplinary literature search. From a topic, it proposes
questions from the perspective of each relevant field and expands queries with that field's
terminology, then extracts themes from the results and shows how papers connect to the
questions. Evaluated with a within-subject experiment and an open-ended study.

**Borrow:** the same question asked in each field's own vocabulary, side by side, with the
field-specific terms visible and editable.

**Fit:** treat builders (talks, news) and HCI research as two disciplines. For each current, show
its question in builder terms and in research terms (distinctive terms per lens, by code), each
retrieving its own items. This shows where the same idea goes by different names, the core of
"where builders and researchers meet or miss".

### 5.14 PaperWeaver

[PaperWeaver, by Yoonjoo Lee, Hyeonsu B. Kang, Matt Latzke, Juho Kim and colleagues (KAIST / AI2, CHI 2024)](https://arxiv.org/abs/2403.02939). 2024. Paper.

Image: [teaser figure](https://arxiv.org/html/2403.02939v2/teaser2_1.png)

Enriches topical paper alerts. Each recommended paper card carries LLM-written descriptions that
relate it to papers the user already collected, on aspects specific to that context. Each card
has tabs such as "Relate to Paper".

**Borrow:** every new item card carries a short "how this relates to what you already know" line,
anchored to a familiar collection. Backed by a study (N=15): participants understood relevance
better and triaged more confidently than with a baseline.

**Fit:** the sorted week (`sorted-2026-11-30.json`). Each news card names the current it was sorted
into, with that current's key items as anchors, plus the three candidate new currents as "does
not fit yet". Answers "how does this week's news fit the larger currents". The sorting is the
model's; label it.

---

## 6. How the AI field charts itself

### 6.1 AI Engineer talks index

[AI Engineer talks index, by AI Engineer (the conference behind the talks lens)](https://ai.engineer/talks). 2026. Tool.

The conference's own index of 1,530 talks across 10 events, with tabs for Talks, Speakers,
Topics, Organizations and Data/MCP/Skills, and topic tags with counts such as "Coding agents
(533)" and "Evals (402)". A "Group by" control offers Topic, Event, Year, Organization, Speaker,
Duration, Timeline, Topic overlap and more, with Graph and List views and cards showing
thumbnail, title, speaker and length.

**Borrow:** Group by as the one main control. The same set of talk cards re-flows into columns by
event, year, topic or organization, and "Topic overlap" turns them into a cross-tab.

**Fit:** our 1,359 talks come from this source, known by title only. One page could keep all talk
cards on screen and regroup them by event, half-year, theme, current or view band, with "theme x
current" as the overlap. It is also the bar on the builder side: the conference already tags
itself, so our pages must add what that index lacks, the research and news lenses beside it.

### 6.2 How the U.S. Public and AI Experts View Artificial Intelligence

[How the U.S. Public and AI Experts View AI, by Pew Research Center](https://www.pewresearch.org/internet/2025/04/03/how-the-us-public-and-ai-experts-view-artificial-intelligence/). 2025. Survey report.

![Pew: public and AI experts compared](img/aiself-pew-public-vs-experts.png)

Compares 5,410 U.S. adults with 1,013 AI experts (authors and presenters at 21 AI conferences).
Diverging bars and dot plots with one row per item and two dots per row. Examples: positive
impact on the U.S. over 20 years 17% against 56%; highly concerned about job loss 56% against
25%; about the same on inaccurate information, 66% against 70%.

**Borrow:** a two-group dot plot across many items: one row per topic, one dot per group, rows
sorted by the size of the gap, so the gap is the story and agreement stands out too.

**Fit:** rows are currents (or themes), dots are the share of the talks lens and of the research
lens (blue `#2a78d6`, orange `#eb6834`), sorted by gap, with news as an optional third dot.
Shares are within each lens, so uneven sampling does not distort it. Clicking a row opens the
items on both sides.

### 6.3 Task-Completion Time Horizons of Frontier AI Models

[Time Horizons, by METR](https://metr.org/time-horizons/). 2026. Project.

![METR time horizon chart, as shown in Simon Willison's 2025 review](img/aiself-metr-time-horizon.jpg)

Charts how long a task (in human time) frontier agents can finish at 50% and 80% success.
Controls switch scales, filter models, toggle versions, fits and jitter. Each task is a dot
coloured by success rate, hover shows the task, and arrow keys step through models. Caveats sit
on the page ("Measurements above 16 hrs are unreliable with our current task suite"), and raw
data is offered as YAML. Last updated 8 Sep 2026. The chart version in Simon Willison's review
labels the y axis with real example tasks.

**Borrow:** real example items placed on the axis as rulers, so a value reads as something
concrete; and the caveat drawn inside the plot region where it applies, not in a footnote.

**Fit:** on any time axis, shade 2025-H2 in the talks lane (few conferences) and 2026-H2 in the
research lane (arXiv covers only 120 days), with a short note inside the shading. Label share
levels with a real title from that level. Arrow keys step through the 14 currents.

### 6.4 Map of Science

[Map of Science, by the Emerging Technology Observatory (ETO), CSET, Georgetown University](https://sciencemap.eto.tech/). 2026. Tool.

![ETO Map of Science](img/aiself-eto-map-of-science.png)

Groups hundreds of millions of papers into more than 91,000 research clusters ("groups of
articles that cite each other often"), last updated 15 Oct 2026. Map, list, summary and cluster
views share one filter, which lives in the URL. Its
[blog post on red-hot topics](https://eto.tech/blog/red-hot-topics-ai-research-insights-map-of-science)
defines growth as a percentile: a rating of 90+ means a cluster has a higher share of recent
articles than 90% of clusters. With a size threshold, this found 39 "red-hot" clusters, 21 of
them AI-related.

**Borrow:** growth as a percentile of each cluster's own recent share, crossed with size to name
the rare items that are both big and growing. The same filter shown as Map, List and Summary.

**Fit:** the honest way to say "rising" under our uneven sampling. For each theme, take its share
of the latest half-year within its own lens (venue papers only, to avoid the arXiv inflation),
rank that as a percentile among the themes of that lens, and plot it against theme size.

### 6.5 Simon Willison's weblog: tags, faceted search and "The year in LLMs"

[Posts tagged llms, by Simon Willison](https://simonwillison.net/search/?tag=llms). 2025 to 2026. Tool.

Every post is tagged. Searching one tag (llms: 2,045 results) shows facets with counts for types,
years and co-occurring tags (ai 1,992, openai 399, coding-agents 253...). Tags can be
intersected. His [annual review](https://simonwillison.net/2025/Dec/31/the-year-in-llms/) has 27
sections headed "The year of X", each linking back to the dated posts behind it.

**Borrow:** facets that re-count co-occurrence: select one tag and the sidebar re-counts every
other tag, year and type inside it. Paired with one headline per period ("The year of ...") that
links to its evidence.

**Fit:** pick a current, and side facets count its items by lens, source, half-year and
co-occurring themes; a second click intersects two currents. For each half-year, a computed
headline "The half-year of <theme>" names the theme whose share rose most, with links. The corpus
holds 42 news items whose text or source mentions Willison, plus his talks T235 ("2025 in LLMs so
far") and T1328 ("2026 in LLMs", 71,000 views).

### 6.6 Epoch AI data hub: AI models explorer

[AI models explorer, by Epoch AI](https://epoch.ai/data/ai-models). 2026. Tool.

One of the explorers in Epoch's [data hub](https://epoch.ai/data). A scatter of models with
switchable X and Y (date, training compute, parameters, cost...), colour by domain, organization
or country, and dataset tabs. Regression lines report growth with a confidence interval. Every
estimate is graded Confident, Likely or Speculative, and speculative points carry a small
question mark.

**Borrow:** a visible certainty grade on every mark (the small "?") that stays on screen while
the reader switches axes and colours, so uncertainty travels with the data.

**Fit:** mark weak spots with the same kind of glyph: items in the "Other" themes, the one
unassigned research item, and periods with thin sampling. An axis switcher plots themes by share
in talks, share in research, median views or median cites. Epoch AI appears in the corpus once,
as an Interconnects interview (N798).

### 6.7 Global AI Vibrancy Tool (AI Index)

[Global AI Vibrancy Tool, by Stanford HAI, AI Index](https://hai.stanford.edu/ai-index/global-vibrancy-tool). 2024 to 2025. Tool.

Ranks 36 countries from 2017 to 2024 on 23 indicators in 7 pillars. The default weights are set
by the AI Index team, and readers are "welcomed to adjust the weights of both pillars and
indicators". The [2025 report](https://hai.stanford.edu/ai-index/2025-ai-index-report) itself is
static: 8 chapters and 12 numbered takeaways, each with one figure.

**Borrow:** a ranking that is visibly a function of reader-set weights, starting from the
editors' weights, so the ranking reads as a stance, not a fact. And the front door of 12
numbered takeaways, one figure each.

**Fit:** rank the 14 currents by weights the reader sets on share of talks, share of research,
share of news and change in share. Start with equal weights and animate the reorder. Each row
opens to its key items.

### 6.8 State of AI Report: predictions scorecard

[State of AI predictions, by Air Street Capital (Nathan Benaich)](https://www.stateof.ai/predictions). 2026. Project.

Image: [share card](https://www.stateof.ai/stateofai-predictions-card.png)

The 2026 report is a 244-slide deck plus a [section index](https://www.stateof.ai/2026-explore/)
of nine cards with one claim each. The predictions page is a public ledger of the report's own
forecasts: 69 graded since 2018 (33 hits, 13 partials, 23 misses). Each card shows a year tag, a
topic tag, a Hit/Partial/Miss badge and a short reason, filterable by year, topic and verdict.

**Borrow:** claims as cards with a status badge and a one-line reason, filterable, with a front
door of one-sentence claims per section.

**Fit:** each current carries model-made claims (`trajectory`, `trajectory_why`, `gap`). Show each
current as a claim card with its trajectory badge, its question (`line`), and the items cited by
id as evidence, so the reader can judge the call. Label the cards "a model's reading".

### 6.9 Arena leaderboard (formerly LMArena)

[Arena leaderboard, by Arena Intelligence (Internet Archive copy, 28 Nov 2026)](https://web.archive.org/web/20261128221859/https://arena.ai/leaderboard). 2026. Project.

Image: [share image](https://web.archive.org/web/20261128221859im_/https://indexable.arena.ai/routes/arena-preview--og-twitter--1200x630--v1.jpg)

The live site served a bot check, so this is the archived copy. Rankings come from people using
models on the site, split into arenas (Text, WebDev, Vision...) and indexes. The overview gives
three picks with roles ("Frontier"; "Daily Driver"; "Efficient"), then a Pareto-frontier scatter
of score against cost per task, and a top-15 table that marks rows "On the Pareto frontier".

**Borrow:** role picks instead of a single rank: name a few items by the job they do for the
reader, and mark which rows sit on the frontier of two measures.

**Fit:** per current, three picks: the most-watched talk, the most-cited venue paper and the top
HN item. Then mark the items on the frontier of popularity and centrality to the current. "What
to read first" as a leaderboard, without pretending one score ranks everything. Arena appears in
the corpus as T711 ("What Do Models Still Suck At?").

### 6.10 Our World in Data: Artificial Intelligence

[Artificial Intelligence, by Our World in Data](https://ourworldindata.org/artificial-intelligence). 2026. Project.

A topic page with many interactive charts (several built on Epoch AI data), featured articles
and reuse terms (CC BY). Each chart offers several views as tabs (line, scatter, bar, map,
slope), lets the reader pick which entities to compare, and keeps the whole state in the URL.

**Borrow:** one chart, many tabs: the same data as Chart, Table and Sources, with the exact view
in the URL so every state is a citable link. The slope tab compares two moments without implying
a trend between them.

**Fit:** every proposal page could carry Chart, Table and "How it was computed" tabs and URL
state, which serves the data-truth rule. A slope view between two half-years of within-lens
theme shares is an honest form for gappy time data.

### 6.11 AI 2027

[AI 2027, by Daniel Kokotajlo, Scott Alexander, Thomas Larsen, Eli Lifland, Romeo Dean (AI Futures Project)](https://ai-2027.com/). 2025. Essay.

![AI 2027 share image](img/aiself-ai-2027.png)

A scenario essay published 3 Apr 2025, told in dated sections from "Mid 2025: Stumbling Agents"
into late 2027, with collapsible explainer boxes, inline charts, a "Key Metrics" panel and two
endings. On wide screens a graph column stays sticky with an animated date readout, so the panel
follows the reader through the text.

**Borrow:** a sticky side panel that keeps the current date and a small chart in sync with the
paragraph being read. The prose leads and the chart tracks it.

**Fit:** each current's `reading` paragraph, with item ids like (T729), becomes the scrolling
text. The sticky panel shows the half-year in play and the within-lens shares at that point, and
lights up each cited item as its sentence passes, one click from the source.

### 6.12 The 2026 AI Engineering Report

[The 2026 AI Engineering Report, by Amplify Partners (with Notion and Vercel)](https://www.amplifypartners.com/blog-posts/the-2026-ai-engineering-report). 2026. Survey report.

A survey of more than 1,000 engineers building with AI: models, cost, agents and guardrails,
evals, build or buy, and predictions. It uses ranked lists, year-over-year changes (agents with
write permissions went from 52% to 89% among agent users) and agree / not sure / disagree bars
for statements "today" and "five years out". Hallucinations are the top agent frustration (61%).

**Borrow:** paired "today against five years out" agree / not sure / disagree bars, and a ranked
list of self-reported pains: a chart of what builders worry about, not what models score.

**Fit:** the survey numbers are not in `data/`, so the pages cannot show them, but the form maps.
Per current, paired stacked bars of how its items split across lenses in an earlier and the
latest half-year (within-lens shares). The survey itself is in the corpus as talks T103 ("The
2025 AI Engineering Report") and T1170 (2026 State of AI Engineering, 5,500 views).

### 6.13 GitHub Next projects

[Projects, by GitHub Next](https://githubnext.com/projects/). 2023 to 2026. Portfolio.

GitHub Next's ledger of its explorations: 5 active and 33 archived, listed by year and month back
to 2023. Each entry is framed as a question ("Can we make it easy and fun to learn as we
build?") and shows its people and a status: Prototype, Completed, Product, Open source.

**Borrow:** each item written as a question with a lifecycle status, on a dated list grouped by
year and month, so the reader sees what a lab tried, when, and what became of it.

**Fit:** each current's `line` is already a question. Lay out the 14 as questions with their
model-made trajectory as status, placed on the months of their key items. Readers at GitHub Next
will recognise the form. The corpus has one Bluesky item from a GitHub Next person (N880); no
talk title names GitHub Next.

---

## Patterns worth borrowing

Fifteen ideas that recur across the finds. Numbers point at the entries above.

1. **The overview is made of the items.** Each bar, pile or tile is a stack of real items, so the
   summary doubles as the index and nothing is hidden behind a count. Seen in 2.7 VIKUS Viewer,
   4.8 NLP Scholar, 2.8 COINS, 4.6 Paperscape, 1.13 655 Frustrations, 2.13 Data Items, 1.12
   Hamilton.

2. **Every summary is one step from real items.** Hover, click, brush or shuffle, and the
   concrete titles appear in place, with their sources. Readers move freely between skimming and
   reading. Seen in 3.6 Ladder of Abstraction, 3.11 American Anxieties (Shuffle), 2.2 Prints
   Decade Summary (the segment is the query), 1.13 655 Frustrations (brush to text), 4.11 NeurIPS
   map (rectangle summary), 5.1 Parallel Tag Clouds (documents in context), 2.4 Information
   Flaneur (horizontal and vertical modes).

3. **Compare shares on fair samples, never raw counts over time.** Change in share, percentile of
   recent share, relative frequency, or a fixed sample size, with the denominator stated. This is
   the main rule for our corpus. Seen in 1.1 State of Neuroscience, 1.3 Language of Science, 6.4
   ETO Map of Science, 3.13 Rappers vocabulary, 1.5 Visual Funding Portfolios, 6.10 Our World in
   Data (slope tab), 1.6 Waves of Interest (spikiness).

4. **Draw the holes, caveats and events on the chart itself.** Not-sampled periods hatched, a
   "no date" row, a caveat inside the plot, a "?" on weak marks, conference dates as events.
   Our corpus needs all of these: talks cluster at conferences, news covers only 2026-H2, arXiv
   only 120 days, and each lens has an "Other" theme (74, 130 and 313 items). Seen in 6.3 METR,
   2.2 Prints (ND row), 3.2 History Flow, 6.6 Epoch AI, 2.1 Generous Interfaces ("others" tile),
   3.11 American Anxieties, 1.10 Data Stories on uncertainty, 5.4 ThemeRiver, 3.12 Women in
   Headlines, 2.7 VIKUS Viewer.

5. **Name the model's grouping, and let readers test it.** Say "grouped by a model" on the map,
   show code-computed evidence next to each label, and give readers a way to draw their own
   groups and compare. Seen in 2.12 Artificial Worldviews, 2.10 Two Museum Collections (human
   labels over a machine layout), 4.10 Open Knowledge Maps (labels from evidence), 5.2 Termite,
   5.3 LDAvis, 4.11 NeurIPS map, 5.7 Apolo, 4.14 arxiv-sanity-lite, 5.12 Knowledge Navigator.

6. **Compare vocabularies, with the words as the marks.** Ranked word columns per lens or venue,
   a two-sided word scatter, a word tree. Every mark is readable evidence, which suits talks
   known only by title. Seen in 5.1 Parallel Tag Clouds, 3.12 Women in Headlines, 3.1 PAIR
   fill-in-the-blank, 4.2 KeyVis, 5.13 DiscipLink, 3.3 Word Tree, 1.14 Architecture Archive, 3.4
   Name Voyager, 1.3 Language of Science (look-alike curves).

7. **One fixed layout, many overlays.** Learn the map once, then recolour, dim or repeat it per
   source. Seen in 1.5 Visual Funding Portfolios (petri dishes), 4.9 VOSviewer (overlay and
   density), 3.10 Activation Atlas (dim by class), 1.1 State of Neuroscience (trend heat), 4.6
   Paperscape (kind or age), 4.13 Embedding Atlas.

8. **Facets that re-count and show what is impossible.** After each click, every other facet
   re-counts, over-represented values light up, and empty combinations look empty. What is
   missing on one side becomes visible. Seen in 1.2 Elastic Lists, 1.12 Hamilton (chip states),
   4.1 SurVis (selectors, invert), 6.5 Simon Willison's facets, 4.13 Embedding Atlas, 4.8 NLP
   Scholar.

9. **Pivot: re-lay the whole around one part.** Click any item, venue or theme and it becomes
   the centre, with the rest arranged by how strongly it ties in, animated so you see what moved.
   Seen in 2.5 PivotPaths, 2.6 Monadic Exploration, 3.8 fish eye, 4.4 Connected Papers, 2.10 Two
   Museum Collections (similarity trail), 1.4 Well-formed eigenfactor (click-to-trace).

10. **Zoom changes the level of summary.** Far out you see currents, closer you see themes, close
    up you see items, and labels change with the level. Our data already has these levels
    (current question, reading, theme summary, item). Seen in 4.12 WizMap, 3.10 Activation Atlas,
    2.7 VIKUS Viewer, 3.8 fish eye, 3.6 Ladder of Abstraction, 1.4 eigenfactor (magnifier).

11. **Same marks, many arrangements.** One control regroups the same items by event, period,
    theme or source, or swaps what an axis means, animated so the reader keeps their place. Seen
    in 2.8 COINS, 6.1 AI Engineer talks index (Group by), 4.5 Litmaps (click the axis label), 6.6
    Epoch AI (axis switch), 6.10 Our World in Data (tabs), 1.11 Intangible Cultural Heritage
    (sibling views), 2.9 German Digital Library, 2.3 Asia Art Archive (linked views).

12. **Rankings as a visible stance.** Let readers set the weights, give several short lists by
    role instead of one score, and show why each item ranks. Views, cites and HN points are
    different units, so rank within each lens. Seen in 1.8 OECD Better Life Index, 6.7 AI
    Vibrancy Tool, 5.3 LDAvis (λ slider), 6.9 Arena (role picks), 4.4 Connected Papers (prior and
    derivative works), 5.6 PaperQuest (fringe), 2.13 Data Items (capstones).

13. **Lead with a few headlines computed by code.** Three facts, or one word per period, above
    the view, so the page reads in 30 seconds and the view is there to check them. Seen in 1.1
    State of Neuroscience (three findings), 6.7 AI Index (12 takeaways), 6.5 Simon Willison ("The
    year of ..."), 1.3 Language of Science (word of each year), 1.6 Waves of Interest (top
    rising), 6.8 State of AI (one claim per section).

14. **Prose that points at its evidence.** Questions as the front door, claims as cards with a
    status, and written paragraphs whose numbers and item ids are live. The currents already
    carry a question (`line`), claims (`gap`, `trajectory`) and paragraphs with ids like (T729).
    Seen in 3.7 Explorable Explanations, 6.11 AI 2027 (sticky panel), 3.14 Ink & Switch and
    Embark, 5.9 Synergi, 2.14 Data Humanism, 5.11 Paper Plain, 6.13 GitHub Next, 6.8 State of AI,
    3.9 Interactive Articles (guess first), 1.9 Worlds, not stories.

15. **Remember what the reader has seen.** Mark opened items, dim what is covered, and lift what
    is unexplored or from the other side, across every page of the site (a per-viewer
    convenience, kept in the browser). Seen in 5.8 CiteSee, 5.10 Relatedly, 5.6 PaperQuest, 5.5
    Overview (tags), 4.3 vitaLITy (saved pile), 5.14 PaperWeaver.

---

## Leads not followed

Opened on 30 Nov 2026 unless the line says otherwise. Not written up as finds, but worth a look.

- **Federica Fragapane:** her site and project pages are gone or blocked; only an
  [interview](https://www.storybench.org/?p=13951) opened, with no project page. Nothing to
  report.
- **More Stefaner:** [Peak Spotting](https://truth-and-beauty.net/projects/peakspotting)
  (overview to detail in two adjacent panels, lists with tiny charts),
  [Multiplicity](https://truth-and-beauty.net/projects/multiplicity) (zoom from cloud to gridded
  cloud to grid), [MACE](https://truth-and-beauty.net/projects/mace) (the radial tag tree where
  Elastic Lists began), [Max Planck Research Networks](https://truth-and-beauty.net/projects/max-planck-research-networks).
- **State of Neuroscience internals:** [methods page](https://www.thetransmitter.org/state-of-neuroscience-2025-map-methods)
  and [code](https://github.com/bozelosp/state-of-neuro).
- **Nadieh Bremer:** [Culture Mapping](https://www.visualcinnamon.com/portfolio/scenariodna/)
  (trends on a ring, their signal words in the centre),
  [GitHub Top Contributor Network](https://www.visualcinnamon.com/portfolio/orca-top-contributors/)
  for Mozilla ([live app](https://nbremer.github.io/ORCA/top-contributor-network/)), relevant to a
  GitHub Next audience, and [Small World of Words](https://www.visualcinnamon.com/portfolio/small-world-of-words/)
  (UMAP plus edge bundling of a word-association network).
- **Kim Albrecht:** [Culturegraphy](http://culturegraphy.kimalbrecht.com/). Do not link
  culturegraphy.com, which now redirects to a spam site. Curricle did not resolve.
- **Bret Victor and Amelia Wattenberger:** [Media for Thinking the Unthinkable](https://worrydream.com/MediaForThinkingTheUnthinkable/)
  (linked representations, families of systems against a parameter) and
  [Why Chatbots Are Not the Future of Interfaces](https://wattenberger.com/thoughts/boo-chatbots)
  (context controls such as audience and detail sliders instead of a text box).
- **Framing for the site intro:** [Research Debt](https://distill.pub/2017/research-debt/) by Chris
  Olah and Shan Carter ("research distillation", "interpretive labor").
- **Wattenberg and Viégas text work:** the [text visualization page](https://www.bewitched.com/text-vis.html)
  lists Phrase Nets, Chromograms and the Word Tree paper; [Many Eyes](https://www.bewitched.com/manyeyes.html)
  is offline but documented. The IBM History Flow page and the old MIT paper link return 404.
- **More PAIR explorables:** [Datasets Have Worldviews](https://pair.withgoogle.com/explorables/dataset-worldviews/)
  and [Measuring Diversity](https://pair.withgoogle.com/explorables/measuring-diversity/).
- **Scholarly corpus research not written up:** [Action Science Explorer](https://www.cs.umd.edu/hcil/ase/)
  (selecting a network cluster floats its papers to the top of the list),
  [Scim](https://openreader.semanticscholar.org/Scim) (faceted skimming highlights),
  [RoseRiver](https://www.microsoft.com/en-us/research/?p=344225) (hierarchical topics over time;
  weak fit with four half-years), [Serendip](https://vis.cs.ucdavis.edu/vis2014papers/VIS_Conference/vast/conference-track-papers/alexander.pdf)
  (reorderable topic-by-document matrix; its project page returns 404),
  [Paper Forager](https://justinmatejka.pages.dev/publication/paper-forager-supporting-the-rapid-exploration-of-research/)
  (browse papers by page images; could carry over to talk thumbnails),
  [ComLittee](https://arxiv.org/abs/2302.06780) and [CiteRead](https://openreader.semanticscholar.org/CiteRead).
- **Map tools:** [Nomic Atlas data maps](https://docs.nomic.ai/atlas/datasets/data-maps) (nested
  topics appear as you zoom; its docs say "the X-Y axes of the map do not have meaning"),
  [Cartolabe](https://arxiv.org/abs/2003.00975), [CSET's Map of Science UI notes](https://cset.georgetown.edu/publication/map-of-science-updates-and-user-interface-launch-whats-new/),
  and Science Phylomemy in the Places & Spaces index (fields emerging, merging, splitting; a good
  form for how themes changed across half-years).
- **Paper feeds:** [Inciteful](https://inciteful.xyz/) (a path between two papers),
  [alphaXiv](https://www.alphaxiv.org/), [Hugging Face Trending Papers](https://huggingface.co/papers/trending),
  [Emergent Mind](https://www.emergentmind.com/) (a list of open problems drawn from arXiv
  suggests "open questions per current"), [Text Visualization Browser](https://textvis.lnu.se/).
- **How the field charts itself, not written up:** [Artificial Analysis](https://artificialanalysis.ai/)
  (a "most attractive quadrant" with a Pareto line; the form fits share in talks against share in
  research), [tldraw, make real](https://tldraw.dev/blog/make-real-the-story-so-far) (generated UIs
  as shapes to arrange by hand; tldraw is in the corpus as T186, T692, T965),
  [AISafety.com field map](https://aisafety.com/map), [ETO Research Almanac](https://almanac.eto.tech/),
  [Latent Space AI News](https://latent.space/news/) (search with keyword, semantic and regex
  modes).
- **Did not open on 30 Nov 2026:** the Observable notebooks "How we made Waves of Interest" and
  John Guerra's CHI 2024 papers map (HTTP 429), vispubdata.org (certificate error), Jigsaw at
  Georgia Tech (connection refused; an [archive copy](http://web.archive.org/web/20260813024723/https://sites.cc.gatech.edu/gvu/ii/jigsaw/)
  opens), curricle.net (no DNS), the Name Voyager tool (certificate error).
- **Named only, never opened:** TextFlow and TIARA (topic rivers), CiteSense, Discursive Patinas
  (comments anchored in a visualization), Meandering Photo Lines, the Remaking Collections special
  collection, Windhager et al.'s survey of cultural heritage collection visualization, Tim
  Sherratt and Kate Bagnall's "The Real Face of White Australia", Whitelaw's Visible Archive, and
  Yale DHLab's PixPlot.
