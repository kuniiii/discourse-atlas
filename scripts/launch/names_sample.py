"""The names checker's input (data-embarrassments, 5 Dec 2026). Read only.

meta.names_by says how the model-made names of the regions and clusters were checked; this is the input for one more
checker pass. It draws, for each of the 14 regions and 64 clusters, 16 works at random (fixed seed, works only: a
preprint on its paper is skipped) and the place's likely picks (the pick rule in short: best signal rank
inside its own series, best of each lens first, at most 2 per lens, 5 in all), next to the model-made name and
line, for a reader to judge. The judgments live in launch-checks/data-embarrassments/names-verdicts.json.

Run: .venv/bin/python scripts/launch/names_sample.py [--root DIR] [--print]
--root is the checkout whose data is read (default: this one). The untracked corpus files are not in git: from a
fresh worktree, pass the checkout that has them.
Writes launch-checks/data-embarrassments/names-sample.json.
"""
import argparse
import json
import os
import pathlib
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, load_atlas, signal_rank, title  # noqa: E402

N, SEED = 16, 20261205


def pick_proxy(lens_of, ks, sr, n=5, per_lens=2):
    """Best of each lens first (by q inside its own series), then fill, at most per_lens per lens."""
    ranked = sorted((k for k in ks if k in sr), key=lambda k: (sr[k][0], k))
    out, per = [], {}
    for k in ranked:
        if lens_of[k] not in per:
            per[lens_of[k]] = 1
            out.append(k)
    for k in ranked:
        if len(out) >= n:
            break
        if k not in out and per.get(lens_of[k], 0) < per_lens:
            per[lens_of[k]] = per.get(lens_of[k], 0) + 1
            out.append(k)
    return out[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent.parent))
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args()
    d = load_atlas(a.root)
    it = d["items"]
    twin = {x for x, _ in d["twins"]}
    creg = {c["id"]: c["region"] for c in d["clusters"]}
    sr = signal_rank(d)
    places = []
    for level, groups in (("region", d["regions"]), ("cluster", d["clusters"])):
        for g in groups:
            ks = [k for k in range(len(it["id"])) if k not in twin and
                  (creg[it["c"][k]] == g["id"] if level == "region" else it["c"][k] == g["id"])]
            rnd = random.Random(f"{SEED}-{level}-{g['id']}")
            sample = rnd.sample(ks, min(N, len(ks)))
            picks = pick_proxy(it["l"], ks, sr)

            def row(k):
                return {"id": it["id"][k], "src": d["sources"][it["s"][k]], "t": title(d, k)[:110]}
            lens_n = {}
            for k in ks:
                lens_n[it["l"][k]] = lens_n.get(it["l"][k], 0) + 1

            def prow(k):
                return {**row(k), "lens": d["lenses"][it["l"][k]], "lens_n": lens_n[it["l"][k]], "rank": list(sr[k][1:])}
            places.append({"level": level, "id": g["id"], "code": g["code"], "name": g.get("name"), "line": g.get("line"),
                           "works": len(ks), "lens_n": {d["lenses"][l]: n for l, n in sorted(lens_n.items())},
                           "sample": [row(k) for k in sample], "picks": [prow(k) for k in picks]})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "names-sample.json").write_text(json.dumps({"seed": SEED, "n": N, "names_by": d["meta"]["names_by"],
                                                       "places": places}, ensure_ascii=False, indent=1))
    if a.print:
        for p in places:
            print(f"\n## {p['level']} {p['code']} ({p['works']}) {p['name']}\n   {p['line']}")
            for r in p["sample"]:
                print(f"   - [{r['src'][:8]}] {r['t'][:95]}")
            print("   picks: " + " || ".join(f"[{r['src'][:8]}] {r['t'][:60]}" for r in p["picks"]))


if __name__ == "__main__":
    main()
