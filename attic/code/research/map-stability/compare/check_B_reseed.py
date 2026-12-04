"""Recheck B's key rediscovery number: two editions built from independent ensembles (now-a, now-b), both applied to
the corpus now. Uses B's saved frames and the harness compare(); fits nothing."""
import json, os, sys
import numpy as np

STUDY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, STUDY)
sys.path.insert(0, os.path.join(STUDY, "alternatives", "B-discover-freeze"))
from harness import data, metrics  # noqa: E402
import frame  # noqa: E402

ctx = data.load("now")
raw = ctx.raw()
out = {}
for ro in ("soft", "vote"):
    M = {ed: frame.apply(frame.load(ed), raw, ctx.lens, "region", ro)[0] for ed in ("now-a", "now-b")}
    c = metrics.compare(*({"keys": ctx.keys, "M": M[ed], "none": None, "xy": None} for ed in ("now-a", "now-b")))
    out[ro] = {k: round(float(c[k]), 4) for k in ("ari", "tv", "jaccard06")}
    out[ro]["kept_of_14"] = round(out[ro]["jaccard06"] * 14, 1)
print(json.dumps(out))
json.dump(out, open(os.path.join(STUDY, "compare", "check_B_reseed.json"), "w"), indent=1)
