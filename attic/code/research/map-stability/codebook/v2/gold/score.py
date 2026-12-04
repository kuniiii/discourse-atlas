#!/usr/bin/env python3
"""Score Jev's codebook v2 (v2c) answers against two blind readers. Recomputes every number in ../errorrate.md.

  .venv/bin/python research/map-stability/codebook/v2/gold/score.py

Reads sample.json (sample.py), judge_a.jsonl and judge_b.jsonl (the readers' answers), the Jev store
../out/jev-v2c.json and the corpus. Writes scores.json and scores.md (the tables) next to this file.

Definitions
- A reader's set: the reader's best region, plus the second if the reader gave one.
- Jev's answer: its top option over the 18 regions and "None of these" (first maximum, as build.py).
- Jev is right for a reader when its top option is in that reader's set.
- Headline: the mean of the two readers' accuracies (fixed before the readers answered).
  Strict: right for both readers. Lenient: right for at least one.
- Intervals: Wilson 95% for a plain share; percentile bootstrap over works (10,000 draws, seed below) for a mean.
- Confidence bands use Jev's top probability: >= 0.7, 0.5 to 0.7, < 0.5.
- ECE: 10 equal bins of width 0.1 on Jev's top probability; per bin |mean probability - mean rightness|, weighted by
  the share of works in the bin. Rightness is the mean over the two readers (0, 0.5 or 1).
- Per region, Jev precision: of works Jev puts in the region, the mean reader rightness. Recall: of (work, reader)
  pairs where the reader's best is the region, the share where Jev's top is that region. Shown with n; under 10 is
  flagged as too few to tell.
"""
import collections, json, math, pathlib, sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import jev_v2 as J  # noqa: E402

VER = "v2c"
BOOT_SEED = 20261203
NBOOT = 10000
MIN_N = 10
CODES = J.CB.shorts(VER)
NAMES = dict(zip(CODES, J.CB.names(VER)))


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


def boot(x, rng):
    x = np.asarray(x, float)
    idx = rng.integers(0, len(x), (NBOOT, len(x)))
    m = x[idx].mean(1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def pct(t):
    return f"{100 * t[0]:.1f}% ({100 * t[1]:.1f} to {100 * t[2]:.1f})"


def load_judge(name):
    out = {}
    for line in open(HERE / f"judge_{name}.jsonl"):
        if line.strip():
            a = json.loads(line)
            assert a["best"] in CODES, a
            assert a.get("second") in CODES + [None], a
            out[a["sid"]] = a
    return out


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / n / n
    return (po - pe) / (1 - pe)


def main():
    S = json.load(open(HERE / "sample.json"))
    rows = S["rows"]
    its = J.items()
    st = json.load(open(J.OUT / f"jev-{VER}.json"))
    assert st["fingerprint"] == J.fingerprint(VER)
    JA, JB = load_judge("a"), load_judge("b")
    sids = [r["sid"] for r in rows]
    assert set(JA) == set(sids) == set(JB), "a judge file does not cover the sample exactly"
    rng = np.random.default_rng(BOOT_SEED)

    W = []  # one record per work
    for r in rows:
        it = its[r["id"]]
        a = st["answers"][J.common.text_hash(J.common.item_text(it))]
        v = [a["p"][NAMES[c]] for c in CODES]
        top = max(range(len(v)), key=lambda j: (v[j], -j))
        sec = max((j for j in range(len(v)) if j != top), key=lambda j: (v[j], -j))
        assert CODES[top] == r["jev_top"]
        sa = {JA[r["sid"]]["best"]} | ({JA[r["sid"]]["second"]} if JA[r["sid"]].get("second") else set())
        sb = {JB[r["sid"]]["best"]} | ({JB[r["sid"]]["second"]} if JB[r["sid"]].get("second") else set())
        W.append({"sid": r["sid"], "id": r["id"], "title": it["title"], "stream": r["stream"], "band": r["jev_band"],
                  "top": CODES[top], "p": v[top], "top2": CODES[sec], "p2": v[sec],
                  "a_best": JA[r["sid"]]["best"], "b_best": JB[r["sid"]]["best"], "a_set": sorted(sa), "b_set": sorted(sb),
                  "a_note": JA[r["sid"]].get("note"), "b_note": JB[r["sid"]].get("note"),
                  "ra": int(CODES[top] in sa), "rb": int(CODES[top] in sb)})
    n = len(W)
    for w in W:
        w["r"] = (w["ra"] + w["rb"]) / 2
        w["x"] = ((w["top"] == w["a_best"]) + (w["top"] == w["b_best"])) / 2   # exact: Jev's top is the reader's best
    R = {"n": n, "seed_sample": S["seed"], "seed_boot": BOOT_SEED}

    # readers against each other
    ab = [w["a_best"] for w in W], [w["b_best"] for w in W]
    R["judges"] = {
        "top1_same": wilson(sum(x == y for x, y in zip(*ab)), n),
        "kappa_top1": kappa(*ab),
        "sets_overlap": wilson(sum(bool(set(w["a_set"]) & set(w["b_set"])) for w in W), n),
        "jaccard_mean": float(np.mean([len(set(w["a_set"]) & set(w["b_set"])) / len(set(w["a_set"]) | set(w["b_set"]))
                                       for w in W])),
        "a_best_in_b_set": wilson(sum(w["a_best"] in w["b_set"] for w in W), n),
        "b_best_in_a_set": wilson(sum(w["b_best"] in w["a_set"] for w in W), n),
        "a_seconds": sum(len(w["a_set"]) == 2 for w in W), "b_seconds": sum(len(w["b_set"]) == 2 for w in W),
        "a_none": sum(w["a_best"] == "none" for w in W), "b_none": sum(w["b_best"] == "none" for w in W),
    }
    R["judges"]["reader_vs_reader_mean"] = boot([((w["a_best"] in w["b_set"]) + (w["b_best"] in w["a_set"])) / 2
                                                 for w in W], rng)

    # Jev against the readers
    ov = [w for w in W if set(w["a_set"]) & set(w["b_set"])]
    R["jev"] = {
        "vs_a": wilson(sum(w["ra"] for w in W), n),
        "vs_b": wilson(sum(w["rb"] for w in W), n),
        "mean": boot([w["r"] for w in W], rng),
        "strict_both": wilson(sum(w["ra"] and w["rb"] for w in W), n),
        "lenient_either": wilson(sum(w["ra"] or w["rb"] for w in W), n),
        "on_overlap_n": len(ov),
        "on_overlap": wilson(sum(w["top"] in set(w["a_set"]) & set(w["b_set"]) for w in ov), len(ov)),
        "exact_top1_a": wilson(sum(w["top"] == w["a_best"] for w in W), n),
        "exact_top1_b": wilson(sum(w["top"] == w["b_best"] for w in W), n),
        "exact_mean": boot([w["x"] for w in W], rng),
        "on_agreed_top1_n": sum(w["a_best"] == w["b_best"] for w in W),
        "on_agreed_top1": wilson(sum(w["top"] == w["a_best"] for w in W if w["a_best"] == w["b_best"]),
                                 sum(w["a_best"] == w["b_best"] for w in W)),
    }

    # by confidence band and calibration
    def cband(p):
        return "top >= 0.7" if p >= 0.7 else ("0.5 to 0.7" if p >= 0.5 else "under 0.5")
    R["by_conf"] = {}
    for b in ["top >= 0.7", "0.5 to 0.7", "under 0.5"]:
        g = [w for w in W if cband(w["p"]) == b]
        R["by_conf"][b] = {"n": len(g), "mean_p": float(np.mean([w["p"] for w in g])), "mean": boot([w["r"] for w in g], rng),
                           "strict": wilson(sum(w["ra"] and w["rb"] for w in g), len(g)),
                           "exact": float(np.mean([w["x"] for w in g])),
                           "lenient": wilson(sum(w["ra"] or w["rb"] for w in g), len(g))}
    R["by_band"] = {}
    for b in ["clear", "split", "lean", "nohome", "none"]:
        g = [w for w in W if w["band"] == b]
        R["by_band"][b] = {"n": len(g), "mean": float(np.mean([w["r"] for w in g])) if g else None,
                           "top2_in_either_when_wrong": None}
    # split works: is Jev's second region the one the readers chose when its top was not?
    g = [w for w in W if w["band"] == "split"]
    R["split_top_or_second_mean"] = float(np.mean([((w["top"] in w["a_set"] or w["top2"] in w["a_set"]) +
                                                    (w["top"] in w["b_set"] or w["top2"] in w["b_set"])) / 2 for w in g]))
    bins = []
    ece = {"mean": 0.0, "strict": 0.0, "lenient": 0.0, "exact": 0.0}
    for k in range(10):
        lo, hi = k / 10, (k + 1) / 10
        g = [w for w in W if lo <= w["p"] < hi or (k == 9 and w["p"] == 1.0)]
        if not g:
            continue
        mp = float(np.mean([w["p"] for w in g]))
        acc = {"mean": float(np.mean([w["r"] for w in g])),
               "strict": float(np.mean([w["ra"] and w["rb"] for w in g])),
               "lenient": float(np.mean([w["ra"] or w["rb"] for w in g])),
               "exact": float(np.mean([w["x"] for w in g]))}
        for key in ece:
            ece[key] += len(g) / n * abs(mp - acc[key])
        bins.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": len(g), "mean_p": mp, **acc})
    R["calibration"] = {"bins": bins, "ece": ece, "mean_p": float(np.mean([w["p"] for w in W]))}

    R["by_stream"] = {s: {"n": len([w for w in W if w["stream"] == s]),
                          "mean": float(np.mean([w["r"] for w in W if w["stream"] == s]))}
                      for s in ["talks", "venue", "arxiv", "news", "yc", "podcasts"]}

    # per region
    R["regions"] = {}
    for c in CODES:
        g = [w for w in W if w["top"] == c]
        pairs = [(w, x) for w in W for x in ("a", "b") if w[f"{x}_best"] == c]
        prec = (float(np.mean([w["r"] for w in g])) if g else None)
        rec = wilson(sum(w["top"] == c for w, _ in pairs), len(pairs)) if pairs else None
        R["regions"][c] = {"name": NAMES[c], "jev_n": len(g), "precision": prec,
                           "reader_n": len(pairs), "recall": rec[0] if rec else None,
                           "reader_a_n": sum(w["a_best"] == c for w in W), "reader_b_n": sum(w["b_best"] == c for w in W),
                           "too_few": len(g) < MIN_N or len(pairs) < MIN_N}

    for c in CODES:
        R["regions"][c]["recall_misses"] = collections.Counter(w["top"] for w in W for x in ("a", "b")
                                                               if w[f"{x}_best"] == c and w["top"] != c).most_common(3)
    # where Jev goes wrong
    conf = collections.Counter()
    for w in W:
        for x in ("a", "b"):
            if not w[f"r{x}"]:
                conf[(w["top"], w[f"{x}_best"])] += 1
    R["confusions"] = [[a, b, k] for (a, b), k in conf.most_common(12)]
    wrong = [w for w in W if not (w["ra"] or w["rb"])]
    wrong.sort(key=lambda w: (w["a_best"] != w["b_best"], -w["p"], w["sid"]))
    R["disagreements"] = wrong[:10]
    R["n_wrong_for_both"] = len(wrong)
    R["works"] = W

    json.dump(R, open(HERE / "scores.json", "w"), indent=1)
    write_md(R)
    print(open(HERE / "scores.md").read())


def write_md(R):
    J_, j = R["judges"], R["jev"]
    L = [f"# Scores (computed by score.py; n = {R['n']} works)", "",
         "## Reader against reader", "",
         f"- Same best region: {pct(J_['top1_same'])}; Cohen's kappa on the best region {J_['kappa_top1']:.3f}",
         f"- Sets overlap (share a region): {pct(J_['sets_overlap'])}; mean Jaccard {J_['jaccard_mean']:.3f}",
         f"- Reader A's best in B's set: {pct(J_['a_best_in_b_set'])}; B's best in A's set: {pct(J_['b_best_in_a_set'])}",
         f"- Reader against reader, scored like Jev (mean of both directions): {pct(J_['reader_vs_reader_mean'])}",
         f"- Second regions given: A {J_['a_seconds']}, B {J_['b_seconds']}; 'None' as best: A {J_['a_none']}, B {J_['b_none']}",
         "", "## Jev's top region against the readers", "",
         f"- Against reader A: {pct(j['vs_a'])}", f"- Against reader B: {pct(j['vs_b'])}",
         f"- **Mean of the two (headline): {pct(j['mean'])}**",
         f"- Strict, right for both readers: {pct(j['strict_both'])}",
         f"- Lenient, right for at least one: {pct(j['lenient_either'])}",
         f"- On the {j['on_overlap_n']} works where the readers' sets overlap, Jev's top in the overlap: {pct(j['on_overlap'])}",
         f"- Exact match with a reader's best only: A {pct(j['exact_top1_a'])}, B {pct(j['exact_top1_b'])}; mean {pct(j['exact_mean'])}",
         f"- On the {j['on_agreed_top1_n']} works where both readers gave the same best region, Jev's top equals it: {pct(j['on_agreed_top1'])}",
         "", "## By Jev's confidence (top probability)", "",
         "| Band | Works | Mean top p | Right (mean of readers) | Strict | Lenient | Exact best |", "| --- | ---: | ---: | --- | ---: | ---: | ---: |"]
    for b, d in R["by_conf"].items():
        L.append(f"| {b} | {d['n']} | {d['mean_p']:.2f} | {pct(d['mean'])} | {100 * d['strict'][0]:.1f}% | {100 * d['lenient'][0]:.1f}% | {100 * d['exact']:.1f}% |")
    L += ["", "By the map's bands: " + "; ".join(f"{b} {d['n']} works, {100 * d['mean']:.1f}% right" for b, d in R["by_band"].items() if d["n"]),
          f"Split works: Jev's top or second region in the reader's set, mean of readers: {100 * R['split_top_or_second_mean']:.1f}%",
          "", "## Calibration", "", "| Top p bin | Works | Mean top p | Right (mean) | Strict | Lenient | Exact best |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for b in R["calibration"]["bins"]:
        L.append(f"| {b['bin']} | {b['n']} | {b['mean_p']:.2f} | {100 * b['mean']:.1f}% | {100 * b['strict']:.1f}% | {100 * b['lenient']:.1f}% | {100 * b['exact']:.1f}% |")
    e = R["calibration"]["ece"]
    L += ["", f"ECE (10 bins): against the mean of readers {e['mean']:.3f}; strict {e['strict']:.3f}; lenient {e['lenient']:.3f}; exact best {e['exact']:.3f}. "
          f"Mean top p {R['calibration']['mean_p']:.3f}.",
          "", "## By stream", "", "; ".join(f"{s} {d['n']} works, {100 * d['mean']:.1f}% right" for s, d in R["by_stream"].items()),
          "", "## Per region", "",
          "| Region | Jev puts here | Precision | Readers' best here (A+B) | Recall | Enough to tell | Recall misses go to |",
          "| --- | ---: | ---: | ---: | ---: | --- | --- |"]
    for c, d in sorted(R["regions"].items(), key=lambda x: -x[1]["jev_n"]):
        pr = f"{100 * d['precision']:.0f}%" if d["precision"] is not None else "-"
        rc = f"{100 * d['recall']:.0f}%" if d["recall"] is not None else "-"
        L.append(f"| {d['name']} | {d['jev_n']} | {pr} | {d['reader_n']} ({d['reader_a_n']}+{d['reader_b_n']}) | {rc} | "
                 f"{'too few' if d['too_few'] else 'yes'} | {', '.join(f'{a} {k}' for a, k in d['recall_misses'])} |")
    L += ["", "## Most common confusions (Jev's top, reader's best, count of reader-work pairs)", ""]
    L += [f"- {NAMES[a]} -> {NAMES[b]}: {k}" for a, b, k in R["confusions"]]
    L += ["", f"## Clearest disagreements (Jev wrong for both readers: {R['n_wrong_for_both']} works; readers agreeing first, then by Jev's top p)", ""]
    for w in R["disagreements"]:
        L.append(f"- {w['sid']} ({w['stream']}) \"{w['title']}\": Jev {w['top']} {w['p']:.2f} (then {w['top2']} {w['p2']:.2f}); "
                 f"A {'/'.join(w['a_set'])}; B {'/'.join(w['b_set'])}. Notes: A {w['a_note']}; B {w['b_note']}")
    (HERE / "scores.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
