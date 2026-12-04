#!/usr/bin/env python3
"""Reading With Receipts (proposal 07): the model's own reading of the field, with every claim it makes
checked by code where the data allows, and every item it cites one click from its source.

Reads   data/currents.json            the model's text: reading, line, industry, research, gap, trajectory(_why), key
        data/derived/items.json       every item (title, link, date, source, theme, current)
        data/derived/abstracts.json   first lines of the abstracts of cited and key papers (for the item cards)
        data/derived/currents_index.json  only to cross-check counts
Writes  proposals/07-reading-receipts/data.json

Every number the page shows is computed here, or in the page's script from what is written here.

The claims. The spans of text that make a checkable claim, and which theme or word each one is about, were picked by
the model that built this page (Claude), from the model's text and the theme names, and typed into the CLAIMS table
below. No person checked that table. Everything else is computed: the build asserts that every span occurs exactly
once in its field, that every number the table says a span claims really is in the span (and that no other number
is), then counts the items, computes the shares and tests, and sets the verdict by the rules in check_* below.

Verdicts (five classes). Holds: the counts agree and the share moves the way the words say. Partly holds: one part
agrees and one does not. Not shown like for like: the counts are right, but the rise they suggest is not there in
shares (within noise, or mostly arXiv preprints). Not as written: the data contradict the words (the share moved the
other way beyond noise, or a stated fact is wrong). Cannot be checked: a reading, a number from a title, a grouping.
A count that is off moves a verdict one step down: holds becomes partly, not shown becomes not as written.

Tests (the same as scripts/profile.py and proposal 02 Rising, Honestly):
- A share is items in the theme / all items of that lens in that period. Two shares are compared with a
  two-proportion z score; |z| >= 2 counts as a change beyond noise. 95% intervals are Wilson intervals.
- Talks: the shares in the half-years the claim names.
- Research: half-years hold different venues (2025-H1 and 2026-H1 are mostly CHI, 2026-H2 is mostly arXiv and UIST),
  and arXiv was collected only for the last months. So the verdict on a research trend uses the like-for-like test:
  venue papers only, 2025 against 2026, the same six venues both years. The venue-only shares of the named
  half-years and the arXiv count are printed beside it.
- The model's trajectory labels: like-for-like 2025 against 2026, talks (all) and venue papers, as in 02.

Run: .venv/bin/python proposals/07-reading-receipts/build.py
"""
import collections
import datetime as dt
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from common import DATA, DERIVED, PERIODS, load_currents, load_themes  # noqa: E402
from space import feature_title, load_derived  # noqa: E402

ID_RE = re.compile(r"\b[TRN]\d+\b")          # the id pattern of scripts/profile.py (ID_REF)
LENS_CODE = {"talks": 0, "research": 1, "news": 2}
Z = 2.0                                       # |z| at or above this is a change beyond noise
ABSENT_SHARE = 0.01                           # an absence claim holds when at most 1 in 100 items of the lens match
PRESENT_SHARE = 0.01                          # a presence claim holds when at least 1 in 100 items of the lens match
NEARLY_NONE = 2                               # "almost none" / "nearly absent": at most this many items
MOST = 0.5                                    # "most": more than half
CI_Z = 1.96                                   # Wilson intervals at this z
CI_LEVEL = round(100 * math.erf(CI_Z / math.sqrt(2)))   # the level that z gives, for the page's captions (95)
assert CI_LEVEL == 95


# ------------------------------------------------------------------ tests, as in scripts/profile.py
# Copied, not imported: importing scripts/profile.py runs the whole profile and rewrites data/derived/profile.json.
def wilson(k, n, z=CI_Z):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 4), round(min(1, c + h), 4)]


def two_prop(k1, n1, k2, n2):
    p1, p2 = (k1 / n1 if n1 else 0), (k2 / n2 if n2 else 0)
    pp = (k1 + k2) / (n1 + n2) if (n1 + n2) else 0
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)) if n1 and n2 and 0 < pp < 1 else 0
    z = (p2 - p1) / se if se else 0.0
    return {"k1": k1, "n1": n1, "k2": k2, "n2": n2, "p1": round(p1, 4), "p2": round(p2, 4), "z": round(z, 2),
            "move": "up" if z >= Z else ("down" if z <= -Z else "flat")}


# ------------------------------------------------------------------ formatting (plain words, no em dashes)
def n_(x):
    return f"{x:,}"


def pc(k, n):
    return f"{100 * k / n:.1f}%" if n else "n/a"


def of_(k, n):
    """'41 of 375': a count with its n, in plain words"""
    return f"{n_(k)} of {n_(n)}"


SHARE_WORD = {"up": "share rose", "down": "share fell", "flat": "share within noise"}
PICKED = "Which theme each phrase means was picked by the model that built this page (Claude), not checked by a person."


def zt(z):
    return f"z {z:+.1f}".replace("+-", "-")


def day(s):
    d = dt.date.fromisoformat(s)
    return f"{d.day} {d.strftime('%b')} {d.year}"


def move_words(t):
    """'20 of 375 (5.3%) to 65 of 914 (7.1%), within noise (z +1.2)'"""
    tail = {"up": "a rise beyond noise", "down": "a fall beyond noise", "flat": "within noise"}[t["move"]]
    return f"{of_(t['k1'], t['n1'])} ({pc(t['k1'], t['n1'])}) to {of_(t['k2'], t['n2'])} ({pc(t['k2'], t['n2'])}), {tail} ({zt(t['z'])})"


# ------------------------------------------------------------------ load
items, abstracts, _news_text = load_derived()
BY = {it["id"]: it for it in items}
THEMES = load_themes()
CUR = load_currents()
CURRENTS = CUR["currents"]
CI = json.load(open(DERIVED / "currents_index.json"))

LENS_ITEMS = {L: [it for it in items if it["lens"] == L] for L in ("talks", "research", "news")}
assert [len(LENS_ITEMS[L]) for L in ("talks", "research", "news")] == [1359, 2591, 957]
assert len(CURRENTS) == 14 and len(THEMES) == 59

is_venue = lambda it: it["lens"] == "research" and it["source_kind"] == "venue paper"   # noqa: E731
is_arxiv = lambda it: it["lens"] == "research" and it["source_kind"] == "preprint"      # noqa: E731
year = lambda it: it["date"][:4]                                                          # noqa: E731

DEN = {L: collections.Counter(it["period"] for it in LENS_ITEMS[L]) for L in LENS_ITEMS}
VDEN = collections.Counter(it["period"] for it in LENS_ITEMS["research"] if is_venue(it))
LFL_DEN = {"talks": collections.Counter(year(it) for it in LENS_ITEMS["talks"]),
           "venue": collections.Counter(year(it) for it in LENS_ITEMS["research"] if is_venue(it))}
assert dict(DEN["talks"]) == {"2025-H1": 375, "2025-H2": 17, "2026-H1": 914, "2026-H2": 53}
assert dict(DEN["research"]) == {"2025-H1": 421, "2025-H2": 173, "2026-H1": 754, "2026-H2": 1243}
assert (LFL_DEN["talks"]["2025"], LFL_DEN["talks"]["2026"], LFL_DEN["venue"]["2025"], LFL_DEN["venue"]["2026"]) == (392, 967, 594, 1002)
for L in ("talks", "research", "news"):
    for p, n in CI["denominators"]["by_period"][L].items():
        assert DEN[L][p] == n, (L, p)
VENUES = sorted({it["source_label"] for it in LENS_ITEMS["research"] if is_venue(it)})
NOV = sorted({(it["source_label"], it["month"]) for it in LENS_ITEMS["talks"] if it["period"] == "2026-H2"})
assert NOV == [("CODE 2026", "2026-11")], NOV          # 2026-H2 talks are one event in one month: "November"
NOV_EVENT = NOV[0][0]


def top_venue(period):
    c = collections.Counter(it["source_label"] for it in LENS_ITEMS["research"] if it["period"] == period and is_venue(it))
    v, k = c.most_common(1)[0]
    return v, k, sum(c.values())


def venue_mix_line(periods):
    parts = []
    for q in periods:
        v, k, n = top_venue(q)
        parts.append(f"in {q} mostly {v} ({n_(k)} of {n_(n)})")
    return ("Each half-year holds different venues: venue papers " + ", ".join(parts)
            + f". So the verdict compares 2025 with 2026, the same {len(VENUES)} venues both years.")


def plabel(lens, period):
    return "November" if lens == "talks" and period == "2026-H2" else period

assert len(VENUES) == 6
# abstracts are cut at a fixed length in the data: the longest one, and how many reach it
ABS_LEN = [len(a) for a in abstracts.values() if a]
ABSTRACT_CAP = max(ABS_LEN)
ABSTRACT_CAP_N = sum(1 for x in ABS_LEN if x == ABSTRACT_CAP)
assert (ABSTRACT_CAP, ABSTRACT_CAP_N, len(ABS_LEN)) == (700, 2539, 2572), (ABSTRACT_CAP, ABSTRACT_CAP_N, len(ABS_LEN))
ARXIV_DATES = sorted(it["date"] for it in LENS_ITEMS["research"] if is_arxiv(it))
NEWS_DATES = sorted(it["date"] for it in LENS_ITEMS["news"])
NEWS_DAYS = (dt.date.fromisoformat(NEWS_DATES[-1]) - dt.date.fromisoformat(NEWS_DATES[0])).days + 1

theme_items = collections.defaultdict(list)
for it in items:
    if it["theme"]:
        theme_items[it["theme"]].append(it)
for k, t in THEMES.items():
    assert len(theme_items[k]) == t["count"], k
CURRENT_OF_THEME = {}
for ci, c in enumerate(CURRENTS):
    for k in c["themes"]:
        assert k not in CURRENT_OF_THEME
        CURRENT_OF_THEME[k] = ci
OTHER = {k for k, t in THEMES.items() if t["name"] == "Other"}
assert OTHER == {"talks:9", "research:8", "news:0"}

# titled talks: only these can contain a word
TALK_TITLE = {it["id"]: feature_title(it) for it in LENS_ITEMS["talks"] if (it["title"] or "").strip()}
TITLED_YEAR = collections.Counter(BY[i]["date"][:4] for i in TALK_TITLE)
assert len(TALK_TITLE) == 1339 and (TITLED_YEAR["2025"], TITLED_YEAR["2026"]) == (390, 949)


def tname(k):
    return THEMES[k]["name"]


def tcount(k, period=None, pred=None):
    return sum(1 for it in theme_items[k] if (period is None or it["period"] == period) and (pred is None or pred(it)))


def signal_key(it):
    v = it["views"] if it["lens"] == "talks" else (it["cites"] if it["lens"] == "research" else it["hn_points"])
    return (0 if v is None else 1, v or 0)


def order(ids):
    """Venue papers before preprints, then the signal (views, cites or points), then newest first."""
    its = [BY[i] for i in ids]
    its.sort(key=lambda it: it["date"], reverse=True)
    its.sort(key=signal_key, reverse=True)
    its.sort(key=lambda it: 1 if is_arxiv(it) else 0)
    return [it["id"] for it in its]


ORDER_NOTE = {"talks": "most watched first", "research": "venue papers first, most cited first; then arXiv, newest first",
              "news": "most points first", "mixed": "most watched, most cited or most points first"}


def theme_set(k, period=None, label=None, pred=None):
    ids = [it["id"] for it in theme_items[k] if (period is None or it["period"] == period) and (pred is None or pred(it))]
    lens = THEMES[k]["lens"]
    return {"label": label or tname(k), "ids": order(ids), "order": ORDER_NOTE[lens], "model": True}


def lfl(ids_or_items, lens):
    """like-for-like share, 2025 against 2026: talks all, research venue papers only"""
    its = [BY[i] if isinstance(i, str) else i for i in ids_or_items]
    if lens == "talks":
        c = collections.Counter(year(it) for it in its if it["lens"] == "talks")
        d = LFL_DEN["talks"]
    else:
        c = collections.Counter(year(it) for it in its if is_venue(it))
        d = LFL_DEN["venue"]
    return two_prop(c["2025"], d["2025"], c["2026"], d["2026"])


# ------------------------------------------------------------------ the claims: picked by the model that built this page
# (Claude) from the model's text and the theme names, typed in here, not checked by a person.
# where: "reading" or a current index. field: the field of currents.json. span: the exact words.
# For count claims, "n" lists (theme, half-year, number) for every number the span states; "den" a stated total;
# "zero" (theme, half-year, words) for "none"/"did not appear"; "few" (theme, half-year, words) for "nearly absent".
# "move": what the words claim between the two half-years in "test": up, flat or peak.
CLAIMS = [
    # ---- the opening reading paragraph (it cites no ids; these are the checks that bear on it)
    dict(where="reading", field="reading", span="builders defined agents, RAG and MCP", kind="words", move="present",
         words={"agent": r"agents?", "RAG": r"rag", "MCP": r"mcp"}),
    dict(where="reading", field="reading", span="HCI studied prompts, co-writing and trust in one-on-one chat", kind="themes_years",
         move="present", themes={"prompts": "research:4", "co-writing": "research:0", "trust": "research:11"}),
    dict(where="reading", field="reading", span="By 2026 the builders' unit had become the harness, the factory and the fleet",
         kind="words", move="up", words={"harness": r"harness(?:es)?", "factory": r"factor(?:y|ies)", "fleet": r"fleets?"}, nums=[2026]),
    dict(where="reading", field="reading", span="HCI moved to oversight, proactive and group settings, friction and relational care",
         kind="themes_years", move="up", themes={"oversight": "research:9", "proactive settings": "research:1", "group settings": "research:14",
                                                 "friction": "research:18", "relational care": "research:13"}),
    dict(where="reading", field="reading", span="both arrived at the same bottleneck: humans understanding and checking what machines produce",
         kind="current_years", current=0, move="up"),
    dict(where="reading", field="reading", span="Late 2026 news adds a third voice of refusal, deskilling grief, telemetry distrust and bubble talk",
         kind="news_voices", themes={"refusal": "news:11", "deskilling grief": "news:8", "telemetry distrust": "news:10", "bubble talk": "news:6"},
         nums=[2026]),
    dict(where="reading", field="reading", span="which neither the conference stage nor the papers yet fully reflect", kind="voices_grouping",
         themes={"refusal": "news:11", "deskilling grief": "news:8", "telemetry distrust": "news:10", "bubble talk": "news:6"}),
    dict(where="reading", field="reading",
         span="talks cluster at conference dates, so 2025-H2 and 2026-H2 are thin; research 2026-H2 includes recent arXiv preprints; and news covers only the last 90 days",
         kind="sampling", nums=[90]),

    # ---- 0 Generation is cheap, understanding is expensive
    dict(where=0, field="industry", span="12 rules against shipping slop", kind="title_number", id="T1319", say="12"),
    dict(where=0, field="industry", span="Cognition's 40x merged PRs", kind="title_search", pattern=r"40x", say="40x"),
    dict(where=0, field="trajectory_why", span="Talks on review and slop kept going in the November talks (9 of 51)", kind="count",
         lens="talks", n=[("talks:13", "2026-H2", 9)], den=("2026-H2", 51), move="none"),
    dict(where=0, field="trajectory_why", span="when most themes had almost none", kind="most_none", period="2026-H2"),
    dict(where=0, field="trajectory_why", span="Research on agent oversight went from 20 papers in 2026-H1 to 90 in 2026-H2", kind="count",
         lens="research", n=[("research:9", "2026-H1", 20), ("research:9", "2026-H2", 90)], move="up", test=("2026-H1", "2026-H2")),
    dict(where=0, field="trajectory_why", span="news has 57 recent stories on harnesses and review", kind="news", n=[("news:3", 57)]),

    # ---- 1 Who decides what 'good' means?
    dict(where=1, field="trajectory_why", span="Talks on evals held steady (35 papers in 2025-H1, 59 in 2026-H1, none in the November talks)",
         kind="count", lens="talks", n=[("talks:2", "2025-H1", 35), ("talks:2", "2026-H1", 59)], zero=[("talks:2", "2026-H2", "none")],
         move="flat", test=("2025-H1", "2026-H1")),
    dict(where=1, field="trajectory_why", span="Research on evals and on simulated participants both rose sharply (57 and 79 papers in 2026-H2)",
         kind="count", lens="research", n=[("research:12", "2026-H2", 57), ("research:6", "2026-H2", 79)], move="up", test=("2026-H1", "2026-H2")),

    # ---- 2 Show your work: calibrated reliance
    dict(where=2, field="trajectory_why", span="Vertical-AI talks peaked in 2026-H1 (50) and did not appear in November", kind="count", lens="talks",
         n=[("talks:12", "2026-H1", 50)], zero=[("talks:12", "2026-H2", "did not appear")], move="peak", test=("2025-H1", "2026-H1")),
    dict(where=2, field="trajectory_why", span="Research on reliance went from 23 to 66 papers", kind="count", lens="research",
         n=[("research:11", "2026-H1", 23), ("research:11", "2026-H2", 66)], move="up", test=("2026-H1", "2026-H2")),
    dict(where=2, field="trajectory_why", span="accessibility research stayed at 53, then 44", kind="count", lens="research",
         n=[("research:7", "2026-H1", 53), ("research:7", "2026-H2", 44)], move="flat", test=("2026-H1", "2026-H2")),

    # ---- 3 Whose side is the assistant on?
    dict(where=3, field="industry", span="Stage talks barely touch this", kind="grouping", lens="talks"),
    dict(where=3, field="trajectory_why", span="Sycophancy and dark-pattern papers rose from 5 to 16 to 22", kind="count", lens="research",
         n=[("research:19", "2025-H1", 5), ("research:19", "2026-H1", 16), ("research:19", "2026-H2", 22)], move="up", test=("2025-H1", "2026-H2")),
    dict(where=3, field="trajectory_why", span="Recent news has 29 telemetry and trust stories and 25 state-power stories", kind="news",
         n=[("news:10", 29), ("news:13", 25)]),
    dict(where=3, field="trajectory_why", span="with none in talks", kind="grouping", lens="talks"),

    # ---- 4 Who does the thinking?
    dict(where=4, field="gap", span="Productive friction has almost no presence on stage", kind="absent_search", lens="talks",
         pattern=r"friction", word="friction"),
    dict(where=4, field="trajectory_why", span="Friction papers went from 4 and 8 to 34 in 2026-H2", kind="count", lens="research",
         n=[("research:18", "2025-H1", 4), ("research:18", "2026-H1", 8), ("research:18", "2026-H2", 34)], move="up", test=("2025-H1", "2026-H2")),
    dict(where=4, field="trajectory_why", span="Education papers reached 93", kind="count", lens="research",
         n=[("research:2", "2026-H2", 93)], move="up", test=("2026-H1", "2026-H2")),
    dict(where=4, field="trajectory_why", span="news added 30 deskilling and 28 refusal stories", kind="news", n=[("news:8", 30), ("news:11", 28)]),

    # ---- 5 100x faster, but not the company
    dict(where=5, field="industry", span="Survey data from 400+ orgs", kind="title_number", id="T882", say="400+"),
    dict(where=5, field="trajectory_why", span="Talks rose from 41 to 66 with 5 in November", kind="count", lens="talks",
         n=[("talks:1", "2025-H1", 41), ("talks:1", "2026-H1", 66), ("talks:1", "2026-H2", 5)], move="up", test=("2025-H1", "2026-H1")),
    dict(where=5, field="trajectory_why", span="research stayed flat at 16, 23 and 24", kind="count", lens="research",
         n=[("research:17", "2025-H1", 16), ("research:17", "2026-H1", 23), ("research:17", "2026-H2", 24)], move="flat", test=("2025-H1", "2026-H2")),
    dict(where=5, field="trajectory_why", span="the bubble debate dominates recent news (46 stories)", kind="rank", theme="news:6", count=46, period=None),

    # ---- 6 Beyond the prompt box
    dict(where=6, field="trajectory_why", span="Research on intent interfaces kept growing (35, 61, 82)", kind="count", lens="research",
         n=[("research:4", "2025-H1", 35), ("research:4", "2026-H1", 61), ("research:4", "2026-H2", 82)], move="up", test=("2025-H1", "2026-H2")),
    dict(where=6, field="trajectory_why", span="The UX and MCP talks peaked in 2026-H1 (33 and 47) and were nearly absent in November", kind="count",
         lens="talks", n=[("talks:14", "2026-H1", 33), ("talks:8", "2026-H1", 47)],
         few=[("talks:14", "2026-H2", "nearly absent"), ("talks:8", "2026-H2", "nearly absent")], move="peak", test=("2025-H1", "2026-H1")),

    # ---- 7 AI in the room
    dict(where=7, field="trajectory_why", span="Research on situated assistants jumped to 117 papers in 2026-H2", kind="count", lens="research",
         n=[("research:1", "2026-H2", 117)], move="up", test=("2026-H1", "2026-H2")),
    dict(where=7, field="trajectory_why", span="group work rose steadily to 37", kind="count", lens="research",
         n=[("research:14", "2026-H2", 37)], move="up", test=("2026-H1", "2026-H2")),
    dict(where=7, field="trajectory_why", span="voice talks held at 19 and then 25", kind="count", lens="talks",
         n=[("talks:16", "2025-H1", 19), ("talks:16", "2026-H1", 25)], move="flat", test=("2025-H1", "2026-H1")),

    # ---- 8 Whose voice survives co-creation?
    dict(where=8, field="research", span="The largest research cluster", kind="rank", theme="research:0", count=None, period=None),
    dict(where=8, field="trajectory_why", span="Co-creation papers reached 94 in 2026-H2, the biggest research theme", kind="rank", theme="research:0",
         count=94, period="2026-H2"),
    dict(where=8, field="trajectory_why", span="Generative-media talks were flat at 13 and then 32", kind="count", lens="talks",
         n=[("talks:15", "2025-H1", 13), ("talks:15", "2026-H1", 32)], move="flat", test=("2025-H1", "2026-H1")),

    # ---- 9 Context is the new code
    dict(where=9, field="industry", span="deleting 95% of skills", kind="title_number", id="T603", say="95%"),
    dict(where=9, field="trajectory_why", span="Context and retrieval talks spiked in 2026-H1 (67 and 56), then had 1 each in November", kind="count",
         lens="talks", n=[("talks:7", "2026-H1", 67), ("talks:3", "2026-H1", 56), ("talks:7", "2026-H2", 1), ("talks:3", "2026-H2", 1)],
         move="up", test=("2025-H1", "2026-H1")),
    dict(where=9, field="trajectory_why", span="Research on grounded sensemaking is still climbing (85)", kind="count", lens="research",
         n=[("research:5", "2026-H2", 85)], move="up", test=("2026-H1", "2026-H2")),

    # ---- 10 Care without a clinic
    dict(where=10, field="industry", span="Almost absent on stage", kind="grouping", lens="talks"),
    dict(where=10, field="trajectory_why", span="Care papers rose to 77 and companion papers to 52 in 2026-H2", kind="count", lens="research",
         n=[("research:3", "2026-H2", 77), ("research:13", "2026-H2", 52)], move="up", test=("2026-H1", "2026-H2")),
    dict(where=10, field="trajectory_why", span="while the talks barely registered the topic", kind="grouping", lens="talks"),

    # ---- 11 No rogue agents, only unsandboxed ones
    dict(where=11, field="research", span="The research lens is thin here", kind="grouping", lens="research"),
    dict(where=11, field="gap", span="HCI has barely studied how people understand, grant and revoke agent permissions", kind="absent_search",
         lens="research", pattern=r"permission", word="permission"),
    dict(where=11, field="trajectory_why", span="Security talks tripled from 20 to 65", kind="count", lens="talks",
         n=[("talks:5", "2025-H1", 20), ("talks:5", "2026-H1", 65)], move="up", test=("2025-H1", "2026-H1")),
    dict(where=11, field="trajectory_why",
         span="Recent news added 31 security stories, 20 containment-failure stories and 29 on sabotage and safety culture", kind="news",
         n=[("news:7", 31), ("news:16", 20), ("news:9", 29)]),

    # ---- 12 Machines that improve themselves and make discoveries
    dict(where=12, field="industry", span="A thousand Claude agents formalized Fermat's Last Theorem", kind="title_number", id="T1315", say="1,000", nums=[]),
    dict(where=12, field="research", span="The HCI lens is largely silent", kind="grouping", lens="research"),
    dict(where=12, field="trajectory_why", span="Self-improvement talks nearly quadrupled from 17 to 66", kind="count", lens="talks",
         n=[("talks:4", "2025-H1", 17), ("talks:4", "2026-H1", 66)], move="up", test=("2025-H1", "2026-H1")),
    dict(where=12, field="trajectory_why",
         span="Recent news has 51 machine-science stories, 64 frontier-release stories and 18 archive and reverse-engineering stories",
         kind="news", n=[("news:4", 51), ("news:1", 64), ("news:17", 18)]),
    dict(where=12, field="trajectory_why", span="none matched in research", kind="grouping", lens="research"),

    # ---- 13 Stop renting intelligence
    dict(where=13, field="industry", span="Revolut cut AI coding costs 90% with self-hosted models", kind="title_number", id="T460", say="90%"),
    dict(where=13, field="industry", span="tiny fine-tuned on-device models go from 46% to 90%", kind="title_number", id="T635", say="46% to 90%"),
    dict(where=13, field="research", span="The HCI lens is notably missing here", kind="grouping", lens="research"),
    dict(where=13, field="trajectory_why", span="Open-model talks went from 5 to 35", kind="count", lens="talks",
         n=[("talks:17", "2025-H1", 5), ("talks:17", "2026-H1", 35)], move="up", test=("2025-H1", "2026-H1")),
    dict(where=13, field="trajectory_why", span="tokenomics talks from 13 to 48", kind="count", lens="talks",
         n=[("talks:10", "2025-H1", 13), ("talks:10", "2026-H1", 48)], move="up", test=("2025-H1", "2026-H1")),
    dict(where=13, field="trajectory_why", span="Recent news adds 63 open-weights stories and 21 outage and pricing stories", kind="news",
         n=[("news:2", 63), ("news:15", 21)]),
]

LABEL = {  # the chip text per reason
    "holds": "Holds", "count_holds": "Count holds", "partly": "Partly holds", "arxiv": "Inflated by arXiv",
    "more_talks": "Inflated by more talks", "fell": "Share fell", "rose": "Share rose", "flat": "Share flat",
    "counts_fell": "Counts right, share fell", "counts_rose": "Counts right, share rose",
    "count_off": "Count is off", "not_largest": "Not the largest", "title": "From the title", "grouping": "Grouping only",
    "no_baseline": "No earlier news", "peak": "Peak not testable", "not_absent": "Not absent", "not_most": "Not most",
    "not_present": "Not present", "reading": "A reading, not a count",
}
# five classes: holds, partly, unshown (not shown like for like: counts right, the trend not there in shares),
# not (not as written: the data contradict the words), cannot (cannot be checked)
CLASS = {"holds": "holds", "count_holds": "holds", "partly": "partly",
         "arxiv": "unshown", "more_talks": "unshown", "flat": "unshown",
         "fell": "not", "rose": "not", "counts_fell": "not", "counts_rose": "not", "count_off": "not", "not_largest": "not",
         "not_absent": "not", "not_most": "not", "not_present": "not",
         "title": "cannot", "grouping": "cannot", "no_baseline": "cannot", "peak": "cannot", "reading": "cannot"}
CLASSES = ("holds", "partly", "unshown", "not", "cannot")
assert set(CLASS.values()) == set(CLASSES) and set(LABEL) == set(CLASS)


def numbers_in(span):
    """integers the span states, leaving out half-year labels like 2026-H1"""
    s = re.sub(r"\b\d{4}-H[12]\b", " ", span)
    return sorted(int(x.replace(",", "")) for x in re.findall(r"(?<![\w.])\d+(?:,\d{3})*(?!\d)", s))


def combine(reasons):
    """several sub-verdicts (one per theme or word) into one"""
    classes = {CLASS[r] for r in reasons}
    if len(set(reasons)) == 1:
        return reasons[0]
    if classes == {"holds"}:
        return "holds"
    if "holds" in classes or "partly" in classes:
        return "partly"
    if classes <= {"unshown", "not"}:
        # none holds, for different reasons: a contradiction outweighs a trend not shown; name the most common one
        pool = [r for r in reasons if CLASS[r] == "not"] or reasons
        return collections.Counter(pool).most_common(1)[0][0]
    return "partly"


def count_rule(reason, count_ok):
    """A count that is off moves the verdict one step down (holds to partly, not shown to not as written).
    A share that moved against the words with the counts right says so in its chip."""
    if count_ok:
        return {"fell": "counts_fell", "rose": "counts_rose"}.get(reason, reason)
    if CLASS[reason] == "holds":
        return "partly"
    if CLASS[reason] == "unshown":
        return "count_off"
    return reason


# ------------------------------------------------------------------ checks, one function per kind
def check_count(c):
    """A count the text states for a theme and half-year, and the move it claims (up, flat, peak, none)."""
    lens = c["lens"]
    unit = "talks" if lens == "talks" else "papers"
    lines, sets, nums = [], [], {"counts": [], "tests": []}
    themes = list(dict.fromkeys([t for t, _, _ in c["n"]] + [t for t, _, _ in c.get("zero", [])] + [t for t, _, _ in c.get("few", [])]))
    multi = len(themes) > 1
    rows, count_ok = [], True
    for t, p, claimed in c["n"]:
        actual = tcount(t, p)
        ok = actual == claimed
        count_ok &= ok
        nums["counts"].append({"theme": t, "period": p, "claimed": claimed, "actual": actual})
        rows.append([t, plabel(lens, p), n_(claimed), n_(actual), ok])
    for t, p, word in c.get("zero", []):
        actual = tcount(t, p)
        ok = actual == 0
        count_ok &= ok
        nums["counts"].append({"theme": t, "period": p, "claimed": 0, "words": word, "actual": actual})
        rows.append([t, plabel(lens, p), word, n_(actual), ok])
    for t, p, word in c.get("few", []):
        actual = tcount(t, p)
        ok = actual <= NEARLY_NONE
        count_ok &= ok
        nums["counts"].append({"theme": t, "period": p, "claimed": f"at most {NEARLY_NONE}", "words": word, "actual": actual})
        rows.append([t, plabel(lens, p), word, n_(actual), ok])
    if c.get("den"):
        p, claimed = c["den"]
        actual = DEN[lens][p]
        ok = actual == claimed
        count_ok &= ok
        nums["counts"].append({"theme": None, "period": p, "claimed": claimed, "actual": actual, "total": True})
        rows.append([None, f"all {unit}, {plabel(lens, p)}", n_(claimed), n_(actual), ok])
    tnum = {t: i + 1 for i, t in enumerate(themes)}
    if multi:
        lines.append({"h": "Themes (grouped by a model)", "l": [f"{tnum[t]}. {tname(t)}" for t in themes]})
    else:
        lines.append({"h": "Theme (grouped by a model)", "l": [tname(themes[0])]})
    lines.append({"cols": (["Theme"] if multi else []) + ["Half-year", "Text says", "Data has"],
                  "rows": [([str(tnum[r[0]]) if r[0] else ""] if multi else []) + r[1:4] for r in rows],
                  "ok": [r[4] for r in rows]})

    reasons, short = [], None
    if c["move"] == "none":
        t = themes[0]
        p = c["n"][0][1]
        prev = "2026-H1"
        tt = two_prop(tcount(t, prev), DEN[lens][prev], tcount(t, p), DEN[lens][p])
        nums["tests"].append({"theme": t, "periods": [prev, p], **tt})
        reasons = ["holds"]
        lines.append(f"Share of talks, {prev} to {plabel(lens, p)}: {move_words(tt)}.")
        lines.append(f"{plabel(lens, p)} is one event, {NOV_EVENT}, with {n_(DEN[lens][p])} talks, so one talk moves its share by {100 / DEN[lens][p]:.0f} points.")
        short = f"{n_(tcount(t, p))} of {n_(DEN[lens][p])} November talks"
    elif lens == "talks":
        a, b = c["test"]
        for t in themes:
            tt = two_prop(tcount(t, a), DEN["talks"][a], tcount(t, b), DEN["talks"][b])
            nums["tests"].append({"theme": t, "periods": [a, b], **tt})
            if c["move"] in ("up", "peak"):
                r = "holds" if tt["move"] == "up" else ("fell" if tt["move"] == "down" else "more_talks")
            else:
                r = "holds" if tt["move"] == "flat" else ("fell" if tt["move"] == "down" else "rose")
            reasons.append(r)
            lines.append((f"Theme {tnum[t]}, share" if multi else "Share") + f" of talks, {a} to {b}: {move_words(tt)}.")
        if "more_talks" in reasons or (c["move"] in ("up", "peak") and "fell" in reasons):
            lines.append(f"There were more talks: {n_(DEN['talks'][a])} in {a}, {n_(DEN['talks'][b])} in {b}. The count follows the total.")
        if c["move"] == "peak":
            lines.append(f"Here “peaked” is read as a rise in share from {a} to {b}.")
        if any(p == "2026-H2" for _, p, _ in c["n"]) or c.get("zero") or c.get("few"):
            lines.append(f"November is one event, {NOV_EVENT}, with {n_(DEN['talks']['2026-H2'])} talks.")
        x = nums["tests"]
        if not multi:
            short = f"{of_(x[0]['k1'], x[0]['n1'])} talks, then {of_(x[0]['k2'], x[0]['n2'])}: {SHARE_WORD[x[0]['move']]}"
        elif len({y["move"] for y in x}) == 1:
            short = (f"Of {n_(x[0]['n1'])}, then {n_(x[0]['n2'])} talks: " + "; ".join(f"{n_(y['k1'])} then {n_(y['k2'])}" for y in x)
                     + f"; {'both' if len(x) == 2 else 'all'} " + SHARE_WORD[x[0]["move"]].replace("share", "shares"))
        else:
            short = (f"Of {n_(x[0]['n1'])}, then {n_(x[0]['n2'])} talks: "
                     + "; ".join(f"{n_(y['k1'])} then {n_(y['k2'])}, {SHARE_WORD[y['move']]}" for y in x))
    else:  # research
        a, b = c["test"]
        arx_total, last_total = 0, 0
        for t in themes:
            later = [it for it in theme_items[t] if it["period"] == b]
            ax = sum(1 for it in later if is_arxiv(it))
            arx_total += ax
            last_total += len(later)
            va, vb = tcount(t, a, is_venue), tcount(t, b, is_venue)
            vt = two_prop(va, VDEN[a], vb, VDEN[b])
            yt = lfl(theme_items[t], "research")
            nums["tests"].append({"theme": t, "arxiv_in_later": ax, "later": len(later), "venue_halves": {"periods": [a, b], **vt},
                                  "like_for_like": yt})
            if c["move"] == "up":
                r = "holds" if yt["move"] == "up" else ("arxiv" if ax >= 0.5 * len(later) else ("fell" if yt["move"] == "down" else "flat"))
            else:
                r = "holds" if yt["move"] == "flat" else ("fell" if yt["move"] == "down" else "rose")
            reasons.append(r)
            block = []
            if b == "2026-H2":
                block.append(f"{n_(ax)} of the {n_(len(later))} papers in {b} are arXiv preprints.")
            block.append(f"Venue papers only: {n_(va)} of {n_(VDEN[a])} in {a} ({pc(va, VDEN[a])}), {n_(vb)} of {n_(VDEN[b])} in {b} ({pc(vb, VDEN[b])}).")
            block.append(f"Same {len(VENUES)} venues, 2025 to 2026: {move_words(yt)}.")
            lines.append({"h": f"Theme {tnum[t]}" if multi else "The test", "l": block})
        if b == "2026-H2":
            lines.append(f"arXiv preprints were collected only from {day(ARXIV_DATES[0])} on, so they all fall in 2026-H2.")
        lines.append(venue_mix_line([a, b]))
        if c["move"] == "up" and arx_total >= 0.5 * last_total and b == "2026-H2":
            short = f"{n_(arx_total)} of the {n_(last_total)} are arXiv preprints"
        else:
            y0 = nums["tests"][0]["like_for_like"]
            short = f"Venue papers: {of_(y0['k1'], y0['n1'])} in 2025, {of_(y0['k2'], y0['n2'])} in 2026"
    reason = count_rule(combine(reasons), count_ok)
    if not count_ok:
        bad = [e for e in nums["counts"] if (e["actual"] != e["claimed"] if isinstance(e["claimed"], int) else e["actual"] > NEARLY_NONE)]
        short = "; ".join(
            (f"{plabel(lens, e['period'])} had {n_(e['actual'])} {unit}, not {n_(e['claimed'])}" if e.get("total") else
             f"{plabel(lens, e['period'])}: {n_(e['actual'])}, not {e.get('words') or n_(e['claimed'])}") for e in bad)
    # item sets: the theme's items in every half-year the claim names or tests
    periods = sorted({p for _, p, _ in c["n"]} | {p for _, p, _ in c.get("zero", [])} | {p for _, p, _ in c.get("few", [])}
                     | (set(c["test"]) if c.get("test") else set()), key=PERIODS.index)
    for t in themes:
        for p in periods:
            k = tcount(t, p)
            ax = tcount(t, p, is_arxiv)
            lab = (f"Theme {tnum[t]}, " if multi else "") + f"{plabel(lens, p)}: {n_(k)} {unit if k != 1 else unit[:-1]}" + (f", {n_(ax)} of them arXiv" if ax else "")
            sets.append(theme_set(t, p, lab))
    return reason, short, lines, sets, nums


def check_news(c):
    nums, lines, sets = [], [], []
    ok = True
    for t, claimed in c["n"]:
        k = len(theme_items[t])
        ok &= k == claimed
        nums.append({"theme": t, "claimed": claimed, "actual": k})
        sets.append(theme_set(t, None, f"{tname(t)}: {n_(k)} items"))
    tot = sum(e["actual"] for e in nums)
    N = len(LENS_ITEMS["news"])
    lines.append({"h": "Themes (grouped by a model)" if len(nums) > 1 else "Theme (grouped by a model)", "l": [tname(e["theme"]) for e in nums]})
    lines.append({"cols": ["Theme", "Text says", "Data has"], "rows": [[str(j + 1) if len(nums) > 1 else "", n_(e["claimed"]), n_(e["actual"])] for j, e in enumerate(nums)],
                  "ok": [e["actual"] == e["claimed"] for e in nums]})
    if len(nums) > 1:
        lines[-2]["l"] = [f"{j + 1}. {x}" for j, x in enumerate(lines[-2]["l"])]
    lines.append(f"News covers {NEWS_DAYS} days, {day(NEWS_DATES[0])} to {day(NEWS_DATES[-1])}, so it has no earlier period to show a rise.")
    short = (f"{n_(tot)} of {n_(N)} news items ({pc(tot, N)})" if len(nums) > 1 else f"{n_(tot)} of {n_(N)} news items ({pc(tot, N)})")
    return ("count_holds" if ok else "count_off"), short, lines, sets, {"themes": nums, "news_total": N}


def check_grouping(c):
    ci = c["where"]
    lens = c["lens"]
    k = sum(1 for it in items if ci in it["currents"] and it["lens"] == lens)
    N = len(LENS_ITEMS[lens])
    unit = {"talks": "talks", "research": "papers"}[lens]
    lines = [f"The model put no {'talk' if lens == 'talks' else 'research'} theme in this current, so it holds {n_(k)} of {n_(N)} {unit}. "
             "That restates the model's grouping; no search of the titles was run."]
    # what the text itself cites from that lens, grouped elsewhere
    cited = [i for f in ("industry", "research") for i in ID_RE.findall(CURRENTS[ci][f]) if BY[i]["lens"] == lens]
    cited = list(dict.fromkeys(cited))
    sets = []
    if cited:
        where = sorted({BY[i]["currents"][0] for i in cited if BY[i]["currents"]})
        lines.append(f"The text itself cites {len(cited)} {unit if len(cited) != 1 else unit[:-1]} from {'another current' if len(where) == 1 else 'other currents'}: "
                     + ", ".join(f"{i} (current {BY[i]['currents'][0] + 1})" if BY[i]["currents"] else f"{i} (no current)" for i in cited) + ".")
        sets.append({"label": f"{'Talks' if lens == 'talks' else 'Papers'} the text cites from other currents", "ids": cited, "order": "as cited", "model": False})
    assert k == 0
    return "grouping", f"0 {unit} in this current's themes", lines, sets, {"lens": lens, "in_current": k, "lens_total": N, "cited_elsewhere": cited}


def check_title_number(c):
    it = BY[c["id"]]
    title = it["clean_title"]
    assert c["say"] in title, (c["say"], title)
    lines = [f"{it['id']} is titled “{title}” ({it['source_label']}).",
             "The number is the speaker's own. Talks are known by their titles only, so no data here can check it."]
    return "title", f"The title says {c['say']}", lines, [{"label": "The talk", "ids": [it["id"]], "order": "", "model": False}], {"id": it["id"], "say": c["say"]}


def check_title_search(c):
    rx = re.compile(r"(?<![a-z0-9])" + c["pattern"] + r"(?![a-z0-9])", re.I)
    hits = [i for i, t in TALK_TITLE.items() if rx.search(BY[i]["title"] or "")]
    assert len(hits) == 1, hits
    it = BY[hits[0]]
    lines = [f"The text cites no item here. Code searched all {n_(len(TALK_TITLE))} talk titles for “{c['say']}” and found {len(hits)}: "
             f"{it['id']}, “{it['clean_title']}” ({it['org'] or 'no organisation parsed'}, {it['source_label']}).",
             "The number is the speaker's own. Talks are known by their titles only, so no data here can check it."]
    return "title", f"No id given; one title says it: {it['id']}", lines, [{"label": "Talk titles with " + c["say"], "ids": hits, "order": "", "model": False}], \
        {"pattern": c["pattern"], "hits": hits, "searched": len(TALK_TITLE)}


def check_absent_search(c):
    rx = re.compile(r"(?<![a-z])" + c["pattern"], re.I)
    lens = c["lens"]
    if lens == "talks":
        pool = list(TALK_TITLE)
        hits = [i for i in pool if rx.search(TALK_TITLE[i])]
        where = "talk titles"
    else:
        pool = [it["id"] for it in LENS_ITEMS["research"]]
        hits = [i for i in pool if rx.search(BY[i]["title"] or "") or rx.search(abstracts.get(i) or "")]
        where = "paper titles and abstracts"
    share = len(hits) / len(pool)
    reason = "holds" if share <= ABSENT_SHARE else "not_absent"
    lines = [f"Code searched all {n_(len(pool))} {where} for words starting with “{c['word']}”: {n_(len(hits))} match ({pc(len(hits), len(pool))}).",
             f"An absence claim holds here when at most 1 in {round(1 / ABSENT_SHARE)} items match."]
    if lens == "research":
        lines.append(f"Abstracts stop at {ABSTRACT_CAP} characters, so a paper may mention it further on.")
    unit = "talk titles" if lens == "talks" else "papers"
    return reason, f"{n_(len(hits))} of {n_(len(pool))} {unit} {'uses' if len(hits) == 1 else 'use'} the word {c['word']}", lines, \
        [{"label": f"{'Talks' if lens == 'talks' else 'Papers'} with the word {c['word']}", "ids": order(hits), "order": ORDER_NOTE[lens], "model": False}], \
        {"lens": lens, "pattern": c["pattern"], "hits": len(hits), "pool": len(pool), "ids": hits}


def check_rank(c):
    t = c["theme"]
    lens = THEMES[t]["lens"]
    unit = {"talks": "talks", "research": "papers", "news": "items"}[lens]
    named = [k for k, x in THEMES.items() if x["lens"] == lens and k not in OTHER]
    lines, sets, nums = [], [], {}
    count_ok = True
    if c["count"] is not None:
        k = tcount(t, c["period"])
        count_ok = k == c["count"]
        nums["count"] = {"claimed": c["count"], "actual": k, "period": c["period"]}
        lines.append(("Count matches: " if count_ok else "Count differs: ") + f"{n_(k)} {unit}" + (f" in {c['period']}" if c["period"] else "") + ".")
    overall = sorted(named, key=lambda k: -len(theme_items[k]))
    r_all = overall.index(t) + 1
    nums["rank_overall"] = r_all
    nums["of"] = len(named)
    reasons = []
    if c["period"]:
        inp = sorted(named, key=lambda k: -tcount(k, c["period"]))
        r_p = inp.index(t) + 1
        nums["rank_in_period"] = r_p
        top = inp[0]
        lines.append(f"In {c['period']} it ranks {ordinal(r_p)} of {len(named)} named research themes. The largest is {tname(top)}, with {n_(tcount(top, c['period']))}.")
        lines.append(f"Over all half-years it ranks {ordinal(r_all)}, with {n_(len(theme_items[t]))} papers.")
        reasons = ["holds" if r_p == 1 else "not_largest", "holds" if r_all == 1 else "not_largest"]
        ax = tcount(t, c["period"], is_arxiv)
        lines.append(f"{n_(ax)} of its {n_(tcount(t, c['period']))} papers in {c['period']} are arXiv preprints.")
        short = f"{ordinal(r_p).capitalize()} in {c['period']}; largest over all half-years" if r_all == 1 and r_p != 1 else f"{ordinal(r_p).capitalize()} of {len(named)} in {c['period']}"
        sets.append(theme_set(t, c["period"], f"{c['period']}: {n_(tcount(t, c['period']))} papers"))
        sets.append(theme_set(top, c["period"], f"The largest in {c['period']}: {n_(tcount(top, c['period']))} papers, {tname(top)}"))
        reason = combine(reasons)
    else:
        N = len(LENS_ITEMS[lens])
        lines.append(f"Of {len(named)} named {lens} themes it ranks {ordinal(r_all)}, with {n_(len(theme_items[t]))} of {n_(N)} {unit} ({pc(len(theme_items[t]), N)}).")
        if r_all > 1:
            bigger = overall[: r_all - 1]
            lines.append("Larger: " + "; ".join(f"{tname(k)} {n_(len(theme_items[k]))}" for k in bigger) + ".")
        o = [k for k in OTHER if THEMES[k]["lens"] == lens][0]
        lines.append(f"The unnamed theme Other holds {n_(len(theme_items[o]))} more.")
        if lens == "research":
            # a "cluster" could also mean the current: say how the currents rank
            by_cur = sorted(range(len(CURRENTS)), key=lambda i: -sum(1 for it in LENS_ITEMS["research"] if i in it["currents"]))
            ci = c["where"]
            rc = by_cur.index(ci) + 1
            nums["current_rank"] = rc
            if rc != 1:
                top = by_cur[0]
                lines.append(f"As a whole current it ranks {ordinal(rc)}: current {top + 1}, {CURRENTS[top]['name']}, holds "
                             f"{n_(sum(1 for it in LENS_ITEMS['research'] if top in it['currents']))} papers against "
                             f"{n_(sum(1 for it in LENS_ITEMS['research'] if ci in it['currents']))}.")
        reason = "holds" if r_all == 1 else "not_largest"
        short = f"Largest of {len(named)} named research themes, {n_(len(theme_items[t]))} papers" if r_all == 1 else f"{ordinal(r_all).capitalize()} of {len(named)} named {lens} themes"
        sets.append(theme_set(t, None, f"{tname(t)}: {n_(len(theme_items[t]))} {unit}"))
    reason = count_rule(reason, count_ok)
    return reason, short, lines, sets, nums


def ordinal(n):
    return {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth"}.get(n, f"{n}th")


def check_most_none(c):
    p = c["period"]
    talk_themes = [k for k, x in THEMES.items() if x["lens"] == "talks"]
    few = [k for k in talk_themes if tcount(k, p) <= NEARLY_NONE]
    share = len(few) / len(talk_themes)
    reason = "holds" if share > MOST else "not_most"
    dist = collections.Counter(tcount(k, p) for k in talk_themes)
    lines = [f"{len(few)} of the {len(talk_themes)} talk themes had {NEARLY_NONE} or fewer November talks; here “almost none” is read as {NEARLY_NONE} or fewer.",
             "Talks per theme in November: " + ", ".join(f"{v} theme{'s' if v != 1 else ''} with {k}" for k, v in sorted(dist.items())) + ".",
             f"November is one event, CODE 2026, with {n_(DEN['talks'][p])} talks."]
    ids = [it["id"] for it in LENS_ITEMS["talks"] if it["period"] == p]
    return reason, f"{len(few)} of {len(talk_themes)} talk themes had {NEARLY_NONE} or fewer", lines, \
        [{"label": f"All {n_(len(ids))} November talks (CODE 2026)", "ids": order(ids), "order": ORDER_NOTE["talks"], "model": False}], \
        {"few": len(few), "themes": len(talk_themes), "threshold": NEARLY_NONE, "distribution": dict(sorted(dist.items()))}


def word_rx(pat):
    return re.compile(r"(?<![a-z0-9])" + pat + r"(?![a-z0-9])", re.I)


def check_words(c):
    lines, sets, nums, reasons = [], [], [], []
    n25, n26 = TITLED_YEAR["2025"], TITLED_YEAR["2026"]
    for w, pat in c["words"].items():
        rx = word_rx(pat)
        hits = [i for i, t in TALK_TITLE.items() if rx.search(t)]
        k25 = sum(1 for i in hits if BY[i]["date"][:4] == "2025")
        k26 = sum(1 for i in hits if BY[i]["date"][:4] == "2026")
        tt = two_prop(k25, n25, k26, n26)
        nums.append({"word": w, "pattern": pat, **tt})
        if c["move"] == "present":
            r = "not_present" if k25 / n25 < PRESENT_SHARE else ("holds" if tt["move"] != "up" else "rose")
        else:
            r = "holds" if tt["move"] == "up" else ("fell" if tt["move"] == "down" else "flat")
        reasons.append(r)
        lines.append(f"“{w}”: {n_(k25)} of {n_(n25)} talk titles in 2025 ({pc(k25, n25)}), {n_(k26)} of {n_(n26)} in 2026 ({pc(k26, n26)}), "
                     + {"up": "a rise beyond noise", "down": "a fall beyond noise", "flat": "within noise"}[tt["move"]] + f" ({zt(tt['z'])}).")
        sets.append({"label": f"Talk titles with “{w}”: {n_(k25)} in 2025, {n_(k26)} in 2026", "ids": order(hits), "order": ORDER_NOTE["talks"], "model": False})
    lines.append(f"Titled talks only ({n_(n25)} in 2025, {n_(n26)} in 2026), speaker names left out. A word counts once per title, with its plural.")
    reason = combine(reasons)
    if c["move"] == "present":
        bar = f"{PRESENT_SHARE:.0%}"
        lines.insert(0, f"A word counts as present when at least {bar} of the year's talk titles use it.")
        short = (f"Of {n_(n25)} titles in 2025: " + ", ".join(f"{x['word']} {n_(x['k1'])}" for x in nums)
                 + (f" (each {bar} or more)" if CLASS[reason] == "holds" else f" (the bar is {bar})"))
    else:
        short = f"Of {n_(n25)}, then {n_(n26)} titles: " + ", ".join(f"{x['word']} {n_(x['k1'])} then {n_(x['k2'])}" for x in nums)
    return reason, short, lines, sets, {"words": nums}


def check_themes_years(c):
    lines, sets, nums, reasons = [], [], [], []
    for w, t in c["themes"].items():
        yt = lfl(theme_items[t], "research")
        all25 = sum(1 for it in theme_items[t] if year(it) == "2025")
        all26 = sum(1 for it in theme_items[t] if year(it) == "2026")
        ax26 = sum(1 for it in theme_items[t] if year(it) == "2026" and is_arxiv(it))
        nums.append({"words": w, "theme": t, "like_for_like": yt, "all_2026": all26, "arxiv_2026": ax26, "all_2025": all25})
        if c["move"] == "present":
            r = "holds" if yt["p1"] >= PRESENT_SHARE else "not_present"
        else:
            r = "holds" if yt["move"] == "up" else ("arxiv" if all26 / DEN_YEAR["research"]["2026"] > all25 / DEN_YEAR["research"]["2025"] else
                                                     ("fell" if yt["move"] == "down" else "flat"))
        reasons.append(r)
        lines.append({"h": f"{w[0].upper()}{w[1:]}: {tname(t)}", "l": [f"Venue papers, 2025 to 2026: {move_words(yt)}."]})
        sets.append(theme_set(t, None, f"{w}: {n_(yt['k1'])} venue papers in 2025, {n_(yt['k2'])} in 2026; {n_(ax26)} arXiv preprints in 2026",
                              pred=lambda it: True))
    if c["move"] == "up":
        A = sum(x["arxiv_2026"] for x in nums)
        T26 = sum(x["all_2026"] for x in nums)
        T25 = sum(x["all_2025"] for x in nums)
        D25, D26 = DEN_YEAR["research"]["2025"], DEN_YEAR["research"]["2026"]
        lines.append(f"Counted with arXiv, the {len(nums)} themes hold {pc(T25, D25)} of all papers in 2025 and {pc(T26, D26)} in 2026; "
                     f"{n_(A)} of their {n_(T26)} papers in 2026 are arXiv preprints, collected only from {day(ARXIV_DATES[0])} on.")
    lines.append(f"Shares of venue papers, the same {len(VENUES)} venues both years ({n_(LFL_DEN['venue']['2025'])} papers in 2025, "
                 f"{n_(LFL_DEN['venue']['2026'])} in 2026). {PICKED}")
    reason = combine(reasons)
    if c["move"] == "present":
        bar = f"{PRESENT_SHARE:.0%}"
        short = (f"Of {n_(LFL_DEN['venue']['2025'])} venue papers in 2025: " + ", ".join(f"{x['words']} {n_(x['like_for_like']['k1'])}" for x in nums)
                 + (f" (each {bar} or more)" if CLASS[reason] == "holds" else f" (the bar is {bar})"))
        moves = collections.Counter(x["like_for_like"]["move"] for x in nums)
        held = sum(1 for x in nums if x["like_for_like"]["p1"] >= PRESENT_SHARE)
        lines.insert(0, f"A topic counts as present when it holds at least {bar} of venue papers in 2025: {held} of {len(nums)} do. "
                        f"From 2025 to 2026, {moves['flat']} of {len(nums)} stay within noise, {moves['up']} rise and {moves['down']} fall.")
    else:
        ups = sum(1 for x in nums if x["like_for_like"]["move"] == "up")
        short = f"{ups} of {len(nums)} rise among venue papers"
    return reason, short, lines, sets, {"themes": nums}


DEN_YEAR = {"research": collections.Counter(year(it) for it in LENS_ITEMS["research"])}


def current_lfl(ci):
    its = [it for it in items if ci in it["currents"]]
    out = {}
    if any(it["lens"] == "talks" for it in its):
        out["talks"] = lfl(its, "talks")
    if any(it["lens"] == "research" for it in its):
        out["venue"] = lfl(its, "research")
    return out


def check_current_years(c):
    """A convergence reading ("both arrived at the same bottleneck"). No count can test it: the current's shares are
    shown as context, not as a test."""
    ci = c["current"]
    t = current_lfl(ci)
    lines = ["That builders and researchers arrived at the same place is a reading of the field. No count can test it, so "
             "code gives no verdict. The current that holds this theme is shown as context.",
             {"h": "Current (grouped by a model)", "l": [f"{ci + 1}. {CURRENTS[ci]['name']}"]}]
    block = []
    for lens, tt in t.items():
        block.append(("Share of talks" if lens == "talks" else "Share of venue papers") + f", 2025 to 2026: {move_words(tt)}.")
    if "talks" in t:
        block.append(f"It already held {pc(t['talks']['k1'], t['talks']['n1'])} of talks in 2025.")
    lines.append({"h": "Context, not a test", "l": block})
    its = [it for it in items if ci in it["currents"] and it["lens"] in ("talks", "research")]
    sets = [{"label": f"Talks in this current: {n_(t['talks']['k1'])} in 2025, {n_(t['talks']['k2'])} in 2026", "ids": order([it["id"] for it in its if it["lens"] == "talks"]),
             "order": ORDER_NOTE["talks"], "model": True},
            {"label": f"Venue papers in this current: {n_(t['venue']['k1'])} in 2025, {n_(t['venue']['k2'])} in 2026",
             "ids": order([it["id"] for it in its if is_venue(it)]), "order": ORDER_NOTE["research"], "model": True}]
    x = t["talks"]
    short = f"Context only: {of_(x['k1'], x['n1'])} talks, then {of_(x['k2'], x['n2'])}"
    return "reading", short, lines, sets, {"current": ci, "tests": t}


def check_news_voices(c):
    N = len(LENS_ITEMS["news"])
    nums = [{"words": w, "theme": t, "count": len(theme_items[t])} for w, t in c["themes"].items()]
    tot = sum(x["count"] for x in nums)
    lines = ["; ".join(f"{x['words']}: {n_(x['count'])} items ({tname(x['theme'])})" for x in nums) + ".",
             f"Together {n_(tot)} of {n_(N)} news items ({pc(tot, N)}). Themes grouped by a model. {PICKED}",
             f"News covers {NEWS_DAYS} days, {day(NEWS_DATES[0])} to {day(NEWS_DATES[-1])}, so whether it “adds” anything new cannot be measured."]
    sets = [theme_set(x["theme"], None, f"{x['words']}: {n_(x['count'])} items") for x in nums]
    return "no_baseline", f"{n_(tot)} of {n_(N)} news items; no earlier news", lines, sets, {"themes": nums, "total": tot, "news": N}


def check_voices_grouping(c):
    nums, lines = [], []
    for w, t in c["themes"].items():
        ci = CURRENT_OF_THEME[t]
        tk = sum(1 for it in items if ci in it["currents"] and it["lens"] == "talks")
        rk = sum(1 for it in items if ci in it["currents"] and it["lens"] == "research")
        nums.append({"words": w, "theme": t, "current": ci, "talks": tk, "papers": rk})
        lines.append(f"{w}: current {ci + 1}, {CURRENTS[ci]['name']}, holds {n_(tk)} talks and {n_(rk)} papers.")
    stage_absent = sum(1 for x in nums if x["talks"] == 0)
    papers_absent = sum(1 for x in nums if x["papers"] == 0)
    lines.insert(0, "This only restates where the model put these news themes, like the other grouping checks. "
                    "“Yet fully” is a reading no count can test, so code gives no verdict. The grouping, as context:")
    lines.append(f"The stage: {stage_absent} of {len(nums)} voices sit in currents with no talks. The papers: {papers_absent} of {len(nums)}.")
    sets = []
    for ci in sorted({x["current"] for x in nums}):
        pids = [it["id"] for it in items if ci in it["currents"] and it["lens"] == "research"]
        sets.append({"label": f"Papers in current {ci + 1}, {CURRENTS[ci]['name']}: {n_(len(pids))}", "ids": order(pids), "order": ORDER_NOTE["research"], "model": True})
    return "grouping", f"{stage_absent} of {len(nums)} sit where no talks are; {papers_absent} of {len(nums)} where no papers are", lines, sets, {"voices": nums}


def check_sampling(c):
    t = DEN["talks"]
    T = len(LENS_ITEMS["talks"])
    r = DEN["research"]["2026-H2"]
    ax = sum(1 for it in LENS_ITEMS["research"] if it["period"] == "2026-H2" and is_arxiv(it))
    ok = t["2025-H2"] < 0.1 * T and t["2026-H2"] < 0.1 * T and ax > 0 and NEWS_DAYS <= 100
    lines = [f"Talks: {n_(t['2025-H2'])} in 2025-H2 and {n_(t['2026-H2'])} in 2026-H2, against {n_(t['2025-H1'])} and {n_(t['2026-H1'])} in the first halves.",
             f"Research 2026-H2: {n_(ax)} of {n_(r)} papers are arXiv preprints ({pc(ax, r)}), dated {day(ARXIV_DATES[0])} to {day(ARXIV_DATES[-1])}.",
             f"News: {NEWS_DAYS} days, {day(NEWS_DATES[0])} to {day(NEWS_DATES[-1])}. The text's “90 days” is read as approximate."]
    h2 = [it["id"] for it in LENS_ITEMS["talks"] if it["period"] in ("2025-H2", "2026-H2")]
    sets = [{"label": f"The {n_(len(h2))} talks of 2025-H2 and 2026-H2", "ids": order(h2), "order": ORDER_NOTE["talks"], "model": False}]
    return ("holds" if ok else "count_off"), f"{n_(t['2025-H2'])} and {n_(t['2026-H2'])} talks; {n_(ax)} arXiv of {n_(r)}", lines, sets, \
        {"talks_by_period": dict(t), "research_2026H2": r, "arxiv_2026H2": ax, "news_days": NEWS_DAYS}


CHECK = {"count": check_count, "news": check_news, "grouping": check_grouping, "title_number": check_title_number,
         "title_search": check_title_search, "absent_search": check_absent_search, "rank": check_rank, "most_none": check_most_none,
         "words": check_words, "themes_years": check_themes_years, "current_years": check_current_years,
         "news_voices": check_news_voices, "voices_grouping": check_voices_grouping, "sampling": check_sampling}


def declared_numbers(c):
    out = list(c.get("nums", []))
    for e in c.get("n", []):
        out.append(e[-1])
    if c.get("den"):
        out.append(c["den"][1])
    if c.get("count"):
        out.append(c["count"])
    if c["kind"] in ("title_number", "title_search") and "nums" not in c:
        out += [int(x.replace(",", "")) for x in re.findall(r"\d+(?:,\d{3})*", c["say"])]
    return out


# ------------------------------------------------------------------ run the checks
def field_text(where, field):
    return CUR["reading"] if where == "reading" else CURRENTS[where][field]


claims_out = []
for i, c in enumerate(CLAIMS):
    text = field_text(c["where"], c["field"])
    assert text.count(c["span"]) == 1, (i, c["span"])
    # every number the table says the span claims is in the span, and no other number is
    stated = numbers_in(c["span"])
    declared = declared_numbers(c)
    assert set(declared) <= set(stated) and set(stated) <= set(declared), (c["span"], stated, declared)
    reason, short, lines, sets, nums = CHECK[c["kind"]](c)
    claims_out.append({"where": c["where"], "field": c["field"], "span": c["span"], "kind": c["kind"], "reason": reason,
                       "cls": CLASS[reason], "label": LABEL[reason], "short": short, "lines": lines, "sets": sets, "nums": nums})

# the model's trajectory label per current, tested as in 02 (like for like, 2025 against 2026)
labels_out = []
for ci, c in enumerate(CURRENTS):
    t = current_lfl(ci)
    moves = {k: v["move"] for k, v in t.items()}
    lab = c["trajectory"]
    ups, downs = sum(v == "up" for v in moves.values()), sum(v == "down" for v in moves.values())
    if lab == "rising":
        reason = "holds" if ups and not downs else ("partly" if ups else ("fell" if downs else "flat"))
    elif lab == "steady":
        reason = "holds" if not ups and not downs else ("rose" if ups and not downs else ("fell" if downs and not ups else "partly"))
    else:  # peaked: rose then fell; two years cannot show it
        reason = "peak"
    unit = {"talks": "talks", "venue": "venue papers"}
    lines = [("Share of talks" if k == "talks" else "Share of venue papers") + f", 2025 to 2026: {move_words(v)}." for k, v in t.items()]
    lines.append(f"The same test as 02 Rising, Honestly: talks ({n_(LFL_DEN['talks']['2025'])} in 2025, {n_(LFL_DEN['talks']['2026'])} in 2026) and "
                 f"venue papers ({n_(LFL_DEN['venue']['2025'])} and {n_(LFL_DEN['venue']['2026'])}), the same {len(VENUES)} venues both years.")
    if lab == "peaked":
        lines.append("A peak means a rise and then a fall; two years cannot show that.")
    if "talks" not in t and "venue" not in t:
        lines.append("This current has no talks and no papers to test.")
    short = "; ".join(("talks " if k == "talks" else "venue papers ") + {"up": "up", "down": "down", "flat": "flat"}[v["move"]] for k, v in t.items())
    labels_out.append({"label": lab, "reason": reason, "cls": CLASS[reason], "chip": LABEL[reason], "short": short, "lines": lines,
                       "tests": t})

# ------------------------------------------------------------------ the text, cut into segments
claims_at = collections.defaultdict(list)
for i, c in enumerate(claims_out):
    text = field_text(c["where"], c["field"])
    a = text.index(c["span"])
    claims_at[(c["where"], c["field"])].append((a, a + len(c["span"]), i))


def segs_with_mentions(s):
    out, p = [], 0
    for m in ID_RE.finditer(s):
        if m.start() > p:
            out.append(["t", s[p:m.start()]])
        out.append(["m", m.group(0)])
        p = m.end()
    if p < len(s):
        out.append(["t", s[p:]])
    return out


def segment(where, field):
    text = field_text(where, field)
    spans = sorted(claims_at.get((where, field), []))
    out, pos = [], 0
    for a, b, ci in spans:
        assert a >= pos, ("overlapping claims", where, field)
        for m in ID_RE.finditer(text):
            assert not (m.start() < a < m.end() or m.start() < b < m.end()), "claim cuts an id"
        out += segs_with_mentions(text[pos:a])
        out.append(["c", ci, segs_with_mentions(text[a:b])])
        pos = b
    out += segs_with_mentions(text[pos:])
    return out


# mentions: every id cited in the text
refs = []
for ci, c in enumerate(CURRENTS):
    for f in ("line", "industry", "research", "gap", "trajectory_why"):
        for m in ID_RE.finditer(c[f] or ""):
            refs.append((ci, f, m.group(0)))
assert not ID_RE.findall(CUR["reading"]), "the reading paragraph cites no ids"
assert len(refs) == 127 and len({r[2] for r in refs}) == 125, (len(refs), len({r[2] for r in refs}))
assert all(r[2] in BY for r in refs)
cross = [(ci, i) for ci, f, i in refs if ci not in BY[i]["currents"]]
assert len(cross) == 10
by_field = collections.Counter(f for _, f, _ in refs)

# ------------------------------------------------------------------ items: compact rows
SIGNAL = lambda it: it["views"] if it["lens"] == "talks" else (it["cites"] if it["lens"] == "research" else it["hn_points"])  # noqa: E731
theme_keys = sorted(THEMES, key=lambda k: (["talks", "research", "news"].index(THEMES[k]["lens"]), THEMES[k]["index"]))
THEME_IX = {k: i for i, k in enumerate(theme_keys)}


rows = []
for it in items:
    kind = "a" if is_arxiv(it) else ("v" if is_venue(it) else "")
    rows.append([it["id"], LENS_CODE[it["lens"]], it["clean_title"] or it["title"] or "(untitled)", it["url"], it["date"], it["source_label"],
                 SIGNAL(it), kind, THEME_IX[it["theme"]] if it["theme"] else -1, it["currents"][0] if it["currents"] else -1])

cited_by_current = [list(dict.fromkeys(i for c2, f, i in refs if c2 == ci)) for ci in range(len(CURRENTS))]
key_ids = [c["key_ids"] for c in CURRENTS]
for ci, ks in enumerate(key_ids):
    assert all(k in BY for k in ks)

# abstracts of cited and key papers, first lines only, for the item cards
snips = {}
for i in {r[2] for r in refs} | {k for ks in key_ids for k in ks}:
    if BY[i]["lens"] == "research":
        a = (abstracts.get(i) or "").strip()
        if a:
            cut = a if len(a) <= 240 else a[:240].rsplit(" ", 1)[0].rstrip(",;:") + " …"
            snips[i] = cut

currents_out = []
for ci, c in enumerate(CURRENTS):
    counts = collections.Counter(it["lens"] for it in items if ci in it["currents"])
    for L in ("talks", "research", "news"):
        assert counts[L] == c["counts"].get(L, 0), (ci, L)
    t = current_lfl(ci)
    dots = {}
    for k, v in t.items():
        dots[k] = {"k1": v["k1"], "n1": v["n1"], "k2": v["k2"], "n2": v["n2"], "ci1": wilson(v["k1"], v["n1"]), "ci2": wilson(v["k2"], v["n2"]),
                   "z": v["z"], "move": v["move"]}
    currents_out.append({
        "name": c["name"], "line": c["line"], "trajectory": c["trajectory"],
        "counts": [counts["talks"], counts["research"], counts["news"]],
        "segs": {f: segment(ci, f) for f in ("industry", "research", "gap", "trajectory_why")},
        "cited": cited_by_current[ci], "key": key_ids[ci], "dots": dots, "label": labels_out[ci],
        "themes": [THEME_IX[k] for k in c["themes"]],
    })

tally = collections.Counter(c["cls"] for c in claims_out)
label_tally = collections.Counter((l["label"], l["cls"]) for l in labels_out)
made = CUR["made"][:10]

out = {
    "meta": {
        "made": made, "model": CUR["meta"]["model"], "n": [len(LENS_ITEMS[L]) for L in ("talks", "research", "news")],
        "refs": len(refs), "refs_distinct": len({r[2] for r in refs}), "refs_by_field": dict(by_field), "refs_cross": len(cross),
        "news_days": NEWS_DAYS, "news_dates": [NEWS_DATES[0], NEWS_DATES[-1]], "arxiv_dates": [ARXIV_DATES[0], ARXIV_DATES[-1]],
        "lfl_den": {"talks": [LFL_DEN["talks"]["2025"], LFL_DEN["talks"]["2026"]], "venue": [LFL_DEN["venue"]["2025"], LFL_DEN["venue"]["2026"]]},
        "venues": VENUES, "z": Z, "themes_n": len(THEMES), "claims_by_kind": dict(collections.Counter(c["kind"] for c in claims_out)),
        "absent_share": ABSENT_SHARE, "present_share": PRESENT_SHARE, "nearly_none": NEARLY_NONE, "ci_level": CI_LEVEL,
        "abstract_cap": ABSTRACT_CAP, "abstract_cap_n": ABSTRACT_CAP_N, "abstracts_n": len(ABS_LEN), "years": ["2025", "2026"],
        "classes": list(CLASSES),
    },
    "items": rows,
    "themes": [[k, THEMES[k]["name"], THEMES[k]["lens"], CURRENT_OF_THEME.get(k, -1)] for k in theme_keys],
    "reading": segment("reading", "reading"),
    "currents": currents_out,
    "claims": claims_out,
    "snips": snips,
    "tally": {k: tally.get(k, 0) for k in CLASSES},
    "label_tally": [{"label": a, "cls": b, "n": n} for (a, b), n in sorted(label_tally.items())],
}

# ------------------------------------------------------------------ checks before writing
def walk(o):
    if isinstance(o, str):
        return [o]
    if isinstance(o, dict):
        return [x for v in o.values() for x in walk(v)]
    if isinstance(o, list):
        return [x for v in o for x in walk(v)]
    return []


DASHES = (chr(0x2014), chr(0x2013))
assert sum(out["tally"].values()) == len(claims_out) == len(CLAIMS)
for c in claims_out:
    for s_ in c["sets"]:
        assert all(i in BY for i in s_["ids"])
    for ln in walk(c["lines"]) + [c["short"], c["label"]] + [s_["label"] for s_ in c["sets"]]:
        assert not any(d in ln for d in DASHES), ln
for l in labels_out:
    for ln in walk(l["lines"]) + [l["short"], l["chip"]]:
        assert not any(d in ln for d in DASHES), ln
# spot checks against the profile's numbers (research/data-profile.md)
c0 = next(c for c in claims_out if c["span"].startswith("Research on agent oversight"))
t0 = c0["nums"]["tests"][0]
assert (t0["arxiv_in_later"], t0["later"], t0["venue_halves"]["k1"], t0["venue_halves"]["n1"], t0["venue_halves"]["k2"], t0["venue_halves"]["n2"]) == (81, 90, 20, 754, 9, 248)
lab_rising = [l for l in labels_out if l["label"] == "rising"]
assert len(lab_rising) == 11 and sum(1 for l in lab_rising if l["reason"] == "holds") == 1
# the tally after the review (30 Nov 2026): the data contradict 3 claims and 3 labels; for 16 claims and 9 labels the
# counts are right and only the trend is not shown like for like; claims 4 and 6 are readings or groupings
assert out["tally"] == {"holds": 18, "partly": 5, "unshown": 16, "not": 3, "cannot": 18}, out["tally"]
both = collections.Counter(c["cls"] for c in claims_out) + collections.Counter(l["cls"] for l in labels_out)
assert [both[k] for k in CLASSES] == [19, 5, 25, 6, 19], both
span_of = lambda start: next(c for c in claims_out if c["span"].startswith(start))  # noqa: E731
assert span_of("Talks rose from 41")["label"] == span_of("voice talks held")["label"] == "Counts right, share fell"
assert span_of("both arrived at the same")["cls"] == "cannot" and span_of("which neither the conference")["label"] == "Grouping only"
assert sorted(ci + 1 for ci, l in enumerate(labels_out) if l["cls"] == "not") == [3, 6, 8]
path = HERE / "data.json"
path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
size = path.stat().st_size
assert size < 2.5e6, size
print(f"data.json {size / 1e6:.2f} MB; {len(claims_out)} claims: " + ", ".join(f"{k} {v}" for k, v in out["tally"].items())
      + f"; labels: " + ", ".join(f"{l['label']}->{l['reason']}" for l in labels_out))
for c in claims_out:
    print(f"  [{c['cls']:6}] {c['label']:22} {str(c['where']):8} {c['span'][:60]:60} | {c['short']}")
