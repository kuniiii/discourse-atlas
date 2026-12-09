"""How close do texts about something else come to a map? The honest zero for "this map is about your question".

  python make_null.py --area ai-discourse --texts FILE.jsonl [--texts FILE2.jsonl] [--n 250]

Each line of a texts file is {"title": ..., "text": ...}: works that are not about the area (for the AI map: Hacker
News titles its topic rule turned down, and urban planning papers). Each text is cut to several lengths, embedded as a
question, and the mean cosine of its ten nearest works is kept. Length matters (a paragraph comes closer to everything
than a title does), so the numbers are kept per length. Writes null/<area>.json: numbers only, none of the texts."""
import argparse
import json
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atlas_mcp import answer, area, embed  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--area", required=True)
ap.add_argument("--texts", action="append", required=True)
ap.add_argument("--n", type=int, default=250)
ap.add_argument("--lengths", default="60,150,400,1000")
a = ap.parse_args()
A = area.load(a.area)
rows = [json.loads(l) for f in a.texts for l in open(f)]
random.Random(7).shuffle(rows)
out = []
for L in [int(x) for x in a.lengths.split(",")]:
    texts = []
    for r in rows:
        t = answer.clean(f"{r['title']}. {r.get('text') or ''}" if L > 90 else r["title"])
        if len(t) >= .75 * L:
            texts.append(t[:L].rsplit(" ", 1)[0] if len(t) > L else t)
        if len(texts) == a.n:
            break
    if len(texts) < 60:
        print(f"{L} characters: only {len(texts)} texts are long enough, left out")
        continue
    v = sorted(round(answer.closeness(A, x), 4) for x in embed.embed(texts))
    out.append({"chars": L, "texts": len(texts), "values": v})
    print(L, len(texts), "median", np.median(v), "95%", np.quantile(v, .95))
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "null"), exist_ok=True)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "null", a.area.replace("/", "_") + ".json"), "w") as f:
    json.dump({"area": a.area, "works": A.n_map, "model": embed.MODEL, "measure": "mean cosine of the ten nearest works", "buckets": out}, f)
