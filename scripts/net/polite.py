"""polite: one rate limiter for every outside host, shared by all processes on this machine. Standard library only.

Vendored copy of the maintainer's polite-fetch tool (source sha256 f86c0b4e6fae..., copied 5 Dec 2026). The code is unchanged
apart from POLITE_STATE and POLITE_CONTACT (below). It keeps the same state folder, so every script on a machine
shares one limiter.

In a script:
    sys.path.insert(0, os.path.join(ROOT, "scripts", "net"))
    import polite
    body = polite.get(url, agent="canon-atlas/0.4 (context feed)")          # bytes
    data = polite.get_json(url, agent=..., cache="corpus/raw/cache")        # parsed JSON, raw kept on disk

In a shell (instead of curl):  python scripts/net/polite.py get URL > out  |  ... status  |  ... unblock HOST

What it enforces, per host, across every process on the machine (fcntl locks in $POLITE_STATE, default
~/.local/state/polite-fetch):
  - hosts of one organisation share a bucket (arXiv's API, OAI-PMH and RSS are one);
  - at most `slots` requests in flight per bucket (1 for most: one connection at a time);
  - at least `interval` seconds between the starts of two requests in a bucket;
  - 429 and 503: wait Retry-After (or 30 s, doubling, with jitter), at most 5 tries, then stop;
  - 401, 403, 451: stop at once and write a block note for that host. Every later call to that host refuses until a person runs
    `polite unblock HOST` after reading why. Never retry a 403, never switch host, agent string or route to get
    around one: ask the owner of the service;
  - other 4xx: stop at once (no retry); network errors: back off, at most 5 tries;
  - a descriptive agent string with the project's name and no personal data (no names, no email). Set POLITE_CONTACT
    to a URL (for example your fork's issues page) to append it to every agent string, as many APIs ask;
  - every request is logged to $POLITE_STATE/log.tsv (time, host, status, seconds, pid, agent).
"""
import email.utils, fcntl, hashlib, json, os, random, sys, time, urllib.error, urllib.parse, urllib.request

STATE = os.path.expanduser(os.environ.get("POLITE_STATE") or "~/.local/state/polite-fetch")
CONTACT = os.environ.get("POLITE_CONTACT", "").strip()   # a URL to reach the person running the fetch; empty by default

# Hosts of one organisation share a bucket: one gap and one set of slots for all of them (arXiv counts "all of the
# machines under your control as a whole" across its API, OAI-PMH and RSS). Gaps are set a little below each published
# rule. interval: seconds between request starts; slots: requests in flight at once; doc: where the rule comes from.
BUCKETS = {
    "arxiv": dict(interval=5.0, slots=1, doc="https://info.arxiv.org/help/api/tou.html (1 request per 3 s, 1 connection, all your machines together)"),
    "arxiv-pages": dict(interval=15.0, slots=1, doc="https://arxiv.org/robots.txt (Crawl-delay 15)"),
    "algolia-hn": dict(interval=0.5, slots=1, doc="https://hn.algolia.com/api (10,000 requests per hour per IP)"),
    "hn-firebase": dict(interval=0.1, slots=4, doc="https://github.com/HackerNews/API (no rate limit stated)"),
    "crossref": dict(interval=1.5, slots=1, doc="https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/ (public pool: lists 1 per s, 1 at a time)"),
    "semanticscholar": dict(interval=1.1, slots=1, doc="https://www.semanticscholar.org/product/api (keyless pool shared by everyone)"),
    "youtube-api": dict(interval=0.2, slots=2, doc="https://developers.google.com/youtube/v3/determine_quota_cost (10,000 units a day)"),
    "youtube-site": dict(interval=15.0, slots=1, doc="https://www.youtube.com/t/terms (no automated access outside the API)"),
    "jev": dict(interval=0.0, slots=6, doc="https://docs.typesafe.ai/models (per-organisation limits in the console)"),
}
HOSTS = {
    "export.arxiv.org": "arxiv", "oaipmh.arxiv.org": "arxiv", "rss.arxiv.org": "arxiv",
    "arxiv.org": "arxiv-pages", "www.arxiv.org": "arxiv-pages",
    "hn.algolia.com": "algolia-hn", "hacker-news.firebaseio.com": "hn-firebase",
    "api.crossref.org": "crossref", "api.semanticscholar.org": "semanticscholar",
    "www.googleapis.com": "youtube-api", "youtube.googleapis.com": "youtube-api",
    "www.youtube.com": "youtube-site", "youtube.com": "youtube-site", "m.youtube.com": "youtube-site",
    "api.typesafe.ai": "jev",
}
DEFAULT = dict(interval=2.0, slots=1, doc="no published rule: one request every 2 s, one at a time", bucket=None)
MAX_TRIES, MAX_WAIT = 5, 1800
STOP = (401, 403, 451)  # refusals: never retried, the host is marked blocked


class Blocked(RuntimeError):
    """The host refused us (403) earlier or now. Do not retry; read the block file and ask the service."""


class Refused(RuntimeError):
    """A 4xx other than 403/429, or tries ran out."""


def rule(host):
    """The host's bucket rule (a dict with bucket, interval, slots, doc), or DEFAULT keyed by the host itself."""
    host = (host or "").lower()
    b = HOSTS.get(host)
    if b is None:
        for h, bb in HOSTS.items():  # a subdomain of a listed host takes its bucket
            if host.endswith("." + h):
                b = bb
                break
    return dict(BUCKETS[b], bucket=b) if b else DEFAULT


def _bucket(host):
    return rule(host)["bucket"] or (host or "unknown").lower()


def _host(url):
    return urllib.parse.urlsplit(url).hostname or "unknown"


def _path(host, kind):
    os.makedirs(STATE, exist_ok=True)
    return os.path.join(STATE, f"{host}.{kind}")


def block_info(host):
    p = _path(host, "blocked")
    return json.load(open(p)) if os.path.exists(p) else None


def _block(host, url, status, body, agent):
    info = {"host": host, "since": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "status": status, "url": url, "agent": agent,
            "body": body[:300], "clear": f"polite unblock {host}  (only after the service says it is fine, or a day has passed and one test request is OK)"}
    json.dump(info, open(_path(host, "blocked"), "w"), indent=1)
    _log(host, status, 0, agent, "BLOCKED")


def _log(host, status, secs, agent, note=""):
    with open(os.path.join(STATE, "log.tsv"), "a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')}\t{host}\t{status}\t{secs:.2f}\t{os.getpid()}\t{agent}\t{note}\n")


class _Slot:
    """Hold one of the host's slots (an flock), and keep the gap since the last request start on this host."""

    def __init__(self, host, r):
        self.host, self.r, self.f = _bucket(host), r, None

    def __enter__(self):
        n = max(1, int(self.r["slots"]))
        while self.f is None:
            for i in range(n):
                f = open(_path(self.host, f"slot{i}"), "a+")
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.f = f
                    break
                except BlockingIOError:
                    f.close()
            if self.f is None:
                time.sleep(0.05)
        with open(_path(self.host, "last"), "a+") as g:  # the gap is shared by all slots of the host
            fcntl.flock(g, fcntl.LOCK_EX)
            g.seek(0)
            last = float(g.read() or 0)
            wait = last + float(self.r["interval"]) - time.time()
            if wait > 0:
                time.sleep(wait)
            g.seek(0); g.truncate(); g.write(str(time.time())); g.flush()
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def _retry_after(headers, fallback):
    v = headers.get("Retry-After") if headers else None
    if v:
        try:
            return min(MAX_WAIT, float(v))
        except ValueError:
            t = email.utils.parsedate_to_datetime(v)
            if t:
                return min(MAX_WAIT, max(0.0, t.timestamp() - time.time()))
    return min(MAX_WAIT, fallback)


def get(url, agent, headers=None, data=None, timeout=90, method=None):
    """Fetch url politely and return the body (bytes). `agent` names the project and script, no personal data."""
    if not agent or "@" in agent:
        raise ValueError("agent must name the project and script, with no email or personal name")
    if CONTACT:
        if "@" in CONTACT:
            raise ValueError("POLITE_CONTACT must be a URL, not an email address")
        agent = f"{agent} +{CONTACT}"
    host, r = _host(url), None
    r = rule(host)
    b = block_info(host)
    if b:
        raise Blocked(f"{host} refused us on {b['since']} (HTTP {b['status']}). Not retrying. See {_path(host, 'blocked')}; "
                      f"rule: {r['doc']}")
    h = {"User-Agent": agent}
    h.update(headers or {})
    backoff = 30.0  # 429/503 without Retry-After: 30 s, doubling, with jitter
    for k in range(MAX_TRIES):
        t0, status, wait = time.time(), None, None
        with _Slot(host, r):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=h, data=data, method=method), timeout=timeout) as resp:
                    body = resp.read()
                    status = resp.status
                _log(host, status, time.time() - t0, agent)
                return body
            except urllib.error.HTTPError as e:
                status, text = e.code, (e.read() or b"")[:300].decode("utf-8", "replace")
                _log(host, status, time.time() - t0, agent)
                if status in STOP:
                    _block(host, url, status, text, agent)
                    raise Blocked(f"{host} answered {status}: blocked note written, nothing more will be sent. {text[:120]}")
                if status in (429, 503):
                    wait = _retry_after(e.headers, backoff)
                elif 400 <= status < 500:
                    raise Refused(f"{host} answered {status} for {url}: {text[:200]}")
                else:
                    wait = backoff
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                _log(host, "neterr", time.time() - t0, agent, str(e)[:80])
                wait = backoff
        print(f"[polite] {host}: {status or 'network error'}, waiting {wait:.0f}s (try {k + 1} of {MAX_TRIES})", file=sys.stderr, flush=True)
        time.sleep(wait * (1 + random.random() * 0.2))
        backoff = min(MAX_WAIT, backoff * 2)
    raise Refused(f"{host}: gave up after {MAX_TRIES} tries for {url}")


def get_json(url, agent, cache=None, **kw):
    """get() and parse JSON. With cache=DIR, the raw body is kept by URL hash and reused instead of fetching again."""
    if cache:
        os.makedirs(cache, exist_ok=True)
        p = os.path.join(cache, hashlib.sha1(url.encode()).hexdigest() + ".json")
        if os.path.exists(p):
            return json.load(open(p))
        body = get(url, agent, **kw)
        open(p, "wb").write(body)
        return json.loads(body)
    return json.loads(get(url, agent, **kw))


def status():
    os.makedirs(STATE, exist_ok=True)
    rows = []
    for f in sorted(os.listdir(STATE)):
        if f.endswith(".last"):
            host = f[:-5]
            last = float(open(os.path.join(STATE, f)).read() or 0)
            b = block_info(host)
            rows.append(f"{host:32} last {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(last))}"
                        + (f"  BLOCKED since {b['since']} (HTTP {b['status']})" if b else ""))
    for f in sorted(os.listdir(STATE)):
        if f.endswith(".blocked") and not os.path.exists(os.path.join(STATE, f[:-8] + ".last")):
            b = json.load(open(os.path.join(STATE, f)))
            rows.append(f"{b['host']:32} BLOCKED since {b['since']} (HTTP {b['status']})")
    return "\n".join(rows) or "no requests yet"


def main(argv):
    if len(argv) >= 2 and argv[0] == "get":
        sys.stdout.buffer.write(get(argv[1], agent=os.environ.get("POLITE_AGENT", "polite-cli/1 (research script)")))
    elif argv[:1] == ["status"]:
        print(status())
    elif len(argv) == 2 and argv[0] == "unblock":
        p = _path(argv[1], "blocked")
        if os.path.exists(p):
            os.replace(p, p + f".cleared-{time.strftime('%Y%m%d-%H%M%S')}")  # kept, not deleted
            print(f"unblocked {argv[1]}; the old block note is kept next to it")
        else:
            print(f"{argv[1]} was not blocked")
    elif argv[:1] == ["rules"]:
        for b, r in BUCKETS.items():
            hosts = ", ".join(h for h, bb in HOSTS.items() if bb == b)
            print(f"{b:16} {r['interval']:>5}s  {r['slots']} at once  {hosts}\n{'':16} {r['doc']}")
        print(f"{'(other)':16} {DEFAULT['interval']:>5}s  {DEFAULT['slots']} at once  {DEFAULT['doc']}")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
