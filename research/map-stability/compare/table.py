"""Collect the comparison numbers from results/*.json into compare/table.json (and print them).

One row per alternative at the level each one proposes, plus the baseline. Every number is read from the harness
JSONs; nothing is typed in by hand. A suite the method did not run is None.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(HERE), "results")
SUITES = ["S1", "S2", "S3", "S4", "S5", "S5k"]
ROWS = [
    ("baseline", "baseline", "region"),
    ("A jevfill", "A-codebook-jev", "jevfill"),
    ("A twin", "A-codebook-jev", "twin"),
    ("A distil", "A-codebook-jev", "distil"),
    ("B soft", "B-discover-freeze", "region"),
    ("B vote", "B-discover-freeze", "region_vote"),
    ("C average", "C-consensus-partial", "region"),
    ("C spectral", "C-consensus-partial", "region-spectral"),
    ("D nmf", "D-topics-phrases", "region"),
    ("D binary", "D-topics-phrases-binary", "region"),
    ("E supported", "E-persistent-granularity", "supported"),
    ("E k14", "E-persistent-granularity", "k14"),
]
QK = ["k", "distinct_median", "top3_coverage_median", "one_sided_max", "one_sided_max_stream",
      "one_sided_max_unweighted", "groups_75pct_one_stream", "size_entropy", "unclear", "unclear_w", "none_share"]


def row(label, name, level, prefix=""):
    f = os.path.join(RES, prefix + name + ".json")
    if not os.path.exists(f):
        return None
    d = json.load(open(f))
    L = d["levels"].get(level)
    if L is None:
        return None
    out = {"label": label, "file": name, "level": level, "quality": {k: L["quality"].get(k) for k in QK},
           "suites": {}, "runs": {}}
    for s in SUITES:
        m = L["suites"].get(s)
        if m:
            out["suites"][s] = {k: m["mean"].get(k) for k in ("ari", "nmi", "tv", "jaccard06", "disp_median")}
            out["runs"][s] = {r: v.get("ari") for r, v in m["runs"].items()}
    out["labels"] = L.get("labels")
    return out


if __name__ == "__main__":
    rows = [r for r in (row(*x) for x in ROWS) if r]
    json.dump(rows, open(os.path.join(HERE, "table.json"), "w"), indent=1)
    f = lambda v: "  -  " if v is None else f"{v:.3f}"
    print("ARI by suite")
    for r in rows:
        print(f"{r['label']:13s} k={r['quality']['k']:>3}", " ".join(f(r["suites"].get(s, {}).get("ari")) for s in SUITES))
    print("TV / J0.6 / move")
    for r in rows:
        print(f"{r['label']:13s}", " | ".join(
            "/".join(f(r["suites"].get(s, {}).get(k)) for k in ("tv", "jaccard06", "disp_median")) for s in SUITES))
    print("quality")
    for r in rows:
        q = r["quality"]
        print(f"{r['label']:13s}", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in q.items()})
