# Official talk abstracts (3 Dec 2026)

**Outcome.** 1,016 of the 1,539 corpus talks (66%) now have the abstract their conference published, fetched from
the conference's own site rather than from YouTube. 887 of these are high-confidence matches, 74 medium and 55 low
(see "Matching"). Figma Config and Hatch are almost fully covered; AI Engineer is at 64%, because many recorded talks
never appeared on a published schedule. Nothing in `corpus/` changed.

## Files

| File | What |
|---|---|
| `fetch.py` | Fetches every source below through `polite` (shared rate limiter, stop on 403). Skips what is on disk. `python3 fetch.py [aie hatch figma terms]` |
| `match.py` | Parses `raw/`, matches sessions to corpus talks, writes the files below. About 80 s, standard library only. `python3 -I match.py` |
| `raw/` | Everything fetched, per source (`aie/`, `figma/`, `hatch/`, `terms/`), plus `fetch-log.tsv` (one line per request by `fetch.py`). 57 MB, most of it `aie/talks.json` (20 MB, the talk library with slide text) and Wayback pages. |
| `sessions.jsonl` | 1,925 sessions parsed from raw (event, title, speakers, abstract, source_url, YouTube id when the source has one) |
| `abstracts.jsonl` | 1,016 rows: `id`, `abstract`, `source_url`, `match_method`, `score`, `confidence`, `session_title`, `session_speakers`, `session_event` |
| `coverage.json` | Per corpus event: talks, matched, coverage %, by method and confidence, sessions found without an abstract, not found |
| `unmatched.json` | Corpus talks not found (with the best candidate and why it was refused), talks whose session has no abstract, and 451 sessions with an abstract that match no corpus talk |
| `compare.json` | Per matched talk: words in the abstract, words in the YouTube description, share of the abstract's word 3-grams found in the description |
| `terms.md` | Each site's robots.txt and terms, quoted with links |

## Where the text came from (one structured source per event where one exists)

| Event | Source | Sessions with abstract |
|---|---|---|
| AI Engineer World's Fair 2026 | `ai.engineer/worldsfair/2026/sessions.json` (the `sourceUrl` the site's data guide names for its schedule tool) | 493 of 561 |
| AI Engineer Europe 2026 | `ai.engineer/europe/2026/sessions.json` | 146 of 196 |
| AI Engineer CODE 2026 | `ai.engineer/code/2026/sessions.json` | 77 of 108 |
| AI Engineer NYC 2026 | `__NEXT_DATA__` of `ai.engineer/nyc/2026/schedule` | 139 of 167 |
| AI Engineer World's Fair 2025 | `ai.engineer/sessions-speakers-details.json` (the schedule page's "For hackers" link) and the Sessionize raw JSON it also links (`sessionize.com/api/v2/w3hd2z8a/view/All`); the longer copy of each session is kept | 271 + 224 rows |
| AI Engineer Summit NY 2025 | `__NEXT_DATA__` of `ai.engineer/summit/2025/schedule`; carries each session's YouTube link | 62 of 76 |
| AI Engineer CODE 2025 | the schedule's JS bundle (`/2025-static/.../9365-*.js`; the page offers it as `aie-code-summit-2025-schedule.json`) | 63 sessions and workshops |
| Figma Config 2026 (SF) | Wayback capture of `config.figma.com/san-francisco/agenda/` (11 Aug 2026); the page data holds every talk with its description | 106 |
| Figma Config 2025 (SF) | Wayback captures of 31 `san-francisco/session/<id>/` pages and the speakers page (Apr 2025); the 2025 agenda page has no descriptions | 76 |
| Figma Config London 2025 | Wayback captures of 10 `london/session/<id>/` pages | 10 |
| Figma Config India 2026 | Wayback capture of `config.figma.com/india/speakers/` (15 Oct 2026) | 40 |
| Figma Schema 2025 | `schema.figma.com` (live): titles and speakers only, **no abstracts published** | 0 |
| Hatch 2025, 2026 | `vault.hatchconference.com/<year>/<talk>/` (28 pages from the Vault sitemap); abstract in the page's JSON-LD, YouTube id in `embedUrl` | 28 |

The live config.figma.com now shows Config 2027 only, so all Figma Config pages came from the Wayback Machine. A
Figma session page also carries a few related talks with their descriptions; `source_url` names the page the text
was read from. AI Engineer's talk library (`api/data/talks`) gives each recording's event and speakers by YouTube id;
it is used to fill missing speaker names and to add the right event when the corpus label differs. Its `summary`
field and the `.md` talk write-ups are AI Engineer's own generated summaries, not the session abstracts, so they are
not used. Requests: about 180 in all (106 by `fetch.py`, the rest exploration through `polite get`), no 403, a few
503/504 from the Wayback Machine waited out.

## Matching

Within the talk's own event (plus the event AI Engineer's library gives the recording, when different). Methods,
strongest first: `video_id` (the source carries the YouTube id), `title`/`title+speaker` (equal normalised titles),
`fuzzy+speaker` (title similarity at least 0.72, a speaker agrees, clear margin), `content`/`content+speaker` (the
YouTube description repeats at least 60% / 30% of the abstract's word 3-grams), then `speaker+title` and
`fuzzy_title` (medium) and `speaker+topic` (low: the speaker's only session at the event, and the IDF-weighted word
cosine of title plus text is at least 0.2). The 0.2 bar was set from measurements: random talk and session pairs
score below 0.08 in 99% of cases, a talk against the closest wrong session of its own event below 0.15 in 90%. A
session claimed by two talks with equal scores goes to neither. For strict use, keep `confidence == "high"`.

Spot check by eye (about 50 rows across the methods): the high and medium rows looked right; in the 55 low rows
most looked right and a few were doubtful (for example "Stop Telling Agents How" against "Event-Based Multi-Agent
Financial Workflows", 0.22). The low rows are kept but marked.

## Coverage

| Corpus event | Talks | Matched | % | High / medium / low | Session found, no abstract | Not found |
|---|---:|---:|---:|---|---:|---:|
| AI Engineer World's Fair 2025 | 304 | 236 | 77.6 | 233 / 2 / 1 | 3 | 65 |
| AI Engineer World's Fair 2026 | 539 | 345 | 64.0 | 297 / 33 / 15 | 37 | 157 |
| AI Engineer World's Fair 2026 online | 2 | 0 | 0 | | 0 | 2 |
| AI Engineer Europe 2026 | 195 | 124 | 63.6 | 116 / 3 / 5 | 22 | 49 |
| AI Engineer NYC 2026 | 160 | 80 | 50.0 | 21 / 31 / 28 | 0 | 80 |
| AI Engineer Summit NY 2025 | 69 | 31 | 44.9 | 31 / 0 / 0 | 5 | 33 |
| AI Engineer CODE 2026 | 53 | 21 | 39.6 | 13 / 4 / 4 | 2 | 30 |
| AI Engineer CODE 2025 online | 17 | 0 | 0 | | 0 | 17 |
| Figma Config 2025 | 82 | 76 | 92.7 | 73 / 1 / 2 | 0 | 6 |
| Figma Config 2026 | 72 | 67 | 93.1 | 67 / 0 / 0 | 0 | 5 |
| Figma Config India 2026 | 13 | 13 | 100 | 13 / 0 / 0 | 0 | 0 |
| Figma Schema 2025 | 10 | 0 | 0 | | 0 | 10 |
| Hatch 2025 | 13 | 13 | 100 | 13 / 0 / 0 | 0 | 0 |
| Hatch 2026 | 10 | 10 | 100 | 10 / 0 / 0 | 0 | 0 |
| **All** | **1,539** | **1,016** | **66.0** | 887 / 74 / 55 | 69 | 454 |

No talk or session mentioned the off-limits employers.

## Abstracts against the YouTube descriptions (`compare.json`)

| Family | Matched | Median words, abstract | Median words, YouTube | YouTube repeats the abstract (3-gram share at least 0.6) | Almost no overlap (below 0.1) |
|---|---:|---:|---:|---:|---:|
| Figma Config | 156 | 72 | 76 | 94% | 3% |
| Hatch | 23 | 109 | 153 | 4% | 83% |
| AI Engineer 2025 events (WF, Summit) | 267 | about 90 | about 160 | 94% | 5% |
| AI Engineer 2026 events (WF, Europe, NYC, CODE) | 570 | 61 to 133 | 67 to 233 | 0 to 25% | 72 to 99% |

- **Figma:** the YouTube description is the session abstract, word for word. Swapping sources changes the route,
  not the words.
- **AI Engineer 2025:** the YouTube description is the abstract plus chapters, links and a bio. The abstract alone
  is the cleaner text. (The Summit 2025 schedule text reads like a post-event summary, "Lux Capital Partner Grace
  Isford discusses ...", and matches YouTube; it is what the schedule page shows.)
- **AI Engineer 2026 and Hatch:** different texts. The abstract is the speaker's pitch, written before the talk
  ("This session introduces Strands Agents, an open-source framework that lets developers control physical sensors
  ..."). The YouTube description is a third-person write-up of what was actually said, often longer and more
  concrete ("Sandhya Subramani asks her rover how many people it can see ... Scout is a small four legged robot
  running a Raspberry Pi"). For phrases and currents, the abstract carries the talk's framing and vocabulary; the
  YouTube text carries what happened on stage. Hatch: "Since February, Mews has radically restructured its R&D: 500+
  designers, PMs, and engineers now work around personas" (69 words) against YouTube's "Discover how Marina Rico
  ... turned a failed attempt at implementing personas into a powerful lesson" (140 words, SEO voice).

## What is still missing and how it could be found

- **Speaker not on the event's schedule (261 AI Engineer talks).** Mostly World's Fair 2026 (online track, expo
  and sponsor stages), NYC 2026 and CODE 2025 online talks. The CODE 2025 event page lists online speakers by name
  only; the World's Fair 2026 online track is in AI Engineer's library as `worldsfair-2026-online-track` with no
  schedule. Route: ask AI Engineer (hello@ai.engineer) whether online-track and expo abstracts exist; their data
  guide invites contact. Sessionize may hold the CFP abstracts, but only the organiser can publish them.
- **Retitled talks the matcher would not risk (150).** 101 where the speaker has one session at the event but the
  titles and texts are too far apart, 49 where the speaker has several sessions. A person could settle most of them
  in an hour from `unmatched.json`, which lists the best candidate for each.
- **Session found, no abstract (69).** Mostly keynotes and workshops the schedule lists without a description.
- **Schema 2025 (10).** Figma published no abstracts; titles and speakers only.
- **Compilations (29).** Livestream days and "AI Engineer NYC: OpenAI, Blackstone, ..." videos have no single
  abstract.
- **Figma Config 2025 (6).** The Wayback Machine has 31 of the SF session pages from 2025; a later Config 2025
  capture of `/san-francisco/speakers/` or the virtual agenda might fill the rest.
- A Jev check over the 55 low and 74 medium matches (does this abstract describe this talk?) would cost cents;
  not done (no Jev in this run).
