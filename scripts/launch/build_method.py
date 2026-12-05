"""The Method page of the AI Discourse Atlas (launch brief "method-page", 5 Dec 2026).

  .venv/bin/python -I scripts/launch/build_method.py [--work DIR] [--raw DIR] [--public]

Reads the data the map is built from and writes two files:
  method/facts.json   every number the page prints, with the file it came from
  method/index.html   method/template.html with each {{name}} filled from the facts; static, readable with no script

The page types no number of its own: a number in the template is a {{name}}. scripts/launch/check_method.py
recomputes the facts by separate code and fails when a number on the page is not one of them.

Inputs. In git: atlas-v4/atlas.v1.json (what the map ships), corpus/items.jsonl, corpus/counts.json,
corpus/map.json. Not in git (big or fetched): corpus/work/ (audits, the naming run, checks) and corpus/raw/
(what each source listed). In a worktree these sit in the main checkout; --work and --raw default to the first of
<repo>/corpus/work and <main checkout>/corpus/work that exists. method/data/seed-stability.json comes from
scripts/launch/seed_stability.py (heavy); without it the page says "not measured yet".

--public leaves the build failing while a {{todo:...}} (a choice only Peter makes) is left in the page.
"""
import base64, collections, glob, html, json, os, re, subprocess, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "method")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def main_checkout():
    try:
        common = subprocess.run(["git", "-C", ROOT, "rev-parse", "--git-common-dir"], capture_output=True, text=True,
                                check=True).stdout.strip()
        return os.path.dirname(os.path.abspath(os.path.join(ROOT, common)))
    except Exception:
        return ROOT


def data_dir(flag, sub):
    if flag in sys.argv:
        return sys.argv[sys.argv.index(flag) + 1]
    for base in (ROOT, main_checkout()):
        p = os.path.join(base, "corpus", sub)
        if os.path.isdir(p):
            return p
    raise SystemExit(f"no corpus/{sub} found; pass {flag} DIR")


# formatting: the page shows numbers only through these, so the check can format its own values the same way
def n(x):
    return f"{int(round(x)):,}"


def pc(x, digits=0):
    """a share 0..1 as a percentage without the sign"""
    return f"{100 * x:.{digits}f}"


def month_name(ym):
    y, m = ym.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def day_name(iso):
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def load(path):
    with open(path) as f:
        return json.load(f)


def facts(work, raw):
    F, SRC = {}, {}

    def put(key, value, src):
        F[key] = value
        SRC[key] = src

    A = load(os.path.join(ROOT, "atlas-v4", "atlas.v1.json"))
    meta = A["meta"]
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    ids = {r["id"] for r in items}
    work_rows = [r for r in items if not (r.get("twin_of") in ids)]
    counts = load(os.path.join(ROOT, "corpus", "counts.json"))
    a_json, i_json, c_json = "atlas-v4/atlas.v1.json", "corpus/items.jsonl", "corpus/counts.json"

    # 1. what this is
    put("items_total", n(counts["total"]), c_json)
    put("works", n(meta["works"]), a_json + " meta.works")
    put("twins", n(meta["twins_n"]), a_json + " meta.twins_n")
    side = collections.Counter("research" if r["lens"] == "research" else "builders" for r in work_rows)
    put("research_works", n(side["research"]), i_json + " (a preprint of a venue paper counted once)")
    put("builder_works", n(side["builders"]), i_json)
    put("month_first", month_name(meta["months"][0]), a_json + " meta.months")
    put("month_last", month_name(meta["months"][-1]), a_json + " meta.months")

    # 2. what is in, per source (listed = what the source's own list held, kept = on the map)
    by_src = collections.Counter(r["source"] for r in items)
    talks = [r for r in items if r["lens"] == "talks"]
    aie = [r for r in talks if r["source"].startswith("AI Engineer")]
    design = [r for r in talks if not r["source"].startswith("AI Engineer")]
    put("talks", n(len(talks)), i_json)
    put("aie", n(len(aie)), i_json)
    put("aie_events", n(len({r["source"] for r in aie})), i_json + " (distinct AI Engineer events)")
    put("design_talks", n(len(design)), i_json + " (Figma Config and Hatch)")
    put("design_talks_ai", n(sum(1 for r in design if r["ai"])), i_json)
    uist = [r for r in items if "UIST" in r["source"]]
    put("uist", n(len(uist)), i_json)
    put("uist_ai", n(sum(1 for r in uist if r["ai"])), i_json)
    av = load(os.path.join(work, "ai-audit-venues.json"))
    put("venue_listed", n(av["overall"]["population"]), "corpus/work/ai-audit-venues.json overall.population")
    put("venue_kept", n(sum(1 for r in items if r["lens"] == "research" and r.get("track") == "main" and "UIST" not in r["source"])),
        i_json + " (main-track venue papers other than UIST)")
    ax = {}
    for f in sorted(glob.glob(os.path.join(raw, "arxiv-hc", "2*.json"))):
        for p in load(f)["papers"]:
            ax[p["id"]] = p
    put("arxiv_listed", n(len(ax)), "corpus/raw/arxiv-hc/*.json (distinct ids)")
    put("arxiv_primary", n(sum(1 for p in ax.values() if p.get("primary") == "cs.HC")), "corpus/raw/arxiv-hc/*.json primary")
    put("arxiv_ai", n(by_src["arXiv cs.HC"]), i_json)
    hn, hn_rule, fetched = set(), set(), []
    for f in sorted(glob.glob(os.path.join(raw, "hn", "2*.json"))):
        d = load(f)
        fetched.append(d["fetched_at"])
        hn_rule.add(d["rule"])
        hn |= {s["objectID"] for s in d["stories"]}
    for f in sorted(glob.glob(os.path.join(raw, "arxiv-hc", "2*.json"))) + sorted(glob.glob(os.path.join(raw, "venues", "*.json"))):
        d = load(f)
        if isinstance(d, dict) and d.get("fetched_at"):
            fetched.append(d["fetched_at"])
    (pts,) = {int(m) for r in hn_rule for m in re.findall(r"points>=(\d+)", r)}
    put("hn_points_min", n(pts), "corpus/raw/hn/*.json rule")
    put("hn_listed", n(len(hn)), "corpus/raw/hn/*.json (distinct story ids)")
    put("hn_ai", n(by_src["Hacker News"]), i_json)
    yc = load(os.path.join(raw, "yc-all.json"))
    batches = {r["batch"] for r in items if r["lens"] == "yc"}
    yc_kept = [r for r in items if r["lens"] == "yc"]
    yc_batch_names = {r["source"].replace("Y Combinator ", "") for r in yc_kept}
    put("yc_listed", n(sum(1 for c in yc["companies"] if c.get("batch") in yc_batch_names or c.get("batch") in batches)),
        "corpus/raw/yc-all.json (companies in the batches on the map)")
    put("yc_kept", n(len(yc_kept)), i_json)
    put("yc_updated", day_name(yc["last_updated"]), "corpus/raw/yc-all.json last_updated")
    pods = [r for r in items if r["lens"] == "podcasts"]
    put("podcasts", n(len(pods)), i_json)
    put("podcast_shows", n(len({r["source"] for r in pods})), i_json)
    put("fetch_first", day_name(min(fetched)), "corpus/raw/{hn,arxiv-hc,venues} fetched_at")
    put("fetch_last", day_name(max(fetched)), "corpus/raw/{hn,arxiv-hc,venues} fetched_at")
    a, b = (datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (min(fetched), max(fetched)))
    put("fetch_range", day_name(min(fetched)) if a.date() == b.date() else
        f"{a.day} to {day_name(max(fetched))}" if (a.year, a.month) == (b.year, b.month) else
        f"{day_name(min(fetched))} to {day_name(max(fetched))}", "corpus/raw/{hn,arxiv-hc,venues} fetched_at")
    put("year_first", meta["months"][0][:4], a_json + " meta.months")
    put("year_last", meta["months"][-1][:4], a_json + " meta.months")
    ml = [s for s in by_src if re.search(r"NeurIPS|ICML|ICLR|\bACL\b|EMNLP|AAAI", s)]
    assert not ml, f"an ML venue is in the corpus: {ml}; the page says none is"

    # the about-AI flag
    ah = load(os.path.join(work, "ai-audit-history.json"))
    jev = load(os.path.join(work, "jev-about-ai.json"))
    put("audit_hist_n", n(ah["sample"]), "corpus/work/ai-audit-history.json sample")
    put("audit_ven_n", n(av["sample"]), "corpus/work/ai-audit-venues.json sample")
    put("arxiv_p", pc(ah["arxiv"]["precision"]), "ai-audit-history.json arxiv.precision")
    put("arxiv_r", pc(ah["arxiv"]["recall"]), "ai-audit-history.json arxiv.recall")
    put("hn_p", pc(ah["hn"]["precision"]), "ai-audit-history.json hn.precision")
    put("hn_r", pc(ah["hn"]["recall"]), "ai-audit-history.json hn.recall")
    put("hn_miss", pc(1 - ah["hn"]["recall"]), "1 - ai-audit-history.json hn.recall")
    put("ven_p", pc(av["overall"]["precision"]), "ai-audit-venues.json overall.precision")
    put("ven_r", pc(av["overall"]["recall"], 1), "ai-audit-venues.json overall.recall")
    low = min((k for k in av if isinstance(av[k], dict) and "precision" in av[k] and k != "overall"), key=lambda k: av[k]["precision"])
    put("ven_low_name", low, "ai-audit-venues.json (lowest precision)")
    put("ven_low_p", pc(av[low]["precision"]), f"ai-audit-venues.json {low}.precision")
    put("jev_model", jev["model"], "corpus/work/jev-about-ai.json model")
    put("jev_cost", f"{jev['cost_usd']:.2f}", "corpus/work/jev-about-ai.json cost_usd")

    # 3. how a work gets its place
    sp = load(os.path.join(work, meta["space"][:-4] + ".json"))
    em = sp["emb_meta"]
    put("model", meta["model"], a_json + " meta.model")
    import numpy as np
    dim = np.load(os.path.join(work, meta["space"]), mmap_mode="r").shape[1]
    put("dim", n(dim), "corpus/work/" + meta["space"] + " shape")
    put("talk_abs", n(em["talk_abstracts_used"]), "corpus/work/" + meta["space"][:-4] + ".json emb_meta.talk_abstracts_used")
    assert em["hn_mode"] == "self+link+comments", "the page says HN text is the post, the linked page and top comments"
    (coral,) = re.findall(r"coral\s*([\d.]+)", meta["transform"])
    put("coral", coral, a_json + " meta.transform")
    put("fit_n", n(meta["fit_n"]), a_json + " meta.fit_n")
    put("cap", n(meta["cap"]), a_json + " meta.cap")
    put("rest", n(meta["total"] - meta["fit_n"]), a_json + " meta.total - meta.fit_n")
    lay = meta["layout"]
    put("nn", re.search(r"n_neighbors (\d+)", lay).group(1), a_json + " meta.layout")
    put("md", re.search(r"min_dist ([\d.]+)", lay).group(1), a_json + " meta.layout")
    put("seed", re.search(r"seed (\d+)", lay).group(1), a_json + " meta.layout")
    put("dims_map", re.search(r"UMAP (\d+)D", lay).group(1), a_json + " meta.layout")
    put("dims_groups", re.search(r"UMAP (\d+)D", meta["clusters"]).group(1), a_json + " meta.clusters")
    put("regions", n(len(A["regions"])), a_json + " regions")
    put("clusters", n(len(A["clusters"])), a_json + " clusters")
    put("arxiv_stream", n(meta["stream_n"][2]), a_json + " meta.stream_n")
    put("hn_stream", n(meta["stream_n"][3]), a_json + " meta.stream_n")

    # 4. stability
    st = meta["stranded"]
    rule = st["rule"]
    put("st_far", re.search(r"more than ([\d.]+) of the map", rule).group(1), a_json + " meta.stranded.rule")
    put("st_k", re.search(r"its (\d+) nearest", rule).group(1), a_json + " meta.stranded.rule")
    put("st_same", re.search(r"fewer than (\d+)%", rule).group(1), a_json + " meta.stranded.rule")
    put("st_moved", n(st["moved"]), a_json + " meta.stranded.moved")
    put("st_of", n(st["of"]), a_json + " meta.stranded.of")
    put("st_pct", pc(st["moved"] / st["of"], 1), a_json + " meta.stranded")
    outside = meta["works"] - meta["inside_total"]
    put("outside", n(outside), a_json + " meta.works - meta.inside_total")
    put("outside_pct", pc(outside / meta["works"]), a_json + " meta")
    cc = load(os.path.join(work, "map_cap_check.json"))
    assert cc["space"] == meta["space"], "the cap check was run on another space"
    put("cap_ari", f"{cc['region_ari']:.2f}", "corpus/work/map_cap_check.json region_ari")
    ss_path = os.path.join(OUT, "data", "seed-stability.json")
    if os.path.exists(ss_path):
        ss = load(ss_path)
        assert ss["space"] == meta["space"], "the seed run was on another space"
        r, c = ss["summary"]["region"], ss["summary"]["cluster"]
        put("seeds_n", n(len(ss["seeds"])), "method/data/seed-stability.json seeds")
        put("seed_list", ", ".join(str(s) for s in ss["seeds"]), "method/data/seed-stability.json seeds")
        put("reg_ari", f"{r['ari_mean']:.2f}", "seed-stability.json summary.region.ari_mean")
        put("reg_ari_min", f"{r['ari_min']:.2f}", "seed-stability.json summary.region.ari_min")
        put("reg_ari_max", f"{r['ari_max']:.2f}", "seed-stability.json summary.region.ari_max")
        put("reg_same", pc(r["same_mean"]), "seed-stability.json summary.region.same_mean")
        put("reg_same_min", pc(r["same_min"]), "seed-stability.json summary.region.same_min")
        put("cl_ari", f"{c['ari_mean']:.2f}", "seed-stability.json summary.cluster.ari_mean")
        put("cl_same", pc(c["same_mean"]), "seed-stability.json summary.cluster.same_mean")
        F["_seed"] = True
    else:
        F["_seed"] = False
    cs = load(os.path.join(work, "currents_stability.json"))
    put("cur_resample", f"{cs['mean']['resample']:.2f}", "corpus/work/currents_stability.json mean.resample")

    # 5. who named what
    nr = load(os.path.join(work, "naming-run-2026-12-03-fulltext.json"))
    grp = [g for g in nr["groups"] if g["level"] in ("region", "cluster")]
    assert len(grp) == len(A["regions"]) + len(A["clusters"]), "the naming run does not cover every group of the map"
    put("names_new", n(sum(1 for g in grp if not g["kept"])), "corpus/work/naming-run-2026-12-03-fulltext.json")
    put("names_kept", n(sum(1 for g in grp if g["kept"])), "corpus/work/naming-run-2026-12-03-fulltext.json")
    put("names_date", day_name(nr["date"]), "naming-run-2026-12-03-fulltext.json date")
    put("namer", nr["by"].split(",")[0], "naming-run-2026-12-03-fulltext.json by")
    nf = load(os.path.join(ROOT, "areas", "ai-discourse", "labels", "name-fit.json"))   # the checker pass by code
    nf_src = "areas/ai-discourse/labels/name-fit.json"
    assert nf["checked"] == len(A["regions"]) + len(A["clusters"]), "the name-fit pass does not cover every place"
    put("fit_date", day_name(nf["date"]), nf_src + " date")
    put("fit_top", n(max(len(c["phrases"]) for c in A["clusters"])), a_json + " clusters[].phrases (the top phrases a name is checked against)")
    put("fit_under", n(nf["under_cut"]), nf_src + " under_cut")
    put("fit_renamed", n(nf["renamed_under_cut"]), nf_src + " renamed_under_cut")
    put("fit_kept", n(nf["kept_under_cut"]), nf_src + " kept_under_cut")
    put("fit_mixed", n(nf["renamed_mixed"]), nf_src + " renamed_mixed")
    put("currents", n(len(A["currents"])), a_json + " currents")
    put("phrases_vocab", n(len(A["vocab"])), a_json + " vocab")

    # 6. picks: what signal each source has (a preprint of a venue paper is not a work of its own)
    sg = dict(zip(A["items"]["id"], A["items"]["sg"]))
    lens_of = {r["id"]: r["lens"] for r in work_rows}
    have = collections.Counter(lens_of[i] for i in lens_of if (sg.get(i) or 0) > 0)
    tot = collections.Counter(lens_of.values())
    put("sig_talks", n(have["talks"]), a_json + " items.sg > 0, talks")
    put("sig_research", n(have["research"]), a_json + " items.sg > 0, research works")
    put("sig_news", n(have["news"]), a_json + " items.sg > 0, Hacker News")
    put("sig_yc", n(have["yc"]), a_json + " items.sg > 0, YC")
    put("sig_pods", n(have["podcasts"]), a_json + " items.sg > 0, podcasts")
    put("research_works_sg", n(tot["research"]), i_json)
    put("news_n", n(tot["news"]), i_json)
    picks_js = os.path.join(ROOT, "atlas-v4", "src", "picks.js")
    F["_picks_built"] = os.path.exists(picks_js)
    # the rule's one constant: read from picks.js when it exists (a const named PER_SOURCE), else the brief's value
    per = re.search(r"PER_SOURCE\s*=\s*(\d+)", open(picks_js).read()) if F["_picks_built"] else None
    put("picks_per_source", per.group(1) if per else "2",
        "atlas-v4/src/picks.js PER_SOURCE" if per else "advisor/INTENT-AND-PLAN.md 3.1 (picks.js not built yet)")
    # the on-topic and one-story constants, read from picks.js the same way
    pj = open(picks_js).read() if F["_picks_built"] else ""
    for key, const, fmt in (("picks_topic", "TOPIC", lambda x: x), ("picks_near_strong", "NEAR_STRONG", lambda x: str(round(float(x) * 100))),
                            ("picks_same", "SAME", lambda x: x)):
        m = re.search(const + r"\s*=\s*([\d.]+)", pj)
        put(key, fmt(m.group(1)) if m else "?", "atlas-v4/src/picks.js " + const)

    # 7. limits: phrases per work by stream, from what the map ships (atlas.v1.json ph.off)
    off = np.frombuffer(base64.b64decode(A["ph"]["off"]), dtype=np.uint32)
    k = np.diff(off.astype(np.int64))
    stream = {r["id"]: ("venue" if r["lens"] == "research" and r.get("track") == "main" else
                        "arxiv" if r["lens"] == "research" else r["lens"]) for r in items}
    per = collections.defaultdict(list)
    for i, idv in enumerate(A["items"]["id"]):
        per[stream[idv]].append(int(k[i]))
    for s, key in (("venue", "ph_venue"), ("arxiv", "ph_arxiv"), ("news", "ph_hn")):
        put(key, f"{sum(per[s]) / len(per[s]):.1f}", a_json + f" ph.off, mean over {s}")
    lastm = meta["months"][-1]
    q = meta["quarters"][-1]
    put("last_q", q.replace("-", " "), a_json + " meta.quarters")
    put("last_q_months", n(sum(1 for m in meta["months"] if m[:4] == q[:4] and (int(m[5:]) - 1) // 3 + 1 == int(q[-1]))),
        a_json + " meta.months in the last quarter")
    assert lastm == meta["months"][-1]

    # 8. rights: what a work ships as
    put("item_fields", ", ".join(sorted(A["items"])), a_json + " items")
    return F, SRC


def pipeline_figure(F):
    """the one picture: from text to a place, five steps, every number from the facts"""
    steps = [
        ("Text", f"{F['items_total']} items", "an abstract, a description, show notes, or a post with its linked page and top comments"),
        ("Numbers", f"{F['dim']} per item", f"from a text model, {F['model']}"),
        ("Even out sources", f"CORAL {F['coral']}", "each source centred and its spread matched, so style does not decide the place"),
        ("Fit", f"{F['fit_n']} items", f"arXiv and Hacker News capped at {F['cap']} each; the other {F['rest']} placed onto the fit"),
        ("Place and group", f"{F['regions']} regions, {F['clusters']} clusters",
         f"UMAP in {F['dims_map']}D draws the map; UMAP in {F['dims_groups']}D and Ward linkage make the groups"),
        ("Check", f"{F['st_moved']} moved", "a work stranded far from the works it reads like moves to them"),
    ]
    out = ['<figure class="flow" aria-labelledby="flow-cap"><ol>']
    for i, (h, num, txt) in enumerate(steps):
        out.append(f'<li><span class="step">{html.escape(h)}</span><b class="num">{html.escape(num)}</b>'
                   f'<span class="txt">{html.escape(txt)}</span></li>')
    out.append('</ol><figcaption id="flow-cap">From a text to a place on the map. Near means similar text. '
               'Far does not mean unrelated, and the axes mean nothing.</figcaption></figure>')
    return "\n".join(out)


def render(F):
    t = open(os.path.join(OUT, "template.html")).read()
    blocks = {
        "FIGURE": pipeline_figure(F),
        "SEED": (
            f"Refitted with {F['seeds_n']} seeds ({F['seed_list']}) and nothing else changed, the regions agree at an "
            f"adjusted Rand index of {F['reg_ari']} on average (from {F['reg_ari_min']} to {F['reg_ari_max']}; 1 is the same "
            f"grouping, 0 is chance). Paired up one to one, {F['reg_same']}% of works land in the matching region "
            f"(at worst {F['reg_same_min']}%). Clusters agree at {F['cl_ari']}, with {F['cl_same']}% of works in the matching cluster."
        ) if F["_seed"] else
        ('How much the regions move under another seed: <span class="todo">not measured yet</span>.'),
        "PICKS_NOTE": "" if F["_picks_built"] else
        '<p class="draft">Draft: the picks are not on the map yet. This is the rule the picks branch builds.</p>',
    }
    for k, v in blocks.items():
        t = t.replace("{{%s}}" % k, v)

    def fill(m):
        key = m.group(1)
        if key.startswith("todo:"):
            return f'<span class="todo">{html.escape(key[5:])}</span>'
        if key not in F:
            raise SystemExit(f"template names {{{{{key}}}}}, which no fact gives")
        return html.escape(str(F[key]))

    page = re.sub(r"\{\{([^}]+)\}\}", fill, t)
    assert "{{" not in page, "a placeholder is left"
    return page


def main():
    work, raw = data_dir("--work", "work"), data_dir("--raw", "raw")
    F, SRC = facts(work, raw)
    page = render(F)
    todo = re.findall(r'<span class="todo">([^<]*)</span>', page)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "index.html"), "w") as f:
        f.write(page)
    with open(os.path.join(OUT, "facts.json"), "w") as f:
        json.dump({"facts": {k: v for k, v in F.items() if not k.startswith("_")}, "from": SRC,
                   "seed_measured": F["_seed"], "picks_built": F["_picks_built"], "todo": todo}, f, indent=1, ensure_ascii=False)
    text = re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script|head)[^>]*>.*?</\1>", " ", page, flags=re.S))
    words = len(re.findall(r"[A-Za-z0-9][\w'.,%-]*", html.unescape(text)))
    print(f"method/index.html {len(page) / 1e3:.0f} kB, about {words} words, {len(F) - 2} facts, "
          f"seed stability {'measured' if F['_seed'] else 'not measured yet'}, {len(todo)} choices left to Peter")
    if "--public" in sys.argv and todo:
        raise SystemExit(f"--public: {len(todo)} choices only Peter makes are still open: {todo}")


if __name__ == "__main__":
    main()
