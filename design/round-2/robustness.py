"""Does the lead option's headline hold? Rising and falling phrase lists for windows ending Sep, Oct and Nov 2026
(6 months against the 12 before) and minimum weights 10, 15 and 25. Writes robustness.json.
Usage: .venv/bin/python design/round-2/robustness.py
"""
import collections, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib, render as RD  # noqa: E402


def lists(D, keep, per, end, minw, k=16):
    W, M = D["W"], D["M"]
    rec = (M >= end - 5) & (M <= end); base = (M >= end - 17) & (M <= end - 6)
    wr, wb = W[rec].sum(), W[base].sum()
    a = collections.Counter(); b = collections.Counter()
    for i in range(D["N"]):
        for p in per[i]:
            if not RD.usable(keep, p):
                continue
            if rec[i]: a[p] += W[i]
            elif base[i]: b[p] += W[i]
    ratio = {p: ((a[p] + .5) / wr) / ((b[p] + .5) / wb) for p in set(a) | set(b) if a[p] + b[p] >= 25}
    up = sorted([p for p in ratio if a[p] >= minw], key=lambda p: -ratio[p])[:k]
    dn = sorted([p for p in ratio if b[p] >= max(minw, 20)], key=lambda p: ratio[p])[:9]
    return up, dn


def main():
    D = lib.load(); keep, per = lib.phrases()
    runs = {}
    for end in (20, 21, 22):
        for mw in (10, 15, 25):
            runs[(end, mw)] = lists(D, keep, per, end, mw)
    ref_up, ref_dn = runs[(22, 15)]
    out = {"reference": "window ending Nov 2026, minimum weight 15", "runs": len(runs), "up": [], "down": []}
    for p in ref_up:
        n = sum(p in u for u, _ in runs.values())
        out["up"].append(dict(p=lib.disp(keep, p), kept_in=n))
    for p in ref_dn:
        n = sum(p in d for _, d in runs.values())
        out["down"].append(dict(p=lib.disp(keep, p), kept_in=n))
    out["up_stable"] = sum(r["kept_in"] >= 5 for r in out["up"])
    out["down_stable"] = sum(r["kept_in"] >= 5 for r in out["down"])
    json.dump(out, open(HERE / "robustness.json", "w"), indent=1)
    print(json.dumps(out, indent=0)[:2500])


if __name__ == "__main__":
    main()
