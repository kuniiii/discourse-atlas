"""Run research/flaneur/probe.py on the rich-text space and its own layout, with the space's own transform.

  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \\
      research/rich-space/.venv/bin/python -I research/rich-space/map/probe_rich.py      (from the project root)

probe.py knows two transforms (centre, none). The rich space is centred AND CORAL-mapped per lens (map/make_space.py),
so this wrapper runs probe.py's own source, unchanged except for three patched lines:
  - after probe.py builds its centred item matrix C, C is replaced by map/space.npy (the exact vectors the map was built from);
  - "asif" query placement uses the same per-lens maps: unit((q - mu_L) @ M_L) against lens L's items (map/space_tf.npz);
  - the run record says so.
U (raw vectors, for the "raw" placement line) and the lens centres stay probe.py's. The "mean5" placement line stays
centring only (no CORAL): read it as a side line. Queries are embedded like items (prefix "task: clustering | query: ",
the prefix the items had), as probe.py asks. The layout, its regions and the phrase map come from map/ (no region names
exist for the new layout, so regions show as "region N").
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PROBE = os.path.join(ROOT, "research", "flaneur", "probe.py")
src = open(PROBE).read()


def rep(a, b):
    global src
    assert src.count(a) == 1, a
    src = src.replace(a, b)


rep('M = json.load(open(A.map))\n',
    '_TF = np.load(SPACE_TF)\n'
    'MU = {str(L): _TF["mu"][k].astype(np.float64) for k, L in enumerate(_TF["lenses"])}\n'
    'MM = {str(L): _TF["M"][k].astype(np.float64) for k, L in enumerate(_TF["lenses"])}\n'
    'C = np.load(SPACE_NPY).astype(np.float32)\n'
    'assert C.shape == U.shape\n'
    'M = json.load(open(A.map))\n')
rep('        s[lens == L] = C[lens == L] @ unit(q - CENTRE[L]).astype(np.float32)',
    '        s[lens == L] = C[lens == L] @ unit((q - MU[L]) @ MM[L]).astype(np.float32)')
rep('J["run"] = {"emb": rel(A.emb), "dims": int(U.shape[1]), "transform": A.transform,',
    'say(f"transform: OVERRIDDEN by research/rich-space/map/probe_rich.py: items = {rel(SPACE_NPY)} (centred + CORAL), "\n'
    '    "asif queries mapped per lens with the same centres and CORAL maps; the mean5 line is centring only")\n'
    'J["run"] = {"emb": rel(A.emb), "dims": int(U.shape[1]), "transform": "centre + CORAL (probe_rich.py)", "space": rel(SPACE_NPY),')

M = os.path.join(HERE)
argv = [PROBE, os.path.join(ROOT, "research", "rich-space", "emb", "gemma-rich-full.npy"),
        "--model", "google/embeddinggemma-300m", "--prefix", "task: clustering | query: ", "--transform", "centre",
        "--map", os.path.join(M, "map.json"), "--names", os.path.join(M, "names-map.json"),
        "--phrase-map", os.path.join(M, "phrase_map.json"), "--links", "space",
        "--out", os.path.join(ROOT, "research", "flaneur", "out-gemma-rich-coral0.3-richmap")] + sys.argv[1:]
sys.argv = argv
g = {"__file__": PROBE, "__name__": "__main__", "SPACE_NPY": os.path.join(M, "space.npy"), "SPACE_TF": os.path.join(M, "space_tf.npz")}
exec(compile(src, PROBE, "exec"), g)
