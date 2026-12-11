"""What was said in the talks and episodes on the map, where their own sites publish it: raw answers, kept once each.

  .venv/bin/python -I scripts/corpus/fetch_transcripts.py count            # how many requests each route needs
  .venv/bin/python -I scripts/corpus/fetch_transcripts.py aie              # AI Engineer talks, one Markdown page each
  .venv/bin/python -I scripts/corpus/fetch_transcripts.py feeds            # transcript files the podcast feeds name
  .venv/bin/python -I scripts/corpus/fetch_transcripts.py syntax           # Syntax, a transcript page per show
  .venv/bin/python -I scripts/corpus/fetch_transcripts.py lenny            # Lenny's Podcast, its public starter pack
  .venv/bin/python -I scripts/corpus/fetch_transcripts.py posts --area tools-for-thought   # posts whose feed gives a line or two
  .venv/bin/python -I scripts/corpus/fetch_transcripts.py links --area hn  # pages of the stories with nothing but a title

Files land in runs/text/<route>/ (DAP_TEXT names another folder); a file on disk is never asked for again, so a cut run
goes on from where it stopped. Every request goes through scripts/net/polite.py: one at a time, 2 seconds apart.
passages.py reads the files. They stay on this machine (docs/TEXT.md, research/rights.md).

Routes and why:
  aie     ai.engineer/data.md says "Append .md to a published talk's URL path to read the write-up, slides, and full
          timestamped transcript"; its robots.txt allows everything and says ai-input=yes.
  feeds   <podcast:transcript> files a show's public feed links for podcast apps. Hosts whose terms bar copying are left
          out (REFUSED below).
  syntax  syntax.fm/show/<n>/x/transcript; robots.txt allows the show pages.
  lenny   github.com/LennysNewsletter/lennys-newsletterpodcastdata, 50 transcripts its licence lets anyone use "for
          personal, non-commercial work", the files themselves never passed on. An episode is found by its date.
  posts   the post's own page, when the feed and the pages on disk hold under 150 words of it and its site's robots.txt
          lets any robot read it; kept in the area's raw/pages/.
  links   the page a Hacker News story links to, when the area has no other text of the story; same rule.
YouTube is not a route: its terms bar automated access outside its API, and the API gives no captions of other
people's videos.
"""
import json, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "scripts", "net"), os.path.join(ROOT, "scripts", "corpus")]
import paths, polite  # noqa: E401,E402

STORE = os.path.abspath(os.path.expanduser(os.environ.get("DAP_TEXT") or os.path.join(ROOT, "runs", "text")))
# transcript hosts that are not fetched, and why
REFUSED = {"api.substack.com": "Substack's terms bar crawling and \"copies or stores any significant portion of the content on Substack\""}
SITEMAP = "https://ai.engineer/sitemap.xml"


def items():
    return [json.loads(l) for l in open(paths.out("items.jsonl"), encoding="utf-8")]


def aie(rows):
    """[(file name, url)]: the talks on the map that ai.engineer has a page for, found by the YouTube id in its address."""
    f = os.path.join(STORE, "aie", "sitemap.xml")
    if not os.path.exists(f):
        keep(f, SITEMAP)
    pages = {}
    for u in re.findall(r"<loc>(https://ai\.engineer/talks/[^<]+)", open(f, encoding="utf-8").read()):
        pages.setdefault(u.rsplit("/", 1)[1][:11], u)
    want = [r["key"][3:] for r in rows if r["lens"] == "talks" and r["key"].startswith("yt:")]
    return [(f"{i}.md", pages[i] + ".md") for i in want if i in pages]


def feeds(rows):
    out = []
    for r in rows:
        u = r.get("transcript_url")
        if u and urllib.parse.urlsplit(u).hostname not in REFUSED:
            out.append((re.sub(r"\W+", "_", r["key"]) + ".vtt", u))
    return out


def syntax(rows):
    out = []
    for r in rows:
        m = re.match(r"https://syntax\.fm/(\d+)$", r.get("url") or "")
        if m:
            out.append((m[1] + ".html", f"https://syntax.fm/show/{m[1]}/x/transcript"))
    return out


LENNY = "https://raw.githubusercontent.com/LennysNewsletter/lennys-newsletterpodcastdata/main/"


def lenny(rows):
    f = os.path.join(STORE, "lenny", "index.json")
    if not os.path.exists(f):
        keep(f, LENNY + "index.json")
    by = {p["date"]: p for p in json.load(open(f, encoding="utf-8"))["podcasts"]}
    out = []
    for r in rows:
        p = by.get(r["date"]) if r["source"] == "Lenny's Podcast" else None
        if p and (words(p["title"]) & words(r["title"]) or p["guest"].lower() in (r.get("text") or "").lower()):
            out.append((r["date"] + ".md", LENNY + p["filename"]))
    return out


def words(t):
    return {w for w in re.findall(r"[a-z]{5,}", t.lower())}


def closed(url):
    host = urllib.parse.urlsplit(url).hostname or ""
    return host.endswith("substack.com") or host in ("news.spencer.place", "newsletter.getprimitive.ai",   # Substack under another name
                                               "www.youtube.com", "youtube.com", "youtu.be", "x.com", "twitter.com")


def page_name(url):
    """As areas/tools-for-thought/collect.py names the pages it keeps."""
    return re.sub(r"[^\w.-]+", "_", url.split("//")[1])[:120] + ".html"


def posts(rows):
    import passages
    P, out = passages.Posts(), []
    for r in rows:
        if r["lens"] == "posts" and not closed(r["url"]):
            if sum(len(t.split()) for _, t in P.find(r["url"])) < 150:
                out.append((paths.raw("pages", page_name(r["url"])), r["url"]))
    return out


def links(rows):
    import hashlib
    said = {t["id"]: t["text"] for t in (json.loads(l) for l in open(paths.out("work", "text.jsonl"), encoding="utf-8"))}
    return [(hashlib.sha1(r["ext_url"].encode()).hexdigest() + ".html", r["ext_url"]) for r in rows
            if r.get("ext_url") and r["id"].startswith("hn:") and len(said.get(r["id"], "")) < 120 and not closed(r["ext_url"])]


ROUTES = {"aie": aie, "feeds": feeds, "syntax": syntax, "lenny": lenny, "posts": posts, "links": links}
ASK_ROBOTS = ("posts", "links")     # routes over many sites: each address only where its robots.txt lets any robot in


def keep(path, url):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = polite.get(url, agent=paths.user_agent("fetch_transcripts"))
    with open(path + ".part", "wb") as f:
        f.write(body)
    os.replace(path + ".part", path)


def run(route, limit=None):
    todo = [(n, u) for n, u in ROUTES[route](items()) if not os.path.exists(os.path.join(STORE, route, n))][:limit]
    print(f"{route}: {len(todo)} to fetch", flush=True)
    bad = 0
    for k, (name, url) in enumerate(todo):
        try:
            if route in ASK_ROBOTS:
                import fetch_area
                if not fetch_area.allowed(url):
                    print("  closed by robots.txt:", url, flush=True)
                    continue
            keep(os.path.join(STORE, route, name), url)
        except polite.Blocked as e:
            if route not in ASK_ROBOTS:
                sys.exit(f"stopped: {str(e)[:200]}")
            print("  refused", url, flush=True)      # one site of many: polite never asks it again
        except Exception as e:                       # noqa: BLE001  one page that is missing: the next run asks again
            bad += 1
            print("  failed", name, repr(e)[:120], flush=True)
            if route not in ASK_ROBOTS and bad > 20 and bad > k / 2:
                sys.exit("stopped: most requests fail")
        if k % 100 == 99:
            print(f"  {k + 1} of {len(todo)}", flush=True)
    print(f"{route}: done, {len(todo) - bad} fetched, {bad} failed", flush=True)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "count":
        rows = items()
        for k in ("aie", "feeds", "syntax", "lenny"):
            L = ROUTES[k](rows)
            print(f"{k}: {len(L)} pages, {sum(os.path.exists(os.path.join(STORE, k, n)) for n, _ in L)} on disk")
        print("not fetched:", {h: sum(h in (r.get("transcript_url") or "") for r in rows) for h in REFUSED}, REFUSED)
    elif what in ROUTES:
        run(what)
    else:
        sys.exit(__doc__)
