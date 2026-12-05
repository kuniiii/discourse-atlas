"""Check the Method page (method/index.html) against the data, by code separate from build_method.py.

  .venv/bin/python -I scripts/launch/check_method.py [--work DIR] [--raw DIR] [--public]

Fails (exit 1) when:
  1. the template types a number of its own (a digit outside {{...}}, outside <code> and the section numbers);
  2. a number on the built page is not a number of a fact in method/facts.json (axis tick labels, class="tick" in the
     pictures, are a scale and not read);
  3. a fact differs from the value recomputed here from the data, by other code than the build's;
  4. the page holds a private or banned string (tailnet, workers.dev, employer names, Inter, an em dash);
  5. an objection in method/objections.json has no answer on the page, or points at a missing section;
  6. a script the rerun steps name does not exist, or the map's data ships a text field beyond titles;
  7. with --public: a choice only Peter makes is still open (in facts.json, a class="todo" span or "Peter decides" on the page).
     Without --public the placeholders are listed, and build_site.py --launch fails on them too.
"""
import base64, collections, glob, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_method as B  # only for the folder lookup and the number formats, never for a fact

ROOT = B.ROOT
fails, notes = [], []


def fail(msg):
    fails.append(msg)


def visible(page):
    body = re.sub(r"<(style|script|head)[^>]*>.*?</\1>", " ", page, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)))


NAMES = re.compile(r"\bCC0\b|\bCC BY(?:-NC)? 4\.0\b|\bApache 2\.0\b")  # names that hold a digit (a licence), not numbers
TICKS = re.compile(r"<text\b[^>]*\bclass=\"tick\"[^>]*>.*?</text>", re.S)  # axis tick labels: a scale, not a finding


def numbers(text):
    return re.findall(r"\d+(?:[.,]\d+)*", NAMES.sub(" ", text))


def recompute(work, raw):
    """the facts by separate reads: other files where one exists, other fields where not"""
    R = {}
    A = json.load(open(os.path.join(ROOT, "atlas-v4", "atlas.v1.json")))
    it = A["items"]
    N = len(it["id"])
    twin = {t for t, v in A["twins"]}
    R["items_total"] = B.n(N)
    R["works"] = B.n(N - len(twin))
    R["twins"] = B.n(len(A["twins"]))
    lenses = A["lenses"]
    res = lenses.index("research")
    R["research_works"] = B.n(sum(1 for i in range(N) if it["l"][i] == res and i not in twin))
    R["builder_works"] = B.n(sum(1 for i in range(N) if it["l"][i] != res))
    by_lens = dict(zip(lenses, A["lens_n"]))
    R["talks"] = B.n(by_lens["talks"])
    R["podcasts"] = B.n(by_lens["podcasts"])
    R["yc_kept"] = B.n(by_lens["yc"])
    g = {x["key"]: x["n"] for x in A["groups"]}
    R["aie"] = B.n(g["aie"])
    R["design_talks"] = B.n(g["config"] + g["hatch"])
    R["uist"] = B.n(g["uist"])
    R["uist_ai"] = B.n(g["uist_ai"])
    R["arxiv_ai"] = B.n(g["arxiv"])
    R["hn_ai"] = B.n(g["news"])
    R["venue_kept"] = B.n(g["venue"] - g["uist"])
    R["regions"] = B.n(len(A["regions"]))
    R["clusters"] = B.n(len(A["clusters"]))
    R["currents"] = B.n(len(A["currents"]))
    R["outside"] = B.n(N - len(twin) - sum(c["inside"] for c in A["clusters"]))
    # counts.json, a separate count of the corpus
    c = json.load(open(os.path.join(ROOT, "corpus", "counts.json")))
    rows = c["rows"]
    assert B.n(sum(v["n"] for k, v in rows.items() if k.startswith("research|") and "UIST" not in k and "arXiv" not in k)) == R["venue_kept"]
    assert B.n(sum(v["n"] for k, v in rows.items() if k.startswith("yc|"))) == R["yc_kept"]
    # the stranded moves, from their own file
    sj = json.load(open(os.path.join(work, "stranded.json")))
    R["st_moved"] = B.n(len(sj["moves"]))
    R["st_pct"] = B.pc(len(sj["moves"]) / N, 1)
    # audits: recompute precision and recall from the strata, weighted by stratum size
    ah = json.load(open(os.path.join(work, "ai-audit-history.json")))
    for src, key in (("arxiv", "arxiv"), ("hn", "hn")):
        kept_ai = kept = ai_all = 0.0
        for k, s in ah["by_stratum"].items():
            source, kind, _ = k.split("|")
            if source != src:
                continue
            judged = s["yes"] + s["no"]
            if not judged:
                continue
            ai = s["population"] * s["yes"] / judged
            ai_all += ai
            if kind in ("both", "word only", "Jev only"):
                kept += s["population"]
                kept_ai += ai
        R[key + "_p"] = B.pc(kept_ai / kept)
        R[key + "_r"] = B.pc(kept_ai / ai_all)
    R["hn_miss"] = str(100 - int(R["hn_r"]))
    # raw lists
    hn = set()
    for f in glob.glob(os.path.join(raw, "hn", "2*.json")):
        hn |= {s["objectID"] for s in json.load(open(f))["stories"] if s.get("points", 0) >= 150}
    R["hn_listed"] = B.n(len(hn))
    ax = {}
    for f in glob.glob(os.path.join(raw, "arxiv-hc", "2*.json")):
        for p in json.load(open(f))["papers"]:
            ax[p["id"]] = p["primary"]
    R["arxiv_listed"] = B.n(len(ax))
    R["arxiv_primary"] = B.n(sum(1 for v in ax.values() if v == "cs.HC"))
    # phrases per work, by the page's lens and weight codes (venue papers have weight code 1)
    off = base64.b64decode(A["ph"]["off"])
    import struct
    o = struct.unpack(f"<{len(off) // 4}I", off)
    news = lenses.index("news")
    per = collections.defaultdict(list)
    for i in range(N):
        s = "news" if it["l"][i] == news else ("venue" if it["w"][i] & 3 == 1 else "arxiv") if it["l"][i] == res else None
        if s:
            per[s].append(o[i + 1] - o[i])
    R["ph_venue"] = f"{sum(per['venue']) / len(per['venue']):.1f}"
    R["ph_arxiv"] = f"{sum(per['arxiv']) / len(per['arxiv']):.1f}"
    R["ph_hn"] = f"{sum(per['news']) / len(per['news']):.1f}"
    # signal: talks with views, works with citations above zero
    sg = it["sg"]
    R["sig_talks"] = B.n(sum(1 for i in range(N) if it["l"][i] == lenses.index("talks") and (sg[i] or 0) > 0))
    yt = A["url_prefixes"].index("https://www.youtube.com/watch?v=")
    R["sig_pods"] = B.n(sum(1 for i in range(N) if it["l"][i] == lenses.index("podcasts") and it["p"][i] == yt and (sg[i] or 0) > 0))  # views come from YouTube; a few episodes there show none
    R["sig_yc"] = B.n(sum(1 for i in range(N) if it["l"][i] == lenses.index("yc") and (sg[i] or 0) > 0))
    # the chapter's pictures: the stranded case from stranded.json, the streams from meta.stream_n, the example place
    mv = {m["id"]: m for m in sj["moves"]}
    case = mv["H17477"]
    R["case_from"] = A["regions"][case["from"]["region"]]["name"]
    R["case_to"] = A["regions"][case["to"]["region"]]["name"]
    R["case_far"] = f"{case['far']:.2f}"
    R["st_far_max"] = f"{max(m['far'] for m in sj['moves']):.2f}"
    for name, tot in zip(A["streams"], A["meta"]["stream_n"]):
        R[f"sm_{name}_total"] = B.n(tot)
    fg = json.load(open(os.path.join(ROOT, "method", "data", "figures.json")))
    if fg["space"] != A["meta"]["space"] or fg["atlas_works"] != N - len(twin):
        fail("method/data/figures.json was computed on another map: rerun scripts/launch/method_figures.py")
    ex = json.load(open(os.path.join(ROOT, "method", "facts.json")))["facts"].get("ex_code")
    R["ex_works"] = B.n(next(c["works"] for c in A["clusters"] if c["code"] == ex))
    # seed stability: the means again from the pairs
    sp = os.path.join(ROOT, "method", "data", "seed-stability.json")
    if os.path.exists(sp):
        ss = json.load(open(sp))
        for lv, a, s in (("region", "reg_ari", "reg_same"), ("cluster", "cl_ari", "cl_same")):
            P = ss["pairs"][lv]
            R[a] = f"{sum(p['ari'] for p in P) / len(P):.2f}"
            R[s] = B.pc(sum(p["same_share"] for p in P) / len(P))
        R["seeds_n"] = B.n(len({s for p in ss["pairs"]["region"] for s in p["seeds"]}))
    return R, A


def main():
    work, raw = B.data_dir("--work", "work"), B.data_dir("--raw", "raw")
    tpl = open(os.path.join(ROOT, "method", "template.html")).read()
    page = open(os.path.join(ROOT, "method", "index.html")).read()
    FJ = json.load(open(os.path.join(ROOT, "method", "facts.json")))
    F = FJ["facts"]

    # 1. the template types no number of its own
    t = re.sub(r"\{\{[^}]*\}\}", " ", tpl)
    t = re.sub(r"<code>.*?</code>", " ", t)
    t = re.sub(r'<span class="no">\d+</span>', " ", t)
    for d in numbers(visible(t)):
        fail(f"the template types the number {d}")
    # the build script types none into the page either: every digit in a block it adds comes from a fact
    # 2. every number on the page is a number of a fact
    allowed = {x for v in F.values() for x in numbers(str(v))}
    allowed |= {x.replace(",", "") for x in allowed}
    pv = visible(re.sub(r"<code>.*?</code>", " ", re.sub(r'<span class="no">\d+</span>', " ", TICKS.sub(" ", page))))
    pv = pv.replace("1 is the same grouping, 0 is chance", " ")  # the definition of the index, not a measurement
    stray = sorted({d for d in numbers(pv) if d not in allowed})
    for d in stray:
        fail(f"the page shows {d}, which no fact gives")
    # 3. facts against the recomputed values
    R, A = recompute(work, raw)
    for k, v in R.items():
        if k not in F:
            fail(f"recomputed {k} but the build gives no such fact")
        elif F[k] != v:
            fail(f"{k}: page {F[k]}, recomputed {v}")
    notes.append(f"{len(R)} of {len(F)} facts recomputed by separate code")
    # 4. banned strings
    low = page.lower()
    for bad in ("ts.net", "tailfa", "workers.dev", "EMPLOYER_REDACTED", "EMPLOYER_REDACTED", "dotclaude", ".config/jev", "localhost"):
        if bad in low:
            fail(f"the page holds {bad}")
    if re.search(r"family=Inter\b|['\"]Inter( Tight)?['\"]", page):
        fail("the page names Inter")
    if "—" in page:
        fail("the page has an em dash")
    # 5. objections
    ob = json.load(open(os.path.join(ROOT, "method", "objections.json")))["objections"]
    per = collections.Counter(o["reader"] for o in ob)
    if any(v < 5 for v in per.values()) or len(per) < 3:
        fail(f"objections per reader: {dict(per)}; five each from three readers")
    text = visible(page)
    for o in ob:
        if f'id="{o["section"]}"' not in page:
            fail(f"objection points at a missing section: {o['section']}")
        for key in ("answer", "limit"):
            if key in o and o[key] not in text:
                fail(f"no {key} on the page for: {o['says']}")
    opened = [o for o in ob if o.get("open")]
    notes.append(f"{len(ob)} objections answered on the page, {len(opened)} of them open until Peter decides")
    # 6. scripts named in the rerun steps exist; the data ships titles, not texts
    for name in re.findall(r"<code>([\w\-/]+\.py)", page):
        hits = glob.glob(os.path.join(ROOT, "scripts", "**", os.path.basename(name)), recursive=True) + \
            [p for p in [os.path.join(ROOT, name)] if os.path.exists(p)]
        if not hits:
            fail(f"the rerun steps name {name}, which is not in the repo")
    strings = [k for k, v in A["items"].items() if any(isinstance(x, str) for x in v[:50])]
    if sorted(strings) != ["d", "id", "t", "u"]:
        fail(f"the map's items carry text fields {strings}; the rights section says only title, link and date")
    longest = max(len(x) for x in A["items"]["t"])
    if longest > 300:
        fail(f"a title of {longest} characters: more than a title")
    # 7. Peter's choices
    # the page itself, not only facts.json: a placeholder span or "Peter decides" a visitor would read
    left = re.findall(r'<span class="todo">([^<]*)</span>', page) + \
        re.findall(r"Peter (?:decides|states)", visible(re.sub(r'<span class="todo">[^<]*</span>', " ", page)))
    if "--public" in sys.argv and (FJ["todo"] or left):
        fail(f"{len(set(FJ['todo']) | set(left))} choices only Peter makes are open on the page: {sorted(set(FJ['todo']) | set(left))}")
    notes.append(f"{len(left)} placeholders on the page ({'; '.join(sorted(set(left)))}); seed stability {'measured' if FJ['seed_measured'] else 'not measured yet'}")
    for x in notes:
        print("  " + x)
    if fails:
        print(f"FAIL {len(fails)}")
        for x in fails:
            print("  - " + x)
        sys.exit(1)
    print("OK method page")


if __name__ == "__main__":
    main()
