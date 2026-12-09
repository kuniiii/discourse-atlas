# Podcasts across topics (5 Dec 2026)

The question: a podcast episode often covers more than one topic, so one dot per episode can mislead. Is there a way
around it? Jev calls were allowed for this study. Page: "Podcasts across topics" on the shelf (`page/index.html`, made by
`build_page.py`; every number on it is computed there).

## Outcome

One episode stays one item and one dot. It is also listed in every cluster that holds 15% or more of its chaptered
time ("also discussed here"), with a link to the first minute it gets there. Chapters are the show's own timestamps;
Jev labels each chapter with one of the 64 cluster names. 234 of 465 episodes gain 388 entries; no count, phrase or
current moves (`corpus/podcast-segments.json`, `make segments`).

## What text exists

`inventory.json` (`podcast_segments.py inventory`). 297 of 465 episodes have 3+ timestamped chapters (296 keep 3+ once
intro, sponsor and outro chapters are left out), 2 more a
key-point list; 167 have only notes (Latent Space 94, The a16z Show 41). 223 feeds link a transcript (Latent Space,
Lenny's, The Pragmatic Engineer); none is fetched or stored by the pipeline.

## How it was tested

- Sample: 12 episodes, seeded by show (`sample.py`): 9 with chapters, 3 without.
- Judge: a model that saw only the cluster names, the notes and the chapter titles (`corpus/work/podcast-segments-judge-brief.md`),
  never a method's output, named 1-3 expected clusters per episode and one cluster (or small talk) per chapter.
- Methods (`compare.py`, `results.json`): today's whole-text dot; (a) a dot per chapter, placed by embedding
  (`embed_place.py`, place_new.py's rule) with and without the episode title, or labelled by Jev (`jev_place.py`);
  (b) one dot plus "also listed", by embedding or by Jev; (c) the dot moved to the cluster with most time; (d) the
  whole text's 15 nearest works; for no-chapter episodes also notes sentences, Jev on the notes, and one transcript in
  5-minute windows (fetched once into the session scratchpad through polite, not kept).
- Corpus-wide numbers: `corpus_stats.py`, `corpus-stats.json`.

## Findings

- Chapter titles are too short to embed: 34% of chapters land in the judge's cluster (7% without the episode title).
- Jev on the names: 63% (region 77%). Both Jev and the judge read names: a shared bias, so check the per-chapter
  tables on the page by eye. Asked twice, Jev gave the same pick for 109 of 111 chapters.
- Today's dot is in an expected place for 7 of 9; one dot plus Jev's "also" finds 15 of 25 expected places (7 today)
  and the judge agrees with 22 of its 23 places.
- A dot per chapter: 4,089 dots for 298 episodes, each episode counted about 13 times. Rejected.
- Moving the dot (c) to its Jev-dominant cluster gets the judge's first choice for 7 of 9 (4 of 9 today), but it moves
  map counts and the golden data. Left as an option for Peter. Over every episode, 83 of 298 dots sit in a cluster
  none of their chapters is labelled with.
- No chapters: 3 episodes are too few. They stay one dot. Jev on the notes is the next candidate.

## Jev spend

`jev-spend.tsv`: $0.28 in 4,212 calls (sample $0.008, all chapters $0.274). Budget given: under $5.
