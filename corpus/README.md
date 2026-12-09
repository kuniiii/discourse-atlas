# Discourse Atlas: the corpus and the method

The corpus behind the Discourse Atlas and how it was made. It replaced the first round (nine design proposals over a
smaller corpus, `proposals/` 01 to 09) from 1 Dec 2026: phrases instead of single words, a map of the field as the main
direction, UIST covered well, Y Combinator companies added, currents rebuilt from the bottom up. The first round's
`data/` folder is not in the public repository. The built files here go by id and carry no fetched text
(`pipeline/PUBLISHED.md`); `items.jsonl` and `work/` appear only after a rebuild (README: What works from a clone).
The table's numbers come from `scripts/corpus/counts.py` (`counts.json`); every other number from the script or work file
named where it appears. A `cluster` in this note and in the data is what the page calls a place.

## What is in it

17,248 items in five kinds of source (`lens` in the data): 1,539 talks, 9,226 research papers (2,867 venue papers and 6,359 arXiv preprints),
4,696 Hacker News stories, 1,322 YC companies and 465 podcast episodes, 1 Jan 2025 to 30 Nov 2026 (5 Dec 2026:
How I AI out; Latent Space whole; No Priors, The a16z Show, Syntax and Design Better in; placed on the
3 Dec map without a refit; `research/podcasts-2026-12-05.md`). The spoken sources
(talk descriptions, design conferences, podcasts) were added on 1 Dec 2026 (`research/spoken.md`). That evening the
"about AI" flag became the word rule or Jev, and Bluesky posts and non-AI items left (`research/ai-flag.md`). That
night Hacker News and arXiv were taken whole for the whole window by one rule each, newsletters left, the pooled
views got a size cap, and the HCI venues were taken whole too (main tracks only; `research/sources-history.md`). On
2 Dec 2026 YouTube's automatic chapters left the talk and podcast text (`research/spoken.md`, "Automatic chapters left").

Each item has a stable `key` next to its positional `id` (5 Dec 2026, `pipeline/DESIGN.md` step 4): `arxiv:ID`,
`doi:DOI`, `hn:ID`, `yt:VIDEO`, `yc:SLUG` or `rss:SHOW#GUID` (podcasts, the feed's own guid). The `id` can move when the
corpus is rebuilt; the `key` does not. `build_corpus.py` fails if a key is missing or used twice.

| Lens | Source | Track | Items | 2025 | 2026 | About AI |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| talks | AI Engineer (8 events, Feb 2025 to Nov 2026) | | 1,339 | 390 | 949 | 1,339 |
| talks | Figma Config 2025-26 (SF, London, Schema, India; taken whole) | | 177 | 92 | 85 | 70 |
| talks | Hatch 2025-26 (taken whole) | | 23 | 13 | 10 | 14 |
| research | CHI (whole, AI papers kept) | main | 1,417 | 537 | 880 | 1,417 |
| research | **UIST** (whole, every paper kept) | **main** | **457** | **206** | **251** | **251** |
| research | PACM HCI journal: CSCW, CHI PLAY, MobileHCI and others (whole, AI papers kept) | main | 416 | 249 | 167 | 416 |
| research | DIS (whole, AI papers kept) | main | 218 | 77 | 141 | 218 |
| research | IUI (whole, AI papers kept) | main | 198 | 90 | 108 | 198 |
| research | C&C (whole, AI papers kept) | main | 161 | 60 | 101 | 161 |
| research | arXiv cs.HC (filed under cs.HC first, whole) | preprint | 6,359 | 2,922 | 3,437 | 6,359 |
| news | Hacker News, stories with 150+ points (whole) | | 4,696 | 1,945 | 2,751 | 4,696 |
| yc | Y Combinator AI companies, Winter 2025 to Fall 2026 batches | | 1,322 | 560 | 762 | 1,322 |
| podcasts | Latent Space (whole); Lenny's Podcast, Dive Club, The Pragmatic Engineer, No Priors, The a16z Show, Syntax, Design Better (AI episodes, capped) | | 465 | 218 | 247 | 418 |

What changed against `data/`:

- **UIST is complete.** All 457 main-track papers of UIST 2025 and 2026 (Semantic Scholar bulk search by venue,
  fetched 1 Dec 2026: 458 records, of which 2 are the proceedings volumes themselves and are left out, plus one
  paper the old fetch had). Before, UIST had 196 items, of which 81 were posters and demos from the adjunct
  proceedings and 115 were main-track papers. UIST is taken whole: papers without AI are in, flagged `ai: false`
  (206 of 457). UIST papers are dated by their proceedings (the most common publication date of the proceedings'
  DOI prefix: 27 Sep 2025, 1 Nov 2026), not by preprint or online-first dates (182 dates changed).
- **Venues taken whole (`scripts/corpus/fetch_venues.py`).** CHI, DIS, IUI and C&C: every paper of the 2025 and 2026
  main proceedings, listed from Crossref by the exact proceedings title; PACM HCI: every journal article registered
  with a 2025 or 2026 date, by ISSN (CSCW, CHI PLAY, MobileHCI and others publish there; Crossref names no
  conference per article, so CSCW alone cannot be cut out). 5,130 papers as registered on 1 Dec 2026, every paper of
  the old keyword samples among them; 2,410 are about AI and stay (UIST stays whole). Companion and adjunct tracks
  (keyword samples) left. A proceedings paper is dated by its proceedings, a journal article by its own date.
- **Full abstracts.** Every paper has its full abstract (Semantic Scholar by DOI, Crossref, arXiv API) except 10
  with none, which count by title.
- **YC companies.** 1,322 AI companies from the 2025 and 2026 batches (of 1,473 in the public yc-oss mirror of the
  YC directory, updated 30 Nov 2026; the 151 that neither the word rule nor Jev calls about AI left in the clean-up): name, one-liner, description, tags, industries, batch, status, team size, YC
  page. Batch dates are nominal (Winter = January, Spring = April, Summer = June, Fall = September).
- **About AI** on every item (`ai`), since the evening of 1 Dec 2026: yes when the word rule or Jev says so.
  The word rule (`ai_word`, hits in `ai_why`) is a fixed word list in `build_corpus.py` (model and lab names, LLM,
  agentic, generative, and so on); words with other meanings in HCI (embedding, inference, agent) count only with a
  second signal; YC companies also count by their tags. Jev (a model, jev-1.14.0) answered "Is this item about AI?"
  for every item (`jev_p`, yes at 0.5; cached in `areas/ai-discourse/labels/jev-about-ai.json`, $0.1458). `ai_by` says which said yes:
  word rule and Jev 12,083, word rule only 756, Jev only 2,467, event (every AI Engineer talk) 1,339; 322 are not
  about AI, all in UIST and the design conferences. History and venue items were asked by source key
  (`areas/ai-discourse/labels/jev-about-ai-raw.json`). Why both, and how each scored: `research/ai-flag.md`.
- **History (`research/sources-history.md`).** Hacker News: every story with 150+ points, 1 Jan 2025 to 30 Nov
  2026 (20,568; Algolia, one day per query), about AI by the word rule or Jev: 4,696. arXiv: every paper filed under
  cs.HC first (8,968 of the 13,725 listed in cs.HC; cross-lists stay in the raw files), about AI: 6,359. Both replace
  the 90- and 120-day keyword samples inherited from `data/`; new stories have H ids and new papers A ids (new venue
  papers V ids). Ids are given by position at build time, so a rebuild that adds or drops items can move them: on 2 Dec
  2026, 17 Hacker News stories got new ids, six old H ids (H19792, H19812, H19813, H19815, H19818, H19830) now name other
  stories, and podcast ids P54 to P60 moved. A saved link like `#item=H19792` can open another item after a rebuild. A venue paper and its arXiv preprint are one work with two
  appearances: 910 venue papers are linked to a preprint (`twin`, `twin_of`, `preprint_url`); each counts in its own
  series, and pooled views use the venue paper. Audits of the flag (two independent judges per item, whole abstracts):
  on 828 history items, precision 93% and recall 99% for arXiv, 97% and 87% for Hacker News titles (HN's AI share is
  shown as a band); on 608 venue papers, 92% and 99.9% overall, every venue 90% or more on both except C&C at 86%
  precision (`work/ai-audit-venues.json`).
- **Size cap in pooled views.** In the map fit, the phrase floor and the currents, arXiv and Hacker News count as at
  most 1,500 items each (`in_fit`: a fixed sample spread over quarters, seeded; `pool_weight`: 1,500 / stream size,
  0 for a preprint of a venue paper). Counts and time use every item.
- **Dropped:** the 198 companion and adjunct papers (IUI and DIS companions, UIST posters and demos), 25 items with
  no words (talks whose video title is empty in the source, emoji-only posts), Hacker
  News stories posted twice (kept once, with `also_in`), and the items on the maintainer's local exclude list.
  In the clean-ups: all 135 social posts and all 85 newsletter posts (both came from
  personal lists, not from AI sources), and in Hacker News, arXiv, YC and the venues other than UIST every item that neither the
  word rule nor Jev calls about AI. Items that left are in `work/dropped-not-ai.jsonl` (in full for items that were in
  the corpus before). YC companies that share a name are different companies.
- **Talk titles** lose an attribution tail the speaker parser missed ("... - swyx", "... - Braintrust & Trainline";
  50 titles); for 9 of the 2025 track videos ("AI Engineer World's Fair 2025 - Evals") the topic is kept.

## Spoken sources (`build_spoken.py`, `spoken_text.py`, `research/spoken.md`)

- **An AI Engineer talk sits in its event's month.** The month comes from the frozen talk list (the seed), unless the
  event's first video went up more than 3 months later (`LATE_MONTHS`); then every talk of the event takes the month of
  its first video (`event_months`, on every build). Since 9 Dec 2026 this moves one event: the list put the 160 talks
  of AI Engineer NYC 2026 in 2026-02, their videos went up in 2026-10 and 2026-11, and they sit in 2026-10. Nothing
  else about them changed, and no dot moved.

- **AI Engineer talks carry their own words.** All 1,339 talks gained their YouTube description (yt-dlp, free) and
  the chapter titles the channel wrote into it, cleaned by code: links, handles, sponsor blocks and taglines, ticket and event plugs, promo codes
  and hashtag runs cut, and any line or sentence that recurs in many descriptions of one source treated as
  boilerplate. 1,324 talks have text after cleaning (15 descriptions are empty, livestream timestamp lists or links
  only); median 164 words over those. The descriptions are written by the channel; some may be machine-written there.
  Chapters are the timestamp lines YouTube itself makes chapters of: 3 or more in a description, each later than the
  one before and before the video's end (767 talks). A timestamp line out of that order (a pull quote after the list)
  stays in the text as prose. Checked against the chapter lists YouTube serves for these videos, the times agree
  exactly for 1,068 of 1,089 (`scripts/corpus/spoken_text.py`, `yt_run`). YouTube's automatic chapters, which yt-dlp
  returns in the same field, are never used (2 Dec 2026; before, they were the chapters of 526 of these talks;
  `research/spoken.md`).
- **Design conferences.** Figma Config 2025-26 (177 talks) and Hatch 2025-26 (23 talks) are taken whole, with
  "about AI" flagged on every talk: the word rule on title and description or a builder word in the title, or Jev
  (84 of 200; 101 while YouTube's automatic chapters were in). 32 are tagged
  `host_own`: Figma staff on stage (keynotes, fireside chats led by Figma executives, staff talks) or a Figma product
  as the subject (product deep dives). Config London 2025's 10 talks also sit in
  Figma's main Config 2025 playlist and carry that label and date; the raw list keeps both editions.
- **Podcasts, a fifth lens.** One episode is one item. Its text is the show's own: title, cleaned notes, its key
  point list and its chapter titles. No transcripts (their links are kept in `transcript_url`) and nothing written
  by a model. Since 5 Dec 2026 (`research/podcasts-2026-12-05.md`): 1,371 episodes in the window in the eight feeds;
  703 count as AI (title flagged by the word list or naming a builder tool or agents, or two of its core points
  flagged); Latent Space is taken whole (all 197; the maintainer's choice), every other show keeps at most 6 AI episodes per
  quarter (area.yaml `cap`), drawn with a fixed seed: 465 kept. Each show is its own source group. A kept episode
  keeps its id; new ones are numbered from P185. Each has up to 5 `core_points` picked by code: the show's own list
  where it has one (79), else its longest chapters after dropping intro, sponsor, lightning-round, outro and biography
  chapters (220); 166 have neither. (On 2 Dec, all 768 points of the 184 episodes then were checked verbatim in the
  source by code; an independent agent checked the 818 points of 1 Dec.) Dive Club and Latent Space text comes from
  YouTube where an upload matches the feed episode (172 episodes); the other shows' text is their feed notes, and
  they have no public per-episode count (views come only from that YouTube match). No Priors and Design Better give
  no episode link in their feeds: the link is the episode's Apple Podcasts page (fetch_podcasts.py).
- **Guards.** A phrase found only in podcasts needs two shows (3 single-show phrases dropped); a phrase that names
  its own show, conference or sponsor is not kept (19, such as "AI Engineer Europe" or "Latent Space"); podcasts do
  not shape the currents in this round: they neither count toward a phrase's item floor nor vote in the graph, and
  are placed into currents afterwards.
- **Checks** (`work/spoken_checks.json`, before = the corpus without spoken sources; measured again after the
  history and the whole venues; and again after the chapter fix of 2 Dec): currents with 10+ talks 39 of 48 (was 4 of 56); talks in any current 92% (was 18%); a podcast's 8
  nearest neighbours are from the same show 5% of the time and from other lenses 93% (no island); no map region is
  over 40% podcasts. What shapes the currents now (fractional weight, one arXiv draw; `research/sources-history.md`):
  venue papers 40%, talks 27%, arXiv 23%, YC 10%.

## Podcast segments (`podcast-segments.json`, `scripts/corpus/podcast_segments.py`, `research/podcast-segments/`)

An episode covers more than one topic, but it is one item and one dot, placed by its whole text. Since 5 Dec 2026 its
segments say where else it spends its time; nothing on the map moves and no count changes.

- **Segments** are the show's own chapters (the timestamp lines build_spoken.py reads, each to the next; intro,
  sponsor and outro chapters and chapters under a minute left out), else its own key-point list; fewer than 3: none.
  298 of 465 episodes have segments (4,089 in all); the 167 with notes only stay one dot. No transcripts.
- **Labels:** Jev picks one of the 64 cluster names for each segment (`labels/podcast-segment-labels.json`, committed;
  $0.27 for all). Chapter titles are too short to place by embedding (34% agreement with a blind judge on a 12-episode
  test, against 63% for Jev; `research/podcast-segments/notes.md`).
- **Also discussed here:** an episode is listed in every cluster, other than its dot's, that holds 15% or more of its
  chaptered time, with the first minute it gets there. `make segments` writes the file and checks it against the map
  and the labels; the page build does not read it yet.

## Phrases (`phrases.json`, `item_phrases.json`)

Made by code, typed by a model. spaCy noun chunks over each item's text (talks and podcasts: title, cleaned
description or notes, own points and chapter titles; Hacker News: the title; papers: title
and abstract; YC: one-liner and description); every
right-anchored part of a chunk is a candidate, so a phrase keeps its head noun ("coding agents" sits under
"agents"); the head is singularised by rule; hyphen variants merge; "X of Y" phrases (Wizard of Oz, theory of mind,
chain of thought...) are added from a fixed list. Phrases with a weighted count of 3 or more (an arXiv or Hacker
News item counts 1,500 / its stream's size, a preprint of a venue paper 0, every other item 1): 10,832 after merges. Each kept
multi-word phrase is then also matched in the text, so a phrase used as a modifier counts too ("virtual reality
headset" counts for "virtual reality"), and so are the multi-word forms merged into it ("large language model"
counts for "LLM"): 12,078 links added.

Claude Opus reviewers typed every candidate and merged exact synonyms: four for the first 7,349
(`areas/ai-discourse/labels/review-out-1..4.tsv`), four more for the 3,624 that the spoken sources added (`areas/ai-discourse/labels/review-out-new1..4.tsv`),
two more for 92 that appeared after later cleaning fixes (`areas/ai-discourse/labels/review-out-new5.tsv`, `new6`), and three more for
the 627 that the Hacker News and arXiv history added (`areas/ai-discourse/labels/review-out-new7..12.tsv`), and three more for the 1,294
that the whole venues added (`areas/ai-discourse/labels/review-out-new13..15.tsv`), and one more for the 7 that the chapter fix of 2 Dec
added (`areas/ai-discourse/labels/review-out-new16.tsv`). Kept: 3,402 topic, 314 product, 210 method, 178 org
(4,104 in all). Not kept: 5,935 generic, 609 fragment, 184 person (no speaker or guest names). Generic heads stay as nodes of the hierarchy ("agent" is
generic; "coding agent" under it is a topic). After an independent audit of 100 random kept phrases (96 right),
code fixes the four wrong types it found, drops person names, and merges synonyms the review kept apart on
purpose but that are one concept on a map (LLM and large language model, RAG and retrieval-augmented generation,
VLM and vision-language model). One product phrase is cut back by rule (3 Dec 2026): "cursor" also caught the mouse
pointer (9 of its 11 research items), so an item keeps it only when its text writes "Cursor" with a capital C, and a
research item also needs an AI coding-tool word (IDE, Windsurf, Copilot, coding...) within 100 characters of it. That
drops 15 of its 106 items (9 papers, 3 talks, 3 YC companies), all pointer uses on a reading of each.

Each phrase has `head_parent` (the shorter phrase it ends with: coding agent -> agent), `mod_parent` (the shorter
phrase it starts with: harness engineering -> harness), their children, counts per lens, half-year and quarter, and
the item ids. Example: "agent" opens into AI agents (1,009 items), coding agents (324), conversational agents (291),
LLM agents (177), voice agents (81); read the other way, agent systems (158), agent harness (54), agent behavior,
agent skills, agent loop, agent framework. "engineering" opens into prompt (114), software (106), AI (49), context
(30) and harness engineering (10), among others.

## The map (`map.json`, `phrase_map.json`)

Since 3 Dec 2026 every item is placed by its full text, not its one line (the maintainer's decision; the test is
`research/rich-space/notes.md`). The titles map it replaced, its names and its pages are in
`work/attic-2026-12-03-titles/`.

- **Text** (`scripts/corpus/rich_text.py`): a paper's title and abstract; a YC company's one-liner and description; a
  talk's title, its conference abstract where one was matched with high or medium confidence (961 talks,
  `research/talk-abstracts/abstracts.jsonl`) and its YouTube description; a podcast episode's title, key points and show
  notes; a Hacker News story's title, self text, linked page (its description, or the page text when the description is
  weak) and first five comments (`research/hn-text/hn_text.jsonl`, 4,696 stories with text).
- **Space:** embeddinggemma-300m (free, local, via fastembed; `embed_rich.py`) on that text, then each lens centred and
  CORAL-mapped (`make_space.py`): each lens's covariance matched to the pooled one, after shrinking it 30% toward the
  pooled one. Why: titles were dropped because they carry too little to place an item (a YC "multiplayer AI" company
  sat among game engines by the word "multiplayer"), but full text alone makes papers find only papers (bge-base
  on full text, uncentred: 0.2% of a paper's neighbours from other lenses) through their shared academic style; centring fixes the means, CORAL the
  spread. The shrink 0.3 was chosen in `research/rich-space/notes.md`: of the variants tried, it was the one that beat
  the titles space on every score at once with the highest paper coherence. Fitted on the in_fit items.
- **Scores** (`scripts/corpus/eval_space.py`, `work/space_eval.json`; titles space in brackets): 12.7% of a paper's 15
  nearest neighbours are from other lenses (11.8%), and 50.9% of a paper's neighbours share a kept topic phrase found in
  fewer than 400 items with it (46.1%; 3.8% at random). Other lenses: talks 76.6% of neighbours from other lenses
  (64.2%), Hacker News 43.0% (25.3%), YC 76.5% (55.1%); shared phrase for talks 33.5% (29.1%), Hacker News 19.2%
  (23.4%), YC 29.5% (32.9%). The phrases of a Hacker News story come from its title only, so the phrase score cannot
  see what the story's linked page and comments add. Against the codebook's regions (an independent reading by Jev),
  the full-text map puts more of an item's 15 nearest dots in its own region, 45% against 37%
  (`research/rich-space/map/compare.txt`).
- **Items added after the fit (5 Dec 2026).** The map is frozen on the keys of its 3 Dec fit (area.yaml
  `map.fit_keys`, `corpus/fit-keys.json`; 8,864 of those 8,912 are still in the corpus). The podcast episodes added on
  5 Dec (329) are embedded alone, put in the map's space by the saved lens centre and CORAL map, and placed by
  `place_new.py`: the cluster most of their 15 nearest fitted items are in, at the median position of those in it (the
  UMAP models were not stored, so no UMAP transform; on items whose place the map knows, this rule agrees on the
  cluster for 81% to 86% and on the region for 88% to 92%). The stranded check then runs as for any map. The
  currents keep the 49 communities of 3 Dec (area.yaml `currents.frozen`): the graph is unchanged, but Louvain's
  result moves with the order of phrases, which moves with podcast counts.
- **Fit and placement.** The lens centres, the CORAL maps, the layout and the groups are fitted on the 8,912 items in
  the capped set (every source, with 1,500 arXiv papers and 1,500 Hacker News stories); the other 8,055 are placed on
  that map (UMAP transform; their group is the majority of their 10 nearest fitted items). A preprint of a venue paper
  sits on it. Fitted on every item instead (centres and CORAL too), the map groups differently (adjusted Rand index
  0.47 for regions and 0.49 for clusters on 16,338 works; `work/map_cap_check.json`), but no region is over 70% one stream in either fit:
  the most one-sided is 64% arXiv in both (in the capped map, "Learning, teaching and children"). On the titles map the most one-sided
  region was 89% Hacker News. The groups move with small input changes, so a region's edge is not a finding.
- **Layout:** UMAP 2D. **Groups:** UMAP 10D, Ward linkage cut at 14 regions and 64 clusters, nested. Each group is
  described by code (size, lens mix, distinctive phrases by log-odds, central items; `work/cluster-brief.json`) and
  **named by a model** (`areas/ai-discourse/labels/names-map.json`). On 3 Dec 2026 a group that matched a titles-map group at Jaccard 0.6 or
  more kept its name (1 cluster, "Autonomous vehicles and driver trust"); the 14 regions and 63 other clusters were
  named again by Claude (Opus 5.5) from `work/naming-brief.json`, the central items and seeded samples of each group
  (`work/naming-run-2026-12-03-fulltext.json`). `scripts/corpus/names_guard.py` ties each name to the members
  it was checked on (`areas/ai-discourse/labels/names-members.json`): every page build fails when a named group now matches them at Jaccard
  under 0.6, or when a line says "mostly" a source that holds under half the group.
- **Phrase map:** 3,475 kept topic, product and method phrases in 5+ items (organisations left out), each at the mean
  vector of its items in the same space, weighted like the phrase floor, UMAP 2D.
- Per item: the 8 nearest items, and the 3 nearest in each other lens, in the same space.

## Currents from the bottom up (`currents.json`)

A graph of 2,120 topic and product phrases (in 6 to 599 voting items) with an edge where two phrases share 3+ items
and their normalised PMI is 0.1 or more. Voters: venue papers, talks, YC companies and a draw of 1,500 arXiv papers;
podcasts, Hacker News titles (a median of one phrase) and preprints of venue papers are placed afterwards. Pairs are
counted fractionally: within an item with k graph phrases each pair counts 1/(k-1), so an item weighs half its number
of phrases, not the square of it (Perianes-Rodriguez, Waltman and van Eck 2016). Communities come from Louvain
(resolution 3.0), but one run is unstable, so the currents are a consensus of 30 runs, each with its own seed and its
own quarter-balanced draw of arXiv papers: two linked phrases stay together if they landed together in 60% of runs
or more, and Louvain runs once more on that consensus graph. That gives 49 currents of 5 or more phrases. Each has a
`stability` (the mean share of runs in which its linked phrases were together; 0.56 to 1.00). What shapes them
(fractional weight, one draw): venue papers 40%, talks 27%, arXiv 23%, YC 10%.

They are still soft. Rebuilt on five random 90% samples of the voters, the consensus agrees with the full result at
an adjusted Rand index of 0.72 on average (1 means identical); three other sets of 30 arXiv draws agree at 0.85 to
0.86; letting every arXiv paper vote gives 0.47, leaving arXiv out 0.66, whole counting 0.81
(`work/currents_stability.json`). The "cursor" fix of 3 Dec 2026 (15 item links of one phrase) was enough to regroup
them a little: 47 of the 49 match a current of the build before at Jaccard 0.6 or more of their phrases, one split in two
(human-AI teams left "Trust, explanations and human-AI teams"), and one small new one appeared. Draw currents as a graph of phrases with their stability, not as fixed boxes.

An item belongs to a current when it carries two of its phrases, or one multi-word phrase of it: a single
one-word phrase ("law", "flash") is too ambiguous on its own (the looser count is `n_items_any_phrase`). Each
current has its phrases, a core (most connected), its items, counts and shares per lens and half-year, its
strongest edges, and an overlay: which of the first round's 14 model-made currents share the most items. Names and
one-line descriptions are **a model's** (`areas/ai-discourse/labels/names-currents.json`; on 2 Dec a current that matches an old one at
Jaccard 0.6 or more of its phrases kept that name, and 16 were named again; after a review, 6 were renamed where a
merge had made the kept name untrue, and 2 lines corrected; on 3 Dec, after the "cursor" fix, the 47 that match an
old current at 0.6 or more kept its name under their new ids, the 2 new ones were named by Claude (Opus 5.5), and the one
that lost its human-AI teams phrases was renamed "Trust, explanations and AI-assisted decisions",
`work/naming-run-2026-12-03-fulltext.json`; the names guard above covers them too).

## Jev labels (`work/jev-trial/`, `areas/ai-discourse/labels/jev-labels.json`)

A trial (1 Dec 2026; needs a Jev key, costs cents) of Jev (TypeSafe, jev-1.14.0) on 300 items against two independent Opus passes
(they agreed on 94% of labels) and a free local classifier (logistic regression on bge-small embeddings, 5-fold
cross-validation). Drop rules were set before the run.

| Question | Gold items | Majority | Local | Jev | Flips (repeat / shuffled) | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| What a paper contributes (system, study, method, position, dataset) | 94 | 43% | 64% | 85% | 2% / 5% | keep |
| How central AI is (subject, component, passing, none) | 281 | 73% | 75% | 88% | 1% / 3% | keep |
| What it is about (end users, builders, models, business, not AI) | 279 | 37% | 65% | 77% | 2% / 8% | drop |

Cost of the trial: $0.025. The two kept questions were then asked of all 6,703 items before deduplication, so all
6,654 items of that corpus have labels; the 384 spoken items added later (design talks, podcasts) have none yet
(cached by id in
`areas/ai-discourse/labels/jev-labels.json`, model pinned; 3,420,311 input tokens, $0.1437). By Jev's top pick, 87% of UIST
main-track papers contribute a system or tool, against 35% at CHI, where 49% are studies of people.
These are a model's labels; pages say "sorted by a model (Jev 1.14.0)" and can show the probability. Since the night
of 1 Dec, every research item has a contribution label (`scripts/corpus/jev_contribution.py`; the cache's cost is
$0.2988 in all). Items that left
in the clean-up keep their cached labels but are no longer in the corpus. Hacker News items (H ids) have only the
about-AI answer; every research item has a contribution label.

**About AI (1 Dec 2026, evening, maintainer decision).** Jev answered one more question for all 7,038 items before the
clean-up: "Is this item about AI?" (yes or no; `scripts/corpus/jev_ai_test.py all`, `areas/ai-discourse/labels/jev-about-ai.json`,
3,462,859 input tokens, $0.1454; with the 3 answers added on 2 Dec, 3,464,367 tokens, $0.1455; with the 15 asked again
after the review fixes of 2 Dec, 3,471,580 tokens, $0.1458). On the trial's Opus gold it was right on 96%, the word rule on 89%; on the 1,012
items the word rule called not AI, it agreed with three model checkers on 95% (`scripts/corpus/ai_flag_eval.py`,
`work/ai-flag-eval.json`, `research/ai-flag.md`).

## Limits

- Hacker News and arXiv are the two even streams; talks come in conference bursts, YC in batches, venue papers at
  proceedings dates (a median 68 days after the arXiv preprint, so venue lines lag), podcasts are capped per quarter
  by design. Counts per period show sampling, not trends; use shares within a source. Never compare levels across
  sources: a paper carries about ten kept phrases, a Hacker News title about one. 2026-Q4 holds two months.
- Venue papers are taken whole from Crossref as registered on 1 Dec 2026; a late-registered paper is missing. PACM
  HCI is the whole journal, not CSCW alone. Venue papers arrive once a year per venue, so draw venues as yearly
  points, not lines; arXiv is the research clock. The flag's precision on C&C papers is 86%.
- Single-phrase lines per quarter are noisy: two random halves of arXiv give curves that correlate at a median of
  0.57. Draw them with intervals or by half-year, and only where a phrase has 30 or more items in that source.
- Hacker News points are a snapshot at fetch time. November 2026 was refetched on 2 Dec 2026: 3 stories had
  crossed 150 points since the first fetch (977 against 974): a neurosurgery history, Advent of Code and an S3 feature, none about AI. The first
  fetch is kept in corpus/raw/hn/attic/.
- YC text is the directory's own marketing copy, and YC is one accelerator's taste.
- Phrases need 3 items to exist, so a new term in one talk is invisible.
- Talk and show descriptions are written by the channels and shows, not by the speakers; chapter lists add many
  phrases per talk, so talks weigh more per item in the currents (27% of the weight from 1,539 talks). Chapters are the
  channels' own; YouTube's automatic chapters are not used.
- Podcast episodes are a seeded random draw of the AI episodes, so per-show counts are by design; views are not
  comparable across shows; podcasts do not shape the currents yet.
- Groups, currents and phrase types come from code plus a model's judgment and are labelled so.
- About AI is a word list or a model's answer (Jev, which sees only the title and the first 600 characters of the
  text); it favours keeping items, so some items it calls about AI only mention it. Hacker News, arXiv, YC and the
  venues other than UIST hold only items it calls about AI. For Hacker News titles its recall is about 87%: essays
  whose AI angle is only in the linked article are missed. Show HN's AI share as a band.

## Files and rebuild

The build runs in this order (the `Makefile` at the project root has the same steps: `make fetch`, `make enrich`,
`make build`, and `make paid ALLOW_PAID=1` for the Jev steps). Use the project environment (`uv sync --frozen`, then
`.venv/bin/python -I`); the heavy steps run inside a memory cap (`systemd-run --user --scope -p MemoryMax=4G
-p MemorySwapMax=0 nice -n 10`).

**Build**

```
scripts/corpus/fetch_history.py hn|arxiv     # Hacker News 150+ and arXiv cs.HC since 2025 into corpus/raw/ (free, keyless, slow)
scripts/corpus/fetch_venues.py               # CHI, DIS, IUI, C&C proceedings and PACM HCI, whole (Crossref + Semantic Scholar)
scripts/corpus/fetch.py uist|yc              # UIST (Semantic Scholar) and Y Combinator companies (yc-oss mirror)
scripts/corpus/fetch_podcasts.py             # the podcast feeds (public RSS)
scripts/corpus/fetch_hn_text.py hn|links|build   # HN self text, linked pages and top comments into research/hn-text/
scripts/corpus/build_corpus.py               # items.jsonl (calls build_spoken.py; about-AI flag, clean-up); needs
                                             # areas/ai-discourse/exclude_orgs.local.txt (may be empty)
scripts/corpus/counts.py                     # counts.json, the page build's guard
scripts/corpus/phrase_candidates.py          # candidates (spaCy); then phrase_review_prep.py makes review files and a
                                             # model reviews them (labels/review-out-*.tsv, committed)
scripts/corpus/build_phrases.py              # phrases.json, item_phrases.json
scripts/corpus/embed_rich.py                 # work/emb-gemma-rich-full.npy: full text, about 95 min on CPU
scripts/corpus/make_space.py                 # work/space-gemma-rich-full-coral0.3.npy: centred + CORAL 0.3 (seconds)
scripts/corpus/build_map.py --space space-gemma-rich-full-coral0.3.npy   # map.json, phrase_map.json, work/cluster-brief.json
scripts/corpus/fix_stranded.py               # moves works the layout stranded far from their text neighbours
scripts/corpus/build_currents.py             # currents.json
scripts/corpus/names_guard.py                # do the model's names (labels/names-*.json) still fit? (the page build runs it)
atlas-v3/build.py                            # atlas-v3/data.json and index.html
atlas-v3/checks/recompute.py                 # every number on the page, recomputed independently
pipeline/parity.py                           # all of the above checks, and data.json against the golden copy
```

Paid steps (Jev; need `JEV_API_KEY` and `--allow-paid`, cost cents; their answers are committed in labels/ and reused):
`jev_ai_test.py raw` and `all` (about AI), `jev_contribution.py` (what a paper contributes), `jev_trial.py label`.
Spoken items (talks) rebuild only from the frozen seed and the cached corpus/raw/spoken files; `fetch_spoken.py`
scrapes YouTube with yt-dlp and refuses to run without `--allow-terms-risk`.

**Studies and audits, not needed for a build**

```
scripts/corpus/jev_trial.py sample|jev PASS       # the Jev trial (300 items, two Opus passes as gold)
scripts/corpus/ai_flag_audit_history.py DIR       # the about-AI flag audited on the history items
scripts/corpus/ai_flag_audit_venues.py DIR        # ... and on the venue papers
scripts/corpus/ai_flag_eval.py                    # how each about-AI method scores
scripts/corpus/map_cap_check.py                   # the map fitted on every item, against the capped fit
scripts/corpus/eval_space.py EMB SPACE            # the titles space against the map space
scripts/corpus/currents_stability.py              # how stable the currents are, and what the cap and counting change
scripts/corpus/history_checks.py                  # bar sensitivity, old against new, twins, vocabulary, split-half
scripts/corpus/spoken_checks.py                   # before/after checks for the spoken sources
scripts/corpus/naming_brief.py                    # the brief a model names the groups from (labels/names-*.json)
python3 corpus/table/build.py && python3 scripts/assemble.py corpus/table   # page "Corpus table"
python3 corpus/page/build.py && python3 scripts/assemble.py corpus/page     # page "Atlas corpus"
```

The two page builders above (`corpus/table/`, `corpus/page/`) are not in the public repository; the table page
inlines fetched text.

The page "Corpus table" shows every item as one row with search, filters, sorting, a reading panel and CSV export.
`corpus/table/build.py` writes `data.json` (one row per item, inlined) and `detail.json` (full text, points, chapters and
nearest items, loaded after the table shows). It adds one convenience: of the currents an item sits in, the "main" one
shares most of its phrases. A link keeps the view: filters, sort and the open item live in the address (`#item=R858`).
