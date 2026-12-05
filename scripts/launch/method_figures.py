"""The numbers behind the Method page's pictures (method-textbook, 5 Dec 2026). Heavy: about a minute, 2 GB.

  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
      .venv/bin/python -I scripts/launch/method_figures.py [--work DIR]

Writes method/data/figures.json, which scripts/launch/build_method.py draws from. Nothing here is drawn or typed by
hand: every value is computed from the data the map ships (atlas-v4/atlas.v1.json) and the files it was made from
(corpus/work/: the space the map was drawn from, the text embedding, the map before the stranded fix).

What it measures:
  keep      How well the map keeps each work's nearest works by text. For every work (a preprint on its venue paper
            is not a work of its own), its K nearest works by text in the space UMAP read, and the share of them among
            its k nearest dots on the map, for several k. The same for a flat projection (PCA, the two directions of
            most spread) and for chance (k of the other works).
  pairs     The regions in pairs: how far apart their centres are by text (cosine distance of the mean vectors) and on
            the map (distance of the mean spots), with the rank correlation between the two.
  density   Works per occupied cell of a GRID x GRID grid over the map, per region.
  stranded  "Nvidia agrees to acquire Hugging Face for $13B" (H17477): its K nearest works by text with the stranded
            rule's own neighbours (scripts/corpus/fix_stranded.py: the raw text embedding, centred by source over the
            fit set, preprints on their papers never neighbours), where each sat before the fix and sits now, the dot
            it sat beside before the fix, and its nearest works in the space the map was drawn from.
  vectors   The text vectors (centred by source, as the stranded rule compares them) of H17477, its nearest work by text and the dot it
            sat beside, for the barcode picture, with their cosine similarities centred and raw (the model's own output).
  sample    A fixed random sample of dots, before and after the fix, for the backgrounds.
"""
import base64, hashlib, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_method as B  # the folder lookup only

ROOT = B.ROOT
K = 15                                  # the stranded rule's K (fix_stranded.K), checked below
KS = [15, 50, 150, 500, 1500]           # how many nearest dots are looked at
GRID = 50
SAMPLE = 2400
CASE = "H17477"


def unit(a):
    return a / np.linalg.norm(a, axis=1, keepdims=True)


def ranks(v):
    o = np.argsort(v)
    r = np.empty(len(v))
    r[o] = np.arange(len(v))
    return r


def main():
    work = B.data_dir("--work", "work")
    A = json.load(open(os.path.join(ROOT, "atlas-v4", "atlas.v1.json")))
    meta, it = A["meta"], A["items"]
    ids = it["id"]
    N = len(ids)
    pos = {i: n for n, i in enumerate(ids)}
    twin = np.zeros(N, bool)
    for t, _ in A["twins"]:
        twin[t] = True
    X = np.array([it["x"], it["y"]], float).T / 1e4
    parent = {c["id"]: c["region"] for c in A["clusters"]}
    REG = np.array([parent[c] for c in it["c"]])
    items = {}
    for line in open(os.path.join(ROOT, "corpus", "items.jsonl")):
        r = json.loads(line)
        items[r["id"]] = r

    # the space the map was drawn from
    sid = json.load(open(os.path.join(work, meta["space"][:-4] + ".ids.json")))
    row = {i: n for n, i in enumerate(sid)}
    S = unit(np.load(os.path.join(work, meta["space"])).astype(np.float32)[[row[i] for i in ids]])
    keep = np.where(~twin)[0]
    Sk, Xk, n = S[keep], X[keep], len(keep)
    mu = Sk.mean(0)
    U, s, Vt = np.linalg.svd(Sk - mu, full_matrices=False)
    P = (Sk - mu) @ Vt[:2].T
    var2 = float((s[:2] ** 2).sum() / (s ** 2).sum())
    kmax = max(KS)
    hit_m = np.zeros(len(KS))
    hit_p = np.zeros(len(KS))
    for a in range(0, n, 1000):
        b = min(n, a + 1000)
        T = Sk[a:b] @ Sk.T
        Dm = ((Xk[a:b, None, :] - Xk[None, :, :]) ** 2).sum(-1)
        Dp = ((P[a:b, None, :] - P[None, :, :]) ** 2).sum(-1)
        r_ = np.arange(b - a)
        T[r_, a + r_] = -9
        Dm[r_, a + r_] = np.inf
        Dp[r_, a + r_] = np.inf
        nt = np.argpartition(-T, K, axis=1)[:, :K]
        for D, hit in ((Dm, hit_m), (Dp, hit_p)):
            near = np.argpartition(D, kmax, axis=1)[:, :kmax]
            dn = np.take_along_axis(D, near, 1)
            order = np.take_along_axis(near, np.argsort(dn, axis=1), 1)
            for j, k in enumerate(KS):
                top = order[:, :k]
                hit[j] += sum(len(set(nt[q]) & set(top[q])) for q in range(b - a))
        del T, Dm, Dp
    keep_out = {"K": K, "ks": KS, "works": int(n),
                "umap": [round(float(h / (n * K)), 4) for h in hit_m],
                "flat": [round(float(h / (n * K)), 4) for h in hit_p],
                "chance": [round(k / (n - 1), 4) for k in KS],
                "flat_spread": round(var2, 4), "dims": int(S.shape[1])}
    print("keep", keep_out)

    # regions in pairs
    nreg = len(A["regions"])
    cent = unit(np.array([Sk[REG[keep] == r].mean(0) for r in range(nreg)]))
    spot = np.array([Xk[REG[keep] == r].mean(0) for r in range(nreg)])
    pairs = []
    for a in range(nreg):
        for b in range(a + 1, nreg):
            pairs.append({"a": a, "b": b, "text": round(float(1 - cent[a] @ cent[b]), 4),
                          "map": round(float(np.hypot(*(spot[a] - spot[b]))), 4)})
    tx = np.array([p["text"] for p in pairs])
    mp = np.array([p["map"] for p in pairs])
    rho = float(np.corrcoef(ranks(tx), ranks(mp))[0, 1])
    print("pairs", len(pairs), "rho", round(rho, 3))

    # density per region
    g = np.minimum(np.floor(Xk * GRID).astype(int), GRID - 1)
    dens = []
    for r in range(nreg):
        m = REG[keep] == r
        dens.append({"region": r, "works": int(m.sum()), "cells": len({(int(x), int(y)) for x, y in g[m]})})

    # the stranded case, with fix_stranded's own neighbours
    st = json.load(open(os.path.join(work, "stranded.json")))
    before_path = os.path.join(work, "map.before-stranded.json")
    sha = hashlib.sha256(open(before_path, "rb").read()).hexdigest()
    assert sha == st["meta"]["input_sha256"], "map.before-stranded.json is not the map the stranded fix read"
    assert f"its {K} nearest" in meta["stranded"]["rule"], "K differs from the stranded rule"
    mb = json.load(open(before_path))
    bpos = {o["id"]: o for o in mb["items"]}
    bids = [o["id"] for o in mb["items"]]
    eid = json.load(open(os.path.join(work, mb["meta"]["embedding"][:-4] + ".ids.json")))
    erow = {i: n for n, i in enumerate(eid)}
    E0 = unit(np.load(os.path.join(work, mb["meta"]["embedding"])).astype(np.float32)[[erow[i] for i in bids]])
    E = E0.copy()
    lens = np.array([items[i]["lens"] for i in bids])
    fit = np.array([bool(bpos[i].get("fit")) for i in bids])
    for L in set(lens.tolist()):
        E[lens == L] -= E[(lens == L) & fit].mean(0)
    E = unit(E)
    btwin = np.array([bool(items[i].get("twin_of")) for i in bids])
    bi = bids.index(CASE)
    sim = E @ E[bi]
    sim[btwin] = -9
    sim[bi] = -9
    nn = np.argsort(-sim)[:K]
    BX = np.array([[bpos[i]["x"], bpos[i]["y"]] for i in bids])
    BR = np.array([bpos[i]["region"] for i in bids])
    far = float(np.hypot(*(BX[bi] - np.median(BX[nn], axis=0))))
    same = float(np.mean(BR[nn] == BR[bi]))
    mv = next(m for m in st["moves"] if m["id"] == CASE)
    assert abs(far - mv["far"]) < 2e-3 and abs(same - mv["same"]) < 1e-9, (far, same, mv)
    # the dot it sat beside before the fix
    d = np.hypot(*(BX - BX[bi]).T)
    d[bi] = np.inf
    d[btwin] = np.inf
    beside = int(np.argmin(d))
    # its nearest in the space the map was drawn from (the CORAL-shifted space)
    cs = S @ S[pos[CASE]]
    cs[twin] = -9
    cs[pos[CASE]] = -9
    cnn = np.argsort(-cs)[:K]
    names = {r: A["regions"][r]["name"] for r in range(nreg)}

    def work_of(i_before):
        w = bids[i_before]
        a = pos[w]
        return {"id": w, "title": items[w]["title"][:140], "before": [round(float(BX[i_before][0]), 4), round(float(BX[i_before][1]), 4)],
                "after": [round(float(X[a][0]), 4), round(float(X[a][1]), 4)], "region_before": int(BR[i_before]), "region_after": int(REG[a])}

    stranded = {"id": CASE, "key": json.load(open(os.path.join(ROOT, "atlas-v4", "keys.v1.json")))["keys"][pos[CASE]],
                "work": work_of(bi), "far": round(far, 3), "same": same,
                "neighbours": [dict(work_of(int(j)), cos=round(float(sim[j]), 3)) for j in nn],
                "beside": dict(work_of(beside), cos=round(float(E[bi] @ E[beside]), 3)),
                "space_nn": [{"id": ids[j], "title": items[ids[j]]["title"][:140], "cos": round(float(cs[j]), 3)} for j in cnn],
                "rule": meta["stranded"]["rule"], "moved": meta["stranded"]["moved"], "of": meta["stranded"]["of"]}

    # the barcodes: the model's own vectors
    trio = [bi, int(nn[0]), beside]
    V = E0[trio]
    vectors = {"ids": [bids[i] for i in trio], "what": "the text vectors centred by source (the stranded rule's), unit length",
               "values": [base64.b64encode(np.round(v, 4).astype("<f4").tobytes()).decode() for v in E[trio]],
               "cos_raw": [round(float(V[0] @ V[1]), 3), round(float(V[0] @ V[2]), 3)],
               "cos_centred": [round(float(E[bi] @ E[trio[1]]), 3), round(float(E[bi] @ E[beside]), 3)]}

    # background dots
    rng = np.random.default_rng(7)
    smp = rng.choice(keep, size=min(SAMPLE, len(keep)), replace=False)
    sample = {"after": [[round(float(X[i][0]), 3), round(float(X[i][1]), 3)] for i in smp],
              "before": [[round(float(bpos[ids[i]]["x"]), 3), round(float(bpos[ids[i]]["y"]), 3)] for i in smp]}

    out = {"made": "scripts/launch/method_figures.py", "space": meta["space"], "atlas_works": meta["works"],
           "keep": keep_out, "pairs": {"rho": round(rho, 3), "list": pairs, "names": names},
           "density": {"grid": GRID, "regions": dens}, "stranded": stranded, "vectors": vectors, "sample": sample}
    os.makedirs(os.path.join(ROOT, "method", "data"), exist_ok=True)
    with open(os.path.join(ROOT, "method", "data", "figures.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("stranded", CASE, "far", round(far, 3), "beside", stranded["beside"]["title"][:60], stranded["beside"]["cos"])
    print("nearest", stranded["neighbours"][0]["title"][:60], stranded["neighbours"][0]["cos"])
    print("space nn", [x["title"][:40] for x in stranded["space_nn"][:8]])
    print("cos raw", vectors["cos_raw"], "centred", vectors["cos_centred"])
    print("method/data/figures.json", os.path.getsize(os.path.join(ROOT, "method", "data", "figures.json")) // 1000, "kB")


if __name__ == "__main__":
    main()
