"""How much does the frame move when the edition itself is made again? The harness suites cannot see this: every
level is a fixed function of the item, so S1 to S5 are stable by construction. The pieces fitted to Jev's sample
(the cosine twin's T, tau and offsets, the distilled twin's weights, the anchors and the local spread) are the part
that could move between editions. Here they are re-made on:

  boot1..3     bootstrap resamples of the training items (same size, with replacement)
  half1, half2 two disjoint random halves of the training items
  until-sep    only training items up to 2026-09 (an edition made before Oct and Nov arrived)
  para         the paraphrased descriptions (cosine twin refitted to the same Jev answers; distil does not read them)

Each re-made edition places every item of the corpus (now) and is compared with edition 1 by the harness's compare
(fixed codebook columns, so alignment is by identity; ARI, TV, and Procrustes displacement of the anchored layout).
Writes out/edition-refit.json.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jevstats as js  # noqa: E402
import freeze as fz  # noqa: E402
import method as meth  # noqa: E402
from common import jpath, K  # noqa: E402
from harness import data, metrics  # noqa: E402


def place(ed, ctx, E):
    Mt = fz.twin_member(E, ed)
    Md = fz.distil_member(E, ed)
    Mj = meth.fill_jev(Md, ctx)
    out = {}
    for lv, M in (("twin", Mt), ("distil", Md), ("jevfill", Mj)):
        M = M.copy()
        tw = np.where(ctx.twin >= 0)[0]
        M[tw] = M[ctx.twin[tw]]
        Ei = E.copy(); Ei[tw] = E[ctx.twin[tw]]
        out[lv] = {"keys": ctx.keys, "M": M, "none": K, "xy": meth.layout(M, Ei, ed)}
    return out


def main():
    ctx = data.load("now")
    E = ctx.raw().astype(np.float64)
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    jk = set(js.S["judge"])
    train = [k for k in js.S["main"] if k not in jk]
    ref_ed = meth.edition()
    ref = place(ref_ed, ctx, E)
    rng = np.random.default_rng(7)
    perm = rng.permutation(len(train))
    variants = {f"boot{b}": [train[i] for i in np.random.default_rng(b).integers(0, len(train), len(train))] for b in (1, 2, 3)}
    variants["half1"] = [train[i] for i in perm[: len(train) // 2]]
    variants["half2"] = [train[i] for i in perm[len(train) // 2:]]
    variants["until-sep"] = [k for k in train if js.NOW[k]["month"] <= "2026-09"]
    res = {}
    for name, keys in list(variants.items()) + [("para", train)]:
        ed, _, pr = fz.make_edition(keys, wording="para" if name == "para" else "main", ctx=ctx)
        got = place(ed, ctx, E)
        res[name] = {"n_train": len(keys), "T": round(pr["T"], 4), "tau": round(pr["tau"], 4),
                     "anchor_shift_median": None}
        # anchors: Procrustes of the 15 anchors onto edition 1's, median shift as a share of the anchor spread
        A0, A1 = ref_ed["anchors"], ed["anchors"]
        al = metrics._procrustes(A0, A1)
        res[name]["anchor_shift_median"] = round(float(np.median(np.linalg.norm(al - A0, axis=1)) / (A0[:, 0].max() - A0[:, 0].min())), 4)
        for lv in ("twin", "distil", "jevfill"):
            if name == "para" and lv != "twin":
                continue
            c = metrics.compare(ref[lv], got[lv])
            res[name][lv] = {k: c[k] for k in ("ari", "nmi", "tv", "jaccard06", "disp_median", "disp_p90") if k in c}
            res[name][lv]["top1_same"] = round(float((ref[lv]["M"].argmax(1) == got[lv]["M"].argmax(1)).mean()), 4)
        print(name, json.dumps(res[name]), flush=True)
    json.dump(res, open(jpath("edition-refit.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
