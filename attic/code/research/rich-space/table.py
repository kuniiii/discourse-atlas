"""Print results.json as a markdown table (one row per variant, grouped).

  .venv/bin/python -I table.py [--lens talks,news,yc]   extra per-lens columns: other-lens share / region agreement
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json")))
extra = sys.argv[sys.argv.index("--lens") + 1].split(",") if "--lens" in sys.argv else []
rnd = R.pop("_random")
cols = ["paper other-lens", "paper phrase", "paper region", "all other-lens", "all region", "x-lens region", "useful mix",
        "region lift (all)"]
cols += [f"{L} other/region" for L in extra]
print("| variant | " + " | ".join(cols) + " |")
print("|---|" + "---:|" * len(cols))
order = ["base", "shapes", "blends", "align", "lift", "csls", "talks", "hn", "combo", "gemma", "models"]
for g in order:
    for name, v in R.items():
        if v["group"] != g:
            continue
        s = v["scores"]
        r, a = s["research"], s["all"]
        cells = [r["other_lens"], r["phrase"], r["region"], a["other_lens"], a["region"], a["region_xlens"], a["useful_mix"]]
        row = [f"{100 * c:.1f}" for c in cells] + [f"{a.get('region_lift', 0):.2f}"] + [f"{100 * s[L]['other_lens']:.0f} / {100 * s[L]['region']:.0f}" for L in extra]
        print(f"| {name} | " + " | ".join(row) + " |")
print(f"| random neighbours | {100 * rnd['research']['other_lens']:.1f} | {100 * rnd['research']['phrase']:.1f} | "
      f"{100 * rnd['research']['region']:.1f} | {100 * rnd['all']['other_lens']:.1f} | {100 * rnd['all']['region']:.1f} | | | |")
