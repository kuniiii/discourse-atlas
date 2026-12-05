"""Parsing for fetch_history.py, with no network: Algolia's Hacker News hits and arXiv's Atom pages into the rows
corpus/raw/hn/ and corpus/raw/arxiv-hc/ hold. The fetcher imports this module, never the reverse, so tests can run
it on fixtures without loading the fetcher or the rate limiter."""
import re
import xml.etree.ElementTree as ET

HN_FIELDS = ("objectID", "title", "url", "points", "num_comments", "author", "created_at", "created_at_i")
NS = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
OPENSEARCH_TOTAL = "{http://a9.com/-/spec/opensearch/1.1/}totalResults"


def hn_rows(res):
    """One row per hit of an Algolia search_by_date answer. A day with 1,000 hits is cut off by the API: fail loudly."""
    assert res["nbHits"] <= 1000, ("a query hit the 1,000 cap; split it", res["nbHits"])
    return [{k: h.get(k) for k in HN_FIELDS} for h in res["hits"]]


def arxiv_id(abs_url):
    """'http://arxiv.org/abs/2501.01234v2' -> '2501.01234' (the version is dropped)."""
    return re.sub(r"v\d+$", "", (abs_url or "").rsplit("/abs/", 1)[-1])


def arxiv_page(xml):
    """An arXiv API Atom page -> (total results the API reports, entry elements)."""
    root = ET.fromstring(xml)
    return int(root.findtext(OPENSEARCH_TOTAL) or 0), root.findall("a:entry", NS)


def arxiv_row(e):
    """One Atom entry -> the row kept in corpus/raw/arxiv-hc/YYYY-MM.json."""
    prim = e.find("x:primary_category", NS)
    return {"id": arxiv_id(e.findtext("a:id", "", NS)),
            "title": " ".join(e.findtext("a:title", "", NS).split()),
            "summary": " ".join(e.findtext("a:summary", "", NS).split()),
            "published": e.findtext("a:published", "", NS), "updated": e.findtext("a:updated", "", NS),
            "primary": prim.get("term") if prim is not None else None,
            "categories": [c.get("term") for c in e.findall("a:category", NS)],
            "doi": e.findtext("x:doi", None, NS), "journal_ref": e.findtext("x:journal_ref", None, NS),
            "comment": e.findtext("x:comment", None, NS)}
