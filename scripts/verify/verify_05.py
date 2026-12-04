#!/usr/bin/env python3
"""Critic's independent check of proposal 05 "Ask the Other Side".

Recomputes every number the page shows from data/*.jsonl and data/*.json (the raw files), not from
data/derived/ and not from the page's data.json, and then compares with data.json (what the page draws)
and with the strings the lead's screenshot shows.

What is reused from the project, and why: the word space is defined by code, so this script imports the
method's definitions (space.py: tokeniser, preprocess, stop lists, texts_for, build_space; common.py: the
talk title parse, the Bluesky first-line title, EVENT_RE). Every input to them (titles, abstracts, post
texts, ids, lenses, dates, urls, views, cites, points, themes, currents) is read here from the raw files.
The neighbours, shared words, in-degrees, bridges, shelf and all meta counts are recomputed here.

Run: .venv/bin/python scripts/verify/verify_05.py > proposals/05-ask-other-side/verify.txt

Changed by the builder after the review (30 Nov 2026), only to follow fixes made on purpose:
- The foot's untrue stop-word sentence ("words that every item of this corpus uses") was rewritten with numbers
  from data.json. The hard-wired FAIL for it is replaced by checks of the new sentence: the old claim is gone,
  and the three group sizes, the most common domain stop word and its item count, and the named examples are
  recounted here from the raw texts.
- The page now reads two years from data.json instead of typing them: meta.shelf_year (the shelf's year) and
  meta.talk_first (the first talk month, shown as "a talk from Feb 2025"). Both are recounted here from raw.
- The foot example's word ("coding") now comes from meta.example.word; the example check also checks that field.
- Nothing else changed: every other check, expected value and screenshot string is as the critic wrote it.
"""
import collections
import json
import math
import pathlib
import re
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PAGE = ROOT / "proposals" / "05-ask-other-side"
sys.path.insert(0, str(ROOT / "scripts"))

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS  # noqa: E402
from sklearn.preprocessing import normalize  # noqa: E402

import common  # noqa: E402  (title parse only)
import space  # noqa: E402   (tokeniser, stop lists, texts, SVD space: the method's definitions)

FAILS = []
CHECKS = [0]


def check(ok, what, detail=""):
    CHECKS[0] += 1
    tag = "OK  " if ok else "FAIL"
    print(f"  [{tag}] {what}" + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILS.append(f"{what} {detail}".strip())


def head(s):
    print(f"\n== {s}")


# ------------------------------------------------------------------ formatting, mirrored from site/system/atlas.js
def f_int(n):
    return "" if n is None else f"{round(n):,}"


def f_k(n):
    if n is None:
        return ""
    if n >= 1e6:
        s = f"{n / 1e6:.{0 if n >= 1e7 else 1}f}"
        return re.sub(r"\.0$", "", s) + "M"
    if n >= 1e3:
        s = f"{n / 1e3:.{0 if n >= 1e4 else 1}f}"
        return re.sub(r"\.0$", "", s) + "k"
    return str(n)


MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def f_month(s):
    p = s.split("-")
    return f"{int(p[2])} {MON[int(p[1]) - 1]} {p[0]}" if len(p) == 3 else f"{MON[int(p[1]) - 1]} {p[0]}"


def signal(it):
    if it["views"] is not None:
        return f_k(it["views"]) + " views"
    if it["cites"] is not None:
        return f_int(it["cites"]) + (" citation" if it["cites"] == 1 else " citations")
    if it["hn_points"] is not None:
        return f_int(it["hn_points"]) + " points"
    return ""


# ------------------------------------------------------------------ 1. raw items
LENS_FILE = {"talks": ("talks.jsonl", "industry-talk"), "research": ("research.jsonl", "research"),
             "news": ("news.jsonl", "industry-news")}
RESEARCH_LABEL = {
    "CHI Conference on Human Factors in Computing Systems": "CHI",
    "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
    "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
    "Designing Interactive Systems Conference": "DIS",
    "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
    "Creativity and Cognition": "C&C",
    "arXiv cs.HC": "arXiv",
}
PTS = re.compile(r"\s*\((\d+) points?\)\s*$")
EMOJI = re.compile(r"[^\x00-ɏ -⁯]")


def my_label(lens, src):
    if lens == "research":
        return RESEARCH_LABEL[src]
    if lens == "talks":
        assert src.startswith("AI Engineer "), src
        return src[len("AI Engineer "):]
    if src == "Hacker News":
        return "HN"
    if src.startswith("Bluesky: "):
        name = src[len("Bluesky: "):].rsplit(" (", 1)[0]
        name = EMOJI.sub("", name).strip()
        return "Bluesky: " + re.sub(r"^[^\w(]+", "", name).strip()
    return re.split(r" \(|:", src)[0].strip()


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


raw = []
for lens, (fn, long) in LENS_FILE.items():
    for line in open(DATA / fn):
        r = json.loads(line)
        assert r["lens"] == long, (r["id"], r["lens"])
        raw.append(dict(r, _lens=lens))
N = len(raw)
lens_n = collections.Counter(r["_lens"] for r in raw)

talk_rows = [r for r in raw if r["_lens"] == "talks"]
parses = dict(zip((r["id"] for r in talk_rows), common.parse_talks([r["title"] for r in talk_rows])))

items, abstracts, news_text = [], {}, {}
for r in raw:
    lens = r["_lens"]
    t = norm(r["title"])
    it = {"id": r["id"], "lens": lens, "source": r["source"], "label": my_label(lens, r["source"]), "date": r["date"],
          "title": r["title"], "url": r["url"], "views": r.get("views") if lens == "talks" else None,
          "cites": r.get("cites") if lens == "research" else None, "hn_points": None, "ext": None,
          "clean_title": t, "title_from_text": False, "speakers": None, "org": None, "text": r.get("text") or ""}
    if lens == "talks":
        p = parses[r["id"]]
        it["speakers"], it["org"] = p["speakers"], p["org"]
        if p["speakers"] or p["org"]:
            it["clean_title"] = p["talk_title"]
    elif lens == "research":
        abstracts[r["id"]] = r["text"] or ""
    else:
        if r["source"] == "Hacker News":
            m = PTS.search(t)
            if m:
                it["clean_title"], it["hn_points"] = t[:m.start()].rstrip(), int(m.group(1))
        if not t:
            it["clean_title"] = common.bluesky_title(r["text"])
            it["title_from_text"] = True
        txt = (r["text"] or "").strip()
        if re.match(r"^https?://\S+$", txt):
            if txt != r["url"]:
                it["ext"] = txt
        elif txt:
            news_text[r["id"]] = r["text"]
    items.append(it)
ids = [it["id"] for it in items]
pos = {i: k for k, i in enumerate(ids)}
LENSES = ["talks", "research", "news"]
lens_arr = np.array([it["lens"] for it in items])

D = json.load(open(PAGE / "data.json"))
DI = D["items"]
M = D["meta"]

head("Items: every one of the page's 4,907 item records against the raw files")
check(len(DI) == N and [x[0] for x in DI] == ids, "data.json has every raw id, in file order", f"{len(DI)} vs {N}")
check(M["n"] == dict(lens_n), "foot counts talks / papers / news", f"page {M['n']} raw {dict(lens_n)}")
bad = collections.Counter()
for k, (x, it) in enumerate(zip(DI, items)):
    iid, l, title, url, src, date, sig, ext, by = x
    if LENSES[l] != it["lens"]:
        bad["lens"] += 1
    if url != it["url"]:
        bad["url"] += 1
    if date != it["date"]:
        bad["date"] += 1
    if D["sources"][src] != it["label"]:
        bad["source label"] += 1
    mysig = it["views"] if it["lens"] == "talks" else it["cites"] if it["lens"] == "research" else it["hn_points"]
    if sig != mysig:
        bad["signal (views/cites/points)"] += 1
    if (ext or None) != it["ext"]:
        bad["article link (ext_url)"] += 1
    if title != (it["clean_title"] or ""):
        bad["clean title"] += 1
    # independent of the parse: a talk's shown title is a part of its raw title, and so is every speaker and org
    rt_ = norm(it["title"]).replace("\u00a0", " ")
    if it["lens"] == "talks" and title and title.rstrip(".") not in rt_:
        bad["talk title not inside its raw title"] += 1
    if it["lens"] == "talks" and by:
        for name in re.split(r", | \(| / |\)$", by):
            name = name.strip(") ")
            if name and name not in rt_:
                bad["speaker or org not inside the raw title"] += 1
                break
for what in ["lens", "url", "date", "source label", "signal (views/cites/points)", "article link (ext_url)", "clean title",
             "talk title not inside its raw title", "speaker or org not inside the raw title"]:
    label = f"{what} equals the raw files for all items" if "inside" not in what else f"no item where the {what}"
    check(bad[what] == 0, label, f"{bad[what]} differ")

# excerpts: first 240 characters, cut at a word, with an ellipsis when cut
EXC = M["excerpt_chars"]


def my_excerpt(text, n=EXC):
    t = norm(text)
    if len(t) <= n:
        return t
    cut = t[:n]
    sp = cut.rfind(" ")
    if sp > n * 0.6:
        cut = cut[:sp]
    return cut.rstrip(" ,;:.-") + "…"


ex_bad = ex_n = 0
for k, it in enumerate(items):
    e = D["excerpt"][k]
    if it["lens"] == "research":
        ex_n += 1
        if e != my_excerpt(abstracts[it["id"]]):
            ex_bad += 1
    elif it["lens"] == "news" and it["id"] in news_text:
        ex_n += 1
        body = re.sub(r"\*\*|__", "", norm(news_text[it["id"]]))
        core = re.sub(r"\*\*|__", "", e).strip("…")
        # a Bluesky post whose whole text already is its title shows no excerpt, rightly
        whole_in_title = it["title_from_text"] and norm(it["clean_title"]) == norm(re.sub(r"\*\*|__", "", body))
        if (not core and not whole_in_title) or core not in body:
            ex_bad += 1
    elif e:
        ex_bad += 1
check(ex_bad == 0, "excerpts are the opening of the raw abstract or post, cut at a word, '…' when cut", f"{ex_bad} of {ex_n} differ")
cut_shown_complete = sum(1 for k, it in enumerate(items) if it["lens"] == "research" and len(abstracts[it["id"]]) >= 700
                         and not D["excerpt"][k].endswith("…"))
check(cut_shown_complete == 0, "no abstract stored at the 700-character cut is shown as if complete", f"{cut_shown_complete}")
rep = sum(1 for k, it in enumerate(items) if it["lens"] == "news" and D["excerpt"][k] and it["clean_title"]
          and D["excerpt"][k].startswith(it["clean_title"][:30]))
print(f"  note: {rep} news excerpts start by repeating their own title (e.g. N738); taste, not a number")
md = [ids_ for ids_, e in zip((x[0] for x in DI), D["excerpt"]) if "**" in e]
check(not md, "excerpts carry no raw markdown markers (**bold**)", f"{len(md)}: {md}")

# ------------------------------------------------------------------ 2. the word space, rebuilt from raw
head("Word space rebuilt from raw texts (space.py method; vectors, neighbours and shared words recomputed here)")
full = space.texts_for(items, abstracts, news_text, "full")
titles = space.texts_for(items, abstracts, news_text, "titles")
Zf, okf, _ = space.build_space(full, stop_level=2, dims=100, seed=0)
Zt, okt, _ = space.build_space(titles, stop_level=2, dims=100, seed=0)
ok = okf & okt
Ze = np.hstack([Zf, Zt]).astype(np.float32)
Ze[ok] = normalize(Ze[ok])
uni = space.make_vectorizer(2, min_df=2)
n_terms = np.asarray(uni.fit_transform(full).getnnz(axis=1))
cand = ok & (n_terms >= 2)

nov = {L: int(((~ok) & (lens_arr == L)).sum()) for L in LENSES}
untitled = sum(1 for k, it in enumerate(items) if not ok[k] and it["lens"] == "talks" and not norm(it["title"]))
check(M["no_vector"] == nov, "items with no neighbours per side (foot, empty-sides text)", f"page {M['no_vector']} mine {nov}")
check(sum(nov.values()) == 74, "74 items have no neighbours", f"mine {sum(nov.values())}")
check(M["no_vector_untitled_talks"] == untitled, "untitled talks among them", f"page {M['no_vector_untitled_talks']} mine {untitled}")
cl = {L: int((cand & (lens_arr == L)).sum()) for L in LENSES}
check(M["candidates"] == cl, "'The 5 nearest of N' per side (column subheads)", f"page {M['candidates']} mine {cl}")
nc = int((ok & ~cand).sum())
check(M["not_candidates"] == nc, "items never offered as a neighbour (foot)", f"page {M['not_candidates']} mine {nc}")

# my own k-nearest per other lens (cosine on the row-normalised ensemble)
K = 5
mine_nb = {}
for L2 in LENSES:
    cols = np.where(cand & (lens_arr == L2))[0]
    S = Ze @ Ze[cols].T
    order = np.argsort(-S, axis=1, kind="stable")[:, :K]
    for k in range(N):
        if not ok[k] or items[k]["lens"] == L2:
            continue
        mine_nb.setdefault(k, {})[L2] = [(int(cols[j]), float(S[k, j])) for j in order[k]]


def page_lists(k):
    rec = D["nb"][k]
    if not rec:
        return None
    groups = D["sw"][k].split(";")
    out = {}
    for g, L in enumerate([x for x in LENSES if x != items[k]["lens"]]):
        ks, sims = rec[2 * g], rec[2 * g + 1]
        out[L] = [(j, sims[r] / 1000, [D["terms"][int(t)] for t in groups[g * K + r].split(",")] if groups[g * K + r] else [])
                  for r, j in enumerate(ks)]
    return out


same_ids = same_set = sim_off = n_lists = 0
for k in range(N):
    P = page_lists(k)
    if P is None:
        check(not ok[k], f"{ids[k]} has no neighbours on the page and no vector here") if ok[k] else None
        continue
    for L, rows in P.items():
        n_lists += 1
        mine = mine_nb[k][L]
        if [j for j, _, _ in rows] == [j for j, _ in mine]:
            same_ids += 1
        if {j for j, _, _ in rows} == {j for j, _ in mine}:
            same_set += 1
        sim_off += sum(1 for (_, s, _), (_, ms) in zip(rows, mine) if abs(s - round(ms, 3)) > 0.0015)
check(n_lists == (N - 74) * 2, "lists on the page = 2 per item with neighbours", f"{n_lists}")
print(f"  my own top 5: same set in {same_set} of {n_lists} lists, same order in {same_ids}")
# where they differ: is the page's list still a correct top 5 in my space, up to a float tie at the cut?
TIE = 0.002
valid = ties = 0
worst = 0.0
for k in range(N):
    P = page_lists(k)
    if not P:
        continue
    for L, rows in P.items():
        mine = mine_nb[k][L]
        m5 = mine[-1][1]
        sims_mine = [float(Ze[k] @ Ze[j]) for j, _, _ in rows]
        good = all(cand[j] and items[j]["lens"] == L for j, _, _ in rows) and all(x >= m5 - TIE for x in sims_mine) \
            and all(abs(x - s_) <= 0.0015 for x, (_, s_, _) in zip(sims_mine, rows)) \
            and all(a >= b - TIE for a, b in zip(sims_mine, sims_mine[1:]))
        valid += good
        if {j for j, _, _ in rows} != {j for j, _ in mine}:
            ties += 1
            worst = max(worst, max(m5 - x for x in sims_mine))
check(valid == n_lists, "every page list is a correct top 5 of its side in my rebuilt space (float ties allowed)",
      f"{valid} of {n_lists}; {ties} lists swap an item at a tie, largest gap {worst:.5f}")
check(sim_off == 0, "similarities (tooltip, 3 decimals) equal mine within rounding", f"{sim_off} differ")
# From here on the counts use the page's lists, now shown to be a correct top 5 of the rebuilt space. What my own
# tie-breaking would give is printed beside them, so a reader sees the size of the float-tie effect.
own_nb = mine_nb
mine_nb = {k: {L: [(j, s_) for j, s_, _ in rows] for L, rows in page_lists(k).items()} for k in range(N) if D["nb"][k]}
nbj = json.load(open(DATA / "derived" / "neighbors.json"))   # compare only
same_file = sum(1 for k in range(N) if D["nb"][k] and all(
    [ids[j] for j, _, _ in page_lists(k)[L]] == [b for b, _ in nbj["items"][ids[k]][L]] for L in page_lists(k)))
check(same_file == N - 74, "data.json lists decode to neighbors.json (compare only)", f"{same_file}")

# shared words: unigrams in both full texts, ordered by fa*fb + ta*tb (TF-IDF weights), then the word
vf = space.make_vectorizer(2, sublinear_tf=True, min_df=2, max_df=0.5, ngram_range=(1, 2))
vt = space.make_vectorizer(2, sublinear_tf=True, min_df=2, max_df=0.5, ngram_range=(1, 2))
Xf, Xt = vf.fit_transform(full).tocsr(), vt.fit_transform(titles).tocsr()
fn_, tn_ = vf.get_feature_names_out(), vt.get_feature_names_out()


def wts(X, names, k):
    row = X[k]
    return {names[j]: float(w) for j, w in zip(row.indices, row.data) if " " not in names[j]}


WF = [wts(Xf, fn_, k) for k in range(N)]
WT = [wts(Xt, tn_, k) for k in range(N)]


def shared(a, b):
    fa, fb, ta, tb = WF[a], WF[b], WT[a], WT[b]
    c = sorted(((-(fa[w] * fb[w] + ta.get(w, 0) * tb.get(w, 0)), w) for w in fa.keys() & fb.keys()))
    return [w for _, w in c]


tok = re.compile(space.TOKEN_PATTERN)


def raw_tokens(k):
    it = items[k]
    t = space.preprocess(full[k])
    return set(tok.findall(t))


links = collections.Counter()
sw_same = sw_set = sw_n = in_both = 0
for k in range(N):
    P = page_lists(k)
    if not P:
        continue
    rt = raw_tokens(k)
    for L, rows in P.items():
        for j, _, words in rows:
            sw_n += 1
            mine = shared(k, j)
            links[min(len(mine), 2)] += 1
            sw_same += words == mine
            sw_set += set(words) == set(mine)
            in_both += all(w in rt and w in raw_tokens(j) for w in words) if words else 1
check(sw_set == sw_n, "shared words per link equal my recomputation (as sets)", f"{sw_set} of {sw_n}")
check(sw_same == sw_n, "shared words per link in the same order", f"{sw_same} of {sw_n}")
check(in_both == sw_n, "every shared word occurs as a token in both items' own texts", f"{in_both} of {sw_n}")
L_ = M["links"]
check(L_["total"] == sw_n == 48330, "caption: all neighbour links", f"page {L_['total']} mine {sw_n}")
check((L_["none"], L_["one"], L_["two_plus"]) == (links[0], links[1], links[2]),
      "caption: links sharing none / one / two or more words", f"page {(L_['none'], L_['one'], L_['two_plus'])} mine {(links[0], links[1], links[2])}")
pc = lambda n: round(100 * n / sw_n)  # noqa: E731
print(f"  caption shares as shown: one {pc(links[1])}%, two+ {pc(links[2])}%, none {pc(links[0])}%  (expected 67%, 12%, 21%)")
check((pc(links[1]), pc(links[2]), pc(links[0])) == (67, 12, 21), "caption percentages")

# stop lists (foot)
eng = len(ENGLISH_STOP_WORDS)
added = sorted(set(space.stop_words(2)) - set(ENGLISH_STOP_WORDS))
check(M["stop_english"] == eng, "foot: standard English stop list size", f"page {M['stop_english']} mine {eng}")
check(M["stop_added"] == added and len(added) == 109, "foot: the added stop words, listed and counted", f"page {len(M['stop_added'])} mine {len(added)}")
tokre = re.compile(space.TOKEN_PATTERN)
tsets = [set(tokre.findall(space.preprocess(t))) for t in full]
df_ai = sum(1 for s_ in tsets if "ai" in s_) / N
any_dom = sum(1 for s_ in tsets if s_ & set(space.DOMAIN_STOP)) / N
print(f"  'ai' is in {df_ai:.0%} of items, and {any_dom:.0%} of items hold any of the {len(space.DOMAIN_STOP)} domain stop words")
check("every item of this corpus uses" not in (PAGE / "src" / "page.html").read_text(),
      "foot no longer says the added stop words are words 'that every item of this corpus uses'")
my_groups = {"domain": [w for w in added if w in space.DOMAIN_STOP],
             "format": [w for w in added if w in space.FORMAT_STOP and w not in space.DOMAIN_STOP],
             "genre": [w for w in added if w in space.GENRE_STOP and w not in space.DOMAIN_STOP and w not in space.FORMAT_STOP]}
check(M["stop_groups"] == {g: len(v) for g, v in my_groups.items()} and sum(M["stop_groups"].values()) == len(added),
      "foot: the added stop words in three groups (domain / format / genre)",
      f"page {M['stop_groups']} mine {({g: len(v) for g, v in my_groups.items()})}")
dom_df = sorted(((sum(1 for s_ in tsets if w in s_), w) for w in my_groups["domain"]), key=lambda x: (-x[0], x[1]))
check(M["stop_top"] == {"word": dom_df[0][1], "items": dom_df[0][0]},
      "foot: the most common domain stop word and how many items hold it",
      f"page {M['stop_top']} mine {dom_df[0][1]} in {dom_df[0][0]} of {N} items ({dom_df[0][0] / N:.0%})")
check(all(w in my_groups[g] for g, ws in M["stop_examples"].items() for w in ws),
      "foot: the example words named for each group belong to that group", f"{M['stop_examples']}")
ab_max = max(len(a) for a in abstracts.values())
at_cut = sum(1 for a in abstracts.values() if len(a) == 700)
check(M["abstract_cut"] == ab_max == 700, "abstracts stop at 700 characters", f"max raw abstract {ab_max}; {at_cut} of {len(abstracts)} sit exactly at 700")
nd = [min(it["date"] for it in items if it["lens"] == "news"), max(it["date"] for it in items if it["lens"] == "news")]
check(M["news_dates"] == nd, "foot: news window", f"page {M['news_dates']} mine {nd} -> shown '{f_month(nd[0])} to {f_month(nd[1])}'")
tf_ = min(it["date"] for it in items if it["lens"] == "talks")[:7]
check(M["talk_first"] == tf_, "foot: first talk month ('a talk from ... is matched with news from that window')",
      f"page {M['talk_first']} mine {tf_} -> shown 'a talk from {f_month(tf_)}'")
check(M["svd_dims"] == nbj["params"].get("svd_dims", nbj["params"].get("dims", 100)) == 100, "foot: SVD dimensions", f"{M['svd_dims']}")
check(M["k"] == K and M["min_terms"] == 2, "foot: 5 nearest per side, candidates need 2 words")

# ------------------------------------------------------------------ 3. in-degree and the common-neighbour tag
head("Common neighbour (in-degree) and its thresholds")
indeg = [[0, 0, 0] for _ in range(N)]
for k, d in mine_nb.items():
    for L, rows in d.items():
        for j, _ in rows:
            indeg[j][LENSES.index(items[k]["lens"])] += 1
check(indeg == D["indeg"], "in-degree of every item from every side (tooltips 'In the 5 nearest of N')",
      f"{sum(1 for a, b in zip(indeg, D['indeg']) if a != b)} items differ")
own_indeg = [[0, 0, 0] for _ in range(N)]
for k, d in own_nb.items():
    for L, rows in d.items():
        for j, _ in rows:
            own_indeg[j][LENSES.index(items[k]["lens"])] += 1
print(f"  note: with my own tie-breaking, {sum(1 for a, b in zip(own_indeg, D['indeg']) if a != b)} items would differ by a tie (largest difference "
      f"{max(abs(x - y) for a, b in zip(own_indeg, D['indeg']) for x, y in zip(a, b))})")
flag_links = 0
for si, src in enumerate(LENSES):
    for ti, tgt in enumerate(LENSES):
        if src == tgt:
            continue
        vals = [indeg[k][si] for k in range(N) if items[k]["lens"] == tgt and indeg[k][si] > 0]
        mn = int(math.ceil(np.percentile(vals, 99)))
        h = M["hub"][f"{si}>{ti}"]
        share = sum(1 for v in vals if v >= mn) / len(vals)
        check(h["min"] == mn and h["listed"] == len(vals) and h["max"] == max(vals),
              f"threshold {src} listing {tgt}", f"page min {h['min']} mine {mn}; {sum(1 for v in vals if v >= mn)} of {len(vals)} listed items tagged = {share:.1%}")
        flag_links += sum(1 for k, d in mine_nb.items() if items[k]["lens"] == src for j, _ in d[tgt] if indeg[j][si] >= mn)
print(f"  links that point at a common neighbour: {flag_links} of {sw_n} ({flag_links / sw_n:.1%}); notes say 4,769")
check(flag_links == 4769, "notes: 4,769 links point at a common neighbour")
n226 = indeg[pos["N226"]][0]
check(n226 == 117, "notes: N226 'Unreal Agent' is in the five nearest of 117 talks", f"mine {n226}")

# ------------------------------------------------------------------ 4. bridges
head("Bridges between talks and papers (currents grouped by a model, read from data/currents.json and themes-*.json)")
theme_of = {}
for L in LENSES:
    for i, t in enumerate(json.load(open(DATA / f"themes-{L}.json"))["themes"]):
        for x in t["ids"]:
            theme_of[x] = f"{L}:{i}"
cur = json.load(open(DATA / "currents.json"))["currents"]
cur_of_theme = {tk: ci for ci, c in enumerate(cur) for tk in c["themes"]}
cur_of = {i: cur_of_theme.get(theme_of.get(i)) for i in ids}
rank = {}
for k, d in mine_nb.items():
    for L, rows in d.items():
        for r, (j, _) in enumerate(rows):
            rank[(k, j)] = r + 1
mutual = [(a, b) for (a, b) in rank if items[a]["lens"] == "talks" and items[b]["lens"] == "research" and (b, a) in rank]
B = D["bridges"]
tw, pw = {a for a, _ in mutual}, {b for _, b in mutual}
tv = int((ok & (lens_arr == "talks")).sum())
pv = int((ok & (lens_arr == "research")).sum())
fb = sum(1 for a, b in mutual if rank[(a, b)] == 1 and rank[(b, a)] == 1)
check(B["mutual"] == len(mutual) == 2385, "talk and paper pairs that list each other", f"page {B['mutual']} mine {len(mutual)}")
check((B["talks_with"], B["talks_vec"]) == (len(tw), tv), "talks in a mutual pair, of talks with words", f"page {B['talks_with']} of {B['talks_vec']}, mine {len(tw)} of {tv}")
check((B["papers_with"], B["papers_vec"]) == (len(pw), pv), "papers in a mutual pair, of papers with words", f"page {B['papers_with']} of {B['papers_vec']}, mine {len(pw)} of {pv}")
check(B["first_both"] == fb, "notes: pairs that are each other's first", f"page {B['first_both']} mine {fb}")
own_rank = {(k, j): r + 1 for k, d in own_nb.items() for L, rows in d.items() for r, (j, _) in enumerate(rows)}
own_mut = [(a, b) for (a, b) in own_rank if items[a]["lens"] == "talks" and items[b]["lens"] == "research" and (b, a) in own_rank]
print(f"  note: my own tie-breaking gives {len(own_mut)} mutual pairs, {len({a for a, _ in own_mut})} talks, {len({b for _, b in own_mut})} papers")
two_lens = [ci for ci, c in enumerate(cur) if any(t.startswith("talks:") for t in c["themes"]) and any(t.startswith("research:") for t in c["themes"])]
in_cur = 0
page_cur = {c["index"]: c for c in B["currents"]}
check(sorted(page_cur) == two_lens, "the currents shown are the ones with both talk and paper themes", f"page {sorted(page_cur)} mine {two_lens}")
for ci in two_lens:
    pairs = [(a, b) for a, b in mutual if cur_of[ids[a]] == ci and cur_of[ids[b]] == ci]
    in_cur += len(pairs)
    pc_ = page_cur.get(ci)
    key = {(a, b): (-len(shared(a, b)), rank[(a, b)] + rank[(b, a)], -(items[a]["views"] or 0)) for a, b in pairs}
    pp = [(a, b) for a, b, *_ in pc_["pairs"]]
    keys = [key.get(p) for p in pp]
    check(pc_["name"] == cur[ci]["name"] and pc_["n_pairs"] == len(pairs) and set(pp) == set(pairs),
          f"current {ci} '{cur[ci]['name']}': pairs inside it", f"page {pc_['n_pairs']} mine {len(pairs)}")
    check(all(x is not None for x in keys) and keys == sorted(keys), f"current {ci}: order (words, rank sum, views)")
    det = all(rt == rank[(a, b)] and rr == rank[(b, a)] and nsh == len(shared(a, b)) for a, b, rt, rr, nsh in pc_["pairs"])
    check(det, f"current {ci}: per-pair ranks and word counts")
check(B["in_current"] == in_cur == 298, "pairs that sit inside one current", f"page {B['in_current']} mine {in_cur}")
print("  per current:", [len([1 for a, b in mutual if cur_of[ids[a]] == ci and cur_of[ids[b]] == ci]) for ci in two_lens], "(notes: 136, 24, 13, 7, 30, 22, 10, 56)")

# ------------------------------------------------------------------ 5. shelf and start
head("Shelf of six and the opening item")
has_nb = lambda k: bool(ok[k])  # noqa: E731
confs = sorted({it["label"] for it in items if it["lens"] == "talks" and it["date"][:4] == "2026" and not it["label"].endswith(" online")})
picks = []
for lab in confs:
    pool = [k for k in range(N) if items[k]["lens"] == "talks" and items[k]["label"] == lab and items[k]["views"] is not None]
    top_any = max(pool, key=lambda k: (items[k]["views"], ids[k]))
    top_nb = max([k for k in pool if has_nb(k)], key=lambda k: (items[k]["views"], ids[k]))
    check(top_any == top_nb, f"'Most watched at {lab}' is the most watched there overall, not only among items with neighbours",
          f"{ids[top_nb]} {signal(items[top_nb])}")
    picks.append(top_nb)
start = max(picks, key=lambda k: items[k]["views"])
all26 = max((k for k in range(N) if items[k]["lens"] == "talks" and items[k]["date"][:4] == "2026" and items[k]["views"]),
            key=lambda k: items[k]["views"])
check(D["start"] == start == all26, "opening item is the most-watched 2026 talk", f"{ids[start]} {signal(items[start])}")
yr = max(it["date"][:4] for it in items if it["lens"] == "talks")
check(M["shelf_year"] == yr == "2026", "meta.shelf_year (foot, lede) is the latest year with talks", f"page {M['shelf_year']} mine {yr}")
picks.sort(key=lambda k: (items[k]["date"], items[k]["label"]))
r26 = [k for k in range(N) if items[k]["lens"] == "research" and items[k]["date"][:4] == "2026" and items[k]["cites"] is not None]
paper = max(r26, key=lambda k: (items[k]["cites"], ids[k]))
check(items[paper]["label"] != "arXiv", "most-cited 2026 paper is a venue paper", ids[paper])
hn = max((k for k in range(N) if items[k]["hn_points"] is not None), key=lambda k: (items[k]["hn_points"], ids[k]))
mine_shelf = [(k, f"Most watched at {items[k]['label']}") for k in picks] + [(paper, "Most cited 2026 paper"), (hn, "Most points on Hacker News")]
check([(s["i"], s["why"]) for s in D["shelf"]] == mine_shelf, "shelf items and labels in order", str([ids[k] for k, _ in mine_shelf]))
SEEN_SHELF = ["Most watched at NYC 2026 · 521k views", "Most watched at Europe 2026 · 2.2M views",
              "Most watched at World's Fair 2026 · 784k views", "Most watched at CODE 2026 · 2M views",
              "Most cited 2026 paper · 124 citations", "Most points on Hacker News · 2,935 points"]
for (k, why), seen in zip(mine_shelf, SEEN_SHELF):
    s = f"{why} · {signal(items[k])}"
    check(s == seen, f"shelf card {ids[k]} as in the screenshot", f"computed '{s}' | screenshot '{seen}'")

# ------------------------------------------------------------------ 6. the opening view, mark by mark
head("Opening view T710, mark by mark (computed from raw, compared with data.json and the screenshot)")
k0 = start
it0 = items[k0]
mid = f"{it0['id']} {it0['label']} {f_month(it0['date'])} {signal(it0)}"
check(mid == "T710 Europe 2026 Apr 2026 2.2M views", "middle card meta line", mid)
by0 = ", ".join(it0["speakers"] or []) + (f" ({it0['org']})" if it0["org"] else "")
check(by0 == DI[k0][8] == "Matt Pocock", "middle card speaker line", by0)
ws = collections.Counter(w for L in mine_nb[k0] for j, _ in mine_nb[k0][L] for w in shared(k0, j))
print(f"  words shared with the 10 neighbours: {dict(ws)}")
check(dict(ws) == {"coding": 10}, "middle card chip 'coding 10 of 10' (and no other word)")
SEEN_ROWS = {"R589": "R589 CHI 13 Apr 2026 3 citations", "R2520": "R2520 arXiv 10 Aug 2026",
             "N738": "N738 Simon Willison 29 Nov 2026", "N676": "N676 HN 21 Nov 2026 176 points",
             "N159": "N159 HN 18 Sep 2026 262 points"}
P0 = page_lists(k0)
sample = 0
for L in ["research", "news"]:
    rows = mine_nb[k0][L]
    top = round(rows[0][1], 3)
    head_s = f"The 5 nearest of {f_int(cl[L])} {'papers' if L == 'research' else 'news items'}, closest first"
    print(f"  column head: {head_s}")
    for r, (j, s) in enumerate(rows):
        it = items[j]
        frac = round(s, 3) / top
        tipv = f"Closest of the 5" if r == 0 else f"{round(frac * 100)}% of the closest"
        hub = indeg[j][0] >= M["hub"][f"0>{LENSES.index(L)}"]["min"]
        meta = f"{it['id']} {it['label']} {f_month(it['date'])} {signal(it)}".strip()
        pj, ps, pw_ = P0[L][r]
        same = pj == j and abs(ps - round(s, 3)) < 0.0015 and pw_ == shared(k0, j)
        check(same, f"{L} #{r + 1} {meta} | sim {s:.3f} | {tipv} | shared {shared(k0, j)} | in the 5 nearest of {indeg[j][0]} talks"
              + (" | common neighbour" if hub else ""))
        if it["id"] in SEEN_ROWS:
            check(meta == SEEN_ROWS[it["id"]], f"   {it['id']} meta line as in the screenshot", f"'{SEEN_ROWS[it['id']]}'")
        sample += 1
fr = [round(s, 3) / round(mine_nb[k0][L][0][1], 3) for L in mine_nb[k0] for _, s in mine_nb[k0][L]]
print(f"  bar lengths on load (share of the list's closest): {[f'{x:.0%}' for x in fr]}")

# "And near those" for T710, as the page computes it
first = [j for L in mine_nb[k0] for j, _ in mine_nb[k0][L]]
seen = {k0, *first}
via = {}
for fi, f in enumerate(first):
    if f not in mine_nb:
        continue
    for L in mine_nb[f]:
        for r, (j, _) in enumerate(mine_nb[f][L]):
            if j in seen:
                continue
            v = via.setdefault(j, {"from": [], "rs": 0, "fi": fi})
            v["from"].append(f)
            v["rs"] += r + 1
hop = sorted([(j, v) for j, v in via.items() if len(v["from"]) >= 2],
             key=lambda x: (-len(x[1]["from"]), x[1]["rs"] / len(x[1]["from"]), x[1]["fi"], x[0]))[:5]
for j, v in hop:
    print(f"  And near those: {ids[j]} '{items[j]['clean_title'][:60]}' via {len(v['from'])} ({', '.join(ids[f] for f in v['from'])})")
    sample += 1
check(len(hop) == 5, "And near those for T710 has five items")

# other views: the shelf's paper and story, and the top bridge of three currents
for k in (paper, hn):
    for L in mine_nb[k]:
        j, s = mine_nb[k][L][0]
        P = page_lists(k)[L][0]
        check(P[0] == j and P[2] == shared(k, j), f"{ids[k]} closest {L}: {ids[j]} sim {s:.3f} shared {shared(k, j)} | {signal(items[j]) or 'no signal'}")
        sample += 1
for ci in two_lens[:4]:
    a, b, rt, rr, nsh = page_cur[ci]["pairs"][0]
    print(f"  bridge, current {ci}: {ids[a]} '{items[a]['clean_title'][:40]}' <> {ids[b]} '{items[b]['clean_title'][:40]}' "
          f"shared {shared(a, b)} ranks {rank[(a, b)]} and {rank[(b, a)]}")
    sample += 1
check(sample >= 20, "per-mark sample size", f"{sample} marks checked")

# the example in 'What this cannot show'
ex_t, ex_p = M["example"]["talk"], M["example"]["paper"]
check(ids[ex_t] == "T710" and ids[ex_p] == "R2520" and ex_p in [j for j, _ in mine_nb[ex_t]["research"]] and shared(ex_t, ex_p) == ["coding"]
      and M["example"]["word"] == "coding",
      "foot example: T710 finds R2520 through the one word 'coding'")

# how much the bars vary across all lists (the bar is the page's one encoding of 'how near')
r5 = [round(rows[4][1], 3) / round(rows[0][1], 3) for d in mine_nb.values() for rows in d.values() if rows[0][1] > 0]
q = np.percentile(r5, [10, 50, 90])
print(f"\n  bar of rank 5 as a share of rank 1, over all {len(r5)} lists: 10th pct {q[0]:.0%}, median {q[1]:.0%}, 90th pct {q[2]:.0%}")
one_word = sum(1 for k, d in mine_nb.items()
               if (lambda c: c and max(c.values()) == 10 and len(c) == 1)(collections.Counter(w for L in d for j, _ in d[L] for w in shared(k, j))))
print(f"  items whose ten neighbours all share exactly one and the same word with them (like T710): {one_word} of {len(mine_nb)}")

# ------------------------------------------------------------------ 7. numbers typed by hand into src/page.html
head("Numbers typed by hand into src/page.html")
src = (PAGE / "src" / "page.html").read_text()
html_only = re.sub(r"<style>.*?</style>|<script>.*?</script>", " ", src, flags=re.S)
text_nodes = [t.strip() for t in re.findall(r">([^<]+)<", html_only) if re.search(r"\d", t)]
attrs = re.findall(r'(?:placeholder|title|aria-label)="([^"]*\d[^"]*)"', html_only)
print(f"  digits in HTML text: {text_nodes}")
print(f"  digits in HTML attributes: {attrs}")
check(all(t in ("Proposal 05 of 9",) for t in text_nodes), "HTML text has no typed numbers beyond the proposal number")
check(not attrs, "HTML attributes have no typed ids or numbers", f"{attrs}")
js = src.split("<script>")[-1]
js = js[:js.index("window.atlasSelfTest")]          # the self-test's own strings are never shown to readers


def js_strings(code):
    """String and template literals of a script (comments and regex literals skipped well enough here)."""
    out, i, n = [], 0, len(code)
    while i < n:
        c = code[i]
        if code.startswith("//", i):
            i = code.find("\n", i) if code.find("\n", i) >= 0 else n
        elif code.startswith("/*", i):
            i = code.find("*/", i) + 2
        elif c in "'\"`":
            j, buf = i + 1, []
            while j < n and code[j] != c:
                if code[j] == "\\":
                    buf.append(code[j:j + 2])
                    j += 2
                    continue
                buf.append(code[j])
                j += 1
            out.append("".join(buf))
            i = j + 1
        else:
            i += 1
    return out


lits = [re.sub(r"\$\{[^}]*\}", "", s_) for s_ in js_strings(js)]
digit_lits = sorted({s_ for s_ in lits if re.search(r"\d", s_) and not re.fullmatch(r"[\s\d.%#>,;:()\-+]*|as-opt-|[a-z\-]+\d?", s_)})
print(f"  JS string literals with a digit, outside the self-test: {digit_lits}")
prose = [s_ for s_ in digit_lits if " " in s_ and re.search(r"[A-Za-z]{3,}", s_) and not re.match(r"^[a-z-]+\(", s_)
         and re.search(r"(?<![\w./])\d+(?![\w./])", s_)]
check(not prose, "no prose string in the page's script carries a number typed by hand", " | ".join(p_[:90] for p_ in prose))
dash = [m.start() for m in re.finditer("[—]", src)]
check(not dash, "no em dash in the page's own copy", f"{len(dash)} found")
emo = re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", src)
check(not emo, "no emoji in the page's own copy", f"{emo}")

# ------------------------------------------------------------------ summary
print(f"\n== Summary: {CHECKS[0]} checks, {len(FAILS)} failed")
for f in FAILS:
    print("  FAIL:", f)
