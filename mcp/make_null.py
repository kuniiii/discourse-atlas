"""The two ends of "how near is this to the map": mcp/null/<area>.json.

  python make_null.py --area ai-discourse

Zero: texts about something else, null/unrelated.txt (bread, beehives, dry stone walls; written for this), one, two,
five or twelve sentences at a time. One: the field's own new works, the ones in the daily feed that the map has never
seen, cut to about the same length. For each text the mean cosine of its ten nearest works is kept, per length, since a
paragraph comes closer to everything than a title does. The file holds numbers only, none of the texts."""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atlas_mcp import answer, area, embed  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--area", required=True)
a = ap.parse_args()
A = area.load(a.area)
HERE = os.path.dirname(os.path.abspath(__file__))
NEW = list(range(A.n_map, len(A.items)))


def cut(t, n):
    t = answer.clean(t)
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0]


def closest(texts, rows=None):
    """Mean cosine of the ten nearest works; a feed work is left out of its own ten."""
    out = []
    for k, v in enumerate(embed.embed(texts)):
        s = A.E[:A.n_map][A.has[:A.n_map]] @ v
        out.append(round(float(np.sort(s)[-10:].mean()), 4))
    return sorted(out)


odd = [l.strip() for l in open(os.path.join(HERE, "null", "unrelated.txt")) if l.strip()]
new = [A.items[n] for n in NEW]
long = [answer.clean(f"{r['title']}. {r['text']}") for r in new if len(r["text"]) > 500]
runs = lambda k: [" ".join(odd[i:i + k]) for i in range(0, len(odd) - k + 1, max(1, k // 2))]
sets = [("one sentence", odd, [r["title"] for r in new])]
for k in (2, 5, 12):
    L = int(np.median([len(t) for t in runs(k)]))
    sets.append((f"{k} sentences", runs(k), [cut(t, L) for t in long if len(t) >= .8 * L]))
out = []
for name, other, field in sets:
    v, f = closest(other), closest(field)
    out.append({"chars": int(np.median([len(t) for t in other])), "what": name, "values": v, "field": f})
    print(f"{name}: {out[-1]['chars']} characters; unrelated ({len(v)}) median {np.median(v):.3f}, 95% {np.quantile(v, .95):.3f}; "
          f"the field's new works ({len(f)}; {int(np.median([len(t) for t in field]))} characters) median {np.median(f):.3f}, 5% {np.quantile(f, .05):.3f}")
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "null"), exist_ok=True)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "null", a.area.replace("/", "_") + ".json"), "w") as f:
    json.dump({"area": a.area, "works": A.n_map, "model": embed.MODEL, "measure": "mean cosine of the ten nearest works", "buckets": out}, f)
