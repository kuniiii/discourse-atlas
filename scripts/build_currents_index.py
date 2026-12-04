"""currents_index.json: per current (and per theme), its items per lens, counts per lens and
period, and the SHARE of each lens-period that falls in it.

The share is the honest way to show change over time here: the sampling is uneven (talks cluster
at conference dates, news covers only 2026-H2, arXiv only the last 120 days), so raw counts per
half-year are not trends. share = items of the lens in that period that are in the current /
all items of the lens in that period (the denominators are in "denominators").

Run after build_items.py: .venv/bin/python scripts/build_currents_index.py
"""
from collections import Counter, defaultdict

from common import LENSES, PERIODS, dump, load_currents, load_themes
from space import load_derived


def shares(counts, denom):
    return {k: round(counts.get(k, 0) / denom[k], 4) for k in sorted(denom) if denom[k] > 0}


def main():
    items, _, _ = load_derived()
    byid = {it["id"]: it for it in items}
    themes = load_themes()
    cur = load_currents()

    den_p = {L: Counter(it["period"] for it in items if it["lens"] == L) for L in LENSES}
    den_m = {L: Counter(it["month"] for it in items if it["lens"] == L) for L in LENSES}
    den_all = Counter(it["lens"] for it in items)

    def block(ids_by_lens):
        out = {"counts": {}, "by_period": {}, "share_by_period": {}, "share_of_lens": {},
               "by_month": {}, "share_by_month": {}}
        for L in LENSES:
            ids = ids_by_lens.get(L, [])
            cp = Counter(byid[i]["period"] for i in ids)
            cm = Counter(byid[i]["month"] for i in ids)
            out["counts"][L] = len(ids)
            out["share_of_lens"][L] = round(len(ids) / den_all[L], 4)
            out["by_period"][L] = {p: cp.get(p, 0) for p in PERIODS if den_p[L].get(p)}
            out["share_by_period"][L] = shares(cp, den_p[L])
            out["by_month"][L] = {m: cm.get(m, 0) for m in sorted(den_m[L])}
            out["share_by_month"][L] = shares(cm, den_m[L])
        return out

    currents = []
    problems = []
    for ci, c in enumerate(cur["currents"]):
        ids_by_lens = defaultdict(list)
        themes_by_lens = defaultdict(list)
        for tk in c["themes"]:
            L = tk.split(":")[0]
            themes_by_lens[L].append(tk)
            ids_by_lens[L] += themes[tk]["ids"]
        for L in ids_by_lens:
            ids_by_lens[L] = sorted(set(ids_by_lens[L]), key=lambda i: int(i[1:]))
        b = block(ids_by_lens)
        # the counts must match what currents.json states
        for L in LENSES:
            if b["counts"][L] != c["counts"].get(L, 0):
                problems.append(f"current {ci} {L} count {b['counts'][L]} != {c['counts'].get(L, 0)}")
            src_bp = c["by_period"].get(L, {})
            for p, n in src_bp.items():
                if b["by_period"][L].get(p, 0) != n:
                    problems.append(f"current {ci} {L} {p} {b['by_period'][L].get(p, 0)} != {n}")
        key_ids = list(c["key_ids"])
        currents.append({
            "index": ci, "name": c["name"], "line": c["line"], "trajectory": c["trajectory"],
            "themes": c["themes"], "themes_by_lens": {L: themes_by_lens.get(L, []) for L in LENSES},
            "key_ids": key_ids,
            "key_ids_by_lens": {L: [i for i in key_ids if byid[i]["lens"] == L] for L in LENSES},
            "ids": {L: ids_by_lens.get(L, []) for L in LENSES},
            **b,
        })

    theme_rows = {}
    for key, t in themes.items():
        b = block({t["lens"]: t["ids"]})
        L = t["lens"]
        in_cur = [ci for ci, c in enumerate(cur["currents"]) if key in c["themes"]]
        theme_rows[key] = {"name": t["name"], "lens": L, "currents": in_cur, "count": b["counts"][L],
                           "by_period": b["by_period"][L], "share_by_period": b["share_by_period"][L],
                           "share_of_lens": b["share_of_lens"][L], "by_month": b["by_month"][L],
                           "share_by_month": b["share_by_month"][L]}
        if dict(t["by_period"]) != {p: n for p, n in b["by_period"][L].items() if n}:
            problems.append(f"theme {key} by_period differs from source")

    outside = {L: sorted((it["id"] for it in items if it["lens"] == L and not it["currents"]),
                         key=lambda i: int(i[1:])) for L in LENSES}
    out = {
        "what": "Per current and per theme (both grouped by a model): item ids per lens, counts per lens, "
                "period and month, and the share of each lens-period (and lens-month) that falls in it.",
        "script": "scripts/build_currents_index.py",
        "params": {"share": "items of the lens in that period in the current / all items of the lens in "
                            "that period; denominators below",
                   "periods": "half-years from the item date (H1 = Jan to Jun)",
                   "note": "every theme is in at most one current; the three 'Other' themes and "
                           "research:8 are in none, and R1728 has no theme"},
        "denominators": {"by_period": {L: {p: den_p[L][p] for p in PERIODS if den_p[L].get(p)} for L in LENSES},
                         "by_month": {L: dict(sorted(den_m[L].items())) for L in LENSES},
                         "by_lens": {L: den_all[L] for L in LENSES}},
        "currents": currents,
        "themes": theme_rows,
        "outside_currents": {"counts": {L: len(v) for L, v in outside.items()},
                             "share_of_lens": {L: round(len(v) / den_all[L], 4) for L, v in outside.items()},
                             "themes": sorted(k for k in themes if not any(k in c["themes"] for c in cur["currents"]))},
        "checks": {"counts_match_currents_json": not problems, "problems": problems},
    }
    dump(out, "currents_index.json")
    print("currents", len(currents), "problems", problems[:5])
    print("outside currents", out["outside_currents"]["counts"], out["outside_currents"]["themes"])
    c0 = currents[0]
    print(c0["name"], c0["counts"], c0["share_by_period"])


if __name__ == "__main__":
    main()
