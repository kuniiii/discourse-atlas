"""Fetch the new public sources for the atlas corpus into corpus/raw/. Free, keyless endpoints only.

  .venv/bin/python -I scripts/corpus/fetch.py uist   all UIST 2025 and 2026 papers (Semantic Scholar bulk search)
  .venv/bin/python -I scripts/corpus/fetch.py yc     Y Combinator companies (yc-oss public mirror of the YC directory)
The round-1 modes (abstracts and arxiv, for the papers in data/) are kept in attic/code/scripts/corpus/fetch-with-round1-modes.py.
Every request goes through polite (scripts/net/polite.py): it keeps each host's gap, retries 429/503 and stops for good on 403.
"""
import json, os, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "corpus", "raw")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import window  # noqa: E402  the corpus window (area.yaml)
AGENT = paths.user_agent("fetch")   # area.yaml fetch.user_agent; refuses to run without one
S2 = "https://api.semanticscholar.org/graph/v1"


def get(url, data=None):
    """polite waits its host's gap, retries 429/503 and 5xx, and stops for good on 403 (polite.Blocked)."""
    return polite.get(url, agent=AGENT, data=json.dumps(data).encode() if data else None,
                      headers={"Content-Type": "application/json"} if data else None, timeout=60)


def save(name, obj):
    with open(os.path.join(RAW, name), "w") as f:
        json.dump(obj, f, ensure_ascii=False)
    print(f"  wrote corpus/raw/{name}", flush=True)


def uist():
    fields = "title,abstract,externalIds,publicationDate,year,citationCount,url,venue,publicationVenue,publicationTypes,authors"
    out = []
    for year in window.YEARS:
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


def yc():
    d = json.loads(get("https://yc-oss.github.io/api/companies/all.json"))
    meta = json.loads(get("https://yc-oss.github.io/api/meta.json"))
    save("yc-all.json", {"last_updated": meta.get("last_updated"), "companies": d})


if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True)
    try:
        {"uist": uist, "yc": yc}[sys.argv[1]]()
    except polite.Blocked as e:  # the host refused us: stop this source, never retry (scripts/net/polite.py)
        sys.exit(f"stopped {sys.argv[1]}: {e}\nNothing was written for it. Nothing more goes to this host until a "
                 f"person runs `polite unblock HOST` after the service says it is fine.")
