"""The counts of a separate study, for the Method page's block "Another method." (5 Dec 2026).

  .venv/bin/python -I scripts/launch/codebook_study.py [--study DIR]

The study cut the map's works into regions a second way: the regions were written down as short descriptions first,
then a model read each work and said which description fits best. This script reads the study's own data file and
writes method/data/codebook-study.json: the table of the map's regions (rows) against the written regions (columns),
the names, the dates and what is derived from the table. Counts and names only: no work, no id, no title, no text.

The study's data (research/map-stability/codebook/data.json, 3.9 MB, and v2/notes.md for the day it was run) is not
part of every checkout. This script looks in this repository and then in the main checkout, and stops with one line
when neither has it. The Method page does not need it: scripts/launch/build_method.py builds from the committed
method/data/codebook-study.json alone, and scripts/launch/check_method.py recounts everything derived here by other
code (and, where the study's data is at hand, rebuilds the table from the per-work answers).

What is derived:
  ari, ari_first_draft   the adjusted Rand index of the table, by the pair-count formula. Every column is kept:
                         "None of these" counts as a group like any other.
  matched                the works in the matching region when the map's regions and the written regions are paired
                         one to one so that as many works as possible match (scipy's linear_sum_assignment).
  rows                   per region of the map: the written region most of its works got, that count, the region's
                         works and the written region's works.

The study is dated, and meant to be: its regions are the map's regions as they stood on the day it was run, and its
count of works differs from today's. So the build does not hold it to today's count of works. It holds it to today's
regions instead (see codebook_facts in build_method.py).
"""
import hashlib, json, os, re, sys
from datetime import date
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_method as B  # the folder lookup only

ROOT = B.ROOT
SRC = os.path.join("research", "map-stability", "codebook")   # the study's folder, relative to a checkout
DATA, NOTES = "data.json", os.path.join("v2", "notes.md")
DST = os.path.join(ROOT, "method", "data", "codebook-study.json")
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
NONE = "None of these"   # the last option the sorter could pick; a column of the table, not a written region


def study_dir():
    bases = [sys.argv[sys.argv.index("--study") + 1]] if "--study" in sys.argv else \
        [os.path.join(b, SRC) for b in dict.fromkeys((ROOT, B.main_checkout()))]
    for d in bases:
        if os.path.isfile(os.path.join(d, DATA)) and os.path.isfile(os.path.join(d, NOTES)):
            return d
    raise SystemExit(f"the study's data ({SRC}/{DATA} and {NOTES}) is not here: nothing written. "
                     "The Method page builds from the committed method/data/codebook-study.json without it.")


def a_day(text):
    """the first day written as '2 Dec 2026' in a text, as a date"""
    m = re.search(r"\b(\d{1,2}) (%s) (\d{4})\b" % "|".join(MON), text)
    return date(int(m.group(3)), MON.index(m.group(2)) + 1, int(m.group(1))) if m else None


def ari(table):
    """adjusted Rand index of a table of counts (rows: one grouping, columns: the other), by pair counts"""
    total = sum(map(sum, table))
    both = sum(comb(v, 2) for row in table for v in row)
    rows = sum(comb(sum(row), 2) for row in table)
    cols = sum(comb(sum(col), 2) for col in zip(*table))
    chance = rows * cols / comb(total, 2)
    return (both - chance) / ((rows + cols) / 2 - chance)


def matched(table):
    """the most works that can sit in a matching group when rows and columns are paired one to one"""
    from scipy.optimize import linear_sum_assignment
    r, c = linear_sum_assignment(table, maximize=True)
    return int(sum(table[i][j] for i, j in zip(r, c)))


def dump(obj):
    """JSON with one key per line and each row of a table on one line, so a diff of the file can be read"""
    text = json.dumps(obj, indent=1, ensure_ascii=False)
    flat = lambda m: re.sub(r"\s+", " ", m.group(0)).replace("[ ", "[").replace(" ]", "]")
    return re.sub(r"\[[^\[\]{}]*\]", flat, text) + "\n"


def main():
    src = study_dir()
    raw = open(os.path.join(src, DATA), "rb").read()
    D = json.loads(raw)
    notes = open(os.path.join(src, NOTES)).read().split("\n")
    now, first = D["ed"]["v2"], D["ed"]["v1"]   # the written regions as used, and their first draft

    # the day the works were sorted (the notes say when the run was built) and the day the map's regions were named
    line_no, asked = next(((i + 1, a_day(l)) for i, l in enumerate(notes) if l.startswith("Built on") and a_day(l)), (None, None))
    named = a_day(D["meta"]["names_by"])
    if not asked or not named or named < asked:
        raise SystemExit(f"{SRC}: no usable dates (the run's day in {NOTES}, the naming day in {DATA} meta.names_by)")

    works = D["meta"]["dots"]
    cross, cross_first = now["cross"], first["cross"]
    old = D["old"]
    (model,) = now["meta"]["model"]
    written = now["options"]
    # the table must be what the block says it is, or nothing is written
    assert written[-1] == NONE and len(written) == len(now["regions"]) + 1, "the last option is not 'None of these'"
    assert [r["name"] for r in now["regions"]] == written[:-1], "the options are not the written regions in order"
    assert len(cross) == len(old) and all(len(row) == len(written) for row in cross), "the table is not regions by options"
    assert sum(map(sum, cross)) == works == now["head"]["n"], "the table does not count every work once"
    assert [sum(row) for row in cross] == [o["n"] for o in old], "the table's rows are not the map's regions of that day"
    assert len(cross_first) == len(old) and sum(map(sum, cross_first)) == works, "the first draft's table is another set of works"
    assert len(first["regions"]) == len(old), "the first draft no longer has as many written regions as the map has regions"

    col = [sum(c) for c in zip(*cross)]
    rows = []
    for o, row in zip(old, cross):
        j = max(range(len(row)), key=lambda k: (row[k], -k))
        rows.append({"code": o["code"], "written": written[j], "cell": row[j], "of_region": sum(row), "of_written": col[j]})

    out = {
        "what": f"counts from a separate study of {asked.day} to {named.day} {MON[named.month - 1]} {named.year}: "
                f"the map's regions of {named.day} {MON[named.month - 1]} against written regions "
                "(rows: the map's regions, columns: the written regions and 'None of these')",
        "made_by": "scripts/launch/codebook_study.py",
        "source": f"{SRC}/{DATA}",
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "dated": {"asked": asked.isoformat(), "asked_from": f"{NOTES} line {line_no}",
                  "map_named": named.isoformat(), "map_from": f"{DATA} meta.names_by"},
        "works": works,
        "model": model,
        "cost_usd": D["meta"]["cost_total"],
        "written_regions": len(now["regions"]),
        "written": written,
        "written_by": now["meta"]["written"],
        "first_draft_from": first["meta"]["written"],
        "map_regions": [{"code": o["code"], "name_then": o["name"], "works_then": o["n"]} for o in old],
        "cross": cross,
        "cross_first_draft": cross_first,
        "columns_kept": "all, None of these counts as a group",
        "derived": {"ari": round(ari(cross), 6), "ari_first_draft": round(ari(cross_first), 6),
                    "matched": matched(cross), "rows": rows},
    }
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "w") as f:
        f.write(dump(out))
    d = out["derived"]
    print(f"method/data/codebook-study.json {os.path.getsize(DST) / 1e3:.1f} kB: {works:,} works, {len(old)} regions by "
          f"{len(written)} options, adjusted Rand index {d['ari']:.4f} (first draft {d['ari_first_draft']:.4f}), "
          f"{d['matched']:,} works in the matching region")


if __name__ == "__main__":
    main()
