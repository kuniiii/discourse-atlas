"""The 15 nearest works by text of every work, for the picks of an area's map (scripts/launch/build_picks.mjs --neighbours).

  .venv/bin/python -I atlas-v4/neighbours.py RUN_DIR atlas.v1.json OUT

The same space and the same rule as atlas_node.mjs's loadSpace: rows of unit length, each lens centred over its fitted
items, cosine, a preprint is never a neighbour. numpy does in seconds what that loop does in minutes. OUT is
little-endian uint32, 15 per item in the order of atlas.v1.json (4294967295 where a small map has no more).
"""
import json, pathlib, sys

import numpy as np

K = 15


def main(run, atlas, out):
    run = pathlib.Path(run)
    D = json.loads(pathlib.Path(atlas).read_text())
    m = json.loads((run / "map.json").read_text())
    emb = run / "work" / m["meta"]["embedding"]
    sid = json.loads(emb.with_suffix(".ids.json").read_text())
    sid = sid["ids"] if isinstance(sid, dict) else sid
    row = {i: k for k, i in enumerate(sid)}
    ids, lens = D["items"]["id"], np.array(D["items"]["l"])
    at = np.array([row.get(i, -1) for i in ids])
    S = np.load(emb, mmap_mode="r")[np.maximum(at, 0)].astype(np.float32)
    S[at < 0] = 0   # an item without a vector
    unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
    S = unit(S)
    fit = {o["id"]: bool(o.get("fit")) for o in m["items"]}
    fits = np.array([fit[i] for i in ids])
    for l in np.unique(lens):
        sel = lens == l
        use = sel & fits
        S[sel] = unit(S[sel] - (S[use].mean(0) if use.any() else 0))
    N, dead = len(ids), np.array([t for t, _ in D["twins"]], int)
    nn = np.full((N, K), 2 ** 32 - 1, np.uint32)
    k = min(K, N - 1 - len(dead))
    for a in range(0, N, 1024):
        sim = S[a:a + 1024] @ S.T
        sim[:, dead] = -9
        sim[np.arange(len(sim)), np.arange(a, a + len(sim))] = -9
        top = np.argpartition(-sim, k - 1, axis=1)[:, :k]
        order = np.lexsort((top, -np.take_along_axis(sim, top, 1)), axis=1)   # the nearest first, ties by index
        nn[a:a + 1024, :k] = np.take_along_axis(top, order, 1)
    nn.astype("<u4").tofile(out)
    print(f"neighbours: {N} works, {k} each")


if __name__ == "__main__":
    main(*sys.argv[1:4])
