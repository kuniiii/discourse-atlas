"""Repeats: the same work shown twice on the map (data-embarrassments, 5 Dec 2026). Read only.

Looks at the works the page shows (atlas-v4/atlas.v1.json; a preprint on its venue paper is one dot and is skipped)
and lists, by kind:
  same link     two dots with one URL
  same title    two dots whose titles match after norm_title (case, accents, punctuation, brackets)
  near title    two dots whose title word sets overlap at Jaccard >= 0.85 and both have 5+ words
Each group carries its sources, dates, signals and regions, so a rule can be chosen by looking at all of them.

Run from the repo root: .venv/bin/python scripts/launch/check_repeats.py   (--root names another copy)
Writes launch-checks/data-embarrassments/repeats.json.
"""
import argparse
import collections
import itertools
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, link, load_atlas, norm_title, title  # noqa: E402

NEAR = 0.85
NOT_A_WORK = re.compile(r"^\s*(corrigendum|erratum|retraction)\b|^\s*proceedings of\b|^\s*(welcome|opening remarks|closing remarks)\s*$", re.I)


def kind(rows):
    """What a repeat group is, so one rule can treat each kind."""
    srcs = {r["source"] for r in rows}
    lenses = {r["lens"] for r in rows}
    if any(r["title"].lower().startswith("corrigendum") for r in rows):
        return "corrigendum of a paper"
    if lenses == {"research"} and "arXiv" in srcs and len(srcs) > 1:
        return "preprint and its paper, not twinned"
    if len(lenses) > 1:
        return "same title in two lenses (a talk and an HN thread)"
    if lenses == {"news"}:
        return "HN story posted twice"
    if lenses == {"talks"}:
        return "talk listed twice" if len(srcs) == 1 else "same talk at two events"
    if srcs == {"arXiv"}:
        return "arXiv listed twice"
    return "other"


def groups_by(keys):
    g = collections.defaultdict(list)
    for k, v in keys:
        if v:
            g[v].append(k)
    return [ks for ks in g.values() if len(ks) > 1]


def near_pairs(titles, near=NEAR, min_words=5):
    """Pairs (a, b) whose word sets overlap at Jaccard >= near, found through a shared rare word so it stays fast."""
    words = {k: frozenset(t.split()) for k, t in titles.items() if len(t.split()) >= min_words}
    df = collections.Counter(w for ws in words.values() for w in ws)
    by_word = collections.defaultdict(list)
    for k, ws in words.items():
        for w in sorted(ws, key=lambda w: (df[w], w))[:3]:   # the three rarest words: a near repeat shares one
            by_word[w].append(k)
    seen = set()
    for ks in by_word.values():
        if len(ks) > 200:
            continue
        for a, b in itertools.combinations(sorted(ks), 2):
            if (a, b) in seen or titles[a] == titles[b]:
                continue
            seen.add((a, b))
            A, B = words[a], words[b]
            if len(A & B) / len(A | B) >= near:
                yield a, b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent.parent))
    root = ap.parse_args().root
    d = load_atlas(root)
    it = d["items"]
    rname = {r["id"]: r["name"] for r in d["regions"]}
    creg = {c["id"]: c["region"] for c in d["clusters"]}
    twin = {a for a, _ in d["twins"]}
    works = [k for k in range(len(it["id"])) if k not in twin]

    def row(k):
        return {"id": it["id"][k], "title": title(d, k)[:150], "source": d["sources"][it["s"][k]], "lens": d["lenses"][it["l"][k]],
                "date": it["d"][k], "signal": it["sg"][k], "region": rname[creg[it["c"][k]]], "cluster": it["c"][k], "url": link(d, k)}

    same_link = groups_by((k, link(d, k)) for k in works)
    nt = {k: norm_title(title(d, k)) for k in works}
    same_title = groups_by((k, t) for k, t in nt.items() if len(t) >= 8)
    near = list(near_pairs(nt))
    out = {"works": len(works), "rule_near": f"title word sets overlap at Jaccard >= {NEAR}, both titles 5+ words",
           "same_link": [[row(k) for k in g] for g in same_link],
           "same_title": [[row(k) for k in g] for g in same_title],
           "near_title": [[row(a), row(b)] for a, b in near]}
    out["not_works"] = [row(k) for k in works if NOT_A_WORK.search(title(d, k))]
    for key in ("same_title", "near_title"):
        for g in out[key]:
            for r in g:
                r["kind"] = kind(g)
    kinds = collections.Counter(g[0]["kind"] for key in ("same_title", "near_title") for g in out[key])
    out["counts"] = {"not_works": len(out["not_works"]), "groups_by_kind": dict(kinds.most_common()),"same_link_groups": len(same_link), "same_title_groups": len(same_title),
                     "same_title_extra_dots": sum(len(g) - 1 for g in same_title), "near_title_pairs": len(near),
                     "same_title_by_lens": dict(collections.Counter("+".join(sorted({row(k)["lens"] for k in g})) for g in same_title)),
                     "same_title_cross_region": sum(len({creg[it["c"][k]] for k in g}) > 1 for g in same_title)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "repeats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out["counts"]))
    for g in out["same_title"][:60]:
        print(" | ".join(f"{r['id']} {r['source']} {r['date']} sg={r['signal']} r={r['region'][:14]}" for r in g), "::", g[0]["title"][:70])
    print("--- near")
    for a, b in out["near_title"][:40]:
        print(a["id"], a["source"], "|", b["id"], b["source"], "::", a["title"][:60], "//", b["title"][:60])


if __name__ == "__main__":
    main()
