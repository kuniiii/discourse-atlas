# Terms of the sites the abstracts came from (3 Dec 2026)

Each site's robots.txt and terms page were fetched in this run; the copies are in `raw/terms/`. Quotes are exact.
Short version: AI Engineer says outright that its data is public and can be republished, and its robots file allows
AI input and training. Figma and Hatch say nothing about reusing the text on their sites; their terms cover the
event and Figma's product. Nothing here grants a licence to the abstracts themselves: the speakers and organisers
still own them. Quoting them in a private research corpus is a far smaller step than publishing them in a download.

## AI Engineer (ai.engineer)

- robots.txt ([link](https://ai.engineer/robots.txt)): `User-agent: * Allow: / Disallow: /speakers/search` and
  `Content-Signal: search=yes, ai-input=yes, ai-train=yes, use=full`.
- Data guide ([ai.engineer/data.md](https://ai.engineer/data.md)): "Data can be republished: retrieve fresh records
  rather than hardcoding dates." "GET /data.md always returns this Markdown guide ... Both representations are
  public." The data page says "6 public collections ... No sign-in required". On agents: "Fetch only what is
  needed, respect rate limits, and never access restricted data." On the separate Hugging Face set: "The Hugging
  Face research repository is separate and restricted ... Do not attempt to bypass access controls." (Not touched.)
- A caution in the same guide: "Published recordings are separate talk records; do not infer session-to-recording
  matches." This run does infer them; every row in `abstracts.jsonl` says how (method, score, confidence).
- Terms of service ([ai.engineer/tos](https://ai.engineer/tos)) cover "AI Engineer’s events, websites, and digital
  services ... (collectively, the “Services”)". The reuse clause is written for event content and participants:
  "All content made available during the Event—including but not limited to presentations, panel discussions,
  keynote addresses, workshops, performances, slide decks, audio, video, and digital assets (collectively, “Event
  Content”)—is the intellectual property of the Organizer, its affiliates, licensors, or content providers"; and
  "Participants may not, without the Organizer’s prior express written consent: Distribute, license, sublicense,
  sell, or exploit Event Content for commercial or non-commercial purposes; Create derivative works from, adapt,
  modify, or otherwise transform Event Content for commercial purposes". Nothing on scraping or automated access.
- World's Fair 2025 schedule page offers the JSON itself: "For hackers: Get all sessions in JSON (or raw JSON or
  speakers JSON) for your own vibecoded view!" (`raw/aie/schedule_worldsfair_2025.html`).

**Verdict:** the best-placed source. Schedules and the talk library are published as data for reuse. The event
terms bar participants from distributing "Event Content" (talks, slides, video); session abstracts on the public
schedule are the organiser's own published description, which the data guide says can be republished. Credit AI
Engineer and link the schedule.

## Sessionize (sessionize.com, World's Fair 2025 raw JSON linked from ai.engineer)

- robots.txt ([link](https://sessionize.com/robots.txt)): `user-agent: * disallow: /app/ disallow: /submission/helper/`
  (the public API path is allowed).
- Terms ([sessionize.com/terms-of-service](https://sessionize.com/terms-of-service)) are about content users put
  there: "By making Content available, you represent and warrant that: the downloading, copying and use of the
  Content will not infringe the proprietary rights ... of any third party"; and "Our Services may also contain
  material that ... infringes the intellectual property and other proprietary rights, of third parties, or the
  downloading, copying or use of which is subject to additional terms and conditions, stated or unstated."
  Nothing on automated access to the public API.

**Verdict:** one request to an endpoint the organiser linked. The text is the same speakers' abstracts as
ai.engineer's own file (the matcher keeps the longer copy of each session).

## Figma Config and Schema (config.figma.com, schema.figma.com, via the Wayback Machine)

- config.figma.com robots.txt ([link](https://config.figma.com/robots.txt)): `User-Agent: * Disallow: /register/*
  Disallow: /san-francisco/register/*`. schema.figma.com robots.txt: `User-agent: *` with nothing disallowed.
- Event terms ([figma.com/legal/events-tos](https://www.figma.com/legal/events-tos/), linked from the Config site):
  "All materials and services provided as part of the Event are provided “as is” without warranty of any kind. The
  Event may include advice, opinions, and statements of various speakers, presenters, information providers,
  instructors, or content providers." The rest is about attending, filming and likeness. Nothing on the website's
  text or on automated access.
- Figma's product terms ([figma.com/legal/tos](https://www.figma.com/legal/tos/)) are for the Figma product
  ("Services"): users may not "copy, modify, create derivative works of, or remove proprietary notices from the
  Services". They do not speak to the conference site.
- The pages for Config 2025, London 2025, Config 2026 and India 2026 are gone from the live site (it shows Config
  2027 only), so they came from the Internet Archive's Wayback Machine (`web.archive.org/web/<time>id_/<url>`).
  The Internet Archive's terms page (archive.org/about/terms.php) only serves a JavaScript shell to a script and
  could not be read in this run; its CDX API and snapshots answered normally (some 503/504 under load, waited out).

**Verdict:** no stated permission and no stated bar on the text. Figma's YouTube descriptions are the same
abstracts word for word in 94% of matched talks (`compare.json`), so moving from YouTube to Figma's own pages
changes where the text was fetched, not whose text it is. Credit Figma and link the session page.

## Hatch (vault.hatchconference.com)

- robots.txt ([link](https://vault.hatchconference.com/robots.txt)): `User-agent: * Allow: /` and named `Allow: /`
  for GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-SearchBot, PerplexityBot, Google-Extended. Main site
  ([link](https://www.hatchconference.com/robots.txt)): `Allow: / Disallow: /cms Disallow: /api/`.
- The Vault describes itself in its page data as "The archive of every main stage talk from Hatch Conference". Its
  terms page ([hatchconference.com/terms](https://www.hatchconference.com/terms)) is the ticket terms; the only
  content line is "The Organizer assumes no responsibility or liability for content provided or presented by third
  parties (e.g., speakers) during the event." Imprint: Hatch Community Events UG.

**Verdict:** open to crawlers by name, AI crawlers included; nothing on reuse. Credit Hatch and link the Vault page.

## What this does not settle

- None of these sites grants a licence to the abstract text. For a public download, the safe forms are a link
  per talk to its official page plus short quotes, or asking AI Engineer, Figma and Hatch (risk 1, option b in
  `research/release-plan.md`). AI Engineer's "Data can be republished" is the closest thing to a grant.
- The Wayback Machine route for Figma is a copy of Figma's pages; the rights stay Figma's.
