"""Markdown tables: every suite number of D's runs next to the baseline's, and the quality numbers.

  .venv/bin/python -I research/map-stability/alternatives/D-topics-phrases/table.py [NAME ...]
"""
import json, os, sys

STUDY = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(STUDY, "results")
SUITES = ("S1", "S2", "S3", "S4", "S5", "S5k")


def load(name):
    f = os.path.join(RES, name + ".json")
    return json.load(open(f)) if os.path.exists(f) else None


def fmt(x, nd=3):
    return "" if x is None else f"{x:.{nd}f}"


def suite_table(names):
    J = {n: load(n) for n in ["baseline"] + names}
    print("| Level | Suite | Method | ARI | NMI | TV | Jaccard 0.6 | Move | ARI per run |")
    print("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |")
    for lv in ("region", "cluster"):
        for s in SUITES:
            for n, j in J.items():
                if not j or lv not in j["levels"] or s not in j["levels"][lv]["suites"]:
                    continue
                S = j["levels"][lv]["suites"][s]
                m = S["mean"]
                runs = ", ".join(f"{r['ari']:.3f}" for r in S["runs"].values())
                print(f"| {lv} | {s} | {n} | {fmt(m.get('ari'))} | {fmt(m.get('nmi'))} | {fmt(m.get('tv'))} | "
                      f"{fmt(m.get('jaccard06'))} | {fmt(m.get('disp_median'))} | {runs} |")


def quality_table(names):
    J = {n: load(n) for n in ["baseline"] + names}
    keys = ("k", "distinct_median", "distinct_min", "top3_coverage_median", "top3_coverage_min", "one_sided_max",
            "one_sided_max_stream", "one_sided_max_unweighted", "one_sided_max_unweighted_stream",
            "groups_75pct_one_stream", "size_entropy", "size_min_share", "size_max_share", "unclear", "unclear_w")
    print("| Level | Method | " + " | ".join(keys) + " |")
    print("| --- | --- | " + " | ".join("---:" for _ in keys) + " |")
    for lv in ("region", "cluster"):
        for n, j in J.items():
            if not j or lv not in j["levels"]:
                continue
            q = j["levels"][lv]["quality"]
            print(f"| {lv} | {n} | " + " | ".join(str(q.get(k)) for k in keys) + " |")


def persistence(names):
    for n in ["baseline"] + names:
        j = load(n)
        if not j:
            continue
        for lv, L in j["levels"].items():
            P = L["persistence"]
            held = [p for p in P if p.get("min_all") is not None and p["min_all"] >= 0.6]
            print(f"{n} {lv}: {len(held)} of {len(P)} groups keep a partner at Jaccard 0.6 in every run: "
                  + "; ".join(p["label"] for p in held))


if __name__ == "__main__":
    names = sys.argv[1:] or ["D-topics-phrases"]
    suite_table(names)
    print()
    quality_table(names)
    print()
    persistence(names)
