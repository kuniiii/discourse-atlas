"""Embed every podcast segment (two text variants) and place each on the frozen map by place_new.py's rule.

  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
      .venv/bin/python -I research/podcast-segments/embed_place.py

Variants: "bare" = the chapter title alone; "ctx" = "<episode title>: <chapter title>" (podcast_segments.seg_text).
Each vector goes into the map's space with the saved podcasts lens centre and CORAL map (make_space.py's -tf.npz),
then takes the cluster most of its 15 nearest fitted items are in (place_new.py's rule), and the median spot of those
of them in that cluster. Writes corpus/work/podcast-segments-placed.json (local; segment titles are the shows' text).
"""
import collections, json, os, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import paths  # noqa: E402
import podcast_segments as PS  # noqa: E402
from embed_rich import model, run  # noqa: E402

W = paths.out("work")
K = 15


def main():
    items = {json.loads(l)["id"]: json.loads(l) for l in open(paths.out("items.jsonl"))}
    segs = json.load(open(os.path.join(W, "podcast-segments.json")))
    rows = [(i, s) for i, L in segs.items() for s in L]
    texts = {"bare": [s["title"] for _, s in rows], "ctx": [PS.seg_text(items[i], s) for i, s in rows]}
    t0 = time.time()
    m = model(8)
    V = {k: run(m, v, 32) for k, v in texts.items()}
    print(f"embedded {len(rows)} segments x {len(V)} variants in {time.time() - t0:.0f}s", flush=True)

    mp = json.load(open(paths.out("map.json")))
    space = mp["meta"]["space"]
    stem = os.path.join(W, space[:-4])
    tf = np.load(stem + "-tf.npz")
    L = [str(x) for x in tf["lenses"]]
    mu, M = tf["mu"][L.index("podcasts")], tf["M"][L.index("podcasts")]
    S = np.load(stem + ".npy")
    sid = json.load(open(stem + ".ids.json"))
    pos = {i: n for n, i in enumerate(sid)}
    MI = {o["id"]: o for o in mp["items"]}
    fit_ids = [o["id"] for o in mp["items"] if o["fit"]]
    F = S[[pos[i] for i in fit_ids]]
    fx = np.array([[MI[i]["x"], MI[i]["y"]] for i in fit_ids])
    fc = np.array([MI[i]["cluster"] for i in fit_ids])
    parent = {c["id"]: c["parent"] for c in mp["clusters"] if c["level"] == "cluster"}
    out = {}
    for k, E in V.items():
        Y = (E - mu) @ M
        Y /= np.linalg.norm(Y, axis=1, keepdims=True)
        res = []
        for a in range(0, len(Y), 500):
            sim = Y[a:a + 500] @ F.T
            near = np.argsort(-sim, axis=1)[:, :K]
            for row in near:
                cnt = collections.Counter(fc[row].tolist())
                c = cnt.most_common(1)[0][0]
                at = np.median(fx[[j for j in row if fc[j] == c]], axis=0)
                res.append({"cluster": int(c), "region": int(parent[c]), "share": round(cnt[c] / K, 2),
                            "x": round(float(at[0]), 4), "y": round(float(at[1]), 4)})
        out[k] = res
        np.save(os.path.join(W, f"podcast-segments-{k}.npy"), Y.astype(np.float32))
    placed = {}
    for n, (i, s) in enumerate(rows):
        placed.setdefault(i, []).append({**s, **{k: out[k][n] for k in out}})
    json.dump(placed, open(os.path.join(W, "podcast-segments-placed.json"), "w"), ensure_ascii=False)
    json.dump([[i, s["n"]] for i, s in rows], open(os.path.join(W, "podcast-segments-rows.json"), "w"))
    print("wrote", len(placed), "episodes", flush=True)


if __name__ == "__main__":
    main()
