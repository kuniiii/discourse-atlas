"""Which neighbours the stranded check uses, and what its rule finds with the map's own neighbours (for the Method page).

  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
    .venv/bin/python -I scripts/launch/stranded_spaces.py [--work DIR]

scripts/corpus/fix_stranded.py reads a work's nearest works from the text model's numbers, centred by kind of source,
before the CORAL step. The map is laid out from the numbers after CORAL. This script applies the same rule twice to
the map as build_map.py wrote it (corpus/work/map.before-stranded.json): once with the neighbours the check used, once
with neighbours from the map's own space. It also counts how many of the moved works were in the fit.

Writes method/data/stranded-spaces.json. Reads corpus/items.jsonl and, from --work (default corpus/work), the map
before the fix, stranded.json, the embedding and the space named in the map's meta.
"""
import json, os, re, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    work = arg("--work", os.path.join(ROOT, "corpus", "work"))
    items = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))}
    base = json.load(open(os.path.join(work, "map.before-stranded.json")))
    st = json.load(open(os.path.join(work, "stranded.json")))
    rule = st["meta"]["rule"]
    far_min = float(re.search(r"more than ([\d.]+) of the map", rule).group(1))
    k = int(re.search(r"its (\d+) nearest", rule).group(1))
    same_max = int(re.search(r"fewer than (\d+)%", rule).group(1)) / 100
    its = base["items"]
    ids = [o["id"] for o in its]
    N = len(ids)
    moved = {m["id"] for m in st["moves"]}

    def load(name):
        sid = json.load(open(os.path.join(work, name[:-4] + ".ids.json")))
        sid = sid if isinstance(sid, list) else sid["ids"]
        row = {i: n for n, i in enumerate(sid)}
        S = np.load(os.path.join(work, name)).astype(np.float32)[[row[i] for i in ids]]
        return S / np.linalg.norm(S, axis=1, keepdims=True)

    lens = np.array([items[i]["lens"] for i in ids])
    fit = np.array([bool(o.get("fit")) for o in its])
    twin = np.array([bool(items[i].get("twin_of")) for i in ids])
    # the check's neighbours: the embedding, each kind's fit-set mean taken off (fix_stranded.py)
    A = load(base["meta"]["embedding"])
    for L in sorted(set(lens.tolist())):
        A[lens == L] -= A[(lens == L) & fit].mean(0)
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    # the map's own neighbours: the space UMAP was fitted on
    C = load(base["meta"]["space"])
    X = np.array([[o["x"], o["y"]] for o in its])
    R = np.array([o["region"] for o in its])

    def nearest(S):
        NN = np.zeros((N, k), dtype=int)
        for a in range(0, N, 2000):
            B = S[a:a + 2000] @ S.T
            B[:, twin] = -9   # a preprint sitting on its paper is not a neighbour of its own
            for r in range(B.shape[0]):
                i = a + r
                B[r, i] = -9
                p = np.argpartition(-B[r], k)[:k]
                NN[i] = p[np.argsort(-B[r][p])]
        return NN

    def flagged(NN):
        far = np.array([float(np.hypot(*(X[i] - np.median(X[NN[i]], axis=0)))) for i in range(N)])
        same = np.array([float(np.mean(R[NN[i]] == R[i])) for i in range(N)])
        return (far > far_min) & (same < same_max) & ~twin, far

    by_check, _ = flagged(nearest(A))
    by_map, far_map = flagged(nearest(C))
    rec = np.array([i in moved for i in ids])
    if {ids[i] for i in np.where(by_check)[0]} != moved:
        raise SystemExit("the rule, run again with the check's neighbours, does not give the recorded moves: "
                         f"{int(by_check.sum())} against {len(moved)}")
    out = {"what": "the stranded rule with the check's neighbours and with the map's own (scripts/launch/stranded_spaces.py)",
           "rule": rule, "embedding": base["meta"]["embedding"], "space": base["meta"]["space"],
           "input_sha256": st["meta"].get("input_sha256"),
           "moved": len(moved), "moved_in_fit": int((rec & fit).sum()), "moved_placed_later": int((rec & ~fit).sum()),
           "moved_also_stranded_by_map_neighbours": int((rec & by_map).sum()),
           "moved_near_map_neighbours": int((rec & (far_map <= far_min)).sum()),
           "stranded_by_map_neighbours": int(by_map.sum())}
    dst = os.path.join(ROOT, "method", "data", "stranded-spaces.json")
    json.dump(out, open(dst, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
