"""Fetch the new public sources for the atlas corpus into corpus/raw/. Free, keyless endpoints only.

  python3 -I scripts/corpus/fetch.py uist       all UIST 2025 and 2026 papers (Semantic Scholar bulk search)
  python3 -I scripts/corpus/fetch.py abstracts  full abstracts for the venue papers in data/ (Semantic Scholar batch by DOI)
  python3 -I scripts/corpus/fetch.py arxiv      full abstracts for the arXiv cs.HC papers in data/ (arXiv API)
  python3 -I scripts/corpus/fetch.py yc         Y Combinator companies (yc-oss public mirror of the YC directory)
Every request goes through polite (scripts/net/polite.py): it keeps each host's gap, retries 429/503 and stops for good on 403.
"""
import json, os, re, sys, urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "corpus", "raw")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
AGENT = "canon-atlas/0.4 (fetch)"
S2 = "https://api.semanticscholar.org/graph/v1"


def get(url, data=None):
    """polite waits its host's gap, retries 429/503 and 5xx, and stops for good on 403 (polite.Blocked)."""
    return polite.get(url, agent=AGENT, data=json.dumps(data).encode() if data else None,
                      headers={"Content-Type": "application/json"} if data else None, timeout=60)


def save(name, obj):
    with open(os.path.join(RAW, name), "w") as f:
        json.dump(obj, f, ensure_ascii=False)
    print(f"  wrote corpus/raw/{name}", flush=True)


def research_items():
    return [json.loads(l) for l in open(os.path.join(ROOT, "data", "research.jsonl"))]


def uist():
    fields = "title,abstract,externalIds,publicationDate,year,citationCount,url,venue,publicationVenue,publicationTypes,authors"
    out = []
    for year in (2025, 2026):
        token = None
        while True:
            q = {"query": "*", "venue": "UIST", "year": str(year), "fields": fields}
            if token:
                q["token"] = token
            d = json.loads(get(f"{S2}/paper/search/bulk?" + urllib.parse.urlencode(q)))
            out += d.get("data") or []
            print(f"  UIST {year}: total {d.get('total')}, have {len(out)}", flush=True)
            token = d.get("token")
            if not token:
                break
    save("uist-s2.json", out)


def abstracts():
    venue = [r for r in research_items() if r["source"] != "arXiv cs.HC"]
    dois = sorted({re.sub(r"^https?://(dx\.)?doi\.org/", "", r["url"]).lower() for r in venue if "doi.org" in (r["url"] or "")})
    out = {}
    for i in range(0, len(dois), 400):
        chunk = dois[i:i + 400]
        d = json.loads(get(f"{S2}/paper/batch?fields=title,abstract,externalIds,publicationDate,citationCount",
                           data={"ids": [f"DOI:{x}" for x in chunk]}))
        for doi, p in zip(chunk, d):
            out[doi] = p
        print(f"  abstracts {min(i + 400, len(dois))}/{len(dois)}, found {sum(1 for v in out.values() if v and v.get('abstract'))}", flush=True)
    save("venue-abstracts-s2.json", out)


def arxiv():
    ns = {"a": "http://www.w3.org/2005/Atom"}
    ids = sorted({re.sub(r"v\d+$", "", r["url"].rsplit("/abs/", 1)[-1]) for r in research_items() if r["source"] == "arXiv cs.HC"})
    out = {}
    for i in range(0, len(ids), 100):
        chunk = ids[i:i + 100]
        x = get("http://export.arxiv.org/api/query?" + urllib.parse.urlencode({"id_list": ",".join(chunk), "max_results": 100}))
        for e in ET.fromstring(x).findall("a:entry", ns):
            aid = re.sub(r"v\d+$", "", e.find("a:id", ns).text.rsplit("/abs/", 1)[-1])
            out[aid] = {"title": " ".join(e.find("a:title", ns).text.split()),
                        "abstract": " ".join((e.find("a:summary", ns).text or "").split()),
                        "published": e.find("a:published", ns).text,
                        "categories": [c.get("term") for c in e.findall("a:category", ns)]}
        print(f"  arXiv {min(i + 100, len(ids))}/{len(ids)}, found {len(out)}", flush=True)
    save("arxiv-abstracts.json", out)


def yc():
    d = json.loads(get("https://yc-oss.github.io/api/companies/all.json"))
    meta = json.loads(get("https://yc-oss.github.io/api/meta.json"))
    save("yc-all.json", {"last_updated": meta.get("last_updated"), "companies": d})


if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True)
    try:
        {"uist": uist, "abstracts": abstracts, "arxiv": arxiv, "yc": yc}[sys.argv[1]]()
    except polite.Blocked as e:  # the host refused us: stop this source, never retry (scripts/net/polite.py)
        sys.exit(f"stopped {sys.argv[1]}: {e}\nNothing was written for it. Nothing more goes to this host until a "
                 f"person runs `polite unblock HOST` after the service says it is fine.")
