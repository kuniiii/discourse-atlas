"""Move the works the map stranded back to their text neighbours (maintainer decision, 5 Dec 2026).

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

Input: corpus/map.json without meta.stranded is a fresh build_map.py output; it is copied to
corpus/work/map.before-stranded.json (an older copy there is moved aside with a timestamp, never overwritten) and used
as the base. corpus/map.json with meta.stranded was made by this script, so a rerun starts again from
map.before-stranded.json, after checking that it is the map this script read last time (sha256 recorded in
stranded.json; space, layout and item ids equal). If they differ, the map was refit without being re-stranded and the
script stops.
Writes corpus/map.json with meta.stranded = {rule, moved, by_region}, and corpus/work/stranded.json (each move: id,
title, from, to; plus the sha256 of the map it started from).
Run: .venv/bin/python scripts/corpus/fix_stranded.py   (heavy: it holds a 2000 x N block; run it inside the memory cap, README)
"""
import collections
import hashlib
import json
import os
import shutil
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area's output folder (corpus/ for ai-discourse)
W = paths.out("work")
K, D_FAR, SAME_MIN = 15, 0.15, 0.2


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def base_map(mp, keep):
    """The map as build_map.py wrote it. Copies a fresh corpus/map.json to `keep`; on a rerun, checks `keep` matches."""
    cur = json.load(open(mp))
    if "stranded" not in cur["meta"]:
        # build_map.py wrote it fresh: it is the base, and any older backup belongs to an older fit
        if os.path.exists(keep) and sha256(keep) != sha256(mp):
            aside = keep[:-5] + time.strftime(".%Y%m%d-%H%M%S.json", time.localtime(os.path.getmtime(keep)))
            shutil.move(keep, aside)
            print("an older map.before-stranded.json was moved aside to", aside)
        shutil.copy2(mp, keep)
        return cur
    if not os.path.exists(keep):
        raise SystemExit(f"{mp} was stranded already but {keep} is missing: rerun build_map.py first")
    base = json.load(open(keep))
    same = (base["meta"].get("space") == cur["meta"].get("space") and base["meta"].get("layout") == cur["meta"].get("layout")
            and sorted(o["id"] for o in base["items"]) == sorted(o["id"] for o in cur["items"]))
    rec = os.path.join(W, "stranded.json")
    want = json.load(open(rec))["meta"].get("input_sha256") if os.path.exists(rec) else None
    if not same or (want and want != sha256(keep)):
        raise SystemExit("corpus/map.json was refit without being re-stranded: its space, layout, item ids or the sha256 "
                         f"recorded in {rec} do not match {keep}. Run build_map.py, then this script.")
    if not want:
        print("note: stranded.json has no input_sha256 (older run); checked space, layout and item ids only")
    return base


def neighbours(S, twin, k):
    """For each row, its k nearest rows by cosine (S is L2-normalised), never itself and never a preprint that sits on
    its venue paper (twin). Rows are taken in blocks of 2000 to bound memory."""
    N = len(S)
    NN = np.zeros((N, k), dtype=int)
    for a in range(0, N, 2000):
        B = S[a:a + 2000] @ S.T
        B[:, twin] = -9   # a preprint sits on its paper: never a neighbour
        for r in range(B.shape[0]):
            i = a + r; B[r, i] = -9
            NN[i] = np.argpartition(-B[r], k)[:k] if k < N else np.argsort(-B[r])[:k]
    return NN


def strand(S, X, R, C, twin, twin_of, ids, parent, k=K, d_far=D_FAR, same_min=SAME_MIN):
    """The stranded rule on arrays, no files. S: text vectors (L2-normalised), X: map spots (N x 2), R and C: region
    and cluster per work, twin: preprints on their venue paper, twin_of: the row of each preprint's venue paper (-1
    for none), ids: work ids (they seed the fixed offset), parent: cluster -> region.
    Returns {stranded, X, R, C, far, same, NN} with the new spots and groups."""
    N = len(ids)
    k = max(1, min(k, N - 1))   # a small map has fewer works than K
    NN = neighbours(S, twin, k)
    far = np.array([float(np.hypot(*(X[i] - np.median(X[NN[i]], axis=0)))) for i in range(N)]) if N else np.zeros(0)
    same = np.array([float(np.mean(R[NN[i]] == R[i])) for i in range(N)]) if N else np.zeros(0)
    stranded = (far > d_far) & (same < same_min) & ~twin
    newX, newC, newR = X.astype(float).copy(), C.copy(), R.copy()
    for i in np.where(stranded)[0]:
        good = [j for j in NN[i] if not stranded[j]] or list(NN[i])
        c = collections.Counter(C[good].tolist()).most_common(1)[0][0]
        at = np.median(X[[j for j in good if C[j] == c]], axis=0)
        h = hashlib.sha1(ids[i].encode()).digest()
        newX[i] = at + (np.array([h[0], h[1]]) / 255.0 - 0.5) * 0.006
        newC[i], newR[i] = c, parent[c]
    for n in range(N):   # a preprint moves with its venue paper
        j = twin_of[n]
        if j >= 0 and stranded[j]:
            newX[n], newC[n], newR[n] = newX[j], newC[j], newR[j]
    return {"stranded": stranded, "X": newX, "R": newR, "C": newC, "far": far, "same": same, "NN": NN}


def recount(clusters, X, R, C, twin, fit, lens, periods):
    """Counts, centres, sources and periods of every region and cluster after the moves (as build_map.py: centre,
    sources and periods without the preprints on their papers). A group left with no works keeps its old centre
    instead of a NaN one; their (level, id) pairs are returned."""
    emptied = []
    for c in clusters:
        lab = R if c["level"] == "region" else C
        idx = np.where(lab == c["id"])[0]
        c["n"] = int(len(idx)); c["n_fit"] = int(fit[idx].sum())
        idx = idx[~twin[idx]]
        if len(idx):
            c["x"], c["y"] = round(float(X[idx, 0].mean()), 4), round(float(X[idx, 1].mean()), 4)
        else:
            emptied.append((c["level"], c["id"]))
        c["lens"] = dict(collections.Counter(lens[idx].tolist()))
        c["period"] = dict(collections.Counter(periods[idx].tolist()))
    return emptied


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from preflight import need
    need("fix_stranded.py", [(paths.out_rel("items.jsonl"), "make corpus"), (paths.out_rel("map.json"), "make map")])
    mp = paths.out("map.json")
    keep = os.path.join(W, "map.before-stranded.json")
    m = base_map(mp, keep)   # always from the map as build_map.py wrote it
    base_sha = sha256(keep)
    items = {json.loads(l)["id"]: json.loads(l) for l in open(paths.out("items.jsonl"))}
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
    parent = {c["id"]: c["parent"] for c in m["clusters"] if c["level"] == "cluster"}
    pos = {i: n for n, i in enumerate(ids)}
    twin_of = np.array([pos.get(items[i].get("twin_of"), -1) for i in ids])
    r = strand(S, X, R, C, twin, twin_of, ids, parent)
    stranded, newX, newC, newR = r["stranded"], r["X"], r["C"], r["R"]
    print("stranded:", int(stranded.sum()), "of", len(ids))
    moves = [{"id": ids[i], "title": items[ids[i]]["title"][:120],
              "from": {"x": round(float(X[i, 0]), 4), "y": round(float(X[i, 1]), 4), "region": int(R[i]), "cluster": int(C[i])},
              "to": {"x": round(float(newX[i, 0]), 4), "y": round(float(newX[i, 1]), 4), "region": int(newR[i]), "cluster": int(newC[i])},
              "far": round(float(r["far"][i]), 3), "same": round(float(r["same"][i]), 2)} for i in np.where(stranded)[0]]
    for n, o in enumerate(its):
        o["x"], o["y"], o["region"], o["cluster"] = round(float(newX[n, 0]), 4), round(float(newX[n, 1]), 4), int(newR[n]), int(newC[n])
    lens = np.array([items[i]["lens"] for i in ids]); fit = np.array([bool(o.get("fit")) for o in its])
    periods = np.array([f"{items[i]['lens']}|{items[i]['period']}" for i in ids])
    emptied = recount(m["clusters"], newX, newR, newC, twin, fit, lens, periods)
    if emptied:
        print("warning: these groups have no works left after the moves; their centre is left where it was:", emptied)
    by_region = collections.Counter(mv["to"]["region"] for mv in moves)
    m["meta"]["stranded"] = {"rule": f"a work more than {D_FAR} of the map's width from the median spot of its {K} nearest works by text, with fewer than {int(SAME_MIN * 100)}% of them in its region, moves to them and takes their cluster",
                             "moved": len(moves), "of": len(ids), "neighbours": "text embedding " + emb + ", centred by source", "by_region": {str(k): v for k, v in sorted(by_region.items())}, "script": "scripts/corpus/fix_stranded.py"}
    json.dump(m, open(mp, "w"), ensure_ascii=False)
    json.dump({"meta": {**m["meta"]["stranded"], "input_sha256": base_sha}, "moves": moves},
              open(os.path.join(W, "stranded.json"), "w"), ensure_ascii=False, indent=1)
    print("moved", len(moves), "; old map kept at", keep)
    for mv in sorted(moves, key=lambda x: -x["far"])[:10]:
        print(f"  {mv['id']:7s} {mv['far']:.2f}  r{mv['from']['region']}/c{mv['from']['cluster']} -> r{mv['to']['region']}/c{mv['to']['cluster']}  {mv['title'][:60]}")


if __name__ == "__main__":
    main()
