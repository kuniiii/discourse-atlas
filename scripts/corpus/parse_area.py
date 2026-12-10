"""Reading the raw answers a generic area's fetch stage keeps (fetch_area.py). No network here: tests run on fixtures.

Each function takes what a service sent and gives plain rows; adapters.py turns the rows into records.
"""
import datetime, hashlib, html, re
import xml.etree.ElementTree as ET

TAG = re.compile(r"<(script|style)\b.*?</\1>|<[^>]+>", re.S | re.I)


def plain(s):
    """Text from HTML or XML: tags and entities gone, spaces closed up."""
    s = html.unescape(TAG.sub(" ", str(s or "")))
    if "<" in s and ">" in s:   # text that was escaped twice
        s = html.unescape(TAG.sub(" ", s))
    return re.sub(r"\s+", " ", s).strip()


# ---------------- Hacker News (Algolia) ----------------
HN_TAIL = re.compile(r"\s*\[(pdf|video|audio|flagged|dead|pdf, video)\]\s*$", re.I)


def hn_title(t):
    """A story's title as it is shown, without a "[pdf]" at its end. A title may name an HTML tag, so tags stay."""
    return re.sub(r"\s+", " ", HN_TAIL.sub("", html.unescape(str(t)))).strip()


def hn_rows(answer):
    """Rows from one Algolia answer, or from one of v1's monthly files ({"stories": [...]})."""
    out = []
    for h in answer.get("hits") or answer.get("stories") or []:
        if not h.get("title") or not h.get("created_at"):
            continue
        out.append({"id": str(h["objectID"]), "title": hn_title(h["title"]), "date": h["created_at"][:10],
                    "url": f"https://news.ycombinator.com/item?id={h['objectID']}", "ext_url": h.get("url"),
                    "signal": h.get("points"), "text": plain(h.get("story_text"))})
    return out


# ---------------- LaTeX in a title ----------------
GREEK = dict(zip("alpha beta gamma delta epsilon varepsilon zeta eta theta lambda mu nu pi rho sigma tau phi varphi chi psi omega ell infty "
                 "nabla times circ to rightarrow leq geq approx sim cdot pm Delta Gamma Lambda Omega Phi Psi Sigma Theta partial infinity".split(),
                 "α β γ δ ε ε ζ η θ λ μ ν π ρ σ τ φ φ χ ψ ω ℓ ∞ ∇ × ° → → ≤ ≥ ≈ ~ · ± Δ Γ Λ Ω Φ Ψ Σ Θ ∂ ∞".split()))
UP, DOWN = str.maketrans("0123456789+-n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ"), str.maketrans("0123456789+-", "₀₁₂₃₄₅₆₇₈₉₊₋")
ACCENT = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303"}


def unlatex(t):
    """A title's LaTeX as plain characters: "D$^2$GS" is D²GS, "$\\texttt{G1}$" is G1, "$\\mu$P" is μP."""
    if "\\" not in t and "$" not in t and "{" not in t:
        return t
    import unicodedata
    t = re.sub(r"\\\\|\\[,;!: ]", " ", t)
    t = re.sub(r"\^\{?\\circ\}?", "°", t)
    t = re.sub(r"\\([A-Za-z]+)", lambda m: GREEK.get(m.group(1)) or (m.group(1) if m.group(1) in ("log", "exp", "min", "max") else f"\\{m.group(1)}"), t)
    t = re.sub(r"\\[()\[\]]|(?<!\\)\$", "", t).replace("\\$", "$").replace("\\%", "%").replace("\\&", "&")
    t = re.sub(r"\\([\"'`^~])\{?(\w)\}?", lambda m: unicodedata.normalize("NFC", m.group(2) + ACCENT[m.group(1)]), t)
    for _ in range(4):   # commands from the inside out
        t = re.sub(r"\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"\1/\2", t)
        t = re.sub(r"\\sqrt\s*\{([^{}]*)\}", r"√\1", t)
        t = re.sub(r"\\(?!frac|sqrt)[A-Za-z]+\s*\{([^{}]*)\}", r"\1", t)
        t = re.sub(r"\^(?:\{([0-9+\-n]+)\}|([0-9]))", lambda m: (m.group(1) or m.group(2)).translate(UP), t)
        t = re.sub(r"_(?:\{([0-9+\-]+)\}|([0-9]))", lambda m: (m.group(1) or m.group(2)).translate(DOWN), t)
        t = re.sub(r"([\^_])\{([^{}]*)\}", lambda m: m.group(1) + (m.group(2) if len(m.group(2)) < 2 else f"({m.group(2)})"), t)
    t = re.sub(r"\\[A-Za-z]+\s*", "", t)
    return re.sub(r"\s+", " ", t.replace("{", "").replace("}", "").replace("_∞", "∞")).strip()


# ---------------- proceedings: a page that lists papers, a page per paper ----------------
def title_key(t):
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def paper_links(page, papers):
    """The papers a list page links to: [{id, href, title}], each title once. `papers` is a regular expression for a
    paper's address; its first group is the paper's id."""
    out, seen = [], set()
    for href, inner in re.findall(r'<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
        m, title = re.search(papers, html.unescape(href)), unlatex(plain(inner))
        k = title_key(title)
        if m and k and k not in seen:
            seen.add(k)
            out.append({"id": m.group(1), "href": html.unescape(href), "title": title})
    return out


def page_abstract(page, cls):
    """The abstract on a paper's page: what the element of class `cls` holds, up to the end of the block it is in."""
    m = re.search(r'<\w+\b[^>]*class="(?:[^"]*\s)?' + re.escape(cls) + r'(?:\s[^"]*)?"[^>]*>(.*?)</(?:div|section)>', page, re.S)
    return plain(m.group(1)) if m else ""


def draw(ids, n, seed):
    """n of the ids, at random but always the same ones for a seed: those whose seeded hashes come first. One more paper
    on the list changes at most one of the draw."""
    return sorted(sorted(ids, key=lambda i: hashlib.sha256(f"{seed}|{i}".encode()).hexdigest())[:n])


# ---------------- PMLR: a volume's public repository, one post per paper ----------------
def pmlr_rows(tar_bytes, volume):
    """Rows from a PMLR volume's repository (a .tar.gz): the front matter of each of its _posts."""
    import io, tarfile
    import yaml
    load = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    out, seen = [], set()
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as t:
        posts = sorted((m for m in t.getmembers() if m.isfile() and re.search(r"/_posts/[^/]+\.md$", m.name)), key=lambda m: m.name)
        for m in posts:
            parts = re.split(r"^---[ \t]*$", t.extractfile(m).read().decode("utf-8", "replace"), maxsplit=2, flags=re.M)
            r = yaml.load(parts[1], Loader=load) if len(parts) > 2 else None
            if not isinstance(r, dict) or not r.get("id") or not r.get("title"):
                continue
            title = unlatex(plain(r["title"]))
            if title_key(title) in seen:
                continue
            seen.add(title_key(title))
            out.append({"id": str(r["id"]), "title": title, "text": plain(r.get("abstract")),
                        "url": f"https://proceedings.mlr.press/{volume}/{r['id']}.html"})
    return out


# ---------------- journals (Crossref) ----------------
ABSTRACT_HEAD = re.compile(r"<jats:title>.*?</jats:title>", re.S)
HEADING = re.compile(r"^(abstract|summary)\b[:.\s]*", re.I)


SMALL = set("a an and as at by for from in into nor of on or the to via vs with".split())
KEEP_CAPS = set("US UK EU UN USA NYC LA AI BRT COVID-19 COVID LGBTQ HIV GIS UAE SUV II III IV".split())


def tidy_title(t):
    """A journal's title as a reader would write it: no spaces before a colon or inside quotes, and a part set in
    capitals ("VOID URBANISM : Unbuilt New Cities") in title case."""
    t = re.sub(r"\s*\u2010\s*", "-", t)
    t = re.sub(r"\s+([:,;.?!\u2019\u201d)])", r"\1", re.sub(r"([\u2018\u201c(])\s+", r"\1", t))
    out = []
    for part in re.split(r"(?<=[:?.])\s", t):
        words, caps = part.split(), [w for w in part.split() if len(re.sub(r"[^\w]", "", w)) > 2]
        if len(words) > 1 and caps and sum(w == w.upper() and w != w.lower() for w in caps) >= 0.8 * len(caps):
            words = [w if re.sub(r"[^\w-]", "", w) in KEEP_CAPS else
                     w.lower() if n and w.lower() in SMALL else
                     re.sub(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?", lambda m: m.group(0).capitalize(), w) for n, w in enumerate(words)]
            part = " ".join(words)
        out.append(part)
    return " ".join(out)


def crossref_date(r):
    """The earliest date a paper came out, as YYYY-MM-DD or YYYY-MM; the day its record was made when only a year is said."""
    said = []
    for k in ("published-online", "published-print", "published", "issued"):
        d = ((r.get(k) or {}).get("date-parts") or [[None]])[0]
        if len(d) >= 2 and d[0] and d[1]:
            said.append("-".join([f"{d[0]:04d}"] + [f"{x:02d}" for x in d[1:3]]))
    made = str((r.get("created") or {}).get("date-time") or "")[:10]
    return min(said) if said else made or None


def crossref_rows(answer):
    out = []
    for r in (answer.get("message") or {}).get("items") or []:
        text = HEADING.sub("", plain(ABSTRACT_HEAD.sub(" ", r.get("abstract") or "")))
        out.append({"id": r["DOI"].lower(), "title": tidy_title(plain(" ".join(r.get("title") or []))), "date": crossref_date(r),
                    "url": "https://doi.org/" + r["DOI"], "text": text, "signal": r.get("is-referenced-by-count"), "issn": r.get("ISSN") or []})
    return out


# ---------------- feeds (RSS 2.0 and Atom) ----------------
def _tag(e):
    return e.tag.rsplit("}", 1)[-1]


def feed_date(s):
    """YYYY-MM-DD from an RSS (RFC 822) or Atom (ISO) date, or None."""
    from email.utils import parsedate_to_datetime
    s = (s or "").strip()
    m = re.match(r"\d{4}-\d{2}-\d{2}", s)
    if m:
        return m.group(0)
    try:
        return parsedate_to_datetime(s).date().isoformat()
    except (TypeError, ValueError):
        pass
    m = re.search(r"(\d{1,2}) (\w{3})\w* (\d{4})", s)
    try:
        return datetime.datetime.strptime(" ".join(m.groups()), "%d %b %Y").date().isoformat() if m else None
    except ValueError:
        return None


def feed_rows(xml):
    """One row per entry: id, title, date, url, text (the entry's summary, or the start of its body)."""
    if isinstance(xml, bytes):
        xml = xml.lstrip()
    root = ET.fromstring(xml)
    out = []
    for e in (x for x in root.iter() if _tag(x) in ("item", "entry")):
        got = {}
        for c in e:
            t = _tag(c)
            if t == "link":
                if c.get("rel", "alternate") == "alternate":
                    got.setdefault("link", (c.get("href") or c.text or "").strip())
            elif t in ("title", "pubDate", "published", "updated", "date", "description", "summary", "encoded", "content", "guid", "id"):
                got.setdefault(t, (c.text or "").strip())
        url = got.get("link") or (got.get("guid") if str(got.get("guid")).startswith("http") else None)
        short, body = plain(got.get("description") or got.get("summary")), plain(got.get("encoded") or got.get("content"))
        text = re.sub(r"(The post .{3,200}? appeared first on .{2,80}|Continue reading|Read more|\[\u2026\]|\[\.\.\.\])\W*$", "",
                      short if len(short) >= 200 or not body else body).strip()
        out.append({"id": got.get("guid") or got.get("id") or url, "title": plain(got.get("title")), "url": url,
                    "date": feed_date(got.get("pubDate") or got.get("published") or got.get("date") or got.get("updated")),
                    "text": text})
    return out
