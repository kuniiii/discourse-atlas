"""What a paper's raw reference list holds that OpenAlex does not resolve: a sample of 200 venue papers from Crossref
(4 list calls of 50 DOIs, the polite route), compared with OpenAlex's count for the same papers. Looks for references
to things that are not papers: product pages, company blogs, repositories. Writes out/crossref_sample.json."""
import collections, json, random, re, statistics, urllib.parse
from common import *
import polite

V = [r for r in json.load(open(os.path.join(OUT, "oa-venue.json"))) if r["oa"]]
random.seed(20261203)
samp = random.sample(V, 200)
recs = {}
for i in range(0, 200, 50):
    ch = samp[i:i + 50]
    url = ("https://api.crossref.org/works?rows=50&select=DOI,references-count,reference&filter="
           + ",".join("doi:" + urllib.parse.quote(r["doi"], safe="/.") for r in ch))
    d = polite.get_json(url, agent=AGENT, cache=os.path.join(CACHE, "crossref"))
    for w in d["message"]["items"]:
        recs[w["DOI"].lower()] = w
its = {it["id"]: it for it in items()}
J = dict(asked=200, found=len(recs))
has = [r for r in samp if recs.get(r["doi"], {}).get("reference")]
J["with_open_reference_list"] = len(has)
tot = doi = urls = 0; dom = collections.Counter(); ratio = []; nond = []; papers_with = collections.Counter()
NAMED = {"openai.com": "OpenAI", "chatgpt.com": "OpenAI", "anthropic.com": "Anthropic", "claude.ai": "Anthropic", "github.com": "GitHub", "google.com": "Google",
         "microsoft.com": "Microsoft", "apple.com": "Apple", "meta.com": "Meta", "huggingface.co": "Hugging Face", "figma.com": "Figma", "cursor.com": "Cursor",
         "cursor.sh": "Cursor", "midjourney.com": "Midjourney", "notion.so": "Notion", "adobe.com": "Adobe", "unity.com": "Unity", "youtube.com": "YouTube",
         "arxiv.org": "arXiv", "reddit.com": "Reddit", "replika.com": "Replika", "character.ai": "Character.AI", "elevenlabs.io": "ElevenLabs", "langchain.com": "LangChain"}
ex = []
for r in has:
    refs = recs[r["doi"]]["reference"]
    tot += len(refs); ratio.append(len(r["refs"]) / len(refs))
    seen = set()
    for x in refs:
        if x.get("DOI"):
            doi += 1; continue
        t = x.get("unstructured") or " ".join(str(v) for v in x.values())
        m = re.search(r"https?://([^/\s]+)", t)
        if m:
            urls += 1
            h = re.sub(r"^(www|docs|blog|help|support|platform|developers?|chat|research|about|ai|labs|cloud|learn|news|store|play|apps)\.", "", m.group(1).lower().rstrip(".,)"))
            h2 = ".".join(h.split(".")[-2:]) if not h.endswith((".co.uk", ".ac.uk")) else h
            dom[h2] += 1; seen.add(h2)
            if h2 in NAMED and h2 not in ("arxiv.org",) and len(ex) < 400:
                ex.append((r["id"], its[r["id"]]["title"][:70], t[:160]))
        nond.append(t[:200])
    for h in seen:
        papers_with[h] += 1
J.update(reference_entries=tot, with_doi=doi, share_with_doi=round(doi / tot, 3), without_doi_with_url=urls, share_url=round(urls / tot, 3),
         without_doi_no_url=tot - doi - urls, median_refs_per_paper=statistics.median(len(recs[r["doi"]]["reference"]) for r in has),
         openalex_resolves_median_share=round(statistics.median(ratio), 3),
         top_url_domains=dom.most_common(40), papers_citing_domain={NAMED[h] + " (" + h + ")": c for h, c in papers_with.most_common() if h in NAMED},
         papers_with_a_named_company_url=None)
named_papers = set()
for r in has:
    for x in recs[r["doi"]]["reference"]:
        if not x.get("DOI"):
            t = x.get("unstructured") or ""
            m = re.search(r"https?://([^/\s]+)", t)
            if m and any(m.group(1).lower().endswith(k) for k in NAMED if k not in ("arxiv.org", "youtube.com", "reddit.com", "github.com")):
                named_papers.add(r["id"])
J["papers_with_a_named_company_url"] = len(named_papers)
J["share_papers_with_a_named_company_url"] = round(len(named_papers) / max(1, len(has)), 3)
random.seed(4)
J["examples"] = random.sample(ex, min(25, len(ex)))
J["no_doi_no_url_examples"] = random.sample([t for t in nond if "http" not in t], 12)
json.dump(J, open(os.path.join(OUT, "crossref_sample.json"), "w"), ensure_ascii=False, indent=1)
for k, v in J.items():
    if k not in ("examples", "no_doi_no_url_examples"):
        print(k, ":", v)
for e in J["examples"][:14]:
    print("   ", e)
print("no DOI, no URL:"); [print("   ", t[:150]) for t in J["no_doi_no_url_examples"][:8]]
