"""Stranded rerun after the fix (data-embarrassments, 5 Dec 2026). Read only.

scripts/corpus/fix_stranded.py moved 388 works back to their text neighbours. This asks the same question of the
map as it is now (corpus/map.json, after the fix), with fix_stranded's own rule and constants (K nearest works by
text in the raw embedding centred by source, preprints on their papers never neighbours): how many works still fail?
It also reports the nearest misses among the 500 works with the best signal inside their own group, since those
are the ones picks put on the first screen.

A near miss is a work that passes but is close to both limits: margin = max(0, D_FAR - far) / D_FAR +
max(0, same - SAME_MIN) / (1 - SAME_MIN); the smallest margins are the nearest misses.

Run from the repo root (--root names another copy of the repo):
     systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
     .venv/bin/python scripts/launch/check_stranded_after.py
Writes launch-checks/data-embarrassments/stranded-after.json in this repo.
"""
import argparse
import collections
import importlib.util
import json
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, load_atlas, load_items, signal_rank, top_signal, title  # noqa: E402


def neighbour_stats(S, X, R, twin, K):
    """For each row: its K nearest rows by cosine (S is unit rows), the distance from its spot to their median
    spot, and the share of them in its region. Twins are never neighbours."""
    n = len(S)
    NN = np.zeros((n, K), dtype=int)
    far, same = np.zeros(n), np.zeros(n)
    for a in range(0, n, 2000):
        B = S[a:a + 2000] @ S.T
        B[:, twin] = -9
        for r in range(B.shape[0]):
            i = a + r
            B[r, i] = -9
            nn = np.argpartition(-B[r], K)[:K]
            NN[i] = nn
            far[i] = float(np.hypot(*(X[i] - np.median(X[nn], axis=0))))
            same[i] = float(np.mean(R[nn] == R[i]))
    return NN, far, same


def simulate_rounds(S, X, R, Cl, twin, parent, K, d_far, same_min, rounds=6):
    """What running fix_stranded's move again (on the map it wrote) would do, in memory only: each round moves the
    works that fail to the median spot of their non-failing neighbours in those neighbours' main cluster. Returns
    [(round, failing before the round)] and the final fail count. Nothing is written."""
    X, R, Cl = X.copy(), R.copy(), Cl.copy()
    log = []
    for rd in range(1, rounds + 1):
        NN, far, same = neighbour_stats(S, X, R, twin, K)
        f = (far > d_far) & (same < same_min) & ~twin
        log.append([rd, int(f.sum())])
        if not f.any():
            break
        for i in np.where(f)[0]:
            good = [j for j in NN[i] if not f[j]] or list(NN[i])
            c = collections.Counter(Cl[good].tolist()).most_common(1)[0][0]
            X[i] = np.median(X[[j for j in good if Cl[j] == c]], axis=0)
            Cl[i], R[i] = c, parent[c]
    return log


def margin(far, same, d_far, same_min):
    return np.maximum(0, d_far - far) / d_far + np.maximum(0, same - same_min) / (1 - same_min)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", help="also save ids, the K nearest works and region and cluster per work (npz) here")
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent.parent))
    a = ap.parse_args()
    root = pathlib.Path(a.root)
    spec = importlib.util.spec_from_file_location("fix_stranded", root / "scripts" / "corpus" / "fix_stranded.py")
    fx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fx)
    K, D_FAR, SAME_MIN = fx.K, fx.D_FAR, fx.SAME_MIN

    m = json.load(open(root / "corpus" / "map.json"))
    items = load_items(root)
    its = m["items"]
    ids = [o["id"] for o in its]
    W = root / "corpus" / "work"
    emb = m["meta"]["embedding"]
    sid = json.load(open(W / (emb[:-4] + ".ids.json")))
    sid = sid if isinstance(sid, list) else sid["ids"]
    row = {i: n for n, i in enumerate(sid)}
    S = np.load(W / emb).astype(np.float32)[[row[i] for i in ids]]
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    lensA = np.array([items[i]["lens"] for i in ids])
    fitA = np.array([bool(o.get("fit")) for o in its])
    for L in set(lensA.tolist()):
        S[lensA == L] -= S[(lensA == L) & fitA].mean(0)
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    X = np.array([[o["x"], o["y"]] for o in its])
    R = np.array([o["region"] for o in its])
    twin = np.array([bool(items[i].get("twin_of")) for i in ids])
    NN, far, same = neighbour_stats(S, X, R, twin, K)
    if a.dump:
        np.savez(a.dump, ids=np.array(ids), NN=NN, R=R, C=np.array([o["cluster"] for o in its]), far=far, same=same)
    fail = (far > D_FAR) & (same < SAME_MIN) & ~twin

    moved = {mv["id"] for mv in json.load(open(W / "stranded.json"))["moves"]}
    atlas = load_atlas(root)
    aidx = {i: k for k, i in enumerate(atlas["items"]["id"])}
    sr = signal_rank(atlas)
    top = set(top_signal(atlas, 500))
    rname = {r["id"]: r["name"] for r in atlas["regions"]}

    def row_of(i):
        k = aidx[ids[i]]
        nbr = collections.Counter(int(R[j]) for j in NN[i]).most_common(2)
        return {"id": ids[i], "title": title(atlas, k)[:140], "source": items[ids[i]]["source_label"],
                "region": int(R[i]), "region_name": rname[int(R[i])], "far": round(float(far[i]), 3),
                "same": round(float(same[i]), 2), "margin": round(float(mg[i]), 3), "moved_by_fix": ids[i] in moved,
                "neighbour_regions": [[r, c] for r, c in nbr],
                "neighbours_moved_by_fix": int(sum(ids[j] in moved for j in NN[i])),
                "fails_old_check": bool(fail_old[i]),
                "in_top500": k in top,
                "signal_rank": list(sr[k][1:]) if k in sr else None}

    mg = margin(far, same, D_FAR, SAME_MIN)
    # the old check's metric, as scripts/corpus/check_stranded.py computes it: the map's centred CORAL space, no
    # twin rule, same thresholds. fix_stranded.py chose the raw space on purpose (the word "face" problem)
    cid = json.load(open(W / "emb-gemma-rich-full.ids.json"))
    cid = cid if isinstance(cid, list) else cid["ids"]
    crow = {i: n for n, i in enumerate(cid)}
    C = np.load(W / "space-gemma-rich-full-coral0.3.npy").astype(np.float32)[[crow[i] for i in ids]]
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    _, far_o, same_o = neighbour_stats(C, X, R, np.zeros(len(ids), bool), K)
    fail_old = (far_o > D_FAR) & (same_o < SAME_MIN)
    fails = [row_of(i) for i in np.where(fail)[0]]
    fails.sort(key=lambda r: -r["far"])
    top_i = [i for i in range(len(ids)) if aidx[ids[i]] in top and not twin[i] and not fail[i]]
    near = sorted(top_i, key=lambda i: mg[i])[:30]
    # the old check's metric (scripts/corpus/check_stranded.py uses the map's centred CORAL space, 0.15 / 0.2)
    out = {
        "rule": f"fix_stranded.py's rule: far > {D_FAR} and same < {SAME_MIN} with K = {K}, raw text embedding centred by source",
        "works": len(ids), "twins_skipped": int(twin.sum()),
        "fail_now": int(fail.sum()),
        "fail_now_by_region": {rname[k]: v for k, v in collections.Counter(int(R[i]) for i in np.where(fail)[0]).most_common()},
        "fail_now_moved_by_fix": sum(r["moved_by_fix"] for r in fails),
        "fail_now_with_moved_neighbours": sum(r["neighbours_moved_by_fix"] > 0 for r in fails),
        "fail_old_check": int(fail_old.sum()),
        "fail_old_check_in_top500": int(sum(fail_old[i] and aidx[ids[i]] in top for i in range(len(ids)))),
        "fail_both": int((fail & fail_old).sum()),
        "fails_old_top500": [row_of(i) for i in np.where(fail_old)[0] if aidx[ids[i]] in top],
        "fail_now_in_top500": sum(aidx[r["id"]] in top for r in fails),
        "far_percentiles": {p: round(float(np.percentile(far[~twin], p)), 4) for p in (50, 90, 99)},
        "moved_by_fix": len(moved),
        "fails": fails,
        "near_misses_top500": [row_of(i) for i in near],
        "top500_rule": "q = (rank - 0.5) / n inside the work's own series (event, venue and year, HN, podcast quarter); the 500 smallest q",
    }
    parent = {c["id"]: c["parent"] for c in m["clusters"] if c["level"] == "cluster"}
    Cl = np.array([o["cluster"] for o in its])
    out["second_pass"] = simulate_rounds(S, X, R, Cl, twin, parent, K, D_FAR, SAME_MIN)
    out["second_pass_note"] = "in memory only: [round, works failing at the start of that round] if fix_stranded's move ran again on its own output"
    print("rounds:", out["second_pass"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stranded-after.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("fail now:", out["fail_now"], "of", len(ids), "| of them moved by the fix:", out["fail_now_moved_by_fix"],
          "| in top 500:", out["fail_now_in_top500"])
    print("old check:", out["fail_old_check"], "in top 500:", out["fail_old_check_in_top500"], "both:", out["fail_both"],
          "| fails with a moved neighbour:", out["fail_now_with_moved_neighbours"])
    print("far p50/p90/p99:", out["far_percentiles"])
    for r in fails[:15]:
        print(f"  {r['id']:7s} far {r['far']:.2f} same {r['same']:.2f} r{r['region']} {r['title'][:70]}")
    print("nearest misses in top 500:")
    for r in out["near_misses_top500"][:10]:
        print(f"  {r['id']:7s} m {r['margin']:.2f} far {r['far']:.2f} same {r['same']:.2f} r{r['region']} {r['title'][:70]}")


if __name__ == "__main__":
    main()
