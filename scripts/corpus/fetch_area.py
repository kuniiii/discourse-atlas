"""The fetch stage of a generic area: what its sources need from the network, kept as it came under the area's raw
folder (runs/<area>/raw/<source id>/). An answer on disk is never asked for again.

  .venv/bin/python -I scripts/corpus/fetch_area.py --area NAME [SOURCE ...]      (make atlas runs it first)

Every request goes through polite (scripts/net/polite.py): one shared gap per host for the whole machine, Retry-After
honoured, and a 403 stops that host for good. Pages of a website (feeds, a conference's list) are asked for only when
the host's robots.txt lets any robot read them; an address it closes is left out and the stage says so.

  hn             Algolia's search_by_date, one query per UTC day, stories at `min_points` or more, one file per month
                 (YYYY-MM.json). A month in `months_in` is not fetched. A month that was not over when it was fetched
                 says until which day it goes; the next run asks only for the days after it, at most once a day.
                 `queries`: one search per entry over the window, stories at `query_min_points` or more.
  ml_conference  the conference site's list, and its abstracts file when it has one (two requests per conference).
  journals       Crossref's journal articles by ISSN, those with an abstract, inside the window, 500 per request;
                 `max_calls` (30) requests per run at most. A cut run goes on from its last page. (OpenAlex holds
                 more abstracts, but on 9 Dec 2026 it answered 401 to a second page asked for without a key.)
  feed           each feed, and `pages` of it (?paged=N, WordPress's own way back through a feed).
"""
import datetime, json, os, sys, time, urllib.parse, urllib.robotparser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))
import polite  # noqa: E402
import adapters  # noqa: E402
import parse_area  # noqa: E402
import paths  # noqa: E402
import sources  # noqa: E402
import window  # noqa: E402

AGENT = paths.user_agent("area fetch")   # area.yaml fetch.user_agent
UTC = datetime.timezone.utc


def today():
    return datetime.datetime.now(UTC).date()


def save(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode())
    os.replace(tmp, path)


_robots = {}


def allowed(url):
    """Does the host's robots.txt let any robot read this address? (Its answer is kept in raw/robots/.)"""
    u = urllib.parse.urlsplit(url)
    if u.netloc not in _robots:
        f = paths.raw("robots", u.netloc + ".txt")
        if not os.path.exists(f):
            try:
                body = polite.get(f"{u.scheme}://{u.netloc}/robots.txt", agent=AGENT, timeout=30)
            except polite.Refused as e:   # no robots.txt: nothing is closed
                if " 404 " not in str(e) and " 410 " not in str(e):
                    raise
                body = b""
            save(f, body)
        p = urllib.robotparser.RobotFileParser()
        p.parse(open(f, encoding="utf-8", errors="replace").read().splitlines())
        _robots[u.netloc] = p
    return _robots[u.netloc].can_fetch("discourse-atlas", url)


# ---------------- Hacker News ----------------
def _hn(params):
    return json.loads(polite.get("https://hn.algolia.com/api/v1/search_by_date?" + urllib.parse.urlencode(params), agent=AGENT))


def fetch_hn(src):
    lo, have = int(src.get("min_points", 150)), adapters.hn_months(src)
    last_day = min(window.END, today() - datetime.timedelta(days=1))   # whole UTC days only
    asked = 0
    for y, m in window.months():
        mo = f"{y}-{m:02d}"
        start = max(datetime.date(y, m, 1), window.START)
        end = min(datetime.date(y + (m == 12), m % 12 + 1, 1) - datetime.timedelta(days=1), last_day)
        rows = []
        if mo in have:
            old = json.load(open(have[mo]))
            if old.get("until") is None or old["until"] >= end.isoformat():
                continue
            rows, start = old["stories"], datetime.date.fromisoformat(old["until"]) + datetime.timedelta(days=1)
        if start > end:
            if mo not in have and start.replace(day=1) >= today().replace(day=1):   # the month has no whole day yet
                save(paths.raw(src["id"], mo + ".json"), {"min_points": lo, "until": (start - datetime.timedelta(days=1)).isoformat(), "stories": []})
            continue
        d = start
        while d <= end:
            a = int(datetime.datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
            rows += [{k: h.get(k) for k in ("objectID", "title", "url", "points", "num_comments", "created_at", "story_text")}
                     for h in _hn({"tags": "story", "hitsPerPage": 1000,
                                   "numericFilters": f"points>={lo},created_at_i>={a},created_at_i<{a + 86400}"})["hits"]]
            asked += 1
            d += datetime.timedelta(days=1)
        month_over = end.month != (end + datetime.timedelta(days=1)).month
        save(paths.raw(src["id"], mo + ".json"),
             {"fetched_at": datetime.datetime.now(UTC).isoformat(timespec="seconds"), "min_points": lo,
              "until": None if month_over else end.isoformat(),
              "rule": f"Algolia search_by_date, tags=story, points>={lo}, one UTC day per query", "stories": rows})
        print(f"  {src['id']} {mo}: {len(rows)} stories", flush=True)
    qlo = int(src.get("query_min_points", lo))
    a = int(datetime.datetime(window.START.year, window.START.month, window.START.day, tzinfo=UTC).timestamp())
    for q in src.get("queries") or []:
        f = paths.raw(src["id"], f"query-{adapters.slug(q)}.json")
        if os.path.exists(f) and json.load(open(f)).get("min_points", 10**9) <= qlo:
            continue
        hits, page = [], 0
        while True:
            r = _hn({"query": q, "tags": "story", "hitsPerPage": 1000, "page": page, "typoTolerance": "false",
                     "restrictSearchableAttributes": "title", "numericFilters": f"points>={qlo},created_at_i>={a}"})
            asked += 1
            hits += [{k: h.get(k) for k in ("objectID", "title", "url", "points", "num_comments", "created_at", "story_text")} for h in r["hits"]]
            page += 1
            if page >= r.get("nbPages", 1):
                break
        save(f, {"query": q, "min_points": qlo, "fetched_at": datetime.datetime.now(UTC).isoformat(timespec="seconds"), "stories": hits})
        print(f"  {src['id']} search {q!r}: {len(hits)} stories", flush=True)
    print(f"fetch: {src['id']} ({asked} requests; {len(have)} months were on disk)")


# ---------------- conferences ----------------
def fetch_ml_conference(src):
    asked = 0
    for key in ("list", "abstracts"):
        f = paths.raw(src["id"], key + ".json")
        if not src.get(key) or os.path.exists(f):
            continue
        if not allowed(src[key]):
            raise SystemExit(f"fetch: {src['id']}: the site's robots.txt closes {src[key]} to robots, so this stage does "
                             f"not ask for it. Open it in a browser and save it as {paths.rel(f)}; or use the "
                             "conference's proceedings site.")
        body = polite.get(src[key], agent=AGENT)
        json.loads(body)
        save(f, body)
        asked += 1
    print(f"fetch: {src['id']} ({asked} requests)")


# ---------------- journals ----------------
def fetch_journals(src):
    issn = [i for j in src["journals"] for i in ([j["issn"]] if isinstance(j["issn"], str) else j["issn"])]
    d, asked, n = paths.raw(src["id"]), 0, 0
    cursor = "*"
    while os.path.exists(os.path.join(d, f"page-{n + 1:03d}.json")):
        n += 1
        cursor = json.load(open(os.path.join(d, f"page-{n:03d}.json")))["meta"].get("next_cursor")
    if n and cursor:
        first = json.load(open(os.path.join(d, "page-001.json")))
        if sorted(first.get("asked_issn") or []) != sorted(issn):
            raise SystemExit(f"fetch: {src['id']}: the pages on disk are for another list of journals; move {paths.rel(d)} aside")
    flt = [f"issn:{i}" for i in issn] + ["type:journal-article", "has-abstract:true", f"from-pub-date:{window.START}",
                                         f"until-pub-date:{min(window.END, today())}"]
    while cursor and asked < int(src.get("max_calls", 30)):
        q = urllib.parse.urlencode({
            "filter": ",".join(flt), "rows": 500, "cursor": cursor,
            "select": "DOI,title,abstract,published,published-online,published-print,issued,created,container-title,ISSN,is-referenced-by-count"})
        r = json.loads(polite.get("https://api.crossref.org/works?" + q, agent=AGENT))["message"]
        asked, n, cursor = asked + 1, n + 1, r.get("next-cursor") if len(r["items"]) == 500 else None
        save(os.path.join(d, f"page-{n:03d}.json"), {"meta": {"next_cursor": cursor}, "asked_issn": issn, "message": {"items": r["items"]}})
        print(f"  {src['id']} page {n}: {len(r['items'])} of {r['total-results']}", flush=True)
    print(f"fetch: {src['id']} ({asked} requests, {n} pages on disk" + ("; more pages are left: run again)" if cursor else ")"))


# ---------------- feeds ----------------
def fetch_feed(src):
    import socket
    asked, left = 0, []
    note = paths.raw(src["id"], "left-out.json")
    gone = json.load(open(note)) if os.path.exists(note) else {}
    for fd in src["feeds"]:
        for p in range(1, int(fd.get("pages", 1)) + 1):
            f = paths.raw(src["id"], f"{adapters.slug(fd['name'])}-p{p:02d}.xml")
            url = fd["url"] if p == 1 else fd["url"] + ("&" if "?" in fd["url"] else "?") + f"paged={p}"
            if os.path.exists(f) or url in gone:
                if url in gone:
                    break
                continue
            why = None
            try:
                socket.getaddrinfo(urllib.parse.urlsplit(url).hostname, 443)
                if not allowed(url):
                    why = "closed by the host's robots.txt"
                else:
                    body = polite.get(url, agent=AGENT, timeout=60)
                    asked += 1
                    rows = parse_area.feed_rows(body)
                    if not rows:
                        why = "no entries"
                    elif p > 1 and {r["id"] for r in rows} <= {r["id"] for r in parse_area.feed_rows(open(f[:-6] + f"{p - 1:02d}.xml", "rb").read())}:
                        why = "the same entries as the page before"
                    else:
                        save(f, body)
                        if all((r["date"] or "9") < window.START.isoformat() for r in rows):
                            why = "before the window"
            except (polite.Blocked, polite.Refused, OSError, parse_area.ET.ParseError) as e:
                why = f"{type(e).__name__}: {e}"[:200]
            if why:
                gone[url] = why
                save(note, gone)
                if p == 1:
                    left.append(f"{fd['name']} ({why})")
                break
    print(f"fetch: {src['id']} ({asked} requests)" + (f"; left out: {'; '.join(left)}" if left else ""))


FETCH = {"hn": fetch_hn, "ml_conference": fetch_ml_conference, "journals": fetch_journals, "feed": fetch_feed}


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    t0 = time.time()
    for s in sources.SOURCES:
        if s.get("kind") in FETCH and (not want or s["id"] in want):
            FETCH[s["kind"]](s)
    print(f"fetch: done in {time.time() - t0:.0f} s -> {paths.rel(paths.raw())}")


if __name__ == "__main__":
    main()
