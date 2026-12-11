"""Long texts cut into passages: what was said in a talk or an episode, the page a news story links to, a whole blog
post, a paper. Parsing and cutting only (no network, no model); docs/TEXT.md says what is read and from where.

  .venv/bin/python -I scripts/corpus/passages.py make  --area hn       work/passages.jsonl in the area's output folder
  .venv/bin/python -I scripts/corpus/passages.py embed --area hn       work/passages-gemma.npy and .ids.json (hours; goes on
                                                               from where it stopped; a number after it: only so many)
  .venv/bin/python -I scripts/corpus/passages.py stats --area hn       what the area's items are placed by
  .venv/bin/python -I scripts/corpus/passages.py missing --area hn     the talks and episodes with no transcript

One line of passages.jsonl: {"id": item id, "n": 0, 1, 2 ... within the item, "from": transcript | writeup | page |
post | paper, "t": second it starts at, or "h": heading it stands under, "url": where that opens, "text": ...}.
A passage is about WORDS words, starts at a sentence, and never runs over a heading. The files are never committed and
never part of a page: only the MCP reads them, on this machine, and quotes a short piece with its link.
"""
import gzip, hashlib, html, json, os, re, sys
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

STORE = os.path.abspath(os.path.expanduser(os.environ.get("DAP_TEXT") or os.path.join(paths.ROOT, "runs", "text")))
WORDS, SHORT = 200, 60   # a passage's size, and the size under which a last piece joins the one before
MAX = {"page": 4, "post": 30, "paper": 14, "transcript": 400, "writeup": 60}   # passages per item, so one huge page is not a quarter of an area; a linked
# page is there for its subject, which its first thousand words give
SENTENCE = re.compile(r"(?<=[.!?…])[\"'”’)\]]*\s+(?=[\"'“‘(\[]?[A-Z0-9])")


# ---------------- cutting ----------------
def cut(parts, words=WORDS):
    """[(where, text)] in reading order -> [(where, text)] of about `words` words. `where` is a dict ({"t": seconds}
    or {"h": heading} or {}); a passage carries the one its first words stand at, and a new heading starts a new one."""
    out, cur, n, at = [], [], 0, None

    def close():
        nonlocal cur, n, at
        if cur:
            text = " ".join(cur)
            if n < SHORT and out and out[-1][0].get("h") == at.get("h"):
                out[-1] = (out[-1][0], out[-1][1] + " " + text)
            else:
                out.append((at, text))
        cur, n, at = [], 0, None
    for where, text in parts:
        if cur and where.get("h") != at.get("h"):
            close()
        for s in pieces(" ".join(text.split()), words):
            k = len(s.split())
            if cur and n + k > words * 1.15:
                close()
            if not cur:
                at = where
            cur.append(s)
            n += k
            if n >= words:
                close()
    close()
    return out


def pieces(text, words):
    """Sentences; one longer than a passage (a transcript without full stops) is split by words."""
    for s in SENTENCE.split(text):
        w = s.split()
        for a in range(0, len(w), words):
            yield " ".join(w[a:a + words])


# ---------------- the files ----------------
def secs(t):
    p = [float(x) for x in t.split(":")]
    return int(sum(x * 60 ** k for k, x in enumerate(reversed(p))))


def unmark(t):
    """Markdown to plain words: pictures out, links as their text, no marks."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    return " ".join(re.sub(r"[*`]+|^#+\s*|^>\s*", "", t, flags=re.M).split())


NOISE = re.compile(r"\[(?:music|applause|laughs?|laughter|cheering|clapping|upbeat music|snorts|sighs|audience \w+|inaudible)[^\]]*\]", re.I)


def talk_page(md):
    """An ai.engineer talk page (.md): {"transcript": [({"t"}, text)], "writeup": [({"h", "t"}, text)]}. Its slides and
    its list of links are left out."""
    out, part, where = {"transcript": [], "writeup": []}, None, {}
    code = False
    for line in md.split("\n"):
        if line.startswith("```"):
            code = not code
            continue
        if code:
            continue
        m = re.match(r"(#{1,3}) (.*)", line)
        if m and len(m[1]) < 3:
            h = m[2].strip().lower()
            part = ("transcript" if h == "full transcript" else None if h in ("slides", "resources") or len(m[1]) == 1 else "writeup")
            where = {}
            continue
        if m:
            where = {"h": unmark(m[2])}
            continue
        m = re.match(r"\[(\d[\d:]*)\]\([^)]*\)\s*(.*)", line)
        if m and part == "transcript":
            t = " ".join(NOISE.sub(" ", m[2]).split())
            if t:
                out["transcript"].append(({"t": secs(m[1])}, t))
        elif m and part == "writeup" and not m[2]:
            where = {**where, "t": secs(m[1])}
        elif part == "writeup" and line.strip() and not line.startswith("!["):
            t = unmark(line)
            if len(t.split()) > 3:
                out["writeup"].append((dict(where), t))
    return out


def vtt(text):
    """A WebVTT transcript: [({"t": seconds}, text)]."""
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        m = re.search(r"((?:\d+:)?\d+:\d+)[.,]\d+ --> [^\n]*\n(.*)", block, re.S)
        if m:
            t = " ".join(html.unescape(re.sub(r"<[^>]+>", "", m[2])).split())
            t = " ".join(NOISE.sub(" ", t).split())
            if t:
                out.append(({"t": secs(m[1])}, t))
    return out


def lenny_page(md):
    """A transcript of Lenny's public starter pack: [({"t": seconds}, text)]. Who speaks is left out."""
    out, t = [], None
    for line in md.split("---", 2)[-1].split("\n"):
        m = re.match(r"\*\*[^*]+\*\* \((\d+:\d+:\d+)\):\s*$", line)
        if m:
            t = secs(m[1])
        elif line.strip() and t is not None:
            out.append(({"t": t}, unmark(line)))
    return out


def syntax_page(h):
    """A syntax.fm transcript page: [({"t": seconds, "a": anchor}, text)]."""
    out = []
    for m in re.finditer(r'<div id="t-(\d+)" class="utterance.*?<div class="text[^>]*>(.*?)</div>', h, re.S):
        t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m[2])).split())
        if t:
            out.append(({"t": int(m[1])}, t))
    return out


class _Blocks(HTMLParser):
    """A page's headings and paragraphs, without its menus, forms, code and captions."""
    SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "button", "template", "select",
            "iframe", "figure", "figcaption", "pre", "table", "math"}
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    TEXT = {"p", "li", "h1", "h2", "h3", "h4", "blockquote", "dd"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.skip, self.main, self.cur, self.out = [], 0, 0, None, []

    def handle_starttag(self, tag, attrs):
        if tag == "br" and self.cur:
            self.cur[2].append(" ")
        if tag in self.VOID:
            return
        a = dict(attrs)
        main = tag in ("article", "main") or a.get("role") == "main"
        skip = tag in self.SKIP and not (tag == "header" and self.main)
        self.stack.append((tag, main, skip))
        self.main += main
        self.skip += skip
        if tag in self.TEXT and not self.skip:
            if self.cur:      # a paragraph inside a list item or a quote
                self._end()
            self.cur = [tag, bool(self.main), []]

    def _end(self):
        t = " ".join("".join(self.cur[2]).split())
        if t:
            self.out.append((self.cur[0], self.cur[1], t))
        self.cur = None

    def handle_endtag(self, tag):
        if tag in self.VOID or tag not in [t for t, _, _ in self.stack]:
            return
        if self.cur and tag == self.cur[0]:
            self._end()
        while self.stack:
            t, main, skip = self.stack.pop()
            self.main -= main
            self.skip -= skip
            if t == tag:
                break

    def handle_data(self, data):
        if self.cur is not None and not self.skip:
            self.cur[2].append(data)


def page_parts(h):
    """A web page or the HTML of a feed's entry: [({"h": heading}, paragraph)]. The article's own part where the page
    marks it, else every paragraph."""
    p = _Blocks()
    try:
        p.feed(h)
        p.close()
    except Exception:   # noqa: BLE001  a page so broken the parser stops: what it read so far
        pass
    if p.cur:
        p._end()
    use = [b for b in p.out if b[1]] if sum(len(b[2]) for b in p.out if b[1] and b[0][0] != "h") >= 600 else p.out
    out, where = [], {}
    for tag, _, t in use:
        if tag[0] == "h" and tag != "hr":
            where = {"h": t[:120]}
        elif len(t) >= 40 or (out and tag == "p" and len(t.split()) > 2):
            out.append((where, t))
    return out


HEAD = re.compile(r"^(?:(\d{1,2}(?:\.\d{1,2}){0,2})\.?\s+)?([A-Z][A-Za-z0-9 ,:&'’\-–/()]{2,70})$")
FRONT = {"abstract", "introduction", "related work", "background", "discussion", "conclusion", "conclusions", "limitations", "method", "methods",
         "results", "findings", "evaluation", "limitations and future work", "discussion and future work", "conclusion and future work", "future work"}
BACK = re.compile(r"^(?:\d{1,2}\.?\s+|[A-Z]\.?\s+)?(references|acknowledge?ments?|bibliography|appendix|appendices|supplementary material)\b.{0,30}$", re.I)


NOT_TEXT = re.compile(r"Permission to make digital|Copyrights? (?:for|held)|ACM Reference Format|CCS Concepts|[Pp]ublication rights|Corresponding [Aa]uthor|"
                      r"Authors?[’'] (?:address|[Cc]ontact)|\S@\S|Additional Key Words|Index Terms|^Fig(?:ure|\.) \d|^Table \d|^Keywords")


def paper_parts(text):
    """A paper's plain text (pdftotext): [({"h": heading}, paragraph)], from its introduction (the abstract is in the
    item already) to its references. Running heads, page numbers, authors' addresses, licence notes, and the lines of
    tables and figures mostly go."""
    import collections
    lines = [l.strip() for l in text.replace("\x0c", "\n\n").split("\n")]
    lines = [re.sub(r"\b([A-Z]) ([A-Z]{3,}|[a-z]{4,})\b", r"\1\2", l) if len(l) < 60 and HEAD.match(l) else l for l in lines]   # small capitals: "C ONCLUSION"
    seen = collections.Counter(l for l in lines if l)
    out, where, buf = [], {}, []

    def close():
        nonlocal buf
        t = re.sub(r"(\w)- (?=[a-z])", r"\1", " ".join(buf))
        w = t.split()
        if len(w) >= 25 and not NOT_TEXT.search(t) and sum(x.isalpha() and len(x) > 1 for x in (y.strip(".,;:()[]") for y in w)) > .6 * len(w):
            out.append((dict(where), t))
        buf = []
    for l in lines:
        if not l or re.fullmatch(r"[\d\s.,%|+\-–()]+", l) or seen[l] > 3:
            if not l:
                close()
            continue
        if BACK.match(l) and len(out) > 3 and not re.match(r"appendix", l, re.I):
            break
        m = HEAD.match(l)
        if m and (m[1] or l.lower() in FRONT) and (not buf or buf[-1][-1] in ".!?:"):
            if m[1] is None or m[1].split(".")[0].isdigit() and int(m[1].split(".")[0]) <= 15:
                close()
                where = {"h": m[2].strip().capitalize() if m[2].isupper() else m[2].strip()}
                continue
        buf.append(l)
    close()
    for k, (w, _) in enumerate(out):      # what stands before the introduction: title, authors, abstract
        if (w.get("h") or "").lower().startswith("introduction"):
            return out[k:] if k < len(out) / 3 else out
    return [x for x in out if x[0].get("h") != "Abstract"] or out


def english(t):
    letters = [c for c in t[:4000] if c.isalpha()]
    return not letters or sum(c.isascii() for c in letters) / len(letters) > 0.8


# ---------------- which text an item has ----------------
def _read(p, mode="rt"):
    op = gzip.open if p.endswith(".gz") else open
    with op(p, mode, **({"encoding": "utf-8", "errors": "replace"} if "b" not in mode else {})) as f:
        return f.read()


def _file(*names):
    p = os.path.join(STORE, *names)
    return p if os.path.exists(p) else None


def linked_page(url):
    """The page a Hacker News story links to, where fetch_hn_text.py has it on disk."""
    p = url and paths.find(os.path.join("research", "hn-text", "raw", "pages", hashlib.sha1(url.encode()).hexdigest() + ".json.gz"))
    if p:
        d = json.loads(_read(p))
        parts = page_parts(d["html"]) if d.get("status") == 200 and d.get("html") else []
    else:
        p = url and _file("links", hashlib.sha1(url.encode()).hexdigest() + ".html")
        parts = page_parts(_read(p)) if p else []
    text = " ".join(t for _, t in parts)
    return parts if len(text.split()) >= 100 and english(text) else []


def arxiv_id(r):
    m = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", " ".join(str(r.get(k) or "") for k in ("url", "ext_url", "key")))
    m = m or re.search(r"(?:arxiv[:.]|10\.48550/arxiv\.)(\d{4}\.\d{4,5})", str(r.get("key") or r.get("url")), re.I)
    return m[1] if m else None


class Posts:
    """The whole posts of an area's feeds and saved pages, by address."""

    def __init__(self):
        self.by_url, self.pages = None, paths.raw("pages")

    def _load(self):
        import xml.etree.ElementTree as ET
        self.by_url = {}
        d = paths.raw("feeds")
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not f.endswith(".xml"):
                continue
            try:
                root = ET.parse(os.path.join(d, f)).getroot()
            except ET.ParseError:
                continue
            for e in root.iter():
                if e.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
                    continue
                link, best = "", ""
                for c in e:
                    tag = c.tag.rsplit("}", 1)[-1]
                    if tag == "link" and not link and (c.get("rel") in (None, "alternate")):
                        link = (c.get("href") or c.text or "").strip()
                    elif tag in ("encoded", "content", "description", "summary"):
                        t = "".join(c.itertext())
                        best = max(best, t, key=len)
                if link and len(best) > len(self.by_url.get(address(link), "")):
                    self.by_url[address(link)] = best

    def find(self, url):
        if self.by_url is None:
            self._load()
        h = self.by_url.get(address(url)) or ""
        parts = (page_parts(h) if re.search(r"<(p|li|h\d|blockquote)\b", h) else [({}, plain(h))]) if h else []
        f = os.path.join(self.pages, re.sub(r"[^\w.-]+", "_", url.split("//")[-1])[:120] + ".html")
        if os.path.exists(f):
            more = page_parts(_read(f))
            if sum(len(t) for _, t in more) > sum(len(t) for _, t in parts):
                parts = more
        return parts


def address(u):
    return re.sub(r"[#?].*$|/+$", "", re.sub(r"^https?://(www\.)?", "", u or "")).lower()


def plain(h):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", h)).split())


def long_text(r, posts=None):
    """(what it is, [(where, text)]) of one item, or (None, [])."""
    lens, key = r["lens"], str(r.get("key") or "")
    if key.startswith("yt:") and (f := _file("aie", key[3:] + ".md")):
        d = talk_page(_read(f))
        return ("transcript", d["transcript"]) if d["transcript"] else ("writeup", d["writeup"])
    if lens == "podcasts":
        if f := _file("feeds", re.sub(r"\W+", "_", key) + ".vtt"):
            return "transcript", vtt(_read(f))
        if r.get("source") == "Lenny's Podcast" and (f := _file("lenny", str(r.get("date")) + ".md")):
            return "transcript", lenny_page(_read(f))
        m = re.match(r"https://syntax\.fm/(\d+)$", r.get("url") or "")
        if m and (f := _file("syntax", m[1] + ".html")):
            return "transcript", syntax_page(_read(f))
    if lens in ("research", "papers"):
        a = arxiv_id(r)
        if a and (f := _file("papers", a + ".txt.gz")):
            return "paper", paper_parts(_read(f))
        return None, []
    if key.startswith("hn:"):
        return "page", linked_page(r.get("ext_url"))
    if lens == "posts" and posts:
        return "post", posts.find(r.get("url") or "")
    return None, []


def opens(r, what, where):
    """The address that opens at the passage, where the source has one."""
    u = r.get("url") or ""
    t = where.get("t")
    if what in ("transcript", "writeup") and t is not None:
        if "youtube.com/watch" in u:
            return f"{u}&t={t}s"
        if u.startswith("https://syntax.fm/"):
            return f"https://syntax.fm/show/{u.rsplit('/', 1)[1]}/x/transcript#t-{t}"
    return r.get("ext_url") or u if what == "page" else u


ENDS = re.compile(r"findings|results|discussion|implications|conclusion|limitations|future work|lessons|takeaways", re.I)


def chosen(what, cuts):
    """The passages an item keeps. Of a paper: how it begins, then passages spread over what it found and concludes (a
    paper is 40 passages; its method and its related work are the part a question is least about). Of anything else:
    its first ones."""
    most = MAX.get(what, 60)
    if what != "paper" or len(cuts) <= most:
        return cuts[:most]
    def spread(ks, n):
        return ks if len(ks) <= n else [ks[round(x * (len(ks) - 1) / max(1, n - 1))] for x in range(n)]
    late = [k for k in range(4, len(cuts)) if ENDS.search(cuts[k][0].get("h") or "")]
    keep = spread(late, most - 4)
    keep += spread([k for k in range(4, len(cuts)) if k not in late], most - 4 - len(keep)) if len(keep) < most - 4 else []
    return [cuts[k] for k in [0, 1, 2, 3] + sorted(keep)]


def passages(r, posts=None):
    what, parts = long_text(r, posts)
    for n, (where, text) in enumerate(chosen(what, cut(parts))):
        yield {"id": r["id"], "n": n, "from": what, **{k: where[k] for k in ("t", "h") if where.get(k) is not None},
               "url": opens(r, what, where), "text": text}


def items():
    return [json.loads(l) for l in open(paths.out("items.jsonl"), encoding="utf-8") if l.strip()]


def make():
    import collections
    os.makedirs(paths.out("work"), exist_ok=True)
    posts, n, works = Posts(), collections.Counter(), collections.Counter()
    out = paths.out("work", "passages.jsonl")
    with open(out + ".part", "w", encoding="utf-8") as f:
        for r in items():
            k = 0
            for p in passages(r, posts):
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
                k += 1
            if k:
                n[(r["lens"], p["from"])] += k
                works[(r["lens"], p["from"])] += 1
    os.replace(out + ".part", out)
    for k in n:
        print(f"passages: {k[0]}, {k[1]}: {n[k]} passages of {works[k]} works")
    print(f"passages: {sum(n.values())} -> {paths.rel(out)}")


# ---------------- vectors ----------------
PREFIX = {"cluster": "task: clustering | query: ", "doc": "title: {title} | text: "}
USE = "doc"      # the model's own prefix for a text that questions look for (docs/TEXT.md has the test of the two)
CACHE = os.path.join(STORE, "emb-cache")


def cached(kind):
    """{sha256 of what was embedded: (file, row)} of every passage embedded before, for any area."""
    d, out = os.path.join(CACHE, kind), {}
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.endswith(".json") and os.path.exists(os.path.join(d, f[:-5] + ".npy")):
            out.update((s, (os.path.join(d, f[:-5] + ".npy"), n)) for n, s in enumerate(json.load(open(os.path.join(d, f)))))
    return out


def rows_of(found, keys):
    """The vectors of `keys`, in order, from the cache files."""
    import collections
    import numpy as np
    X, by = None, collections.defaultdict(list)
    for k, s in enumerate(keys):
        by[found[s][0]].append((k, found[s][1]))
    for f, L in by.items():
        V = np.load(f)
        X = np.zeros((len(keys), V.shape[1]), dtype=np.float32) if X is None else X
        X[[k for k, _ in L]] = V[[n for _, n in L]]
    return X / np.linalg.norm(X, axis=1, keepdims=True)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def vectors(texts, kind=USE, lot=128, each=None):
    """Unit vectors of `texts` (already with their prefix), from the cache where it has them; the rest are made here,
    in lots each kept as soon as it is made, so a run that is cut goes on from there."""
    import time
    import numpy as np
    keys, found = [sha(t) for t in texts], cached(kind)
    todo = list({k: t for k, t in zip(keys, texts) if k not in found}.items())
    print(f"embed ({kind}): {len(texts)} texts, {len(todo)} to do", flush=True)
    if todo:
        import embed_rich
        m, t0, d = embed_rich.model(int(os.environ.get("THREADS", "5"))), time.time(), os.path.join(CACHE, kind)
        os.makedirs(d, exist_ok=True)
        for a in range(0, len(todo), lot):
            part = sorted(todo[a:a + lot], key=lambda x: len(x[1]))
            vecs = np.array(list(m.embed([t for _, t in part], batch_size=4)), dtype=np.float32)
            vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
            stem = os.path.join(d, sha("".join(k for k, _ in part))[:16])
            np.save(stem + ".npy", vecs.astype(np.float16))
            json.dump([k for k, _ in part], open(stem + ".json", "w"))
            found.update((k, (stem + ".npy", n)) for n, (k, _) in enumerate(part))
            if a // lot % 8 == 7:
                print(f"  {a + len(part)} of {len(todo)}, {(a + len(part)) / (time.time() - t0):.2f} a second", flush=True)
            if each and a // lot % 16 == 15:
                each(found)
    return rows_of(found, keys)


def ready(p, title):
    """What is embedded for one passage."""
    return PREFIX[USE].format(title=title) + p["text"]


def settled(own, said, weight=.5):
    """A vector for each of some works of one kind (rows): part its own (title and abstract), part the mean of its long
    text's passages (`said`). Long text of one kind leans one way as a whole, and left like that the works would find
    only each other; so the passages' means are first moved until the works as a group stand where they stood."""
    import numpy as np
    unit = lambda X: X / np.linalg.norm(X, axis=1, keepdims=True)
    return unit((1 - weight) * own + weight * unit(said - said.mean(0) + own.mean(0)))


def means(stem, ids):
    """{n: the mean of the passages of ids[n]} from a passages-gemma file pair."""
    import collections
    import numpy as np
    at, by = {i: n for n, i in enumerate(ids)}, collections.defaultdict(list)
    for k, i in enumerate(json.load(open(stem + ".ids.json"))):
        if (n := at.get(i.rsplit("#", 1)[0])) is not None:
            by[n].append(k)
    V = np.load(stem + ".npy", mmap_mode="r")
    out = {n: V[ks[0]:ks[-1] + 1].astype(np.float32).mean(0) for n, ks in by.items()}     # a work's passages lie together
    return {n: v / np.linalg.norm(v) for n, v in out.items()}


KINDS = ["transcript", "writeup", "post", "page", "paper"]     # in this order: what people say is nowhere else in the data
SPREAD = 8


def order(P):
    """The order passages are embedded in: what people say and write before linked pages and papers; and eight of each
    work first, spread over its length, so that every work can be found and placed early in a job of hours."""
    import collections
    per, rank = collections.Counter(p["id"] for p in P), {}
    for k, p in enumerate(P):
        n, of = p["n"], per[p["id"]]
        first = of <= SPREAD or n in {round(x * (of - 1) / (SPREAD - 1)) for x in range(SPREAD)}
        kind = KINDS.index(p["from"])
        rank[k] = (max(kind - 2, 0), not first, kind, -k if p["from"] == "paper" else k)     # the newest papers first
    return sorted(range(len(P)), key=rank.get)


def embed(upto=None):
    """The vectors of the area's passages. Cut at any point, it has kept what it made, and passages-gemma.npy holds the
    passages done so far; the next run goes on."""
    import numpy as np
    P = [json.loads(l) for l in open(paths.out("work", "passages.jsonl"), encoding="utf-8")]
    f, title = paths.out("work", "passages-gemma"), {r["id"]: r["title"] for r in items()}
    text = [ready(p, title[p["id"]]) for p in P]
    key = [sha(t) for t in text]

    def save(found):
        done = [p for p, k in zip(P, key) if k in found]
        X = rows_of(found, [k for k in key if k in found])
        np.save(f + ".part.npy", X.astype(np.float16))
        with open(f + ".ids.json.part", "w") as out:
            json.dump([f"{p['id']}#{p['n']}" for p in done], out)
        os.replace(f + ".ids.json.part", f + ".ids.json")
        os.replace(f + ".part.npy", f + ".npy")
        print(f"embed: {len(done)} of {len(P)} passages -> {paths.rel(f)}.npy", flush=True)
    if upto != 0:
        vectors([text[k] for k in order(P)[:upto]], each=save)
    save(cached(USE))


# ---------------- what items are placed by, and what is left to read ----------------
def kind_of(r):
    src = r["source_group"] if r["lens"] == "talks" else r["source_label"] if r["lens"] in ("podcasts", "papers") else r["lens"]
    return {"research": "Papers", "news": "Hacker News", "stories": "Hacker News", "yc": "YC companies", "posts": "Posts"}.get(src, src)


def placed_by(text, long=None):
    """Rows for docs/TEXT.md, one for each kind of item: how many; how many have their title alone (or a line under 120
    characters) to be embedded by; the median length of that text; how many have a long text too, and its median length.
    `text` is {item id: the text it is embedded by}, `long` {item id: characters in its passages}."""
    import collections
    import statistics
    by = collections.defaultdict(list)
    for r in items():
        t, title = text.get(r["id"], ""), " ".join(r["title"].split())
        by[(r["lens"], kind_of(r))].append((len(t), len(t) <= len(title) + 2 or len(t) < 120, (long or {}).get(r["id"], 0)))
    mid = lambda L: int(statistics.median(L)) if L else 0
    for (lens, src), L in sorted(by.items(), key=lambda x: (x[0][0], -len(x[1]))):
        yield lens, src, len(L), sum(a for _, a, _ in L), mid([n for n, _, _ in L]), sum(1 for x in L if x[2]), mid([x[2] for x in L if x[2]])


def stats():
    import collections
    f = paths.out("work", "text.jsonl")
    if os.path.exists(f):
        text = {t["id"]: t["text"] for t in (json.loads(l) for l in open(f, encoding="utf-8"))}
    else:
        import rich_text
        I = items()
        text = dict(zip([r["id"] for r in I], rich_text.shape(I, "full")))
    long, f = collections.Counter(), paths.out("work", "passages.jsonl")
    for p in (json.loads(l) for l in open(f, encoding="utf-8")) if os.path.exists(f) else []:
        long[p["id"]] += len(p["text"])
    print("| kind | from | items | by the title alone | median characters | with a long text | its median |\n| --- | --- | ---: | ---: | ---: | ---: | ---: |")
    for row in placed_by(text, long):
        print("| " + " | ".join(f"{x:,}" if isinstance(x, int) else x for x in row) + " |")


def missing():
    """The talks and episodes with no transcript here, tab separated: source, title, address."""
    for r in items():
        if r["lens"] in ("talks", "podcasts") and not long_text(r)[1]:
            print("\t".join((r["source"], r["title"], r["url"])))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "embed":
        embed(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    elif cmd in ("make", "stats", "missing"):
        {"make": make, "stats": stats, "missing": missing}[cmd]()
    else:
        sys.exit(__doc__)
