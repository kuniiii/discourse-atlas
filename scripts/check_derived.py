"""Sanity checks for data/derived/: counts match data/README.md, every id exists, no NaN or
infinity anywhere, values in range, total size under 8 MB. Exits non-zero on the first failed group.

Run: .venv/bin/python scripts/check_derived.py
"""
import json
import math
import sys
from collections import Counter

from common import DATA, DERIVED, LENSES, load_currents, load_items, load_themes

FILES = ["items.json", "abstracts.json", "news_text.json", "layout.json", "layout_titles.json",
         "neighbors.json", "terms.json", "theme_terms.json", "currents_index.json", "space_eval.json"]
failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)
    return cond


def no_bad_numbers(name):
    def bad(x):
        raise ValueError(f"{name}: non-finite constant {x}")
    obj = json.load(open(DERIVED / name), parse_constant=bad)

    def walk(o, path):
        if isinstance(o, float):
            check(math.isfinite(o), f"{name}: non-finite at {path}")
        elif isinstance(o, dict):
            for k, v in o.items():
                walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for k, v in enumerate(o):
                walk(v, f"{path}[{k}]")
    walk(obj, "$")
    return obj


def main():
    src = load_items()
    src_ids = {r["id"] for r in src}
    lens_of = {r["id"]: r["_lens"] for r in src}
    data = {f: no_bad_numbers(f) for f in FILES}

    # items
    items = data["items.json"]
    ids = [i["id"] for i in items]
    check(len(ids) == len(set(ids)) == 4907, f"items: {len(ids)} ids, {len(set(ids))} unique")
    check(set(ids) == src_ids, "items: ids differ from data/*.jsonl")
    by_lens = Counter(i["lens"] for i in items)
    check(by_lens == {"talks": 1359, "research": 2591, "news": 957}, f"items per lens {by_lens}")
    lab = Counter(i["source_label"] for i in items if i["lens"] == "research")
    check(lab == {"CHI": 791, "PACM HCI": 199, "UIST": 196, "DIS": 169, "IUI": 169, "C&C": 72, "arXiv": 995},
          f"research venues {lab}")
    check(sum(1 for i in items if i["cites"] is not None) == 1596, "cites count != 1596")
    check(sum(1 for i in items if i["hn_points"] is not None) == 731, "hn points != 731")
    check(all(i["hn_points"] is None or i["hn_points"] >= 150 for i in items), "HN item under 150 points")
    check(all(i["month"] == i["date"][:7] for i in items), "month != date[:7]")
    check(all("points)" not in (i["clean_title"] or "") for i in items), "points left in a clean_title")
    themes = load_themes()
    check(all(i["theme"] is None or i["theme"] in themes for i in items), "unknown theme key")
    check([i["id"] for i in items if i["theme"] is None] == ["R1728"], "unassigned items != [R1728]")
    check(all(i["url"] for i in items), "item without url")

    # abstracts / news_text
    check(set(data["abstracts.json"]) == {i for i in ids if lens_of[i] == "research"}, "abstracts keys != research ids")
    check(set(data["news_text.json"]) <= {i for i in ids if lens_of[i] == "news"}, "news_text has non-news ids")

    # layouts
    for f in ["layout.json", "layout_titles.json"]:
        lay = data[f]
        pts = lay["points"]
        check(set(pts) | set(lay["unplaced"]) == src_ids and not (set(pts) & set(lay["unplaced"])),
              f"{f}: points + unplaced != all ids")
        check(all(0 <= v <= 1 for p in pts.values() for v in p) and all(len(p) == 2 for p in pts.values()),
              f"{f}: coordinate outside 0..1")
        check(len(lay["unplaced"]) < 100, f"{f}: {len(lay['unplaced'])} unplaced")

    # neighbors
    nb = data["neighbors.json"]["items"]
    check(set(nb) == src_ids, "neighbors: keys != all ids")
    for i, d in nb.items():
        for L, lst in d.items():
            check(L != lens_of[i] and L in LENSES, f"neighbors: {i} lists its own lens {L}")
            check(len(lst) <= 5, f"neighbors: {i} {L} has {len(lst)}")
            check(all(j in src_ids and lens_of[j] == L for j, _ in lst), f"neighbors: {i} {L} bad id")
            sims = [s for _, s in lst]
            check(sims == sorted(sims, reverse=True) and all(-1 <= s <= 1.0001 for s in sims),
                  f"neighbors: {i} {L} sims not sorted or out of range")
    check(sum(1 for d in nb.values() if d) > 4800, "neighbors: fewer than 4800 items have lists")

    # terms
    t = data["terms.json"]
    check(all(t["top"][L] and t["distinctive"][L] for L in LENSES), "terms: empty lens list")
    check(all(d["z"] >= 1.96 for L in LENSES for d in t["distinctive"][L]), "terms: z under 1.96 listed")
    check(all(0 < d["share"] <= 1 for L in LENSES for d in t["top"][L]), "terms: share out of range")
    tt = data["theme_terms.json"]["themes"]
    check(set(tt) == set(themes) and len(tt) == 59, f"theme_terms: {len(tt)} themes")

    # currents index
    ci = data["currents_index.json"]
    cur = load_currents()["currents"]
    check(len(ci["currents"]) == len(cur) == 14, "currents_index: not 14 currents")
    check(ci["checks"]["counts_match_currents_json"], f"currents_index: {ci['checks']['problems'][:3]}")
    for c, s in zip(ci["currents"], cur):
        check(c["key_ids"] == s["key_ids"], f"current {c['index']}: key ids differ")
        check(all(j in src_ids for L in LENSES for j in c["ids"][L]), f"current {c['index']}: unknown id")
        check(all(lens_of[j] == L for L in LENSES for j in c["ids"][L]), f"current {c['index']}: id in wrong lens")
        check(all(0 <= v <= 1 for L in LENSES for v in c["share_by_period"][L].values()),
              f"current {c['index']}: share out of range")
        for L in LENSES:
            n_items = sum(1 for i in items if i["lens"] == L and c["index"] in i["currents"])
            check(n_items == c["counts"][L], f"current {c['index']} {L}: items.json says {n_items}")
    for L in LENSES:
        den = ci["denominators"]["by_period"][L]
        check(sum(den.values()) == by_lens[L], f"denominators {L} do not add up")
        tsum = sum(r["count"] for r in ci["themes"].values() if r["lens"] == L)
        check(tsum + (1 if L == "research" else 0) == by_lens[L], f"theme counts {L} + unassigned != lens total")

    # size
    total = sum((DERIVED / f).stat().st_size for f in FILES)
    check(total < 8 * 1024 * 1024, f"derived files total {total / 1e6:.1f} MB")
    print(f"checked {len(FILES)} files, {total / 1e6:.2f} MB")
    if failures:
        print("FAILED:")
        for f in failures[:40]:
            print("  ", f)
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
