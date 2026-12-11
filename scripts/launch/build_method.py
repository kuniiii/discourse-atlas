"""The Method page of Discourse Atlas (5 Dec 2026).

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

The build stops when a measurement belongs to another map: method/data/seed-stability.json and
corpus/work/map_cap_check.json (scripts/corpus/map_cap_check.py) must have been measured on as many works as the map
holds today, else the page would print an agreement score for groups a visitor no longer sees.
method/data/stranded-spaces.json (scripts/launch/stranded_spaces.py, about a minute inside the memory cap) must have
been measured on the map before the stranded check that this map came from.

Some facts are read from the code and the notes, not from the data, so the page's words stay tied to them: how much
text the about-AI model saw and what counts as a yes (scripts/corpus/jev.py, build_corpus.py), the audits' own bar
(scripts/corpus/ai_flag_audit_history.py), the shortest talk kept (scripts/corpus/build_spoken.py), and the test
scores behind the choice of text model and CORAL (research/rich-space/table.md and notes.md; the test scripts sit beside
them but need fetched text the repository leaves out, so these are read, not recomputed).

The page is a short illustrated chapter (method-textbook, 5 Dec 2026). Its pictures are drawn here as inline SVG by
scripts/launch/method_svg.py: schematics carry no number; figures draw from the facts and from method/data/figures.json,
which scripts/launch/method_figures.py computes (heavy, about two minutes; run it inside the memory cap after the map
changes, and the build stops when figures.json belongs to another map).

The block "Another method." reports a separate study that cut the works into regions a second way. Its numbers come
from method/data/codebook-study.json alone, a small file of counts that is committed with the page, so a fresh clone
builds the page without the study's own data (scripts/launch/codebook_study.py writes the file where that data is).
The study is dated on purpose: it has the map's regions and the count of works of its own day, and the page says so.
So it is not held to today's count of works like the measurements above. It is held to today's regions: the build
stops when a region of the study is gone from the map, when the map has another number of regions, or when more than
two regions have been renamed since. Then the comparison is with a map a visitor no longer sees.

--map-base URL   where the map is, seen from this page (default ../, as the public build serves it)
--out DIR        write only DIR/index.html (a preview, for instance the shelf copy with --map-base map/)
--public leaves the build failing while a {{todo:...}} (a choice only Peter makes) is left in the page.
"""
import base64, collections, glob, html, json, math, os, re, subprocess, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # method_svg.py (python -I leaves the script's folder out)
import release_fields as RF   # the maker's site, the live address and the code's address, kept in one place
OUT = os.path.join(ROOT, "method")
MAP_BASE = ["../"]   # the map's address from this page; --map-base changes it for a preview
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


def ordinal(k):
    return f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def month_name(ym):
    y, m = ym.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def day_name(iso):
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def day_range(a, b):
    """two dates as one span: 5 December 2026, 2 to 3 December 2026, 30 November 2026 to 3 December 2026"""
    return (day_name(a.isoformat()) if a == b else
            f"{a.day} to {day_name(b.isoformat())}" if (a.year, a.month) == (b.year, b.month) else
            f"{day_name(a.isoformat())} to {day_name(b.isoformat())}")


def load(path):
    with open(path) as f:
        return json.load(f)


def facts(work, raw):
    F, SRC = {}, {}
    WORK[0] = work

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
    group = collections.Counter("research" if r["lens"] == "research" else "builders" for r in work_rows)
    put("research_works", n(group["research"]), i_json + " (a preprint of a venue paper counted once)")
    put("builder_works", n(group["builders"]), i_json)
    put("month_first", month_name(meta["months"][0]), a_json + " meta.months")
    put("month_last", month_name(meta["months"][-1]), a_json + " meta.months")
    for key, value in (("repo", RF.REPO), ("repo_name", RF.REPO.split("//", 1)[1]), ("maker_url", RF.MAKER_URL), ("contact", RF.CONTACT)):
        put(key, value, "scripts/launch/release_fields.py")
    # not every work is about AI: some sources are taken whole, and the page says how many works that lets in
    not_ai = [r for r in work_rows if not r["ai"]]
    parts = {"uist": sum(1 for r in not_ai if "UIST" in r["source"]), "talks": sum(1 for r in not_ai if r["lens"] == "talks"),
             "pod": sum(1 for r in not_ai if r["lens"] == "podcasts")}
    assert sum(parts.values()) == len(not_ai), "a work not about AI comes from a source the page does not name as taken whole"
    put("not_ai", n(len(not_ai)), i_json + " (works with ai false)")
    put("about_ai", n(len(work_rows) - len(not_ai)), i_json + " (works with ai true)")
    put("not_ai_uist", n(parts["uist"]), i_json + " (UIST papers with ai false)")
    put("not_ai_talks", n(parts["talks"]), i_json + " (talks with ai false)")
    put("not_ai_pod", n(parts["pod"]), i_json + " (podcast episodes with ai false)")

    # 2. what is in, per source (listed = what the source's own list held, kept = on the map)
    by_src = collections.Counter(r["source"] for r in items)
    talks = [r for r in items if r["lens"] == "talks"]
    aie = [r for r in talks if r["source"].startswith("AI Engineer")]
    design = [r for r in talks if not r["source"].startswith("AI Engineer")]
    put("talks", n(len(talks)), i_json)
    put("aie", n(len(aie)), i_json)
    # an event and the recordings of its live stream ("... online") are one event
    names = {r["source"] for r in aie}
    base = lambda s: s[:-len(" online")] if s.endswith(" online") and s[:-len(" online")] in names else s
    put("aie_events", n(len({base(s) for s in names})), i_json + " (distinct AI Engineer events, a live stream counted with its event)")
    put("aie_streams", n(sum(1 for r in aie if base(r["source"]) != r["source"])), i_json + " (recordings of an event's live stream)")
    # the talk list was not fetched by this pipeline: it is the seed list, whose file name carries its day
    seed_file = "areas/ai-discourse/labels/seed-2026-11-30.jsonl"
    seed_aie = [r for r in (json.loads(l) for l in open(os.path.join(ROOT, seed_file)))
                if r["lens"] == "talks" and r["source"].startswith("AI Engineer")]
    assert sum(1 for r in seed_aie if (r.get("title") or "").strip()) == len(aie), \
        "the page says the AI Engineer talks on the map are the seed list's rows that have a title"
    assert load(os.path.join(raw, "spoken", "aie-talks", "list.json"))["source_url"].startswith("AI Engineer talks already in"), \
        "the page says the AI Engineer talk list was not fetched by this pipeline"
    put("aie_listed", n(len(seed_aie)), seed_file + " (AI Engineer rows)")
    put("aie_untitled", n(len(seed_aie) - len(aie)), seed_file + " (AI Engineer rows with no title)")
    put("seed_date", day_name(re.search(r"seed-(\d{4}-\d{2}-\d{2})", seed_file).group(1)), seed_file + " (the day in the file name)")
    put("design_talks", n(len(design)), i_json + " (Figma Config and Hatch)")
    put("design_talks_ai", n(sum(1 for r in design if r["ai"])), i_json)
    put("design_listed", n(sum(len(load(os.path.join(raw, "spoken", d, "list.json"))["entries"]) for d in ("config", "hatch"))),
        "corpus/raw/spoken/{config,hatch}/list.json entries")
    spoken_src = open(os.path.join(ROOT, "scripts", "corpus", "build_spoken.py")).read()
    (short,) = set(re.findall(r'\(v\.get\("duration"\) or 0\) < (\d+)', spoken_src))
    put("talk_min", n(int(short) / 60), "scripts/corpus/build_spoken.py (a talk shorter than this many minutes is left out)")
    # an AI Engineer event's month: the talk list's, unless the event's first video went up more than LATE_MONTHS months
    # later; then the month of its first video (build_spoken.py event_months). The page states the rule and each move.
    (late,) = set(re.findall(r"^LATE_MONTHS = (\d+)", spoken_src, re.M))
    late = int(late)
    put("late_gap", n(late), "scripts/corpus/build_spoken.py LATE_MONTHS")
    vid = lambda r: (re.search(r"(?:v=|youtu\.be/)([\w-]{11})", r.get("url") or "") or [None, ""])[1]
    listed = {}
    for r in seed_aie:
        listed.setdefault(r["source"], set()).add(r["month"])
    moved = []
    for s in sorted(names):
        rows = [r for r in aie if r["source"] == s]
        vs = [load(q) for q in (os.path.join(raw, "spoken", "aie-talks", "v", vid(r) + ".json") for r in rows) if os.path.exists(q)]
        ups = sorted(v["upload_date"][:4] + "-" + v["upload_date"][4:6] for v in vs)
        (month,) = {r["month"] for r in rows}
        (was,) = listed[s]
        gap = lambda a, b: (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])
        assert not ups or gap(month, ups[0]) <= late, f"{s}: its first video went up more than {late} months after the month its talks sit in"
        if month != was:
            assert ups and month == ups[0] and gap(was, ups[0]) > late, f"{s}: moved from the list's month by another rule than the page states"
            moved.append((s, rows, vs, was, month, sorted(set(ups))))
    put("late_moved", n(len(moved)), seed_file + " months against " + i_json + " months (AI Engineer events)")
    note = (f" An AI Engineer event's month comes from the talk list, unless the event's first video went up more than "
            f"{F['late_gap']} months later. Then the event sits in the month of its first video.")
    if len(moved) == 1:
        (s, rows, vs, was, month, up_months), = moved
        said = collections.Counter(m for v in vs for m in re.findall(
            r"((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}\D{1,3}\d{1,2}, \d{4})",
            v.get("description") or ""))
        assert len(up_months) == 2 and said, "the sentence about the moved event names two upload months and the dates in the descriptions"
        (when, k), = said.most_common(1)
        when = re.sub(r"(\d)\D{1,3}(\d)", r"\1 to \2", when, count=1)
        src = "corpus/raw/spoken/aie-talks/v/*.json upload_date and description; the month in " + seed_file + " and " + i_json
        put("late_event", s, src)
        put("late_n", n(len(rows)), src)
        put("late_month", month_name(was), src)
        put("late_to", month_name(month), src)
        put("late_up", f"{month_name(up_months[0]).split()[0]} and {month_name(up_months[1])}", src)
        put("late_said_n", n(k), src)
        put("late_said", when, src)
        note += (f" That moved one event. The list put the {F['late_n']} talks of {s} in {F['late_month']}. Their videos went up in "
                 f"{F['late_up']}, and {F['late_said_n']} of their descriptions give the event's dates as {when}. They sit in {F['late_to']}.")
    elif moved:
        note += f" That moved {F['late_moved']} events: " + ", ".join(f"{s} from {month_name(w)} to {month_name(m)}" for s, _, _, w, m, _ in moved) + "."
    F["_talk_month_note"] = note
    assert parts["talks"] == sum(1 for r in design if not r["ai"]), "a talk not about AI is outside Figma Config and Hatch"
    uist = [r for r in items if "UIST" in r["source"]]
    put("uist", n(len(uist)), i_json)
    put("uist_ai", n(sum(1 for r in uist if r["ai"])), i_json)
    av = load(os.path.join(ROOT, "areas", "ai-discourse", "labels", "ai-audit-venues.json"))
    put("venue_listed", n(av["overall"]["population"]), "areas/ai-discourse/labels/ai-audit-venues.json overall.population")
    venue_kept = sum(1 for r in items if r["lens"] == "research" and r.get("track") == "main" and "UIST" not in r["source"])
    put("venue_kept", n(venue_kept), i_json + " (main-track venue papers other than UIST)")
    # the HCI venues as one row: UIST's main track is taken whole, so what it listed is what is on the map
    hci_kept = sum(1 for r in items if r["lens"] == "research" and r.get("track") == "main")
    assert hci_kept == venue_kept + len(uist), "a UIST paper is outside the main track"
    put("hci_kept", n(hci_kept), i_json + " (main-track venue papers, UIST among them)")
    put("hci_listed", n(av["overall"]["population"] + len(uist)),
        "areas/ai-discourse/labels/ai-audit-venues.json overall.population + UIST papers in " + i_json)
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
    # which show is taken whole and what the others are capped at: the area file and the spoken build say, not this page
    import yaml
    area_yaml = "areas/ai-discourse/area.yaml"
    shows = yaml.safe_load(open(os.path.join(ROOT, area_yaml)))["spoken"]["podcasts"]
    by_show = collections.Counter(r["source"] for r in pods)
    whole = [v["label"] for v in shows.values() if v.get("taken_whole")]
    assert len(whole) == 1 and whole[0] in by_show, f"the page names one podcast taken whole; {area_yaml} gives {whole}"
    (cap_default,) = re.findall(r"^CAP_DEFAULT\s*=\s*(\d+)", open(os.path.join(ROOT, "scripts", "corpus", "build_spoken.py")).read(), re.M)
    caps = {int(v.get("cap", cap_default)) for v in shows.values() if not v.get("taken_whole") and v["label"] in by_show}
    assert len(caps) == 1, f"the page gives one cap for every capped show; {area_yaml} gives {sorted(caps)}"
    assert parts["pod"] == sum(1 for r in pods if r["source"] == whole[0] and not r["ai"]), "a podcast episode not about AI is outside the show taken whole"
    put("pod_whole_name", whole[0], area_yaml + " spoken.podcasts (taken_whole)")
    put("pod_whole_n", n(by_show[whole[0]]), i_json)
    put("pod_whole_ai", n(sum(1 for r in pods if r["source"] == whole[0] and r["ai"])), i_json)
    put("pod_capped_shows", n(len(by_show) - 1), i_json)
    put("pod_capped_n", n(len(pods) - by_show[whole[0]]), i_json)
    put("pod_cap", n(caps.pop()), "scripts/corpus/build_spoken.py CAP_DEFAULT (no show in " + area_yaml + " sets its own)")
    put("pod_show_list", ", ".join(f"{name} ({n(k)})" for name, k in sorted(by_show.items(), key=lambda x: (-x[1], x[0]))),
        i_json + " (podcast episodes per show)")
    # the model was not asked about every episode: say for how many it was
    no_answer = [r for r in items if r.get("jev_p") is None]
    assert all(r["lens"] == "podcasts" for r in no_answer), "an item other than a podcast episode has no answer from the model"
    put("jev_pods", n(len(pods) - len(no_answer)), i_json + " (podcast episodes with jev_p)")
    put("pods_no_jev", n(len(no_answer)), i_json + " (podcast episodes without jev_p)")
    # what the model was shown, and what counts as a yes
    jev_src = open(os.path.join(ROOT, "scripts", "corpus", "jev.py")).read()
    put("jev_chars", n(int(re.search(r"body\[:(\d+)\]", jev_src).group(1))), "scripts/corpus/jev.py jev_prompt_text")
    corpus_src = open(os.path.join(ROOT, "scripts", "corpus", "build_corpus.py")).read()
    jev_yes = float(re.search(r"^JEV_YES = ([\d.]+)", corpus_src, re.M).group(1))
    put("jev_yes", f"{jev_yes:g}", "scripts/corpus/build_corpus.py JEV_YES")
    assert 'f"News item (HN): {(h.get(\'title\') or \'\').strip()}"' in open(os.path.join(ROOT, "scripts", "corpus", "jev_ai_test.py")).read() \
        and not any((r.get("text") or "").strip() or r.get("one_liner") for r in items if r["lens"] == "news"), \
        "the page says the model saw a Hacker News story as its title only"
    # for podcasts the word list decides: the model flagged no episode on its own and was not asked about the ones not flagged
    assert not [r for r in pods if r["ai"] and not r["ai_word"]], "the page says the model flagged no episode the word list had not"
    assert all(r.get("jev_p") is None for r in pods if not r["ai"]), \
        "the page says the model was not asked about the episodes shown as not about AI"
    put("jev_pods_no", n(sum(1 for r in pods if r.get("jev_p") is not None and r["jev_p"] < jev_yes)),
        i_json + " (podcast episodes the model said no to; the word list keeps them flagged)")
    # the days the sources were fetched: the stamp inside each list, and for the podcast feeds the day in the file name
    days = [datetime.fromisoformat(x.replace("Z", "+00:00")).date() for x in fetched]
    days += [datetime.fromisoformat(m.group(1)).date() for f in glob.glob(os.path.join(raw, "spoken", "*", "*.fetched-*"))
             for m in [re.search(r"\.fetched-(\d{4}-\d{2}-\d{2})\.", os.path.basename(f))] if m]
    a, b = min(days), max(days)
    f_src = "corpus/raw/{hn,arxiv-hc,venues} fetched_at and corpus/raw/spoken/*/*.fetched-DATE.* file names"
    put("fetch_first", day_name(a.isoformat()), f_src)
    put("fetch_last", day_name(b.isoformat()), f_src)
    put("fetch_range", day_range(a, b), f_src)
    put("year_first", meta["months"][0][:4], a_json + " meta.months")
    put("year_last", meta["months"][-1][:4], a_json + " meta.months")
    ml = [s for s in by_src if re.search(r"NeurIPS|ICML|ICLR|\bACL\b|EMNLP|AAAI", s)]
    assert not ml, f"an ML venue is in the corpus: {ml}; the page says none is"

    # the about-AI flag
    ah = load(os.path.join(work, "ai-audit-history.json"))
    jev = load(os.path.join(work, "jev-about-ai.json"))
    put("audit_hist_n", n(ah["sample"]), "corpus/work/ai-audit-history.json sample")
    put("audit_ven_n", n(av["sample"]), "areas/ai-discourse/labels/ai-audit-venues.json sample")
    put("arxiv_p", pc(ah["arxiv"]["precision"]), "ai-audit-history.json arxiv.precision")
    put("arxiv_r", pc(ah["arxiv"]["recall"]), "ai-audit-history.json arxiv.recall")
    put("hn_p", pc(ah["hn"]["precision"]), "ai-audit-history.json hn.precision")
    put("hn_r", pc(ah["hn"]["recall"]), "ai-audit-history.json hn.recall")
    put("hn_miss", pc(1 - ah["hn"]["recall"]), "1 - ai-audit-history.json hn.recall")
    audit_src = open(os.path.join(ROOT, "scripts", "corpus", "ai_flag_audit_history.py")).read()
    (bar,) = set(re.findall(r"if \(out\[src\]\[m\] or 0\) < ([\d.]+):", audit_src))
    assert not ah["gate"]["passed"] and [f for f in ah["gate"]["fails"] if f.startswith("hn recall")] \
        and not [f for f in ah["gate"]["fails"] if re.match(r"(arxiv|hn) precision|arxiv recall", f)], \
        "the page says Hacker News recall is the one figure under the audit's own bar"
    put("audit_bar", pc(float(bar)), "scripts/corpus/ai_flag_audit_history.py (the audit's bar for precision and recall)")
    ven_p = {k: v["precision"] for k, v in av.items() if isinstance(v, dict) and "by_year" in v}
    assert av["gate"]["passed"] and len(ven_p) == 5 and sorted(p < float(bar) for p in ven_p.values()) == [False] * 4 + [True] \
        and av["overall"]["precision"] >= float(bar) and av["overall"]["recall"] >= float(bar), \
        "the page says one venue's precision is under the bar, on a venue too small for the audit to hold to it"
    assert not [k for k in av if "UIST" in k], "the page says UIST papers were not audited"
    seen = load(os.path.join(work, "ai-audit-history-sample.json"))["sample"]
    assert all(re.fullmatch(r"Hacker News story: .+?(  \(links to [^)]*\))?", r["text"], re.S) for r in seen if r["stratum"].startswith("hn|")) \
        and all(r["text"].startswith("arXiv cs.HC paper: ") and "\n" in r["text"] for r in seen if r["stratum"].startswith("arxiv|")), \
        "the page says the readers of the audit had a paper's abstract, and for a Hacker News story its title and the site it links to"
    # the miss is uneven over time: per half-year, and how few judged stories each share rests on
    halves = sorted(ah["hn"]["by_half"])
    half_name = lambda h: f"the {'first' if h.endswith('H1') else 'second'} half of {h[:4]}"
    miss = [f"{pc(1 - ah['hn']['by_half'][h]['recall'])}% in {half_name(h)}" for h in halves]
    put("hn_miss_by_half", ", ".join(miss[:-1]) + " and " + miss[-1], "1 - ai-audit-history.json hn.by_half[].recall")
    neither = [ah["by_stratum"][f"hn|neither|{h}"] for h in halves]   # stories neither the word list nor the model kept
    (judged,) = {s["yes"] + s["no"] for s in neither}
    put("hn_neither_n", n(judged), "ai-audit-history.json by_stratum hn|neither|* (stories judged per half-year)")
    put("hn_neither_yes_min", n(min(s["yes"] for s in neither)), "ai-audit-history.json by_stratum hn|neither|* yes")
    put("hn_neither_yes_max", n(max(s["yes"] for s in neither)), "ai-audit-history.json by_stratum hn|neither|* yes")
    put("ven_p", pc(av["overall"]["precision"]), "ai-audit-venues.json overall.precision")
    put("ven_r", pc(av["overall"]["recall"], 1), "ai-audit-venues.json overall.recall")
    low = min((k for k in av if isinstance(av[k], dict) and "precision" in av[k] and k != "overall"), key=lambda k: av[k]["precision"])
    put("ven_low_name", low, "ai-audit-venues.json (lowest precision)")
    put("ven_low_p", pc(av[low]["precision"]), f"ai-audit-venues.json {low}.precision")
    put("jev_model", jev["model"], "corpus/work/jev-about-ai.json model")
    # the model answered in two passes (the items of the map, then the long lists of arXiv and Hacker News): both cost
    jev_raw = load(os.path.join(work, "jev-about-ai-raw.json"))
    put("jev_cost", f"{jev['cost_usd'] + jev_raw['cost_usd']:.2f}", "corpus/work/jev-about-ai.json + jev-about-ai-raw.json cost_usd")

    # 3. how a work gets its place
    sp = load(os.path.join(work, meta["space"][:-4] + ".json"))
    em = sp["emb_meta"]
    put("model", meta["model"], a_json + " meta.model")
    import numpy as np
    dim = np.load(os.path.join(work, meta["space"]), mmap_mode="r").shape[1]
    put("dim", n(dim), "corpus/work/" + meta["space"] + " shape")
    put("talk_abs", n(em["talk_abstracts_used"]), "corpus/work/" + meta["space"][:-4] + ".json emb_meta.talk_abstracts_used")
    tx = json.load(open(os.path.join(ROOT, "method", "data", "transcripts.json")))
    put("tx_changed", n(tx["changed"]), "method/data/transcripts.json changed")
    put("tx_moved", n(tx["moved"]), "method/data/transcripts.json moved")
    assert em["hn_mode"] == "self+link+comments", "the page says HN text is the post, the linked page and top comments"
    # works that went into the text model with a title (for a YC company, its name and one-liner) and nothing more.
    # The story texts are not in every checkout, and are not needed: the space file says every story had text
    assert int(em["hn_items_with_text"]) == sum(1 for r in items if r["lens"] == "news"), "a Hacker News story was placed by its title alone"
    os.environ.setdefault("RICH_HN_MODE", "none")
    sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
    import rich_text
    bare = collections.Counter(r["lens"] for r in items if r["lens"] != "news" and not rich_text.body(r))
    bare_names = {"yc": "YC companies", "podcasts": "podcast episodes", "talks": "talks", "research": "papers"}
    parts_bare = [f"{n(k)} {bare_names[l]}" for l, k in sorted(bare.items(), key=lambda x: -x[1])]
    put("title_only", n(sum(bare.values())), i_json + " (works with no text beyond the title, by scripts/corpus/rich_text.py body)")
    put("title_only_list", ", ".join(parts_bare[:-1]) + " and " + parts_bare[-1], i_json + " (the same, by kind of source)")
    (coral,) = re.findall(r"coral\s*([\d.]+)", meta["transform"])
    put("coral", coral, a_json + " meta.transform")
    # the page names the kinds of source that are centred and matched, and says what the CORAL number weighs
    kinds = ["talks", "research", "news", "yc", "podcasts"]
    assert A["lenses"] == kinds == yaml.safe_load(open(os.path.join(ROOT, area_yaml)))["lenses"], \
        "the page names the kinds of source the space centres (talks, research papers, Hacker News stories, YC companies, podcast episodes)"
    put("kinds_n", n(len(kinds)), a_json + " lenses")
    space_src = open(os.path.join(ROOT, "scripts", "corpus", "make_space.py")).read()
    assert "(1 - shrink) * np.cov(Xc[fitmask & (lens == L)].T) + shrink * Call" in space_src, \
        "the page says each kind's own spread is blended with the shared one, the number being the shared one's weight"
    assert ("coral" + coral) in sp["tf"], "the space file and the map disagree on the CORAL weight"
    t_md = "research/rich-space/table.md"
    rows_md = [[c.strip() for c in l.strip().strip("|").split("|")] for l in open(os.path.join(ROOT, t_md)) if l.startswith("|")]
    tb = {r[0]: dict(zip(rows_md[0][1:], r[1:])) for r in rows_md[2:]}
    ce, co = tb["gemma rich full centre"], tb["gemma rich full coral" + coral]
    mix, reg, lift = "all other-lens", "all region", "region lift (all)"
    assert float(co[mix]) > float(ce[mix]) and float(co[reg]) < float(ce[reg]) and float(co[lift]) > float(ce[lift]), \
        "the page says CORAL mixed the kinds more, lowered the plain share of same-topic neighbours and raised the share set against chance"
    # the other transforms tested (on the bge-base model): none moved mixing or the lift half as far as CORAL did
    b0 = tb["bge-base full centred"]
    gain = lambda r, c: float(tb[r][c]) - float(b0[c])
    others = [k for k in tb if re.fullmatch(r"bge-base full (abtt|inlp)\d+", k)]
    assert others and all(gain(k, c) < gain("bge-base full coral", c) / 2 for k in others for c in (mix, lift)), \
        "the page says the other transforms tested moved mixing and the topic score far less than CORAL"
    for key, row, col in (("t_mix_centre", ce, mix), ("t_mix_coral", co, mix), ("t_reg_centre", ce, reg), ("t_reg_coral", co, reg),
                          ("t_lift_centre", ce, lift), ("t_lift_coral", co, lift)):
        put(key, row[col], f"{t_md} ({'centring only' if row is ce else 'CORAL at the map\'s weight'}, {col})")
    notes_md = open(os.path.join(ROOT, "research", "rich-space", "notes.md")).read()
    m = re.search(r"fixed ([\d,]+)-item sample.*?gemma had the best region lift \(full coral ([\d.]+), mxbai ([\d.]+), bge-base ([\d.]+),\s+nomic ([\d.]+)\)",
                  notes_md, re.S)
    assert meta["model"].endswith("embeddinggemma-300m") and float(m.group(2)) > max(float(m.group(i)) for i in (3, 4, 5)), \
        "the page says the map's text model scored best on the sample"
    assert "codebook v2 store" in notes_md and 'D["ed"]["v2"]' in open(os.path.join(ROOT, "scripts", "launch", "codebook_study.py")).read(), \
        "the page says the topic groups of the tests are the sorting of the separate study"
    readme = open(os.path.join(ROOT, "README.md")).read()
    assert "A full rebuild from the public repository has not been run end to end." in readme \
        and re.search(r"Talk text is not shipped and `make fetch` does not fetch it", readme), \
        "the page says a full rebuild from the public repository has not been run and that its steps do not fetch the talk descriptions"
    put("t_sample", m.group(1), "research/rich-space/notes.md (the fixed sample the text models were compared on)")
    put("t_model", m.group(2), "research/rich-space/notes.md (region lift of the map's text model on the sample)")
    put("t_model_next", max((m.group(i) for i in (3, 4, 5)), key=float), "research/rich-space/notes.md (region lift of the next best model on the sample)")
    put("fit_n", n(meta["fit_n"]), a_json + " meta.fit_n")
    put("cap", n(meta["cap"]), a_json + " meta.cap")
    put("rest", n(meta["total"] - meta["fit_n"]), a_json + " meta.total - meta.fit_n")
    # the layout was fitted once; what left and what came since was not fitted again
    fit_keys = set(load(os.path.join(ROOT, "corpus", "fit-keys.json"))["keys"])
    gone = fit_keys - {r["key"] for r in items}
    placed = load(os.path.join(ROOT, "corpus", "map.json"))["meta"]["placed"]
    assert len(fit_keys) == sp["fitted_on"], "corpus/fit-keys.json and the space file disagree on how many items the layout was fitted on"
    assert len(fit_keys) - len(gone) == meta["fit_n"] == placed["fitted_on"], "the fitted items still on the map are not meta.fit_n"
    assert len(gone) == placed["left"] and gone and all(k.startswith("rss:") for k in gone), \
        "the page says the fitted items that left are podcast episodes"
    assert placed["placed"] == sum(1 for r in items if r["lens"] == "podcasts" and not r.get("in_fit")), \
        "the page says the items placed later are podcast episodes"
    put("fit_orig", n(len(fit_keys)), "corpus/fit-keys.json keys")
    put("fit_left", n(len(gone)), "corpus/fit-keys.json keys that are not in corpus/items.jsonl")
    put("placed_later", n(placed["placed"]), "corpus/map.json meta.placed.placed")
    put("placed_date", day_name(placed["date"]), "corpus/map.json meta.placed.date")
    twins = [r for r in items if r.get("twin_of") in ids]
    assert twins and not any(r.get("in_fit") for r in twins), "the page says a preprint of a venue paper was not in the fit and sits on its paper"
    put("rest_twins", n(len(twins)), i_json + " (preprints of a venue paper on the map)")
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
    sx_path = os.path.join(OUT, "data", "stranded-spaces.json")
    sx = load(sx_path)
    if sx["moved"] != st["moved"] or sx["input_sha256"] != load(os.path.join(work, "stranded.json"))["meta"]["input_sha256"] \
            or sx["space"] != meta["space"]:
        raise SystemExit("method/data/stranded-spaces.json was measured on another map: rerun scripts/launch/stranded_spaces.py "
                         "inside the memory cap, then this build")
    put("st_later", n(sx["moved_placed_later"]), "method/data/stranded-spaces.json moved_placed_later")
    put("st_own", n(sx["moved_also_stranded_by_map_neighbours"]), "method/data/stranded-spaces.json moved_also_stranded_by_map_neighbours")
    outside = meta["works"] - meta["inside_total"]
    put("outside", n(outside), a_json + " meta.works - meta.inside_total")
    put("outside_pct", pc(outside / meta["works"]), a_json + " meta")
    cc = load(os.path.join(work, "map_cap_check.json"))
    assert cc["space"] == meta["space"], "the cap check was run on another space"
    if cc["items_compared"] != meta["works"]:
        raise SystemExit(f"corpus/work/map_cap_check.json compares {cc['items_compared']} works and the map holds {meta['works']}: "
                         "rerun scripts/corpus/map_cap_check.py inside the memory cap, then this build")
    put("cap_ari", f"{cc['region_ari']:.2f}", "corpus/work/map_cap_check.json region_ari")
    assert "the lens centres and CORAL maps included" in open(os.path.join(ROOT, "scripts", "corpus", "map_cap_check.py")).read(), \
        "the page says the uncapped fit refits the centring and CORAL too"
    F["_cap_lower"] = False
    ss_path = os.path.join(OUT, "data", "seed-stability.json")
    if os.path.exists(ss_path):
        ss = load(ss_path)
        assert ss["space"] == meta["space"], "the seed run was on another space"
        if ss["works"] != meta["works"]:
            raise SystemExit(f"method/data/seed-stability.json was measured on {ss['works']} works and the map holds {meta['works']}: "
                             "rerun scripts/launch/seed_stability.py inside the memory cap, then this build")
        r, c = ss["summary"]["region"], ss["summary"]["cluster"]
        F["_cap_lower"] = cc["region_ari"] < r["ari_min"]   # the sample moves the regions more than any two seeds do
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
        own = ss["seed42_vs_shipped_before_stranded"]
        assert own and str(ss["seeds"][0]) == re.search(r"seed (\d+)", meta["layout"]).group(1) and ss["fitted"] == meta["fit_n"], \
            "the page compares the map with a rerun of its own seed on the items still on the map"
        put("own_ari", f"{own['region']['ari']:.2f}", "seed-stability.json seed42_vs_shipped_before_stranded.region.ari")
        put("own_same", pc(own["region"]["same_share"]), "seed-stability.json seed42_vs_shipped_before_stranded.region.same_share")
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
    # the phrases: found by code, typed by a model; the type decides which stay
    ph = load(os.path.join(ROOT, "corpus", "phrases.json"))
    kept_t = collections.Counter(p["type"] for p in ph["phrases"] if p["keep"])
    drop_t = collections.Counter(p["type"] for p in ph["phrases"] if not p["keep"])
    assert set(kept_t) == {"topic", "product", "method", "org"} and set(drop_t) == {"generic", "fragment", "person"}, \
        f"the page names the phrase types kept and left out; corpus/phrases.json has {sorted(kept_t)} kept, {sorted(drop_t)} left out"
    assert sum(kept_t.values()) == len(A["vocab"]), "the phrases kept in corpus/phrases.json are not the map's vocabulary"
    assert "reviewed by a model (Claude" in ph["made_by"], "the page says Claude typed the phrases"
    put("phrase_cands", n(len(ph["phrases"])), "corpus/phrases.json phrases")
    put("phrase_dropped", n(sum(drop_t.values())), "corpus/phrases.json phrases with keep false")

    # 6. picks: what signal each source has (a preprint of a venue paper is not a work of its own)
    sg = dict(zip(A["items"]["id"], A["items"]["sg"]))
    lens_of = {r["id"]: r["lens"] for r in work_rows}
    have = collections.Counter(lens_of[i] for i in lens_of if (sg.get(i) or 0) > 0)
    tot = collections.Counter(lens_of.values())
    put("sig_talks", n(have["talks"]), a_json + " items.sg > 0, talks")
    put("sig_research", n(have["research"]), a_json + " items.sg > 0, research works")
    kind_of = {r["id"]: r["source_kind"] for r in work_rows if r["lens"] == "research"}
    assert set(kind_of.values()) == {"venue paper", "preprint"} and not [i for i in kind_of if kind_of[i] != "venue paper" and (sg.get(i) or 0) > 0], \
        "the page says no arXiv preprint has a citation count"
    put("venue_papers", n(sum(1 for i in kind_of if kind_of[i] == "venue paper")), i_json + " (venue papers)")
    put("sig_news", n(have["news"]), a_json + " items.sg > 0, Hacker News")
    put("sig_yc", n(have["yc"]), a_json + " items.sg > 0, YC")
    put("sig_pods", n(have["podcasts"]), a_json + " items.sg > 0, podcasts")
    put("research_works_sg", n(tot["research"]), i_json)
    put("news_n", n(tot["news"]), i_json)
    picks_js = os.path.join(ROOT, "atlas-v4", "src", "picks.js")
    F["_picks_built"] = os.path.exists(picks_js)
    # the rule's constants, read from picks.js by name: a number (SAME = 0.75) or a fraction (NEAR_WIDE = 10 / 15)
    pj = open(picks_js).read() if F["_picks_built"] else ""

    def const(name):
        m = re.search(r"(?<![A-Z_])" + name + r"\s*=\s*([\d.]+)(?:\s*/\s*([\d.]+))?", pj)
        return None if not m else float(m.group(1)) / float(m.group(2)) if m.group(2) else float(m.group(1))

    def whole(x):                     # 14 -> "14", 0.75 -> "0.75"
        return "?" if x is None else f"{x:g}"

    def part(x):                      # a share in words, as picks.js says it in its rule: 0.2 -> "fifth"
        return "?" if x is None else {2: "half", 3: "third", 4: "quarter", 5: "fifth"}.get(round(1 / x), f"{round(100 * x)}%")

    for key, name, fmt in (("picks_min", "MIN", whole), ("picks_max", "MAX", whole), ("picks_topic", "TOPIC", whole), ("picks_nn", "NN", whole),
                           ("picks_same", "SAME", whole), ("picks_third_kind", "THIRD_KIND", whole), ("picks_top_n", "TOP_N", whole),
                           ("picks_two_min", "TWO_MIN", whole), ("picks_recent", "RECENT", whole), ("picks_far", "MIN_FIT", part),
                           ("picks_small", "SMALL_SHARE", part), ("picks_middle", "MIDDLE", part), ("picks_strong", "STRONG", part)):
        put(key, fmt(const(name)), "atlas-v4/src/picks.js " + name)
    nw, nn = const("NEAR_WIDE"), const("NN")
    put("picks_near", whole(None if nw is None or nn is None else round(nw * nn)), "atlas-v4/src/picks.js NEAR_WIDE times NN")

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

    # 9. the chapter's pictures (method/data/figures.json, from scripts/launch/method_figures.py)
    figure_facts(A, put, F)

    # 10. a separate study: the same works cut into regions a second way (method/data/codebook-study.json)
    codebook_facts(A, put, F)
    return F, SRC


WORK = [None]   # corpus/work, set by facts()


def figure_facts(A, put, F):
    meta = A["meta"]
    fj = "method/data/figures.json"
    G = load(os.path.join(OUT, "data", "figures.json"))
    assert G["space"] == meta["space"] and G["atlas_works"] == meta["works"], "figures.json was computed on another map: rerun method_figures.py"
    F["_G"], F["_A"] = G, A
    put("map", MAP_BASE[0], "build option --map-base (the map's address relative to this page)")
    kp = G["keep"]
    put("keep_k", n(kp["K"]), fj + " keep.K")
    for k, u, fl, ch in zip(kp["ks"], kp["umap"], kp["flat"], kp["chance"]):
        put(f"keep_n_{k}", n(k), fj + " keep.ks")
        put(f"keep_umap_{k}", pc(u), fj + f" keep.umap at {k}")
        put(f"keep_flat_{k}", pc(fl), fj + f" keep.flat at {k}")
        put(f"keep_chance_{k}", pc(ch, 1), fj + f" keep.chance at {k}")
    put("keep_works", n(kp["works"]), fj + " keep.works")
    put("flat_spread", pc(kp["flat_spread"]), fj + " keep.flat_spread")
    put("flat_lost", str(100 - int(pc(kp["flat_spread"]))), fj + " 100 - keep.flat_spread")
    names = {int(k): v for k, v in G["pairs"]["names"].items()}
    put("pairs_n", n(len(G["pairs"]["list"])), fj + " pairs.list")
    put("pairs_rho", f"{G['pairs']['rho']:.2f}", fj + " pairs.rho")
    P = G["pairs"]["list"]
    rk = lambda key: {id(p): r for r, p in enumerate(sorted(P, key=lambda q: q[key]))}
    rt, rm = rk("text"), rk("map")
    near_far = max(P, key=lambda p: rm[id(p)] - rt[id(p)])   # close by text, far on the map
    far_near = max(P, key=lambda p: rt[id(p)] - rm[id(p)])   # far by text, close on the map
    F["_hi"] = {(near_far["a"], near_far["b"]): "close by text, far on the map", (far_near["a"], far_near["b"]): "far by text, close on the map"}
    for tag, p in (("nf", near_far), ("fn", far_near)):
        put(f"pair_{tag}_a", names[p["a"]], fj + " pairs (largest gap between the two ranks)")
        put(f"pair_{tag}_b", names[p["b"]], fj + " pairs")
        put(f"pair_{tag}_text_rank", ordinal(rt[id(p)] + 1), fj + " pairs (rank by text distance, 1 the closest)")
        put(f"pair_{tag}_map_rank", ordinal(rm[id(p)] + 1), fj + " pairs (rank by map distance, 1 the closest)")
    D = G["density"]
    put("grid", n(D["grid"]), fj + " density.grid")
    per = sorted(D["regions"], key=lambda r: r["works"] / r["cells"])
    for tag, r in (("dense", per[-1]), ("sparse", per[0])):
        put(f"{tag}_name", names[r["region"]], fj + " density")
        put(f"{tag}_per", f"{r['works'] / r['cells']:.1f}", fj + " density (works per occupied cell)")
        put(f"{tag}_works", n(r["works"]), fj + " density")
    put("dense_ratio", f"{(per[-1]['works'] / per[-1]['cells']) / (per[0]['works'] / per[0]['cells']):.1f}", fj + " density")
    st = G["stranded"]
    w = st["work"]
    put("case_title", w["title"], fj + " stranded.work.title")
    put("case_key", st["key"], fj + " stranded.key (atlas-v4/keys.v1.json)")
    put("case_from", names[w["region_before"]], fj + " stranded.work.region_before")
    put("case_to", names[w["region_after"]], fj + " stranded.work.region_after")
    put("case_from_code", A["regions"][w["region_before"]]["code"], "atlas-v4/atlas.v1.json regions[].code")
    put("case_to_code", A["regions"][w["region_after"]]["code"], "atlas-v4/atlas.v1.json regions[].code")
    put("case_far", f"{st['far']:.2f}", fj + " stranded.far")
    put("st_far_max", f"{max(m['far'] for m in load(os.path.join(WORK[0], 'stranded.json'))['moves']):.2f}", "corpus/work/stranded.json moves[].far (the largest)")
    put("case_same", n(round(st["same"] * len(st["neighbours"]))), fj + " stranded.same x K")
    put("case_nb_to_before", n(sum(1 for x in st["neighbours"] if x["region_before"] == w["region_after"])), fj + " stranded.neighbours")
    put("case_nb_to_after", n(sum(1 for x in st["neighbours"] if x["region_after"] == w["region_after"])), fj + " stranded.neighbours")
    put("case_nb_hf", n(sum(1 for x in st["neighbours"] if re.search(r"nvidia|hugging", x["title"], re.I))), fj + " stranded.neighbours (titles naming Nvidia or Hugging Face)")
    for i, x in enumerate(st["neighbours"][:3]):
        put(f"case_nb{i}", x["title"], fj + f" stranded.neighbours[{i}]")
    put("beside_title", st["beside"]["title"], fj + " stranded.beside")
    put("beside_cos", f"{st['beside']['cos']:.2f}", fj + " stranded.beside.cos")
    put("nearest_cos", f"{st['neighbours'][0]['cos']:.2f}", fj + " stranded.neighbours[0].cos")
    V = G["vectors"]
    put("raw_cos_near", f"{V['cos_raw'][0]:.2f}", fj + " vectors.cos_raw")
    put("raw_cos_beside", f"{V['cos_raw'][1]:.2f}", fj + " vectors.cos_raw")
    # the picks of one place, as the map shows them (atlas-v4/picks.v1.json)
    PJ = load(os.path.join(ROOT, "atlas-v4", "picks.v1.json"))
    pl = next((v for v in PJ["places"].values() if v["kind"] == "cluster" and v["name"].startswith("Voice")),
              max((v for v in PJ["places"].values() if v["kind"] == "cluster"), key=lambda v: v["works"]))
    F["_place"] = pl
    put("ex_name", pl["name"], "atlas-v4/picks.v1.json places")
    put("ex_code", pl["code"], "atlas-v4/picks.v1.json places")
    put("ex_works", n(pl["works"]), "atlas-v4/picks.v1.json places")
    put("ex_picks", n(len(pl["picks"])), "atlas-v4/picks.v1.json places")
    for i, p in enumerate(pl["picks"]):
        put(f"ex_pick{i}_title", p["title"], "atlas-v4/picks.v1.json")
        put(f"ex_pick{i}_reason", p["reason"], "atlas-v4/picks.v1.json")
        put(f"ex_pick{i}_source", p["source"], "atlas-v4/picks.v1.json")
    put("pick_rule", " ".join(PJ["rule"]), "atlas-v4/picks.v1.json rule (PICKS.RULE in atlas-v4/src/picks.js)")
    # the first screen: the places rising in the last months (picks.v1.json rising, written by scripts/launch/build_picks.mjs
    # with its rule) and the work each shows, read the way atlas-v4/src/entry.js reads them
    put("start_few", n(A["meta"]["few"]), "atlas-v4/atlas.v1.json meta.few (the floor build_picks.mjs applies)")
    RS, rj = PJ["rising"], "atlas-v4/picks.v1.json rising"
    RR = RS["rule"]
    assert RR["MIN_WORKS"] == A["meta"]["few"], "the rising floor is not the page's few"
    put("rise_n", n(RR["N"]), rj + ".rule.N")
    put("rise_recent", n(RR["RECENT"]), rj + ".rule.RECENT")
    put("rise_before", n(RR["BEFORE"]), rj + ".rule.BEFORE")
    put("rise_min_now", n(RR["MIN_NOW"]), rj + ".rule.MIN_NOW")
    put("rise_min_before", n(RR["MIN_BEFORE"]), rj + ".rule.MIN_BEFORE")
    for k, key in (("from", "from"), ("to", "to"), ("before_from", "beforeFrom"), ("before_to", "beforeTo")):
        put(f"rise_{k}", month_name(RS[key]), rj + "." + key)
    put("rise_works", n(RS["works"]), rj + ".works (new works in the sources counted)")
    put("rise_sources", n(RS["sources"]), rj + ".sources (sources with works in both windows)")
    put("rise_sources_all", n(RS["sourcesAll"]), rj + ".sourcesAll (sources with works in either window)")
    put("rise_eligible", n(RS["eligible"]), rj + ".eligible (places that pass the floors)")
    cal = RS["calendar"]
    put("rise_cal_name", cal["name"], rj + ".calendar.name")
    put("rise_cal_naive", f"{cal['naive']:.1f}", rj + ".calendar.naive (the rise over all works at once)")
    put("rise_cal_rise", f"{cal['rise']:.1f}", rj + ".calendar.rise (the rise source by source)")
    put("rise_release", n(RS["release"]["skipped"]), rj + ".release.skipped (recent Hacker News stories that are release news)")
    put("rise_hn", n(RS["release"]["stories"]), rj + ".release.stories (Hacker News stories of the last months)")
    put("rise_release_eg", ", ".join([f"\u201c{x['title']}\u201d" for x in RS["release"]["top"] if x["why"] == "series"][:3]),
        rj + ".release.top (the most upvoted three that are a name and a version)")
    put("rise_held", n(RS["held"]), rj + ".held (places past the floors that rose in each of the last months)")
    put("rise_line_from", month_name(RS["places"][0]["months"]["from"]), rj + ".places[0].months.from (the month the line's first window ends)")
    passed = [p for p in RS["passed"] if p["why"] == "region"]
    F["_rise_passed"] = [p["name"] for p in passed]   # names only: a sentence the template takes as a block
    F["_rise_held"] = [(p["name"], p["held"]) for p in RS["passed"] if p["why"] == "hold"]
    F["_start"] = []
    for k, p in enumerate(RS["places"]):
        if not p["top"] or re.match(r"Mixed\b", p["name"], re.I):
            continue
        for key, v in (("name", p["name"]), ("line", p["line"]), ("title", p["top"]["title"]), ("url", p["top"]["url"]), ("source", p["top"]["source"]),
                       ("rise", f"{p['rise']:.1f}")):
            put(f"rise{k}_{key}", v, rj + f".places[{k}]")
        F["_start"].append(k)
    # the echoes (a tools build opens them by address; the page no longer describes them): the rule's constants and
    # today's pairs, as scripts/launch/build_picks.mjs wrote them, kept as facts
    fr, pj = PJ["fresh"], "atlas-v4/picks.v1.json fresh"
    R = fr["rule"]
    put("echo_recent", n(R["RECENT"]), pj + ".rule.RECENT")
    put("echo_gap", n(R["GAP"]), pj + ".rule.GAP")
    put("echo_pair_cos", f"{R['PAIR_COS']:g}", pj + ".rule.PAIR_COS")
    put("echo_title_cos", f"{R['TITLE_COS']:g}", pj + ".rule.TITLE_COS")
    put("echo_hit", pc(R["HIT"]), pj + ".rule.HIT")
    put("echo_then_hit", pc(R["THEN_HIT"]), pj + ".rule.THEN_HIT")
    put("echo_keep", n(R["N_PAIRS"]), pj + ".rule.N_PAIRS")
    put("echo_show", n(R["SHOW"]), pj + ".rule.SHOW")
    put("echo_title_model", re.fullmatch(r"emb-(.+?)-short\.npy", R["TITLE_SPACE"]).group(1), pj + ".rule.TITLE_SPACE")
    put("echo_from", month_name(fr["from"]), pj + ".from")
    put("echo_to", month_name(fr["to"]), pj + ".to")
    put("echo_start", month_name(fr["start"]), pj + ".start")
    put("echo_candidates", n(fr["candidates"]), pj + ".candidates")
    put("echo_pairs", n(len(fr["pairs"])), pj + ".pairs")
    first = fr["pairs"][:R["SHOW"]]
    b = sum(1 for p in first if p["dir"] == "echo")   # an "echo" starts from a recent work by AI builders, a "lag" from research
    r = len(first) - b
    put("echo_first_builders", n(b), pj + ".pairs (dir echo among the first SHOW)")
    put("echo_first_research", n(r), pj + ".pairs (dir lag among the first SHOW)")
    F["_echo_mix"] = ("all start from a recent research work" if not b else "all start from a recent work by AI builders" if not r else
                      f"{F['echo_first_research']} start{'s' if r == 1 else ''} from a recent research work and "
                      f"{F['echo_first_builders']} from a recent work by AI builders")
    F["_echo_lifted"] = any(p.get("lifted") for p in first)   # the picks build marks a pair it moved up
    # the order of the pairs in the file's own words, when the picks build wrote them down (a sentence, not a constant)
    F["_echo_order"] = R.get("ORDER", "")
    if F["_echo_order"]:
        put("echo_order", F["_echo_order"], pj + ".rule.ORDER (FRESH.ORDER in scripts/launch/build_picks.mjs)")
    ex = fr["pairs"][0]   # the pair a visitor sees first
    F["_echo_ex"] = ex
    put("echo_ex_gap", n(ex["gap"]), pj + ".pairs[0].gap")
    put("echo_ex_cos", f"{ex['cos']:.2f}", pj + ".pairs[0].cos")
    put("echo_ex_tcos", f"{ex['tcos']:.2f}", pj + ".pairs[0].tcos")
    for w in ("now", "then"):
        for k in ("title", "url", "what", "month"):
            put(f"echo_ex_{w}_{k}", ex[w][k], pj + f".pairs[0].{w}.{k}")
    # works per month per stream
    sm = meta["stream_month"]
    for name, row in zip(A["streams"], sm):
        put(f"sm_{name}_total", n(sum(row)), "atlas-v4/atlas.v1.json meta.stream_month")
        put(f"sm_{name}_max", n(max(row)), "atlas-v4/atlas.v1.json meta.stream_month")
        put(f"sm_{name}_months", ", ".join(n(v) for v in row), "atlas-v4/atlas.v1.json meta.stream_month (the hover notes)")


CB_RENAMED_MOST = 2   # regions renamed since the study before its comparison no longer describes this map


def codebook_facts(A, put, F):
    """the numbers of the block "Another method.": the map's regions against regions written down in words first.
    Everything comes from the committed summary of the study; nothing here needs the study's own data."""
    cj = "method/data/codebook-study.json"
    path = os.path.join(OUT, "data", "codebook-study.json")
    if not os.path.exists(path):
        raise SystemExit(f"{cj} is missing: it is committed with the page (scripts/launch/codebook_study.py writes it from the study's data)")
    C = load(path)
    # the study compared the map's regions of its day. It stays on the page only while those are still today's regions.
    today = {r["code"]: r["name"] for r in A["regions"]}
    then = {r["code"]: r["name_then"] for r in C["map_regions"]}
    gone = [c for c in then if c not in today]
    renamed = [c for c in then if c in today and today[c] != then[c]]
    if gone or len(then) != len(today) or len(renamed) > CB_RENAMED_MOST:
        raise SystemExit(f"{cj} compares {len(then)} regions of {C['dated']['map_named']} and the map has {len(today)} today "
                         f"({len(gone)} gone, {len(renamed)} renamed): the study is about another map. Run the study again "
                         'or take the block "Another method." out of method/template.html')
    d, works = C["derived"], C["works"]
    assert C["written"][-1] == "None of these", "the last column is not 'None of these'"
    asked, named = (datetime.fromisoformat(C["dated"][k]).date() for k in ("asked", "map_named"))
    put("cb_dates", day_range(asked, named), cj + " dated (the day the works were sorted: the study's notes; the day the map's regions were named: data.json meta.names_by)")
    put("cb_k", n(len(C["written"]) - 1), cj + " written, without 'None of these' (data.json ed.v2.regions)")
    put("cb_model", C["model"], cj + " model (data.json ed.v2.meta.model)")
    put("cb_works", n(works), cj + " works (data.json meta.dots)")
    put("cb_ari", f"{d['ari']:.2f}", cj + " derived.ari: adjusted Rand index of cross, every column kept (data.json ed.v2.cross)")
    put("cb_match", pc(d["matched"] / works), cj + " derived.matched / works: regions paired one to one for the most matching works")
    put("cb_ari_first", f"{d['ari_first_draft']:.2f}", cj + " derived.ari_first_draft: adjusted Rand index of cross_first_draft (data.json ed.v1.cross)")
    put("cb_cost", f"{C['cost_usd']:.2f}", cj + " cost_usd (data.json meta.cost_total)")
    put("cb_renamed", n(len(renamed)), cj + " map_regions[].name_then against atlas-v4/atlas.v1.json regions[].name, joined by code")
    # per region of the map: the written region most of its works got, and the two shares of that cell
    rows = []
    for r in d["rows"]:
        a, b = r["cell"] / r["of_region"], r["cell"] / r["of_written"]
        put(f"cb_row_{r['code']}_a", pc(a), cj + f" derived.rows: cell / of_region, region {r['code']}")
        put(f"cb_row_{r['code']}_b", pc(b), cj + f" derived.rows: cell / of_written, region {r['code']}")
        rows.append((r["code"], today[r["code"]], r["written"], a, b, pc(a), pc(b)))
    by_a = sorted(rows, key=lambda r: (-r[3], int(r[0])))
    for key, row in (("best", by_a[0]), ("worst", by_a[-1])):
        put(f"cb_{key}_pct", row[5], cj + f" derived.rows: the {'highest' if key == 'best' else 'lowest'} cell / of_region")
        put(f"cb_{key}_name", row[1], f"atlas-v4/atlas.v1.json regions[].name, by the code of that row of {cj}")
    F["_cb"] = {"rows": rows, "match": d["matched"] / works, "renamed": len(renamed)}


def short_month(ym):
    y, m = ym.split("-")
    return f"{MONTHS[int(m) - 1][:3]} {y}"


def picture_blocks(F):
    """the chapter's pictures: schematics (no numbers) and figures (numbers from the facts only)"""
    import method_svg as S
    G, A = F["_G"], F["_A"]
    st = G["stranded"]
    src_rows = [("AI Engineer talks", "b", "aie"), ("Config and Hatch talks", "b", "design_talks"),
                ("HCI venue papers", "r", "hci_kept"), ("arXiv cs.HC preprints", "r", "arxiv_ai"),
                ("Hacker News stories", "b", "hn_ai"), ("YC companies", "b", "yc_kept"), ("Podcast episodes", "b", "podcasts")]
    rows = [(lab, g, int(F[k].replace(",", "")), F[k]) for lab, g, k in src_rows]
    stream_names = {"talks": "Talks", "venue": "Venue papers", "arxiv": "arXiv preprints", "news": "Hacker News",
                    "yc": "YC companies", "podcasts": "Podcasts"}
    group_of = {"venue": "r", "arxiv": "r"}
    mrows = [(stream_names[s], group_of.get(s, "b"), row, F[f"sm_{s}_total"], F[f"sm_{s}_max"])
             for s, row in zip(A["streams"], A["meta"]["stream_month"])]
    lab = [F["case_title"], "Its nearest work by text: " + st["neighbours"][0]["title"], "The dot beside it before the fix: " + st["beside"]["title"]]
    lab = [x if len(x) <= 74 else x[:72].rstrip() + "..." for x in lab]
    notes = ["", "cosine " + F["nearest_cos"], "cosine " + F["beside_cos"]]
    names = G["pairs"]["names"]
    hi = F["_hi"]
    picks = "".join(
        f'<li><a href="{html.escape(p["url"])}">{html.escape(p["title"])}</a>'
        f'<span class="src">{html.escape(p["source"])}</span><span class="why">{html.escape(p["reason"])}</span></li>'
        for p in F["_place"]["picks"])
    # the first screen's places: each with its rise in words and the work it shows, all words from the facts
    start = "".join(
        f'<li><a href="{html.escape(F[f"rise{k}_url"])}">{html.escape(F[f"rise{k}_title"])}</a>'
        f'<span class="src">{html.escape(F[f"rise{k}_source"])}</span>'
        f'<span class="why">In <i>{html.escape(F[f"rise{k}_name"])}</i>: {html.escape(F[f"rise{k}_line"])}, {F[f"rise{k}_rise"]} times its share before.</span></li>'
        for k in F["_start"])
    return {
        "START_LIST": f'<ol class="picks">{start}</ol>',
        "FIG_SOURCES": S.fig_sources(rows),
        "FIG_BARCODE": S.fig_barcodes(G["vectors"]["values"], lab, notes),
        "SCH_CENTRE": S.sch_centring(),
        "SCH_SHADOW": S.sch_shadow(),
        "SCH_UMAP": S.sch_umap(),
        "FIG_KEEP": S.fig_keep(G["keep"], lambda key, x: pc(x, 1) if key == "chance" else pc(x), n),   # as the keep_* facts
        "FIG_PAIRS": S.fig_pairs(G["pairs"]["list"], names, hi),
        "FIG_BEFORE": S.fig_stranded(st, G["sample"], "before"),
        "FIG_AFTER": S.fig_stranded(st, G["sample"], "after"),
        "SCH_TREE": S.sch_tree(),
        "SCH_CORE": S.sch_core(),
        "SCH_TWO_WAYS": S.sch_two_ways(),
        "FIG_TWO_CUTS": S.fig_two_cuts(F["_cb"]["rows"], F["_cb"]["match"], F["cb_match"]),
        "PICKS_LIST": f'<ol class="picks">{picks}</ol>',
        "FIG_MONTHS": S.fig_months(mrows, A["meta"]["months"], short_month),
    }


def render(F):
    t = open(os.path.join(OUT, "template.html")).read()
    blocks = picture_blocks(F)
    blocks.update({
        "SEED": (
            f"Refitted with {F['seeds_n']} seeds ({F['seed_list']}) and nothing else changed, the regions agree at an "
            f"adjusted Rand index of {F['reg_ari']} on average (from {F['reg_ari_min']} to {F['reg_ari_max']}). "
            f"Paired up one to one, {F['reg_same']}% of works land in the matching region "
            f"(at worst {F['reg_same_min']}%). Places agree at {F['cl_ari']}, with {F['cl_same']}% of works in the matching place. "
            f"The map itself is not one of these runs. It was fitted on {F['fit_orig']} items, and these runs fit the {F['fit_n']} of "
            f"them still on the map. The run with the map's own seed, {F['seed']}, agrees with the map's regions as they stood before "
            f"the stranded check at {F['own_ari']}, with {F['own_same']}% of works in the matching region. So a rerun from today's "
            f"files comes about as close to the published groups as another seed does, not exactly back to them."
        ) if F["_seed"] else
        ('How much the regions move under another seed: <span class="todo">not measured yet</span>.'),
        # said only when the numbers say it: the sample the layout is fitted on moves the regions more than the seed does
        "CAP_NOTE": " That is lower than between any two seeds: which works the layout is fitted on shapes the regions "
                    "more than the seed does." if F["_cap_lower"] else "",
        # the other method next to the same method rerun, where the rerun is measured. The seed run is of today's map
        # (the build stops when it is not), the study is of the map of its day: the sentence says which is which
        "CB_VS_SEED": f" Another seed, on today's map, gives {F['reg_ari']} and {F['reg_same']}%." if F["_seed"] else "",
        # the figure prints today's names; said only when one of them was another name on the study's day
        "CB_RENAMED": f" The names are today's; {F['cb_renamed']} of the {F['regions']} had another name then." if F["_cb"]["renamed"] else "",
        "PICKS_NOTE": "" if F["_picks_built"] else
        '<p class="draft">Draft: the picks are not on the map yet. This is the rule the picks branch builds.</p>',
        "ECHO_MIX": F["_echo_mix"],
        "TALK_MONTH_NOTE": F["_talk_month_note"],
        # the places that rose more than the last one shown but gave their turn to another region
        "RISE_PASSED": (" and ".join(f"<i>{html.escape(x)}</i>" for x in F["_rise_passed"]) + (" rose more than the last of them and gave its turn"
                        if len(F["_rise_passed"]) == 1 else " rose more than the last of them and gave their turns") + " that way.") if F["_rise_passed"] else "No place gave its turn that way.",
        # the places that rose more than the last one shown but not in each of the last months
        "RISE_HELD": (" and ".join(f"<i>{html.escape(x)}</i>" for x, _ in F["_rise_held"]) + (" rose more than the last of them over the "
                      + F["rise_recent"] + " months, but in " + (" and ".join(sorted({str(h) for _, h in F["_rise_held"]})) + " of them only") + (", and gave its turn." if len(F["_rise_held"]) == 1 else ", and gave their turns."))
                      if F["_rise_held"] else "No place gave its turn that way."),
        # the order in the picks file's own sentence; before that file carried one, the plain ranking
        "ECHO_ORDER": html.escape(F["_echo_order"]) if F["_echo_order"] else
        "Pairs are ranked by the sum of the two similarities, the closest first.",
        "ECHO_LIFT": " Today that step moved one pair up." if F["_echo_lifted"] else "",
    })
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
    if "--map-base" in sys.argv:
        MAP_BASE[0] = sys.argv[sys.argv.index("--map-base") + 1]
    out_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else OUT
    work, raw = data_dir("--work", "work"), data_dir("--raw", "raw")
    F, SRC = facts(work, raw)
    page = render(F)
    todo = re.findall(r'<span class="todo">([^<]*)</span>', page)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w") as f:
        f.write(page)
    if out_dir != OUT:   # a preview elsewhere (the shelf): the page only, facts stay with the real build
        print(f"{out_dir}/index.html, map at {MAP_BASE[0]}")
        return
    with open(os.path.join(OUT, "facts.json"), "w") as f:
        json.dump({"facts": {k: v for k, v in F.items() if not k.startswith("_")}, "from": SRC,
                   "seed_measured": F["_seed"], "picks_built": F["_picks_built"], "todo": todo}, f, indent=1, ensure_ascii=False)
    text = re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script|head)[^>]*>.*?</\1>", " ", page, flags=re.S))
    words = len(re.findall(r"[A-Za-z0-9][\w'.,%-]*", html.unescape(text)))
    print(f"method/index.html {len(page) / 1e3:.0f} kB, about {words} words, {sum(1 for k in F if not k.startswith('_'))} facts, "
          f"seed stability {'measured' if F['_seed'] else 'not measured yet'}, {len(todo)} choices left to Peter")
    if "--public" in sys.argv and todo:
        raise SystemExit(f"--public: {len(todo)} choices only Peter makes are still open: {todo}")


if __name__ == "__main__":
    main()
