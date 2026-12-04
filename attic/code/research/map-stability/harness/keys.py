"""Check the stable keys: unique in each version, and how items match between now and the snapshot.

  .venv/bin/python -I research/map-stability/harness/keys.py      -> results/keys.json
"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import data


def main():
    out = {}
    ctx = {v: data.load(v) for v in ("now", "snapshot")}
    for v, c in ctx.items():
        cnt = collections.Counter(c.keys.tolist())
        dup = {k: n for k, n in cnt.items() if n > 1}
        kinds = collections.Counter(k.split(":", 1)[0] for k in c.keys)
        out[v] = {"items": c.n, "unique_keys": len(cnt), "duplicates": dup, "key_kinds": dict(kinds),
                  "url_fallback_by_lens": dict(collections.Counter(l for k, l in zip(c.keys, c.lens) if k.startswith("url:")))}
        # the draw reproduces the corpus's own in_fit and pool_weight
        f, w = data.draw(c.ids, c.venue, c.source_group, c.quarter, c.twin)
        out[v]["draw_reproduces_in_fit"] = bool((f == c.in_fit).all())
        out[v]["draw_reproduces_pool_weight"] = bool(np.allclose(w, c.pool_weight))
    a, b = ctx["now"], ctx["snapshot"]
    ka, kb = dict(zip(a.keys, range(a.n))), dict(zip(b.keys, range(b.n)))
    common = set(ka) & set(kb)
    by_lens = collections.Counter(a.lens[ka[k]] for k in common)
    id_moved = [(b.ids[kb[k]], a.ids[ka[k]]) for k in common if a.ids[ka[k]] != b.ids[kb[k]]]
    same_id_other_item = sorted(set(a.ids) & set(b.ids) - {a.ids[ka[k]] for k in common if a.ids[ka[k]] == b.ids[kb[k]]})
    fit_changed = sum(a.in_fit[ka[k]] != b.in_fit[kb[k]] for k in common)
    out["match"] = {"now": a.n, "snapshot": b.n, "matched_by_key": len(common), "matched_by_lens": dict(by_lens),
                    "only_now": sorted(set(ka) - set(kb))[:50], "only_snapshot": sorted(set(kb) - set(ka))[:50],
                    "n_only_now": len(set(ka) - set(kb)), "n_only_snapshot": len(set(kb) - set(ka)),
                    "matched_items_whose_id_changed": len(id_moved), "id_changes": id_moved[:60],
                    "ids_in_both_naming_another_item": same_id_other_item,
                    "matched_items_whose_in_fit_changed": int(fit_changed),
                    "ids_matching_would_misalign": len(same_id_other_item)}
    os.makedirs(os.path.join(data.STUDY, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(data.STUDY, "results", "keys.json"), "w"), indent=1)
    for v in ("now", "snapshot"):
        print(v, {k: out[v][k] for k in ("items", "unique_keys", "key_kinds", "url_fallback_by_lens", "draw_reproduces_in_fit", "draw_reproduces_pool_weight")}, "dups", len(out[v]["duplicates"]))
    m = out["match"]
    print({k: m[k] for k in ("matched_by_key", "n_only_now", "n_only_snapshot", "matched_items_whose_id_changed", "matched_items_whose_in_fit_changed", "matched_by_lens")})
    print("ids in both that name another item:", m["ids_in_both_naming_another_item"])


import numpy as np  # noqa: E402

if __name__ == "__main__":
    main()
