<!-- Research agent report, 2 Dec 2026 (canon-sources-research workflow). Links were opened by the agent in that run. -->
# HackerTube (Karpathy, 31 Oct 2026): how it works, its derivatives, and what the atlas can use

**Bottom line.** HackerTube is one batch job plus a small server on a VPS. Its server code was never published. The HN data came from the `open-index/hacker-news` Parquet copy on Hugging Face, not from BigQuery, Algolia or scraping. Claude Sonnet 5.5 labeled every HN comment that links a YouTube video. Video metadata came from the **YouTube Data API with a free key** Karpathy made himself. The ODC-By data zip holds no YouTube metadata beyond video id, title and channel. **The data stops in August 2026.** The Parquet copy stopped updating on 22–23 Aug 2026, and in the zip no video was first linked after May 2026 (I checked this against the zip). Dozens of "HackerTube, but for X" sites followed within days. The three closest to the atlas are HackerPapers (arXiv papers, built on Algolia), HackerTV (kept current weekly through Algolia) and an Apple TV fork with its own live ingest.

## 1. The pipeline

- **How it was built.** Karpathy's blog post says Opus 5.5 in the Claude Code desktop app did it in about 2 hours. Opus "downloaded all comments of HackerNews, filtered them, ran Sonnet over them in a Workflow". His only manual steps were the YouTube API key in Google Cloud, booting a VPS, and buying the domain and setting its DNS. On token use, his HN comment 50319793 says: "504M input tokens (90% cached), 7.6M output tokens. 90+% of that was Sonnet calls to label the comments", and about 1M Opus tokens for the app and deploy.
- **HN source.** DATA.md names the `open-index/hacker-news` dataset on Hugging Face (ODC-By, one Parquet file per month). Karpathy, comment 50320784: "There turns out to be an export on HuggingFace as well as a bunch of parquets." That dataset's card says its history comes from the ClickHouse Playground, which mirrors the HN Firebase API, and that live items are polled from the Firebase API. No BigQuery, no Algolia.
- **Finding and filtering links.**
  - Every comment from 2007 to 2026 was scanned for YouTube links. That gave "well over a hundred thousand different videos" (about page).
  - A mention counts only if the comment has at least 100 characters of its own text.
  - A video is kept if at least 3 different people mentioned it in at least 3 different months.
  - At most 20 mentions are kept per video, favouring different commenters.
  - Result (`/api/stats`): 6,454 videos, 39,834 labeled comments, 15,041 recommenders, 16 areas, 150 categories.
- **Labels.**
  - Sonnet 5.5 read each mention together with its HN story title. It assigned a stance: `strong_rec`, `rec`, `reference`, `joke` or `critical`.
  - It also wrote topics, a "why" of 15 words or fewer, and a verbatim quote that is checked to occur in the comment.
  - About 25% of the videos were only cited, never recommended.
- **Cards and taxonomy.**
  - Sonnet wrote a card per video from its mentions plus YouTube metadata: summary, `why_hn`, content type, level, shelf life (evergreen, dated or news), and topics.
  - Claude drafted the taxonomy from the data. Each video gets 1 to 3 categories.
  - Score = `rec_months + 0.5 × months with a strong recommendation`. This deliberately favours lasting recommendations over spikes.
- **Video metadata.**
  - Comes from YouTube Data API v3 `videos.list`: 50 ids per request, 1 quota unit each. All videos take about 130 requests.
  - The default quota is 10,000 units per day (Google's getting-started doc).
  - About 6% of linked videos were already deleted or private.
  - No yt-dlp and no oEmbed are mentioned anywhere.
- **Thumbnails.**
  - No API is used. The default is `https://i.ytimg.com/vi/<id>/hq2.jpg`, an automatic frame from the middle of the video, with `hqdefault.jpg` as the fallback.
  - A settings toggle switches between them. The server can also run with `--frames local`, but `/api/config` currently returns `frames_source: youtube`.
  - Playback uses the `youtube-nocookie.com` embed.
- **Search.** Uses `BAAI/bge-small-en-v1.5` (fastembed's quantized ONNX build, 384 dimensions, no prefix) over title, channel, topics, categories, summary and the HN "whys". The top hits are reranked with `jinaai/jina-reranker-v1-turbo-en`.
- **Recommendations.**
  - There are no accounts. Likes, dislikes and seen videos live in `localStorage` and are sent to `/api/feed`.
  - The feed mixes classics, hidden gems (under 100k YouTube views), recent favourites, unexplored topics, embedding neighbours, and "HN people also recommend" (shared recommenders, from `related.jsonl`).
  - The playlists are curated by Claude.
- **Hosting.** Not static. A JSON API (`/api/feed`, `list`, `search`, `video`, `related`, `playlist`, `stats`, `export`, `config`) runs on Karpathy's VPS. `github.com/karpathy/hackertube` returns 404. Karpathy, comment 50320084: "I didn't publish the server because it's a vibe coded mess".
- **The archive.**
  - `hackertube-data.zip` is 17.8 MB, exported 2026-10-31.
  - Contents: `DATA.md` (written for agents), `videos.jsonl`, `mentions.jsonl` (HN username, month, story title, stance, quote, comment text cut at 1,500 characters), `taxonomy.json`, `related.jsonl` (counts only), `embeddings.npy` (float16, 6454×384) and `embedding_ids.json`.
  - License: **ODC-By 1.0**. Credit HackerTube and open-index. Comments remain their authors' work.
- **Freshness (verified).**
  - Mention months in the zip run from 2007-02 to 2026-08, with only 103 mentions in August.
  - The latest first-mention month of any video is 2026-05.
  - The Hugging Face `stats.csv` ends with the row `2026,8,...,2026-08-22T09:19:48Z`, and the dataset's `lastModified` is 2026-08-23, even though its card says "live-updated every 5 minutes".
  - In the thread, dang wrote: "I think the data dump used to generate the site might be out of date?"
- **Changelog after launch** (Karpathy, comment 50320460):
  - Filters for date, duration and type.
  - A "Recently recommended" sort and a like-ratio sort.
  - "Play all on YouTube", which builds a temporary `watch_videos` playlist.
  - "Longs" (videos over an hour), "Hidden gems" and "Evergreen only".
  - The YouTube-looking logo was removed.

## 2. How he handled YouTube's rules

- **What he did.**
  - He did not redistribute YouTube metadata (descriptions, views, likes, durations, publish dates, tags), "because YouTube's API terms don't allow it". The export keeps only the video id, title and channel ("as shown publicly").
  - Forks are told to get their own key, keep it private, attribute YouTube, and "refresh what you store from time to time".
  - The mid-video frame is served from YouTube's own CDN, not rehosted. The reason given is anti-clickbait, not legal. Karpathy, comment 50320226: "The average thumbnail on YouTube these days is some guy looking like HOLY SHIT".
  - The site carries a "not affiliated" notice and uses the privacy-enhanced embed.
- **Policy text I opened** (YouTube developer policies, last updated 2026-11-06):
  - Non-Authorized Data may be stored "not longer than 30 calendar days". Statistics must not be stored for more than 30 days.
  - Clients must not "replace API Data with similar, independently calculated data, or ... use API Data to create new or derived data or metrics".
  - "Do not aggregate API Data except ..." (an exception for channels under the same content owner).
  - Branding is required wherever YouTube content is shown.
- **Possible tension.** This is my reading, not a ruling. The "hidden gems" filter (views below 100k), the like-ratio sort, and Sonnet cards written partly from YouTube metadata look like "derived data or metrics". The site gives no refresh cadence. I did not verify how the exported titles and channels were obtained; most likely through the API.
- **Thread warnings** (not verified):
  - One builder said Google "came at me quite fast" over his DEF CON video site for being an alternate search index and for storing API data. That site is now down.
  - Another commenter linked policy sections III.E and III.F.

## 3. Derivatives on HN (since 25 Oct 2026, Algolia; points and comments as fetched today)

| Date | Pts / comments | Story (HN id, link) | What it does; how it differs |
|---|---|---|---|
| 11-01 | 1870 / 308 | HackerBooks (50326821, hackerbooks.org) | About 16.5k books mentioned by 2 or more commenters, including unlinked names, so matching errors creep in. Python + DuckDB over the HN dump. Static JSON on Cloudflare, covers on R2. Sonnet labels agreed with Opus on 85% of 400 mentions. Uses Open Library as a fallback. |
| 11-03 | 491 / 84 | HackerTV (50346755, hackertv.org) | HackerTube's catalogue as 24/7 TV channels. "Seeded from HackerTube (ODC-By) ... kept current weekly from new HN comments via the HN Search API", labeled with Claude. This fixes the staleness. |
| 11-02 | 339 / 104 | Wikihack (50333339, wikihack.netlify.app) | Wikipedia articles mentioned on HN, in a TikTok-like feed. Frontend only. "Rising" ranks the last 12 months. |
| 11-04 | 15 / 10 | Unclickbait (50369277) | Browser extension that applies HackerTube's mid-frame thumbnail to all of YouTube. |
| 11-10 | 15 / 8 | Y Recombinator (50442257) | HN comments that link other HN threads. Sonnet filters the real recommendations, ranked by distinct people. Static site. ODC-BY data including about 400k HN-to-HN links. Added an "Author here" page. |
| 11-02 | 13 / 0 · 11 / 4 | hnrepos (50342272), HackerRepos (50385952) | Repositories mentioned on HN. |
| 11-02 | 11 / 12 | Ask HN: worried about this flood of HackerTube-but-for apps? (50336496) | Pushback: "signal-and-value collapse". |
| 11-02 | 8 / 4 | HackerTube for Apple TV (50335401; repo Jnaina/hackertube-tvos) | Own live backend on a home server. Full archive backfill (257k videos, 407k mentions). Ingests from the official HN API every 15 min. Fetches titles from YouTube every 15 min and re-checks every 45 days. Topics from a local LLM. Publishes static JSON to Cloudflare every 3 h. Filter: 2+ people, or a story with 10+ points, or a mention in the last 30 days (about 43k videos). |
| 11-02 | 3 / 0 | HackerPapers (50334102, hackerpaper.kaipfister.de) | arXiv, alphaXiv, HF Papers and ar5iv links in HN comments and submissions, found through the Algolia HN API with daily updates. Ranked by distinct commenters (2 or more). Paper metadata "via arXiv". The closest match to the atlas's research lens. |
| 11-06 / 11-08 | 2 / 0 · 1 / 0 | Hackercasts (50390066), HackerPodcast (50414398) | Podcasts. Hackercasts lists 1,157 podcasts with 12,361 recommendations, static on Cloudflare. |
| 11-02 | 2 / 0 | Querying HackerTube, HackerBooks and Wikihack with DuckDB (50335312, ssp.sh) | Reproduces the link-counting core with `read_parquet('hf://datasets/open-index/hacker-news/...')`. |
| 11-04 | 2 / 3 | Awesome HN (50362372, techaddo.com) | Survey of the wave. It confirms the open-index stall and says the idea dates to 2011. It lists the inherited flaws: mention is not recommendation, popularity is not quality, HN taste, stale picks, dead sites, misfired matching. |
| 12-01 | 1 / 1 | MurphyLand (50718353) | Static reader on GitHub Pages: RSS/OPML and Bluesky follow lists with a client-side Model2Vec recommender. |
| 10-31 to 11-14 | 1 to 7 pts each | Smaller sites | HackerNewsTV daily YouTube playlist (50321248); HackerFriction (50376244); HackerHype directory (50339309); IMDb for YouTube (50396969); HackerEverything (50362748); HackerBlogs, 9,434 blogs (50334295); HackerProducts (50344705); HackerZon (50339588); HackerGames (50341635); HackerWords (50341053); HackerShow (50396822); Roku app (50415745); HackTok (50337921); clone hackertubes.com (50424544). |
| 11-06 / 11-09 | 30 / 4 · 21 / 1 | AI coding agent setups from 663 HN comments (50394444); Courses built from HN posts (50432606) | The same method applied to themes rather than links. |

- **On GitHub** (repository search): Android TV app `ephraimduncan/hackertube.tv` (87 stars), Chinese edition `FJWangYantao/hackertube-zh`, `vishalmysore/OpenTube` (a reproducible version with a knowledge graph), and `caikaidev/hackertube-cn` (the same idea over V2EX).
- **Prior art.**
  - 43672050 (Apr 2025, 12 points): an HN client that shows only YouTube links, built on Algolia.
  - 48490110 (Jun 2026, 3 points): orangecrumbs "Hacker Tube".

**Top thread: 50319510.** 2,895 points and 646 comments; 620 comments came back in the item tree. Karpathy wrote 23 comments. The main technical points and criticisms:

1. **Staleness.** A commenter wrote: "Everything is 6 months old or older". Dang suspected the dump. A recent Ousterhout recommendation was not picked up. Cause: the Parquet copy stalled, and the 3-month rule adds lag.
2. **Updating is unsolved.** Someone asked how to add only new items without downloading everything again. I found no answer from Karpathy.
3. **YouTube terms and copyright.** The DEF CON takedown story, policy links, and "probably in violation of some ToS".
4. **Hype and prior art.** The 2025 version got 12 points. Commenters called the site "a static scrape with a UI" and "curated and opinionated playlists".
5. **Moderation pressure.** Once HN mentions drive traffic, people will start gaming them. Dang noted that a Rickroll id was added to a software filter in 2023.
6. **Feature requests.** RSS (asked several times), a recency sort and YouTube playlists. Recency and playlists were partly shipped.
7. **Cost.** A commenter put Sonnet usage at "~$300". That figure is unverified; Karpathy's token counts are above.

## 4. What is directly useful for the AI canon atlas

- **A live, keyless HN source exists, and it keeps exact dates.**
  - The ClickHouse Playground table `hackernews_history` (`https://play.clickhouse.com/?user=play`) is current: max time 2026-12-02 06:55 UTC, with 20,328 items in the last day.
  - Do not build 2026 data on open-index: it stopped on 22 Aug.
  - Algolia comment search by video id also works. Searching `RjfbvDXpFls` (the AI Engineer talk "Building pi in a World of Slop") returns 3 comments from 3 people in 2026-05/07/08. `7xTGNNLPyMI` returns 34 comments from 32 people, up to Nov 2026.
  - Both sources give comment-level dates, so nothing has to be squashed into ranges.
- **HN comments can be a recommendation signal for talks and papers.**
  - For each atlas talk id and arXiv id, count distinct commenters and the months they commented in, and label stance (rec, reference, joke, critical) with this session's agents or Jev.
  - HackerPapers already does the arXiv half through Algolia alone.
  - Caution: HackerTube's score rewards distinct months and is deliberately anti-spike. For a map of what is moving, keep the raw dated mentions and do not adopt that score.
- **Switching to the YouTube Data API is technically easy.**
  - The atlas's 1,539 talks need about 31 `videos.list` requests, against 10,000 units per day.
  - The cost is rules, not money: it needs Peter's OK for a key (project rule), stored stats must be refreshed within 30 days, and the policy bans "derived data or metrics".
  - Keyless option: oEmbed (`youtube.com/oembed?url=...`, tested) returns title, channel and thumbnail with no key. Thumbnails (`i.ytimg.com/.../hq2.jpg`) and the nocookie embed also need no key.
  - Views, duration and date still need the API, or yt-dlp. The atlas's own `research/rights.md` says yt-dlp "sits outside these terms".
  - Unverified: whether oEmbed counts as "YouTube API Services" under the policies.
- **A publishing pattern to copy if Peter publishes.**
  - An ODC-By export with an agent-facing DATA.md.
  - Ship ids, titles and channels only; never redistribute YouTube statistics.
  - Use the mid-video frame instead of uploader thumbnails.
  - Label LLM output as such and publish an agreement figure. HackerBooks reported 85% Sonnet-vs-Opus agreement; a small human-labelled sample would be better.
- **The HackerTube archive itself adds little for 2025–26.** These are my counts from the zip:
  - Only 2 videos come from the AI Engineer channel.
  - 38 AI-related videos were first recommended in 2025 or later (regex over title, topic and tags), and none were first linked after May 2026.
  - It is still usable as a long-memory "HN canon" layer. Relevant categories: "GUI, HCI & interface history" 110, "UX & UI design" 75, "LLMs & generative AI" 108.

**Unverified or not opened:**
- Karpathy's X post. I did not open X; the blog post and HN thread are the primary sources here.
- Algolia's rate limit. Its API page renders with JavaScript and the text did not load.
- The DEF CON takedown and the ~$300 cost (claims made in HN comments).
- techaddo's claim that WikiHack uses ClickHouse.

**Files** (outside the project; no project files were edited):
- Data zip: /tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/scratchpad/ht/zip/hackertube-data.zip
- DATA.md: /tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/scratchpad/ht/dl/DATA.md
- Stats script: /tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/scratchpad/scripts/htstats.py

## Sources
- https://karpathy.bearblog.dev/hacker-tube/
- https://hackertube.org/ (the about and data views live in this page's JS), https://hackertube.org/about, https://hackertube.org/data
- https://hackertube.org/api/stats, https://hackertube.org/api/export, https://hackertube.org/api/config, https://hackertube.org/api/playlists, https://hackertube.org/api/browse
- https://hackertube.org/download/DATA.md, https://hackertube.org/download/hackertube-data.zip
- https://hn.algolia.com/api/v1/items/50319510 (comments 50319793, 50320084, 50320460, 50320784, 50320226, 50323536, 50323773, 50327091 and dang's 50327094 / 50327072, 50320569, 50333604, 50320885, 50335000)
- https://hn.algolia.com/api/v1/search?query=hackertube&tags=story and search_by_date queries (since 2026-10-25)
- https://hn.algolia.com/api/v1/items/{50326821, 50333339, 50346755, 50334102, 50336496, 50335312, 50414398, 50362372, 50442257, 50369277, 50396969, 50335401, 50337921, 50362748, 50321248, 50424544, 50718353, 50390066, 50432606, 50394444, 43672050, 48490110}
- https://hn.algolia.com/api/v1/search?query=RjfbvDXpFls&tags=comment, https://hn.algolia.com/api/v1/search?query=7xTGNNLPyMI&tags=comment
- https://huggingface.co/api/datasets/open-index/hacker-news, https://huggingface.co/datasets/open-index/hacker-news/raw/main/README.md, https://huggingface.co/datasets/open-index/hacker-news/raw/main/stats.csv
- https://play.clickhouse.com/?user=play (queries on `hackernews` and `hackernews_history`)
- https://developers.google.com/youtube/terms/developer-policies
- https://developers.google.com/youtube/v3/getting-started
- https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=RjfbvDXpFls&format=json
- https://api.github.com/repos/karpathy/hackertube (404), https://api.github.com/search/repositories?q=hackertube
- https://raw.githubusercontent.com/Jnaina/hackertube-tvos/main/README.md
- https://hackerpaper.kaipfister.de/, https://hackerpaper.kaipfister.de/about
- https://hackerbooks.org/about
- https://hackertv.org/
- https://techaddo.com/posts/awesome-hacker-news
- https://www.ssp.sh/brain/querying-hackernews-with-duckdb-directly/
- Local, read only: /home/pk/Development/ai-canon-atlas/research/rights.md, /home/pk/Development/ai-canon-atlas/scripts/corpus/fetch_spoken.py, /home/pk/Development/ai-canon-atlas/corpus/README.md