"""The page's copy of an area's graph: graph.json (docs/GRAPH.md, scripts/corpus/graph.py) to graph.v1.json.

compact(G, D, data_hash, public) keeps what the page reads, small: works by their row in the data, phrases by their
place in its list, and no work, node or kind the page cannot show. The page fetches the file only when a reader picks
something or opens the find field (src/graph.js), never on a first visit.

  version   "graph.v1"
  data      the hash of the atlas.v1.json it belongs to (the page passes over a graph made for other data)
  kinds     the node kinds, in the order nodes.k counts them
  nodes     {id ("" for a phrase of the map), name, k (its kind), n (works), p (its place in the data's phrases, or -1), also {node: [names]}}
  m         for each work of the data, in its order: its nodes, strongest first (0 for none); the things it names are
            all there, of the phrases the first few
  e         [a, b, kind (its place in edges), w in hundredths, n works, and for a kind that says what a thing is the row
            of the work that says so]
  edges     the kinds of edges
  r         [from row, to row, kind], the kind's place in refs
  refs      the kinds of links between works
"""
KINDS = ("concept", "org", "tool", "model", "method", "dataset", "standard", "venue", "project")
PRIVATE_KINDS = ("project", "person")   # never on a public map
EDGES = ("together", "made-by", "part-of", "kind-of", "version-of")
REFS = ("cites", "links", "about", "same", "next")
MENTIONS, TOGETHER = 10, 24   # the phrases kept per work (the map's data has them all), and the together-edges kept per node


class NotPublic(SystemExit):
    pass


def compact(G, D, data_hash, public=True):
    if G.get("version") != "graph.v1":
        raise SystemExit(f"graph.json has version {G.get('version')!r}, the page reads graph.v1")
    if public:
        bad = sorted({n["kind"] for n in G["nodes"]} & set(PRIVATE_KINDS))
        if bad:
            raise NotPublic(f"the graph has nodes of the kind {', '.join(bad)}: a public map names no person and no private project")
    I, row = D["items"], {}
    for k, i in enumerate(I["id"]):
        row.setdefault(i, k)
    phrase = {v[0]: t for t, v in enumerate(D["vocab"])}

    said = [0] * len(G["nodes"])
    for i, xs in G["mentions"].items():
        if i in row:
            for x in xs:
                said[x] += 1
    keep, taken = [], set()
    for x, n in enumerate(G["nodes"]):
        p = phrase.get(n.get("key"), -1)
        if n["kind"] not in KINDS or not n.get("name") or (said[x] < 2 and p < 0):
            continue
        if p in taken:
            p = -1
        elif p >= 0:
            taken.add(p)
        keep.append((x, n, p))
    new = {x: k for k, (x, _, _) in enumerate(keep)}

    m = [0] * len(I["id"])
    for i, xs in G["mentions"].items():
        if i in row:
            xs = [new[x] for x in xs if x in new]
            m[row[i]] = [x for j, x in enumerate(xs) if j < MENTIONS or keep[x][2] < 0] or 0   # a thing that is no phrase is lit by these
    edges, per = {}, {}
    weight = lambda e: e.get("w", 0) * (1 + (e.get("n") or 0)) ** .5
    for e in sorted(G["edges"], key=lambda e: -weight(e)):
        a, b = new.get(e["a"]), new.get(e["b"])
        kind = e["kind"]
        if a is not None and b is not None and kind == "part":   # an older graph.json's word for two of these
            kind = "made-by" if keep[b][1]["kind"] == "org" and keep[a][1]["kind"] != "org" else "part-of"
        if a is None or b is None or a == b or kind not in EDGES:
            continue
        k = EDGES.index(kind)
        if k == 0:
            if a > b:
                a, b = b, a
            if min(per.get(a, 0), per.get(b, 0)) >= TOGETHER:   # enough stronger ones at both ends
                continue
            per[a], per[b] = per.get(a, 0) + 1, per.get(b, 0) + 1
        edges.setdefault((a, b, k), [a, b, k, round(100 * e.get("w", 0)), e.get("n") or 0] + ([row[e["why"]]] if k and e.get("why") in row else []))
    refs = sorted({(row[a], row[b], REFS.index(k)) for a, b, k in G.get("refs") or [] if a in row and b in row and a != b and k in REFS})
    return {"version": "graph.v1", "data": data_hash, "kinds": list(KINDS), "edges": list(EDGES), "refs": list(REFS),
            "nodes": {"id": [n["id"] if p < 0 else "" for _, n, p in keep], "name": [n["name"] for _, n, _ in keep], "k": [KINDS.index(n["kind"]) for _, n, _ in keep],
                      "n": [n.get("n") or said[x] for x, n, _ in keep], "p": [p for _, _, p in keep],
                      "also": {str(k): n["also"] for k, (_, n, _) in enumerate(keep) if n.get("also")}},
            "m": m, "e": list(edges.values()), "r": [list(r) for r in refs]}
