"""Check the Method page (method/index.html) against the data, by code separate from build_method.py.

  .venv/bin/python -I scripts/launch/check_method.py [--work DIR] [--raw DIR] [--public]

Fails (exit 1) when:
  1. the template types a number of its own (a digit outside {{...}}, outside <code> and the section numbers);
  2. a number on the built page is not a number of a fact in method/facts.json (axis tick labels, class="tick" in the
     pictures, are a scale and not read);
  3. a fact differs from the value recomputed here from the data, by other code than the build's;
  4. the page holds a private or banned string (tailnet, workers.dev, Inter, an em dash) or matches the maintainer's
     local exclude list (areas/ai-discourse/exclude_orgs.local.txt, git ignored: the list the corpus build reads);
  5. an objection in method/objections.json has no answer on the page, or points at a missing section;
  6. a script the rerun steps name does not exist, or the map's data ships a text field beyond titles;
  7. with --public: a choice only Peter makes is still open (in facts.json, a class="todo" span or "Peter decides" on the page).
     Without --public the placeholders are listed, and build_site.py --launch fails on them too.
  8. the block "Another method." (a separate study, method/data/codebook-study.json) does not hold: a cb_* fact differs
     from a recount of the study's table by other code, a sentence or a mark of the block shows another number than the
     recount, the summary file disagrees with the study's own data where that data is at hand, the summary carries
     more than counts and names, the study's regions are no longer the map's, or the block says more than the study
     can carry (study_checks below lists the wording rules).
"""
import base64, collections, glob, hashlib, html, json, os, re, sys
from datetime import date, datetime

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


# names that hold a digit (a licence, a font, a conference year in a credit), not numbers
NAMES = re.compile(r"\bCC0\b|\bSource Serif 4\b|\bCC BY(?:-NC)? 4\.0\b|\bApache 2\.0\b|\bSIL Open Font License 1\.1\b|\bCHI 1999\b")
TICKS = re.compile(r"<text\b[^>]*\bclass=\"tick\"[^>]*>.*?</text>", re.S)  # axis tick labels: a scale, not a finding


def numbers(text):
    return re.findall(r"\d+(?:[.,]\d+)*", NAMES.sub(" ", text))


def exclude_list():
    """The maintainer's local exclude list, compiled: one regex per line, as scripts/corpus/build_corpus.py reads it.
    The file is git ignored and sits in the main checkout, so a worktree looks there too. None when there is no file."""
    for base in (ROOT, B.main_checkout()):
        p = os.path.join(base, "areas", "ai-discourse", "exclude_orgs.local.txt")
        if os.path.exists(p):
            return [re.compile(l.strip(), re.I) for l in open(p) if l.strip() and not l.lstrip().startswith("#")]
    return None


def month_no(label):
    """'Oct 2026' as a count of months, for the gap between two works of a pair"""
    m, y = label.split()
    return int(y) * 12 + "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split().index(m)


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
    # works not about AI: the rows where the count of items and the count of AI items differ
    gap = {k: v["n"] - v["ai"] for k, v in rows.items() if v["n"] != v["ai"]}
    part = lambda lens: sum(v for k, v in gap.items() if k.startswith(lens + "|"))
    R["not_ai"] = B.n(sum(gap.values()))
    R["about_ai"] = B.n(N - len(twin) - sum(gap.values()))
    R["not_ai_uist"] = B.n(g["uist_noai"])
    R["not_ai_talks"] = B.n(part("talks"))
    R["not_ai_pod"] = B.n(part("podcasts"))
    if part("research") != g["uist_noai"] or any("UIST" not in k for k in gap if k.startswith("research|")):
        fail("a research source other than UIST holds works not about AI; the page names UIST alone")
    if part("talks") + part("podcasts") + part("research") != sum(gap.values()):
        fail("a work not about AI comes from a source the page does not name as taken whole")
    R["hci_kept"] = B.n(g["venue"])
    av = json.load(open(os.path.join(ROOT, "areas", "ai-discourse", "labels", "ai-audit-venues.json")))
    R["hci_listed"] = B.n(sum(x["population"] for x in av["by_stratum"].values()) + g["uist"])
    # the podcast shows: the one taken whole is the one that holds episodes not about AI
    shows = {k.split("|", 1)[1]: v for k, v in rows.items() if k.startswith("podcasts|")}
    whole = [k for k, v in shows.items() if v["n"] != v["ai"]]
    if len(whole) != 1:
        fail(f"{len(whole)} podcast shows hold episodes not about AI; the page says one show is taken whole")
    else:
        R["pod_whole_name"] = whole[0]
        R["pod_whole_n"] = B.n(shows[whole[0]]["n"])
        R["pod_whole_ai"] = B.n(shows[whole[0]]["ai"])
        R["pod_capped_shows"] = B.n(len(shows) - 1)
        R["pod_capped_n"] = B.n(sum(v["n"] for k, v in shows.items() if k != whole[0]))
    R["pod_show_list"] = ", ".join(f"{k} ({B.n(v['n'])})" for k, v in sorted(shows.items(), key=lambda x: (-x[1]["n"], x[0])))
    # the cap: the constant in the spoken build, and no capped show above it in any quarter of the corpus
    (cap,) = re.findall(r"^CAP_DEFAULT\s*=\s*(\d+)", open(os.path.join(ROOT, "scripts", "corpus", "build_spoken.py")).read(), re.M)
    R["pod_cap"] = cap
    pods = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl")) if '"podcasts"' in l]
    pods = [r for r in pods if r["lens"] == "podcasts"]
    per_q = collections.Counter((r["source"], r["quarter"]) for r in pods if whole and r["source"] != whole[0])
    over = [k for k, v in per_q.items() if v > int(cap)]
    if over:
        fail(f"{len(over)} show-and-quarter cells hold more than {cap} episodes; the page says at most {cap}")
    # the model's answers, from the committed answer files: which episodes it answered for, and what both passes cost
    lab = os.path.join(ROOT, "areas", "ai-discourse", "labels")
    j1, j2 = (json.load(open(os.path.join(lab, f))) for f in ("jev-about-ai.json", "jev-about-ai-raw.json"))
    answered = sum(1 for r in pods if r["id"] in j1["answers"] or r["id"] in j2["answers"])
    R["jev_pods"] = B.n(answered)
    R["pods_no_jev"] = B.n(len(pods) - answered)
    R["jev_cost"] = f"{j1['cost_usd'] + j2['cost_usd']:.2f}"
    # AI Engineer event months: the seed's month against the corpus month and the first upload of each event's videos
    (late,) = re.findall(r"^LATE_MONTHS\s*=\s*(\d+)", open(os.path.join(ROOT, "scripts", "corpus", "build_spoken.py")).read(), re.M)
    R["late_gap"] = late
    seed = collections.defaultdict(set)
    for l in open(os.path.join(lab, "seed-2026-11-30.jsonl")):
        r = json.loads(l)
        if r["lens"] == "talks" and r["source"].startswith("AI Engineer"):
            seed[r["source"]].add(r["month"])
    talks = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl")) if '"AI Engineer' in l]
    talks = [r for r in talks if r["lens"] == "talks" and r["source"].startswith("AI Engineer")]
    first = {}
    for r in talks:
        f = os.path.join(raw, "spoken", "aie-talks", "v", r["url"].rsplit("v=", 1)[-1] + ".json")
        if os.path.exists(f):
            u = json.load(open(f)).get("upload_date") or ""
            if u:
                first[r["source"]] = min(first.get(r["source"], u), u)
    apart = lambda a, b: (int(b[:4]) - int(a[:4])) * 12 + int(b[4:6] if len(b) == 8 else b[5:7]) - int(a[5:7])
    moved = []
    for s in sorted({r["source"] for r in talks}):
        (mo,) = {r["month"] for r in talks if r["source"] == s}
        (was,) = seed[s]
        want = f"{first[s][:4]}-{first[s][4:6]}" if s in first and apart(was, first[s]) > int(late) else was
        if mo != want:
            fail(f"{s} sits in {mo}; by the page's rule it sits in {want}")
        if mo != was:
            moved.append((s, was, mo, sum(1 for r in talks if r["source"] == s)))
    R["late_moved"] = B.n(len(moved))
    if len(moved) == 1:
        s, was, mo, k = moved[0]
        R["late_event"], R["late_n"], R["late_month"], R["late_to"] = s, B.n(k), B.month_name(was), B.month_name(mo)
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
    # the miss per half-year, by the same weighting, from the committed copy of the audit
    al = json.load(open(os.path.join(ROOT, "areas", "ai-discourse", "labels", "ai-audit-history.json")))
    half = collections.defaultdict(lambda: [0.0, 0.0])   # half-year -> [AI stories kept, AI stories in all]
    neither = []
    for k, s in al["by_stratum"].items():
        source, kind, h = k.split("|")
        judged = s["yes"] + s["no"]
        if source != "hn" or not judged:
            continue
        ai = s["population"] * s["yes"] / judged
        half[h][1] += ai
        if kind == "neither":
            neither.append((judged, s["yes"]))
        else:
            half[h][0] += ai
    name = lambda h: f"the {'first' if h.endswith('H1') else 'second'} half of {h[:4]}"
    miss = [f"{B.pc(1 - half[h][0] / half[h][1])}% in {name(h)}" for h in sorted(half)]
    R["hn_miss_by_half"] = ", ".join(miss[:-1]) + " and " + miss[-1]
    if len({j for j, _ in neither}) != 1:
        fail("the audit judged a different number of left-out stories per half-year; the page gives one number")
    R["hn_neither_n"] = B.n(neither[0][0])
    R["hn_neither_yes_min"] = B.n(min(y for _, y in neither))
    R["hn_neither_yes_max"] = B.n(max(y for _, y in neither))
    # raw lists
    hn, stamps = set(), []
    for f in glob.glob(os.path.join(raw, "hn", "2*.json")):
        d = json.load(open(f))
        stamps.append(d["fetched_at"][:10])
        hn |= {s["objectID"] for s in d["stories"] if s.get("points", 0) >= 150}
    R["hn_listed"] = B.n(len(hn))
    ax = {}
    for f in glob.glob(os.path.join(raw, "arxiv-hc", "2*.json")):
        d = json.load(open(f))
        stamps.append(d["fetched_at"][:10])
        for p in d["papers"]:
            ax[p["id"]] = p["primary"]
    # the first and last fetch day: the stamps above, the venue lists, and the day in each podcast feed's file name
    for f in glob.glob(os.path.join(raw, "venues", "*.json")):
        d = json.load(open(f))
        if isinstance(d, dict) and d.get("fetched_at"):
            stamps.append(d["fetched_at"][:10])
    for f in glob.glob(os.path.join(raw, "spoken", "*", "*.fetched-*")):
        stamps += re.findall(r"\.fetched-(\d{4}-\d{2}-\d{2})\.", os.path.basename(f))
    R["fetch_first"], R["fetch_last"] = B.day_name(min(stamps)), B.day_name(max(stamps))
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
    fg = json.load(open(os.path.join(ROOT, "method", "data", "figures.json")))
    case_id = fg["stranded"]["id"]   # the example the figures were drawn for; a data refresh can take it away
    if case_id not in mv:
        raise SystemExit(f"the stranded example {case_id} is no longer among the moves in stranded.json: "
                         "pick another one in scripts/launch/method_figures.py (CASE) and rerun it")
    case = mv[case_id]
    R["case_from"] = A["regions"][case["from"]["region"]]["name"]
    R["case_to"] = A["regions"][case["to"]["region"]]["name"]
    R["case_far"] = f"{case['far']:.2f}"
    R["st_far_max"] = f"{max(m['far'] for m in sj['moves']):.2f}"
    for name, tot in zip(A["streams"], A["meta"]["stream_n"]):
        R[f"sm_{name}_total"] = B.n(tot)
    if fg["space"] != A["meta"]["space"] or fg["atlas_works"] != N - len(twin):
        fail("method/data/figures.json was computed on another map: rerun scripts/launch/method_figures.py")
    ex = json.load(open(os.path.join(ROOT, "method", "facts.json")))["facts"].get("ex_code")
    R["ex_works"] = B.n(next(c["works"] for c in A["clusters"] if c["code"] == ex))
    # the first screen (Echoes): the rule's constants from the picks build's own source, the pairs from the picks file
    mjs = open(os.path.join(ROOT, "scripts", "launch", "build_picks.mjs")).read()
    body = re.search(r"export const FRESH = \{(.*?)\}", mjs).group(1)
    C = {k: float(v) for k, v in re.findall(r"(\w+): ([\d.]+)", body)}
    for key, const in (("echo_recent", "RECENT"), ("echo_gap", "GAP"), ("echo_keep", "N_PAIRS"), ("echo_show", "SHOW")):
        R[key] = B.n(C[const])
    R["echo_pair_cos"], R["echo_title_cos"] = f"{C['PAIR_COS']:g}", f"{C['TITLE_COS']:g}"
    R["echo_hit"], R["echo_then_hit"] = B.pc(C["HIT"]), B.pc(C["THEN_HIT"])
    R["echo_title_model"] = re.search(r"TITLE_SPACE: 'emb-(.+?)-short\.npy'", body).group(1)
    months = A["meta"]["months"]
    R["echo_from"], R["echo_to"] = B.month_name(months[-int(C["RECENT"])]), B.month_name(months[-1])
    fresh = json.load(open(os.path.join(ROOT, "atlas-v4", "picks.v1.json")))["fresh"]
    pairs, show = fresh["pairs"], int(C["SHOW"])
    R["echo_pairs"] = B.n(len(pairs))
    lead = [p["now"]["side"] for p in pairs[:show]]   # the group of the recent work a pair starts from
    R["echo_first_builders"] = B.n(sum(1 for x in lead if x != "research"))
    R["echo_first_research"] = B.n(sum(1 for x in lead if x == "research"))
    R["echo_ex_gap"] = B.n(month_no(pairs[0]["now"]["month"]) - month_no(pairs[0]["then"]["month"]))
    R["echo_ex_cos"], R["echo_ex_tcos"] = f"{pairs[0]['cos']:.2f}", f"{pairs[0]['tcos']:.2f}"
    R["echo_candidates"], R["echo_start"] = B.n(fresh["candidates"]), B.month_name(fresh["start"])
    order = re.search(r"FRESH\.ORDER = `(.*?)`;", mjs)
    if order and "ORDER" in fresh["rule"]:
        R["echo_order"] = order.group(1).replace("${FRESH.SHOW}", str(show))
    elif order:
        notes.append("build_picks.mjs states the order of the pairs (FRESH.ORDER) and picks.v1.json does not carry it yet: "
                     "rebuild the picks, then this page")
    # what the page says of every pair must hold for every pair in the file
    if len(pairs) > C["N_PAIRS"] or fresh["candidates"] < len(pairs):
        fail(f"the picks file holds {len(pairs)} pairs of {fresh['candidates']} candidates; the rule keeps {C['N_PAIRS']:g}")
    if not any(x != "research" for x in lead):
        fail(f"none of the first {show} pairs starts from a work by AI builders; the page says at least one does")
    seen = [p[w]["id"] for p in pairs for w in ("now", "then")]
    if len(seen) != len(set(seen)):
        fail("a work is in two pairs; the page says one pair only")
    recent = {B.month_name(m)[:3] + " " + m[:4] for m in months[-int(C["RECENT"]):]}
    for p in pairs:
        gap_m = month_no(p["now"]["month"]) - month_no(p["then"]["month"])
        if p["cos"] < C["PAIR_COS"] or p["tcos"] < C["TITLE_COS"] or gap_m < C["GAP"] or gap_m != p["gap"] \
                or p["now"]["month"] not in recent or p["now"]["side"] == p["then"]["side"]:
            fail(f"the pair starting from {p['now']['id']} breaks the rule the page states")
    # the first screen: the rising places again from the atlas, by the rule chapter 08 states, by other code than
    # build_picks.mjs (which runs the page's model): the windows, the sources (the Filters list's rows: a data dish, split
    # by source name where the dish holds sources of several names and is not named after one), the floors, the rise
    # source by source, one place per region, the calendar example and the release-news count
    PJ = json.load(open(os.path.join(ROOT, "atlas-v4", "picks.v1.json")))
    RS = PJ["rising"]
    C = RS["rule"]
    few = A["meta"]["few"]
    R["start_few"] = B.n(few)
    for k in ("N", "RECENT", "BEFORE", "MIN_NOW", "MIN_BEFORE"):
        R["rise_" + {"N": "n", "RECENT": "recent", "BEFORE": "before", "MIN_NOW": "min_now", "MIN_BEFORE": "min_before"}[k]] = B.n(C[k])
    if C["MIN_WORKS"] != few:
        fail(f"the rising floor is {C['MIN_WORKS']} works, the page's few is {few}")
    months = A["meta"]["months"]
    NM = len(months)
    R0, E0 = NM - C["RECENT"], NM - C["RECENT"] - C["BEFORE"]
    R["rise_from"], R["rise_to"], R["rise_before_from"], R["rise_before_to"] = (B.month_name(months[m]) for m in (R0, NM - 1, E0, R0 - 1))
    mp = list(it["mo"])
    for t, v in A["twins"]:
        mp[v] = min(mp[v], mp[t])
    gbit = {g["key"]: b for b, g in enumerate(A["groups"])}
    glabel = {g["key"]: g.get("label", g["key"]) for g in A["groups"]}
    src_name = lambda x: re.sub(r"\s+(19|20)\d\d$", "", re.sub(r"\s+online$", "", str(x), flags=re.I)).strip()
    dish_of = {}
    for i in range(N):
        s_ = it["s"][i]
        if s_ in dish_of:
            continue
        dish_of[s_] = next((d for d in A["dishes"] if it["m"][i] & (1 << gbit[d])), None)
    split = {}
    for d in A["dishes"]:
        names = sorted({src_name(A["sources"][s_]) for s_, dd in dish_of.items() if dd == d})
        words = set(w for w in re.split(r"[^a-z0-9&]+", glabel.get(d, d).lower()) if w)
        named = any(re.sub(r"^(the|a|an)\s+", "", nm.lower()).split()[0] in words for nm in names if nm)
        split[d] = len(names) > 1 and not named
    unit = lambda i: (dish_of[it["s"][i]], src_name(A["sources"][it["s"][i]]) if split[dish_of[it["s"][i]]] else "")
    works = [i for i in range(N) if i not in twin]
    n_now, n_was = collections.Counter(), collections.Counter()
    c_now, c_was = collections.Counter(), collections.Counter()
    for i in works:
        u, c, m = unit(i), it["c"][i], mp[i]
        if R0 <= m < NM:
            n_now[u] += 1; c_now[(c, u)] += 1
        elif E0 <= m < R0:
            n_was[u] += 1; c_was[(c, u)] += 1
    counted = {u for u in n_now if n_was[u] > 0}
    R["rise_sources"], R["rise_sources_all"] = B.n(len(counted)), B.n(len(set(n_now) | set(n_was)))
    now_n = sum(n_now[u] for u in counted)
    R["rise_works"] = B.n(now_n)
    # per month, for the rule on each month and the month line: works per source and per place and source
    m_src, m_pl = collections.Counter(), collections.Counter()
    for i in works:
        if E0 <= mp[i] < NM:
            m_src[(unit(i), mp[i])] += 1; m_pl[(it["c"][i], unit(i), mp[i])] += 1
    pl_src = collections.defaultdict(set)
    for (c, u, m) in m_pl:
        pl_src[c].add(u)
    def span(c, a, b):   # the place's works in months a..b and the works the shares before give it, sources with works before
        got = want = 0.0
        for u in pl_src[c]:
            if n_was[u] <= 0:
                continue
            for m in range(a, b + 1):
                got += m_pl[(c, u, m)]; want += m_src[(u, m)] * c_was[(c, u)] / n_was[u]
        return got, want
    rows = []
    for cl in A["clusters"]:
        c = cl["id"]
        now = sum(x for (cc, u), x in c_now.items() if cc == c and u in counted)
        was = sum(x for (cc, u), x in c_was.items() if cc == c and u in counted)
        exp = sum(n_now[u] * x / n_was[u] for (cc, u), x in c_was.items() if cc == c and u in counted)
        naive = (sum(x for (cc, u), x in c_now.items() if cc == c) / sum(n_now.values())) / max(1e-12, sum(x for (cc, u), x in c_was.items() if cc == c) / sum(n_was.values()))
        if cl["works"] >= few and not re.match(r"Mixed\b", cl["name"], re.I) and now >= C["MIN_NOW"] and was >= C["MIN_BEFORE"] and exp > 0:
            held = sum(1 for m in range(R0, NM) if (lambda g: g[0] > g[1])(span(c, m, m)))
            rows.append({"c": c, "name": cl["name"], "region": cl["region"], "now": now, "share": now / now_n, "before": exp / now_n, "rise": now / exp, "naive": naive, "held": held})
    rows.sort(key=lambda r: (-r["rise"], -r["now"], f"c:{r['c']}"))
    R["rise_eligible"] = B.n(len(rows))
    R["rise_held"] = B.n(sum(1 for r in rows if r["held"] == C["RECENT"]))
    R["rise_line_from"] = B.month_name(months[E0 + C["RECENT"] - 1])
    chosen, regions, passed, unheld = [], set(), [], []
    for r in rows:
        if len(chosen) >= C["N"]:
            break
        if r["held"] < C["RECENT"]:
            unheld.append((r["name"], r["held"])); continue
        if r["region"] in regions:
            passed.append(r["name"]); continue
        regions.add(r["region"]); chosen.append(r)
    if unheld != [(p["name"], p["held"]) for p in RS["passed"] if p["why"] == "hold"]:
        fail(f"the places that did not rise in each month: {unheld}, the picks file says {[(p['name'], p.get('held')) for p in RS['passed'] if p['why'] == 'hold']}")
    # the month line each place draws: its rise over RECENT months at a time, against the same months before
    for r, p in zip(chosen, RS["places"]):
        line = [(lambda g: g[0] / g[1] if g[1] > 0 else 1)(span(r["c"], m - C["RECENT"] + 1, m)) for m in range(E0 + C["RECENT"] - 1, NM)]
        if len(line) != len(p["months"]["rise"]) or any(abs(a - b) > 1e-4 for a, b in zip(line, p["months"]["rise"])) or abs(line[-1] - r["rise"]) > 1e-9:
            fail(f"the month line of {r['name']} is not its rise {C['RECENT']} months at a time")
        if (p["months"]["from"], p["months"]["to"]) != (months[E0 + C["RECENT"] - 1], months[NM - 1]):
            fail(f"the month line of {r['name']} spans {p['months']['from']} to {p['months']['to']}")
    if [f"c:{r['c']}" for r in chosen] != [p["place"] for p in RS["places"]]:
        fail(f"the rising places are {[p['place'] for p in RS['places']]}; by the rule chapter 08 states they are {['c:%d' % r['c'] for r in chosen]}")
    if passed != [p["name"] for p in RS["passed"] if p["why"] == "region"]:
        fail(f"the places that gave their turn: {passed}, the picks file says {[p['name'] for p in RS['passed']]}")
    cal = max(rows, key=lambda r: (r["naive"], -r["c"]))
    R["rise_cal_name"], R["rise_cal_naive"], R["rise_cal_rise"] = cal["name"], f"{cal['naive']:.1f}", f"{cal['rise']:.1f}"
    def one_in(a, b):
        x, y = int(1 / a + 0.5), int(1 / b + 0.5)   # positive: Math.round
        if x != y:
            return f"1 in {x} new works, up from 1 in {y}"
        d = 1
        while d < 6 and f"{100 * a:.{d}f}" == f"{100 * b:.{d}f}":
            d += 1
        return f"{100 * a:.{d}f}% of new works, up from {100 * b:.{d}f}%"
    # release news, by the words chapter 08 states (build_picks.mjs's releaseRule, written again here)
    pre = re.compile(r"^(show|ask|launch|tell) hn:\s*", re.I)
    words_re = [re.compile(r"^(introducing|announcing)\b", re.I), re.compile(r"\b(is|are) (now )?(out|available)\b", re.I), re.compile(r"\bnow (generally )?available\b", re.I),
                re.compile(r"\bwe(?:'|’)re releasing\b", re.I), re.compile(r"\breleasing the weights\b", re.I), re.compile(r"^\S+ (released|releases|launches|unveils) [A-Z0-9]")]
    def name_version(t):
        h = re.split(r":\s", t)[0]
        ws = h.split()
        if not ws or re.fullmatch(r"(the|a|an)", ws[0], re.I) or re.search(r"ing$", ws[0], re.I):
            return False
        if not any(re.search(r"\d", w) and not re.fullmatch(r"(19|20)\d\d\W*", w) for w in ws):
            return False
        return all(len(part.split()) <= 4 and all((re.match(r"[A-Z0-9]", w) or re.match(r"v\d", w)) and not re.search(r"['’]s$", w) for w in part.split())
                   for part in re.split(r"\s+(?:and|&)\s+", h))
    stem = lambda t: (re.match(r"[A-Za-z]*", t).group(0)).lower()
    model_line = re.compile(r"^[A-Z][\w.-]*: (?:(?:an?|our)\b[^.?!]*\bmodels?\b|[^.?!]*\bopen[- ]weights?\b[^.?!]*\bmodels?\b)", re.I | re.A)
    news = [i for i in works if A["series"][it["se"][i]]["stream"] == 3]
    series = collections.Counter(stem(pre.sub("", it["t"][i]).strip()) for i in news if name_version(pre.sub("", it["t"][i]).strip()))
    def release(t, why=False):
        t = pre.sub("", t).strip()
        w = "words" if any(r.search(t) for r in words_re) else "series" if name_version(t) and len(stem(t)) >= 3 and series[stem(t)] >= 2 \
            else "model line" if model_line.search(t) else ""
        return w if why else bool(w)
    recent_news = [i for i in news if mp[i] >= R0]
    R["rise_hn"], R["rise_release"] = B.n(len(recent_news)), B.n(sum(1 for i in recent_news if release(it["t"][i])))
    top3 = [i for i in sorted((i for i in recent_news if release(it["t"][i])), key=lambda i: (-it["sg"][i], i))[:6] if release(it["t"][i], True) == "series"][:3]
    R["rise_release_eg"] = ", ".join(f"“{it['t'][i]}”" for i in top3)
    idx = {x: i for i, x in enumerate(it["id"])}
    url = lambda i: A["url_prefixes"][it["p"][i]] + it["u"][i]
    for k, (r, p) in enumerate(zip(chosen, RS["places"])):
        R[f"rise{k}_name"], R[f"rise{k}_line"], R[f"rise{k}_rise"] = r["name"], one_in(r["share"], r["before"]), f"{r['rise']:.1f}"
        i = idx.get(p["top"]["id"]) if p["top"] else None
        if i is None or i in twin or it["c"][i] != r["c"] or mp[i] < R0:
            fail(f"the work shown for {r['name']} is not one of its works from the last {C['RECENT']} months")
            continue
        if A["series"][it["se"][i]]["stream"] == 3 and release(it["t"][i]):
            fail(f"the work shown for {r['name']} is release news: {it['t'][i]}")
        R[f"rise{k}_title"], R[f"rise{k}_url"] = it["t"][i], url(i)
        R[f"rise{k}_source"] = ["talk", "venue paper", "arXiv preprint", "Hacker News story", "YC company", "podcast episode"][A["series"][it["se"][i]]["stream"]]
    # the cap check: the figure again, and only from a file that compares this map's works. The build stops on a
    # stale file; without this a page built earlier would still pass here after the map changed.
    cc = json.load(open(os.path.join(work, "map_cap_check.json")))
    if cc["items_compared"] != N - len(twin) or cc["space"] != A["meta"]["space"]:
        fail(f"map_cap_check.json compares {cc['items_compared']} works and the map holds {N - len(twin)}: "
             "rerun scripts/corpus/map_cap_check.py, then build_method.py")
    else:
        R["cap_ari"] = f"{cc['region_ari']:.2f}"
    # seed stability: the means again from the pairs
    sp = os.path.join(ROOT, "method", "data", "seed-stability.json")
    if os.path.exists(sp):
        ss = json.load(open(sp))
        if ss["works"] != N - len(twin):
            fail(f"seed-stability.json was measured on {ss['works']} works and the map holds {N - len(twin)}")
        said = "That is lower than between any two seeds" in open(os.path.join(ROOT, "method", "index.html")).read()
        if said != (cc["region_ari"] < min(p["ari"] for p in ss["pairs"]["region"])):
            fail("the page's sentence on the cap check against the seeds does not match the two files")
        for lv, a, s in (("region", "reg_ari", "reg_same"), ("cluster", "cl_ari", "cl_same")):
            P = ss["pairs"][lv]
            R[a] = f"{sum(p['ari'] for p in P) / len(P):.2f}"
            R[s] = B.pc(sum(p["same_share"] for p in P) / len(P))
        R["seeds_n"] = B.n(len({s for p in ss["pairs"]["region"] for s in p["seeds"]}))
    return R, A


# ---------- the block "Another method.": a separate study of written regions ----------

STUDY = os.path.join("method", "data", "codebook-study.json")
STUDY_SRC = os.path.join("research", "map-stability", "codebook")   # the study's own data, not in every checkout
STUDY_KEYS = {"what", "made_by", "source", "source_sha256", "dated", "works", "model", "cost_usd", "written_regions",
              "written", "written_by", "first_draft_from", "map_regions", "cross", "cross_first_draft", "columns_kept", "derived"}
# words the block must not use: they would claim a check by people, or name the study's inner versions
STUDY_BANNED = ("cluster", "codebook map", "edition", "band", "v1", "v2", "kappa", "calibrat", "validated", "confirmed",
                "verified", "by hand", "accuracy", "ground truth", "human", "side study", "industry")


def table_ari(table):
    """adjusted Rand index of a table of counts, by giving every work its two labels again and asking scikit-learn"""
    import numpy as np
    from sklearn.metrics import adjusted_rand_score
    t = np.array(table)
    i, j = np.indices(t.shape)
    return float(adjusted_rand_score(np.repeat(i.ravel(), t.ravel()), np.repeat(j.ravel(), t.ravel())))


def table_matched(table):
    """the most works in a matching group when rows and columns pair one to one: every way of pairing, column by
    column, keeping for each set of rows already paired the best count so far"""
    best = {0: 0}
    rows = range(len(table))
    for c in range(len(table[0])):
        nxt = dict(best)
        for used, got in best.items():
            for r in rows:
                if not used >> r & 1:
                    k = used | 1 << r
                    if nxt.get(k, -1) < got + table[r][c]:
                        nxt[k] = got + table[r][c]
        best = nxt
    return best[(1 << len(table)) - 1]


def study_checks(page, tpl, F, A, R):
    """Recount the study's numbers into R and read the block against them. Fails through fail()."""
    path = os.path.join(ROOT, STUDY)
    if not os.path.exists(path):
        return fail(f"{STUDY} is missing: the block \"Another method.\" has no data")
    raw = open(path, "rb").read()
    S = json.loads(raw)
    cross, first, works = S["cross"], S["cross_first_draft"], S["works"]
    written, regs = S["written"], S["map_regions"]

    # the summary: counts and names only, and a table that counts every work once
    if set(S) != STUDY_KEYS:
        fail(f"{STUDY} has other keys than the counts and names it may carry: {sorted(set(S) ^ STUDY_KEYS)}")
    if len(raw) >= 20000:
        fail(f"{STUDY} is {len(raw)} bytes: more than a table of counts")

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                yield from walk(v)
        elif isinstance(x, list):
            yield x
            for v in x:
                yield from walk(v)
        elif isinstance(x, str):
            yield x
    for x in walk(S):
        if isinstance(x, list) and len(x) > max(len(written), len(regs)):
            fail(f"{STUDY} holds a list of {len(x)}: longer than the table's sides, so not a count per region")
        if isinstance(x, str) and (len(x) > 300 or re.search(r"https?://|www\.", x)):
            fail(f"{STUDY} holds a link or a long text")
    if sum(map(sum, cross)) != works or sum(map(sum, first)) != works:
        fail(f"{STUDY}: a table does not count each of the {works} works once")
    if [sum(r) for r in cross] != [g["works_then"] for g in regs]:
        fail(f"{STUDY}: the rows of the table are not the regions' works")
    if written[-1] != "None of these" or len(written) != S["written_regions"] + 1 or any(len(r) != len(written) for r in cross):
        fail(f"{STUDY}: the columns are not the written regions and 'None of these'")
    if len(first) != len(regs) or len(first[0]) != len(regs) + 1:
        fail(f"{STUDY}: the first draft does not have as many written regions as the map has regions, as the caveat says")

    # the study's own data, where it is at hand: the summary must be that data, and the table the per-work answers
    src = next((d for d in dict.fromkeys(os.path.join(b, STUDY_SRC) for b in (ROOT, B.main_checkout()))
                if os.path.isfile(os.path.join(d, "data.json"))), None)
    if src is None:
        notes.append(f"the study's data ({STUDY_SRC}/data.json) is not here: {STUDY} was recounted from its own table only")
    else:
        blob = open(os.path.join(src, "data.json"), "rb").read()
        if hashlib.sha256(blob).hexdigest() != S["source_sha256"]:
            fail(f"{STUDY} was written from another version of the study's data: rerun scripts/launch/codebook_study.py")
        D = json.loads(blob)
        v2 = D["ed"]["v2"]
        import numpy as np
        prob = np.frombuffer(base64.b64decode(v2["dots"]["p"]), dtype=np.uint8).reshape(len(D["dots"]["or"]), len(v2["options"]))
        got = prob.argmax(axis=1)   # the option with the most weight; the first of equals
        rebuilt = np.zeros((len(D["old"]), len(v2["options"])), dtype=int)
        np.add.at(rebuilt, (np.array(D["dots"]["or"]), got), 1)
        if rebuilt.tolist() != cross or v2["cross"] != cross or D["ed"]["v1"]["cross"] != first:
            fail(f"{STUDY}: the table is not the study's per-work answers counted again")
        if v2["options"] != written or [(o["code"], o["name"], o["n"]) for o in D["old"]] != [(g["code"], g["name_then"], g["works_then"]) for g in regs]:
            fail(f"{STUDY}: the names are not the study's")
        if D["meta"]["dots"] != works or list(v2["meta"]["model"]) != [S["model"]] or D["meta"]["cost_total"] != S["cost_usd"]:
            fail(f"{STUDY}: works, model or cost are not the study's")
        notes_md = os.path.join(src, "v2", "notes.md")
        m1 = re.search(r"^Built on the night of (\d+ \w{3} \d{4})", open(notes_md).read(), re.M) if os.path.exists(notes_md) else None
        m2 = re.search(r", (\d+ \w{3} \d{4}),", D["meta"]["names_by"])
        days = [datetime.strptime(m.group(1), "%d %b %Y").date().isoformat() if m else None for m in (m1, m2)]
        if days != [S["dated"]["asked"], S["dated"]["map_named"]]:
            fail(f"{STUDY}: the dates {S['dated']['asked']} and {S['dated']['map_named']} are not the study's ({days})")
        notes.append(f"{STUDY} is the study's data: same file hash, and the table rebuilt from {len(got):,} per-work answers")

    # the study's regions must still be the map's, by code; a few may have been renamed
    today = {r["code"]: r["name"] for r in A["regions"]}
    renamed = [g["code"] for g in regs if g["code"] in today and today[g["code"]] != g["name_then"]]
    if any(g["code"] not in today for g in regs) or len(regs) != len(today) or len(renamed) > 2:
        return fail(f"{STUDY}: its {len(regs)} regions are no longer the map's {len(today)} ({len(renamed)} renamed): the block is about another map")

    # 8a. the facts again, from the table, by other code than codebook_study.py and build_method.py
    ari, ari_first, matched = table_ari(cross), table_ari(first), table_matched(cross)
    d = S["derived"]
    if abs(d["ari"] - ari) > 2e-6 or abs(d["ari_first_draft"] - ari_first) > 2e-6 or d["matched"] != matched:
        fail(f"{STUDY} derived: {d['ari']}, {d['ari_first_draft']}, {d['matched']}; recounted {ari:.6f}, {ari_first:.6f}, {matched}")
    a, b = (date.fromisoformat(S["dated"][k]) for k in ("asked", "map_named"))
    R["cb_dates"] = (f"{a.day} to {b.day} {b:%B %Y}" if (a.year, a.month) == (b.year, b.month) and a != b else
                     " to ".join(dict.fromkeys(f"{x.day} {x:%B %Y}" for x in (a, b))))
    R["cb_k"] = B.n(sum(1 for w in written if w != "None of these"))
    R["cb_model"] = S["model"]
    R["cb_works"] = B.n(sum(map(sum, cross)))
    R["cb_ari"], R["cb_ari_first"] = f"{ari:.2f}", f"{ari_first:.2f}"
    R["cb_match"] = B.pc(matched / sum(map(sum, cross)))
    R["cb_cost"] = f"{S['cost_usd']:.2f}"
    R["cb_renamed"] = B.n(len(renamed))
    col = [sum(c) for c in zip(*cross)]
    rows = []
    for g, row in zip(regs, cross):
        j = row.index(max(row))
        rows.append((g["code"], today[g["code"]], written[j], row[j] / sum(row), row[j] / col[j]))
        R[f"cb_row_{g['code']}_a"], R[f"cb_row_{g['code']}_b"] = B.pc(rows[-1][3]), B.pc(rows[-1][4])
        if written[j] == "None of these":
            fail(f"{STUDY}: most works of region {g['code']} got 'None of these', which the figure cannot show as a written region")
        if [x for x in d["rows"] if x["code"] == g["code"]] != [{"code": g["code"], "written": written[j], "cell": row[j], "of_region": sum(row), "of_written": col[j]}]:
            fail(f"{STUDY} derived.rows: region {g['code']} is not the table's row")
    rows.sort(key=lambda r: (-r[3], int(r[0])))
    R["cb_best_pct"], R["cb_best_name"] = B.pc(rows[0][3]), rows[0][1]
    R["cb_worst_pct"], R["cb_worst_name"] = B.pc(rows[-1][3]), rows[-1][1]
    if len({r[2] for r in rows}) != len(rows):
        notes.append("two regions of the map share a written region in the figure of the two cuts")

    # 8b. the page against the recount, not against the facts file: every sentence of the template that names a
    # cb_ fact, filled with the recounted values, must stand on the page as written
    text = visible(page)
    val = lambda k: html.escape(str(R[k] if k in R else F.get(k, "{{%s}}" % k)))
    for tag, body in re.findall(r"<(p|aside|figcaption|li)\b[^>]*>(.*?)</\1>", tpl, re.S):
        if "{{cb_" not in body:
            continue
        for part in re.split(r"\{\{[A-Z_]+\}\}", body):
            want = visible(re.sub(r"\{\{([a-z0-9_]+)\}\}", lambda m: val(m.group(1)), part)).strip()
            if want and want not in text:
                fail(f"the page does not say, with the recounted numbers: {want[:110]}")
    seed = F.get("reg_ari") and f"Another seed, on today's map, gives {R.get('reg_ari', F.get('reg_ari'))} and {R.get('reg_same', F.get('reg_same'))}%."
    block = page[page.find("<p><b>Another method.</b>"):page.find("<p><b>Dots outside their outline.</b>")]
    if not block:
        return fail('the page has no block "Another method." before "Dots outside their outline."')
    if ("Another seed" in visible(block)) != bool(seed) or (seed and seed not in visible(block)):
        fail("the sentence on another seed in the block \"Another method.\" does not match the seed run")
    names_note = f"The names are today's; {R['cb_renamed']} of the {B.n(len(today))} had another name then."
    if ("The names are today's" in visible(block)) != bool(renamed) or (renamed and names_note not in visible(block)):
        fail("the figure's sentence on renamed regions does not match the names")

    # the figure: its rows, in order, say and draw the recounted shares
    fig = re.search(r'<svg[^>]*aria-labelledby="t-twocuts d-twocuts">.*?</svg>', page, re.S)
    sch = re.search(r'<svg[^>]*aria-labelledby="t-twoways d-twoways">.*?</svg>', page, re.S)
    if not fig or not sch:
        return fail("the block \"Another method.\" lacks its schematic or its figure")
    fig, sch = fig.group(0), sch.group(0)
    if re.search(r"\d", visible(sch)):
        fail("the schematic of the two ways holds a digit: a schematic carries no number")
    grid = sorted(float(x) for x in re.findall(r'<line x1="([\d.]+)"[^>]*class="grid"', fig))
    at = lambda share: f"{grid[0] + share * (grid[-1] - grid[0]):.1f}"   # where a share sits between the first and the last grid line
    groups = re.findall(r"<g><title>(.*?)</title>(.*?)</g>", fig, re.S)
    if len(groups) != len(rows):
        fail(f"the figure of the two cuts has {len(groups)} rows for {len(rows)} regions")
    for (code, name, wname, sa, sb), (title, body) in zip(rows, groups):
        pa, pb = B.pc(sa), B.pc(sb)
        marks = re.findall(r'<circle cx="([\d.]+)"[^>]*class="([\w-]+)"', body)
        said = [html.unescape(x) for x in re.findall(r"<text[^>]*>(.*?)</text>", body)]
        if html.unescape(title) != f"{name}: {pa}% of its works got the written region {wname}. {pb}% of that written region's works sit in it." \
                or said != [name, "written: " + wname, f"{pa} / {pb}"] or marks != [(at(sa), "d-b"), (at(sb), "ring")]:
            fail(f"the figure of the two cuts: the row of region {code} does not show {name}, {wname}, {pa} / {pb}")
    if f">all works {R['cb_match']}%<" not in fig or f'<line x1="{at(matched / works)}"' not in fig:
        fail(f"the figure of the two cuts does not mark all works at {R['cb_match']}%")

    # 8c. what the block may say
    outside = page.replace(fig, " ")
    for nm in sorted(today.values()) + [c["name"] for c in A["clusters"]]:   # names of the map are not written regions
        outside = outside.replace(html.escape(nm), " ").replace(nm, " ")
    outside = visible(outside)
    for w in written:
        if re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", outside):
            fail(f"a written region's name stands outside the figure: {w}")
    whole = lambda x: len(re.findall(r"(?<![\d.,])" + re.escape(x) + r"(?![\d,]|\.\d)", text))   # times a number stands on the page
    para = re.search(r"<p><b>Another method\.</b>.*?</p>", page, re.S)
    capt = re.search(r"</svg><figcaption>(Which regions both methods find\..*?)</figcaption>", page, re.S)
    if not para or not capt or whole(R["cb_works"]) != 2 or any(R["cb_works"] not in visible(x.group(0)) or R["cb_dates"] not in visible(x.group(0)) for x in (para, capt) if x):
        fail(f"the study's count of works ({R['cb_works']}) must stand twice on the page, each time next to the study's dates")
    spoken = block + "".join(re.findall(r"<li><b>That these are the right regions\.</b>.*?</li>|<li>Models: .*?</li>|The separate study of written regions.*?</p>", page, re.S))
    spoken = re.sub(r"<code>.*?</code>", " ", spoken)
    for nm in sorted(set(today.values()) | set(written), key=len, reverse=True):
        spoken = spoken.replace(html.escape(nm), " ").replace(nm, " ")
    spoken = visible(spoken).lower().replace("sort interviews by hand", " ")
    for bad in STUDY_BANNED:
        if bad in spoken:
            fail(f'the block "Another method." or one of its bullets says "{bad}"')
    plain = visible(re.sub(r"<code>.*?</code>", " ", page))
    definition = re.search(r'<aside class="mn"><span class="k">Definition</span><b>Written regions</b>.*?</aside>', page, re.S)
    if plain.lower().count("codebook") != 1 or not definition or "codebook" not in definition.group(0):
        fail('"codebook" must stand once on the page, in the definition of written regions')
    for must in ("No person has hand-checked a sample of placements.", "No person checked either cut.", "So a region's edge is not a finding.",
                 "These written regions are not on the map and never were.", "the map's regions as they stood then",
                 "The study has not been run on today's map"):
        if must not in text:
            fail(f"the page no longer says: {must}")
    # no sentence may let a person have checked, read or sorted the works: no one did
    for sid in ("stable", "limits"):
        sec = re.search(r'<section id="%s">.*?</section>' % sid, page, re.S)
        for sent in re.split(r"(?<=[.?!])\s+", visible(re.sub(r"<svg.*?</svg>", " ", sec.group(0), flags=re.S)) if sec else ""):
            if re.search(r"\b(?:persons?|people|readers?)\b(?:\s+\w+){0,3}?\s+(?:hand-)?(?:checked|read|sorted|agreed)\b", sent, re.I) and not sent.startswith("No person"):
                fail(f"section {sid} lets a person check or read the works: {sent[:90]}")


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
    study_checks(page, tpl, F, A, R)   # 8. the block "Another method."
    for k, v in R.items():
        if k not in F:
            fail(f"recomputed {k} but the build gives no such fact")
        elif F[k] != v:
            fail(f"{k}: page {F[k]}, recomputed {v}")
    notes.append(f"{len(R)} of {len(F)} facts recomputed by separate code")
    # 4. banned strings
    low = page.lower()
    for bad in ("ts.net", "workers.dev", "dotclaude", ".config/jev", "localhost"):
        if bad in low:
            fail(f"the page holds {bad}")
    if re.search(r"\btail[0-9a-f]{6}\b", low):   # a tailnet's own name
        fail("the page holds a tailnet name")
    # organisations the maintainer keeps out: the patterns live in a local file, and a hit is never printed
    ex = exclude_list()
    if ex is None:
        msg = "no areas/ai-discourse/exclude_orgs.local.txt here or in the main checkout: the page was not read against it"
        fail(msg) if "--public" in sys.argv else notes.append(msg)
    elif any(c.search(page) for c in ex):
        fail("the page matches the local exclude list (areas/ai-discourse/exclude_orgs.local.txt)")
    else:
        notes.append(f"the page matches none of the {len(ex)} patterns of the local exclude list")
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
    notes.append(f"{len(ob)} objections answered on the page" + (f", {len(opened)} of them open until Peter decides" if opened else ""))
    if opened and "--public" in sys.argv:
        fail(f"{len(opened)} objections are still open: answer them on the page before a public build")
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
