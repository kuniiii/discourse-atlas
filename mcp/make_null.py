"""The two ends of "how near is this to the map": mcp/null/<area>.json. Run it again after an area is rebuilt.

  python make_null.py --area ai-discourse

Zero: texts about something else, as short and as long as what is asked: null/everyday.txt (subjects of a word or two,
short questions) and null/unrelated.txt (bread, beehives, dry stone walls), one, two, five or twelve sentences at a time;
both written for this. One: the field's own works as questions: the ones in the daily feed that the map has
never seen, or, in an area without a feed, 150 works of its last three months, each left out of its own ten. They are
cut to about the same length. For each text the mean cosine of its ten nearest works is kept, per length, since a
paragraph comes closer to everything than a title does. For the shortest the field's own are its phrases, and its short
titles. An area whose works have no long texts keeps the distance
between the two ends that titles have. The file holds numbers only, none of the texts.

It also makes null/plain.json, the same for every area: the mean vector of the everyday subjects (subject.py)."""
import argparse
import collections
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
if len(NEW) < 40:
    last = [n for n in range(A.n_map) if A.items[n]["month"] in A.months[-3:] and A.has[n]]
    NEW = sorted(np.random.default_rng(0).choice(last, min(150, len(last)), replace=False).tolist())


def cut(t, n):
    t = answer.clean(t)
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0]


def closest(texts, rows=None):
    """Mean cosine of the ten nearest works; a work of the map is left out of its own ten."""
    out = []
    for k, v in enumerate(embed.embed(texts)):
        s = np.where(A.has[:A.n_map], A.E[:A.n_map] @ v, -1)
        if rows and rows[k] < A.n_map:
            s[rows[k]] = -1
        out.append(round(float(np.sort(s)[-10:].mean()), 4))
    return sorted(out)


lines = lambda f: [l.strip() for l in open(os.path.join(HERE, "null", f)) if l.strip()]
odd = lines("unrelated.txt")
day = lines("everyday.txt")
cut_at = [n for n, l in enumerate(day) if l.startswith("#")]
subjects, questions = day[cut_at[0] + 1:cut_at[1]], day[cut_at[1] + 1:]
body = {n: answer.clean(f"{A.items[n]['title']}. {A.items[n].get('text') or ''}") for n in NEW}
runs = lambda k: [" ".join(odd[i:i + k]) for i in range(0, len(odd) - k + 1, max(1, k // 2))]
own = [A.display.get(k, k) for k, _ in collections.Counter(k for p in A.phrases[:A.n_map] for k in set(p)).most_common(400)]
own = [k for k in own if len(k.split()) <= 3][::4][:100]
short = [n for n in range(A.n_map) if 18 <= len(A.items[n]["title"]) <= 40 and A.has[n]]
short = sorted(np.random.default_rng(0).choice(short, min(100, len(short)), replace=False).tolist())
sets = [("one sentence", odd, NEW, [A.items[n]["title"] for n in NEW]),
        ("a subject", subjects, None, own), ("a short question", questions, short, [A.items[n]["title"] for n in short])]
for k in (2, 5, 12):
    L = int(np.median([len(t) for t in runs(k)]))
    rows = [n for n in NEW if len(A.items[n].get("text") or "") > 500 and len(body[n]) >= .8 * L]
    sets.append((f"{k} sentences", runs(k), rows, [cut(body[n], L) for n in rows]))
out = []
for name, other, rows, field in sets:
    v = closest(other)
    f = closest(field, rows) if len(field) >= 15 else [round(x + float(np.median(v) - np.median(out[0]["values"])), 4) for x in out[0]["field"]]
    out.append({"chars": int(np.median([len(t) for t in other])), "what": name, "values": v, "field": f})
    print(f"{name}: {out[-1]['chars']} characters; unrelated ({len(v)}) median {np.median(v):.3f}, 95% {np.quantile(v, .95):.3f}; "
          f"the field's own ({len(field)}) median {np.median(f):.3f}, 5% {np.quantile(f, .05):.3f}")
with open(os.path.join(HERE, "null", "plain.json"), "w") as f:
    json.dump([round(float(x), 5) for x in embed.embed(subjects).mean(0)], f)
with open(os.path.join(HERE, "null", a.area.replace("/", "_") + ".json"), "w") as f:
    json.dump({"area": a.area, "works": A.n_map, "model": embed.MODEL, "measure": "mean cosine of the ten nearest works", "buckets": out}, f)
