"""Move the works the map stranded back to their text neighbours (5 Dec 2026, Peter: "do it").

UMAP (2D for the map, 10D for the regions and clusters) now and then places a work far from its nearest works by
text: "Nvidia agrees to acquire Hugging Face for $13B" (H17477) sat in XR, inside 4b EEG, while its 15 nearest works
sit in region 6. This step runs after build_map.py, on corpus/map.json, and does not run UMAP again, so cluster ids
(and their model-given names) stay.

A work is stranded when its spot is more than D_FAR of the map's width from the median spot of its K nearest works
in the raw text embedding (cosine; not the map's shifted space, see below), and fewer than SAME_MIN of those K share its region. A stranded
work moves to that median spot (plus a small fixed offset, so moved works do not sit on one pixel) and takes the
cluster most of its non-stranded neighbours have, and that cluster's region. A preprint that sits on its venue paper
moves with it. Cluster counts and centres are recomputed; phrases and central titles of a cluster are kept (they are
from the fit set, which changes by a few works at most).

Writes corpus/map.json (the old one moved to corpus/work/map.before-stranded.json the first time) with
meta.stranded = {rule, moved, by_region}, and corpus/work/stranded.json (each move: id, title, from, to).
Run: .venv/bin/python scripts/corpus/fix_stranded.py   (inside systemd-run; it holds a 2000 x N block)
"""
import collections
import hashlib
import json
import os
import shutil

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = os.path.join(ROOT, "corpus", "work")
K, D_FAR, SAME_MIN = 15, 0.15, 0.2


def main():
    mp = os.path.join(ROOT, "corpus", "map.json")
    keep = os.path.join(W, "map.before-stranded.json")
    m = json.load(open(keep if os.path.exists(keep) else mp))   # always from the map as build_map.py wrote it
    items = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))}
    its = m["items"]
    ids = [o["id"] for o in its]
    # neighbours by text in the raw embedding, not the map's centred and CORAL-shifted space: in that space "Nvidia
    # agrees to acquire Hugging Face" has DeepFace, AdaptaFace and face-emotion papers among its 15 nearest (the word
    # "face"); in the raw embedding all 15 are about Nvidia and Hugging Face
    emb = m["meta"]["embedding"]
    sid = json.load(open(os.path.join(W, emb[:-4] + ".ids.json")))
    sid = sid if isinstance(sid, list) else sid["ids"]
    row = {i: n for n, i in enumerate(sid)}
    S = np.load(os.path.join(W, emb)).astype(np.float32)[[row[i] for i in ids]]
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    # centred by source (each source's mean, from the fit set, taken off), as the map's space is before its CORAL step:
    # without this, raw neighbours pull a work toward works of its own source
    lensA = np.array([items[i]["lens"] for i in ids]); fitA = np.array([bool(o.get("fit")) for o in its])
    for L in set(lensA.tolist()):
        S[lensA == L] -= S[(lensA == L) & fitA].mean(0)
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    X = np.array([[o["x"], o["y"]] for o in its])
    R = np.array([o["region"] for o in its]); C = np.array([o["cluster"] for o in its])
    twin = np.array([bool(items[i].get("twin_of")) for i in ids])
    NN = np.zeros((len(ids), K), dtype=int)
    far, same = np.zeros(len(ids)), np.zeros(len(ids))
    for a in range(0, len(ids), 2000):
        B = S[a:a + 2000] @ S.T
        B[:, twin] = -9   # a preprint sits on its paper: never a neighbour
        for r in range(B.shape[0]):
            i = a + r; B[r, i] = -9
            nn = np.argpartition(-B[r], K)[:K]
            NN[i] = nn
            far[i] = float(np.hypot(*(X[i] - np.median(X[nn], axis=0))))
            same[i] = float(np.mean(R[nn] == R[i]))
    stranded = (far > D_FAR) & (same < SAME_MIN) & ~twin
    print("stranded:", int(stranded.sum()), "of", len(ids))
    cl = {(c["level"], c["id"]): c for c in m["clusters"]}
    parent = {c["id"]: c["parent"] for c in m["clusters"] if c["level"] == "cluster"}
    moves = []
    newX, newC, newR = X.copy(), C.copy(), R.copy()
    for i in np.where(stranded)[0]:
        good = [j for j in NN[i] if not stranded[j]] or list(NN[i])
        c = collections.Counter(C[good].tolist()).most_common(1)[0][0]
        at = np.median(X[[j for j in good if C[j] == c]], axis=0)
        h = hashlib.sha1(ids[i].encode()).digest()
        at = at + (np.array([h[0], h[1]]) / 255.0 - 0.5) * 0.006
        newX[i], newC[i], newR[i] = at, c, parent[c]
        moves.append({"id": ids[i], "title": items[ids[i]]["title"][:120], "from": {"x": round(float(X[i, 0]), 4), "y": round(float(X[i, 1]), 4), "region": int(R[i]), "cluster": int(C[i])},
                      "to": {"x": round(float(at[0]), 4), "y": round(float(at[1]), 4), "region": int(parent[c]), "cluster": int(c)}, "far": round(float(far[i]), 3), "same": round(float(same[i]), 2)})
    pos = {i: n for n, i in enumerate(ids)}
    for n, i in enumerate(ids):   # a preprint moves with its venue paper
        t = items[i].get("twin_of")
        if t in pos and stranded[pos[t]]:
            j = pos[t]; newX[n], newC[n], newR[n] = newX[j], newC[j], newR[j]
    for n, o in enumerate(its):
        o["x"], o["y"], o["region"], o["cluster"] = round(float(newX[n, 0]), 4), round(float(newX[n, 1]), 4), int(newR[n]), int(newC[n])
    lens = np.array([items[i]["lens"] for i in ids]); fit = np.array([bool(o.get("fit")) for o in its])
    for (lv, cid), c in cl.items():
        lab = newR if lv == "region" else newC
        idx = np.where(lab == cid)[0]
        c["n"] = int(len(idx)); c["n_fit"] = int(fit[idx].sum())
        idx = idx[~twin[idx]]   # as build_map.py: centre, sources and periods without the preprints on their papers
        c["x"], c["y"] = round(float(newX[idx, 0].mean()), 4), round(float(newX[idx, 1].mean()), 4)
        c["lens"] = dict(collections.Counter(lens[idx].tolist()))
        c["period"] = dict(collections.Counter(f"{items[ids[i]]['lens']}|{items[ids[i]]['period']}" for i in idx))
    by_region = collections.Counter(mv["to"]["region"] for mv in moves)
    m["meta"]["stranded"] = {"rule": f"a work more than {D_FAR} of the map's width from the median spot of its {K} nearest works by text, with fewer than {int(SAME_MIN * 100)}% of them in its region, moves to them and takes their cluster",
                             "moved": len(moves), "of": len(ids), "neighbours": "text embedding " + emb + ", centred by source", "by_region": {str(k): v for k, v in sorted(by_region.items())}, "script": "scripts/corpus/fix_stranded.py"}
    if not os.path.exists(keep):
        shutil.copy2(mp, keep)
    json.dump(m, open(mp, "w"), ensure_ascii=False)
    json.dump({"meta": m["meta"]["stranded"], "moves": moves}, open(os.path.join(W, "stranded.json"), "w"), ensure_ascii=False, indent=1)
    print("moved", len(moves), "; old map kept at", keep)
    for mv in sorted(moves, key=lambda x: -x["far"])[:10]:
        print(f"  {mv['id']:7s} {mv['far']:.2f}  r{mv['from']['region']}/c{mv['from']['cluster']} -> r{mv['to']['region']}/c{mv['to']['cluster']}  {mv['title'][:60]}")


if __name__ == "__main__":
    main()
