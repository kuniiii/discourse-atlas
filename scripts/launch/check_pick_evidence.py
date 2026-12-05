"""Does text-neighbour evidence separate off-topic picks from good ones? (data-embarrassments, 5 Dec 2026). Read only.

The names checker marked, by reading, which of each place's likely picks are off topic (names-verdicts.json). This
asks whether one number would have caught them: the share of a pick's 15 nearest works by text (fix_stranded's
space) that sit in the same place. If off-topic picks have low shares and good ones high, the picks-data rule can
require a floor: evidence from text neighbours for every pick, not a patch for single items.

Needs the neighbours: check_stranded_after.py --dump FILE.npz first.
Run from the repo root: .venv/bin/python scripts/launch/check_pick_evidence.py --nn FILE.npz   (--root names another copy)
Writes launch-checks/data-embarrassments/pick-evidence.json.
"""
import argparse
import json
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, load_atlas  # noqa: E402


def auc(neg, pos):
    """Probability that a random off-topic pick (neg) has a lower share than a random good one (pos); ties count half."""
    neg, pos = np.asarray(neg)[:, None], np.asarray(pos)[None, :]
    return float(np.mean(neg < pos) + 0.5 * np.mean(neg == pos))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent.parent))
    ap.add_argument("--nn", required=True)
    a = ap.parse_args()
    z = np.load(a.nn)
    ix = {i: n for n, i in enumerate(z["ids"].tolist())}
    NN, R, C = z["NN"], z["R"], z["C"]
    d = load_atlas(a.root)
    code_r = {r["code"]: r["id"] for r in d["regions"]}
    code_c = {c["code"]: c["id"] for c in d["clusters"]}
    s = json.loads((OUT / "names-sample.json").read_text())
    off = json.loads((OUT / "names-verdicts.json").read_text())["off_topic_picks"]
    rows = []
    for p in s["places"]:
        key = f"{p['level']} {p['code']}"
        for r in p["picks"]:
            i = ix[r["id"]]
            share = float(np.mean(R[NN[i]] == code_r[p["code"]])) if p["level"] == "region" else float(np.mean(C[NN[i]] == code_c[p["code"]]))
            rows.append({"place": key, "id": r["id"], "title": r["t"], "lens": r["lens"], "lens_n": r["lens_n"],
                         "share": round(share, 3), "off": any(x in r["t"] for x in off.get(key, []))})
    sh = np.array([r["share"] for r in rows])
    isoff = np.array([r["off"] for r in rows])
    floors = []
    for t in (0.2, 0.33, 0.4, 0.5, 0.6):
        keep = sh >= t
        floors.append({"floor": t, "kept": int(keep.sum()), "off_kept": int((keep & isoff).sum()),
                       "off_dropped": int((~keep & isoff).sum()), "good_dropped": int((~keep & ~isoff).sum())})
    places_clean = len({r["place"] for r in rows}) - len({r["place"] for r in rows if r["off"]})
    by_lens = {}
    for r in rows:
        b = by_lens.setdefault(r["lens"], [0, 0])
        b[0] += 1
        b[1] += r["off"]
    out = {"picks": len(rows), "off": int(isoff.sum()), "places": len({r["place"] for r in rows}), "places_clean": places_clean,
           "by_lens": {k: {"picks": v[0], "off": v[1]} for k, v in by_lens.items()},
           "auc": round(auc(sh[isoff], sh[~isoff]), 3), "median_share_off": float(np.median(sh[isoff])),
           "median_share_good": float(np.median(sh[~isoff])), "floors": floors, "rows": rows}
    (OUT / "pick-evidence.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print({k: v for k, v in out.items() if k != "rows"})


if __name__ == "__main__":
    main()
