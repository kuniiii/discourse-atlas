"""Shared data loader for the design round 2 boards (read-only on corpus/ and the codebook build).

One dot per work, as in the atlas and the Codebook Map: the 910 arXiv preprints of venue papers sit on their paper.
Region membership: Jev's probabilities from research/map-stability/codebook/data.json (codebook v1, wording "main",
region names drafted by Claude: a draft, labelled so on every board).
Months: 0 = Jan 2025 ... 22 = Nov 2026. A work's month is the earlier of the paper and its preprint (atlas rule).
Pooled weight: the corpus pool_weight of the dot's item (arXiv and Hacker News capped at 1,500 each).
"""
import base64, collections, json, pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = ROOT / "corpus"
CB = ROOT / "research" / "map-stability" / "codebook" / "data.json"
STREAMS = ["talks", "venue", "arxiv", "news", "yc", "podcasts"]
STREAM_LABEL = ["Talks", "Venue papers", "arXiv preprints", "Hacker News", "YC companies", "Podcasts"]
MONTHS = [f"{2025 + m // 12}-{m % 12 + 1:02d}" for m in range(23)]
MONTH_NAME = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
BANDS = ["clear", "split", "lean", "nohome", "none"]


def month_ix(s):
    y, m = int(s[:4]), int(s[5:7])
    return (y - 2025) * 12 + m - 1


def month_label(m):
    return f"{MONTH_NAME[m % 12]} {2025 + m // 12}"


_cache = {}


def load():
    if "D" in _cache:
        return _cache["D"]
    cb = json.load(open(CB))
    dots = cb["dots"]
    N = len(dots["id"])
    K = len(cb["regions"])
    P = np.frombuffer(base64.b64decode(dots["p"]), dtype=np.uint8).reshape(N, K + 1).astype(float) / 200.0
    items = {}
    for line in open(C / "items.jsonl"):
        it = json.loads(line)
        items[it["id"]] = it
    ids = dots["id"]
    X = np.array(dots["x"], float) / 10000.0
    Y = np.array(dots["y"], float) / 10000.0
    ST = np.array(dots["st"])
    W = np.array([items[i]["pool_weight"] for i in ids], float)
    M = np.empty(N, int)
    for k, i in enumerate(ids):
        it = items[i]
        m = month_ix(it["month"])
        if it.get("twin"):
            m = min(m, month_ix(items[it["twin"]]["month"]))
        M[k] = m
    band = np.array(dots["b"])
    D = dict(cb=cb, N=N, K=K, P=P, R=P[:, :K], ids=ids, X=X, Y=Y, ST=ST, W=W, M=M, band=band, items=items,
             regions=cb["regions"], titles=dots["t"], src=dots["s"], sources=cb["sources"], dates=dots["d"])
    D["top"] = D["R"].argmax(1)
    D["topp"] = D["R"].max(1)
    D["none_top"] = P.argmax(1) == K
    _cache["D"] = D
    return D


def phrases():
    """kept phrases (display name, words) and per-dot phrase sets (a twin's phrases merged into its paper's)."""
    if "PH" in _cache:
        return _cache["PH"]
    D = load()
    ph = json.load(open(C / "phrases.json"))
    keep = {p["key"]: p for p in ph["phrases"] if p["keep"]}
    iph = json.load(open(C / "item_phrases.json"))
    per = []
    for i in D["ids"]:
        s = set(k for k in iph.get(i, []) if k in keep)
        tw = D["items"][i].get("twin")
        if tw:
            s |= set(k for k in iph.get(tw, []) if k in keep)
        per.append(s)
    _cache["PH"] = (keep, per)
    return keep, per


def disp(keep, k):
    d = keep[k].get("display") or k
    return d


def signal(it):
    if it.get("views"):
        return it["views"], "views"
    if it.get("cites"):
        return it["cites"], "citations"
    if it.get("hn_points"):
        return it["hn_points"], "points"
    return None, None


def fmt_int(n):
    return f"{int(round(n)):,}"


def fmt_pct(x, d=0):
    return f"{x * 100:.{d}f}%"
