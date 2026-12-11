"""Which papers the papers of a map cite, from Crossref, OpenAlex and Semantic Scholar (graph_refs.py reads what this keeps).

  .venv/bin/python -I scripts/corpus/graph_fetch.py --area NAME [--items FILE] [--out DIR] [--only crossref|openalex|s2]

Crossref: the reference lists that publishers deposit, for every paper with a DOI, 40 papers a call. Semantic Scholar:
asks the batch endpoint for 100 papers at a time by DOI or arXiv number. A paper of a conference whose own pages give
neither (area.yaml source kinds proceedings and pmlr) is looked up first in the bulk search, one venue and year at a
time, and matched by its title. Every answer is kept in DIR (raw/s2-refs/ in the area's output folder) and never asked
for twice. Needs the polite limiter (DAP_POLITE, or ~/dotclaude/skills/polite-fetch/scripts)."""
import argparse, gzip, hashlib, json, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser(os.environ.get("DAP_POLITE", "~/dotclaude/skills/polite-fetch/scripts")))
import paths  # noqa: E402

AGENT = "discourse-atlas/0.5 (area fetch)"
API = "https://api.semanticscholar.org/graph/v1/paper/"
VENUES = {"NeurIPS": "Neural Information Processing Systems", "ICLR": "International Conference on Learning Representations",
          "ICML": "International Conference on Machine Learning"}


def title_key(t):
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"\$[^$]*\$|\\[a-z]+", "", t.lower()))


def paper_ids(r):
    """The addresses of one work as Semantic Scholar takes them."""
    out = []
    for u in (r.get("url"), r.get("preprint_url"), r.get("key")):
        m = re.search(r"(?:doi\.org/|^doi:)(10\.\d{4,}/\S+)", u or "")
        if m:
            out.append("DOI:" + m.group(1))
        m = re.search(r"arxiv(?:\.org/(?:abs|pdf|html)/|:|-)(\d{4}\.\d{4,5})", u or "", re.I)
        if m:
            out.append("ARXIV:" + m.group(1))
    return list(dict.fromkeys(out))


def ask(polite, url, name, out, body=None):
    f = os.path.join(out, name + ".json.gz")
    if os.path.exists(f):
        return json.load(gzip.open(f))
    data = json.dumps(body).encode() if body is not None else None
    got = polite.get(url, AGENT, headers={"Content-Type": "application/json"} if data else None, data=data)
    json.loads(got)
    with gzip.open(f + ".part", "wb") as g:
        g.write(got)
    os.replace(f + ".part", f)
    return json.loads(got)


def crossref(polite, items, out):
    dois = sorted({p[4:].lower() for r in items for p in paper_ids(r) if p.startswith("DOI:") and "," not in p})
    n = refs = 0
    for k in range(0, len(dois), 40):
        part = dois[k:k + 40]
        h = hashlib.sha256("\n".join(part).encode()).hexdigest()[:12]
        d = ask(polite, "https://api.crossref.org/works?rows=40&select=DOI,reference&filter=" + ",".join("doi:" + urllib.parse.quote(x, safe="/().") for x in part), f"crossref-{h}", out)
        got = d["message"]["items"]
        n, refs = n + sum(1 for x in got if x.get("reference")), refs + sum(len(x.get("reference") or []) for x in got)
    print(f"crossref: {n} of {len(dois)} papers have a reference list, {refs} references", flush=True)


def openalex(polite, items, out):
    """The works OpenAlex knows of the map's papers, with the works each cites, 50 papers a call. The key is read from
    OPENALEX_API_KEY or ~/.config/openalex/env and sent as a header, so it is in no address, cache name or log."""
    key, f = os.environ.get("OPENALEX_API_KEY"), os.path.expanduser("~/.config/openalex/env")
    if not key and os.path.exists(f):
        key = dict(l.strip().split("=", 1) for l in open(f) if "=" in l).get("OPENALEX_API_KEY")
    if not key:
        return print("openalex: no key (OPENALEX_API_KEY), left out")
    dois = sorted({p[4:].lower() if p.startswith("DOI:") else "10.48550/arxiv." + p[6:] for r in items for p in paper_ids(r) if not re.search(r"[,|]", p)})
    n = refs = 0
    for k in range(0, len(dois), 50):
        part = dois[k:k + 50]
        f = os.path.join(out, "openalex-" + hashlib.sha256("\n".join(part).encode()).hexdigest()[:12] + ".json.gz")
        if not os.path.exists(f):
            url = "https://api.openalex.org/works?per-page=100&select=id,doi,title,ids,referenced_works&filter=doi:" + urllib.parse.quote("|".join(part), safe="/().|")
            got = json.loads(polite.get(url, AGENT, headers={"Authorization": "Bearer " + key}))["results"]
            with gzip.open(f + ".part", "wt") as g:
                json.dump(got, g)
            os.replace(f + ".part", f)
        got = json.load(gzip.open(f))
        n, refs = n + len(got), refs + sum(len(x.get("referenced_works") or []) for x in got)
        if k % 1000 == 0:
            print(f"  openalex {k + len(part)} of {len(dois)}: {n} known, {refs} references", flush=True)
    print(f"openalex: {n} of {len(dois)} papers known, {refs} references", flush=True)


def openalex_titles(polite, items, out):
    """The same for papers known by their title alone (a conference's list): 20 titles a call, and only a work whose title is
    the paper's own is kept."""
    key, f = os.environ.get("OPENALEX_API_KEY"), os.path.expanduser("~/.config/openalex/env")
    if not key and os.path.exists(f):
        key = dict(l.strip().split("=", 1) for l in open(f) if "=" in l).get("OPENALEX_API_KEY")
    rows = sorted((title_key(r["title"]), r["title"]) for r in items if r["lens"] in ("research", "papers") and not paper_ids(r) and len(title_key(r["title"])) >= 24)
    if not key or not rows:
        return
    n = refs = 0
    for k in range(0, len(rows), 20):
        part = rows[k:k + 20]
        f = os.path.join(out, "openalex-t" + hashlib.sha256("\n".join(x for x, _ in part).encode()).hexdigest()[:12] + ".json.gz")
        if not os.path.exists(f):
            ask = "|".join('"' + re.sub(r"[^\w\s-]", " ", t).strip() + '"' for _, t in part)
            url = "https://api.openalex.org/works?per-page=100&select=id,doi,title,ids,referenced_works&filter=title.search:" + urllib.parse.quote(ask, safe='|"')
            want = {x for x, _ in part}
            got = [w for w in json.loads(polite.get(url, AGENT, headers={"Authorization": "Bearer " + key}))["results"] if title_key(w.get("title") or "") in want]
            with gzip.open(f + ".part", "wt") as g:
                json.dump(got, g)
            os.replace(f + ".part", f)
        got = json.load(gzip.open(f))
        n, refs = n + len({title_key(w["title"]) for w in got}), refs + sum(len(x.get("referenced_works") or []) for x in got)
        if k % 1000 == 0:
            print(f"  openalex, by title, {k + len(part)} of {len(rows)}: {n} known, {refs} references", flush=True)
    print(f"openalex: {n} of {len(rows)} papers known by title, {refs} references", flush=True)


def cited(polite, out, least=3):
    """What the works are that `least` or more of the map's papers cite (title, year, address; no authors): after openalex."""
    import collections, glob
    key = dict(l.strip().split("=", 1) for l in open(os.path.expanduser("~/.config/openalex/env")) if "=" in l)["OPENALEX_API_KEY"] \
        if not os.environ.get("OPENALEX_API_KEY") else os.environ["OPENALEX_API_KEY"]
    n = collections.Counter(w for f in glob.glob(os.path.join(out, "openalex-*.json.gz")) for d in json.load(gzip.open(f)) for w in set(d.get("referenced_works") or []))
    have = {d["id"] for f in glob.glob(os.path.join(out, "cited-*.json.gz")) for d in json.load(gzip.open(f))}
    want = sorted(w for w, k in n.items() if k >= least and w not in have)
    print(f"cited: {len(want)} works to look up, {len(have)} kept", flush=True)
    for k in range(0, len(want), 50):
        part = [w.rsplit("/", 1)[1] for w in want[k:k + 50]]
        f = os.path.join(out, "cited-" + hashlib.sha256("\n".join(part).encode()).hexdigest()[:12] + ".json.gz")
        url = "https://api.openalex.org/works?per-page=100&select=id,doi,title,publication_year,type&filter=ids.openalex:" + "|".join(part)
        got = json.loads(polite.get(url, AGENT, headers={"Authorization": "Bearer " + key}))["results"]
        with gzip.open(f + ".part", "wt") as g:
            json.dump(got, g)
        os.replace(f + ".part", f)
        if k % 2500 == 0:
            print(f"  {k + len(part)} of {len(want)}", flush=True)


def with_list(out):
    """The papers whose reference list Crossref gave, as Semantic Scholar names them."""
    got = set()
    for f in os.listdir(out):
        if f.startswith("crossref-"):
            got |= {"doi:" + x["DOI"].lower() for x in json.load(gzip.open(os.path.join(out, f)))["message"]["items"] if x.get("reference")}
    return got


def main():
    import polite
    a = argparse.ArgumentParser()
    a.add_argument("--items", default=paths.out("items.jsonl"))
    a.add_argument("--out", default=paths.raw("s2-refs"))
    a.add_argument("--only", choices=["crossref", "s2", "openalex", "cited"])
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    items = [json.loads(l) for l in open(a.items)]
    if a.only in (None, "crossref"):
        crossref(polite, items, a.out)
    if a.only in (None, "openalex"):
        openalex(polite, items, a.out)
        openalex_titles(polite, items, a.out)
    if a.only == "cited":
        cited(polite, a.out)
    if a.only in ("crossref", "openalex", "cited"):
        return
    want, known = {}, with_list(a.out)                  # what to ask by -> the work's id
    for r in items:
        if r.get("twin_of") or any(p.lower() in known for p in paper_ids(r)):
            continue                                    # a preprint of a paper that is here, or one whose list Crossref has
        for p in paper_ids(r)[:1]:
            want.setdefault(p, r["id"])
    by_venue = {}
    for r in items:
        m = re.fullmatch(r"(NeurIPS|ICLR|ICML) (20\d\d)", r.get("source_label") or "")
        if m and not paper_ids(r):
            by_venue.setdefault(m.groups(), {})[title_key(r["title"])] = r["id"]
    for (venue, year), titles in sorted(by_venue.items()):
        token, n, found = "", 0, 0
        while n < 15:
            url = API + f"search/bulk?query=&venue={VENUES[venue].replace(' ', '%20')}&year={year}&fields=title,externalIds" + (f"&token={token}" if token else "")
            d = ask(polite, url, f"bulk-{venue}-{year}-{n:02d}", a.out)
            for p in d.get("data") or []:
                i = titles.get(title_key(p.get("title") or ""))
                if i:
                    found += 1
                    want[p["paperId"]] = i
            token, n = d.get("token"), n + 1
            if not token:
                break
        print(f"{venue} {year}: {found} of {len(titles)} found by title", flush=True)
    json.dump(want, open(os.path.join(a.out, "asked.json"), "w"))
    ids = sorted(want)
    print(f"{len(ids)} papers to ask for", flush=True)
    for k in range(0, len(ids), 100):
        part = ids[k:k + 100]
        h = hashlib.sha256("\n".join(part).encode()).hexdigest()[:12]
        d = ask(polite, API + "batch?fields=title,externalIds,references.paperId,references.title,references.externalIds", f"refs-{h}", a.out, {"ids": part})
        json.dump(part, open(os.path.join(a.out, f"refs-{h}.ids.json"), "w"))
        print(f"  {k + len(part)}: {sum(1 for x in d if x)} known, {sum(len(x.get('references') or []) for x in d if x)} references", flush=True)


if __name__ == "__main__":
    main()
