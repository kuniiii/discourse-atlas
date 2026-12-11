# What each item's text is

A map places an item by what it is about, so how much of it is read matters. Until 10 December 2026 a talk was placed by
its title, its abstract and its YouTube description, and the whole of it was never read. This page says what is read
now, what the test showed, and how to make it again. Rights: `research/rights.md`, Full texts.

## Before and after

"Title alone" counts the items with nothing but a title, or with under 120 characters in all; "now" counts what search
and the copies of the maps read. "Long text" is the transcript, the whole post, the linked page or the paper, in passages of about 200 words.

| map | items | how many | title alone before | and now | median characters before | with a long text now | its median | what places it now |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| AI and HCI | AI Engineer talks | 1,339 | 20 | 9 | 730 to 1,702 by event | 1,317 (1,291 a transcript, 26 the site's write-up) | 18,294 | title, abstract, description; in the copy, the transcript too |
| | Figma Config and Hatch talks | 200 | 0 | 0 | 869 and 1,759 | 0 | | title, abstract, description |
| | podcast episodes | 465 | 23 | 7 | 627 to 2,559 by show | 208 | 79,248 (Latent Space) | notes and key points; in the copy, the transcript too |
| | Hacker News stories | 4,696 | 1 | 1 | 3,065 | 3,500 | 3,361 | title, own text, linked page, five comments |
| | papers | 9,226 | 10 | 10 | 1,272 | 6,352 | 18,726 (14 passages of each) | title and abstract |
| | YC companies | 1,322 | 105 | 105 | 435 | 0 | | one line and description: all there is on disk |
| Hacker News | stories | 20,744 | 21 | 6 | 1,200 | 3,518 | 3,996 | title, own text, three comments |
| Machine learning | papers | 7,500 | 0 | 0 | 1,100 | 0 | | title and abstract |
| | Hacker News stories | 4,696 | 0 | 0 | 3,065 | 3,500 | 4,002 | the AI map's vectors |
| Tools for thought | posts | 987 | 134 | 11 | 1,100 | 984 | 4,856 | title and the first 1,100 characters; in the copy, the whole post |
| | papers | 950 | 11 | 11 | 1,100 | 263 | 18,429 | title and abstract |
| | Hacker News stories | 609 | 1 | 1 | 1,100 | 14 | 1,437 | title, own text, comments |

Counted on 11 December 2026 (`passages.py stats --area NAME`). A long text is there to be searched at once; it places a
work only in the copies below, until those go live. Papers and posts of the other maps are cut at 1,100 characters to
be placed, which is most of an abstract.

## What it is used for

**To find things.** The MCP's search reads the passages. The works of the two nearest passages are among the first five
answers, with the time they were said at and a link that opens there:

```
[T378] Context Platform Engineering to Reduce Token Anxiety | CODE 2025 online, Nov 2025 | ... | https://www.youtube.com/watch?v=NTBX-wxUhHs
    said at 11:38: "And as a result, you get a higher cache hit rate. ..." https://www.youtube.com/watch?v=NTBX-wxUhHs&t=698s
```

**To place things.** A work's vector can be half its own (title, abstract, description) and half the mean of its
passages. The live maps do not do this yet; two copies show what it changes (below). Phrases never read a long text: an
hour of talk names everything once, and a talk that mentions a thing is not about it.

## The tests

Forty-one questions, each written by hand from a passage in the middle of a transcript in other words than the
passage's (`research/full-text/questions.json`). Is that talk found, among 1,289 talks and among all 17,248 works? And on
the map: of a talk's 15 nearest works, how many are of another kind (papers, news, companies), and how many share a
phrase with it; the same for papers, because long text once made papers find only papers (`research/rich-space/`).

| a talk's vector | among talks: first | first 10 | among all: first 10 | a talk's nearest: other kinds | share a phrase | a paper's nearest: other kinds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| title and abstract (today) | 5% | 20% | 0% | 80% | 36% | 12.6% |
| three quarters today, a quarter transcript | 5% | 27% | 5% | 79% | 38% | 12.7% |
| **half today, half transcript** | 10% | 39% | 12% | 79% | **39%** | 12.6% |
| a quarter today, three quarters transcript | 22% | 49% | 15% | 79% | 38% | 12.4% |
| the transcript alone | 24% | 59% | 20% | 81% | 36% | 12.1% |
| *by its best passage, not one vector* | **54%** | **83%** | | | | |

(`research/full-text/test_vectors.py all`; 26,962 passages of 1,289 talks; the last row gives each talk its best passage's score.)

- **Half and half wins for the map.** The talk is found about twice as often, its neighbours share phrases a little more
  often, and neither talks nor papers turn inward. More transcript than that finds more and starts to lose shared
  phrases, and the papers' share of other kinds: what a talk is about is in its abstract, and what else it says is in
  its transcript.
- **The old danger is real, and has a cure.** Long text of one kind leans one way. When 41 talks alone got the mean of
  their passages, a third of their neighbours were each other (33%, from 1%). Moving the group back to where it stood
  first (`passages.py settled`) brings that to 1%. When every talk has a transcript, the map's own step (each kind
  centred, CORAL) does nearly the same.
- **The site's write-up of a talk does no better** than its transcript (among the 41: first 10 at 51% against 54%), so it stands in only
  where there is no transcript.
- **For finding, passages beat any one vector.** The talk is first for 54% of the questions by its best passage, and
  for 5% by its own vector today.
- **Two ways to embed a passage.** The model's prefix for documents (`title: ... | text: ...`) found the talk first for
  89% of 36 questions among 50 talks; the map's own clustering prefix for 78%. The first is used.

Search as a whole (`research/full-text/test_search.py`; first 8 answers):

| | the 41 questions: that talk in the first 8 | 200 titles as questions: the work first | in the first 8 | 30 plain topics: the first 8 are |
| --- | ---: | ---: | ---: | --- |
| search without passages | 2% | 90% | 93.5% | 57% research, 22% news, 13% talks |
| search with the talks' passages | 68% | 90% | 94.5% | 51% research, 18% news, 22% talks |
| search now, the papers' passages in too | **63%** | 90% | 94.0% | 55% research, 23% news, 15% talks |

Passages do not weigh in the order itself (at any weight a work whose title was typed stops coming first: 71% at full
weight). The works of the two nearest are put third and fifth at the latest, when they are near at all, and the nearest
talk or episode sixth when neither of the two is one: a paper's passages outnumber a talk's.

## On the frozen maps

`scripts/corpus/place_text.py` gives the works whose text grew their new vector and moves a work only on a clear vote:
eight or more of its 15 nearest are in another place, and fewer than half as many in its own. Nothing is fitted again.

| map | works with a new vector | moved | by the same rule with today's vectors | read by hand |
| --- | ---: | ---: | ---: | --- |
| AI and HCI (`runs/ai-discourse-text/corpus/map.json`) | 1,525 talks and episodes | 74 | 20 | of 40: 27 better, 7 as good, 6 worse |
| Tools for thought (`runs/tools-for-thought-text/corpus/map.json`) | 984 posts | 54 | 13 | of 45: 32 better, 11 as good, 2 worse |

Better is, for example, "Brains vs Hands: How to Run AI Agents Safely in Production", from Coding agents, IDEs and code generation to
Agent infrastructure; a talk on a robot called Reachy Mini from Voice agents to Robots; two talks whose titles do not
say they are about health, to Clinical AI; "Local-first software with Martin Kleppmann" from The Metamuse podcast to
Local-first software. Worse is, for example, a talk on software architecture put with buildings, and two on Gemini put
with chips. Both copies are worth making live; neither is.

## Make it again

```
.venv/bin/python -I scripts/corpus/fetch_transcripts.py count       # then aie, feeds, syntax, lenny; posts and links per area
.venv/bin/python -I scripts/corpus/fetch_papers.py corpus/items.jsonl runs/tools-for-thought/items.jsonl
.venv/bin/python -I scripts/corpus/passages.py make  --area NAME
.venv/bin/python -I scripts/corpus/passages.py embed --area NAME    # hours, in the memory cap; goes on from where it stopped
.venv/bin/python -I scripts/corpus/place_text.py --area NAME --kinds posts
```

The AI map's passages live in `runs/ai-discourse-text/work/` (`DAP_OUT=runs/ai-discourse-text`, with a link there to
`corpus/items.jsonl`), so `corpus/` stays as it is. `DAP_DATA_ROOT` names the checkouts that hold the vectors and the
pages fetched before. An area that is fitted anew can count its long texts with `embed: {kind: gemma, passages: 0.5}` in
its `area.yaml`.

| File | What |
| --- | --- |
| `runs/text/` | the raw answers, kept once each, and the embedded passages (`emb-cache/`), shared by all areas |
| `RUN/work/passages.jsonl` | a passage a line: the item, its number in it, the second or the heading it starts at, the link, the text |
| `RUN/work/passages-gemma.npy`, `.ids.json` | their vectors (half precision), `<item>#<number>` |
| `mcp/atlas_mcp/passages.py` | finds the passages nearest a question; `find(query, area)` for other tools |

None of these files is committed or part of a page.

## Not read

- **Talks that are only on YouTube**: Figma Config (177) and Hatch (23). YouTube's terms bar it.
- **Episodes with no transcript** in their feeds: The a16z Show (48), No Priors (47), Dive Club (44), Design Better (10)
  and 51 of Latent Space's.
- **On Substack, whose terms bar it**: The Pragmatic Engineer (31) and 25 of Lenny's Podcast's (1 more has no file). 21
  more of Lenny's come from its own public pack.
- **Papers**: ACM's are placed by their abstracts. arXiv's come from arXiv's bulk copy (6,353 of 6,359 are there); a
  paper gives 14 passages at most, how it begins and what it found. Those of the tools-for-thought map can be searched;
  the AI map's 83,816 are embedded newest first, and `passages-gemma.ids.json` lists the ones done. The 7,500 papers of hn-ml would be another 105,000 passages,
  about seven hours of embedding on this machine, and are not read.
