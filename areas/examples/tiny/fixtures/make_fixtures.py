"""Make the tiny example area's fixture items: made-up writing about cycling in cities, NOT real items.

Every item here is invented by this script (seeded, so a rerun writes the same bytes). The towns, journals, blogs and
talks do not exist; no title or description is taken from a real source. The point is a small corpus with real
structure (six themes that share some words) so every stage of the pipeline has something to find.

  python3 -I areas/examples/tiny/fixtures/make_fixtures.py      writes papers.jsonl, posts.jsonl, talks.jsonl here

Each line is the raw shape of a `frozen_jsonl` source (area.yaml says which field is which): a local id, a title, a
short description, a date and a link on example.org (reserved for examples, RFC 2606).
"""
import json, pathlib, random

HERE = pathlib.Path(__file__).resolve().parent
TOWNS = ["Northbridge", "Lakeside", "Eastmoor", "Redford", "Ashby", "Kelton", "Marrow Bay", "Fennick", "Old Harbour", "Wexley"]

# theme: (phrases that set it apart, nouns for titles)
THEMES = {
    "lanes": (["protected bike lanes", "curb separation", "intersection design", "parking removal", "road diet",
               "lane width", "concrete barriers", "junction priority", "painted lanes", "street redesign"]),
    "winter": (["snow clearing", "winter maintenance", "studded tyres", "ice on bike paths", "priority ploughing",
                "salt brine", "winter ridership", "frozen surfaces", "dark mornings", "gritting routes"]),
    "ebikes": (["cargo bikes", "e-bike subsidies", "battery range", "family cargo bikes", "last-mile delivery",
                "speed pedelecs", "bike parking for cargo bikes", "charging points", "delivery riders", "e-bike theft"]),
    "safety": (["crash data", "near-miss reports", "vision zero", "speed limits", "injury records", "helmet use",
                "dooring", "heavy goods vehicles", "blind spots", "traffic calming"]),
    "share": (["bike share", "dockless bikes", "station density", "rebalancing vans", "membership pricing",
               "e-scooters", "trip data", "fleet size", "bike share stations", "operator contracts"]),
    "school": (["school streets", "bike buses", "independent mobility", "cycling training", "the school run",
                "children cycling", "parent volunteers", "quiet routes", "school travel plans", "play streets"]),
}
SHARED = ["city council", "public consultation", "funding", "commuting", "mode share", "local businesses"]

PAPER_T = ["{a} and {b}: evidence from {town}", "Measuring {a} in {town}", "How {a} shapes {b}",
           "{A} after a decade: a study in {town}", "Who benefits from {a}? A survey of riders in {town}",
           "Modelling {a} with {b}"]
POST_T = ["{town} gets {a}", "What {a} taught us about {b}", "Notes from a year of {a} in {town}",
          "Why {a} matters more than {b}", "{A}: the council finally listens", "A ride through {town}'s {a}"]
TALK_T = ["Lessons from {a} in {town}", "{A} at scale", "From {a} to {b}: a practitioner's view",
          "Designing for {a}", "Ten years of {a} in {town}"]
DESC = ["We look at {a} together with {b} and {c}.", "The piece covers {a}, {b} and how {c} changed the debate.",
        "Riders and planners discuss {a}; the {c} question comes up again, as does {b}.",
        "A close look at {a} and {b}, with notes on {c}."]

SOURCES = [  # file, how many, templates, lens share of the themes, months
    ("papers.jsonl", 200, PAPER_T, "paper"),
    ("posts.jsonl", 180, POST_T, "post"),
    ("talks.jsonl", 100, TALK_T, "talk"),
]
MONTHS = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)][:18]   # Jan 2025 to Jun 2026


def cap(s):
    return s[0].upper() + s[1:]


def main():
    rnd = random.Random(7)
    names = list(THEMES)
    for fname, n, tmpl, kind in SOURCES:
        rows = []
        for k in range(n):
            th = names[k % len(names)]
            other = rnd.choice([t for t in names if t != th])
            pool = THEMES[th]
            a, b = rnd.sample(pool, 2)
            c = rnd.choice(pool + SHARED + THEMES[other][:3])   # some words cross themes: the map has bridges
            town = rnd.choice(TOWNS)
            title = rnd.choice(tmpl).format(a=a, b=b, A=cap(a), town=town)
            desc = rnd.choice(DESC).format(a=a, b=b, c=c)
            mo = MONTHS[rnd.randrange(len(MONTHS))]
            day = rnd.randrange(1, 28)
            row = {"local_id": f"{kind}-{k + 1:03d}", "title": title, "description": desc, "date": f"{mo}-{day:02d}",
                   "link": f"https://example.org/{kind}s/{k + 1:03d}", "fixture": True}
            if kind == "paper":
                row["venue"] = "Street Design Review (fixture)" if k % 2 == 0 else "Mobility Letters (fixture)"
            if kind == "talk":
                row["event"] = f"Cycling Summit {mo[:4]} (fixture)"
            rows.append(row)
        rows.sort(key=lambda r: (r["date"], r["local_id"]))
        (HERE / fname).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        print(fname, len(rows))


if __name__ == "__main__":
    main()
