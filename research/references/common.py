"""Shared helpers for the references probe (3 Dec 2026). Read-only on the corpus; writes only under research/references/."""
import json, os, sys, re, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.expanduser("~/dotclaude/skills/polite-fetch/scripts"))
AGENT = "discourse-atlas/0.5 (+https://github.com/kuniiii/discourse-atlas) (references probe)"
CACHE = os.path.join(HERE, "cache")
OUT = os.path.join(HERE, "out")

def items():
    return [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]

def doi_of(it):
    """DOI of a research item, lower case, or None. Venue papers: from the doi.org url. Preprints: the arXiv DataCite DOI."""
    u = it.get("url") or ""
    if it.get("source_kind") == "venue paper" and "doi.org/" in u:
        return u.split("doi.org/", 1)[1].lower()
    if it.get("source_kind") == "preprint":
        m = re.search(r"arxiv\.org/abs/([0-9]{4}\.[0-9]{4,5})", u)
        if m:
            return "10.48550/arxiv." + m.group(1)
    return None

def oa_works_by_doi(dois, select, tag):
    """OpenAlex works for a list of DOIs, 50 per call (OR filter), cached by URL hash."""
    import polite
    got = []
    for i in range(0, len(dois), 50):
        chunk = dois[i:i + 50]
        url = ("https://api.openalex.org/works?filter=doi:" + "|".join(urllib.parse.quote(d, safe="/.") for d in chunk)
               + "&per-page=100&select=" + select)
        d = polite.get_json(url, agent=AGENT, cache=os.path.join(CACHE, tag))
        got.extend(d.get("results", []))
        if i == 0:
            m = d.get("meta") or {}
            print("first call: count", m.get("count"), "cost_usd", m.get("cost_usd"), flush=True)
    return got

def oa_works_by_id(ids, select, tag):
    import polite
    got = []
    for i in range(0, len(ids), 50):
        chunk = [x.rsplit("/", 1)[-1] for x in ids[i:i + 50]]
        url = "https://api.openalex.org/works?filter=openalex:" + "|".join(chunk) + "&per-page=100&select=" + select
        d = polite.get_json(url, agent=AGENT, cache=os.path.join(CACHE, tag))
        got.extend(d.get("results", []))
    return got
