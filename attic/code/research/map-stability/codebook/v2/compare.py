#!/usr/bin/env python3
"""Compare a v2 codebook version with v1 on the same works.

  python compare.py VER pilot      the stratified pilot (representative) and the v1 no-home works
  python compare.py VER all        every work (dot)
  python compare.py VER repeat     stability: the 300 repeat works, first ask against second ask

Writes out/compare-VER-SET.json and prints a short summary. Works are dots, as on the page: a preprint of a venue
paper is not counted (its paper is). Band rules as build.py.
"""
import collections, json, pathlib, random, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import jev_v2 as R  # noqa: E402
import codebook_v2 as CB  # noqa: E402
common = R.common

BANDS = ["clear", "split", "lean", "nohome", "none"]


def probs_v2(its, ver, which="main"):
    st = R.load_store(ver, which)
    names = [n for n, _ in CB.codebook(ver)[1]]
    out = {}
    for i, r in its.items():
        h = common.text_hash(common.item_text(r))
        if h in st["answers"]:
            a = st["answers"][h]["p"]
            out[i] = [a[n] for n in names]
    return out, names


def stats(ids, P, names, its):
    K = len(names) - 1
    n = len(ids)
    b = collections.Counter(R.band(P[i], K) for i in ids)
    top = {i: max(range(K + 1), key=lambda j: P[i][j]) for i in ids}
    regs = []
    for r in range(K):
        on = [i for i in ids if top[i] == r]
        clear = sum(1 for i in on if max(P[i]) >= 0.7)
        hn = sum(1 for i in on if R.stream(its[i]) == "news")
        pool = collections.Counter()
        for i in on:
            pool[R.stream(its[i])] += its[i]["pool_weight"]
        pt = sum(pool.values())
        lean_s, lean_v = (pool.most_common(1)[0] if pool else ("", 0))
        regs.append({"name": names[r], "n_top": len(on), "clear": clear, "clear_share": round(clear / len(on), 3) if on else None,
                     "hn_raw": round(hn / len(on), 3) if on else None,
                     "pool_lean": [lean_s, round(lean_v / pt, 3) if pt else None]})
    pairs = collections.Counter()
    for i in ids:
        if R.band(P[i], K) == "split":
            o = sorted(range(K), key=lambda j: -P[i][j])[:2]
            pairs[tuple(sorted(o))] += 1
    return {"n": n, "bands": {k: b[k] for k in BANDS}, "share": {k: round(b[k] / n, 4) for k in BANDS},
            "top_lt_05": sum(1 for i in ids if max(P[i]) < 0.5),
            "none_mass": round(sum(P[i][K] for i in ids) / n, 4), "regions": regs,
            "pairs": [[names[a], names[b], v] for (a, b), v in pairs.most_common(10)]}


def main(ver, which):
    its = R.items()
    P1 = R.v1_probs(its)
    n1 = common.names("main")
    P2, n2 = probs_v2(its, ver, "repeat" if which == "repeat" else "main")
    K1, K2 = len(n1) - 1, len(n2) - 1
    dots = [i for i, r in its.items() if not r.get("twin_of")]
    if which == "repeat":
        S = json.load(open(R.OUT / "sample.json"))
        Pa, _ = probs_v2(its, ver, "main")
        ids = [i for i in S["repeat"] if i in P2 and i in Pa]
        ta = {i: max(range(K2 + 1), key=lambda j: Pa[i][j]) for i in ids}
        tb = {i: max(range(K2 + 1), key=lambda j: P2[i][j]) for i in ids}
        same = sum(ta[i] == tb[i] for i in ids) / len(ids)
        tv = sum(0.5 * sum(abs(a - b) for a, b in zip(Pa[i], P2[i])) for i in ids) / len(ids)
        try:
            from sklearn.metrics import adjusted_rand_score as ari
            a = round(float(ari([ta[i] for i in ids], [tb[i] for i in ids])), 3)
        except Exception:  # noqa: BLE001
            a = None
        res = {"n": len(ids), "top1_same": round(same, 4), "tv": round(tv, 4), "ari": a}
        print(json.dumps(res))
        json.dump(res, open(R.OUT / f"compare-{ver}-repeat.json", "w"), indent=1)
        return
    if which == "pilot":
        S = json.load(open(R.OUT / "sample.json"))
        rep, nh = S["strat"], S["nohome"]
    else:
        rep, nh = dots, [i for i in dots if R.band(P1[i], K1) in ("nohome", "none")]
    miss = [i for i in set(rep) | set(nh) if i not in P2]
    assert not miss, f"{len(miss)} works have no {ver} answer"
    s1, s2 = stats(rep, P1, n1, its), stats(rep, P2, n2, its)
    # where the v1 no-home works go
    nb = collections.Counter(R.band(P2[i], K2) for i in nh)
    ntop = collections.Counter(n2[max(range(K2 + 1), key=lambda j: P2[i][j])] for i in nh if R.band(P2[i], K2) in ("clear", "lean", "split"))
    # crosswalk on the representative set
    cw = collections.defaultdict(collections.Counter)
    for i in rep:
        a = n1[max(range(K1 + 1), key=lambda j: P1[i][j])]
        b = n2[max(range(K2 + 1), key=lambda j: P2[i][j])]
        cw[a][b] += 1
    cross = {a: [[b, v, round(v / sum(c.values()), 3)] for b, v in c.most_common(4)] for a, c in cw.items()}
    # examples for each v2 region: 4 random members from the whole asked set (titles), to read by eye
    rng = random.Random(1)
    asked = sorted(set(rep) | set(nh))
    ex = {}
    for r in range(K2):
        on = [i for i in asked if max(range(K2 + 1), key=lambda j: P2[i][j]) == r]
        ex[n2[r]] = [f"{its[i]['title'][:90]} ({R.stream(its[i])}, {P2[i][r]:.2f})" for i in rng.sample(on, min(4, len(on)))]
    nh_left = [i for i in nh if R.band(P2[i], K2) in ("nohome", "none")]
    ex_left = [f"{its[i]['title'][:90]} ({R.stream(its[i])}; " + ", ".join(f"{n2[j][:22]} {P2[i][j]:.2f}" for j in sorted(range(K2 + 1), key=lambda j: -P2[i][j])[:2]) + ")"
               for i in rng.sample(nh_left, min(15, len(nh_left)))]
    res = {"ver": ver, "set": which, "v1": s1, "v2": s2,
           "nohome_v1": {"n": len(nh), "v2_bands": {k: nb[k] for k in BANDS}, "v2_home": ntop.most_common()},
           "cross": cross, "examples": ex, "still_no_home": ex_left}
    json.dump(res, open(R.OUT / f"compare-{ver}-{which}.json", "w"), indent=1)
    # summary
    print(f"== {ver} on {which}: representative works {s1['n']}")
    print("band      v1      v2")
    for k in BANDS:
        print(f"{k:8} {100 * s1['share'][k]:5.1f}%  {100 * s2['share'][k]:5.1f}%")
    print(f"top<0.5  {100 * s1['top_lt_05'] / s1['n']:5.1f}%  {100 * s2['top_lt_05'] / s2['n']:5.1f}%   none mass {s1['none_mass']} {s2['none_mass']}")
    print("v2 regions: n_top, clear-cut, HN raw, pooled lean")
    for r in s2["regions"]:
        print(f"  {r['name'][:44]:44} {r['n_top']:5} {r['clear_share']}  hn {r['hn_raw']}  {r['pool_lean']}")
    print("v1 fuzziest:", [(a[:18], b[:18], v) for a, b, v in s1["pairs"][:6]])
    print("v2 fuzziest:", [(a[:18], b[:18], v) for a, b, v in s2["pairs"][:6]])
    print(f"v1 no-home works ({len(nh)}) in v2:", dict(nb), "homes:", ntop.most_common(8))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
