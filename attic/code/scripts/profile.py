#!/usr/bin/env python3
"""Profile the AI canon atlas data by code.

Reads   data/talks.jsonl, data/research.jsonl, data/news.jsonl,
        data/themes-*.json, data/currents.json, data/sorted-2026-11-30.json
Writes  data/derived/profile.json   (all numbers)
        research/data-profile.md    (the same numbers, rendered for designers)

Standard library only. Run from anywhere:
    python3 scripts/profile.py
Every number in the Markdown file is taken from the profile dict built here.
"""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import math
import random
import re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT_JSON = DATA / "derived" / "profile.json"
OUT_MD = ROOT / "research" / "data-profile.md"

LENSES = ["talks", "research", "news"]
LENS_NAME = {"talks": "industry-talk", "research": "research", "news": "industry-news"}
PREFIX = {"T": "talks", "R": "research", "N": "news"}
PERIODS = ["2025-H1", "2025-H2", "2026-H1", "2026-H2"]
SMALL_N = 30  # below this a share has a wide interval; flag it

# ----------------------------------------------------------------- helpers


def read_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def half(date: str) -> str:
    y, m = date[:4], int(date[5:7])
    return f"{y}-H{1 if m <= 6 else 2}"


def month_range(a: str, b: str) -> list[str]:
    y, m = int(a[:4]), int(a[5:7])
    out = []
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def quantiles(values: list[float], ps=(0, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 1)) -> dict:
    v = sorted(values)
    if not v:
        return {}
    out = {}
    for p in ps:
        k = (len(v) - 1) * p
        lo, hi = math.floor(k), math.ceil(k)
        q = v[lo] + (v[hi] - v[lo]) * (k - lo)
        out[f"p{int(round(p * 100))}"] = round(q, 1)
    return out


def gini(values: list[float]) -> float:
    v = sorted(values)
    n = len(v)
    s = sum(v)
    if n == 0 or s == 0:
        return 0.0
    cum = sum((i + 1) * x for i, x in enumerate(v))
    return round((2 * cum) / (n * s) - (n + 1) / n, 3)


def top_share(values: list[float], frac: float) -> float:
    v = sorted(values, reverse=True)
    k = max(1, int(round(len(v) * frac)))
    s = sum(v)
    return round(sum(v[:k]) / s, 3) if s else 0.0


def dist(values: list[float]) -> dict:
    return {
        "n": len(values),
        "sum": int(sum(values)),
        "mean": round(sum(values) / len(values), 1) if values else None,
        "quantiles": quantiles(values),
        "gini": gini(values),
        "top1pct_share_of_total": top_share(values, 0.01),
        "top10pct_share_of_total": top_share(values, 0.10),
    }


def wilson(k: int, n: int, z: float = 1.96) -> list[float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 4), round(min(1, c + h), 4)]


def share(k: int, n: int) -> dict:
    return {"k": k, "n": n, "share": round(k / n, 4) if n else None, "ci95": wilson(k, n), "small_n": n < SMALL_N}


def two_prop(k1: int, n1: int, k2: int, n2: int) -> dict:
    """Share in year A vs year B with a two-proportion z score. |z| >= 2 counts as a change beyond noise."""
    p1, p2 = (k1 / n1 if n1 else 0), (k2 / n2 if n2 else 0)
    pp = (k1 + k2) / (n1 + n2) if (n1 + n2) else 0
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)) if n1 and n2 and 0 < pp < 1 else 0
    z = (p2 - p1) / se if se else 0.0
    return {"a": {"k": k1, "n": n1, "share": round(p1, 4)}, "b": {"k": k2, "n": n2, "share": round(p2, 4)},
            "change_pts": round((p2 - p1) * 100, 1), "z": round(z, 2),
            "verdict": "up" if z >= 2 else ("down" if z <= -2 else "flat (within noise)")}


def norm_space(s: str) -> str:
    return re.sub(r"[\s   ]+", " ", s or "").strip()


# ----------------------------------------------------------------- load

items = {
    "talks": read_jsonl(DATA / "talks.jsonl"),
    "research": read_jsonl(DATA / "research.jsonl"),
    "news": read_jsonl(DATA / "news.jsonl"),
}
by_id = {r["id"]: r for lens in LENSES for r in items[lens]}
themes = {lens: json.loads((DATA / f"themes-{lens}.json").read_text()) for lens in LENSES}
currents_doc = json.loads((DATA / "currents.json").read_text())
currents = currents_doc["currents"]
sorted_week = json.loads((DATA / "sorted-2026-11-30.json").read_text())

HN_POINTS = re.compile(r"\s*\((\d+) points?\)\s*$")


def news_family(source: str) -> str:
    if source == "Hacker News":
        return "Hacker News"
    if source.startswith("Bluesky"):
        return "Bluesky"
    return "Newsletter"


def research_kind(source: str) -> str:
    return "arXiv" if source.startswith("arXiv") else "venue"


VENUE_SHORT = {
    "CHI Conference on Human Factors in Computing Systems": "CHI",
    "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
    "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
    "Designing Interactive Systems Conference": "DIS",
    "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
    "Creativity and Cognition": "C&C",
    "arXiv cs.HC": "arXiv cs.HC",
}


def short_source(lens: str, source: str) -> str:
    if lens == "research":
        return VENUE_SHORT.get(source, source)
    return source


def group_of(lens: str, r: dict) -> str:
    """The coarse source group used for mix checks."""
    if lens == "research":
        return research_kind(r["source"])
    if lens == "news":
        return news_family(r["source"])
    return r["source"]


P: dict = {}  # the profile

P["meta"] = {
    "generated": dt.datetime.now().isoformat(timespec="seconds"),
    "script": "scripts/profile.py",
    "inputs": {
        p.name: {"sha256_16": sha256(p), "bytes": p.stat().st_size}
        for p in sorted(DATA.glob("*.json*"))
    },
    "conventions": {
        "half_year": "H1 = January to June, H2 = July to December, from each item's date",
        "talk_dates": "month only (YYYY-MM), the conference month",
        "research_dates": "publication date from OpenAlex or arXiv; venue papers share a few proceedings dates",
        "quantiles": "linear interpolation; p0 = min, p100 = max",
        "ci95": "Wilson score interval for a share",
        "small_n": f"denominator under {SMALL_N}",
    },
}

# ----------------------------------------------------------------- 0. integrity

integ: dict = {}
for lens in LENSES:
    rows = items[lens]
    ids = [r["id"] for r in rows]
    urls = [r["url"] for r in rows]
    titles = [norm_space(r["title"]).lower() for r in rows]
    tc = collections.Counter(t for t in titles if t)
    integ[lens] = {
        "items": len(rows),
        "unique_ids": len(set(ids)),
        "unique_urls": len(set(urls)),
        "lens_values": dict(collections.Counter(r["lens"] for r in rows)),
        "empty_titles": sum(1 for t in titles if not t),
        "empty_text": sum(1 for r in rows if not norm_space(r.get("text", ""))),
        "repeated_nonempty_titles": sum(v - 1 for v in tc.values() if v > 1),
        "date_lengths": dict(collections.Counter(len(r["date"]) for r in rows)),
    }

# Research titles that appear twice: same paper as arXiv preprint and venue paper?
rt = collections.defaultdict(list)
for r in items["research"]:
    t = norm_space(r["title"]).lower()
    if t:
        rt[t].append(r)
dups = [v for v in rt.values() if len(v) > 1]
dup_pairs_kinds = collections.Counter(
    " + ".join(sorted(short_source("research", r["source"]) for r in v)) for v in dups
)
research_theme_of = {}
for th in themes["research"]["themes"]:
    for i in th["ids"]:
        research_theme_of[i] = th.get("key", "research:other")
same_theme = sum(1 for v in dups if len({research_theme_of.get(r["id"]) for r in v}) == 1)
integ["research_duplicate_titles"] = {
    "groups": len(dups),
    "extra_items": sum(len(v) - 1 for v in dups),
    "by_source_pair": dict(dup_pairs_kinds.most_common()),
    "groups_put_in_same_theme_by_model": same_theme,
    "examples": [[r["id"] for r in v] for v in dups[:6]],
}
P["integrity"] = integ

# ----------------------------------------------------------------- 1. sizes and time

sizes: dict = {"per_lens": {}, "per_source": {}, "per_group": {}}
time: dict = {"per_month": {}, "per_half": {}, "per_month_by_source": {}, "per_half_by_source": {},
              "zero_months": {}, "date_range": {}, "date_range_by_source": {}}
ALL_MONTHS = month_range("2025-01", "2026-11")
for lens in LENSES:
    rows = items[lens]
    sizes["per_lens"][lens] = len(rows)
    sc = collections.Counter(short_source(lens, r["source"]) for r in rows)
    sizes["per_source"][lens] = dict(sc.most_common())
    gc = collections.Counter(group_of(lens, r) for r in rows)
    sizes["per_group"][lens] = dict(gc.most_common())
    dates = sorted(r["date"] for r in rows)
    time["date_range"][lens] = [dates[0], dates[-1]]
    mc = collections.Counter(r["date"][:7] for r in rows)
    lens_months = month_range(dates[0][:7], dates[-1][:7])
    time["per_month"][lens] = {m: mc.get(m, 0) for m in ALL_MONTHS}
    time["zero_months"][lens] = {
        "inside_own_range": [m for m in lens_months if mc.get(m, 0) == 0],
        "months_in_range": len(lens_months),
        "months_with_items": sum(1 for m in lens_months if mc.get(m, 0)),
    }
    hc = collections.Counter(half(r["date"]) for r in rows)
    time["per_half"][lens] = {p: hc.get(p, 0) for p in PERIODS}
    bys = collections.defaultdict(list)
    for r in rows:
        bys[short_source(lens, r["source"])].append(r["date"])
    time["date_range_by_source"][lens] = {
        s: {"n": len(v), "first": min(v), "last": max(v), "distinct_dates": len(set(v))}
        for s, v in sorted(bys.items(), key=lambda kv: -len(kv[1]))
    }
    # per month and half by source (groups for news; venue for research; conference for talks)
    key = (lambda r: group_of(lens, r)) if lens == "news" else (lambda r: short_source(lens, r["source"]))
    mbs = collections.defaultdict(collections.Counter)
    hbs = collections.defaultdict(collections.Counter)
    for r in rows:
        mbs[key(r)][r["date"][:7]] += 1
        hbs[key(r)][half(r["date"])] += 1
    time["per_month_by_source"][lens] = {s: dict(sorted(c.items())) for s, c in mbs.items()}
    time["per_half_by_source"][lens] = {s: {p: c.get(p, 0) for p in PERIODS} for s, c in hbs.items()}

# Research venue mix per period (what a half-year of "research" actually is)
mix = {}
for p in PERIODS:
    c = collections.Counter(short_source("research", r["source"]) for r in items["research"] if half(r["date"]) == p)
    n = sum(c.values())
    mix[p] = {"n": n, "sources": {s: {"k": k, "share": round(k / n, 3)} for s, k in c.most_common()}}
time["research_source_mix_by_half"] = mix

# News per ISO week by family
wk = collections.defaultdict(collections.Counter)
for r in items["news"]:
    d = dt.date.fromisoformat(r["date"])
    monday = d - dt.timedelta(days=d.weekday())
    wk[monday.isoformat()][news_family(r["source"])] += 1
time["news_per_week"] = {
    w: {"total": sum(c.values()), **{f: c.get(f, 0) for f in ["Hacker News", "Newsletter", "Bluesky"]}}
    for w, c in sorted(wk.items())
}
nd = sorted(r["date"] for r in items["news"])
time["news_window_days"] = (dt.date.fromisoformat(nd[-1]) - dt.date.fromisoformat(nd[0])).days + 1

P["sizes"] = sizes
P["time"] = time
P["denominators"] = {
    "lens_total": sizes["per_lens"],
    "lens_by_half": time["per_half"],
    "note": "A theme or current share in a period = its items in that lens and period / all items of that lens in that period.",
}

# ----------------------------------------------------------------- 2. popularity

pop: dict = {}

# views (talks)
T = items["talks"]
with_views = [r for r in T if isinstance(r.get("views"), (int, float))]
pop["views"] = {
    "present": len(with_views),
    "missing": len(T) - len(with_views),
    "dist": dist([r["views"] for r in with_views]),
    "missing_by_conference": dict(collections.Counter(r["source"] for r in T if r.get("views") is None).most_common()),
    "by_conference": {},
    "top10": [
        {"id": r["id"], "title": norm_space(r["title"]), "views": r["views"], "source": r["source"], "date": r["date"], "url": r["url"]}
        for r in sorted(with_views, key=lambda r: -r["views"])[:10]
    ],
}
bc = collections.defaultdict(list)
for r in T:
    bc[r["source"]].append(r)
for conf, rows in sorted(bc.items(), key=lambda kv: kv[1][0]["date"]):
    v = [r["views"] for r in rows if isinstance(r.get("views"), (int, float))]
    pop["views"]["by_conference"][conf] = {
        "talks": len(rows),
        "with_views": len(v),
        "month": rows[0]["date"],
        "median": quantiles(v, (0.5,)).get("p50") if v else None,
        "p90": quantiles(v, (0.9,)).get("p90") if v else None,
        "max": max(v) if v else None,
    }
pop["views"]["round_numbers"] = {
    "share_divisible_by_100": round(sum(1 for r in with_views if r["views"] % 100 == 0) / len(with_views), 3),
    "note": "YouTube shows rounded counts (e.g. 605K); most values are rounded",
}

# cites (research)
R = items["research"]
with_cites = [r for r in R if isinstance(r.get("cites"), (int, float))]
pop["cites"] = {
    "present": len(with_cites),
    "missing": len(R) - len(with_cites),
    "missing_by_kind": dict(collections.Counter(research_kind(r["source"]) for r in R if r.get("cites") is None)),
    "present_by_kind": dict(collections.Counter(research_kind(r["source"]) for r in with_cites)),
    "zero": sum(1 for r in with_cites if r["cites"] == 0),
    "dist": dist([r["cites"] for r in with_cites]),
    "by_venue_year": {},
    "top10": [
        {"id": r["id"], "title": norm_space(r["title"]), "cites": r["cites"], "source": short_source("research", r["source"]), "date": r["date"], "url": r["url"]}
        for r in sorted(with_cites, key=lambda r: -r["cites"])[:10]
    ],
}
bvy = collections.defaultdict(list)
for r in with_cites:
    bvy[(short_source("research", r["source"]), r["date"][:4])].append(r["cites"])
for (v, y), c in sorted(bvy.items(), key=lambda kv: (kv[0][1], -len(kv[1]))):
    pop["cites"]["by_venue_year"][f"{v} {y}"] = {
        "n": len(c),
        "zero_share": round(sum(1 for x in c if x == 0) / len(c), 3),
        "median": quantiles(c, (0.5,))["p50"],
        "p90": quantiles(c, (0.9,))["p90"],
        "max": max(c),
        "sum": sum(c),
    }
by_year = collections.defaultdict(list)
for r in with_cites:
    by_year[r["date"][:4]].append(r["cites"])
pop["cites"]["by_year"] = {y: {"n": len(c), "median": quantiles(c, (0.5,))["p50"], "share_of_all_cites": round(sum(c) / pop["cites"]["dist"]["sum"], 3)} for y, c in sorted(by_year.items())}

# HN points (news)
N = items["news"]
hn = []
for r in N:
    m = HN_POINTS.search(r["title"] or "")
    if m:
        hn.append((int(m.group(1)), r))
pop["hn_points"] = {
    "hn_items": sum(1 for r in N if r["source"] == "Hacker News"),
    "parsed": len(hn),
    "parsed_outside_hn": sum(1 for _, r in hn if r["source"] != "Hacker News"),
    "dist": dist([p for p, _ in hn]),
    "by_month": {
        m: quantiles([p for p, r in hn if r["date"][:7] == m], (0.5, 0.9)) | {"n": sum(1 for _, r in hn if r["date"][:7] == m)}
        for m in sorted({r["date"][:7] for _, r in hn})
    },
    "top10": [
        {"id": r["id"], "title": HN_POINTS.sub("", r["title"]), "points": p, "date": r["date"], "url": r["url"], "link": r["text"]}
        for p, r in sorted(hn, key=lambda x: -x[0])[:10]
    ],
}
dom = collections.Counter()
for r in N:
    if r["source"] == "Hacker News" and (r["text"] or "").startswith("http"):
        host = urlparse(r["text"]).netloc.lower()
        dom[host[4:] if host.startswith("www.") else host] += 1
pop["hn_points"]["linked_domains_top15"] = dict(dom.most_common(15))
pop["hn_points"]["hn_text_is_url"] = sum(1 for r in N if r["source"] == "Hacker News" and (r["text"] or "").startswith("http"))
P["popularity"] = pop

# ----------------------------------------------------------------- 3. text

text: dict = {}

NAME_TOKEN = re.compile(r"^(?:[A-ZÀ-ɏ][\w'’.\-]*|[A-Z]\.|\([A-Z][\w]*\)|de|van|der|von|da|di|la|le|du|del|bin|al|dos|ten)$")
# (regex, label). Dashes may touch the words ("Factory— Uday"); a hyphen needs spaces ("Real-Time" is not a byline).
SEPS = [(re.compile(r"\s*—\s*"), "em dash"), (re.compile(r"\s*–\s+|\s+–\s*"), "en dash"), (re.compile(r"\s-\s"), "hyphen"), (re.compile(r"\s\|\s"), "bar")]
WITH_OF = re.compile(r"\bwith ([A-Z][\w'’.\-]+(?: [A-Z][\w'’.\-]+){0,3}) (?:of|from) ([A-Z][\w&'’.\- ]+)$")
MULTI = re.compile(r"\s*(?:\s\+\s|\s&\s|\sand\s|\s×\s)\s*")
NAME_PAREN_ORG = re.compile(r"([A-ZÀ-ɏ][\w'’.\-]*(?: [A-Za-zÀ-ɏ][\w'’.\-]*){0,3}) \(([^()]+)\)")
HANDLE = re.compile(r"^@?[a-z][a-z0-9_.\-]{2,20}$")


STOP_NAME = {"the", "of", "and", "for", "to", "in", "with", "on", "is", "made", "your", "you", "we", "our", "my"}


def looks_like_names(s: str, min_tokens: int = 1, max_tokens: int = 5, strict: bool = False) -> bool:
    parts = [p for p in MULTI.split(s) if p]
    if not parts:
        return False
    for p in parts:
        toks = p.split()
        if not min_tokens <= len(toks) <= max_tokens:
            return False
        good = sum(1 for t in toks if NAME_TOKEN.match(t))
        # allow one lower-case surname part ("Mozhgan Kabiri chimeh") when the rest are capitalised
        relaxed = (not strict and len(toks) >= 3 and good == len(toks) - 1 and not NAME_TOKEN.match(toks[-1])
                   and toks[0] != "I" and toks[-1].lower() not in STOP_NAME)
        if good < len(toks) and not relaxed:
            return False
    return True


def paren_orgs(tail: str) -> tuple[str, str] | None:
    """'Jeff Huber (Chroma) + Jason Liu (567)' -> ('Jeff Huber + Jason Liu', 'Chroma + 567')"""
    found = NAME_PAREN_ORG.findall(tail)
    if not found:
        return None
    rest = NAME_PAREN_ORG.sub("", tail)
    if re.sub(r"[\s,+&×]|and", "", rest):
        return None
    if not all(looks_like_names(n) for n, _ in found):
        return None
    return " + ".join(n for n, _ in found), " + ".join(o for _, o in found)


EVENT_RECORDING = re.compile(r"\bft\.?\s[^()]*,|^AIE [A-Z]|^AI Engineer (?:Summit 2025|World.s Fair 2025|NYC:)|^WF2026:|\(Day \d\)")


def parse_talk(title: str) -> dict:
    t = norm_space(title).rstrip(":").strip()
    if not t:
        return {"pattern": "empty"}
    if EVENT_RECORDING.search(t):
        return {"pattern": "event recording (keynote block or day stream)", "title": t}
    for rx, label in SEPS:
        parts = rx.split(t)
        if len(parts) < 2:
            continue
        tail = parts[-1]
        head = re.sub(r"[\s—–\-|]+$", "", t[: len(t) - len(tail)])
        tail = tail.strip().rstrip(",:").strip()
        po = paren_orgs(tail)
        if po:
            return {"pattern": f"{label}: Name (Org)", "title": head, "speakers": po[0], "org": po[1]}
        if "," in tail:
            name, org = [x.strip() for x in tail.split(",", 1)]
            if looks_like_names(name):
                return {"pattern": f"{label}: Name, Org", "title": head, "speakers": name, "org": org or None}
        elif looks_like_names(tail) or HANDLE.match(tail):
            single = len(tail.split()) == 1
            return {"pattern": f"{label}: Name only" + (" (one word: name, handle or org)" if single else ""),
                    "title": head, "speakers": tail, "org": None}
    if ": " in t:
        head, tail = t.rsplit(": ", 1)
        po = paren_orgs(tail)
        if po:
            return {"pattern": "colon: Name (Org)", "title": head, "speakers": po[0], "org": po[1]}
        if "," in tail:
            name, org = [x.strip() for x in tail.split(",", 1)]
            if looks_like_names(name, min_tokens=2, strict=True):
                return {"pattern": "colon: Name, Org", "title": head, "speakers": name, "org": org}
        elif looks_like_names(tail, min_tokens=2, max_tokens=2, strict=True):
            return {"pattern": "colon: Name only", "title": head, "speakers": tail, "org": None}
    m = re.search(r"\s\(([^()]+)\)$", t)
    if m and looks_like_names(m.group(1), min_tokens=2, max_tokens=3):
        return {"pattern": "trailing (Name)", "title": t[: m.start()], "speakers": m.group(1), "org": None}
    m = WITH_OF.search(t)
    if m:
        return {"pattern": "with Name of Org", "title": t[: m.start()].rstrip(" -—:"), "speakers": m.group(1), "org": m.group(2).strip()}
    return {"pattern": "no speaker found", "title": t}


parsed = {r["id"]: parse_talk(r["title"]) for r in T}
pc = collections.Counter(p["pattern"] for p in parsed.values())
nonempty = sum(1 for p in parsed.values() if p["pattern"] != "empty")
with_speaker = sum(1 for p in parsed.values() if p.get("speakers"))
with_org = sum(1 for p in parsed.values() if p.get("org"))
org_counter = collections.Counter()
for p in parsed.values():
    if p.get("org"):
        o = re.sub(r"^(?:.*\bat\s)", "", p["org"]).strip(" .")
        org_counter[o] += 1
spk_counter = collections.Counter()
multi_speaker = 0
for p in parsed.values():
    if p.get("speakers"):
        names = [n.strip() for n in MULTI.split(p["speakers"]) if n.strip()]
        multi_speaker += len(names) > 1
        for n in names:
            spk_counter[n] += 1
by_conf_parse = collections.defaultdict(lambda: [0, 0])
for r in T:
    by_conf_parse[r["source"]][0] += 1
    by_conf_parse[r["source"]][1] += bool(parsed[r["id"]].get("speakers"))
rng = random.Random(7)
sample_ids = rng.sample([r["id"] for r in T if norm_space(r["title"])], 12)
unparsed_ids = [i for i, p in parsed.items() if p["pattern"] == "no speaker found"]
text["talk_titles"] = {
    "items": len(T),
    "empty_titles": pc.get("empty", 0),
    "patterns": dict(pc.most_common()),
    "with_speaker": with_speaker,
    "with_speaker_share_of_nonempty": round(with_speaker / nonempty, 3),
    "with_org": with_org,
    "with_org_share_of_nonempty": round(with_org / nonempty, 3),
    "multi_speaker_titles": multi_speaker,
    "distinct_speakers": len(spk_counter),
    "speakers_with_2plus_talks": sum(1 for v in spk_counter.values() if v >= 2),
    "top_speakers": dict(spk_counter.most_common(12)),
    "distinct_orgs": len(org_counter),
    "top_orgs": dict(org_counter.most_common(25)),
    "parse_rate_by_conference": {c: {"talks": a, "with_speaker": b, "share": round(b / a, 3)} for c, (a, b) in by_conf_parse.items()},
    "title_words": quantiles([len(parsed[r["id"]].get("title", "").split()) for r in T if norm_space(r["title"])], (0, 0.5, 0.9, 1)),
    "sample_parses": [{"id": i, "raw": norm_space(by_id[i]["title"]), **parsed[i]} for i in sample_ids],
    "sample_unparsed": [{"id": i, "raw": norm_space(by_id[i]["title"])} for i in rng.sample(unparsed_ids, min(10, len(unparsed_ids)))],
    "text_field_empty": sum(1 for r in T if not norm_space(r["text"])),
}

abs_len = [len(r["text"]) for r in R if r["text"]]
abs_words = [len(r["text"].split()) for r in R if r["text"]]
cap = max(abs_len)
text["abstracts"] = {
    "with_text": len(abs_len),
    "empty": len(R) - len(abs_len),
    "empty_by_source": dict(collections.Counter(short_source("research", r["source"]) for r in R if not r["text"])),
    "chars": quantiles(abs_len, (0, 0.1, 0.5, 0.9, 1)),
    "words": quantiles(abs_words, (0, 0.1, 0.5, 0.9, 1)),
    "cut_at_chars": cap,
    "at_cut": sum(1 for x in abs_len if x == cap),
    "at_cut_share": round(sum(1 for x in abs_len if x == cap) / len(abs_len), 3),
    "end_with_sentence_mark": sum(1 for r in R if r["text"] and r["text"].rstrip().endswith((".", "?", "!", ")"))),
}

ntl = collections.Counter()
for r in N:
    f = news_family(r["source"])
    t = r["text"] or ""
    if not t.strip():
        kind = "empty"
    elif f == "Hacker News" and t.startswith("http"):
        kind = "linked url"
    elif f == "Hacker News":
        kind = "HN self text"
    elif f == "Bluesky":
        kind = "post text"
    else:
        kind = "newsletter excerpt"
    ntl[(f, kind)] += 1
ncap = max(len(r["text"] or "") for r in N)
text["news_text"] = {
    "kinds": {f"{a} / {b}": c for (a, b), c in ntl.most_common()},
    "chars_by_family": {
        f: quantiles([len(r["text"] or "") for r in N if news_family(r["source"]) == f], (0, 0.5, 0.9, 1))
        for f in ["Hacker News", "Newsletter", "Bluesky"]
    },
    "cut_at_chars": ncap,
    "at_cut": sum(1 for r in N if len(r["text"] or "") == ncap),
    "empty_titles_by_family": dict(collections.Counter(news_family(r["source"]) for r in N if not norm_space(r["title"]))),
    "bluesky_accounts": len({r["source"] for r in N if news_family(r["source"]) == "Bluesky"}),
    "bluesky_circles": dict(collections.Counter(
        (re.search(r"\(([^()]*)\)\s*$", r["source"]) or [None, "?"])[1] for r in N if news_family(r["source"]) == "Bluesky"
    ).most_common()),
}
P["text"] = text

# ----------------------------------------------------------------- 4. themes

def lfl_pool(lens: str, r: dict) -> bool:
    """Items that can be compared year on year: all talks; research venue papers only (same six venues both years)."""
    return lens == "talks" or (lens == "research" and research_kind(r["source"]) == "venue")


LFL_DEN = {
    lens: collections.Counter(r["date"][:4] for r in items[lens] if lfl_pool(lens, r)) for lens in ["talks", "research"]
}


def like_for_like(lens: str, ids: list[str]) -> dict | None:
    if lens not in LFL_DEN:
        return None
    c = collections.Counter(by_id[i]["date"][:4] for i in ids if lfl_pool(lens, by_id[i]))
    return two_prop(c.get("2025", 0), LFL_DEN[lens]["2025"], c.get("2026", 0), LFL_DEN[lens]["2026"])


TH: dict = {}
theme_of: dict[str, str] = {}
theme_meta: dict[str, dict] = {}
for lens in LENSES:
    doc = themes[lens]
    rows = items[lens]
    lens_half = time["per_half"][lens]
    ids_seen = collections.Counter(i for th in doc["themes"] for i in th["ids"])
    all_ids = {r["id"] for r in rows}
    unassigned = sorted(all_ids - set(ids_seen), key=lambda s: int(s[1:]))
    out_themes = []
    for idx, th in enumerate(doc["themes"]):
        key = th.get("key") or f"{lens}:other"
        for i in th["ids"]:
            theme_of[i] = key
        trows = [by_id[i] for i in th["ids"] if i in by_id]
        hc = collections.Counter(half(r["date"]) for r in trows)
        computed_bp = {p: hc.get(p, 0) for p in PERIODS}
        file_bp = {p: th["by_period"].get(p, 0) for p in PERIODS}
        gmix = collections.Counter(group_of(lens, r) for r in trows)
        entry = {
            "key": key,
            "has_key_in_file": "key" in th,
            "index": idx,
            "name": th["name"],
            "count": len(trows),
            "count_in_file": th["count"],
            "share_of_lens": round(len(trows) / len(rows), 4),
            "by_period": computed_bp,
            "by_period_matches_file": computed_bp == file_bp,
            "share_by_period": {p: share(computed_bp[p], lens_half[p]) for p in PERIODS if lens_half[p]},
            "source_mix": dict(gmix.most_common()),
        }
        entry["like_for_like_2025_vs_2026"] = like_for_like(lens, [r["id"] for r in trows])
        if lens == "research":
            a = gmix.get("arXiv", 0)
            entry["arxiv_share"] = round(a / len(trows), 3)
            h2 = [r for r in trows if half(r["date"]) == "2026-H2"]
            entry["arxiv_share_in_2026H2"] = round(sum(1 for r in h2 if research_kind(r["source"]) == "arXiv") / len(h2), 3) if h2 else None
            # share among venue papers only, by period (removes the arXiv bump)
            vh = collections.Counter(half(r["date"]) for r in trows if research_kind(r["source"]) == "venue")
            venue_den = collections.Counter(half(r["date"]) for r in rows if research_kind(r["source"]) == "venue")
            entry["venue_only_share_by_period"] = {p: share(vh.get(p, 0), venue_den[p]) for p in PERIODS if venue_den[p]}
            arx_den = sum(1 for r in rows if research_kind(r["source"]) == "arXiv")
            entry["arxiv_only_share"] = share(a, arx_den)
            entry["top_venue"] = collections.Counter(short_source("research", r["source"]) for r in trows).most_common(1)[0]
        if lens == "talks":
            cc = collections.Counter(r["source"] for r in trows)
            top, k = cc.most_common(1)[0]
            entry["top_conference"] = [top, k, round(k / len(trows), 3)]
            v = [r["views"] for r in trows if isinstance(r.get("views"), (int, float))]
            entry["views_median"] = quantiles(v, (0.5,)).get("p50") if v else None
        if lens == "research":
            c = [r["cites"] for r in trows if isinstance(r.get("cites"), (int, float))]
            entry["cites_median_venue"] = quantiles(c, (0.5,)).get("p50") if c else None
        if lens == "news":
            pts = [int(HN_POINTS.search(r["title"]).group(1)) for r in trows if HN_POINTS.search(r["title"] or "")]
            entry["hn_points_median"] = quantiles(pts, (0.5,)).get("p50") if pts else None
            entry["bluesky_share"] = round(gmix.get("Bluesky", 0) / len(trows), 3)
            wkc = collections.Counter()
            for r in trows:
                d = dt.date.fromisoformat(r["date"])
                wkc[(d - dt.timedelta(days=d.weekday())).isoformat()] += 1
            entry["per_week"] = dict(sorted(wkc.items()))
        theme_meta[key] = {"lens": lens, "name": th["name"], "count": len(trows)}
        out_themes.append(entry)
    TH[lens] = {
        "themes_in_file": len(doc["themes"]),
        "themes_with_key": sum(1 for th in doc["themes"] if "key" in th),
        "other_theme": [{"key": e["key"], "name": e["name"], "count": e["count"]} for e in out_themes if not e["has_key_in_file"]],
        "items": len(rows),
        "assigned_unique": len(ids_seen),
        "assigned_twice": sum(1 for v in ids_seen.values() if v > 1),
        "unknown_ids": sorted(set(ids_seen) - all_ids),
        "unassigned": [{"id": i, "title": norm_space(by_id[i]["title"]), "source": by_id[i]["source"], "date": by_id[i]["date"]} for i in unassigned],
        "count_matches_file": all(e["count"] == e["count_in_file"] for e in out_themes),
        "by_period_matches_file": all(e["by_period_matches_file"] for e in out_themes),
        "theme_size": quantiles([e["count"] for e in out_themes], (0, 0.5, 1)),
        "themes": out_themes,
    }

# Sampling-bias flags
flags = []
base_arx = sizes["per_group"]["research"].get("arXiv", 0) / sizes["per_lens"]["research"]
TH["research"]["arxiv_baseline_share"] = round(base_arx, 3)
for e in TH["research"]["themes"]:
    if e["arxiv_share"] >= base_arx * 1.4 or e["arxiv_share"] <= base_arx * 0.6:
        flags.append({
            "lens": "research", "key": e["key"], "name": e["name"], "count": e["count"],
            "why": f"arXiv share {e['arxiv_share']:.0%} vs {base_arx:.0%} for the lens",
            "effect": "rises in 2026-H2 because arXiv was added" if e["arxiv_share"] > base_arx else "falls in 2026-H2 because arXiv was added",
        })
for e in TH["talks"]["themes"]:
    if e["top_conference"][2] >= 0.6 and e["count"] >= 20:
        flags.append({"lens": "talks", "key": e["key"], "name": e["name"], "count": e["count"],
                      "why": f"{e['top_conference'][2]:.0%} of its talks come from {e['top_conference'][0]}",
                      "effect": "its timeline is one conference's programme"})
nb_first = min(r["date"] for r in N if news_family(r["source"]) == "Bluesky")
for e in TH["news"]["themes"]:
    if e["bluesky_share"] >= 0.3 and e["count"] >= 15:
        flags.append({"lens": "news", "key": e["key"], "name": e["name"], "count": e["count"],
                      "why": f"{e['bluesky_share']:.0%} Bluesky posts, which exist only from {nb_first}",
                      "effect": "looks like a late surge"})
TH["sampling_flags"] = flags
TH["news"]["bluesky_in_other"] = sum(1 for r in N if news_family(r["source"]) == "Bluesky" and theme_of.get(r["id"]) == "news:other")
TH["news"]["other_mix"] = next(e["source_mix"] for e in TH["news"]["themes"] if e["key"] == "news:other")
TH["like_for_like_note"] = ("Talks: share of all talks in 2025 vs 2026 (different conference line-ups each year). "
                            "Research: share of venue papers only, 2025 vs 2026, same six venues both years; arXiv left out. "
                            "z is a two-proportion z score; |z| >= 2 is called up or down, otherwise flat.")
TH["like_for_like_denominators"] = {l: dict(v) for l, v in LFL_DEN.items()}

# Largest share movers in research: all items vs venue only, 2026-H1 -> 2026-H2
movers = []
for e in TH["research"]["themes"]:
    a1 = e["share_by_period"]["2026-H1"]["share"]
    a2 = e["share_by_period"]["2026-H2"]["share"]
    v1 = e["venue_only_share_by_period"]["2026-H1"]["share"]
    v2 = e["venue_only_share_by_period"]["2026-H2"]["share"]
    movers.append({"key": e["key"], "name": e["name"], "all_2026H1": a1, "all_2026H2": a2, "venue_2026H1": v1, "venue_2026H2": v2,
                   "change_all_pts": round((a2 - a1) * 100, 1), "change_venue_pts": round((v2 - v1) * 100, 1),
                   "venue_n_2026H2": e["venue_only_share_by_period"]["2026-H2"]["k"]})
TH["research_share_change_2026H1_to_H2"] = sorted(movers, key=lambda m: -abs(m["change_all_pts"]))
P["themes"] = TH

# ----------------------------------------------------------------- 5. currents

ID_REF = re.compile(r"\b([TRN])(\d+)\b")
CU: dict = {"n": len(currents), "currents": []}
theme_in_currents = collections.defaultdict(list)
item_in_currents = collections.defaultdict(list)
for ci, c in enumerate(currents):
    for k in c["themes"]:
        theme_in_currents[k].append(ci)
        lens = k.split(":")[0]
        doc_th = next((t for t in themes[lens]["themes"] if t.get("key") == k), None)
        for i in (doc_th["ids"] if doc_th else []):
            if ci not in item_in_currents[i]:
                item_in_currents[i].append(ci)

text_fields = ["line", "industry", "research", "gap", "trajectory_why"]
all_refs = []
for ci, c in enumerate(currents):
    th_by_lens = {lens: [k for k in c["themes"] if k.startswith(lens + ":")] for lens in LENSES}
    ids_by_lens = {lens: sorted({i for k in th_by_lens[lens] for t in themes[lens]["themes"] if t.get("key") == k for i in t["ids"]}) for lens in LENSES}
    counts = {lens: len(ids_by_lens[lens]) for lens in LENSES}
    bp = {}
    sh = {}
    for lens in LENSES:
        hc = collections.Counter(half(by_id[i]["date"]) for i in ids_by_lens[lens])
        bp[lens] = {p: hc.get(p, 0) for p in PERIODS if hc.get(p, 0)}
        sh[lens] = {p: share(hc.get(p, 0), time["per_half"][lens][p]) for p in PERIODS if time["per_half"][lens][p]}
    file_bp = {lens: {p: v for p, v in c["by_period"].get(lens, {}).items() if v} for lens in LENSES}
    venue_ids = [i for i in ids_by_lens["research"] if research_kind(by_id[i]["source"]) == "venue"]
    vden = collections.Counter(half(r["date"]) for r in R if research_kind(r["source"]) == "venue")
    vh = collections.Counter(half(by_id[i]["date"]) for i in venue_ids)
    refs = []
    for f in text_fields:
        for m in ID_REF.finditer(c.get(f, "") or ""):
            rid = m.group(1) + m.group(2)
            refs.append({"field": f, "id": rid, "exists": rid in by_id, "in_current_themes": ci in item_in_currents.get(rid, [])})
    all_refs += [dict(r, current=ci) for r in refs]
    key_items = c.get("key", [])
    key_ids = c.get("key_ids", [])
    CU["currents"].append({
        "index": ci,
        "name": c["name"],
        "line": c["line"],
        "trajectory": c["trajectory"],
        "themes_by_lens": {lens: [{"key": k, "name": theme_meta[k]["name"], "count": theme_meta[k]["count"]} for k in th_by_lens[lens]] for lens in LENSES},
        "lenses_present": [lens for lens in LENSES if th_by_lens[lens]],
        "counts_via_themes": counts,
        "counts_in_file": c.get("counts"),
        "counts_match_file": all(counts[l] == c.get("counts", {}).get(l, 0) for l in LENSES),
        "by_period_via_themes": bp,
        "by_period_matches_file": bp == file_bp,
        "share_of_lens_by_period": sh,
        "research_venue_only_share": {p: share(vh.get(p, 0), vden[p]) for p in PERIODS},
        "research_2026H1_vs_H2_counts": {
            "2026-H1": bp["research"].get("2026-H1", 0),
            "2026-H2": bp["research"].get("2026-H2", 0),
            "2026-H2_arxiv": sum(1 for i in ids_by_lens["research"] if half(by_id[i]["date"]) == "2026-H2" and research_kind(by_id[i]["source"]) == "arXiv"),
        },
        "h2_bump_pts": {
            lens: round(100 * (sh[lens]["2026-H2"]["share"] - sh[lens]["2026-H1"]["share"]), 1)
            for lens in ["talks", "research"] if ids_by_lens[lens]
        },
        "like_for_like_2025_vs_2026": {
            "talks": like_for_like("talks", ids_by_lens["talks"]) if ids_by_lens["talks"] else None,
            "research_venue": like_for_like("research", ids_by_lens["research"]) if ids_by_lens["research"] else None,
        },
        "key_ids": key_ids,
        "key_ids_exist": all(i in by_id for i in key_ids),
        "key_ids_in_current_themes": sum(1 for i in key_ids if ci in item_in_currents.get(i, [])),
        "key_items": len(key_items),
        "key_by_lens": dict(collections.Counter(PREFIX[i[0]] for i in key_ids)),
        "ids_cited_in_text": refs,
    })

vc = collections.Counter()
rows_tc = []
for c in CU["currents"]:
    lf = c["like_for_like_2025_vs_2026"]
    verdicts = {k: v["verdict"] for k, v in lf.items() if v}
    any_up = any(v == "up" for v in verdicts.values())
    any_down = any(v == "down" for v in verdicts.values())
    summary = "up in a lens" if any_up and not any_down else ("down in a lens" if any_down and not any_up else ("mixed" if any_up else "flat in all compared lenses" if verdicts else "no comparable lens"))
    vc[(c["trajectory"], summary)] += 1
    rows_tc.append({"name": c["name"], "model_label": c["trajectory"], "like_for_like": verdicts, "summary": summary,
                    "h2_bump_pts": c["h2_bump_pts"]})
rising = [r for r in rows_tc if r["model_label"] == "rising"]
CU["trajectory_check"] = {
    "rows": rows_tc,
    "verdict_counts": {f"{a} -> {b}": n for (a, b), n in vc.most_common()},
    "rising": len(rising),
    "rising_confirmed_like_for_like": sum(1 for r in rising if r["summary"] == "up in a lens"),
    "rising_with_share_gain_2026H1_to_H2": sum(1 for r in rising if any(v > 0 for v in r["h2_bump_pts"].values())),
}
big = max(CU["currents"], key=lambda c: c["research_2026H1_vs_H2_counts"]["2026-H2"] / max(1, c["research_2026H1_vs_H2_counts"]["2026-H1"]))
CU["largest_research_jump"] = {"name": big["name"], **big["research_2026H1_vs_H2_counts"],
                               "venue_share_2026H1": big["research_venue_only_share"]["2026-H1"]["share"],
                               "venue_share_2026H2": big["research_venue_only_share"]["2026-H2"]["share"]}

CU["theme_overlaps"] = [
    {"key": k, "name": theme_meta[k]["name"], "count": theme_meta[k]["count"], "currents": [currents[i]["name"] for i in v]}
    for k, v in sorted(theme_in_currents.items(), key=lambda kv: -len(kv[1])) if len(v) > 1
]
CU["themes_in_no_current"] = {
    lens: [{"key": e["key"], "name": e["name"], "count": e["count"]} for e in TH[lens]["themes"] if e["key"] not in theme_in_currents]
    for lens in LENSES
}
CU["themes_used"] = len(theme_in_currents)
CU["themes_total"] = sum(TH[l]["themes_in_file"] for l in LENSES)
cov = {}
for lens in LENSES:
    rows = items[lens]
    nc = collections.Counter(len(item_in_currents.get(r["id"], [])) for r in rows)
    cov[lens] = {
        "items": len(rows),
        "in_no_current": nc.get(0, 0),
        "in_no_current_share": round(nc.get(0, 0) / len(rows), 3),
        "in_exactly_one": nc.get(1, 0),
        "in_two_or_more": sum(v for k, v in nc.items() if k >= 2),
        "max_currents_per_item": max(nc),
        "no_current_by_half": {p: share(sum(1 for r in rows if half(r["date"]) == p and not item_in_currents.get(r["id"])), time["per_half"][lens][p]) for p in PERIODS if time["per_half"][lens][p]},
    }
CU["coverage"] = cov
CU["lens_pattern"] = dict(collections.Counter("+".join(c["lenses_present"]) for c in CU["currents"]))
CU["trajectory_labels"] = dict(collections.Counter(c["trajectory"] for c in currents))
CU["sum_of_counts_vs_unique"] = {
    lens: {"sum_over_currents": sum(c["counts_via_themes"][lens] for c in CU["currents"]),
           "unique_items_in_any_current": sum(1 for r in items[lens] if item_in_currents.get(r["id"]))}
    for lens in LENSES
}
# Theme co-membership: which theme pairs across lenses share a current (the free cross-lens links)
pairs = collections.Counter()
for c in currents:
    ks = c["themes"]
    for a in ks:
        for b in ks:
            if a < b and a.split(":")[0] != b.split(":")[0]:
                pairs[(a, b)] += 1
CU["cross_lens_theme_links"] = {"pairs": len(pairs), "pairs_in_2plus_currents": sum(1 for v in pairs.values() if v > 1)}

# Ids cited in currents.json text, plus in the reading paragraph
reading_refs = [m.group(1) + m.group(2) for m in ID_REF.finditer(currents_doc.get("reading", ""))]
CU["id_refs"] = {
    "total_refs": len(all_refs),
    "distinct_ids": len({r["id"] for r in all_refs}),
    "by_lens": dict(collections.Counter(PREFIX[r["id"][0]] for r in all_refs)),
    "by_field": dict(collections.Counter(r["field"] for r in all_refs)),
    "missing_ids": sorted({r["id"] for r in all_refs if not r["exists"]}),
    "outside_current_themes": sorted({(r["id"], currents[r["current"]]["name"]) for r in all_refs if r["exists"] and not r["in_current_themes"]}),
    "reading_refs": reading_refs,
    "union_with_key_ids": len({r["id"] for r in all_refs} | {i for c in currents for i in c.get("key_ids", [])}),
}
CU["id_refs"]["outside_current_themes"] = [list(x) for x in CU["id_refs"]["outside_current_themes"]]

# Sorted week
news_by_url = {r["url"]: r for r in N}
news_by_title = {norm_space(r["title"]).lower(): r for r in N if norm_space(r["title"])}
cur_names = {c["name"] for c in currents}
sw_items = []
for block in sorted_week.get("sorted", []):
    for it in block.get("items", []):
        sw_items.append(("sorted", block.get("current"), it))
for block in sorted_week.get("new", []):
    for it in block.get("items", []):
        sw_items.append(("new", block.get("name"), it))
news_by_link = {r["text"]: r for r in N if (r["text"] or "").startswith("http")}
news_by_title = {norm_space(HN_POINTS.sub("", r["title"])).lower(): r for r in N if norm_space(r["title"])}


def match_week_item(it: dict):
    u, t = it.get("url"), norm_space(HN_POINTS.sub("", it.get("title", ""))).lower()
    return news_by_url.get(u) or news_by_link.get(u) or (news_by_title.get(t) if t else None)


matched = [match_week_item(it) for _, _, it in sw_items]
md = sorted(m["date"] for m in matched if m)
CU["sorted_week"] = {
    "file": "sorted-2026-11-30.json",
    "keys": list(sorted_week.keys()),
    "sorted_blocks": len(sorted_week.get("sorted", [])),
    "sorted_block_names_match_currents": sum(1 for b in sorted_week.get("sorted", []) if b.get("current") in cur_names),
    "currents_without_a_block": [c["name"] for c in currents if c["name"] not in {b.get("current") for b in sorted_week.get("sorted", [])}],
    "items_per_block": {b.get("current"): len(b.get("items", [])) for b in sorted_week.get("sorted", [])},
    "new_candidates": [{"name": b.get("name"), "items": len(b.get("items", []))} for b in sorted_week.get("new", [])],
    "items_total": len(sw_items),
    "item_fields": sorted({k for _, _, it in sw_items for k in it}),
    "items_matched_to_news_jsonl": sum(1 for m in matched if m),
    "unmatched_examples": [it.get("title") for (_, _, it), m in zip(sw_items, matched) if not m][:8],
    "unmatched_by_source": dict(collections.Counter(it.get("source") for (_, _, it), m in zip(sw_items, matched) if not m)),
    "matched_items_in_news_other_theme": sum(1 for m in matched if m and theme_of.get(m["id"]) == "news:other"),
    "matched_items_theme_current_agrees": sum(
        1 for (kind, name, it), m in zip(sw_items, matched)
        if m and kind == "sorted" and any(name == currents[ci]["name"] for ci in item_in_currents.get(m["id"], []))),
    "matched_items_in_sorted_blocks": sum(1 for (kind, _, _), m in zip(sw_items, matched) if m and kind == "sorted"),
    "sorted_block_items_theme_says": dict(collections.Counter(
        ("same current" if any(name == currents[ci]["name"] for ci in item_in_currents.get(m["id"], []))
         else "news Other (no current)" if not item_in_currents.get(m["id"]) else "a different current")
        for (kind, name, it), m in zip(sw_items, matched) if m and kind == "sorted")),
    "matched_date_range": [md[0], md[-1]] if md else None,
    "matched_by_family": dict(collections.Counter(news_family(m["source"]) for m in matched if m)),
    "item_sources": dict(collections.Counter(it.get("source", "?") for _, _, it in sw_items).most_common(10)),
    "pulse_pointer": sorted_week.get("pulse"),
    "has_ids": any("id" in it for _, _, it in sw_items),
}
P["currents"] = CU

# ----------------------------------------------------------------- 6. shared vocabulary

STOP = set("""
a an the and or but if of to in on at by for with from as is are was were be been being it its this that these those
we our you your they their he she his her i me my not no yes do does did done can could should would will may might
than then so such via into over under about after before between within without across per vs versus more most less
how what why when where who whom which while also just very new using use used based towards toward through up down out
one two three how's what's don't can't it's i'm we're you're let's here there all any each every both other own same few
many much some only like get got make made making have has had via etc s t re ve ll d m o y
study studies paper papers results result findings participants approach present propose proposed show shows work works
across among however furthermore moreover thus therefore while whereas both either neither
""".split())
TOKEN = re.compile(r"[a-z][a-z0-9+\-]*[a-z0-9+]|[a-z]")


STOP |= set("don doesn isn won aren wasn didn ve com net org www http https link nov oct sep aug via amp".split())
DOMAINISH = re.compile(r"\[link:[^\]]*\]|\b[\w.-]+\.(?:com|net|org|ai|io|app|dev|social|co|uk|wiki|page)(?:/\S*)?")


def fold(t: str) -> str:
    """Light plural folding so 'agents' and 'agent' count as one term."""
    if len(t) > 4 and t.endswith("ies"):
        return t[:-3] + "y"
    if len(t) > 3 and t.endswith("s") and not t.endswith(("ss", "us", "is")):
        return t[:-1]
    return t


def toks(s: str) -> list[str]:
    s = (s or "").lower().replace("’", "'")
    s = re.sub(r"https?://\S+", " ", s)
    s = DOMAINISH.sub(" ", s)
    s = re.sub(r"'(?:s|t|re|ve|ll|d|m)\b", " ", s)
    out = []
    for t in TOKEN.findall(s):
        if len(t) < 3 or t in STOP or t.isdigit():
            continue
        f = fold(t)
        if f not in STOP:
            out.append(f)
    return out


def doc_title(lens: str, r: dict) -> str:
    if lens == "talks":
        return parsed[r["id"]].get("title", "")
    if lens == "news":
        t = HN_POINTS.sub("", r["title"] or "")
        return t if norm_space(t) else (r["text"] or "")
    return r["title"]


def df_table(docs: list[list[str]]) -> collections.Counter:
    c = collections.Counter()
    for d in docs:
        c.update(set(d))
    return c


def bigrams(t: list[str]) -> list[str]:
    return [f"{a} {b}" for a, b in zip(t, t[1:])]


voc = {}
for mode in ["titles", "bigrams"]:
    dfs, ns = {}, {}
    for lens in LENSES:
        docs = []
        for r in items[lens]:
            t = toks(doc_title(lens, r))
            docs.append(bigrams(t) if mode == "bigrams" else t)
        dfs[lens] = df_table(docs)
        ns[lens] = len(docs)
    vocab = set.intersection(*(set(d) for d in dfs.values()))
    min_k = 3 if mode == "titles" else 2
    shared = []
    for w in vocab:
        ks = [dfs[l][w] for l in LENSES]
        if min(ks) < min_k:
            continue
        fr = [dfs[l][w] / ns[l] for l in LENSES]
        gm = (fr[0] * fr[1] * fr[2]) ** (1 / 3)
        shared.append({"term": w, **{f"{l}_docs": dfs[l][w] for l in LENSES}, **{f"{l}_pct": round(100 * f, 2) for l, f in zip(LENSES, fr)}, "geo_mean_pct": round(100 * gm, 3)})
    shared.sort(key=lambda x: (-x["geo_mean_pct"], x["term"]))
    distinct = {}
    for lens in LENSES:
        others = [l for l in LENSES if l != lens]
        rows = []
        for w, k in dfs[lens].items():
            if k < (6 if mode == "titles" else 4):
                continue
            ko = sum(dfs[o][w] for o in others)
            no = sum(ns[o] for o in others)
            lo = math.log((k + 0.5) / (ns[lens] - k + 0.5)) - math.log((ko + 0.5) / (no - ko + 0.5))
            rows.append({"term": w, "docs": k, "pct": round(100 * k / ns[lens], 2), "other_lenses_docs": ko, "log_odds": round(lo, 2)})
        rows.sort(key=lambda x: (-x["log_odds"], x["term"]))
        distinct[lens] = rows[:20]
    pairwise = {}
    for a, b in [("talks", "research"), ("talks", "news"), ("research", "news")]:
        rows = []
        for w in set(dfs[a]) & set(dfs[b]):
            ka, kb = dfs[a][w], dfs[b][w]
            if min(ka, kb) < min_k:
                continue
            fa, fb = ka / ns[a], kb / ns[b]
            rows.append({"term": w, f"{a}_docs": ka, f"{b}_docs": kb, f"{a}_pct": round(100 * fa, 2), f"{b}_pct": round(100 * fb, 2), "geo_mean_pct": round(100 * math.sqrt(fa * fb), 3)})
        rows.sort(key=lambda x: (-x["geo_mean_pct"], x["term"]))
        pairwise[f"{a}+{b}"] = {"count": len(rows), "top": rows[:20]}
    voc[mode] = {"docs": ns, "shared_count": len(shared), "shared_top": shared[:30], "pairwise_shared": pairwise, "distinctive_top": distinct}
voc["method"] = ("Document frequency on titles only so the three lenses are comparable (abstracts would swamp talks). "
                 "Talk titles with the speaker byline removed; HN titles with the points removed; Bluesky posts use their text. "
                 "Lowercase words of 3+ letters minus a stop list and web addresses, plurals folded (agents -> agent). Shared = present in every lens at least 3 times (2 for bigrams), "
                 "ranked by the geometric mean of the three percentages. Distinctive = smoothed log odds of one lens vs the other two.")
P["vocabulary"] = voc

# ----------------------------------------------------------------- 7. traps (numbers filled from above)

tt = time["per_half"]
r_mix_h2 = time["research_source_mix_by_half"]["2026-H2"]


def kv(d: dict) -> str:
    return ", ".join(f"{k} {v:,}" if isinstance(v, int) else f"{k} {v}" for k, v in d.items())


lj = CU["largest_research_jump"]
tcheck = CU["trajectory_check"]
traps = [
    {"trap": "Raw counts per half-year read as trends",
     "numbers": f"talks per half-year: {kv(tt['talks'])}. Research: {kv(tt['research'])}. News: only 2026-H2 ({tt['news']['2026-H2']:,})",
     "instead": "Show a theme's share within its lens and period, with the denominator printed. Never stack raw counts on a time axis."},
    {"trap": "arXiv inflates research in 2026-H2",
     "numbers": f"2026-H2 research is {r_mix_h2['n']:,} items, {r_mix_h2['sources']['arXiv cs.HC']['k']:,} of them arXiv ({r_mix_h2['sources']['arXiv cs.HC']['share']:.0%}), dated {time['date_range_by_source']['research']['arXiv cs.HC']['first']} to {time['date_range_by_source']['research']['arXiv cs.HC']['last']}. "
                f"Example: \"{lj['name']}\" research goes from {lj['2026-H1']} papers (2026-H1) to {lj['2026-H2']} (2026-H2), but {lj['2026-H2_arxiv']} of those are arXiv; among venue papers its share is {lj['venue_share_2026H1']:.1%} then {lj['venue_share_2026H2']:.1%}",
     "instead": "Offer a venue-only view, or compare venue years (2025 vs 2026). Mark arXiv items as preprints."},
    {"trap": "The model's trajectory labels read as measured trends",
     "numbers": f"{tcheck['rising']} currents are labelled rising; {tcheck['rising_confirmed_like_for_like']} of them rises in a like-for-like 2025 vs 2026 share test; {tcheck['rising_with_share_gain_2026H1_to_H2']} gain share from 2026-H1 to 2026-H2",
     "instead": "Show the measured share change with its n next to the label, and call the label the model's reading."},
    {"trap": "Talks in H2 periods are tiny samples",
     "numbers": f"2025-H2 = {tt['talks']['2025-H2']} talks (all CODE 2025 online), 2026-H2 = {tt['talks']['2026-H2']} (all CODE 2026)",
     "instead": "Grey out or merge H2 cells, print n, or compare 2025 with 2026 as whole years."},
    {"trap": "News on the same time axis as talks and research",
     "numbers": f"news dates {time['date_range']['news'][0]} to {time['date_range']['news'][1]}; Bluesky only from {nb_first}",
     "instead": "Draw news on its own 13-week axis, not on the 2025-2026 axis of talks and research."},
    {"trap": "News source mix changes week by week",
     "numbers": f"all {sizes['per_group']['news'].get('Bluesky')} Bluesky posts fall in the last 15 days; newsletters {sizes['per_group']['news'].get('Newsletter')}, {sum(1 for r in N if news_family(r['source']) == 'Newsletter' and r['date'] >= '2026-11-16')} of them from 2026-11-16 on",
     "instead": "Use Hacker News alone for a steady weekly series, or show the mix per week."},
    {"trap": "Bluesky posts are all in news 'Other'",
     "numbers": f"{TH['news']['bluesky_in_other']} of {sizes['per_group']['news'].get('Bluesky')} Bluesky posts sit in the 'Other' theme, so none reach a current",
     "instead": "Show the Ink & Switch / tldraw / GitHub Next voices as raw posts, not as part of a theme or current."},
    {"trap": "'Other' themes look like topics",
     "numbers": "; ".join(f"{l} {TH[l]['other_theme'][0]['count']}" for l in LENSES if TH[l]["other_theme"]) + f" items. News 'Other' is {next(e['share_of_lens'] for e in TH['news']['themes'] if e['key'] == 'news:other'):.0%} of news",
     "instead": "Grey 'Other' out; keep it in denominators and say so."},
    {"trap": "Claiming what a talk said",
     "numbers": f"{text['talk_titles']['text_field_empty']:,} of {len(T):,} talks have empty text; {text['talk_titles']['empty_titles']} have empty titles; {pc.get('event recording (keynote block or day stream)', 0)} are multi-talk recordings",
     "instead": "Say 'talk titles mention', not 'talks argue'. Link the video."},
    {"trap": "Quoting abstracts as complete",
     "numbers": f"{text['abstracts']['at_cut']:,} of {text['abstracts']['with_text']:,} abstracts stop at exactly {text['abstracts']['cut_at_chars']} characters",
     "instead": "Show the first lines with an ellipsis and link the DOI or arXiv page."},
    {"trap": "Citations and views compared across years",
     "numbers": f"median cites 2025 {pop['cites']['by_year']['2025']['median']:g}, 2026 {pop['cites']['by_year']['2026']['median']:g}; arXiv has no cites; World's Fair 2025 has no views",
     "instead": "Rank within venue-year or conference only, on a log scale."},
    {"trap": "Missing views read as zero",
     "numbers": f"{pop['views']['missing']} talks have no view count, {pop['views']['missing_by_conference'].get(chr(65) + 'I Engineer World' + chr(39) + 's Fair 2025', 0)} of them World's Fair 2025",
     "instead": "Treat missing views as unknown, not zero, and say which conferences lack them."},
    {"trap": "Same paper counted twice",
     "numbers": f"{integ['research_duplicate_titles']['groups']} titles appear twice ({kv(integ['research_duplicate_titles']['by_source_pair'])})",
     "instead": "Dedupe by title when counting papers; keep the venue version."},
    {"trap": "One research item without a theme",
     "numbers": ", ".join(u["id"] for u in TH["research"]["unassigned"]),
     "instead": "Count it in denominators, show it as 'not grouped'."},
    {"trap": "Sorted week read as the same grouping as the themes",
     "numbers": f"of {CU['sorted_week']['matched_items_in_sorted_blocks']} week items that match news.jsonl, the theme route agrees on the current for {CU['sorted_week']['sorted_block_items_theme_says'].get('same current', 0)}",
     "instead": "Label the week view as a separate model sorting."},
]
P["traps"] = traps

OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
OUT_JSON.write_text(json.dumps(P, indent=1, ensure_ascii=False))
print(f"wrote {OUT_JSON.relative_to(ROOT)} ({OUT_JSON.stat().st_size // 1024} KB)")

# ----------------------------------------------------------------- Markdown

def fmt(x) -> str:
    if x is None:
        return "n/a"
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    if isinstance(x, int):
        return f"{x:,}"
    return f"{x:,.1f}" if abs(x) >= 10 else f"{x:.2f}".rstrip("0").rstrip(".")


def pct(x, d: int = 1) -> str:
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def table(headers: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in r) + " |")
    return "\n".join(out)


def esc(t: str, n: int = 90) -> str:
    t = norm_space(t).replace("[", "(").replace("]", ")")
    return t if len(t) <= n else t[: n - 1].rstrip() + "..."


def render(P: dict) -> str:
    S, Tm, Po, Tx, Th, Cu, Vo = P["sizes"], P["time"], P["popularity"], P["text"], P["themes"], P["currents"], P["vocabulary"]
    L = []
    w = L.append
    w("# Data profile: what the AI canon atlas data can and cannot support")
    w("")
    w(f"Made by `scripts/profile.py` on {P['meta']['generated'][:10]}. Every number below comes from that script; "
      "the full output is `data/derived/profile.json`. Rerun with `python3 scripts/profile.py` after the data is copied again.")
    w("")
    w("Themes and currents are a model's clustering (Claude, 30 Nov 2026), not facts. Items, dates, sources, links, views, cites and points are facts from the sources.")
    w("")

    # ---- 1. at a glance
    w("## 1. At a glance")
    w("")
    rows = []
    for lens in LENSES:
        dr = Tm["date_range"][lens]
        rows.append([lens, fmt(S["per_lens"][lens]), len(S["per_source"][lens]), f"{dr[0]} to {dr[1]}",
                     " / ".join(fmt(Tm["per_half"][lens][p]) for p in PERIODS)])
    w(table(["Lens", "Items", "Sources", "Dates", "Per half-year " + " / ".join(PERIODS)], rows))
    w("")
    w("Read the last column before drawing any time axis. Each lens was sampled differently:")
    w("")
    tc = Tm["date_range_by_source"]["talks"]
    w(f"- Talks exist in {Tm['zero_months']['talks']['months_with_items']} of {Tm['zero_months']['talks']['months_in_range']} months. "
      f"They sit on conference months only. 2025-H2 is {fmt(Tm['per_half']['talks']['2025-H2'])} talks (all CODE 2025 online) and "
      f"2026-H2 is {fmt(Tm['per_half']['talks']['2026-H2'])} (all CODE 2026).")
    mix2 = Tm["research_source_mix_by_half"]["2026-H2"]
    w(f"- Research 2026-H2 is {fmt(mix2['n'])} items, {pct(mix2['sources']['arXiv cs.HC']['share'], 0)} of them arXiv preprints "
      f"from {Tm['date_range_by_source']['research']['arXiv cs.HC']['first']} to {Tm['date_range_by_source']['research']['arXiv cs.HC']['last']}. "
      f"No other half-year has any arXiv item.")
    w(f"- News covers {Tm['news_window_days']} days, {Tm['date_range']['news'][0]} to {Tm['date_range']['news'][1]}. It has nothing before that.")
    w("")
    w("**Denominators.** A share is always `items of a theme (or current) in lens L and period P / all items of lens L in period P`. "
      "The denominators are the per half-year counts above. For year-on-year comparisons this profile uses "
      f"all talks ({fmt(Th['like_for_like_denominators']['talks']['2025'])} in 2025, {fmt(Th['like_for_like_denominators']['talks']['2026'])} in 2026) "
      f"and venue papers only ({fmt(Th['like_for_like_denominators']['research']['2025'])} in 2025, {fmt(Th['like_for_like_denominators']['research']['2026'])} in 2026; same six venues both years, arXiv left out).")
    w("")

    # ---- 2. sources
    w("## 2. Sources")
    w("")
    w("### Talks by conference")
    w("")
    rows = [[c, v["month"], fmt(v["talks"]), fmt(v["with_views"]), fmt(v["median"]), fmt(v["max"])] for c, v in Po["views"]["by_conference"].items()]
    w(table(["Conference", "Month", "Talks", "With views", "Median views", "Max views"], rows))
    w("")
    w("### Research by venue")
    w("")
    rows = [[s_, fmt(v["n"]), f"{v['first']} to {v['last']}", fmt(v["distinct_dates"])] for s_, v in Tm["date_range_by_source"]["research"].items()]
    w(table(["Venue", "Papers", "Dates", "Distinct dates"], rows))
    w("")
    w("Venue papers carry proceedings dates, so a venue-year is one or a few dates, not a spread. Only arXiv has daily dates.")
    w("")
    w("### Research mix per half-year")
    w("")
    rows = []
    for p in PERIODS:
        m = Tm["research_source_mix_by_half"][p]
        rows.append([p, fmt(m["n"]), ", ".join(f"{k} {v['k']} ({pct(v['share'], 0)})" for k, v in m["sources"].items())])
    w(table(["Half-year", "Papers", "Made of"], rows))
    w("")
    w("Each half-year of research is a different set of venues. 2025-H1 and 2026-H1 are mostly CHI. 2026-H2 is mostly arXiv.")
    w("")
    w("### News by outlet")
    w("")
    g = S["per_group"]["news"]
    w(f"News has three families: Hacker News {fmt(g.get('Hacker News'))}, newsletters {fmt(g.get('Newsletter'))}, Bluesky posts {fmt(g.get('Bluesky'))} "
      f"from {Tx['news_text']['bluesky_accounts']} accounts.")
    w("")
    nl = [(s_, v) for s_, v in Tm["date_range_by_source"]["news"].items() if not s_.startswith("Bluesky")]
    rows = [[s_, fmt(v["n"]), f"{v['first']} to {v['last']}"] for s_, v in nl]
    w(table(["Outlet", "Items", "Dates"], rows))
    w("")
    w("Bluesky circles (from the source label): " + ", ".join(f"{k} {v}" for k, v in Tx["news_text"]["bluesky_circles"].items()) + ".")
    w("")
    w("### News per week (weeks start Monday)")
    w("")
    rows = [[wk, fmt(v["total"]), fmt(v["Hacker News"]), fmt(v["Newsletter"]), fmt(v["Bluesky"])] for wk, v in Tm["news_per_week"].items()]
    w(table(["Week of", "All", "Hacker News", "Newsletters", "Bluesky"], rows))
    w("")
    w("The last two full weeks have about twice the items of earlier weeks, because Bluesky and most newsletter items start there. "
      "The last row is one day. Hacker News alone is a steady weekly series.")
    w("")

    # ---- 3. time
    w("## 3. Time: months, half-years and gaps")
    w("")
    months = [m for m in Tm["per_month"]["talks"]]
    rows = [[m] + [fmt(Tm["per_month"][l][m]) for l in LENSES] for m in months]
    w(table(["Month", "Talks", "Research", "News"], rows))
    w("")
    for lens in LENSES:
        z = Tm["zero_months"][lens]
        w(f"- {lens}: {z['months_with_items']} of {z['months_in_range']} months in its own range have items. "
          f"Empty months: {', '.join(z['inside_own_range']) if z['inside_own_range'] else 'none'}.")
    w("")
    w("A monthly line for talks or research is mostly zeros and spikes. Half-years are the finest grain that holds together, "
      "and even then talks 2025-H2 and 2026-H2 are small samples.")
    w("")

    # ---- 4. popularity
    w("## 4. Popularity signals")
    w("")
    rows = []
    for name, d, extra in [("Talk views", Po["views"]["dist"], f"{fmt(Po['views']['missing'])} talks have no count"),
                           ("Paper cites", Po["cites"]["dist"], f"{fmt(Po['cites']['missing'])} arXiv papers have no count; {fmt(Po['cites']['zero'])} have 0"),
                           ("HN points", Po["hn_points"]["dist"], f"all {fmt(Po['hn_points']['parsed'])} HN titles parse")]:
        q = d["quantiles"]
        rows.append([name, fmt(d["n"]), fmt(q["p0"]), fmt(q["p25"]), fmt(q["p50"]), fmt(q["p75"]), fmt(q["p90"]), fmt(q["p99"]), fmt(q["p100"]),
                     fmt(d["gini"]), pct(d["top10pct_share_of_total"], 0), extra])
    w(table(["Signal", "n", "min", "p25", "median", "p75", "p90", "p99", "max", "Gini", "Top 10% hold", "Note"], rows))
    w("")
    w(f"Views and cites are very skewed: the top 10% of talks hold {pct(Po['views']['dist']['top10pct_share_of_total'], 0)} of all views, "
      f"the top 10% of papers {pct(Po['cites']['dist']['top10pct_share_of_total'], 0)} of all cites. HN points are much flatter "
      f"(Gini {fmt(Po['hn_points']['dist']['gini'])}), because only stories with {fmt(Po['hn_points']['dist']['quantiles']['p0'])}+ points came in. "
      "Use a log scale or ranks for views and cites.")
    w("")
    wf25 = Po["views"]["missing_by_conference"].get("AI Engineer World's Fair 2025", 0)
    w(f"**Views.** All {fmt(wf25)} World's Fair 2025 talks have no view count, "
      f"so 2025 talk popularity rests on Summit NY 2025 and CODE 2025 only. About {pct(Po['views']['round_numbers']['share_divisible_by_100'], 0)} of view counts are multiples of 100 "
      "(YouTube rounds them). Newer videos have had less time to collect views.")
    w("")
    rows = [[i + 1, f"[{esc(parsed[t['id']].get('title') or t['title'], 70)}]({t['url']})", esc(parsed[t['id']].get('speakers') or '', 30), t["source"].replace("AI Engineer ", ""), fmt(t["views"])]
            for i, t in enumerate(Po["views"]["top10"])]
    w(table(["#", "Talk (title only)", "Speaker (parsed)", "Conference", "Views"], rows))
    w("")
    w(f"**Cites.** Only venue papers have cites (OpenAlex). The median 2025 paper has {fmt(Po['cites']['by_year']['2025']['median'])} cites, the median 2026 paper "
      f"{fmt(Po['cites']['by_year']['2026']['median'])}; 2025 papers hold {pct(Po['cites']['by_year']['2025']['share_of_all_cites'], 0)} of all cites. "
      "Cites measure age as much as attention. Rank within a venue-year only.")
    w("")
    rows = [[k, fmt(v["n"]), pct(v["zero_share"], 0), fmt(v["median"]), fmt(v["p90"]), fmt(v["max"])] for k, v in Po["cites"]["by_venue_year"].items()]
    w(table(["Venue-year", "Papers", "Zero cites", "Median", "p90", "Max"], rows))
    w("")
    rows = [[i + 1, f"[{esc(t['title'], 80)}]({t['url']})", t["source"], t["date"][:4], fmt(t["cites"])] for i, t in enumerate(Po["cites"]["top10"])]
    w(table(["#", "Paper", "Venue", "Year", "Cites"], rows))
    w("")
    w(f"**HN points.** Parsed from the bracket at the end of {fmt(Po['hn_points']['parsed'])} of {fmt(Po['hn_points']['hn_items'])} HN titles; no other source has points. "
      f"Median points by month: " + ", ".join(f"{m} {fmt(v.get('p50'))} (n={v['n']})" for m, v in Po["hn_points"]["by_month"].items()) + ". "
      f"{fmt(Po['hn_points']['hn_text_is_url'])} HN items carry the linked page in `text`; top linked sites: "
      + ", ".join(f"{k} {v}" for k, v in list(Po["hn_points"]["linked_domains_top15"].items())[:8]) + ".")
    w("")
    rows = [[i + 1, f"[{esc(t['title'], 80)}]({t['url']})", t["date"], fmt(t["points"])] for i, t in enumerate(Po["hn_points"]["top10"])]
    w(table(["#", "HN story (links to the HN thread)", "Date", "Points"], rows))
    w("")

    # ---- 5. text
    tt = Tx["talk_titles"]
    w("## 5. Text")
    w("")
    w(f"**Talks are titles only.** The `text` field is empty for {fmt(tt['text_field_empty'])} of {fmt(tt['items'])} talks, and {fmt(tt['empty_titles'])} titles are empty too. "
      f"Median title length is {fmt(tt['title_words']['p50'])} words after removing the speaker.")
    w("")
    w(f"**Speakers and organisations can be parsed for most talks.** A rule-based parser (dash, hyphen, colon, `Name (Org)` patterns) finds a speaker in "
      f"{fmt(tt['with_speaker'])} talks ({pct(tt['with_speaker_share_of_nonempty'], 0)} of non-empty titles) and an organisation in {fmt(tt['with_org'])} ({pct(tt['with_org_share_of_nonempty'], 0)}). "
      f"It finds {fmt(tt['distinct_speakers'])} distinct speaker strings and {fmt(tt['distinct_orgs'])} organisation strings; {fmt(tt['multi_speaker_titles'])} titles name more than one speaker.")
    w("")
    rows = [[k, fmt(v)] for k, v in tt["patterns"].items()]
    w(table(["Pattern", "Talks"], rows))
    w("")
    rows = [[c.replace("AI Engineer ", ""), fmt(v["talks"]), pct(v["share"], 0)] for c, v in tt["parse_rate_by_conference"].items()]
    w(table(["Conference", "Talks", "Speaker found"], rows))
    w("")
    w("Limits of the parse: Summit NY 2025 titles often have no byline. One-word bylines may be a person, a handle or a company "
      "(\"Anthropic\"). A comma between two people puts the second person in the org field. Org strings are not normalised "
      "(\"Arize\" and \"Arize AI\" count apart). The 20 event recordings (keynote blocks, day streams) are many talks in one video.")
    w("")
    w("Top organisations in bylines: " + ", ".join(f"{k} {v}" for k, v in list(tt["top_orgs"].items())[:15]) + ".")
    w("")
    a = Tx["abstracts"]
    w(f"**Abstracts are cut at {fmt(a['cut_at_chars'])} characters.** {fmt(a['at_cut'])} of {fmt(a['with_text'])} abstracts ({pct(a['at_cut_share'], 0)}) end at exactly that length, "
      f"usually mid-sentence; {fmt(a['empty'])} papers have no abstract ({', '.join(f'{k} {v}' for k, v in a['empty_by_source'].items())}). "
      f"Median abstract: {fmt(a['words']['p50'])} words. Enough for topic models and a 2D map; not enough to quote a finding.")
    w("")
    n_ = Tx["news_text"]
    w(f"**News text is mixed.** " + ", ".join(f"{k}: {v}" for k, v in n_["kinds"].items()) + ". "
      f"For HN, `text` is the linked page, not a summary. Newsletter excerpts are cut at {fmt(n_['cut_at_chars'])} characters ({fmt(n_['at_cut'])} at the cut). "
      f"All {fmt(sum(n_['empty_titles_by_family'].values()))} Bluesky posts have an empty title; use the text.")
    w("")

    # ---- 6. themes
    w("## 6. Themes (grouped by a model)")
    w("")
    w(f"{sum(Th[l]['themes_in_file'] for l in LENSES)} themes: " + ", ".join(f"{l} {Th[l]['themes_in_file']}" for l in LENSES) + ". "
      "Each lens has one theme named \"Other\" with no key: " + ", ".join(f"{l} {Th[l]['other_theme'][0]['count']}" for l in LENSES) + " items. "
      "The README mentions only the news one.")
    w("")
    w(f"Checks by code: every theme count and every `by_period` in the files matches the item dates "
      f"({'yes' if all(Th[l]['count_matches_file'] and Th[l]['by_period_matches_file'] for l in LENSES) else 'NO'}). "
      f"No item is in two themes. One research item is in no theme: {', '.join(u['id'] + ' (' + u['source'] + ', ' + u['date'] + ')' for u in Th['research']['unassigned'])}.")
    w("")
    w("Shares below are within lens and half-year. A cell with fewer than "
      f"{SMALL_N} items in the denominator is marked with *. \"2025 vs 2026\" is the like-for-like test (talks: all talks; research: venue papers only); "
      "up or down means |z| >= 2.")
    w("")
    for lens in ["talks", "research"]:
        w(f"### {lens.capitalize()}")
        w("")
        hdr_n = {p: Tm["per_half"][lens][p] for p in PERIODS}
        heads = ["Key", "Theme", "Items"] + [f"{p} (n={fmt(hdr_n[p])})" for p in PERIODS] + ["2025 vs 2026"]
        if lens == "research":
            heads += ["arXiv share"]
        rows = []
        for e in Th[lens]["themes"]:
            cells = []
            for p in PERIODS:
                c = e["share_by_period"].get(p)
                cells.append((pct(c["share"]) + ("*" if c["small_n"] else "")) if c else "")
            lf = e["like_for_like_2025_vs_2026"]
            r = [e["key"], esc(e["name"], 60), fmt(e["count"])] + cells + [f"{pct(lf['a']['share'])} to {pct(lf['b']['share'])}, {lf['verdict']}"]
            if lens == "research":
                r.append(pct(e["arxiv_share"], 0))
            rows.append(r)
        w(table(heads, rows))
        w("")
    w("### News")
    w("")
    wk = list(Tm["news_per_week"].keys())
    rows = []
    for e in Th["news"]["themes"]:
        mix_ = ", ".join(f"{k} {v}" for k, v in e["source_mix"].items())
        rows.append([e["key"], esc(e["name"], 60), fmt(e["count"]), pct(e["share_of_lens"]), mix_, fmt(e["hn_points_median"])])
    w(table(["Key", "Theme", "Items", "Share of news", "Made of", "Median HN points"], rows))
    w("")
    w(f"All news is 2026-H2, so `by_period` says nothing for news. Use weeks (per-theme weekly counts are in profile.json). "
      f"All {fmt(Th['news']['bluesky_in_other'])} Bluesky posts sit in news \"Other\", so no Bluesky post reaches a theme or a current.")
    w("")
    w("### Themes that look shaped by sampling")
    w("")
    rows = [[f["lens"], f["key"], esc(f["name"], 60), fmt(f["count"]), f["why"], f["effect"]] for f in Th["sampling_flags"]]
    w(table(["Lens", "Key", "Theme", "Items", "Why", "Effect on a timeline"], rows))
    w("")
    w(f"Research themes, 2026-H1 to 2026-H2: all items vs venue papers only (venue n in 2026-H2 = {fmt(Tm['research_source_mix_by_half']['2026-H2']['n'] - Tm['research_source_mix_by_half']['2026-H2']['sources']['arXiv cs.HC']['k'])}). "
      "When the two columns disagree in sign, the change comes from adding arXiv.")
    w("")
    rows = [[m["key"], esc(m["name"], 55), f"{pct(m['all_2026H1'])} to {pct(m['all_2026H2'])}", f"{m['change_all_pts']:+.1f}",
             f"{pct(m['venue_2026H1'])} to {pct(m['venue_2026H2'])}", f"{m['change_venue_pts']:+.1f}"] for m in Th["research_share_change_2026H1_to_H2"][:10]]
    w(table(["Key", "Theme", "All items", "pts", "Venue only", "pts"], rows))
    w("")

    # ---- 7. currents
    w("## 7. Currents (grouped by a model)")
    w("")
    w(f"{Cu['n']} currents use {Cu['themes_used']} of {Cu['themes_total']} themes. The three left out are the three \"Other\" themes. "
      f"No theme is in two currents ({len(Cu['theme_overlaps'])} overlaps), so each item is in at most one current and current sizes add up. "
      "Counts and `by_period` in currents.json match the themes (checked by code: "
      f"{'yes' if all(c['counts_match_file'] and c['by_period_matches_file'] for c in Cu['currents']) else 'NO'}).")
    w("")
    w("Lens patterns: " + ", ".join(f"{k} {v}" for k, v in Cu["lens_pattern"].items()) + ". Model labels: " + ", ".join(f"{k} {v}" for k, v in Cu["trajectory_labels"].items()) + ".")
    w("")
    rows = []
    for c in Cu["currents"]:
        cnt = c["counts_via_themes"]
        lf = c["like_for_like_2025_vs_2026"]
        lfs = "; ".join(f"{k.replace('research_venue', 'research')}: {pct(v['a']['share'])} to {pct(v['b']['share'])} ({v['verdict'].split(' ')[0]})" for k, v in lf.items() if v)
        rows.append([c["index"], esc(c["name"], 50), " ".join(f"{k}:{len(v)}" for k, v in c["themes_by_lens"].items() if v),
                     fmt(cnt["talks"]), fmt(cnt["research"]), fmt(cnt["news"]), c["trajectory"], lfs])
    w(table(["#", "Current", "Themes per lens", "Talks", "Research", "News", "Model says", "2025 vs 2026 share (code)"], rows))
    w("")
    rows = [[c["index"], esc(c["name"], 50), ", ".join(c["key_ids"]), f"{c['key_ids_in_current_themes']} of {len(c['key_ids'])}",
             ", ".join(sorted({r['id'] for r in c["ids_cited_in_text"]}, key=lambda x: (x[0], int(x[1:]))))] for c in Cu["currents"]]
    w(table(["#", "Current", "Key ids", "Key ids inside its own themes", "Ids cited in its text"], rows))
    w("")
    tcx = Cu["trajectory_check"]
    w(f"**The trajectory labels are the model's reading, not a measurement.** {tcx['rising']} currents are labelled rising. "
      f"In a like-for-like test (share of talks 2025 vs 2026; share of venue papers 2025 vs 2026) {tcx['rising_confirmed_like_for_like']} of them rises in any lens. "
      f"{tcx['rising_with_share_gain_2026H1_to_H2']} gain share from 2026-H1 to 2026-H2, where research is mostly arXiv and talks are one November conference. "
      "All verdicts (label -> code): " + ", ".join(f"{k}: {v}" for k, v in tcx["verdict_counts"].items()) + ". "
      "Some text in currents.json repeats raw counts across 2026-H1 and 2026-H2 (see the arXiv trap in section 9). "
      "A page can show the label, but should print the measured share change next to it.")
    w("")
    cv = Cu["coverage"]
    w("**Items in no current:** " + ", ".join(f"{l} {fmt(cv[l]['in_no_current'])} of {fmt(cv[l]['items'])} ({pct(cv[l]['in_no_current_share'])})" for l in LENSES)
      + ". These are the \"Other\" themes plus the one unassigned research item. A third of news is outside every current.")
    w("")
    ir = Cu["id_refs"]
    w(f"**Ids cited in the current texts.** {fmt(ir['total_refs'])} references like (T729) to {fmt(ir['distinct_ids'])} distinct items "
      f"({', '.join(f'{k} {v}' for k, v in ir['by_lens'].items())}), in the fields " + ", ".join(f"`{k}` {v}" for k, v in ir["by_field"].items())
      + f". All exist ({len(ir['missing_ids'])} missing). {len(ir['outside_current_themes'])} cited items belong to a different current than the one that cites them: "
      + ", ".join(f"{i} in \"{n}\"" for i, n in ir["outside_current_themes"]) + ". "
      f"Together with `key_ids` that makes {fmt(ir['union_with_key_ids'])} hand-picked items: a ready reading list per current. The `reading` paragraph cites no ids.")
    w("")
    sw = Cu["sorted_week"]
    w(f"**The sorted week** (`{sw['file']}`) has {sw['sorted_blocks']} blocks named after currents (all names match; \"{', '.join(sw['currents_without_a_block'])}\" has none) "
      f"and {len(sw['new_candidates'])} candidate new currents: " + "; ".join(f"\"{c['name']}\" ({c['items']} items)" for c in sw["new_candidates"]) + ". "
      f"Items have only {', '.join(sw['item_fields'])}, no ids. {fmt(sw['items_matched_to_news_jsonl'])} of {fmt(sw['items_total'])} items match news.jsonl "
      f"(by url, HN link or title), dated {sw['matched_date_range'][0]} to {sw['matched_date_range'][1]}; the other {fmt(sw['items_total'] - sw['items_matched_to_news_jsonl'])} are HN stories "
      f"not in news.jsonl (they come from `{sw['pulse_pointer']}`, which was not copied). "
      f"The week was sorted by a separate model pass: of {fmt(sw['matched_items_in_sorted_blocks'])} matched items in current blocks, the theme route puts "
      + ", ".join(f"{v} in {k}" for k, v in sw["sorted_block_items_theme_says"].items()) + ".")
    w("")

    # ---- 8. vocabulary
    vt, vb = Vo["titles"], Vo["bigrams"]
    w("## 8. Cross-lens links that cost nothing")
    w("")
    w("Method: " + Vo["method"])
    w("")
    w(f"{fmt(vt['shared_count'])} words appear in all three lenses at least 3 times; {fmt(vb['shared_count'])} two-word phrases appear in all three at least twice. "
      "Titles share a small core vocabulary and then split.")
    w("")
    rows = [[x["term"], pct(x["talks_pct"] / 100), pct(x["research_pct"] / 100), pct(x["news_pct"] / 100)] for x in vt["shared_top"][:20]]
    w(table(["Word in title", "Talks", "Research", "News"], rows))
    w("")
    w("Shared phrases (all three lenses): " + ", ".join(f"\"{x['term']}\"" for x in vb["shared_top"]) + ".")
    w("")
    for k, v in vb["pairwise_shared"].items():
        w(f"- Phrases shared by {k.replace('+', ' and ')} ({v['count']}): " + ", ".join(x["term"] for x in v["top"][:12]) + ".")
    w("")
    rows = [[l, ", ".join(x["term"] for x in vt["distinctive_top"][l][:12]), ", ".join(x["term"] for x in vb["distinctive_top"][l][:8])] for l in LENSES]
    w(table(["Lens", "Words most typical of it", "Phrases most typical of it"], rows))
    w("")
    w("Other free links: the currents tie themes across lenses (" + f"{Cu['cross_lens_theme_links']['pairs']} cross-lens theme pairs share a current); "
      "talk speakers and organisations (section 5); HN linked sites (section 4); the cited ids (section 7); "
      f"{P['integrity']['research_duplicate_titles']['groups']} research papers that exist as both arXiv preprint and venue paper.")
    w("")

    # ---- 9. traps
    w("## 9. What the data cannot support")
    w("")
    rows = [[t["trap"], t["numbers"], t["instead"]] for t in P["traps"]]
    w(table(["Trap", "The numbers", "What a page should do instead"], rows))
    w("")

    # ---- 10. integrity
    it = P["integrity"]
    w("## 10. Integrity checks")
    w("")
    rows = [[l, fmt(it[l]["items"]), fmt(it[l]["unique_ids"]), fmt(it[l]["unique_urls"]), fmt(it[l]["empty_titles"]), fmt(it[l]["empty_text"]), fmt(it[l]["repeated_nonempty_titles"])] for l in LENSES]
    w(table(["Lens", "Items", "Unique ids", "Unique urls", "Empty titles", "Empty text", "Repeated titles"], rows))
    w("")
    d = it["research_duplicate_titles"]
    w(f"The {d['groups']} repeated research titles are the same paper twice: " + ", ".join(f"{k} {v}" for k, v in d["by_source_pair"].items())
      + f". The model put {d['groups_put_in_same_theme_by_model']} of {d['groups']} pairs in the same theme. Dedupe by title when counting papers.")
    w("")
    w("Input files and hashes are in `profile.json` under `meta.inputs`.")
    w("")
    return "\n".join(L)


if __name__ == "__main__":
    OUT_MD.write_text(render(P))
    print(f"wrote {OUT_MD.relative_to(ROOT)}")
