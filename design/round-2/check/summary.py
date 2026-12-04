"""Summarise the DOM check results (res-WIDTH/*.json) and check every number in the boards' visible text against
numbers.json. Usage: python3 design/round-2/check/summary.py [WIDTH ...]
Writes check/summary.json and prints one line per board and width; exit 1 on any failure.
"""
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
R2 = HERE.parent
N = json.load(open(R2 / "numbers.json"))

# allowed number strings: every shown value and every number inside the list values of numbers.json, plus the
# rule constants written into the copy (listed in numbers.json under constants by build_numbers.py)
allowed = set()


def walk(x):
    if isinstance(x, dict):
        for v in x.values():
            walk(v)
    elif isinstance(x, list):
        for v in x:
            walk(v)
    elif isinstance(x, str):
        for t in re.findall(r"\d[\d,.]*", x):
            allowed.add(t.rstrip(".,"))
    elif isinstance(x, (int, float)):
        allowed.add(str(x))


for k, v in N.items():
    walk(v["shown"])
    walk(v["value"])

NUM = re.compile(r"(?<![\w#.,])\d[\d,.]*")


def numbers_in(text):
    out = []
    for m in NUM.finditer(text):
        t = m.group(0).rstrip(".,")
        out.append(t)
    return out


def main():
    widths = sys.argv[1:] or ["1440", "1280"]
    summ = {}
    bad = 0
    for w in widths:
        for p in sorted((HERE / f"res-{w}").glob("*.json")):
            r = json.loads(json.loads(p.read_text()))
            unk = sorted({t for t in numbers_in(r["text"]) if t not in allowed})
            row = dict(overflowX=r["overflowX"], scrollWidth=r["scrollWidth"], overlaps=r["overlaps"], small=r["small"],
                       lowContrast=r["lowContrast"], minContrast=r["minContrast"], brokenImages=r["brokenImages"],
                       imgNoAlt=r["imgNoAlt"], unnamed=r["unnamed"], height=r["height"], textRuns=r["textRuns"],
                       numbers=len(numbers_in(r["text"])), unknownNumbers=unk)
            summ[f"{w}/{p.stem}"] = row
            fail = (r["overflowX"] and not p.stem.startswith("Main")) or r["overlaps"] or r["small"] or r["lowContrast"] or r["brokenImages"] or r["imgNoAlt"] or r["unnamed"] or unk
            bad += bool(fail)
            print(f"{w} {p.stem:32s} {'FAIL' if fail else 'ok  '} h={r['height']} runs={r['textRuns']} minC={r['minContrast']} "
                  f"ovX={r['overflowX']} ov={len(r['overlaps'])} small={len(r['small'])} low={len(r['lowContrast'])} "
                  f"img={r['images'] if 'images' in r else '?'}/{len(r['brokenImages'])} nums={row['numbers']} unk={unk[:8]}")
            for k in ("overlaps", "small", "lowContrast"):
                for x in r[k][:4]:
                    print("    ", k, x)
    json.dump(summ, open(HERE / "summary.json", "w"), indent=1)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
