# Jev compass

Built 4 Dec 2026 (agent C of the atlas-v3 run). Demo on the shelf: "Jev compass",
https://private-shelf.invalid/pages/canon-jev-compass/demo.html

## What was built

- **Precompute** (`precompute.py`, `work/`). For each of the 3,475 phrases of the phrase map as the query: the
  nearest 250 phrases by meaning (cosine between phrase vectors, each the mean of its works' rows in
  space-gemma-rich-full-coral0.3; the recipe of research/jev-query/notes.md), and one Jev call that scores each of
  the 250 with the trial's 3-level question (unrelated / neighbouring / same topic). Plus each phrase's 12 nearest
  works and each work's 3 nearest phrases. Every answer is appended to `work/jev-raw.jsonl` as it arrives;
  `run` skips done phrases and stops before any call that would pass the cap.
- **compass.json** (4,707,030 bytes; 2.5 MB gzipped). Per phrase: the pool (250 phrase ids, two characters each,
  nearest first) and one level character per pool entry (0-9 hidden, A-J middle, a-j inner; the place in the run
  is the weight decile). Inner ring = Jev says same topic at p >= 0.5; hidden = unrelated at p >= 0.5; middle = the
  rest. All 16,057 works with title, source, month, region, cluster and nearest phrases, for matching titles and
  listing works. Over all phrases: 66,995 inner, 558,211 middle, 243,544 hidden (of 868,750).
- **Worker `canon-jev`** (`worker/`), https://canon-jev.example.workers.dev (workers.dev only, no domain, no DNS).
  `POST /read {q}` asks the trial's fixed read questions (intent, time, region of 14, broad, one yes/no per source);
  `POST /rank {q, candidates[]}` scores up to 250 candidates, and every candidate must be a phrase of the atlas's
  vocabulary (so the key cannot be used for anything else); `GET /status` gives today's spend. Origin check and CORS
  for https://private-shelf.invalid and http://127.0.0.1:*; q at most 200 characters. One SQLite
  Durable Object (`Ledger`) holds the daily spend (booked before the call from an estimate, settled from Jev's own
  usage numbers), the per-visitor limits (20 live calls a minute, 300 a day, by a daily salted hash of the address,
  never the address), and the answer cache (by normalised query, 30 days). Over the cap: 429 with
  `{"error":"daily_cap","reason":...,"retry_after_s":...}`. wrangler 4.171.0 pinned in `worker/package.json`.
- **compass.js** (ES module, no build) and **demo.html** (the atlas look: ground #E6E1D2, ink #1E1E2E, Schibsted
  Grotesk, Spline Sans Mono for numbers).

## compass.js API

```js
import compass from "./compass.js";
await compass.load(url, { worker })   // -> { phrases, works, model, cost }; worker defaults to the canon-jev URL, null = offline
compass.resolve(text)                 // -> { text, rest, chips, words, matches, best, confident }
compass.rings(phraseId, { chips })    // -> { phrase, inner, middle, hidden, works, filteredBy, from: "precompute" }
await compass.ask(text)               // -> { from: "precompute" | "live" | "precompute-fallback" | "none", query, chips, resolved,
                                      //      phrase, inner, middle, hidden, works, reading?, usage?, candidates?, seeds?, cached?, note? }
compass.hop(phraseId, { chips })      // -> rings, and a crumb on compass.trail
compass.back(n)                       // -> the result kept at crumb n; the trail is cut after it
compass.trail                         // [{ label, phraseId, query, result }]
compass.find(label)                   // phrase id by key or display, or null
compass.phraseLabel(id); compass.data // helpers
```

Ring entries are `{ id, label, w, rank }`, strongest first (w = p same for inner, p not unrelated for middle,
p unrelated for hidden; rank = place in the pool by meaning). Works are `{ id, title, lens, source, month, region,
cluster, regionName, clusterName }`.

- **resolve**: typo tolerant word match (exact, prefix of 3+ letters, one edit at 5+ letters, two at 8+, a swap of
  two letters counts once) over phrases, region and cluster names and work titles. Confident when every query word
  matched and the best match is a phrase, region or cluster whose own words are all covered (a title needs 80%).
- **Sources named in words win**: shows (Lenny's Podcast, Latent Space, How I AI, Dive Club, The Pragmatic Engineer,
  World's Fair, Config, Hatch, Schema), venues (CHI, UIST, CSCW, IUI, DIS, C&C, arXiv), years (2025, 2026) and
  sources (Hacker News, YC, podcasts, talks, research) become fixed chips, are taken out of the text before matching
  and before any Jev call, and filter the works. Jev's own source answers are marked overridden.
- **ask**: answers from the precompute when resolve is confident. Otherwise (a free sentence) it calls the worker:
  /read and /rank in parallel. The browser has no embedding of a sentence, so the 250 candidates come from a vote:
  seeds are the phrases the words match and the nearest phrases of the works whose titles match; every phrase in a
  seed's pool gets the seed's weight x (1 - rank / 250). If the worker fails or is over its cap, it falls back to the
  nearest resolved phrase from the precompute and says so in `note`.

## The seed: "interfaces for agentic development environments"

Checked at 1280 in agent-browser (session v3-compass); screenshot `demo-seed.png` (from the Mac browser; the box's
screenshot budget was spent). The seed does not resolve with confidence (best phrase matches cover 2 of 4 words), so
it goes live. Region read as "Agent products, browsers and sandboxes" (0.62). Inner ring 24 phrases (development
environment, agentic development, IDE, replit, agent environments, warp, MCP, coding agents...).

**"multiplayer agents" is in the middle ring, but not where anyone would see it.** It is candidate 240 of 250, and Jev
scores it neighbouring 0.71 (unrelated 0.26, same 0.03), so it lands in the middle ring, at place 172 of 207 by
weight. The page shows the strongest 36; "Show all 207" reveals it. "multiplayer" (the bare word) is hidden as
unrelated (0.52). Through the precompute it is worse: for the phrase "development environment" Jev hides
"multiplayer agents" as unrelated, along with codex, zed and parallel agents. So the compass finds it only on the
live path, and only deep in a large middle ring. Clicking it then hops to a good place (inner: multiplayer, agent
teams, multi-agent systems; works: qm multiplayer agent harness, The Spatial Harness, Collaborative AI Engineering).

## Costs (computed from Jev's usage numbers, $0.042 per million input tokens, the project's price)

| What | Calls | Input tokens | Cost |
|---|---|---|---|
| Pilot (20 phrases, 250 each) | 20 | 453,864 | $0.0191 |
| Full run (the other 3,455) | 3,455 | 78,391,100 | $3.2924 |
| Precompute total | 3,475 | 78,844,964 | $3.3115 |
| Worker tests (one read, one rank; repeats were cached) | 2 | | $0.0010 |
| **Total** | 3,477 | | **$3.3125** |

The pilot measured $0.00095 a call (22,693 tokens) and extrapolated $3.31 for pool 250, under the $4.90 share of the
$5.00 cap, so the pool stayed at 250. Output tokens are logged too (13,531,650 in the precompute) but not priced, as
in every Jev script here; if TypeSafe bills output tokens, the real cost is higher.

A live ask costs about $0.0010: /read about $0.00007, /rank with 250 candidates $0.00095 (the trial's $0.0006 was
with 60 candidates). Cached answers cost nothing.

## Will it stay free? (Cloudflare's docs, read 4 Dec 2026: workers/platform/limits, workers/platform/pricing, durable-objects/platform/pricing and limits)

- Hosting is free on Workers Free within its daily limits: 100,000 Worker requests a day, 10 ms CPU per request,
  50 subrequests per request (this Worker makes 1, to Jev), and for Durable Objects 100,000 requests a day, 13,000
  GB-s a day, 5 million SQLite rows read and 100,000 rows written a day, 5 GB stored. A live call writes about 4 rows.
- Precomputed answers cost nothing per visit: compass.json is a static file on the shelf and never touches the Worker.
- Live calls cost about $0.001 each on Peter's Jev key, and the Worker stops them at $0.50 a day (about 490 uncached
  asks), so at most about $15 a month if someone hammers it.
- On Workers Free a limit gives errors, not bills: over 100,000 requests Cloudflare returns Error 1027, over CPU
  Error 1102, and Durable Object or KV operations past the free amounts fail with an error; all reset at 00:00 UTC.
  The API token cannot read the account's plan (403 on subscriptions), so this assumes Workers Free; on Workers Paid
  ($5 a month) the same usage stays inside the included amounts.

## The key

Never in a file here. It was piped from ~/.config/jev/env into `wrangler secret put` without being printed.
- **Rotate**: make a new key in TypeSafe's console, put it in ~/.config/jev/env, then from `jev-compass/worker`:
  `python3 -I -c "import re,os,sys; s=open(os.path.expanduser('~/.config/jev/env')).read(); sys.stdout.write(re.search(r'^\s*(?:export\s+)?(?:JEV|TYPESAFE)_API_KEY\s*=\s*[\"\']?([^\"\'\s]+)', s, re.M).group(1))" | npx wrangler secret put JEV_API_KEY`,
  then revoke the old key in the console.
- **Pause live calls**: `npx wrangler deploy --var DAILY_CAP_USD:0` (every live call gets the cap 429; the page falls
  back to the precompute). Redeploy plainly to restore $0.50.
- **Remove the key**: `npx wrangler secret delete JEV_API_KEY` (live calls then fail with 502 and the page falls back).
  Removing the whole Worker (`npx wrangler delete`) is Peter's call.

## Checks

- Local (`wrangler dev`, cap 0, no Jev call): bad origin 403, no origin 403, preflight 204 with CORS, over cap 429
  with the JSON reason and Retry-After, a candidate outside the vocabulary 400, 251 candidates 400.
- Deployed (`worker/checks/live_test.py`, through polite): status, a real read and rank of the seed, a normalised
  repeat served from the cache; then with a temporary cap of $0.001: bad origin 403, no origin 403, bad candidate
  400, over cap 429 with no Jev call made (status still 2 calls); cap restored to $0.50. polite was told, for that run
  only, not to mark our own Worker's 403 as a block and not to wait out its 429. Results: `worker/checks/live-*.json`.
- Browser (1280, agent-browser session v3-compass): the seed goes live and matches the box test byte for byte (the
  browser's request hit the same cache entry), "Show all", hop to "multiplayer agents", back through the trail,
  "agent memroy" resolves to agent memory, "CHI 2026 trust in AI" gives chips CHI and 2026 and only CHI 2026 works,
  "what hacker news thinks of vibe coding" gives the Hacker News chip and HN works. No console errors, no
  "undefined", "NaN" or "null" in the text, no horizontal scroll.

## Known limits

- The middle ring is large (207 of 250 for the seed; 160 on average) and its weight saturates (most are 0.98 to 1.00),
  so its order says little. Ordering it by "neighbouring" alone, or by neighbouring minus same, moves "multiplayer
  agents" from place 172 to 120 or 84; neither brings it into a first screen. A design choice for the page: show the
  middle ring in groups, or by region, rather than as one ranked list.
- Jev knows words, not this year's products: it hides codex, zed, parallel agents for "development environment".
- Free sentences use a vote over pools instead of the trial's embedding of the sentence, so candidates differ.
- The Origin check only guards browsers; a script can fake an Origin. The real guards are the fixed questions,
  vocabulary-only candidates, the per-visitor limit and the daily cap.
- The Cache API is not used (the docs promise it only on custom domains); the cache lives in the Durable Object.
- compass.json is 4.7 MB; a page should load it when the compass opens, not with the map.
- Not wired into atlas-v2 or a v3 page; the demo is standalone.
- Model labels: rings, regions and cluster names are a model's reading.
