"""Which work on a map points to which other work on it (graph.py's third part): a list of [from, to, kind].

  cites   a paper cites a paper: Semantic Scholar's reference lists (graph_fetch.py keeps them in raw/s2-refs/)
  links   a story's address is the other work's; a story's own words or first comments give the other's address; a post's
          page links to it (the feeds and pages under raw/ are read again for the links their text has lost)
  about   a story about a company on the map: it links to the company's own site, or its title names it with its batch
  same    two records of one work: a paper and its preprint; a talk, an episode and a paper with one title; two stories
          of one address

A work never points to itself, and two records of one work count once for what they cite.
"""
import collections, glob, gzip, html, json, os, re

import graph_fetch

HREF = re.compile(r"""href=["']?([^"'\s>]+)""", re.I)
URL = re.compile(r"https?://[^\s<>\"'\])]+")
# addresses many people share: the domain says nothing about whose page it is
SHARED = {"github.com", "apps.apple.com", "play.google.com", "youtube.com", "twitter.com", "x.com", "linkedin.com", "notion.site", "substack.com", "medium.com",
          "google.com", "docs.google.com", "huggingface.co", "arxiv.org", "doi.org", "chromewebstore.google.com", "testflight.apple.com", "t.me", "discord.gg", "vercel.app"}
QUERY_KEPT = {"youtube.com": "v", "news.ycombinator.com": "id"}


def address(u):
    """One spelling for one address, or None for one that says too little."""
    u = html.unescape((u or "").strip())
    cut = u.endswith(("...", "\u2026"))
    u = u.rstrip(".,;:\u2026")
    m = re.match(r"(?:https?:)?//([^/?#]+)([^?#]*)(?:\?([^#]*))?", u, re.I)
    if not m or cut:
        return None
    host, path, query = re.sub(r"^(www|m|mobile|old)\.", "", m.group(1).lower()), m.group(2), m.group(3) or ""
    if host == "youtu.be" and len(path) > 5:
        host, path, query = "youtube.com", "/watch", "v=" + path[1:]
    a = re.match(r"/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", path)
    if host in ("arxiv.org", "export.arxiv.org", "ar5iv.org", "alphaxiv.org") and a:
        return "arxiv.org/abs/" + a.group(1)
    if host in ("doi.org", "dx.doi.org"):
        return "doi.org" + path.lower()
    d = re.match(r"/doi/(?:abs/|full/|pdf/|fullHtml/)*(10\.\d{4,}/[^/]+)", path)
    if host == "dl.acm.org" and d:
        return "doi.org/" + d.group(1).lower()
    if host == "openreview.net":
        q = re.search(r"\bid=([\w-]+)", query)
        return "openreview.net/" + q.group(1) if q else None
    path = re.sub(r"/(?:index)?$", "", re.sub(r"\.html?$", "", path))
    keep = QUERY_KEPT.get(host)
    if keep:
        q = re.search(rf"\b{keep}=([\w-]+)", query)
        return f"{host}/?{keep}={q.group(1)}" if q else None
    return host + path.lower() if path else host


def domain(u):
    m = re.match(r"https?://([^/?#:]+)", (u or "").lower())
    return re.sub(r"^www\.", "", m.group(1)) if m else None


def _batches(folder):
    for f in sorted(glob.glob(os.path.join(folder, "refs-*.ids.json"))):
        data = f[:-len(".ids.json")] + ".json.gz"
        if os.path.exists(data):
            yield from zip(json.load(open(f)), json.load(gzip.open(data)))


def cites(items, folder):
    """(edges, {item id: more addresses}) from the kept answers of graph_fetch.py."""
    asked = os.path.join(folder, "asked.json")
    want, have = json.load(open(asked)) if os.path.exists(asked) else {}, {r["id"] for r in items}
    by_paper, by_name, more = {}, {}, collections.defaultdict(list)
    for r in items:
        for p in graph_fetch.paper_ids(r):
            by_name[p.lower()] = r["id"]
        k = graph_fetch.title_key(r["title"])
        if len(k) >= 24 and r["lens"] in ("research", "papers"):
            by_name.setdefault("title:" + k, r["id"])
    rows = [(i, d) for a, d in _batches(folder) if d and (i := want.get(a) or by_name.get(a.lower())) in have]
    for i, d in rows:
        by_paper.setdefault(d.get("paperId"), i)
        x = d.get("externalIds") or {}
        if x.get("ArXiv"):
            more[i].append("https://arxiv.org/abs/" + x["ArXiv"])
            by_name.setdefault("arxiv:" + x["ArXiv"].lower(), i)
        if x.get("DOI"):
            more[i].append("https://doi.org/" + x["DOI"])
            by_name.setdefault("doi:" + x["DOI"].lower(), i)
    out = []
    for i, d in rows:
        for ref in d.get("references") or []:
            x = ref.get("externalIds") or {}
            to = by_paper.get(ref.get("paperId")) if ref.get("paperId") else None
            to = to or (by_name.get("doi:" + x["DOI"].lower()) if x.get("DOI") else None) or (by_name.get("arxiv:" + x["ArXiv"].lower()) if x.get("ArXiv") else None)
            to = to or by_name.get("title:" + graph_fetch.title_key(ref.get("title") or ""))
            if to and to != i:
                out.append((i, to, "cites"))
    for f in sorted(glob.glob(os.path.join(folder, "crossref-*.json.gz"))):
        for d in json.load(gzip.open(f))["message"]["items"]:
            i = by_name.get("doi:" + d["DOI"].lower())
            for ref in d.get("reference") or [] if i else []:
                said = ref.get("unstructured") or ""
                x = re.search(r"arxiv[:./ ]*(?:org/)?(?:abs/|pdf/)?(\d{4}\.\d{4,5})", said + " " + (ref.get("DOI") or ""), re.I)
                to = (by_name.get("doi:" + ref["DOI"].lower()) if ref.get("DOI") else None) or (by_name.get("arxiv:" + x.group(1)) if x else None)
                to = to or by_name.get("title:" + graph_fetch.title_key(ref.get("article-title") or ""))
                if not to and said:
                    to = next((by_name[t] for t in (("title:" + graph_fetch.title_key(x)) for x in re.split(r"[.?!] ", said)) if len(t) > 30 and t in by_name), None)
                if to and to != i:
                    out.append((i, to, "cites"))
    # OpenAlex: each paper's own number, then the numbers it cites
    rows, number = [], {}
    for f in sorted(glob.glob(os.path.join(folder, "openalex-*.json.gz"))):
        for d in json.load(gzip.open(f)):
            doi = (d.get("doi") or "").lower().replace("https://doi.org/", "")
            x = re.match(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})", doi)
            i = by_name.get("doi:" + doi) or (by_name.get("arxiv:" + x.group(1)) if x else None) or by_name.get("title:" + graph_fetch.title_key(d.get("title") or ""))
            if i:
                number[d["id"]] = i
                rows.append((i, d.get("referenced_works") or []))
    out += [(i, number[w], "cites") for i, works in rows for w in works if w in number and number[w] != i]
    return out, more


def feed_links(raw):
    """{address of a post: the links in it}, from the feeds and pages kept under raw/."""
    out = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(raw, "feeds", "*.xml"))):
        t = open(f, encoding="utf-8", errors="replace").read()
        for part in re.split(r"<(?:item|entry)\b", t)[1:]:
            m = re.search(r"<link>\s*(?:<!\[CDATA\[)?\s*(https?://[^<\s\]]+)", part) or re.search(r"""<link[^>]*href=["'](https?://[^"']+)""", part)
            if m:
                body = html.unescape(part)
                out[address(m.group(1))] += HREF.findall(body) + URL.findall(body)
    for f in sorted(glob.glob(os.path.join(raw, "pages", "*.html"))):
        out["file:" + os.path.basename(f)] = HREF.findall(open(f, encoding="utf-8", errors="replace").read())
    return out


def page_file(u):
    """The name collect.py kept a page under: its address with every odd character as _."""
    return "file:" + re.sub(r"[^\w.-]+", "_", (u or "").split("//")[-1])[:120] + ".html"


def links(items, texts, raw, more):
    """`texts`: {item id: its own words and first comments, with addresses}; `more`: further addresses of an item."""
    at = {}
    for r in items:
        for u in [r.get("url"), r.get("preprint_url"), *more.get(r["id"], [])]:
            a = address(u)
            if a and ("/" in a):
                at.setdefault(a, r["id"])
    twice, out = collections.defaultdict(list), []
    feeds = feed_links(raw) if raw and os.path.isdir(raw) else {}
    for r in items:
        i, own = r["id"], address(r.get("ext_url"))
        if own and r["lens"] not in ("yc", "podcasts"):
            if own in at and at[own] != i:
                out.append((i, at[own], "links"))
            elif "/" in own:
                twice[own].append(i)
        found = URL.findall(texts.get(i, "")) + feeds.get(address(r.get("url")), []) + feeds.get(page_file(r.get("url")), [])
        base = re.match(r"https?://[^/]+", r.get("url") or "")
        for u in found:
            if u.startswith("/") and not u.startswith("//") and base:
                u = base.group(0) + u
            to = at.get(address(u))
            if to and to != i:
                out.append((i, to, "links"))
    # a page of one site that more than six others of it link to is in the site's menu or at the foot of its pages
    site = {r["id"]: domain(r.get("url")) for r in items}
    inside = collections.Counter(b for a, b in {(a, b) for a, b, _ in out} if site[a] == site[b])
    out = [e for e in out if site[e[0]] != site[e[1]] or inside[e[1]] <= 6 or site[e[0]] == "news.ycombinator.com"]
    for own, ids in twice.items():
        out += [(b, ids[0], "same") for b in ids[1:]] if len(ids) < 4 else []     # more: a page whose content changes
    return out


def companies(items):
    yc = [r for r in items if r["lens"] == "yc"]
    if not yc:
        return []
    site, name = collections.defaultdict(set), collections.defaultdict(set)
    for r in yc:
        d = domain(r.get("ext_url"))
        if d and d not in SHARED and "/" not in (address(r["ext_url"]) or "/"):
            site[d].add(r["id"])
        name[re.sub(r"\W+", "", r["title"].lower())].add((r["id"], r.get("source_label", "").split()[-1]))
    out = []
    for r in items:
        if r["lens"] not in ("news", "stories"):
            continue
        own = domain(r.get("ext_url")) or ""
        for d in (own, own.split(".", 1)[-1] if own.count(".") > 1 else ""):
            if len(site.get(d, ())) == 1:
                out.append((r["id"], next(iter(site[d])), "about"))
        m = re.match(r"(?:Launch HN: )(.+?) \(YC (\w\d\d)\)", r["title"])
        for i, batch in name.get(re.sub(r"\W+", "", m.group(1).lower()), ()) if m else ():
            if batch == m.group(2):
                out.append((r["id"], i, "about"))
    return out


def same(items):
    out, have = [], {r["id"] for r in items}
    for r in items:
        if r.get("twin_of") in have:
            out.append((r["id"], r["twin_of"], "same"))
    by = collections.defaultdict(list)
    for r in items:
        t = re.sub(r"\s*[|:–—-]\s*(?:[A-Z][\w.'-]+ ){1,3}[A-Z][\w.'-]+,? .{0,40}$", "", r["title"]) if r["lens"] == "talks" else r["title"]
        k = graph_fetch.title_key(t)
        if len(k) >= 20:
            by[k].append(r)
    for rows in by.values():
        first = min(rows, key=lambda r: (r["date"], r["id"]))
        out += [(r["id"], first["id"], "same") for r in rows if r["lens"] != first["lens"]]
    return out


def all_refs(items, texts, raw, s2):
    """Every reference of a map, once each: what is the same work never also links to or cites itself."""
    c, more = cites(items, s2) if s2 else ([], {})
    sames = same(items)
    link = links(items, texts, raw, more)
    sames += [e for e in link if e[2] == "same"]
    alike = {frozenset(e[:2]) for e in sames}
    rank = {"same": 0, "about": 1, "cites": 2, "links": 3}
    best = {}
    for e in sames + companies(items) + c + [x for x in link if x[2] == "links"]:
        k = (e[0], e[1])
        if e[0] == e[1] or (frozenset(k) in alike and e[2] != "same"):
            continue
        if k not in best or rank[e[2]] < rank[best[k]]:
            best[k] = e[2]
    for a, b in [k for k, v in best.items() if v == "same" and (k[1], k[0]) in best and k[0] > k[1]]:
        del best[(a, b)]
    twin = {a: b for (a, b), v in best.items() if v == "same"}
    return sorted([a, b, v] for (a, b), v in best.items()
                  if v != "cites" or not (best.get((twin.get(a), b)) == "cites" or best.get((a, twin.get(b))) == "cites"))
