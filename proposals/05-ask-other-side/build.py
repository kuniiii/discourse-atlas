#!/usr/bin/env python3
"""Ask the Other Side (proposal 05): pick a talk, paper or story; see the items on the other two sides that use
similar words, with the words they share.

Reads   data/derived/items.json, abstracts.json, news_text.json   (via scripts/space.py load_derived)
        data/derived/neighbors.json        the 5 nearest items in each other lens (made by scripts/build_layout.py)
        data/derived/currents_index.json   current names and which themes sit in which current (grouped by a model)
Writes  proposals/05-ask-other-side/data.json

Every number the page shows is computed here or in the page's script from what is written here.

Method
- Neighbours are taken as they are from neighbors.json: cosine similarity in the "ensemble" space of
  scripts/build_layout.py (full-text TF-IDF + SVD and titles-only TF-IDF + SVD side by side). They compare within
  one list only, so the page draws each list's bars relative to that list's closest item.
- Shared words: the words two items both contain after the tokeniser and stop lists that built the space
  (scripts/space.py, stop level 2, imported here). A shared word is listed once; the order is how much it adds to
  the two raw TF-IDF cosines (full text and titles) before the SVD step, largest first. The SVD can also match two
  items that share no word at all (through words that appear together elsewhere); the page says so for those rows.
- Bridges: a talk and a paper that each list the other among their five nearest (mutual), and whose themes the
  model put in the same current. Ranked within each current by the number of shared words, then by how high each
  sits in the other's list (rank sum), then by the talk's views. Raw similarity is never compared across pairs.
- Common neighbours: an item that is in the five nearest of very many items of one lens is marked on the page
  when its count is at or above the 99th percentile for that pair of lenses (short titles with one common word,
  such as "Unreal Agent", land in many lists).
- Shelf: the most-watched talk (with neighbours) of each conference in the latest year with talks (2026), the
  most-cited venue paper of that year and the Hacker News story with the most points. The page opens on the
  most-watched talk of that year. The year is written to meta.shelf_year, so the page never types it.
- Excerpts: the opening of the abstract or post. Markdown bold markers are dropped from news posts, and a post that
  starts with its own title (Bluesky first lines, some newsletter posts) shows what follows the title.

Run: .venv/bin/python proposals/05-ask-other-side/build.py
"""
import collections
import json
import math
import pathlib
import re
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_layout import DIMS, NB_K, NB_MIN_TERMS, STOP_LEVEL, TFIDF  # noqa: E402  the space's own settings
from common import DERIVED, norm_space  # noqa: E402
from space import (DOMAIN_STOP, FORMAT_STOP, GENRE_STOP, TOKEN_PATTERN, load_derived,  # noqa: E402
                   make_vectorizer, preprocess, stop_words, texts_for)

LENSES = ["talks", "research", "news"]
LCODE = {"talks": 0, "research": 1, "news": 2}
EXCERPT_CHARS = 240     # the opening of an abstract or post shown under a paper or story
MD_BOLD = re.compile(r"\*\*|__")   # markdown bold markers left in some news posts
HUB_PERCENTILE = 99     # "common neighbour" mark
BRIDGES_KEEP = None     # bridges kept per current: all (the page shows 3, then 5 more per click)


def excerpt(text, n=EXCERPT_CHARS):
    t = re.sub(r"\s+", " ", (text or "")).strip()
    if len(t) <= n:
        return t
    cut = t[:n]
    sp = cut.rfind(" ")
    if sp > n * 0.6:
        cut = cut[:sp]
    return cut.rstrip(" ,;:.-") + "…"


def main():
    items, abstracts, news_text = load_derived()
    nbj = json.load(open(DERIVED / "neighbors.json"))
    NB = nbj["items"]
    ci = json.load(open(DERIVED / "currents_index.json"))

    ids = [it["id"] for it in items]
    pos = {i: k for k, i in enumerate(ids)}
    by_id = {it["id"]: it for it in items}
    lens_n = collections.Counter(it["lens"] for it in items)
    # counts stated in data/README.md and data/derived/README.md
    assert len(items) == 4907 and lens_n == {"talks": 1359, "research": 2591, "news": 957}, lens_n
    assert set(NB) == set(ids)
    assert nbj["params"]["k"] == NB_K == 5 and nbj["params"]["candidate_min_terms"] == NB_MIN_TERMS

    # ---------------------------------------------------------------- the space's texts and vectors
    full = texts_for(items, abstracts, news_text, "full")
    titles = texts_for(items, abstracts, news_text, "titles")
    tf = {k: v for k, v in TFIDF.items() if k != "token_pattern"}
    tf["ngram_range"] = tuple(tf["ngram_range"])
    vf = make_vectorizer(STOP_LEVEL, **tf)
    vt = make_vectorizer(STOP_LEVEL, **tf)
    Xf = vf.fit_transform(full).tocsr()
    Xt = vt.fit_transform(titles).tocsr()
    fnames, tnames = vf.get_feature_names_out(), vt.get_feature_names_out()
    okf = np.asarray(Xf.getnnz(axis=1) > 0)
    okt = np.asarray(Xt.getnnz(axis=1) > 0)
    ok = okf & okt
    # the items without a vector are exactly the items neighbors.json leaves empty
    no_vec = {ids[k] for k in range(len(ids)) if not ok[k]}
    empty = {i for i, d in NB.items() if not d}
    assert no_vec == empty and len(empty) == nbj["params"]["items_without_vector"] == 74, (len(no_vec), len(empty))
    # neighbour candidates: a vector and at least NB_MIN_TERMS distinct vocabulary words (as build_layout.py)
    uni = make_vectorizer(STOP_LEVEL, min_df=2)
    n_terms = np.asarray(uni.fit_transform(full).getnnz(axis=1))
    cand = ok & (n_terms >= NB_MIN_TERMS)
    assert int((ok & ~cand).sum()) == nbj["params"]["candidates_excluded_too_few_terms"] == 81
    cand_by_lens = {L: int(sum(1 for k, it in enumerate(items) if cand[k] and it["lens"] == L)) for L in LENSES}

    def unigram_weights(X, names, k):
        row = X[k]
        return {names[j]: float(w) for j, w in zip(row.indices, row.data) if " " not in names[j]}

    WF = [unigram_weights(Xf, fnames, k) for k in range(len(items))]
    WT = [unigram_weights(Xt, tnames, k) for k in range(len(items))]

    def shared(a, b):
        ka, kb = pos[a], pos[b]
        fa, fb, ta, tb = WF[ka], WF[kb], WT[ka], WT[kb]
        common = [(fa[w] * fb[w] + ta.get(w, 0.0) * tb.get(w, 0.0), w) for w in fa.keys() & fb.keys()]
        common.sort(key=lambda x: (-x[0], x[1]))
        return [w for _, w in common]

    # ---------------------------------------------------------------- neighbours, shared words, in-degree
    terms, term_ix = [], {}

    def tix(w):
        if w not in term_ix:
            term_ix[w] = len(terms)
            terms.append(w)
        return term_ix[w]

    nb_out, sw_out = [], []
    links = collections.Counter()
    rank = {}
    indeg = [[0, 0, 0] for _ in items]
    for k, it in enumerate(items):
        d = NB[it["id"]]
        if not d:
            nb_out.append(0)
            sw_out.append("")
            continue
        others = [L for L in LENSES if L != it["lens"]]
        assert set(d) == set(others), (it["id"], d.keys())
        rec, groups = [], []
        for L in others:
            lst = d[L]
            assert len(lst) == NB_K and all(by_id[b]["lens"] == L and cand[pos[b]] for b, _ in lst)
            sims = [s for _, s in lst]
            assert sims == sorted(sims, reverse=True)
            rec.append([pos[b] for b, _ in lst])
            rec.append([round(s * 1000) for s in sims])
            for r, (b, _) in enumerate(lst):
                rank[(it["id"], b)] = r + 1
                indeg[pos[b]][LCODE[it["lens"]]] += 1
                ws = shared(it["id"], b)
                links[min(len(ws), 2)] += 1
                groups.append(",".join(str(tix(w)) for w in ws))
        nb_out.append(rec)
        sw_out.append(";".join(groups))
    n_links = sum(links.values())
    assert n_links == (len(items) - 74) * 2 * NB_K

    # common neighbours: per (listing lens -> listed lens) the 99th percentile of in-degree among listed items
    hub = {}
    for src in LENSES:
        for tgt in LENSES:
            if src == tgt:
                continue
            vals = [indeg[k][LCODE[src]] for k, it in enumerate(items) if it["lens"] == tgt and indeg[k][LCODE[src]] > 0]
            hub[f"{LCODE[src]}>{LCODE[tgt]}"] = {"min": int(math.ceil(np.percentile(vals, HUB_PERCENTILE))),
                                                "mean": round(float(np.mean(vals)), 1), "max": max(vals),
                                                "listed": len(vals)}

    # ---------------------------------------------------------------- bridges
    cur_of = {it["id"]: (it["currents"][0] if it["currents"] else None) for it in items}
    mutual = [(a, b) for (a, b) in rank if by_id[a]["lens"] == "talks" and by_id[b]["lens"] == "research" and (b, a) in rank]
    assert len(mutual) == 2385, len(mutual)
    talks_mut = {a for a, _ in mutual}
    papers_mut = {b for _, b in mutual}
    assert len(talks_mut) == 813 and len(papers_mut) == 1028, (len(talks_mut), len(papers_mut))
    talks_with_vec = sum(1 for k, it in enumerate(items) if it["lens"] == "talks" and ok[k])
    papers_with_vec = sum(1 for k, it in enumerate(items) if it["lens"] == "research" and ok[k])
    first_both = sum(1 for a, b in mutual if rank[(a, b)] == 1 and rank[(b, a)] == 1)

    currents = ci["currents"]
    bridges = []
    in_current = 0
    for c in currents:
        if not (c["counts"]["talks"] and c["counts"]["research"]):
            continue
        pairs = [(a, b) for a, b in mutual if cur_of[a] == c["index"] and cur_of[b] == c["index"]]
        in_current += len(pairs)
        rows = []
        for a, b in pairs:
            n_sh = len(shared(a, b))
            rows.append((-n_sh, rank[(a, b)] + rank[(b, a)], -(by_id[a]["views"] or 0), a, b, n_sh))
        rows.sort()
        talks_in = set(c["ids"]["talks"])
        bridges.append({
            "index": c["index"], "name": c["name"],
            "n_pairs": len(pairs), "n_talks": c["counts"]["talks"], "n_papers": c["counts"]["research"],
            "talks_with_mutual": len(talks_mut & talks_in),
            "pairs": [[pos[a], pos[b], rank[(a, b)], rank[(b, a)], n_sh] for _, _, _, a, b, n_sh in rows[:BRIDGES_KEEP]],
        })
    assert len(bridges) == 8, len(bridges)
    assert in_current == sum(len(b["pairs"]) for b in bridges) == 298, in_current

    # ---------------------------------------------------------------- shelf and start item
    def best(pool, key):
        pool = [it for it in pool if NB[it["id"]] and key(it) is not None]
        return max(pool, key=lambda it: (key(it), it["id"])) if pool else None

    shelf = []
    year = max(it["date"][:4] for it in items if it["lens"] == "talks")   # the latest year with talks: 2026
    confs = sorted({it["source_label"] for it in items if it["lens"] == "talks" and it["date"][:4] == year
                    and not it["source_label"].endswith(" online")})
    talk_picks = []
    for lab in confs:
        pool = [it for it in items if it["lens"] == "talks" and it["source_label"] == lab]
        t = best(pool, lambda it: it["views"])
        talk_picks.append(t)
    start = max(talk_picks, key=lambda it: it["views"])
    talk_picks.sort(key=lambda it: (it["date"], it["source_label"]))   # conference order; views compare only within one
    for t in talk_picks:
        shelf.append({"i": pos[t["id"]], "why": f"Most watched at {t['source_label']}"})
    p = best([it for it in items if it["lens"] == "research" and it["date"][:4] == year and it["source_kind"] == "venue paper"],
             lambda it: it["cites"])
    shelf.append({"i": pos[p["id"]], "why": f"Most cited {year} paper"})
    n = best([it for it in items if it["lens"] == "news"], lambda it: it["hn_points"])
    shelf.append({"i": pos[n["id"]], "why": "Most points on Hacker News"})
    assert start["views"] == max(it["views"] or 0 for it in items if it["lens"] == "talks" and it["date"][:4] == year)

    # ---------------------------------------------------------------- items, lean
    sources = sorted({it["source_label"] for it in items})
    src_ix = {s: k for k, s in enumerate(sources)}
    out_items, exc = [], []
    title_dropped = collections.Counter()
    for it in items:
        sig = it["views"] if it["lens"] == "talks" else (it["cites"] if it["lens"] == "research" else it["hn_points"])
        by = None
        if it["lens"] == "talks" and (it["speakers"] or it["org"]):
            by = ", ".join(it["speakers"] or [])
            if it["org"]:
                by = f"{by} ({it['org']})" if by else it["org"]
        assert it["url"].startswith(("http://", "https://"))
        out_items.append([it["id"], LCODE[it["lens"]], it["clean_title"] or "", it["url"], src_ix[it["source_label"]],
                          it["date"], sig, it["ext_url"] or 0, by or 0])
        if it["lens"] == "research":
            exc.append(excerpt(abstracts.get(it["id"], "")))
        elif it["lens"] == "news" and it["id"] in news_text:
            # markdown bold markers (AINews, Bluesky) are dropped from every post before the excerpt
            flat = MD_BOLD.sub("", norm_space(news_text[it["id"]]))
            title = it["clean_title"] or ""
            cut = bool(it["title_from_text"]) and title.endswith("...")
            head = title[:-3] if cut else title
            if head and flat.startswith(head):
                # the title already is the post's first line (common.bluesky_title), or a newsletter post repeats
                # its own title at the top: show what follows it
                rest = flat[len(head):].strip()
                if rest or it["title_from_text"]:
                    flat = ("\u2026" + rest) if rest and cut else rest
                    title_dropped["Bluesky" if it["title_from_text"] else it["source_label"]] += 1
            exc.append(excerpt(flat))
        else:
            exc.append("")

    # facts the page states, computed here
    abstract_cut = max(len(a) for a in abstracts.values())
    assert abstract_cut == 700, abstract_cut          # data-profile.md: abstracts stop at 700 characters
    news_dates = [min(it["date"] for it in items if it["lens"] == "news"), max(it["date"] for it in items if it["lens"] == "news")]
    # the example in "What this cannot show": one shared word, two meanings of "coding"
    ex_talk, ex_paper = start["id"], "R2520"
    assert ex_paper in [b for b, _ in NB[ex_talk]["research"]] and shared(ex_talk, ex_paper) == ["coding"]
    added = sorted(set(stop_words(STOP_LEVEL)) - set(stop_words(0)))   # only the words the English list lacks
    assert set(added) <= set(DOMAIN_STOP) | set(FORMAT_STOP) | set(GENRE_STOP)
    stop_groups = {"domain": [w for w in added if w in DOMAIN_STOP],
                   "format": [w for w in added if w in FORMAT_STOP and w not in DOMAIN_STOP],
                   "genre": [w for w in added if w in GENRE_STOP and w not in DOMAIN_STOP and w not in FORMAT_STOP]}
    assert sum(len(v) for v in stop_groups.values()) == len(added)
    stop_examples = {"format": ["podcast", "keynote", "make"], "genre": ["study", "participants"]}   # named in the foot
    assert all(w in stop_groups[g] for g, ws in stop_examples.items() for w in ws), stop_examples
    # how common the domain stop words are: items whose full text holds the word as a token (the space's tokeniser)
    tok = re.compile(TOKEN_PATTERN)
    tsets = [set(tok.findall(preprocess(t))) for t in full]
    dom_df = sorted(((sum(1 for s in tsets if w in s), w) for w in stop_groups["domain"]), key=lambda x: (-x[0], x[1]))
    stop_top = {"word": dom_df[0][1], "items": dom_df[0][0]}
    talk_first = min(it["date"] for it in items if it["lens"] == "talks")[:7]
    data = {
        "meta": {
            "n": {L: lens_n[L] for L in LENSES},
            "no_vector": {L: sum(1 for i in empty if by_id[i]["lens"] == L) for L in LENSES},
            "no_vector_untitled_talks": sum(1 for i in empty if by_id[i]["lens"] == "talks" and not by_id[i]["clean_title"]),
            "candidates": cand_by_lens,
            "not_candidates": int((ok & ~cand).sum()),
            "k": NB_K,
            "links": {"total": n_links, "none": links[0], "one": links[1], "two_plus": links[2]},
            "hub_percentile": HUB_PERCENTILE,
            "hub": hub,
            "stop_added": added,
            "stop_groups": {g: len(v) for g, v in stop_groups.items()},
            "stop_top": stop_top,
            "stop_examples": stop_examples,
            "stop_english": len(stop_words(0)),
            "excerpt_chars": EXCERPT_CHARS,
            "abstract_cut": abstract_cut,
            "svd_dims": DIMS,
            "min_terms": NB_MIN_TERMS,
            "news_dates": news_dates,
            "talk_first": talk_first,
            "shelf_year": year,
            "example": {"talk": pos[ex_talk], "paper": pos[ex_paper], "word": shared(ex_talk, ex_paper)[0]},
            "same_current_share": nbj["check"]["same_current_share"],
            "same_current_random": nbj["check"]["same_current_random"],
        },
        "sources": sources,
        "items": out_items,
        "excerpt": exc,
        "nb": nb_out,
        "sw": sw_out,
        "terms": terms,
        "indeg": indeg,
        "bridges": {
            "mutual": len(mutual), "first_both": first_both, "in_current": in_current,
            "talks_with": len(talks_mut), "talks_vec": talks_with_vec,
            "papers_with": len(papers_mut), "papers_vec": papers_with_vec,
            "currents": bridges,
        },
        "shelf": shelf,
        "start": pos[start["id"]],
    }
    out = HERE / "data.json"
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    size = out.stat().st_size / 1e6
    assert size < 2.5, size
    print(f"data.json {size:.2f} MB; links {dict(links)} of {n_links}; terms {len(terms)}; "
          f"mutual {len(mutual)} (first both {first_both}), in one current {in_current}; "
          f"start {start['id']} {start['clean_title']!r}; shelf {[items[s['i']]['id'] for s in shelf]}")
    print(f"year {year}; first talk {talk_first}; stop groups {data['meta']['stop_groups']}; most common domain stop word "
          f"{stop_top}; news excerpts with the title dropped {dict(title_dropped)}")
    for b in bridges:
        print(f"  current {b['index']} {b['name']!r}: {b['n_pairs']} pairs")
        for ti, ri, rt, rr, nsh in b["pairs"][:3]:
            print(f"     {nsh} words, ranks {rt}+{rr}: {items[ti]['clean_title'][:55]!r} <> {items[ri]['clean_title'][:60]!r}",
                  shared(ids[ti], ids[ri])[:5])


if __name__ == "__main__":
    main()
