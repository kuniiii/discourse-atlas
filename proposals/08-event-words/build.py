#!/usr/bin/env python3
"""Every Event in Words (proposal 08): which title words each event used more than the other events of its kind.

Reads   data/derived/items.json      titles, dates, sources, links, bylines (speaker parse)
        data/derived/terms.json      only to cross-check the number of titled items per lens
        data/derived/profile.json    only to cross-check the number of multi-talk recordings
        data/talks.jsonl, research.jsonl, news.jsonl   only to cross-check item counts per source
Writes  proposals/08-event-words/data.json

Every number the page shows is computed here or in the page's script from what is written here.

Method
- Events. Talks: one AI Engineer conference (its online stream folded in). Research: one venue in one year
  (CHI 2025, CHI 2026, ...), plus arXiv cs.HC (the last 120 days). News: one month (September starts 31 Aug 2026).
- Text: titles only, as in scripts/build_terms.py (talk titles without the speaker tail and event names, HN titles
  without points, newsletter titles without their own name). Left out: Bluesky posts (no title), untitled talks,
  the 20 multi-talk recordings (their titles list tracks or companies), and arXiv preprints whose title is also a
  venue paper (counted once, as the venue paper).
- Terms: words, and runs of two or three words that sit next to each other in a title (no stop word between).
  The token pattern, lower-casing and stop list are imported from scripts/build_terms.py; plurals fold onto the
  singular and genre words are marked with the rules of proposal 01 (imported from its build.py), so the two
  pages count the same way. A term counts once per title.
- Distinctive: weighted log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi and Quinn 2008), the
  log_odds function of build_terms.py. Each event against the other events of its lens; prior = 0.1 x that lens's
  counts. A term stands out when z >= 1.96 and at least 3 of the event's titles use it.
- A shorter term is dropped when a longer standing-out term of the same event contains it and covers at least two
  thirds of its titles ("forward" and "forward deployed" go into "forward deployed engineering").
- Names (talks only): words that name a company or a speaker rather than a topic move to a names line. A word is a
  name when the byline parse finds it as an organisation at least as often as titles use it (and at least 3
  times), or when it sits in the byline tail (after the last dash) in at least half the talk titles that hold it.
- Chance: event labels are shuffled within each lens (sizes kept) SHUFFLES times; the same pipeline counts how
  many terms stand out per event. The mean and the CHANCE_PCT (95th) percentile are printed beside each event; an
  event whose count is not above that percentile is marked "could be chance".
- z is written twice per term and event: "z" with 2 decimals (for checks) and "z1", rounded once from the unrounded
  value, which is what the page prints. "s" says whether the term stands out there, so the page never re-derives it.

Run: .venv/bin/python proposals/08-event-words/build.py
"""
import collections
import importlib.util
import json
import pathlib
import re
import sys
from datetime import date
from fractions import Fraction

import numpy as np
from scipy import sparse

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_terms import PRIOR_SCALE, TERMS_STOP, TOKEN_PATTERN, feature_title, load_derived, log_odds, preprocess  # noqa: E402
from common import SEP_RE, norm_space  # noqa: E402

# proposal 01's plural rule (KEEP_S) and genre words, imported so both pages count words the same way
_spec = importlib.util.spec_from_file_location("two_vocabularies_build", ROOT / "proposals/01-two-vocabularies/build.py")
_tv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tv)
KEEP_S = list(_tv.KEEP_S)
GENRE = set(_tv.GENRE_FRAMES) | set(_tv.GENRE_BY_HAND)

STOP = set(TERMS_STOP)
TOKEN = re.compile(TOKEN_PATTERN)
Z_MIN = 1.96            # the usual 95% bar
MIN_TITLES = 3          # a term must be in at least this many of the event's titles
MAX_N = 3               # words, pairs and triples
COVER = 2 / 3           # a longer term replaces a shorter one when it covers this share of its titles
BIG = 5                 # words set large per event
SMALL_EVENT = 30        # under this many titles an event is flagged small (one title moves a share by 3+ points)
SHUFFLES = 200
SEED = 8
CHANCE_PCT = 95         # "could be chance": the real count is no higher than this percentile of the shuffled counts
TOP_BYLINES = 4         # byline organisations shown per talk event
ORG_MIN = 2             # ... each with at least this many talks
NAME_TAIL_SHARE = 0.5
# the page prints the two share thresholds as words; a threshold with no word here stops the build
FRACTION_WORDS = {Fraction(1, 2): "half", Fraction(2, 3): "two thirds"}


def z1(z):
    """z as the page prints it: rounded once, to one decimal, from the unrounded value (no -0.0)."""
    r = round(float(z), 1)
    return 0.0 if r == 0 else r


def z_text(v):
    """The page's EW.zText on a one-decimal value (ASCII minus here; the page prints a true minus sign)."""
    return ("-" if v < 0 else "") + f"{abs(v):.1f}"


def frac_word(x):
    f = Fraction(x).limit_denominator(12)
    assert abs(float(f) - x) < 1e-9 and f in FRACTION_WORDS, (x, f)
    return FRACTION_WORDS[f]

# the multi-talk recordings: same pattern as scripts/profile.py (EVENT_RECORDING; that script runs on import)
EVENT_RECORDING = re.compile(r"\bft\.?\s[^()]*,|^AIE [A-Z]|^AI Engineer (?:Summit 2025|World.s Fair 2025|NYC:)|^WF2026:|\(Day \d\)")
ONLINE_INTO = {"World's Fair 2025 online": "World's Fair 2025", "NYC 2026 online": "NYC 2026",
               "World's Fair 2026 online": "World's Fair 2026"}
LENS_CODE = {"talks": "t", "research": "r", "news": "n"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December"]


def event_key(it):
    if it["lens"] == "talks":
        return "t:" + ONLINE_INTO.get(it["source_label"], it["source_label"])
    if it["lens"] == "news":
        m = it["month"]
        return "n:" + ("2026-09" if m == "2026-08" else m)  # one item on 31 Aug 2026 opens September
    if it["source_label"] == "arXiv":
        return "r:arXiv"
    return f"r:{it['source_label']} {it['date'][:4]}"


def main():
    items, _, _ = load_derived()
    terms_json = json.load(open(ROOT / "data/derived/terms.json"))
    profile = json.load(open(ROOT / "data/derived/profile.json"))

    # ---- cross-check against the source files
    src_counts = {}
    for name, lens in (("talks.jsonl", "talks"), ("research.jsonl", "research"), ("news.jsonl", "news")):
        with open(ROOT / "data" / name) as f:
            src_counts[lens] = sum(1 for line in f if line.strip())
    by_lens = collections.Counter(it["lens"] for it in items)
    assert dict(by_lens) == src_counts, (by_lens, src_counts)
    assert src_counts == {"talks": 1359, "research": 2591, "news": 957}, src_counts

    # ---- which items count, and why the rest do not
    venue_titles = {it["clean_title"].strip().lower() for it in items
                    if it["lens"] == "research" and it["source_kind"] == "venue paper"}
    left = collections.Counter()
    left_at = collections.defaultdict(collections.Counter)   # event key -> why its items were left out
    used = []
    for it in items:
        why = None
        if it["title_from_text"]:
            why = "bluesky_without_title"
        elif not feature_title(it).strip():
            why = "talks_without_title" if it["lens"] == "talks" else "other_without_title"
        elif it["lens"] == "talks" and EVENT_RECORDING.search(norm_space(it["title"])):
            why = "recordings"
        elif it["source_label"] == "arXiv" and it["clean_title"].strip().lower() in venue_titles:
            why = "arxiv_also_venue"
        if why:
            left[why] += 1
            left_at[event_key(it)][why] += 1
            continue
        used.append(it)
    titled = {lens: sum(1 for it in items if it["lens"] == lens and not it["title_from_text"] and feature_title(it).strip())
              for lens in LENS_CODE}
    assert titled == terms_json["n_docs"], (titled, terms_json["n_docs"])
    assert left["recordings"] == profile["text"]["talk_titles"]["patterns"]["event recording (keynote block or day stream)"]
    assert left["arxiv_also_venue"] == 38, left
    assert left["other_without_title"] == 0
    n_lens = collections.Counter(it["lens"] for it in used)
    assert n_lens["talks"] == titled["talks"] - left["recordings"]
    assert n_lens["research"] == titled["research"] - left["arxiv_also_venue"]
    assert n_lens["news"] == titled["news"]

    # ---- tokens; plurals fold onto a singular that occurs (proposal 01's rule)
    tok = {}
    raw = collections.Counter()
    for it in used:
        t = preprocess(feature_title(it))
        tk = [(m.group(0), m.start(), m.end()) for m in TOKEN.finditer(t)]
        tok[it["id"]] = (t, tk)
        raw.update(w for w, _, _ in tk if w not in STOP)

    def fold(w):
        if w in KEEP_S or w.endswith(("ss", "us", "is", "ics")):
            return w
        if len(w) > 4 and w.endswith("ies") and w[:-3] + "y" in raw:
            return w[:-3] + "y"
        if len(w) > 3 and w.endswith("s"):
            if w[:-1] in raw:
                return w[:-1]
            if w.endswith("es") and w[:-2] in raw:
                return w[:-2]
        return w

    # ---- terms per title: runs of adjacent content words (only white space between), n = 1..MAX_N
    vocab, vid, ttoks = [], {}, []
    forms = collections.defaultdict(collections.Counter)

    def term_id(key):
        if key not in vid:
            vid[key] = len(vocab)
            vocab.append(" ".join(key))
            ttoks.append(key)
        return vid[key]

    terms_of = {}
    for it in used:
        t, tk = tok[it["id"]]
        found = set()
        run = []  # [(folded, surface, end)]
        for w, a, b in tk:
            f = fold(w)
            if w in STOP or f in STOP:
                run = []
                continue
            if run and re.fullmatch(r"\s+", t[run[-1][2]:a] or "x"):
                run.append((f, w, b))
            else:
                run = [(f, w, b)]
            for n in range(1, MAX_N + 1):
                if len(run) >= n:
                    part = run[-n:]
                    j = term_id(tuple(p[0] for p in part))
                    if j not in found:
                        forms[j][" ".join(p[1] for p in part)] += 1
                    found.add(j)
        terms_of[it["id"]] = found
    V = len(vocab)

    # ---- events
    ev_items = collections.defaultdict(list)
    for it in used:
        ev_items[event_key(it)].append(it)

    def ev_sort(k):
        its = ev_items[k]
        ds = sorted(it["date"] for it in its)
        return (k[0] != "t", k[0] != "r", ds[len(ds) // 2], k)

    ev_keys = sorted(ev_items, key=ev_sort)
    lens_of_key = {"t": "talks", "r": "research", "n": "news"}

    # ---- names (talks): byline organisations and byline tails
    org_df, title_df, tail_hits, tok_hits = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for it in items:
        if it["lens"] == "talks" and it["org"]:
            org_df.update({fold(m.group(0)) for m in TOKEN.finditer(preprocess(it["org"]))})
    for it in used:
        if it["lens"] != "talks":
            continue
        title_df.update(vocab[j] for j in terms_of[it["id"]] if len(ttoks[j]) == 1)
        rt = preprocess(norm_space(it["title"]))
        seps = list(SEP_RE.finditer(rt))
        tail_start = seps[-1].end() if seps else len(rt)
        seen_all, seen_tail = set(), set()
        for m in TOKEN.finditer(rt):
            f = fold(m.group(0))
            seen_all.add(f)
            if m.start() >= tail_start:
                seen_tail.add(f)
        seen_head = set()
        for m in TOKEN.finditer(rt[:tail_start]):
            seen_head.add(fold(m.group(0)))
        tok_hits.update(seen_all)
        tail_hits.update(seen_tail - seen_head)

    def is_name_word(w):
        if org_df[w] >= 3 and org_df[w] >= title_df[w]:
            return True
        return tok_hits[w] >= 2 and tail_hits[w] / tok_hits[w] >= NAME_TAIL_SHARE

    def is_name(j):
        return all(is_name_word(w) for w in ttoks[j])

    def is_genre(j):
        return all(w in GENRE for w in ttoks[j])

    # ---- per lens: counts, z, standing-out terms, chance
    rng = np.random.default_rng(SEED)
    lens_rows = {}
    out_events = []
    C_all, Z_all, tot_all = {}, {}, {}

    def contains(longer, shorter):
        L, S = ttoks[longer], ttoks[shorter]
        return len(L) > len(S) and any(L[i:i + len(S)] == S for i in range(len(L) - len(S) + 1))

    def stand_out(C, tot):
        """Per event row of C: the standing-out terms after the longer-term rule, sorted by z."""
        prior = PRIOR_SCALE * tot
        res, zs = [], []
        for e in range(C.shape[0]):
            yi = C[e]
            _, z = log_odds(yi, tot - yi, prior)
            zs.append(z)
            P = np.where((yi >= MIN_TITLES) & (z >= Z_MIN))[0].tolist()
            keep = [j for j in P if not any(contains(u, j) and yi[u] >= COVER * yi[j] for u in P)]
            keep.sort(key=lambda j: (-z[j], -yi[j], vocab[j]))
            res.append(keep)
        return res, np.vstack(zs)

    for code, lens in lens_of_key.items():
        keys = [k for k in ev_keys if k.startswith(code + ":")]
        rows = [it for k in keys for it in ev_items[k]]
        ev_of_row = np.array([keys.index(event_key(it)) for it in rows])
        data_r, data_c = [], []
        for r, it in enumerate(rows):
            for j in terms_of[it["id"]]:
                data_r.append(r)
                data_c.append(j)
        X = sparse.csr_matrix((np.ones(len(data_r)), (data_r, data_c)), shape=(len(rows), V))
        E = sparse.csr_matrix((np.ones(len(rows)), (np.arange(len(rows)), ev_of_row)), shape=(len(rows), len(keys)))
        C = np.asarray((E.T @ X).todense())
        tot = C.sum(axis=0)
        lists, Z = stand_out(C, tot)
        # chance: shuffle the event labels, keep sizes, run the same pipeline
        null = np.zeros((SHUFFLES, len(keys)))
        for s in range(SHUFFLES):
            perm = rng.permutation(ev_of_row)
            Ep = sparse.csr_matrix((np.ones(len(rows)), (np.arange(len(rows)), perm)), shape=(len(rows), len(keys)))
            Cp = np.asarray((Ep.T @ X).todense())
            lp, _ = stand_out(Cp, tot)
            null[s] = [len(x) for x in lp]
        lens_rows[lens] = {"keys": keys, "rows": rows, "C": C, "Z": Z, "lists": lists, "null": null}
        C_all[lens], Z_all[lens], tot_all[lens] = C, Z, tot

    # ---- byline organisations per talk event
    def orgs_of(it):
        return [o.strip() for o in (it["org"] or "").split(" / ") if o.strip()]

    org_count = {k: collections.Counter() for k in lens_rows["talks"]["keys"]}
    for it in lens_rows["talks"]["rows"]:
        org_count[event_key(it)].update(set(orgs_of(it)))

    # ---- assemble events, the terms they show, and the items those terms open
    shown_terms = {}   # (lens, j) -> index in terms_out
    terms_out = []
    item_index = {}
    items_out = []

    def sort_items(its, lens):
        def key(it):
            if lens == "talks":
                return (it["views"] is None, -(it["views"] or 0), it["id"])
            if lens == "research":
                if it["source_kind"] == "venue paper":
                    return (0, it["cites"] is None, -(it["cites"] or 0), it["date"], it["id"])
                return (1, "".join(chr(255 - ord(c)) for c in it["date"]), it["id"])
            if it["hn_points"] is not None:
                return (0, -it["hn_points"], it["id"])
            return (1, "".join(chr(255 - ord(c)) for c in it["date"]), it["id"])
        return sorted(its, key=key)

    def item_idx(it):
        if it["id"] not in item_index:
            item_index[it["id"]] = len(items_out)
            sig = it["views"] if it["lens"] == "talks" else it["cites"] if it["lens"] == "research" else it["hn_points"]
            items_out.append([it["id"], LENS_CODE[it["lens"]], it["clean_title"], it["url"], it["date"], it["source_label"], sig,
                              event_key(it)])  # the key becomes the event's index below
        return item_index[it["id"]]

    def add_term(lens, j):
        if (lens, j) in shown_terms:
            return shown_terms[(lens, j)]
        L = lens_rows[lens]
        rows = sort_items([it for it in L["rows"] if j in terms_of[it["id"]]], lens)
        counts = [int(c) for c in L["C"][:, j]]
        assert sum(counts) == len(rows), (vocab[j], counts, len(rows))
        fs = forms[j]
        label = sorted(fs, key=lambda f: (-fs[f], len(f), f))[0]
        # the tokens drop a possessive 's ("OpenAI's agents" counts as "openai agents"): add the form the title
        # really has, so the page can mark it in context
        extra = set()
        for f in [f for f in fs if " " in f]:
            rx = re.compile(r"(?<![\w])" + r"(?:['’]s)?\s+".join(map(re.escape, f.split())) + r"(?![\w])", re.I)
            for it in rows:
                for m in rx.finditer(it["clean_title"]):
                    if "'" in m.group(0) or "’" in m.group(0):
                        extra.add(m.group(0).lower())
        zs = [float(z) for z in L["Z"][:, j]]
        # the page prints z1 (rounded once) and reads "stands out there" from s; z keeps 2 decimals for checks
        for z in zs:
            want = f"{z:.1f}"
            assert z_text(z1(z)) == ("0.0" if want == "-0.0" else want), (vocab[j], z)
        terms_out.append({
            "kind": "w", "lens": LENS_CODE[lens], "key": vocab[j], "label": label, "forms": sorted(set(fs) | extra),
            "genre": is_genre(j), "name": lens == "talks" and is_name(j),
            "c": counts, "z": [round(z, 2) for z in zs], "z1": [z1(z) for z in zs],
            "s": [int(c >= MIN_TITLES and z >= Z_MIN) for c, z in zip(counts, zs)],
            "post": [item_idx(it) for it in rows]})
        shown_terms[(lens, j)] = len(terms_out) - 1
        return shown_terms[(lens, j)]

    org_terms = {}

    def add_org(o):
        if o in org_terms:
            return org_terms[o]
        L = lens_rows["talks"]
        rows = sort_items([it for it in L["rows"] if o in orgs_of(it)], "talks")
        counts = [org_count[k][o] for k in L["keys"]]
        assert sum(counts) == len(rows), (o, counts, len(rows))
        terms_out.append({"kind": "o", "lens": "t", "key": o, "label": o, "forms": [], "genre": False, "name": False,
                          "c": counts, "z": None, "z1": None, "s": None, "post": [item_idx(it) for it in rows]})
        org_terms[o] = len(terms_out) - 1
        return org_terms[o]

    def fmt_day(d):
        y, m, *rest = d.split("-")
        return (f"{int(rest[0])} " if rest else "") + MONTHS[int(m) - 1] + " " + y

    def fmt_range(a, b):
        """'Jun 2025', '13 Apr 2026', '4 to 5 Jul 2025', '10 Jan to 16 Oct 2025', '2 Aug to 27 Nov 2026'"""
        if a == b:
            return fmt_day(a)
        if a[:4] != b[:4]:
            return f"{fmt_day(a)} to {fmt_day(b)}"
        if a[:7] == b[:7] and len(a) == 10:
            return f"{int(a[8:])} to {fmt_day(b)}"
        return f"{fmt_day(a)[:-5]} to {fmt_day(b)}"

    ev_ge = {}
    for lens, L in lens_rows.items():
        for e, k in enumerate(L["keys"]):
            its = ev_items[k]
            ds = sorted(it["date"] for it in its)
            mid = ds[(len(ds) - 1) // 2][:7]   # the median item's month anchors the event on the spine
            kept = L["lists"][e]
            words = [j for j in kept if not (lens == "talks" and is_name(j))]
            names = [j for j in kept if lens == "talks" and is_name(j)]
            words.sort(key=lambda j: (is_genre(j), -L["Z"][e, j], -L["C"][e, j], vocab[j]))   # genre words last
            n_big = sum(1 for j in words[:BIG] if not is_genre(j))
            label = k.split(":", 1)[1]
            ev = {"k": k, "lens": LENS_CODE[lens], "n": len(its), "d0": ds[0], "d1": ds[-1], "month": mid,
                  "dates": len(set(ds)),
                  "words": [[add_term(lens, j), int(L["C"][e, j]), round(float(L["Z"][e, j]), 2)] for j in words],
                  "big": n_big,
                  "names": [[add_term(lens, j), int(L["C"][e, j]), round(float(L["Z"][e, j]), 2)] for j in names],
                  "stand_out": len(kept),
                  "chance": round(float(L["null"][:, e].mean()), 2),
                  "chance_hi": int(np.percentile(L["null"][:, e], CHANCE_PCT))}
            # at chance: the real count is no higher than the count that 95 of 100 shuffles stay at or under
            ev["at_chance"] = ev["stand_out"] <= ev["chance_hi"]
            # the share of shuffles that give as many terms or more (printed in notes, not on the page)
            ev_ge[k] = float((L["null"][:, e] >= ev["stand_out"]).mean())
            # every title of the event, in list order (the event name opens them)
            ev["post"] = [item_idx(it) for it in sort_items(its, lens)]
            if len(ds[0]) == 10:
                ev["days"] = (date.fromisoformat(ds[-1]) - date.fromisoformat(ds[0])).days + 1   # first and last day count
            if lens == "talks":
                ev["name"] = "AI Engineer " + label.replace(" online", "")
                ev["short"] = label.replace(" online", "")
                ev["online_only"] = label.endswith(" online")
                ev["online_merged"] = sum(1 for it in its if it["source_label"].endswith(" online")) if not ev["online_only"] else 0
                src_all = [it for it in items if it["lens"] == "talks" and ONLINE_INTO.get(it["source_label"], it["source_label"]) == label]
                ev["n_source"] = len(src_all)
                ev["bylines"] = sum(1 for it in its if orgs_of(it))
                top = sorted(((c, o) for o, c in org_count[k].items() if c >= ORG_MIN), key=lambda x: (-x[0], x[1]))[:TOP_BYLINES]
                ev["orgs"] = [[add_org(o), c] for c, o in top]
            elif lens == "research":
                ev["name"] = "arXiv cs.HC" if label == "arXiv" else label
                ev["short"] = ev["name"]
                ev["venue"] = "arXiv" if label == "arXiv" else label.rsplit(" ", 1)[0]
                ev["n_source"] = sum(1 for it in items if it["lens"] == "research" and event_key(it) == k)
            else:
                y, m = label.split("-")
                ev["name"] = f"News, {MONTH_LONG[int(m) - 1]} {y}"
                ev["short"] = MONTH_LONG[int(m) - 1]
                ev["n_source"] = sum(1 for it in items if it["lens"] == "news" and event_key(it) == k)
                ev["bluesky"] = sum(1 for it in items if it["lens"] == "news" and it["title_from_text"] and event_key(it) == k)
                ev["hn"] = sum(1 for it in its if it["source_kind"] == "Hacker News")
            ev["range"] = fmt_range(ds[0], ds[-1])
            # why the source holds more items than the event counts: the page says it beside the count
            ev["left"] = dict(left_at.get(k, {}))
            assert ev["n"] + sum(ev["left"].values()) == ev["n_source"], (k, ev["n"], ev["left"], ev["n_source"])
            out_events.append(ev)

    ev_index = {ev["k"]: i for i, ev in enumerate(out_events)}
    for row in items_out:
        row[7] = ev_index[row[7]]

    # ---- every count the page shows equals the list it opens
    ev_pos = {lens: {k: i for i, k in enumerate(lens_rows[lens]["keys"])} for lens in lens_rows}
    for ev in out_events:
        e = ev_pos[lens_of_key[ev["k"][0]]][ev["k"]]
        for ti, c, _ in ev["words"] + ev["names"]:
            assert terms_out[ti]["c"][e] == c
        for ti, c in ev.get("orgs", []):
            assert terms_out[ti]["c"][e] == c
        # the event's own list holds each of its titles once
        assert len(ev["post"]) == len(set(ev["post"])) == ev["n"], ev["k"]
        assert {items_out[p][0] for p in ev["post"]} == {it["id"] for it in ev_items[ev["k"]]}, ev["k"]
    # each term's postings, split by event, give exactly its per-event counts (the page filters postings by event)
    id_event = {it["id"]: event_key(it) for it in used}
    for T in terms_out:
        lens = lens_of_key[T["lens"]]
        keys = lens_rows[lens]["keys"]
        got = collections.Counter(id_event[items_out[p][0]] for p in T["post"])
        assert [got[k] for k in keys] == T["c"], (T["key"], T["c"], got)
        assert all(out_events[items_out[p][7]]["k"] == id_event[items_out[p][0]] for p in T["post"])

    # ---- default selection: the talk word set large in the most conferences, then the larger summed z
    big_in = collections.defaultdict(list)
    for ev in out_events:
        if ev["lens"] != "t":
            continue
        for ti, c, z in ev["words"][:ev["big"]]:
            big_in[ti].append((z, ev["k"]))
    d_term = max(big_in, key=lambda t: (len(big_in[t]), sum(z for z, _ in big_in[t]), terms_out[t]["key"]))
    d_event = max(big_in[d_term])[1]

    # ---- the judges' check words: printed, not asserted (the page shows whatever the method finds)
    def words_of(k):
        ev = next(e for e in out_events if e["k"] == k)
        return [terms_out[t]["key"] for t, _, _ in ev["words"]]
    print("check  WF 2025:", words_of("t:World's Fair 2025")[:8])
    print("check  WF 2026:", words_of("t:World's Fair 2026")[:8])
    print("check  CHI 2026:", words_of("r:CHI 2026")[:8])

    name_words = sorted({w for T in terms_out if T["kind"] == "w" and T["name"] for w in T["key"].split()})
    near_miss = {}
    for k_ev, word in (("t:World's Fair 2026", "skill"),):
        L = lens_rows["talks"]
        e = L["keys"].index(k_ev)
        j = vid.get((word,))
        if j is not None:
            near_miss[word] = {"event": k_ev, "c": int(L["C"][e, j]), "z": round(float(L["Z"][e, j]), 2),
                               "z1": z1(L["Z"][e, j])}

    # the chance flag against the plain reading "at least 5 in 100 shuffles give as many terms or more"
    flips = [k for k, ge in ev_ge.items()
             if (ge >= (100 - CHANCE_PCT) / 100) != next(e for e in out_events if e["k"] == k)["at_chance"]]
    print("shuffles giving as many or more (per 100):", {k: round(100 * ge, 1) for k, ge in ev_ge.items()})
    # the foot states the rule in that plain form; it must give the same flags as the percentile rule
    assert not flips, f"'could be chance' reads differently as 'at least {100 - CHANCE_PCT} in 100 shuffles' for {flips}"

    lens_out = {}
    for lens, L in lens_rows.items():
        evs = [e for e in out_events if e["lens"] == LENS_CODE[lens]]
        lens_out[LENS_CODE[lens]] = {"n": len(L["rows"]), "events": len(evs),
                                     "terms_tested": int((L["C"].sum(axis=0) > 0).sum())}

    out = {
        "what": "Every Event in Words: per event, the title words it used more than the other events of its kind.",
        "script": "proposals/08-event-words/build.py",
        "meta": {
            "z_min": Z_MIN, "min_titles": MIN_TITLES, "max_n": MAX_N, "cover": round(COVER, 4), "big": BIG,
            "small_event": SMALL_EVENT, "shuffles": SHUFFLES, "seed": SEED, "prior_scale": PRIOR_SCALE,
            "chance_pct": CHANCE_PCT, "top_bylines": TOP_BYLINES, "org_min": ORG_MIN, "name_tail_share": NAME_TAIL_SHARE,
            "cover_words": frac_word(COVER), "name_tail_words": frac_word(NAME_TAIL_SHARE),
            "stop_size": len(TERMS_STOP), "genre": sorted(GENRE), "keep_s": KEEP_S,
            "left": dict(left), "titled": titled, "source": src_counts,
            "name_words": name_words, "near_miss": near_miss,
            "default": {"term": d_term, "event": d_event},
            "n_items": len(items_out), "n_terms": len(terms_out),
        },
        "lenses": lens_out,
        "events": out_events,
        "terms": terms_out,
        "items": items_out,
    }
    path = HERE / "data.json"
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    size = path.stat().st_size

    for ev in out_events:
        ws = ", ".join(f"{terms_out[t]['label']}({c},{z})" for t, c, z in ev["words"][:7])
        nm = ", ".join(terms_out[t]["label"] for t, _, _ in ev["names"])
        print(f"{ev['k']:24} {ev['month']} n={ev['n']:4} out={ev['stand_out']:3} chance={ev['chance']:5} hi={ev['chance_hi']:2} big={ev['big']} | {ws}" + (f" | names: {nm}" if nm else ""))
    print("left out", dict(left), "per lens", {k: v["n"] for k, v in lens_out.items()})
    print("name words", name_words)
    print("default", terms_out[d_term]["label"], d_event, "near miss", near_miss)
    print(f"terms {len(terms_out)}, items {len(items_out)}, vocabulary {V}; data.json {size / 1e6:.2f} MB")
    assert size < 2.5e6, "data.json must stay under 2.5 MB"


if __name__ == "__main__":
    main()
