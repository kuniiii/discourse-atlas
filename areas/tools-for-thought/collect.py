"""What this area needs that the ordinary fetch stage does not have: single pages of sites whose feed holds only their
latest posts (pages.yaml), papers of 2018 to 2024 from Semantic Scholar, papers from another corpus on this machine, and
the stories of Hacker News on the subject. It leaves three files in runs/tools-for-thought/raw/, which area.yaml reads:

  .venv/bin/python -I areas/tools-for-thought/collect.py pages      pages.jsonl    each address of pages.yaml, once
  .venv/bin/python -I areas/tools-for-thought/collect.py search     s2/            Semantic Scholar's answers
  .venv/bin/python -I areas/tools-for-thought/collect.py papers     papers.jsonl   the papers that are about the subject
  .venv/bin/python -I areas/tools-for-thought/collect.py stories    stories.jsonl  the stories that are

Every request goes through polite, an address is asked for only when its host's robots.txt lets any robot read it, and
an answer on disk is not asked for again. Then: make atlas AREA=tools-for-thought
"""
import datetime, glob, html, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
os.environ["DAP_AREA"] = "tools-for-thought"
sys.path[:0] = [os.path.join(ROOT, "scripts", "corpus"), os.path.join(ROOT, "scripts", "net")]
import yaml  # noqa: E402
import fetch_area  # noqa: E402
import parse_area  # noqa: E402
import paths  # noqa: E402
import polite  # noqa: E402

RAW = paths.raw()


def write(name, rows):
    with open(os.path.join(RAW, name), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(f"{name}: {len(rows)}")


# ---------------- pages ----------------
def META(t, *names):
    """The first of a page's meta tags with one of these names."""
    got = {}
    for tag in re.findall(r"<meta\b[^>]{1,2000}>", t[:200000]):
        at = {k.lower(): html.unescape(a or b or c) for k, a, b, c in re.findall(r"""([\w:-]+)=(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", tag)}
        got.setdefault(at.get("property") or at.get("name"), at.get("content"))
    return next((got[n] for n in names if got.get(n)), None)


MONTHS = {m: n for n, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def page_date(t, url):
    m = re.search(r"/(20\d\d)/(\d\d)/(\d\d)/", url)
    if m:
        return "-".join(m.groups())
    for s in (META(t, "article:published_time", "date", "datePublished"), *re.findall(r'"datePublished":\s*"([^"]+)"', t)[:1], *re.findall(r'<time[^>]*datetime=["\']?([^"\'\s>]+)', t)[:1]):
        if s and parse_area.feed_date(s):
            return parse_area.feed_date(s)
    body = parse_area.plain(t)
    m = re.search(r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?,? (20\d\d)", body)
    if m:
        return f"{m[3]}-{MONTHS[m[2][:3].lower()]:02d}-{int(m[1]):02d}"
    m = re.search(r"\b(Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (?:(\d{1,2})(?:st|nd|rd|th)?,? )?(20\d\d)", body)
    return f"{m[3]}-{MONTHS[m[1][:3].lower()]:02d}" + (f"-{int(m[2]):02d}" if m[2] else "") if m else None


def page_text(t):
    t = re.sub(r"<(nav|footer|script|style|svg|aside)\b.*?</\1>", " ", t, flags=re.S | re.I)
    ps = [parse_area.plain(p) for p in re.findall(r"<p\b[^>]*>(.*?)</p>", t, re.S | re.I)]
    return " ".join(p for p in ps if len(p) > 60 and not SITE.match(p))[:1500]


SITE = re.compile(r"Your browser is ancient|I['\u2019]m an applied researcher")   # paragraphs a site puts on every page


def pages():
    rows = []
    for site in yaml.safe_load(open(os.path.join(HERE, "pages.yaml"), encoding="utf-8"))["sites"]:
        for a in site["pages"]:
            a = a if isinstance(a, dict) else {"at": a}
            url = site.get("base", "") + a["at"]
            f = os.path.join(RAW, "pages", re.sub(r"[^\w.-]+", "_", url.split("//")[1])[:120] + ".html")
            try:
                if not os.path.exists(f):
                    if not fetch_area.allowed(url):
                        print(f"  closed by robots.txt: {url}")
                        continue
                    fetch_area.save(f, polite.get(url, agent=fetch_area.AGENT, timeout=40))
            except (polite.Blocked, polite.Refused, OSError) as e:
                print(f"  {url}: {str(e)[:110]}")
                continue
            t = open(f, encoding="utf-8", errors="replace").read()[:600000]
            title = a.get("title") or META(t, "og:title", "twitter:title") or parse_area.plain((re.search(r"<title[^>]*>(.*?)</title>", t, re.S) or [0, ""])[1])
            for cut in site.get("cut_title") or []:
                title = re.sub(cut, "", title).strip()
            text, short = page_text(t), parse_area.plain(META(t, "og:description", "description") or "")
            if short and short[:60] not in text and short not in (site.get("drop_description") or []):
                text = f"{short} {text}"
            date = str(a.get("date") or page_date(t, url) or "")
            if not date or not title:
                print(f"  no {'date' if title else 'title'}: {url}")
                continue
            rows.append({"id": re.sub(r"^https?://(www\.)?", "", url).rstrip("/"), "title": title, "text": text[:1500], "date": date, "url": url, "label": site["name"]})
    write("pages.jsonl", rows)
    import collections
    print(collections.Counter(r["label"] for r in rows))


# ---------------- Hacker News ----------------
def ask_hn(kind, q, points):
    """One search of Algolia over the area's window, every page of it, kept."""
    f = os.path.join(RAW, "hn", f"{kind}-{re.sub(r'[^a-z0-9]+', '-', q.lower())}.json")
    if not os.path.exists(f):
        hits, page = [], 0
        while True:
            r = fetch_area._hn({"query": q, "tags": "story", "hitsPerPage": 1000, "page": page, "typoTolerance": "false",
                                "restrictSearchableAttributes": "url" if kind == "site" else "title",
                                "numericFilters": f"points>={points},created_at_i>={START}"})
            hits += [{k: h.get(k) for k in ("objectID", "title", "url", "points", "created_at", "story_text")} for h in r["hits"]]
            page += 1
            if page >= r.get("nbPages", 1):
                break
        fetch_area.save(f, {"query": q, "stories": hits})
    return json.load(open(f))["stories"]


START = int(datetime.datetime(2018, 1, 1, tzinfo=datetime.timezone.utc).timestamp())
bare = lambda u: re.sub(r"[?#].*$", "", re.sub(r"^https?://(www\.)?", "", u or "")).rstrip("/").lower()


def found():
    """Every story the searches gave that has the points, newest first; one per address."""
    C = yaml.safe_load(open(os.path.join(HERE, "stories.yaml"), encoding="utf-8"))
    out = {}
    for kind, spec in (("site", C["sites"]), ("phrase", C["phrases"]), ("phrase", C["broad"])):
        for q in spec["list"]:
            whole = re.compile(r"(?<!\w)" + r"[\s-]?".join(map(re.escape, re.split(r"[ -]", q))) + r"(?!\w)", re.I)
            for h in ask_hn(kind, q, C["ask_points"]):
                if h["title"] and h["points"] >= spec["points"] and (re.search(r"(^|[/.])" + re.escape(q) + r"(/|$)", re.sub(r"[?#].*", "", h["url"] or "")) if kind == "site" else whole.search(h["title"])):
                    out[h["objectID"]] = h
    best, skip = {}, re.compile("|".join(C["leave_out"]), re.I)
    for h in out.values():
        if skip.search(h["title"]):
            continue
        k = bare(h["url"]) or h["objectID"]
        if k not in best or h["points"] > best[k]["points"]:
            best[k] = h
    return sorted(best.values(), key=lambda h: h["created_at"], reverse=True)


def stories():
    import adapters, sources
    ours = {bare(r["url"]) for x in sources.SOURCES if x["lens"] == "posts" for r in adapters.records(x)}   # a post of this area's own sites is on the map already
    rows = []
    for h in found():
        r = parse_area.hn_rows({"hits": [h]})[0]
        if bare(h["url"]) not in ours:
            rows.append(r)
    write("stories.jsonl", rows)


# ---------------- papers ----------------
def is_paper(title, text, C):
    import topic_rules
    if topic_rules.hits(C["not"], title):
        return False
    return bool(topic_rules.hits(C["subjects"], title)) or len(topic_rules.hits(C["subjects"], text)) >= C["enough"]


VENUES = {   # what Semantic Scholar calls a venue: the name on the page
    "ACM Symposium on User Interface Software and Technology": "UIST", "International Conference on Human Factors in Computing Systems": "CHI", "CHI Extended Abstracts": "CHI",
    "International Conference on Intelligent User Interfaces": "IUI", "Conference on Designing Interactive Systems": "DIS", "Creativity & Cognition": "C&C",
    "IEEE Symposium on Visual Languages / Human-Centric Computing Languages and Environments": "VL/HCC", "IEEE Symposium on Visual Languages and Human-Centric Computing": "VL/HCC",
    "Proc. ACM Hum. Comput. Interact.": "PACM HCI", "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI", "ACM Trans. Comput. Hum. Interact.": "TOCHI", "ACM Transactions on Computer-Human Interaction": "TOCHI",
    "SIGPLAN symposium on New ideas, new paradigms, and reflections on programming and software": "Onward!", "The Art, Science, and Engineering of Programming": "Programming", "The Programming Journal": "Programming",
    "International Conference on the Art, Science and Engineering of Programming": "Programming", "ACM Conference on Hypertext & Social Media": "Hypertext", "IEEE Transactions on Visualization and Computer Graphics": "IEEE TVCG", "Proc. ACM Program. Lang.": "PACMPL", "Proceedings of the ACM on Programming Languages": "PACMPL",
    "CSCW": "PACM HCI", "Conference on Computer Supported Cooperative Work": "PACM HCI", "Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies": None, "PLATEAU@SPLASH": "PLATEAU", "PLATEAU": "PLATEAU"}


def search():
    """The searches of papers.yaml, each kept as it came (raw/s2/). Semantic Scholar lets anybody ask without a key and
    often says to wait; polite waits. A search it would not answer is asked again at the next run."""
    C = yaml.safe_load(open(os.path.join(HERE, "papers.yaml"), encoding="utf-8"))
    for s in C["searches"]:
        page, token = 0, None
        while page == 0 or token:
            page += 1
            f = os.path.join(RAW, "s2", f"{s['name']}-{page:02d}.json")
            if not os.path.exists(f):
                q = {"query": " | ".join(f'"{w}"' for w in s["words"]), "year": "2018-", "fields": "title,abstract,year,venue,externalIds,publicationDate"}
                q |= ({"venue": C["venues"][s["venues"]]} if s["venues"] in C["venues"] else {}) | ({"token": token} if token else {})
                try:
                    fetch_area.save(f, polite.get("https://api.semanticscholar.org/graph/v1/paper/search/bulk?" + urllib.parse.urlencode(q), agent=fetch_area.AGENT))
                except polite.Refused as e:
                    print(f"  {s['name']} page {page}: {str(e)[:60]}")
                    break
            d = json.load(open(f))
            token = d.get("token") if s["venues"] in C["venues"] else None   # anywhere: the thousand nearest are enough
            print(f"  {s['name']} page {page}: {len(d['data'])} of {d['total']}", flush=True)


def papers():
    """Semantic Scholar's papers (raw/s2/) and, where another corpus of this machine is named (TFT_CORPUS, a folder with
    an items.jsonl of the Discourse Atlas), its papers: the ones papers.yaml lets in, one per title."""
    C = yaml.safe_load(open(os.path.join(HERE, "papers.yaml"), encoding="utf-8"))
    out, other, key = {}, {}, lambda t: re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()
    skip = re.compile("|".join(C["leave_out"]) or "(?!)", re.I)
    for f in sorted(glob.glob(os.path.join(RAW, "s2", "*.json"))):
        for r in json.load(open(f))["data"]:
            label, date = VENUES.get(r.get("venue")), r.get("publicationDate")
            if not label or not date:
                other[r.get("venue")] = other.get(r.get("venue"), 0) + 1
                continue
            doi = (r.get("externalIds") or {}).get("DOI")
            out.setdefault(key(r["title"]), {"id": "s2-" + r["paperId"][:12], "title": r["title"], "text": r.get("abstract") or "", "date": date, "label": label,
                                             "url": f"https://doi.org/{doi}" if doi else f"https://www.semanticscholar.org/paper/{r['paperId']}"})
    n = len(out)
    mine = os.path.join(os.environ.get("TFT_CORPUS") or "", "items.jsonl")
    for r in map(json.loads, open(mine)) if os.path.exists(mine) else ():
        if r["lens"] == "research":
            k = key(r["title"])
            if k not in out or r["source_label"] != "arXiv":
                out[k] = {"id": re.sub(r"[^\w.-]+", "-", r["key"]), "title": r["title"], "text": r.get("text") or "", "date": r["date"], "url": r["url"], "label": r["source_label"]}
    rows = [r for r in out.values() if is_paper(r["title"], r["text"], C) and not skip.search(r["title"])]
    write("papers.jsonl", rows)
    import collections
    print(f"of {len(out)} papers, {n} from Semantic Scholar", collections.Counter((r["label"]) for r in rows), sorted(other.items(), key=lambda x: -x[1])[:15])


if __name__ == "__main__":
    {"pages": pages, "stories": stories, "search": search, "papers": papers}[sys.argv[1]]()
