"""What Jev's codebook answers say: peakedness, "none", repeat and wording agreement, agreement with the blind judge,
calibration, and the S4 text change. Writes out/jev-stats.json. No Jev call here (reads the stores).
"""
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_items, item_text, text_hash, names, jpath, SHORT, K  # noqa: E402
from harness import metrics  # noqa: E402
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

NOW = load_items("now")
OLD = load_items("snapshot")
S = json.load(open(jpath("sample.json")))


def store(name):
    return json.load(open(jpath(f"jev-{name}.json")))["answers"]


def vec(ans, wording="main"):
    nm = names(wording)
    v = np.array([ans["p"].get(n, 0.0) for n in nm], dtype=np.float64)
    return v / v.sum()


def matrix(keys, st, version="now", wording="main"):
    items = NOW if version == "now" else OLD
    return np.array([vec(st[text_hash(item_text(items[k]))], wording) for k in keys])


def judge():
    """{key: [best, second?]} from out/judge-answers.txt (J-number = position in sample.judge)."""
    out = {}
    for line in open(jpath("judge-answers.txt")):
        if line.startswith("J"):
            p = line.split()
            out[S["judge"][int(p[0][1:])]] = [SHORT.index(x) for x in p[1:]]
    return out


def pair(Ma, Mb, keys):
    """Agreement of two membership sets over the same fixed codebook columns (no alignment needed: identity is by
    definition), plus the harness's compare (Hungarian alignment) for comparability with other methods."""
    la, lb = Ma.argmax(1), Mb.argmax(1)
    out = {"n": len(keys), "top1_same": round(float((la == lb).mean()), 4),
           "ari": round(float(adjusted_rand_score(la, lb)), 4), "nmi": round(float(normalized_mutual_info_score(la, lb)), 4),
           "tv_fixed": round(float(0.5 * np.abs(Ma - Mb).sum(1).mean()), 4)}
    ka = np.array(keys)
    c = metrics.compare({"keys": ka, "M": Ma, "none": K}, {"keys": ka, "M": Mb, "none": K})
    out["harness"] = {k: c[k] for k in ("ari", "nmi", "tv", "jaccard06")}
    return out


def vs_judge(M, keys, J):
    top = M.argmax(1)
    inset = [top[i] in J[k] for i, k in enumerate(keys)]
    first = [top[i] == J[k][0] for i, k in enumerate(keys)]
    # probability mass the method puts on the judge's set
    mass = [M[i, J[k]].sum() for i, k in enumerate(keys)]
    return {"n": len(keys), "top1_in_judge_set": round(float(np.mean(inset)), 4),
            "top1_is_judge_first": round(float(np.mean(first)), 4), "mass_on_judge_set": round(float(np.mean(mass)), 4)}


def calibration(M, keys, J, bins=(0, 0.5, 0.7, 0.9, 0.99, 1.0001)):
    top, p = M.argmax(1), M.max(1)
    ok = np.array([top[i] in J[k] for i, k in enumerate(keys)])
    rows = []
    for a, b in zip(bins[:-1], bins[1:]):
        m = (p >= a) & (p < b)
        if m.sum():
            rows.append({"bin": f"{a:.2f}-{min(b, 1):.2f}", "n": int(m.sum()), "mean_p": round(float(p[m].mean()), 3),
                         "agree": round(float(ok[m].mean()), 3)})
    # every option's probability against "the judge named it" (judge set of one or two)
    P, Y = [], []
    for i, k in enumerate(keys):
        for g in range(M.shape[1]):
            P.append(M[i, g]); Y.append(g in J[k])
    P, Y = np.array(P), np.array(Y)
    opt = []
    for a, b in ((0, 0.05), (0.05, 0.3), (0.3, 0.7), (0.7, 0.95), (0.95, 1.0001)):
        m = (P >= a) & (P < b)
        if m.sum():
            opt.append({"bin": f"{a:.2f}-{min(b, 1):.2f}", "n": int(m.sum()), "mean_p": round(float(P[m].mean()), 3),
                        "judge_named": round(float(Y[m].mean()), 3)})
    ece = sum(r["n"] * abs(r["mean_p"] - r["agree"]) for r in rows) / len(keys)
    return {"top1_bins": rows, "top1_ece": round(float(ece), 3), "option_bins": opt}


def shape(M, keys):
    p = np.sort(M, 1)[:, ::-1]
    ent = -(np.where(M > 0, M * np.log(M), 0)).sum(1)
    st = np.array([NOW[k]["_stream"] for k in keys])
    w = np.array([NOW[k]["pool_weight"] or 0 for k in keys])
    out = {"n": len(keys), "top_ge_0.99": round(float((p[:, 0] >= 0.99).mean()), 4),
           "top_ge_0.9": round(float((p[:, 0] >= 0.9).mean()), 4), "top_lt_0.5": round(float((p[:, 0] < 0.5).mean()), 4),
           "second_ge_0.2": round(float((p[:, 1] >= 0.2).mean()), 4), "second_ge_0.1": round(float((p[:, 1] >= 0.1).mean()), 4),
           "mean_entropy_nats": round(float(ent.mean()), 3), "n_options_ge_0.05_mean": round(float((M >= 0.05).sum(1).mean()), 3),
           "none_mass": round(float(M[:, K].mean()), 4), "none_top": round(float((M.argmax(1) == K).mean()), 4),
           "none_top_by_stream": {s: round(float((M[st == s].argmax(1) == K).mean()), 4) for s in sorted(set(st))},
           "top1_counts": {SHORT[g]: int(c) for g, c in sorted(collections.Counter(M.argmax(1).tolist()).items())}}
    # top-1 shares weighted like the map (stratified sample: weight = stratum size / stratum sample, times pool weight)
    return out


def main():
    main_st, rep_st, para_st = store("main"), store("repeat"), store("para")
    J = judge()
    res = {}
    keys = S["main"]
    M = matrix(keys, main_st)
    res["shape_main"] = shape(M, keys)
    rec = set(S["recent"])
    old_keys = [k for k in keys if NOW[k]["month"] < "2026-10"]
    new_keys = [k for k in keys if NOW[k]["month"] >= "2026-10"]
    res["growth_none"] = {"before_oct_n": len(old_keys), "oct_nov_n": len(new_keys),
                          "none_top_before": round(float((matrix(old_keys, main_st).argmax(1) == K).mean()), 4),
                          "none_top_oct_nov": round(float((matrix(new_keys, main_st).argmax(1) == K).mean()), 4),
                          "none_mass_before": round(float(matrix(old_keys, main_st)[:, K].mean()), 4),
                          "none_mass_oct_nov": round(float(matrix(new_keys, main_st)[:, K].mean()), 4),
                          "recent_extra_n": len(rec)}
    R = S["repeat"]
    Mm, Mr, Mp = matrix(R, main_st), matrix(R, rep_st), matrix(R, para_st, wording="para")
    res["repeat"] = pair(Mm, Mr, R)
    res["paraphrase"] = pair(Mm, Mp, R)
    res["paraphrase_vs_repeat"] = pair(Mr, Mp, R)
    # confusions for the paraphrase: which regions trade items
    conf = collections.Counter((SHORT[a], SHORT[b]) for a, b in zip(Mm.argmax(1), Mp.argmax(1)) if a != b)
    res["paraphrase_moves"] = [{"from": a, "to": b, "n": n} for (a, b), n in conf.most_common(12)]
    conf = collections.Counter((SHORT[a], SHORT[b]) for a, b in zip(Mm.argmax(1), Mr.argmax(1)) if a != b)
    res["repeat_moves"] = [{"from": a, "to": b, "n": n} for (a, b), n in conf.most_common(12)]
    JK = S["judge"]
    Mj = {"main": matrix(JK, main_st), "repeat": matrix(JK, rep_st), "para": matrix(JK, para_st, wording="para")}
    res["judge"] = {k: vs_judge(v, JK, J) for k, v in Mj.items()}
    res["judge"]["judge_two_options_share"] = round(float(np.mean([len(J[k]) > 1 for k in JK])), 4)
    res["judge"]["judge_none_first_share"] = round(float(np.mean([J[k][0] == K for k in JK])), 4)
    res["calibration_main"] = calibration(Mj["main"], JK, J)
    # all three Jev passes pooled for a less noisy calibration (450 answers on 150 items)
    res["calibration_pooled"] = calibration(np.vstack(list(Mj.values())), JK * 3, J)
    disagree = [{"key": k, "title": NOW[k]["title"][:90], "judge": [SHORT[g] for g in J[k]],
                 "jev": SHORT[int(Mj["main"][i].argmax())], "p": round(float(Mj["main"][i].max()), 2)}
                for i, k in enumerate(JK) if Mj["main"][i].argmax() not in J[k]]
    res["judge_disagreements"] = disagree
    # S4: the items whose text changed in the chapter fix, Jev on old and new text
    s4 = S["s4"]
    Mn, Mo = matrix(s4, main_st, "now"), matrix(s4, main_st, "snapshot")
    p4 = pair(Mn, Mo, s4)
    n_shared = 16965
    p4["corpus_tv_if_every_item_cached"] = round(float(0.5 * np.abs(Mn - Mo).sum(1).sum() / n_shared), 5)
    p4["corpus_top1_changed_share"] = round(float((Mn.argmax(1) != Mo.argmax(1)).sum() / n_shared), 5)
    p4["items_top1_changed"] = int((Mn.argmax(1) != Mo.argmax(1)).sum())
    res["s4_changed_text"] = p4
    conf = collections.Counter((SHORT[a], SHORT[b]) for a, b in zip(Mo.argmax(1), Mn.argmax(1)) if a != b)
    res["s4_moves"] = [{"from": a, "to": b, "n": n} for (a, b), n in conf.most_common(10)]
    # noise floor for S4: repeat agreement on the talks of the repeat set (S4 items are talks)
    rt = [k for k in R if NOW[k]["_stream"] == "talks"]
    res["repeat_talks_only"] = pair(matrix(rt, main_st), matrix(rt, rep_st), rt)
    json.dump(res, open(jpath("jev-stats.json"), "w"), indent=1)
    show = {k: v for k, v in res.items() if k not in ("judge_disagreements",)}
    print(json.dumps(show, indent=1)[:9000])
    print("judge disagreements", len(disagree))


if __name__ == "__main__":
    main()
