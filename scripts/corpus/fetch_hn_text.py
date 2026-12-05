"""Text beyond the title for every Hacker News story in the atlas corpus (lens "news"), for placing items by meaning.

Three sources, kept separate:
  1. self_text   the submission's own text (Ask HN, Show HN, Launch HN...), from the official HN API (Firebase)
  2. comments    the first 5 live top-level comments in HN's ranked order: the story's `kids` list from Firebase is
                 in ranked display order; each kid is fetched from Firebase too (small responses, one host, kept order)
  3. link_desc   the linked page's meta / og / twitter description; link_text: the first ~1,000 characters of main
                 text when the description is missing or under 100 characters. One GET per page (redirects followed
                 by hand, each hop through the limiter and robots.txt), 15 s timeout, 1 MB cap, no JS.

Every request goes through scripts/net/polite.py: HN through polite.get_json; linked pages through polite's shared
per-host slot and gap (fetch_once below) with a single try, so a 429/503 is recorded and not retried, and a 401/403/451
writes polite's block note for that host and skips the host's other links. (Linked pages use polite's internals,
because redirects and robots.txt are handled here hop by hop; a change to polite.py must keep _Slot, _log and _block.)

Skipped hosts: arxiv.org (abstracts are in the corpus from other sources), youtube.com / youtu.be (terms), any host
polite reports blocked, any URL robots.txt disallows for our agent. Stories naming an organisation on the maintainer's
exclusion list (areas/ai-discourse/exclude_orgs.local.txt, as in build_corpus.py) are left out.

Resumable: every response (or failure) is cached under research/hn-text/raw/; a second run reads the cache and
fetches nothing again. Moved here from research/hn-text/fetch.py (untracked) on 5 Dec 2026; its outputs stay in
research/hn-text/ (gitignored: fetched text is for placing items on the map, not for publishing).

    .venv/bin/python -I scripts/corpus/fetch_hn_text.py hn       # Firebase: stories and top comments
    .venv/bin/python -I scripts/corpus/fetch_hn_text.py links    # linked pages
    .venv/bin/python -I scripts/corpus/fetch_hn_text.py build [--out DIR]   # hn_text.jsonl + coverage.json from the caches
"""
import concurrent.futures as cf, gzip, hashlib, json, os, re, statistics, sys, threading, time
import urllib.error, urllib.parse, urllib.request, urllib.robotparser

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "net"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
from build_corpus import exclude_orgs  # noqa: E402
from parse_html import decode, extract, strip_html  # noqa: E402  (no network: tested on fixtures)
import paths  # noqa: E402

HERE = os.path.join(ROOT, "research", "hn-text")          # where the caches and outputs live (gitignored)
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else HERE
RAW = os.path.join(HERE, "raw")
AGENT = paths.user_agent("hn-text research fetch; no JS, one GET per page")   # area.yaml fetch.user_agent
UA_TOKEN = AGENT.split("/", 1)[0]   # the product token robots.txt rules name
EXCLUDE = exclude_orgs()   # the maintainer's exclusion list, or None when it is empty
SKIP_HOSTS = {"arxiv.org": "arxiv (abstract in corpus)", "www.arxiv.org": "arxiv (abstract in corpus)",
              "export.arxiv.org": "arxiv (abstract in corpus)",
              "youtube.com": "youtube (terms)", "www.youtube.com": "youtube (terms)", "m.youtube.com": "youtube (terms)",
              "youtu.be": "youtube (terms)", "music.youtube.com": "youtube (terms)"}
CAP = 1024 * 1024
TIMEOUT = 15
MAX_HOPS = 5
MAX_CRAWL_DELAY = 30


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def stories():
    out = []
    for line in open(os.path.join(ROOT, "corpus", "items.jsonl")):
        d = json.loads(line)
        if d["lens"] != "news":
            continue
        d["hn_id"] = int(urllib.parse.parse_qs(urllib.parse.urlsplit(d["url"]).query)["id"][0])
        out.append(d)
    return out


def names_excluded(*texts):
    return bool(EXCLUDE and EXCLUDE.search(" ".join(x or "" for x in texts)))


# ---------------------------------------------------------------- HN (Firebase)

def hn_item(i):
    return polite.get_json(f"https://hacker-news.firebaseio.com/v0/item/{i}.json", agent=AGENT,
                           cache=os.path.join(RAW, "hn"), timeout=30)


def hn_one(s):
    st = hn_item(s["hn_id"]) or {}
    got, tried = [], 0
    for k in st.get("kids") or []:
        if len(got) >= 5:
            break
        tried += 1
        c = hn_item(k) or {}
        if c.get("deleted") or c.get("dead") or not c.get("text"):
            continue
        got.append(k)
    return tried


def cmd_hn():
    ss = stories()
    t0, n = time.time(), 0
    with cf.ThreadPoolExecutor(4) as ex:  # polite's hn-firebase bucket: 4 in flight, 0.1 s apart
        futs = {ex.submit(hn_one, s): s for s in ss if not names_excluded(s["title"], s.get("ext_url"))}
        for f in cf.as_completed(futs):
            n += 1
            try:
                f.result()
            except Exception as e:  # noqa: BLE001
                log("hn error", futs[f]["hn_id"], repr(e)[:200])
            if n % 250 == 0:
                log(f"hn {n}/{len(futs)}  {time.time() - t0:.0f}s")
    json.dump({"hn_seconds": round(time.time() - t0), "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(RAW, "hn_run.json"), "w"))
    log("hn done", n, f"{time.time() - t0:.0f}s")


# ---------------------------------------------------------------- linked pages

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(_NoRedirect)


def fetch_once(url, accept="text/html,application/xhtml+xml;q=0.9,*/*;q=0.5"):
    """One GET through polite's shared slot and gap for the host. No retries. Returns a dict, never raises."""
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if polite.block_info(host):
        return {"status": "blocked_polite"}
    r = polite.rule(host)
    t0 = time.time()
    with polite._Slot(host, r):
        try:
            req = urllib.request.Request(iri(url), headers={"User-Agent": AGENT, "Accept": accept, "Accept-Language": "en"})
            with OPENER.open(req, timeout=TIMEOUT) as resp:
                body, deadline = b"", time.time() + 25
                while len(body) <= CAP and time.time() < deadline:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    body += chunk
                out = {"status": resp.status, "ctype": resp.headers.get("Content-Type", ""), "body": body[:CAP],
                       "truncated": len(body) > CAP}
            polite._log(host, out["status"], time.time() - t0, AGENT)
            return out
        except urllib.error.HTTPError as e:
            polite._log(host, e.code, time.time() - t0, AGENT)
            if 300 <= e.code < 400:
                return {"status": e.code, "location": e.headers.get("Location")}
            if e.code in polite.STOP:
                polite._block(host, url, e.code, (e.read() or b"")[:300].decode("utf-8", "replace"), AGENT)
            return {"status": e.code}
        except Exception as e:  # noqa: BLE001  network, TLS, timeout, bad response
            polite._log(host, "neterr", time.time() - t0, AGENT, str(e)[:80])
            return {"status": "neterr", "error": f"{type(e).__name__}: {str(e)[:120]}"}


_robots, _robots_lock = {}, threading.Lock()


def robots(scheme, host):
    """(parser or None, reason). Cached on disk under raw/robots/."""
    key = f"{scheme}://{host}"
    with _robots_lock:
        if key in _robots:
            return _robots[key]
    p = os.path.join(RAW, "robots", re.sub(r"[^a-z0-9.-]", "_", key.lower()) + ".json")
    if os.path.exists(p):
        d = json.load(open(p))
    else:
        res = fetch_once(f"{scheme}://{host}/robots.txt", accept="text/plain,*/*;q=0.5")
        hops = 0
        while isinstance(res["status"], int) and 300 <= res["status"] < 400 and res.get("location") and hops < 3:
            nxt = urllib.parse.urljoin(f"{scheme}://{host}/robots.txt", res["location"])
            if (urllib.parse.urlsplit(nxt).hostname or "") in SKIP_HOSTS:
                break
            res, hops = fetch_once(nxt, accept="text/plain,*/*;q=0.5"), hops + 1
        d = {"status": res["status"], "text": (res.get("body") or b"").decode("utf-8", "replace")[:200000]}
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(d, open(p, "w"))
    st = d["status"]
    if st == 200:
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(d["text"].splitlines())
        out = (rp, "ok")
    elif isinstance(st, int) and (400 <= st < 500) and st not in polite.STOP:
        out = (None, "none")  # no robots.txt: everything allowed
    elif st in polite.STOP or st == "blocked_polite":
        out = (False, "blocked")
    else:
        out = (False, "robots_unreachable")
    with _robots_lock:
        _robots[key] = out
    return out


RETRY = "--retry" in sys.argv  # `links --retry` also refetches network errors (timeouts, bad URLs) once more


def stale(rec):
    """A cached record worth fetching again: skipped because polite had the host blocked and the block has since been
    cleared by a person (polite unblock HOST), or, with --retry, a network error."""
    st = str(rec.get("status"))
    if st == "skipped: polite reports host blocked":
        host = (urllib.parse.urlsplit(rec["hops"][-1][0] if rec.get("hops") else rec["url"]).hostname or "").lower()
        return not polite.block_info(host)
    return RETRY and st.startswith("neterr")


def iri(url):
    """Percent-encode non-ASCII characters in a URL (one story links to a path with a non-ASCII character)."""
    return urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~")


def cache_path(url):
    return os.path.join(RAW, "pages", hashlib.sha1(url.encode()).hexdigest() + ".json.gz")


def page(url):
    """Fetch one linked page (cached). Returns a record with status and, on success, the decoded HTML."""
    p = cache_path(url)
    if os.path.exists(p):
        old = json.load(gzip.open(p, "rt"))
        if not stale(old):
            return old
    rec = {"url": url, "hops": [], "fetched": time.strftime("%Y-%m-%dT%H:%M:%S")}
    cur = url
    for _ in range(MAX_HOPS + 1):
        u = urllib.parse.urlsplit(cur)
        host = (u.hostname or "").lower()
        if host in SKIP_HOSTS:
            rec["status"] = "skipped: " + SKIP_HOSTS[host]
            break
        if u.scheme not in ("http", "https"):
            rec["status"] = "skipped: not http"
            break
        if polite.block_info(host):
            rec["status"] = "skipped: polite reports host blocked"
            break
        rp, why = robots(u.scheme, host)
        if rp is False:
            rec["status"] = f"skipped: robots.txt {why}"
            break
        if rp is not None:
            if not rp.can_fetch(UA_TOKEN, cur):
                rec["status"] = "skipped: robots.txt disallows"
                break
            delay = rp.crawl_delay(UA_TOKEN)
            if delay and float(delay) > MAX_CRAWL_DELAY:
                rec["status"] = f"skipped: crawl-delay {delay}s"
                break
            if delay and float(delay) > 2:
                time.sleep(float(delay))  # one worker per host, so this spaces that host's requests
        res = fetch_once(cur)
        rec["hops"].append([cur, res["status"]])
        if isinstance(res["status"], int) and 300 <= res["status"] < 400 and res.get("location"):
            cur = urllib.parse.urljoin(cur, res["location"])
            continue
        rec["final_url"] = cur
        if res["status"] == 200:
            ct = res.get("ctype", "")
            if "html" not in ct.lower() and not (res["body"] or b"").lstrip()[:15].lower().startswith((b"<!doctype", b"<html")):
                rec["status"] = "not_html: " + (ct.split(";")[0] or "unknown")
            else:
                rec["status"] = 200
                rec["ctype"], rec["truncated"] = ct, res.get("truncated")
                # scripts, styles and inline SVG carry no text we use; dropping them keeps raw/ small (Syncthing)
                rec["html"] = re.sub(r"(?is)<(script|style|svg)\b.*?</\1\s*>", "", decode(res["body"], ct))
                rec["raw_bytes"] = len(res["body"])
        elif isinstance(res["status"], int):
            rec["status"] = f"http_{res['status']}"
        else:
            rec["status"] = res["status"] + (": " + res.get("error", "") if res.get("error") else "")
        break
    else:
        rec["status"] = "too_many_redirects"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with gzip.open(p + ".tmp", "wt") as f:
        json.dump(rec, f)
    os.replace(p + ".tmp", p)
    return rec


def cmd_links():
    ss = [s for s in stories() if s.get("ext_url") and not names_excluded(s["title"], s["ext_url"])]
    by_host = {}
    for s in ss:
        by_host.setdefault((urllib.parse.urlsplit(s["ext_url"]).hostname or "").lower(), []).append(s["ext_url"])
    todo = {h: [u for u in us if not os.path.exists(cache_path(u)) or stale(json.load(gzip.open(cache_path(u), "rt")))]
            for h, us in by_host.items()}
    todo = {h: us for h, us in todo.items() if us}
    log(f"links: {len(ss)} stories, {len(by_host)} hosts, {sum(map(len, todo.values()))} left to fetch")
    t0, done, lock = time.time(), [0], threading.Lock()

    def run_host(h):
        for u in todo[h]:
            try:
                page(u)
            except Exception as e:  # noqa: BLE001
                log("page error", u, repr(e)[:200])
            with lock:
                done[0] += 1
                if done[0] % 200 == 0:
                    log(f"links {done[0]}  {time.time() - t0:.0f}s")

    # one worker per host (polite keeps each host at 1 request in flight, 2 s apart); big hosts first
    with cf.ThreadPoolExecutor(24) as ex:
        list(ex.map(run_host, sorted(todo, key=lambda h: -len(todo[h]))))
    prev = {}
    p = os.path.join(RAW, "links_run.json")
    if os.path.exists(p):
        prev = json.load(open(p))
    json.dump({"links_seconds": prev.get("links_seconds", 0) + round(time.time() - t0),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")}, open(p, "w"))
    log("links done", f"{time.time() - t0:.0f}s")


# ---------------------------------------------------------------- text extraction: parse_html.py


# ---------------------------------------------------------------- build

def cached_item(i):
    p = os.path.join(RAW, "hn", hashlib.sha1(f"https://hacker-news.firebaseio.com/v0/item/{i}.json".encode()).hexdigest() + ".json")
    return json.load(open(p)) if os.path.exists(p) else "missing"


def cmd_build():
    ss = stories()
    rows, fails, skipped_items = [], {}, []
    # a description shared by two or more different linked URLs is the site's boilerplate, not the page's summary
    seen, ext = {}, {}
    for s in ss:
        p = cache_path(s["ext_url"]) if s.get("ext_url") else None
        if p and os.path.exists(p):
            rec = json.load(gzip.open(p, "rt"))
            if rec["status"] == 200:
                ext[s["ext_url"]] = extract(rec.get("html", ""))
                seen.setdefault(ext[s["ext_url"]][0], set()).add(s["ext_url"])
    generic = {d for d, us in seen.items() if d and len(us) >= 2}
    for s in ss:
        if names_excluded(s["title"], s.get("ext_url")):
            skipped_items.append(s["id"])
            continue
        st = cached_item(s["hn_id"])
        row = {"id": s["id"], "hn_id": s["hn_id"], "title": s["title"], "self_text": "", "comments": [],
               "comment_ids": [], "n_kids": 0, "link_url": s.get("ext_url"), "link_desc": "", "link_text": "",
               "link_title": "", "link_desc_generic": False, "link_status": None, "hn_status": "ok"}
        if st == "missing":
            row["hn_status"] = "not_fetched"
        elif not st:
            row["hn_status"] = "null"
        else:
            row["self_text"] = strip_html(st.get("text"))
            kids = st.get("kids") or []
            row["n_kids"] = len(kids)
            for k in kids:
                if len(row["comments"]) >= 5:
                    break
                c = cached_item(k)
                if c == "missing":
                    row["hn_status"] = "comments_incomplete"
                    break
                if not c or c.get("deleted") or c.get("dead") or not c.get("text"):
                    continue
                row["comments"].append(strip_html(c["text"]))
                row["comment_ids"].append(k)
        if s.get("ext_url"):
            p = cache_path(s["ext_url"])
            if not os.path.exists(p):
                row["link_status"] = "not_fetched"
            else:
                rec = json.load(gzip.open(p, "rt"))
                row["link_status"] = rec["status"]
                if rec["status"] == 200:
                    desc, text, title = ext[s["ext_url"]]
                    row["link_desc"], row["link_title"] = desc, title
                    # the brief: main text when the description is missing or under 100 characters; also when the
                    # description only repeats the title (GitHub's "TITLE - owner/repo" pattern), measured as under
                    # 100 characters left after removing the title's words
                    tw = set(re.findall(r"\w+", s["title"].lower()))
                    extra = " ".join(w for w in re.findall(r"\w+", desc.lower()) if w not in tw)
                    row["link_desc_generic"] = desc in generic
                    if len(desc) < 100 or len(extra) < 100 or desc in generic:
                        row["link_text"] = text
                    if not desc and not text:
                        row["link_status"] = "200_no_text"
                if row["link_status"] != 200:
                    fails[str(row["link_status"])[:60]] = fails.get(str(row["link_status"])[:60], 0) + 1
        else:
            row["link_status"] = "no_link"
        if names_excluded(row["self_text"], row["link_desc"], row["link_text"], *row["comments"]):
            skipped_items.append(s["id"])
            continue
        rows.append(row)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "hn_text.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def med(xs):
        return round(statistics.median(xs)) if xs else 0

    selfp = [r for r in rows if not r["link_url"]]
    has_self = [r for r in rows if r["self_text"]]
    has_c = [r for r in rows if r["comments"]]
    linked = [r for r in rows if r["link_url"]]
    has_desc = [r for r in rows if r["link_desc"]]
    has_text = [r for r in rows if r["link_text"]]
    has_link_any = [r for r in rows if r["link_desc"] or r["link_text"]]
    beyond = [r for r in rows if r["self_text"] or r["comments"] or r["link_desc"] or r["link_text"]]
    beyond_nc = [r for r in rows if r["self_text"] or r["link_desc"] or r["link_text"]]
    runs = {}
    for k in ("hn_run.json", "links_run.json"):
        p = os.path.join(RAW, k)
        if os.path.exists(p):
            runs.update(json.load(open(p)))
    cov = {
        "stories": len(ss), "rows": len(rows), "skipped_excluded_orgs": skipped_items,
        "any_text_beyond_title": len(beyond), "any_text_without_comments": len(beyond_nc),
        "self_text": {"self_posts_no_link": len(selfp), "with_self_text": len(has_self),
                      "self_posts_with_text": sum(1 for r in selfp if r["self_text"]),
                      "median_chars": med([len(r["self_text"]) for r in has_self])},
        "comments": {"with_any": len(has_c), "with_5": sum(1 for r in rows if len(r["comments"]) == 5),
                     "median_count": med([len(r["comments"]) for r in rows]),
                     "median_chars_per_comment": med([len(c) for r in rows for c in r["comments"]]),
                     "median_chars_all5": med([sum(map(len, r["comments"])) for r in has_c]),
                     "hn_status": {k: sum(1 for r in rows if r["hn_status"] == k) for k in {r["hn_status"] for r in rows}}},
        "link": {"stories_with_link": len(linked), "fetched_200": sum(1 for r in linked if r["link_status"] in (200, "200_no_text")),
                 "with_desc": len(has_desc), "with_desc_100plus": sum(1 for r in rows if len(r["link_desc"]) >= 100),
                 "with_link_text": len(has_text), "desc_generic": sum(1 for r in rows if r["link_desc_generic"]), "with_desc_or_text": len(has_link_any),
                 "median_desc_chars": med([len(r["link_desc"]) for r in has_desc]),
                 "median_text_chars": med([len(r["link_text"]) for r in has_text]),
                 "failures_by_reason": dict(sorted(fails.items(), key=lambda kv: -kv[1]))},
        "runs": runs, "built": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    json.dump(cov, open(os.path.join(OUT, "coverage.json"), "w"), indent=1)
    print(json.dumps(cov, indent=1)[:4000])


if __name__ == "__main__":
    {"hn": cmd_hn, "links": cmd_links, "build": cmd_build}[sys.argv[1]]()
