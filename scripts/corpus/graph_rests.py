"""What the papers on a map build on: for each paper, the works it cites that two others on the map cite too, most of
them older than the map or outside it (graph_fetch.py --only openalex, then --only cited, keep the answers).

  .venv/bin/python -I scripts/corpus/graph_rests.py --items corpus/items.jsonl --refs runs/ai-discourse-graph/raw/s2-refs --out runs/ai-discourse-graph/rests.json.gz

The MCP's `foundations` reads it. Titles, years and addresses are OpenAlex's (CC0); no authors are kept."""
import argparse, collections, glob, gzip, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import graph_fetch  # noqa: E402


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--items", required=True)
    a.add_argument("--refs", required=True)
    a.add_argument("--out", required=True)
    a = a.parse_args()
    ids = {}
    for r in map(json.loads, open(a.items)):
        for p in graph_fetch.paper_ids(r):
            ids.setdefault(p.lower(), r["id"])
    cites, mine = {}, {}
    for f in sorted(glob.glob(os.path.join(a.refs, "openalex-*.json.gz"))):
        for d in json.load(gzip.open(f)):
            doi = (d.get("doi") or "").lower().replace("https://doi.org/", "")
            m = re.match(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})", doi)
            i = ids.get("doi:" + doi) or (ids.get("arxiv:" + m.group(1)) if m else None)
            if i:
                mine[d["id"]] = i
                if d.get("referenced_works"):
                    cites.setdefault(i, set()).update(d["referenced_works"])
    n = collections.Counter(w for s in cites.values() for w in s)
    works, at, seen = [], {}, {}
    for f in sorted(glob.glob(os.path.join(a.refs, "cited-*.json.gz"))):
        for d in json.load(gzip.open(f)):
            t = re.sub(r"<[^>]+>", "", d.get("title") or "").strip()
            k = graph_fetch.title_key(t)
            if len(k) < 8 or n[d["id"]] < 3:
                continue
            if k in seen:                                    # two records of one work (a preprint and its paper)
                at[d["id"]] = seen[k]
                continue
            seen[k] = at[d["id"]] = len(works)
            works.append([t, d.get("publication_year"), d.get("doi") or d["id"], mine.get(d["id"])])
    rows = {i: sorted({at[w] for w in s if w in at}) for i, s in sorted(cites.items())}
    with gzip.open(a.out, "wt", encoding="utf-8") as g:
        json.dump({"version": "rests.v1", "from": "OpenAlex (CC0)", "works": works, "papers": rows}, g, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(rows)} papers, {len(works)} works that three or more of them cite -> {a.out}, {os.path.getsize(a.out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
