"""Score the about-AI flag on the history items (the gate in research/sources-history.md).

  python3 -I scripts/corpus/ai_flag_audit_history.py SCRATCH_DIR

Reads corpus/work/ai-audit-history-sample.json (588 items drawn at random from 32 strata: source x flag cell x
half-year, with each stratum's population size; plus 240 more in the four Hacker News "neither" strata, added after the
first scoring because one hit in 19 swung a half-year's recall by 18 points) and the final verdicts SCRATCH_DIR/hist-final-{1,2}.tsv (two
independent judges per item, disagreements settled by an adjudicator; all read whole abstracts). Copies the verdicts
into corpus/work/ai-audit-history-verdicts.tsv and writes areas/ai-discourse/labels/ai-audit-history.json.

Estimates are weighted by stratum size, so they hold for the population, not the sample:
  precision  of items the flag keeps (word rule or Jev), the share judged about AI
  recall     of items judged about AI, the share the flag keeps (the "neither" cell holds the misses)
per source, per half-year and overall; unsure verdicts are left out. Gate: precision and recall 0.90 or more overall,
and no half-year more than 5 points from its source's overall figure.
"""
import collections, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
W = os.path.join(ROOT, "corpus", "work")
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)


def main(sp):
    S = json.load(open(os.path.join(W, "ai-audit-history-sample.json")))
    v, how = {}, {}
    rows = ["key\tverdict\thow"]
    import glob
    for f in sorted(glob.glob(os.path.join(sp, "hist-final-*.tsv"))):  # 1 and 2: the first draw; 3: the extension
        for l in open(f).read().splitlines()[1:]:
            p = l.split("\t")
            if len(p) >= 2 and p[0]:
                v[p[0]], how[p[0]] = p[1].strip().lower(), (p[2].strip() if len(p) > 2 else "")
                rows.append("\t".join(p[:3]))
    open(os.path.join(W, "ai-audit-history-verdicts.tsv"), "w").write("\n".join(rows) + "\n")
    sizes = S["strata_sizes"]
    judged = collections.defaultdict(lambda: [0, 0, 0])  # yes, no, unsure per stratum
    for x in S["sample"]:
        t = v.get(x["key"])
        judged[x["stratum"]][0 if t == "yes" else 1 if t == "no" else 2] += 1
    missing = [x["key"] for x in S["sample"] if x["key"] not in v]

    def est(filt):
        """Weighted totals over strata matching filt: estimated AI items kept, kept, AI items overall."""
        ai_kept = kept = ai_all = 0.0
        for st, n in sizes.items():
            if not filt(st):
                continue
            y, no, _ = judged[st]
            if y + no == 0:
                continue
            share = y / (y + no)
            cell = st.split("|")[1]
            ai_all += n * share
            if cell != "neither":
                kept += n
                ai_kept += n * share
        return {"precision": round(ai_kept / kept, 3) if kept else None, "recall": round(ai_kept / ai_all, 3) if ai_all else None,
                "kept": round(kept), "ai_estimated": round(ai_all)}

    out = {"sample": len(S["sample"]), "verdicts": dict(collections.Counter(v.values())), "missing": missing,
           "adjudicated": sum(1 for h in how.values() if h == "adjudicated"),
           "by_stratum": {st: {"population": sizes[st], "yes": judged[st][0], "no": judged[st][1], "unsure": judged[st][2]} for st in sorted(sizes)},
           "overall": est(lambda st: True)}
    for src in ("hn", "arxiv"):
        out[src] = est(lambda st, s=src: st.startswith(s + "|"))
        out[src]["by_half"] = {h: est(lambda st, s=src, h=h: st.startswith(s + "|") and st.endswith(h))
                               for h in ("2025-H1", "2025-H2", "2026-H1", "2026-H2")}
    gate = []
    for src in ("hn", "arxiv"):
        for m in ("precision", "recall"):
            if (out[src][m] or 0) < 0.9:
                gate.append(f"{src} {m} {out[src][m]}")
            for h, e in out[src]["by_half"].items():
                if e[m] is not None and abs(e[m] - out[src][m]) > 0.05:
                    gate.append(f"{src} {h} {m} {e[m]} vs {out[src][m]}")
    out["gate"] = {"passed": not gate, "fails": gate}
    json.dump(out, open(os.path.join(LABELS, "ai-audit-history.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("sample", "verdicts", "adjudicated", "overall", "hn", "arxiv", "gate")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
