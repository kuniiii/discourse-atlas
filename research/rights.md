# Rights: what a public atlas may show (1 Dec 2026)

**This is not legal advice.** It reads each source's own terms before anything goes public; have a lawyer check it
before launch. Every link below was opened in this run. acm.org refused automated fetches (HTTP 403), so the ACM part
rests on ACM SIG and conference pages, Crossref and the license field in our Semantic Scholar data.

## In short

- **Free to show in full:** titles, links, counts, dates, our phrases, maps and model labels; arXiv abstracts (CC0);
  ACM abstracts under a Creative Commons license (1,677 of 1,912 venue papers).
- **Short quotes only:** talk descriptions, podcast notes and YC descriptions. They belong to the channels, shows and
  companies, and each platform's terms bar copying.
- **The public table drops CSV export of full text**, and every page gets a credits line.

## Source by source

**arXiv cs.HC (6,359 preprints).** "You are free to use descriptive metadata about arXiv e-prints" under CC0, and
descriptive metadata covers the title and summary, that is the abstract ([API terms](https://info.arxiv.org/help/api/tou.html)).
"A Creative Commons CC0 1.0 Universal Public Domain Dedication will apply to all metadata"
([licenses](https://info.arxiv.org/help/license/index.html)). Allows: full title and abstract. Credit is not legally
needed, but arXiv asks for "Thank you to arXiv for use of its open access interoperability"
([API](https://info.arxiv.org/help/api/index.html)). No implied endorsement, no hosted PDFs; link to the abstract page.

**ACM venue papers (1,912).** "Starting January 1, 2026, ACM will fully transition to Open Access"
([DIS 2026](https://dis.acm.org/2026/?p=128)); "All authors will retain copyright through applicable Creative Commons
licensing for all papers" ([SIGDOC](https://sigdoc.acm.org/blog/2025/10/31/acm-transition-to-open-access/)).
Abstracts are "subject to publisher or author copyright", while bibliographic metadata is "facts which are not
copyrightable" ([Crossref](https://www.crossref.org/documentation/retrieve-metadata/)). Our Semantic Scholar records
carry each paper's open-access license (`corpus/raw/*-s2.json` joined to `items.jsonl` by DOI):

| License | Papers | 2025 | 2026 |
| --- | ---: | ---: | ---: |
| CC BY | 1,303 | 391 | 912 |
| CC BY-NC-ND | 245 | 22 | 223 |
| CC BY-NC-SA, BY-NC, BY-SA, BY-ND | 129 | 126 | 3 |
| Public domain | 2 | 2 | 0 |
| "other-oa" | 12 | 10 | 2 |
| None recorded | 217 | 209 | 8 |
| DOI not matched | 4 | 2 | 2 |

Every CC 4.0 license lets you "reproduce and Share the Licensed Material, in whole or in part, for NonCommercial
purposes" with the creators, a license notice and a link ([CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/legalcode.en)).
So full abstracts are fine for the 1,677 CC papers, credited, and for the 2 in the public domain. A spot check agrees: Crossref lists CC BY-NC-ND 4.0 for
CHI paper 10.1145/3706598.3713265 ([record](https://api.crossref.org/works/10.1145/3706598.3713265)). Uncertain: the
values come from Semantic Scholar, not ACM, and "free to read" is not a license, so the other 233 (mostly 2025) get
title and link until checked. "NonCommercial" means "not primarily intended for or directed towards commercial
advantage or monetary compensation": a free, ad-free site fits.

**Semantic Scholar API.** It grants no rights in abstracts: "any underlying Third Party Content may be subject to
separate license terms by the respective third party owner" (section 2). It requires "an attribution to 'Semantic
Scholar' on its website" (section 4). Its own data is under CC BY-NC or ODC-BY, without saying which applies where
([API license](https://www.semanticscholar.org/product/api/license)). Allows: citation counts and ids, credited. Four
records came back with the abstract "elided by the publisher"; those stay out.

**OpenAlex.** "OpenAlex's own data is released under CC0" ([licenses](https://help.openalex.org/data/licenses/)). But
"OpenAlex does not ship plaintext abstracts for legal reasons" ([work object](https://help.openalex.org/api-entities/works/work-object)):
an abstract rebuilt from its index keeps the paper's own rights.

**YouTube talks (AI Engineer 1,339, Figma Config 177, Hatch 23).** "You retain ownership rights in your Content":
descriptions and chapters belong to the channel. Others may use it "only as enabled by a feature of the Service (such
as video playback or embeds)", and may not "access, reproduce, download, distribute" it without permission, nor use
"automated means (such as robots, botnets or scrapers)" ([YouTube terms](https://www.youtube.com/t/terms)). Allows:
title, link, embedded player, a short quote. In the US, "Words and short phrases, such as names, titles, and slogans,
are uncopyrightable" ([Circular 33](https://www.copyright.gov/circs/circ33.pdf)). Uncertain: our yt-dlp fetch sits
outside these terms. A public build should refresh titles and views through the official YouTube Data API (a free
key, which needs Peter's OK under the no-keys rule) or show views frozen on a date.

**Podcasts (184 episodes).** Notes, key points and chapters belong to each show. Substack (Lenny's, The Pragmatic
Engineer): "you own what you create"; readers may not "Copy or store any significant portion of the content on
Substack" ([Substack terms](https://substack.com/tos)). Latent Space's feed says "© 2026 Latent.Space"; How I AI and
Dive Club state no license. A public feed lets podcast apps show notes; it is not a license to republish. Allows:
title, show, date, link, one or two quoted points, credited. In the EU even 11 words can be protected "if the words
reproduced are the expression of the intellectual creation of the author"
([Infopaq, a Danish case](https://en.wikipedia.org/wiki/Infopaq_International_A/S_v_Danske_Dagblades_Forening), a
summary; the official text did not load): keep
quotes short and in service of the map.

**Hacker News (4,696 stories).** Titles are submitted by users, mostly the article's headline. YC's terms take a
license to user content and bar "data mining, robots, scraping" and copying Site Content
([YC legal](https://www.ycombinator.com/legal/)). Yet YC offers the data: "we're making the public Hacker News data
available in near real time" ([HN API](https://github.com/HackerNews/API)); the Algolia API page shows no terms
([Algolia](https://hn.algolia.com/api)). Allows: title, points with a date, links to story and thread. No comments.

**YC companies (1,322).** Descriptions are the companies' marketing copy, hosted by YC. The mirror is "an unofficial
API", "fetched from the Y Combinator website's Algolia search index", with no license shown
([yc-oss](https://github.com/yc-oss/api)). YC's terms bar reproducing Site Content. Allows: name, batch, tags,
status, YC link, the one-liner as a credited quote. Uncertain: a bulk copy of a directory may meet the EU database
right (not checked here).

**Jev labels.** "TypeSafe hereby assigns to Customer all of its right, title, and interest, if any, in the Output"
(4.2), but Output may not be used "to perform model distillation" (2.3(b)) ([MCA](https://typesafe.ai/legal/mca)).
Show labels and probabilities; offer no bulk label file.

**Claude's group names.** Anthropic "assign[s] to you all our right, title, and interest (if any) in Outputs" (4);
the consumer terms also rule out "commercial or business purposes" (11)
([consumer terms](https://www.anthropic.com/legal/consumer-terms)). Fine for a free site; keep "named by a model".

## Proposal for the public version

| Source | Show | Leave out | Credit | Ask first |
| --- | --- | --- | --- | --- |
| arXiv | Title, authors, date, full abstract, link to abs page | PDFs | "Thank you to arXiv for use of its open access interoperability." | No |
| ACM, CC license (1,677) | Title, authors, full abstract, license badge, DOI link | | Authors, license name and link, DOI | No; keep the site free and ad-free for NC papers |
| ACM, no CC or public-domain mark (233) | Title, authors, venue, DOI link | Abstract | DOI | Check each DOI page; ask ACM only if these abstracts matter |
| Semantic Scholar | Citation counts with fetch date | Elided abstracts | "Data: Semantic Scholar" | No |
| OpenAlex | Venue metadata | Rebuilt abstracts without a license | "OpenAlex" (asked, not required) | No |
| Talks (YouTube) | Title, event, date, link or embed, views with date, one quoted line | Full descriptions, full chapter lists | Channel name and link | AI Engineer, Figma, Hatch for full descriptions; Peter for a Data API key |
| Podcasts | Title, show, date, link, up to two quoted points or chapters | Full notes and point lists | Show name and link | Each show, for longer notes |
| Hacker News | Title, points with date, story and thread links | Comments | "via Hacker News" | No |
| YC | Name, batch, tags, status, one-liner as quote, YC link | Full description | "YC company directory" | YC, for full descriptions |
| Jev labels | Labels, probabilities | Bulk label download | "sorted by a model (Jev 1.14.0)" | No |
| Claude names | Group and current names | | "named by a model (Claude)" | No |
| Our own work | Phrases, maps, currents, counts | | Method note | No |

At launch: CSV export carries ids, titles, links and counts, never full text; one credits page lists every source;
the reading panel quotes rather than reprints; every license is checked again.

## Full texts (10 Dec 2026)

What was said in a talk, a whole post, a paper. **None of it is shown, shipped or committed**: it stays in `runs/` on the
machine that fetched it. It does two things there: it helps to place the work, and the MCP, which runs on the same
machine for its own user, may quote a sentence or two (260 characters at most) with a link to where they stand.
`docs/TEXT.md` has the counts. Each site's robots.txt and terms were opened on 10 Dec 2026, before any fetch.

| Source | What the owner says | So |
| --- | --- | --- |
| AI Engineer talks | [data.md](https://ai.engineer/data.md): "Append `.md` to a published talk's URL path to read the write-up, slides, and full timestamped transcript when available." [robots.txt](https://ai.engineer/robots.txt): `Allow: /`, `Content-Signal: search=yes, ai-input=yes, ai-train=yes, use=full` | Fetched, a page a talk |
| Latent Space | The show's public feed names a transcript file for each episode (`podcast:transcript`, for podcast apps), on rss.beehiiv.com, whose [robots.txt](https://rss.beehiiv.com/robots.txt) closes only polls | Fetched, the files the feed names |
| Syntax | [Terms](https://syntax.fm/pages/terms-of-service): "you may: (a) crawl and index the publicly available pages of Syntax, including episode pages and transcripts, in order to provide search results or answers that cite Syntax; and (b) quote short excerpts ... provided that each excerpt credits "Syntax" and links to the episode" | Fetched; every quote carries the show and the link |
| Lenny's Podcast, The Pragmatic Engineer | Their feeds name transcript files on Substack, whose [terms](https://substack.com/tos) bar anyone who "'Crawls,' 'scrapes,' or 'spiders' any page, data, or portion of Substack" or "Copies or stores any significant portion of the content on Substack" | **Not fetched** from Substack. Lenny's own [public starter pack](https://github.com/LennysNewsletter/lennys-newsletterpodcastdata) has 50 transcripts "for personal, non-commercial work", the raw files not to be passed on: 21 of them are episodes on the map, and those are used |
| Figma Config, Hatch | Only on YouTube, whose [terms](https://www.youtube.com/t/terms) bar automated access and whose API gives no captions of other people's videos | **Not fetched** |
| Dive Club, The a16z Show, No Priors, Design Better | Their feeds name no transcript | Nothing to fetch |
| Posts (tools for thought) | Public feeds and the posts' own pages, each only where its site's robots.txt lets any robot read it; nothing on substack.com | 344 pages fetched where the feed holds a line or two |
| Pages that Hacker News stories link to | Fetched on 3 Dec 2026 by the same rule (`scripts/corpus/fetch_hn_text.py`) | Read again, nothing new fetched but 21 stories' pages |
| arXiv papers | [Bulk data](https://info.arxiv.org/help/bulk_data.html): the full text is offered through the public Kaggle / Google Cloud copy; "If you build indexes or tools based on the full-text, you must link back to arXiv for downloads" | Fetched from that copy, not from arxiv.org; every quote carries the paper's arXiv link |
| ACM papers | acm.org refused automated fetches when the rights were first read (above) | **Not fetched**; placed by title and abstract |
