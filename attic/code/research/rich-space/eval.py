"""Score every space variant whose embedding files exist; write results.json and print a table.

  .venv/bin/python -I eval.py [GROUP ...]      groups: base, shapes, blends, align, models (default: all)

Scores (15 nearest works per work; a preprint twin is never a neighbour; see spaces.score):
  other_lens    share of neighbours from another lens (paper row = today's "12%")
  phrase        share of neighbours sharing a kept topic phrase in < 400 items (paper row = today's "46%")
  region        share of neighbours with the same codebook v2 top region (Jev classifier, independent of embeddings)
  region_xlens  the same, among the other-lens neighbours only: is the mixing on topic?
  useful_mix    share of the 15 that are from another lens AND share the region
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spaces as S  # noqa: E402


def have(*srcs):
    return all(os.path.exists(os.path.join(HERE, "emb", s + ".npy")) for s in srcs)


def variants():
    V = []
    for m in ["bge-base", "nomic-v1.5", "mxbai-large", "gemma-300m", "arctic-m-long", "bge-large", "gte-large", "qwen3-0.6b"]:
        grp = "base" if m == "bge-base" else "models"
        for sh in ["title", "full"]:
            if have(f"{m}-{sh}"):
                if m == "bge-base" or sh == "full":
                    V.append((grp, f"{m} {sh} raw", {"src": f"{m}-{sh}", "tf": "none"}))
                V.append((grp, f"{m} {sh} centred", {"src": f"{m}-{sh}", "tf": "centre"}))
        if m != "bge-base" and have(f"{m}-title", f"{m}-full"):
            for w in (0.3, 0.5):
                V.append(("models", f"{m} blend title {w:.1f}/full centred", {"src": [f"{m}-title", f"{m}-full"], "w": w}))
        if m != "bge-base" and have(f"{m}-full"):
            for tf in ("inlp2", "coral"):
                V.append(("models", f"{m} full {tf}", {"src": f"{m}-full", "tf": tf}))
        if m != "bge-base" and have(f"{m}-title", f"{m}-full"):
            V.append(("models", f"{m} blend 0.3/full inlp2", {"src": [f"{m}-title", f"{m}-full"], "w": 0.3, "tf": "inlp2"}))
    if have("gemma-rich-title", "gemma-rich-full"):  # embeddinggemma-300m, talks abstract+youtube, HN self+link+comments
        V.append(("gemma", "gemma title centred", {"src": "gemma-rich-title"}))
        for tf in ("centre", "coral", "coral0.3", "coral0.2"):
            V.append(("gemma", f"gemma rich full {tf}", {"src": "gemma-rich-full", "tf": tf}))
        V.append(("gemma", "gemma rich blend title 0.35/full coral0.3", {"src": ["gemma-rich-title", "gemma-rich-full"], "w": 0.35, "tf": "coral0.3"}))
    for sh in ["body", "eq32", "eq64", "eq128", "chunks"]:
        if have(f"bge-base-{sh}"):
            V.append(("shapes", f"bge-base {sh} centred", {"src": f"bge-base-{sh}"}))
            V.append(("shapes", f"bge-base {sh} coral", {"src": f"bge-base-{sh}", "tf": "coral"}))
    for b in ["body", "full", "chunks"]:
        if have("bge-base-title", f"bge-base-{b}"):
            for w in (0.2, 0.35, 0.5, 0.65):
                V.append(("blends", f"bge-base blend title {w:.2f}/{b} centred", {"src": ["bge-base-title", f"bge-base-{b}"], "w": w}))
    if have("bge-base-full"):
        for tf in ("abtt1", "abtt3", "abtt8", "inlp1", "inlp2", "inlp4", "coral", "coral0.2", "coral0.8"):
            V.append(("align", f"bge-base full {tf}", {"src": "bge-base-full", "tf": tf}))
    for m in ["bge-base", "nomic-v1.5", "mxbai-large", "gemma-300m"]:
        if have(f"{m}-title", f"{m}-full"):
            g = "lift" if m == "bge-base" else "models"
            V.append((g, f"{m} full + lifted titles centred", {"src": f"{m}-full", "lift": f"{m}-title"}))
            V.append((g, f"{m} full + lifted titles inlp2", {"src": f"{m}-full", "lift": f"{m}-title", "tf": "inlp2"}))
            V.append((g, f"{m} full + lifted titles coral", {"src": f"{m}-full", "lift": f"{m}-title", "tf": "coral"}))
    if have("bge-base-newsq-full"):  # news titles embedded as search queries
        V.append(("lift", "bge-base full, news as queries centred", {"src": "bge-base-newsq-full"}))
        V.append(("csls", "bge-base full, news as queries centred csls", {"src": "bge-base-newsq-full", "csls": True}))
        V.append(("lift", "bge-base full, news as queries coral", {"src": "bge-base-newsq-full", "tf": "coral"}))
    # the richest text of every lens together: talks with conference abstracts, news with HN text (or as queries)
    for tt in ("abstract", "abstractyoutube"):
        for hn in ("hnlink", "hnselflink", "hnselflinkcomments", "newsq"):
            if have(f"bge-base-talk{tt}-full", f"bge-base-{hn}-full"):
                rows = {"talks": f"bge-base-talk{tt}-full", "news": f"bge-base-{hn}-full"}
                for tf in ("centre", "coral", "coral0.3"):
                    V.append(("combo", f"bge-base full, talks {tt}, news {hn} {tf}", {"src": "bge-base-full", "rows": rows, "tf": tf}))
    for t in ("abstract", "abstractyoutube"):  # talk abstracts from conference sites (research/talk-abstracts)
        if have(f"bge-base-talk{t}-full"):
            V.append(("talks", f"bge-base full, talks {t} centred", {"src": f"bge-base-talk{t}-full"}))
            V.append(("talks", f"bge-base full + lifted titles, talks {t} centred", {"src": f"bge-base-talk{t}-full", "lift": "bge-base-title"}))
            V.append(("talks", f"bge-base full, talks {t} coral", {"src": f"bge-base-talk{t}-full", "tf": "coral"}))
    for t in ("link", "selflink", "selflinkcomments"):  # Hacker News text (research/hn-text), news bodies filled
        if have(f"bge-base-hn{t}-full"):
            V.append(("hn", f"bge-base full, HN {t} centred", {"src": f"bge-base-hn{t}-full"}))
            V.append(("hn", f"bge-base blend title 0.35/full, HN {t} centred", {"src": ["bge-base-title", f"bge-base-hn{t}-full"], "w": 0.35}))
            V.append(("hn", f"bge-base full, HN {t} coral", {"src": f"bge-base-hn{t}-full", "tf": "coral"}))
    if have("bge-base-title", "bge-base-full"):  # CSLS: neighbours scored cos - crowding/2 (a graph fix, not a vector fix)
        V.append(("csls", "bge-base title centred csls", {"src": "bge-base-title", "csls": True}))
        V.append(("csls", "bge-base full centred csls", {"src": "bge-base-full", "csls": True}))
        V.append(("csls", "bge-base blend title 0.35/full centred csls", {"src": ["bge-base-title", "bge-base-full"], "w": 0.35, "csls": True}))
        V.append(("csls", "bge-base full + lifted titles centred csls", {"src": "bge-base-full", "lift": "bge-base-title", "csls": True}))
        V.append(("csls", "bge-base full coral csls", {"src": "bge-base-full", "tf": "coral", "csls": True}))
    if have("bge-base-title", "bge-base-full"):
        for tf in ("inlp2", "coral"):
            V.append(("align", f"bge-base blend 0.35/full {tf}", {"src": ["bge-base-title", "bge-base-full"], "w": 0.35, "tf": tf}))
    return V


def main(groups):
    path = os.path.join(HERE, "results.json")
    R = json.load(open(path)) if os.path.exists(path) else {}
    R["_random"] = S.random_baseline()
    for g, name, v in variants():
        if (groups - {"force"}) and g not in groups:
            continue
        if name in R and "force" not in groups:  # already scored (eval.py force ... rescoring)
            continue
        t0 = time.time()
        sp = S.Space(v)
        res, _ = S.score(sp.X, csls=v.get("csls", False))
        R[name] = {"group": g, "variant": v, "scores": res}
        if "lift" in v:
            R[name]["lift"] = S.LIFT_INFO.get((v["lift"], v["src"]))
        r, a = res["research"], res["all"]
        print(f"{name:48} paper xlens {r['other_lens']:.3f} phrase {r['phrase']:.3f} region {r['region']:.3f} "
              f"| all xlens {a['other_lens']:.3f} region {a['region']:.3f} reg_x {a['region_xlens']:.3f} "
              f"useful {a['useful_mix']:.3f} lift {a['region_lift']:.2f} paper lift {r['region_lift']:.2f}  ({time.time() - t0:.0f}s)", flush=True)
        json.dump(R, open(path, "w"), indent=1)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
