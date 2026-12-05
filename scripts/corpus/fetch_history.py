"""History for the two even streams that only covered their last months (maintainer decision, 1 Dec 2026): free,
public, no keys.

  .venv/bin/python -I scripts/corpus/fetch_history.py hn       Hacker News stories with 150+ points, 1 Jan 2025 to 30 Nov 2026
  .venv/bin/python -I scripts/corpus/fetch_history.py arxiv    arXiv papers listed in cs.HC (primary or cross-listed), same window
  ... fetch_history.py SOURCE --refresh YYYY-MM                 fetch one month again (the old file moves to SOURCE/attic/)

Rule (research/sources-history.md): take the source whole inside the window, above its own bar where it has one, and
decide "about AI" later with the same flag as every other item (word rule or Jev). No keyword filter at fetch time.

Hacker News: Algolia's search_by_date, one query per UTC day (a day has about 30 such stories, under the 1,000 cap),
stories only (Show HN and Ask HN included). Points are a snapshot at fetch time, recorded as fetched_at.
arXiv: the export API, cat:cs.HC by submittedDate (first version), one month at a time, 500 per page. Every request
goes through polite (scripts/net/polite.py): it keeps each host's gap, retries 429/503 and stops for good on 403.
Keeps the primary category and all categories so the rule can be primary-only or not.
Writes corpus/raw/hn/YYYY-MM.json and corpus/raw/arxiv-hc/YYYY-MM.json; months already on disk are skipped. An arXiv
month that comes back with fewer papers than the API reports (an empty page) is written as YYYY-MM.json.partial
instead, with a warning, so the next run fetches it again. Each file records how many days after the month's end it
was fetched (fetched_days_after_month_end): a month fetched within a week may still grow, and points still move.
"""
import datetime, json, os, re, sys, time, urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "corpus", "raw")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
AGENT = "canon-atlas/0.4 (fetch_history)"
START, END = datetime.date(2025, 1, 1), datetime.date(2026, 11, 30)


def get(url):
    """polite waits its host's gap, retries 429/503 with Retry-After and stops for good on 403 (polite.Blocked)."""
    return polite.get(url, agent=AGENT, timeout=90)


def month_end(y, m):
    return min(datetime.date(y + (m == 12), m % 12 + 1, 1) - datetime.timedelta(days=1), END)


def settled(y, m):
    return (datetime.datetime.now(datetime.timezone.utc).date() - month_end(y, m)).days


def refresh_aside(out_dir, month):
    """--refresh YYYY-MM: move that month's file into attic/ (never deleted) so the loop fetches it again."""
    path = os.path.join(out_dir, f"{month}.json")
    if os.path.exists(path):
        os.makedirs(os.path.join(out_dir, "attic"), exist_ok=True)
        dst = os.path.join(out_dir, "attic", f"{month}.before-refresh-{datetime.date.today():%Y-%m-%d}.json")
        os.replace(path, dst)
        print(f"  {month}: the old file moved to {dst}", flush=True)


def months():
    y, m = START.year, START.month
    while (y, m) <= (END.year, END.month):
        yield y, m
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)


def hn():
    out_dir = os.path.join(RAW, "hn"); os.makedirs(out_dir, exist_ok=True)
    for y, m in months():
        path = os.path.join(out_dir, f"{y}-{m:02d}.json")
        if os.path.exists(path):
            continue
        rows, d = [], datetime.date(y, m, 1)
        while d.month == m and d <= END:
            a = int(datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp())
            q = urllib.parse.urlencode({"tags": "story", "hitsPerPage": 1000,
                                        "numericFilters": f"points>=150,created_at_i>={a},created_at_i<{a + 86400}"})
            res = json.loads(get("https://hn.algolia.com/api/v1/search_by_date?" + q))
            assert res["nbHits"] <= 1000, (d, res["nbHits"])
            for h in res["hits"]:
                rows.append({k: h.get(k) for k in ("objectID", "title", "url", "points", "num_comments", "author", "created_at", "created_at_i")})
            d += datetime.timedelta(days=1)
        json.dump({"fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                   "fetched_days_after_month_end": settled(y, m),
                   "rule": "Algolia search_by_date, tags=story, points>=150, one UTC day per query", "stories": rows},
                  open(path, "w"), ensure_ascii=False)
        print(f"  HN {y}-{m:02d}: {len(rows)}", flush=True)


NS = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}


def arxiv():
    out_dir = os.path.join(RAW, "arxiv-hc"); os.makedirs(out_dir, exist_ok=True)
    for y, m in months():
        path = os.path.join(out_dir, f"{y}-{m:02d}.json")
        if os.path.exists(path):
            continue
        last = month_end(y, m)
        rng = f"[{y}{m:02d}010000 TO {last:%Y%m%d}2359]"
        rows, start, total = [], 0, None
        while total is None or start < total:
            q = urllib.parse.urlencode({"search_query": f"cat:cs.HC AND submittedDate:{rng}", "start": start,
                                        "max_results": 500, "sortBy": "submittedDate", "sortOrder": "ascending"})
            root = ET.fromstring(get("https://export.arxiv.org/api/query?" + q))
            total = int(root.findtext("{http://a9.com/-/spec/opensearch/1.1/}totalResults") or 0)
            entries = root.findall("a:entry", NS)
            if not entries and start < total:  # the API sometimes returns an empty page; wait and ask again
                time.sleep(10)
                root = ET.fromstring(get("https://export.arxiv.org/api/query?" + q))
                entries = root.findall("a:entry", NS)
                if not entries:
                    print(f"    empty page at {start} of {total}", flush=True)
                    break
            for e in entries:
                prim = e.find("x:primary_category", NS)
                rows.append({"id": re.sub(r"v\d+$", "", e.findtext("a:id", "", NS).rsplit("/abs/", 1)[-1]),
                             "title": " ".join(e.findtext("a:title", "", NS).split()),
                             "summary": " ".join(e.findtext("a:summary", "", NS).split()),
                             "published": e.findtext("a:published", "", NS), "updated": e.findtext("a:updated", "", NS),
                             "primary": prim.get("term") if prim is not None else None,
                             "categories": [c.get("term") for c in e.findall("a:category", NS)],
                             "doi": e.findtext("x:doi", None, NS), "journal_ref": e.findtext("x:journal_ref", None, NS),
                             "comment": e.findtext("x:comment", None, NS)})
            start += 500
        ids = {r["id"] for r in rows}
        short = len(rows) < (total or 0)
        if short:   # an incomplete month must not look done: the next run fetches it again
            print(f"  WARNING arXiv {y}-{m:02d}: {len(rows)} of {total} reported; written as .partial, fetched again next run",
                  flush=True)
        json.dump({"fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                   "fetched_days_after_month_end": settled(y, m),
                   "rule": f"arXiv API cat:cs.HC AND submittedDate:{rng}", "total_reported": total, "papers": rows},
                  open(path + (".partial" if short else ""), "w"), ensure_ascii=False)
        print(f"  arXiv {y}-{m:02d}: {len(rows)} of {total} reported ({len(ids)} distinct), primary cs.HC "
              f"{sum(1 for r in rows if r['primary'] == 'cs.HC')}", flush=True)


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        refresh_aside(os.path.join(RAW, {"hn": "hn", "arxiv": "arxiv-hc"}[sys.argv[1]]), sys.argv[sys.argv.index("--refresh") + 1])
    try:
        {"hn": hn, "arxiv": arxiv}[sys.argv[1]]()
    except polite.Blocked as e:  # the host refused us: stop this source, never retry (scripts/net/polite.py)
        sys.exit(f"stopped {sys.argv[1]}: {e}\nMonths already on disk are kept. Nothing more goes to this host until a "
                 f"person runs `polite unblock HOST` after the service says it is fine.")
