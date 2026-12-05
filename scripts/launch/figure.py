"""One picture of the data checks (data-embarrassments, 5 Dec 2026), drawn from the same JSON files as the shelf page.

Run: .venv/bin/python scripts/launch/figure.py   (writes launch-checks/data-embarrassments/summary.png)
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT  # noqa: E402

INK, SUB, OK, WARN, BAD, ACC = "#1e2030", "#5c5f77", "#40a02b", "#df8e1d", "#d20f39", "#1e66f5"


def main():
    L = lambda n: json.loads((OUT / n).read_text())
    st, nv, pe, lk, rp = L("stranded-after.json"), L("names-verdicts.json"), L("pick-evidence.json"), L("links.json"), L("repeats.json")
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK, "axes.labelcolor": INK,
                         "xtick.color": SUB, "ytick.color": SUB, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(2, 3, figsize=(13, 7), dpi=110)
    fig.suptitle("Data checks before launch, 5 Dec 2026 (branch advisor/data-embarrassments)", x=0.01, ha="left", fontsize=14, color=INK, weight="bold")

    a = ax[0, 0]
    r = st["second_pass"]
    a.plot([x for x, _ in r], [y for _, y in r], "o-", color=ACC)
    for x, y in r:
        a.annotate(str(y), (x, y), textcoords="offset points", xytext=(0, 6), ha="center", color=INK)
    a.set_title(f"Stranded: {st['fail_now']} fail after the fix\n(old check: {st['fail_old_check']}); rounds of the same move", loc="left", fontsize=10)
    a.set_xlabel("round (in memory)")

    a = ax[0, 1]
    from collections import Counter
    v = Counter(x[0] for x in nv["verdicts"].values())
    ks = ["ok", "partly", "grab bag", "misleading"]
    a.barh(ks[::-1], [v[k] for k in ks[::-1]], color=[BAD, BAD, WARN, OK])
    for i, k in enumerate(ks[::-1]):
        a.text(v[k] + 0.5, i, str(v[k]), va="center", color=INK)
    a.set_title(f"Names checker: {len(nv['verdicts'])} model-made names\n(verdicts by a model, one reader)", loc="left", fontsize=10)

    a = ax[0, 2]
    bl = sorted(pe["by_lens"].items(), key=lambda x: x[1]["off"] / x[1]["picks"])
    a.barh([k for k, _ in bl], [100 * x["off"] / x["picks"] for _, x in bl], color=WARN)
    for i, (k, x) in enumerate(bl):
        a.text(100 * x["off"] / x["picks"] + 0.5, i, f"{x['off']} of {x['picks']}", va="center", color=INK)
    a.set_xlabel("% of likely picks off topic")
    a.set_title(f"Likely picks: {pe['off']} of {pe['picks']} off topic,\n{pe['places_clean']} of {pe['places']} places clean", loc="left", fontsize=10)

    a = ax[1, 0]
    fl = pe["floors"]
    a.plot([f["floor"] for f in fl], [f["off_dropped"] for f in fl], "o-", color=OK, label="off-topic dropped")
    a.plot([f["floor"] for f in fl], [f["good_dropped"] for f in fl], "o-", color=BAD, label="good dropped")
    a.set_xlabel("floor (share of 15 text neighbours in the place)")
    a.legend(frameon=False)
    a.set_title(f"Text evidence as a floor (AUC {pe['auc']:.2f})", loc="left", fontsize=10)

    a = ax[1, 1]
    kinds = rp["counts"]["groups_by_kind"]
    kk = sorted(kinds, key=kinds.get)
    a.barh(kk, [kinds[k] for k in kk], color=ACC)
    for i, k in enumerate(kk):
        a.text(kinds[k] + 0.2, i, str(kinds[k]), va="center", color=INK)
    a.set_title(f"Repeats: {sum(kinds.values())} groups, {rp['counts']['not_works']} entries not works", loc="left", fontsize=10)
    a.tick_params(axis="y", labelsize=8)

    a = ax[1, 2]
    res = lk["results"]
    g = Counter(x["group"] for x in res if x["ok"] is True)
    gk = sorted(g)
    a.barh(gk, [g[k] for k in gk], color=OK)
    for i, k in enumerate(gk):
        a.text(g[k] + 0.5, i, str(g[k]), va="center", color=INK)
    hn = [x for x in res if x["group"] == "hn_november" and x.get("points_then")]
    mx = max(hn, key=lambda x: abs(x["points_now"] - x["points_then"]) / x["points_then"])
    a.set_title(f"Links: {sum(g.values())} of {len(res)} alive\nNov HN points drift at most {100 * (mx['points_now'] - mx['points_then']) / mx['points_then']:+.1f}% since 2 Dec", loc="left", fontsize=10)

    fig.tight_layout()
    fig.savefig(OUT / "summary.png", facecolor="white")
    print("wrote", OUT / "summary.png")


if __name__ == "__main__":
    main()
