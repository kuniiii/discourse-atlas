"""Works whose text grew (a talk whose transcript is here now) put where their new vector says, on the frozen map.

  DAP_DATA_ROOT=CHECKOUT DAP_OUT=runs/ai-discourse-text .venv/bin/python -I scripts/corpus/place_text.py [--from CORPUS_DIR]

Nothing is fitted again: no dot of any other work moves, and no group changes its name. As place_new.py does, a work's new
vector goes into the map's space by the saved lens centre and CORAL map, and its 15 nearest fitted works vote for a
place. A work moves only when that vote is clear: another place holds MOST of the 15, and its own place holds less than half
as many. Everything else keeps its spot, because a vote of 15 is a coarser thing than the layout that put it there.
The same rule is run with the vectors the map has now: how many would move then is the rule's own noise.

Reads (and leaves as they are) items.jsonl, map.json and work/ of CORPUS_DIR (default corpus/ of the repository, its
work/ through DAP_DATA_ROOT). Writes, under the output folder: corpus/map.json (the copy), work/emb-gemma-rich-full.npy
and .ids.json (every work's vector, the new ones among them) and work/moved.json (each move, with what it is now near).
"""
import collections, hashlib, json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import passages as P, paths  # noqa: E401,E402
from fix_stranded import recount  # noqa: E402

K, MOST, WEIGHT = 15, 8, .5


def mixed(own, passages, weight=WEIGHT):
    """A work's vector from its own (title and abstract) and the mean of its passages'."""
    m = passages.mean(0)
    v = (1 - weight) * own + weight * m / np.linalg.norm(m)
    return v / np.linalg.norm(v)


def vote(sim, cluster, most=MOST):
    """(cluster that holds most of the K nearest, its count) for each row of `sim` (rows x fitted works)."""
    near = np.argsort(-sim, axis=1)[:, :K]
    out = []
    for r in near:
        out.append((r, collections.Counter(cluster[r].tolist())))
    return out


def moves(votes, now, most=MOST):
    """Which rows move, and to which cluster: [(n, cluster)]."""
    out = []
    for n, (_, c) in enumerate(votes):
        best, k = c.most_common(1)[0]
        if best != now[n] and k >= most and c.get(now[n], 0) < k / 2:
            out.append((n, best))
    return out


def main():
    src = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else os.path.join(paths.ROOT, "corpus")
    work = os.path.join(src, "work") if os.path.isdir(os.path.join(src, "work")) else paths.find("corpus/work")
    items = [json.loads(l) for l in open(os.path.join(src, "items.jsonl"), encoding="utf-8")]
    ids = [r["id"] for r in items]
    M = json.load(open(os.path.join(src, "map.json")))
    spot = {o["id"]: o for o in M["items"]}
    lens = np.array([r["lens"] for r in items])
    stem = os.path.join(work, "emb-gemma-rich-full")
    row = {i: n for n, i in enumerate(json.load(open(stem + ".ids.json")))}
    E = np.load(stem + ".npy")[[row[i] for i in ids]].astype(np.float32)
    tf = np.load(os.path.join(work, M["meta"]["space"][:-4] + "-tf.npz"))
    L = [str(x) for x in tf["lenses"]]
    mu, C = {l: tf["mu"][k] for k, l in enumerate(L)}, {l: tf["M"][k] for k, l in enumerate(L)}

    def space(X, ln):
        Y = np.stack([(x - mu[l]) @ C[l] for x, l in zip(X, ln)]).astype(np.float32)
        return Y / np.linalg.norm(Y, axis=1, keepdims=True)
    S = space(E, lens)
    # the works whose text grew: what was said in them is on disk
    at = {i: n for n, i in enumerate(ids)}
    V = np.load(paths.out("work", "passages-gemma.npy"), mmap_mode="r")
    by = collections.defaultdict(list)
    for k, i in enumerate(json.load(open(paths.out("work", "passages-gemma.ids.json")))):
        n = at.get(i.rsplit("#", 1)[0])
        if n is not None and items[n]["lens"] in ("talks", "podcasts"):
            by[n].append(k)
    rows = np.array(sorted(by))
    N = np.stack([mixed(E[n], V[by[n][0]:by[n][-1] + 1].astype(np.float32)) for n in rows])
    Sn = space(N, lens[rows])
    fit = np.array([bool(spot[i]["fit"]) for i in ids])
    twin = np.array([bool(r.get("twin_of")) for r in items])
    fi = np.flatnonzero(fit & ~twin)
    X = np.array([[spot[i]["x"], spot[i]["y"]] for i in ids])
    clu, reg = np.array([spot[i]["cluster"] for i in ids]), np.array([spot[i]["region"] for i in ids])
    parent = {c["id"]: c["parent"] for c in M["clusters"] if c["level"] == "cluster"}
    where = {n: k for k, n in enumerate(fi)}

    def votes(A):
        sim = A @ S[fi].T
        for k, n in enumerate(rows):
            if n in where:
                sim[k, where[n]] = -9
        return vote(sim, clu[fi])
    before, after = votes(S[rows]), votes(Sn)
    noise, go = moves(before, clu[rows]), moves(after, clu[rows])
    log = []
    S2, X2, clu2, reg2 = S.copy(), X.copy(), clu.copy(), reg.copy()
    S2[rows] = Sn
    for k, c in go:
        n = int(rows[k])
        near = fi[after[k][0]]
        h = hashlib.sha1(ids[n].encode()).digest()
        X2[n] = np.median(X[[j for j in near if clu[j] == c]], axis=0) + (np.array([h[0], h[1]]) / 255.0 - 0.5) * 0.006
        clu2[n], reg2[n] = c, parent[c]
        log.append({"id": ids[n], "title": items[n]["title"], "source": items[n]["source_label"], "from": [int(reg[n]), int(clu[n])], "to": [int(parent[c]), int(c)],
                    "of_15": int(after[k][1][c]), "own_of_15": int(after[k][1].get(int(clu[n]), 0)), "was_of_15": int(before[k][1].get(int(clu[n]), 0)),
                    "far": round(float(np.hypot(*(X2[n] - X[n]))), 3), "near_now": [ids[j] for j in near[:5]], "near_before": [ids[j] for j in fi[before[k][0]][:5]]})
    # each work's nearest, again, over all works (as place_new.py)
    out = {i: dict(spot[i]) for i in ids}
    for a in range(0, len(ids), 1000):
        B = S2[a:a + 1000] @ S2.T
        B[:, twin] = -9
        for k in range(B.shape[0]):
            n = a + k
            B[k, n] = -9
            nn = np.argpartition(-B[k], 8)[:8]
            other = {}
            for l in L:
                if l != lens[n] and (lens == l).any():
                    v = np.where(lens == l, B[k], -9)
                    t = np.argpartition(-v, 3)[:3]
                    other[l] = [ids[j] for j in t[np.argsort(-v[t])]]
            out[ids[n]].update(x=round(float(X2[n, 0]), 4), y=round(float(X2[n, 1]), 4), region=int(reg2[n]), cluster=int(clu2[n]),
                               nn=[ids[j] for j in nn[np.argsort(-B[k][nn])]], nn_other=other)
    periods = np.array([f"{r['lens']}|{r['period']}" for r in items])
    emptied = recount(M["clusters"], X2, reg2, clu2, twin, fit, lens, periods)
    M["items"] = [out[i] for i in ids]
    M["meta"]["text"] = {"was": M["meta"].get("text"), "how": f"{len(rows)} talks and episodes have a vector that is {1 - WEIGHT:g} their title and abstract and {WEIGHT:g} the mean "
                         f"of what was said in them; {len(go)} of them moved, nothing was fitted again (scripts/corpus/place_text.py)", "date": time.strftime("%Y-%m-%d")}
    os.makedirs(paths.out("corpus"), exist_ok=True)
    json.dump(M, open(paths.out("corpus", "map.json"), "w"), ensure_ascii=False)
    E2 = E.copy()
    E2[rows] = N
    np.save(paths.out("work", "emb-gemma-rich-full.npy"), E2)
    json.dump(ids, open(paths.out("work", "emb-gemma-rich-full.ids.json"), "w"))
    summary = {"changed": len(rows), "moved": len(go), "would_move_with_todays_vectors": len(noise), "regions_changed": sum(m["from"][0] != m["to"][0] for m in log),
               "emptied": emptied, "cosine_old_new_median": round(float(np.median((N * E[rows]).sum(1))), 3)}
    json.dump({"meta": summary, "moves": log}, open(paths.out("work", "moved.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
