"""Score the about-AI flag on the venue papers taken whole (CHI, PACM HCI, DIS, IUI, C&C; research/sources-history.md).

  python3 -I scripts/corpus/ai_flag_audit_venues.py SCRATCH_DIR

Reads corpus/work/ai-audit-venues-sample.json (608 papers drawn at random from 40 strata: venue x flag cell x year,
with each stratum's population size; the large "neither" strata were drawn larger before judging) and the final
verdicts SCRATCH_DIR/ven-final-{1,2}.tsv (two independent judges per paper reading the whole abstract, disagreements
settled by an adjudicator). Copies the verdicts to corpus/work/ai-audit-venues-verdicts.tsv and writes
areas/ai-discourse/labels/ai-audit-venues.json (counts and rates only; committed, like ai-audit-history.json).
Estimates are weighted by stratum size: precision is the share of kept papers (word rule or Jev) judged about AI,
recall the share of papers judged about AI that are kept. Gate: 0.90 or more overall and
per venue with 300 or more papers, and no year more than 5 points from its venue's figure.
"""
import collections, glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = os.path.join(ROOT, "corpus", "work")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)


def main(sp):
    S = json.load(open(os.path.join(W, "ai-audit-venues-sample.json")))
    v, how, rows = {}, {}, ["key\tverdict\thow"]
    for f in sorted(glob.glob(os.path.join(sp, "ven-final-*.tsv"))):
        for l in open(f).read().splitlines()[1:]:
            p = l.split("\t")
            if len(p) >= 2 and p[0]:
                v[p[0]], how[p[0]] = p[1].strip().lower(), (p[2].strip() if len(p) > 2 else "")
                rows.append("\t".join(p[:3]))
    open(os.path.join(W, "ai-audit-venues-verdicts.tsv"), "w").write("\n".join(rows) + "\n")
    sizes = S["strata_sizes"]
    judged = collections.defaultdict(lambda: [0, 0, 0])
    for x in S["sample"]:
        t = v.get(x["key"])
        judged[x["stratum"]][0 if t == "yes" else 1 if t == "no" else 2] += 1

    def est(filt):
        ai_kept = kept = ai_all = 0.0
        for st, n in sizes.items():
            if not filt(st):
                continue
            y, no, _ = judged[st]
            if y + no == 0:
                continue
            share = y / (y + no)
            ai_all += n * share
            if st.split("|")[1] != "neither":
                kept += n
                ai_kept += n * share
        return {"precision": round(ai_kept / kept, 4) if kept else None, "recall": round(ai_kept / ai_all, 4) if ai_all else None,
                "kept": round(kept), "ai_estimated": round(ai_all), "population": sum(n for st, n in sizes.items() if filt(st))}

    venues = sorted({st.split("|")[0] for st in sizes})
    out = {"sample": len(S["sample"]), "verdicts": dict(collections.Counter(v.values())), "missing": [x["key"] for x in S["sample"] if x["key"] not in v],
           "adjudicated": sum(1 for h in how.values() if h == "adjudicated"),
           "by_stratum": {st: {"population": sizes[st], "yes": judged[st][0], "no": judged[st][1], "unsure": judged[st][2]} for st in sorted(sizes)},
           "overall": est(lambda st: True)}
    gate = []
    for m in ("precision", "recall"):
        if (out["overall"][m] or 0) < 0.9:
            gate.append(f"overall {m} {out['overall'][m]}")
    for ven in venues:
        out[ven] = est(lambda st, ven=ven: st.startswith(ven + "|"))
        out[ven]["by_year"] = {y: est(lambda st, ven=ven, y=y: st.startswith(ven + "|") and st.endswith("|" + y)) for y in ("2025", "2026")}
        if out[ven]["population"] >= 300:
            for m in ("precision", "recall"):
                if (out[ven][m] or 0) < 0.9:
                    gate.append(f"{ven} {m} {out[ven][m]}")
                for y, e in out[ven]["by_year"].items():
                    if e[m] is not None and abs(e[m] - out[ven][m]) > 0.05:
                        gate.append(f"{ven} {y} {m} {e[m]} vs {out[ven][m]}")
    out["gate"] = {"passed": not gate, "fails": gate}
    json.dump(out, open(os.path.join(LABELS, "ai-audit-venues.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ["sample", "verdicts", "adjudicated", "overall"] + venues + ["gate"]}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
