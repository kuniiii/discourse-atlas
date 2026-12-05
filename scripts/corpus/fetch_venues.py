"""Venue papers taken whole (Peter's go, 1 Dec 2026, overnight): free, public, no keys.

  python3 -I scripts/corpus/fetch_venues.py         -> corpus/raw/venues/<venue>-<year>.json

Rule (research/sources-history.md): every main-track paper of CHI, DIS, IUI and C&C 2025 and 2026, listed from Crossref
(the DOI registry where ACM deposits every paper) by the exact title of each proceedings volume, and every PACM HCI
journal article (CSCW, CHI PLAY, MobileHCI and others publish there) registered with a 2025 or 2026 date, by ISSN.
Companion and adjunct proceedings are not fetched. UIST is already whole (corpus/raw/uist-s2.json). Crossref gives
title and date; abstracts and citation counts come from Semantic Scholar's paper batch endpoint by DOI (Crossref's
own abstract is used when Semantic Scholar has none). About AI is decided later, as for every source.
Every request goes through polite (scripts/net/polite.py): it keeps each host's gap, retries 429/503 and stops for good on 403.
"""
import datetime, html, json, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "corpus", "raw", "venues")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
AGENT = "canon-atlas/0.4 (fetch_venues)"
PROCEEDINGS = {  # (venue, year): (volume DOI, exact proceedings title in Crossref)
    ("CHI", 2025): ("10.1145/3706598", "Proceedings of the 2025 CHI Conference on Human Factors in Computing Systems"),
    ("CHI", 2026): ("10.1145/3772318", "Proceedings of the 2026 CHI Conference on Human Factors in Computing Systems"),
    ("DIS", 2025): ("10.1145/3715336", "Proceedings of the 2025 ACM Designing Interactive Systems Conference"),
    ("DIS", 2026): ("10.1145/3800645", "Proceedings of the 2026 Designing Interactive Systems Conference"),
    ("IUI", 2025): ("10.1145/3708359", "Proceedings of the 30th International Conference on Intelligent User Interfaces"),
    ("IUI", 2026): ("10.1145/3742413", "Proceedings of the 31st International Conference on Intelligent User Interfaces"),
    ("C&C", 2025): ("10.1145/3698061", "Proceedings of the 2025 Conference on Creativity and Cognition"),
    ("C&C", 2026): ("10.1145/3803784", "Proceedings of the 2026 Conference on Creativity and Cognition"),
}


def get(url, data=None):
    """polite waits its host's gap, retries 429/503 and 5xx, and stops for good on 403 (polite.Blocked)."""
    return json.loads(polite.get(url, agent=AGENT, data=json.dumps(data).encode() if data else None,
                                 headers={"Content-Type": "application/json"} if data else None, timeout=90))


def crossref(filt):
    items, cursor = [], "*"
    while True:
        d = get("https://api.crossref.org/works?" + urllib.parse.urlencode({"filter": filt, "rows": 1000, "cursor": cursor,
                "select": "DOI,title,type,published,issued,abstract,page,volume,issue,container-title"}))
        m = d["message"]
        items += m["items"]
        if len(m["items"]) < 1000:
            return items
        cursor = m["next-cursor"]


def plain(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return " ".join(html.unescape(s).split())


def date_of(x):
    p = (x.get("published") or x.get("issued") or {}).get("date-parts", [[None]])[0]
    return "-".join(f"{v:02d}" if i else str(v) for i, v in enumerate(p) if v) if p and p[0] else None


def main():
    os.makedirs(OUT, exist_ok=True)
    jobs = [((v, y), f"container-title:{t}", vol) for (v, y), (vol, t) in PROCEEDINGS.items()]
    jobs += [(("PACM HCI", y), f"issn:2573-0142,from-pub-date:{y}-01-01,until-pub-date:{min(f'{y}-12-31', '2026-11-30')}", None) for y in (2025, 2026)]
    for (venue, year), filt, vol in jobs:
        path = os.path.join(OUT, f"{venue.replace('&', 'and').replace(' ', '-')}-{year}.json")
        if os.path.exists(path):
            continue
        raw = crossref(filt)
        papers = []
        for x in raw:
            doi = x["DOI"].lower()
            title = plain((x.get("title") or [""])[0])
            if x.get("type") not in ("proceedings-article", "journal-article") or not title or doi == (vol or "").lower():
                continue
            if re.match(r"^(front matter|session details|table of contents|keynote|welcome|message from)", title, re.I):
                continue
            papers.append({"doi": doi, "title": title, "date": date_of(x), "crossref_abstract": plain(x.get("abstract")),
                           "volume": x.get("volume"), "issue": x.get("issue"), "pages": x.get("page")})
        # abstracts and citations from Semantic Scholar, 400 DOIs a call
        for i in range(0, len(papers), 400):
            chunk = papers[i:i + 400]
            res = get("https://api.semanticscholar.org/graph/v1/paper/batch?fields=abstract,citationCount,externalIds,publicationDate",
                      data={"ids": [f"DOI:{p['doi']}" for p in chunk]})
            for p, s in zip(chunk, res):
                s = s or {}
                p["abstract"] = s.get("abstract") or p["crossref_abstract"] or ""
                p["abstract_from"] = "semantic scholar" if s.get("abstract") else ("crossref" if p["crossref_abstract"] else None)
                p["cites"] = s.get("citationCount")
                p["arxiv"] = (s.get("externalIds") or {}).get("ArXiv")
        json.dump({"fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                   "rule": f"Crossref {filt}; abstracts and citations from Semantic Scholar by DOI", "papers": papers},
                  open(path, "w"), ensure_ascii=False)
        print(f"  {venue} {year}: {len(papers)} papers ({len(raw)} Crossref records), abstracts {sum(1 for p in papers if p['abstract'])}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except polite.Blocked as e:  # Crossref or Semantic Scholar refused us: stop, never retry (scripts/net/polite.py)
        sys.exit(f"stopped the venue fetch: {e}\nFiles already on disk are kept; the venue being fetched was not written. "
                 f"Nothing more goes to this host until a person runs `polite unblock HOST` after the service says it is fine.")
