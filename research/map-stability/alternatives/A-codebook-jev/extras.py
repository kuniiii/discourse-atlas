"""Numbers for notes.md that the other scripts do not print. No Jev call. Writes out/extras.json.

  calibration of Jev's top-1 against the judge's first choice (jevstats uses "in the judge's set of one or two")
  the text twin (cosine and distil on the text Jev sees) on the 738 chapter-fix items, old text against new text
  cost: tokens per Jev call, projected cost for the whole corpus and for a month of growth
  how many rows of the jevfill level carry Jev's own answer
"""
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jevstats as js  # noqa: E402
import twin as tw  # noqa: E402
import method as meth  # noqa: E402
from common import jpath, K, item_text, text_hash  # noqa: E402
from sklearn.metrics import adjusted_rand_score

PRICE = 0.042e-6


def main():
    S, out = js.S, {}
    st = js.store("main")
    J = js.judge()
    JK = S["judge"]
    M = js.matrix(JK, st)
    top, p = M.argmax(1), M.max(1)
    first = np.array([top[i] == J[k][0] for i, k in enumerate(JK)])
    rows = []
    for a, b in ((0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 0.99), (0.99, 1.0001)):
        m = (p >= a) & (p < b)
        rows.append({"bin": f"{a:.2f}-{min(b, 1):.2f}", "n": int(m.sum()), "mean_p": round(float(p[m].mean()), 3),
                     "judge_first": round(float(first[m].mean()), 3)})
    out["calibration_vs_judge_first"] = {"bins": rows, "ece": round(sum(r["n"] * abs(r["mean_p"] - r["judge_first"]) for r in rows) / len(JK), 3),
                                         "mean_top_p": round(float(p.mean()), 3), "judge_first_rate": round(float(first.mean()), 3)}
    # when the judge named two options, how much mass does Jev put on the judge's second?
    two = [i for i, k in enumerate(JK) if len(J[k]) > 1]
    out["judge_second_option"] = {"n_items_with_two": len(two),
                                  "jev_mass_on_judge_second_mean": round(float(np.mean([M[i, J[JK[i]][1]] for i in two])), 3),
                                  "jev_mass_on_judge_second_ge_0.1": round(float(np.mean([M[i, J[JK[i]][1]] >= 0.1 for i in two])), 3),
                                  "jev_second_ge_0.1_when_judge_named_one": round(float(np.mean(
                                      [np.sort(M[i])[-2] >= 0.1 for i, k in enumerate(JK) if len(J[k]) == 1])), 3)}
    # text twin on the chapter-fix items
    s4 = S["s4"]
    params = json.load(open(jpath("twin-params.json")))["text-instr-bias"]
    D = np.load(jpath("emb-desc.npz"))["main_instr"][:K].astype(np.float64)
    En, Eo = tw.text_vectors(s4, "now"), tw.text_vectors(s4, "snapshot")
    b = np.array(params["bias"])
    Qn, Qo = tw.member(En @ D.T, params["T"], params["tau"], b), tw.member(Eo @ D.T, params["T"], params["tau"], b)
    Mn, Mo = js.matrix(s4, st, "now"), js.matrix(s4, st, "snapshot")
    out["s4_changed_text"] = {"n": len(s4),
                              "text_cos_twin": {"top1_same": round(float((Qn.argmax(1) == Qo.argmax(1)).mean()), 4),
                                                "ari": round(float(adjusted_rand_score(Qn.argmax(1), Qo.argmax(1))), 4),
                                                "tv": round(float(0.5 * np.abs(Qn - Qo).sum(1).mean()), 4)},
                              "jev": {"top1_same": round(float((Mn.argmax(1) == Mo.argmax(1)).mean()), 4),
                                      "tv": round(float(0.5 * np.abs(Mn - Mo).sum(1).mean()), 4)},
                              "cos_old_vs_new_text_vector_median": round(float(np.median((En * Eo).sum(1))), 4)}
    rt = [k for k in S["repeat"] if js.NOW[k]["_stream"] == "talks"]
    noise = 1 - float((js.matrix(rt, st).argmax(1) == js.matrix(rt, js.store("repeat")).argmax(1)).mean())
    out["s4_changed_text"]["jev_expected_flips_from_repeat_noise_talks"] = round(noise * len(s4), 1)
    allr = 1 - float((js.matrix(S["repeat"], st).argmax(1) == js.matrix(S["repeat"], js.store("repeat")).argmax(1)).mean())
    out["s4_changed_text"]["jev_expected_flips_from_repeat_noise_all"] = round(allr * len(s4), 1)
    # cost
    L = json.load(open(jpath("jev-ledger.json")))
    per = L["by_pass"]["main"] / len(st) if False else None
    main_calls = 2256
    per = L["by_pass"]["main"] / main_calls
    months = collections.Counter(r["month"] for r in js.NOW.values())
    n_all = len(js.NOW)
    out["cost"] = {"ledger_tokens": L["input_tokens"], "ledger_calls": L["calls"], "ledger_usd": round(L["input_tokens"] * PRICE, 4),
                   "tokens_per_call_main": round(per, 1), "usd_per_item": round(per * PRICE, 7),
                   "items_now": n_all, "usd_all_items_once": round(n_all * per * PRICE, 3),
                   "items_2026_10": months.get("2026-10", 0), "items_2026_11": months.get("2026-11", 0),
                   "usd_per_month_growth_oct_nov_mean": round((months.get("2026-10", 0) + months.get("2026-11", 0)) / 2 * per * PRICE, 4),
                   "seconds_main_pass": 101, "calls_main_pass": main_calls}
    from harness import data
    ctx = data.load("now")
    stj = meth.jev_store()
    n_j = sum(text_hash(item_text(js.NOW[k])) in stj for k in ctx.keys)
    out["jevfill_rows_with_jev"] = {"rows": int(n_j), "of": int(ctx.n), "share": round(n_j / ctx.n, 4)}
    json.dump(out, open(jpath("extras.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
