<!-- Research agent report, 2 Dec 2026 (canon-sources-research workflow). Links were opened by the agent in that run. Not legal advice. -->
# YouTube Data API v3: is it easy to switch to?

**Short answer.** The engineering switch is easy. It takes about half a day of code, uses about 1% of the free daily quota, and Peter needs about 15 minutes to make a key. No billing or audit is needed for the default quota. But the API's own terms are stricter than "no scraping" for this project. They limit storage to 30 days, bar new data derived from API data, and bar combining data across channel owners. The atlas is built on derived data: phrases, embeddings and clusters made from talk descriptions. So the switch fixes the automated-access problem but does not by itself make a public atlas that uses descriptions compliant. This is not legal advice.

## 1. What fetches from YouTube today (read from the project)

| Script | What it does | Fields |
|---|---|---|
| `/home/pk/Development/ai-canon-atlas/scripts/corpus/fetch_spoken.py` | `yt-dlp --flat-playlist -J` for lists; `yt-dlp -J --skip-download` per video, 1.5 s pause, cached in `corpus/raw/spoken/NAME/v/ID.json` | KEEP = id, title, upload_date, duration, view_count, like_count, comment_count, description, chapters, channel, channel_id, uploader, webpage_url, tags, categories, playlist_title |
| `/home/pk/Development/ai-canon-atlas/scripts/corpus/build_spoken.py` | Uses only **id, title, upload_date, duration, view_count, description, chapters**. Likes, comments, tags and categories are cached but unused. | |
| `/home/pk/Development/ai-canon-atlas/scripts/corpus/spoken_sources.json` | Config + Schema: 15 playlists. Hatch: 2 playlists. Dive Club and Latent Space channel `/videos` tabs. | |
| `~/Development/social-media-agent/scripts/canon.py` (read only) | Made the AI Engineer list behind `data/talks.jsonl` with `yt-dlp --flat-playlist` over 12 playlists. AI Engineer **views in items.jsonl come from there**: rounded, 1,007 of 1,339 are multiples of 100, and the 304 World's Fair 2025 talks have none. | |

Cached per-video files (counted): AI Engineer 1,339 (channel UCLKPca3kwwd-B59HNr-_lvA), Figma 178 of 205 listed, Hatch 23 of 25, Dive Club 133 of 287, Latent Space 263 of 330. That is **1,936 videos** and 2,186 list entries. In the corpus: 1,539 talks and 74 podcast episodes take their text from YouTube.

**Side finding: about 813 chapter lists are YouTube's automatic chapters, not the channels' own.** Of the 1,936 videos, 1,861 have yt-dlp chapters. In 813 of them the description has fewer than 3 timestamp lines: AI Engineer 563, Config 159, Hatch 15, Dive Club 18, Latent Space 58. YouTube's help page says creator chapters come from description timestamps ("at least three timestamps", first at 00:00). Creators can otherwise "rely on automatic video chapters", which are on by default. So these 813 are almost certainly automatic. I inferred this; the help page does not say how automatic chapters are made. Samples look generic ("Introduction to audio agents", "Evolution of audio models"). They feed `chapters` and `core_points`, which conflicts with the README's "the sources' own words".

## 2. Field mapping and quota

Official costs (quota page, updated 2026-11-12):
- channels.list = 1, playlistItems.list = 1, videos.list = 1, playlists.list = 1.
- search.list now has its own bucket of 100 calls a day at 1 unit each, so older "100 units per search" claims are out of date. We do not need search.
- "All API requests, including invalid requests, incur a quota cost of at least one point."
- The default quota is "10,000 units per day combined for all other endpoints". Daily quotas reset at midnight Pacific Time.

| Our field | API source |
|---|---|
| list of videos | `channels.list part=contentDetails` (uploads playlist), then `playlistItems.list maxResults=50` (accepts "0 to 50") for our 29 playlists |
| title, description, tags, channel | `videos.list part=snippet`: title, description (full), tags[], channelTitle, channelId |
| upload_date | `snippet.publishedAt`. This "might be different than the time that the video was uploaded" (for example, private first and made public later). Whether it differs from yt-dlp's date for our videos is not checked. |
| duration | `contentDetails.duration` (ISO 8601; needs parsing) |
| views, likes, comments | `statistics.viewCount`, `likeCount`, `commentCount` (exact, not rounded) |
| chapters | **None in the API.** The resource doc only says "You can create video chapters by including formatted timestamps ... in the description text". `spoken_text.clean()` already parses description timestamps when `chapters` is None. |

All parts go in one videos.list call at 1 unit. The 50-ids-per-call limit is widely cited, but the videos.list page I opened does not state it, so it is unverified.

**Units:**

| Job | Calls |
|---|---|
| AI Engineer: 12 playlists, about 1,359 videos | about 37 |
| Config: 15 playlists, 367 playlist entries | about 22 |
| Hatch: 2 playlists | 2 |
| Dive Club and Latent Space uploads back to Dec 2024 | about 13 |
| channels.list | 1 |
| videos.list for 1,936 to 2,186 ids at 50 per call | 39 to 44 |
| **Full backfill** | **about 115 to 120 units (1.2% of a day)** |
| Daily new-upload check (first page of 5 to 10 lists, plus new ids) | about 10 units |
| Full refresh of all stats and text | about 40 units (videos.list only) |

## 3. What Peter has to do for a key

1. Use his Google account to create one Cloud project. Policy III.D: "you must create exactly one (1) API Project for that API Client".
2. Enable YouTube Data API v3.
3. Go to Credentials, then Create credentials, then API key. Then "Restrict the key before using it in production by selecting Restrict key and applying application or API restrictions". Limit it to YouTube Data API v3, plus an IP restriction for the box.
4. Keep the key outside the project, like Jev's (`~/.config/...`).

Other points:
- **Billing:** no official page I opened mentions billing. A third-party guide (June 2026) says "no credit card required" and "Google does not offer a paid quota tier". Treat as likely but not officially confirmed.
- **Audit:** none for the default quota. An audit is needed only to go above it: "If you would like to request additional quota beyond the default allocation, you must first complete an audit".
- **Other conditions:** the console "might require you to provide ... identification or contact details". YouTube may cut access after "90 consecutive days" of inactivity. The key must not be shared or embedded "in open source projects".
- **Project rule:** this is a new key, so it needs Peter's explicit OK under CLAUDE.md.

## 4. What the API terms say (Developer Policies and API Services ToS, both updated 2026-11-06)

**Storage, III.E.4.d:** "API Clients may temporarily store limited amounts of Non-Authorized Data for as long as is necessary ... but not longer than 30 calendar days ... after 30 calendar days, the API Client must either delete or refresh the stored data." Data fetched with only a key is "Non-Authorized Data".

**Statistics, III.E.4.b note:** "an API Client must not store statistics retrieved as Non-Authorized Data for more than 30 days."

**Freshness, III.E.4.e and f:**
- "should reflect metadata changes and viewcount updates as quickly as possible."
- "must display the most updated API Data ... although API Clients may display historical API Data provided that it is presented accurately in context of time."

So views shown "frozen on a date" are allowed only within the 30-day storage limit, and a static site must be rebuilt at least monthly.

**Derived data, III.E.4.h:** "must not (i) replace API Data with similar, independently calculated data, or (ii) access or use API Data to create new or derived data or metrics." Phrases, embeddings, map positions and currents built from descriptions are derived data.
- The escape route is section L. Its "Additional policies on derived metrics" apply only to "audited developers with analytics use cases that have explicitly applied". One listed example is "Content Categorization and Tagging".
- Even then: "Other data (such as video titles, creator names, descriptions ...) must still follow the 30-day refresh and deletion policy". Stats and derived metrics may be kept "up to 36 calendar months".

**Aggregation, III.E.2.a:** "Do not aggregate API Data except that you may only aggregate API Data relating to YouTube channels that are under the same content owner ... Such aggregated API Data must only be viewable by that content owner." The atlas mixes AI Engineer, Figma, Hatch, Dive Club and Latent Space. It is unclear whether listing talks side by side counts as "aggregate"; a strict reading would forbid it.

**Scraping, III.E.6:** "must not ... scrape YouTube Applications ... or obtain scraped YouTube data or content." So the switch must be complete. The yt-dlp cache and the `data/talks.jsonl` views cannot feed an API-based build.

**Site duties, III.A:** the site must "display a link to YouTube's Terms of Service". Its terms must say users are bound by them. It needs a privacy policy that says it uses YouTube API Services and links the Google Privacy Policy.

**Attribution:**
- Policy III.F: pages that show YouTube content "must make clear to the viewer that YouTube is the source ... by displaying YouTube Brand Features".
- ToS 10.3: "All API Clients must provide proper attribution in accordance with the YouTube Branding Guidelines".
- Branding guidelines: a "YouTube Icon for content attribution in mixed-source environments", and any YouTube logo "must link back to YouTube content".

**No content rights:** ToS 16.2: "YouTube grants you no other rights or licenses". The descriptions still belong to the channels, so the short-quote plan in `research/rights.md` still holds.

**Quota:** ToS 15: you "will not attempt to, exceed or circumvent use or quota restrictions".

## 5. Keyless official routes

**Channel or playlist RSS** (`/feeds/videos.xml?channel_id=` or `?playlist_id=`):
- I opened 4 feeds: the AI Engineer channel, the Latent Space channel, the Config 2026 playlist and the World's Fair 2025 playlist.
- **At most 15 newest entries.** The 304-video World's Fair 2025 playlist returned 15. The AI Engineer feed covered only 24 Nov to 1 Dec 2026. So no backfill, and it can miss videos when a conference publishes more than 15 talks in one day.
- Fields: videoId, channelId, title, link, author, published, updated, thumbnail, **full description**, and `media:statistics views` (exact). It also has `starRating count`, probably likes (unverified).
- In 26 of 26 cached videos checked (up to 3,403 characters), the feed description matched the yt-dlp description exactly.
- It has no duration, chapters or tags.
- **Not under the API terms, and not cleaner than yt-dlp.** youtube.com/robots.txt has `User-agent: *` with `Disallow: /feeds/videos.xml`. YouTube's Terms bar "any automated means ... except (a) in the case of public search engines, in accordance with YouTube's robots.txt file; or (b) with YouTube's prior written permission".

**oEmbed** (`/oembed?url=...&format=json`, tested on one AI Engineer video):
- Returns title, author_name, author_url, type, width/height, version, provider_name/url, thumbnail_url/width/height, and an iframe `html` embed.
- **No date, description, views or duration.**
- `/oembed` is not in robots.txt's disallow list. I did not find or check any YouTube page with terms for oEmbed.
- Embedding the player is the use YouTube's Terms allow: "only as enabled by a feature of the Service (such as video playback or embeds)".

## 6. Verdict

**Effort:**
- About 3 to 4 hours: a new `fetch_spoken_api.py` that writes the same per-video JSON, so `build_spoken.py` stays unchanged. It also needs its own listing of the 12 AI Engineer playlists, because today's list comes from the social media agent.
- Plus 1 to 2 hours to rebuild and recheck the corpus, map and currents.
- Plus 2 to 3 hours for public duties: a monthly refresh timer, dropping deleted videos, a terms and privacy page, and YouTube attribution.
- About 1 day in all. Peter's part is about 15 minutes.

**Data change:**
- **Gain:** exact view counts for all 1,539 talks, including the 304 World's Fair 2025 talks that have none now.
- **Lose:** about 813 automatic chapter lists (42% of videos). Talks will get fewer phrases, and currents and the map will shift. This may be a gain for the "sources' own words" rule.
- Dates become `publishedAt` (possible small shifts, not checked).
- Fetching takes minutes instead of 1,936 page loads.

**Still risky after switching:**
- (a) Derived data (III.E.4.h) is the core of the atlas. It is allowed only after an audit with the analytics amendment, and even then descriptions follow the 30-day rule.
- (b) Combining channels (III.E.2.a) is ambiguous at best.
- (c) The 30-day limit rules out a frozen static snapshot.
- (d) The channels still own the descriptions.

**Options for Peter:**
1. Use the API only for what a public page shows (title, link, date, views with date, embed), refreshed monthly. Build the talks' text from another source: ask the organisers, or use abstracts on the events' own sites (not checked whether those exist).
2. File the audit with "Analytics & Reporting" as the use case and accept the amendment.
3. Keep the description-based map private.

**Unverified:** billing (official pages are silent), the 50-id limit, `publishedAt` against yt-dlp dates, what starRating means, and the YouTube Researcher Program (only seen in the docs navigation, not opened).

## Sources

- https://developers.google.com/youtube/v3/determine_quota_cost
- https://developers.google.com/youtube/v3/getting-started
- https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits
- https://developers.google.com/youtube/v3/docs/videos/list
- https://developers.google.com/youtube/v3/docs/videos
- https://developers.google.com/youtube/v3/docs/playlistItems/list
- https://developers.google.com/youtube/v3/docs/channels/list
- https://developers.google.com/youtube/registering_an_application
- https://developers.google.com/youtube/terms/developer-policies
- https://developers.google.com/youtube/terms/api-services-terms-of-service
- https://developers.google.com/youtube/terms/derived-metrics-policy
- https://developers.google.com/youtube/terms/branding-guidelines
- https://support.google.com/youtube/answer/9884579
- https://www.youtube.com/t/terms
- https://www.youtube.com/robots.txt
- https://www.youtube.com/feeds/videos.xml?channel_id=UCLKPca3kwwd-B59HNr-_lvA
- https://www.youtube.com/feeds/videos.xml?channel_id=UCxBcwypKK-W3GHd_RZ9FZrQ
- https://www.youtube.com/feeds/videos.xml?playlist_id=PLXDU_eVOJTx65_s_f3kbLB12X_LB_Qtp1
- https://www.youtube.com/feeds/videos.xml?playlist_id=PLcfpQ4tk2k0W3ORTR-Cr4Ppw6UrN8kfMh
- https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=6zJIyE-Wy_8&format=json
- https://www.getphyllo.com/post/is-the-youtube-api-free-in-2026-quota-limits-costs-when-to-pay (third-party, billing claim only)
- Project files: `/home/pk/Development/ai-canon-atlas/scripts/corpus/fetch_spoken.py`, `build_spoken.py`, `spoken_sources.json`, `spoken_text.py`, `/home/pk/Development/ai-canon-atlas/research/rights.md`, `research/spoken.md`, `corpus/README.md`, `data/README.md`

Downloaded pages are kept in `/tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/scratchpad/yt/`.