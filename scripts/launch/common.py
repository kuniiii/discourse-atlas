"""Shared helpers for the launch checks (branch advisor/data-embarrassments, 5 Dec 2026).

The checks read the corpus and the page data from a checkout that has them (untracked data lives only in the main
checkout), so every script takes --root (default: this repo). They write only into launch-checks/ of this repo.
"""
import json
import math
import pathlib
import re
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
OUT = REPO / "launch-checks" / "data-embarrassments"


def load_atlas(root):
    return json.loads((pathlib.Path(root) / "atlas-v4" / "atlas.v1.json").read_text())


def load_items(root):
    out = {}
    with open(pathlib.Path(root) / "corpus" / "items.jsonl") as f:
        for line in f:
            o = json.loads(line)
            out[o["id"]] = o
    return out


def norm_title(t):
    """A title as a reader would compare two: case, accents, punctuation, [bracket tags] and
    (parentheses) left out, except a (Part N), which makes a different talk."""
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"\[[^\]]*\]", " ", t)                        # [pdf], [Full Workshop]
    t = re.sub(r"\((?!\s*part\s*\d)[^)]*\)", " ", t)          # (2024), (Max), (speaker names); not (Part 2)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def signal_rank(atlas):
    """Each work with a signal gets q = (rank - 0.5) / n inside its own series (a talk event, a venue and year,
    HN, a podcast quarter): the brief's rule "rank by signal within the work's own group". Smaller is better.
    Returns {item index: (q, rank, n)}. Twins (preprints sitting on their paper) have no title and are skipped."""
    it = atlas["items"]
    twin = {a for a, _ in atlas["twins"]}
    groups = {}
    for k, s in enumerate(it["sg"]):
        if s is None or k in twin:
            continue
        groups.setdefault(it["se"][k], []).append(k)
    out = {}
    for g, ks in groups.items():
        ks.sort(key=lambda k: (-it["sg"][k], k))
        n = len(ks)
        for r, k in enumerate(ks, 1):
            out[k] = ((r - 0.5) / n, r, n)
    return out


def top_signal(atlas, n=500):
    """The n works with the best rank inside their own group (ties: the larger raw signal)."""
    sr = signal_rank(atlas)
    sg = atlas["items"]["sg"]
    return sorted(sr, key=lambda k: (sr[k][0], -math.log1p(sg[k] or 0), k))[:n]


def link(atlas, k):
    it = atlas["items"]
    return atlas["url_prefixes"][it["p"][k]] + it["u"][k]


def title(atlas, k):
    """A twin ships without a title: show its paper's."""
    it = atlas["items"]
    t = it["t"][k]
    if not t:
        for a, b in atlas["twins"]:
            if a == k:
                return it["t"][b]
    return t
