"""Ask Jev (TypeSafe, jev-1.14.0) the codebook question. Peter's OK for Jev at cents per run (CLAUDE.md, 1 Dec 2026);
this study's budget is at most $0.50 in all (0.042 dollars per million input tokens), counted in out/jev-ledger.json.

  python jev_run.py test            one call, prints tokens and the answer
  python jev_run.py main            sample.main and the "now" text of sample.s4, codebook "main"
  python jev_run.py s4old           the snapshot text of sample.s4, codebook "main"
  python jev_run.py repeat          sample.repeat again, codebook "main" (Jev is not deterministic)
  python jev_run.py para            sample.repeat, paraphrased codebook
  python jev_run.py all             every item of the current corpus, codebook "main" (store jev-main.json)

Answers are cached by codebook wording and the sha1 of the exact text sent (out/jev-PASS.json), so a rerun or a
corpus rebuild never asks again for a text it has seen: a run only asks for what is missing. "main" and "s4old"
share one store (out/jev-main.json): an answer belongs to a text, not to a corpus version.
The key is read from ~/.config/jev/env at run time and never written anywhere. Every call goes through polite (skill
polite-fetch): it keeps Jev's slots, retries 429/503 and stops for good on 403.
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_items, item_text, text_hash, codebook, jpath  # noqa: E402
sys.path.insert(0, os.path.expanduser("~/dotclaude/skills/polite-fetch/scripts"))
import polite  # noqa: E402

AGENT = "canon-atlas/0.4 (map-stability codebook)"
MODEL = "jev-1.14.0"
PRICE = 0.042e-6
STOP_TOKENS = 9_500_000            # $0.40: stop well before the $0.50 budget
STOP_TOKENS_ALL = 33_000_000       # pass "all" (Peter's OK, 2 Dec 2026: Jev on every item, about $0.94): stop by $1.39 in all
URL = "https://api.typesafe.ai/v1/systemone"


def key():
    s = open(os.path.expanduser("~/.config/jev/env")).read()
    return re.search(r"^\s*(?:export\s+)?(?:JEV|TYPESAFE)_API_KEY\s*=\s*[\"']?([^\"'\s]+)", s, re.M).group(1)


def ledger():
    p = jpath("jev-ledger.json")
    return json.load(open(p)) if os.path.exists(p) else {"input_tokens": 0, "calls": 0, "by_pass": {}}


def save_ledger(L):
    L["cost_usd"] = round(L["input_tokens"] * PRICE, 4)
    json.dump(L, open(jpath("jev-ledger.json"), "w"), indent=1)


def question(wording):
    ins, opts = codebook(wording)
    return {"region": {"type": "choice", "instructions": ins, "criteria": dict(opts)}}


def ask(text, wording, k):
    body = json.dumps({"model": MODEL, "state": {"item": text}, "questions": question(wording)}).encode()
    res = json.loads(polite.get(URL, agent=AGENT, data=body, method="POST", timeout=60,
                                headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
    a = res["answers"]["region"]
    return ({"p": {o: round(float(p), 4) for o, p in a["probabilities"].items()}, "conf": a.get("confidence"),
             "model": res.get("model")}, (res.get("usage") or {}).get("input_tokens", 0))


def run(pass_name):
    S = json.load(open(jpath("sample.json"))) if pass_name != "all" else {}
    now = load_items("now")
    wording = "para" if pass_name == "para" else "main"
    store = {"all": "jev-main.json", "main": "jev-main.json", "s4old": "jev-main.json", "repeat": "jev-repeat.json", "para": "jev-para.json"}[pass_name]
    path = jpath(store)
    cache = json.load(open(path)) if os.path.exists(path) else {"wording": wording, "model": MODEL, "answers": {}}
    if pass_name == "all":
        texts = [item_text(r) for r in now.values()]
    elif pass_name == "main":
        texts = [item_text(now[k]) for k in S["main"]] + [item_text(now[k]) for k in S["s4"]]
    elif pass_name == "s4old":
        old = load_items("snapshot")
        texts = [item_text(old[k]) for k in S["s4"]]
    else:
        texts = [item_text(now[k]) for k in S["repeat"]]
    todo = list(dict.fromkeys(t for t in texts if text_hash(t) not in cache["answers"]))
    L = ledger()
    print(f"{pass_name}: {len(texts)} texts, {len(todo)} to ask; ledger so far {L['input_tokens']} tokens ${L['input_tokens'] * PRICE:.4f}", flush=True)
    k, blocked, stop = key(), [], []

    def one(t):
        if blocked or stop:
            return t, None, 0
        try:
            return (t, *ask(t, wording, k))
        except polite.Blocked as e:       # Jev refused us: stop, never retry
            blocked.append(str(e))
        except Exception as e:  # noqa: BLE001  (no answer: asked again next run)
            print("  error", str(e)[:120], flush=True)
        return t, None, 0

    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        for n, (t, ans, tok) in enumerate(ex.map(one, todo)):
            if ans:
                cache["answers"][text_hash(t)] = ans
                L["input_tokens"] += tok
                L["calls"] += 1
                L["by_pass"][pass_name] = L["by_pass"].get(pass_name, 0) + tok
            if L["input_tokens"] >= (STOP_TOKENS_ALL if pass_name == "all" else STOP_TOKENS) and not stop:
                stop.append(n)
                print("  budget stop reached", flush=True)
            if n % 200 == 0:
                json.dump(cache, open(path, "w")); save_ledger(L)
                print(f"  {n}/{len(todo)} tokens {L['input_tokens']} (${L['input_tokens'] * PRICE:.4f}) {time.time() - t0:.0f} s", flush=True)
    json.dump(cache, open(path, "w")); save_ledger(L)
    print(f"{pass_name} done: store {len(cache['answers'])}, ledger {L['input_tokens']} tokens ${L['input_tokens'] * PRICE:.4f}, "
          f"{time.time() - t0:.0f} s", flush=True)
    if blocked:
        sys.exit(f"stopped: {blocked[0]}")


def test():
    S = json.load(open(jpath("sample.json"))) if pass_name != "all" else {}
    now = load_items("now")
    t = item_text(now[S["main"][0]])
    ans, tok = ask(t, "main", key())
    L = ledger()
    L["input_tokens"] += tok; L["calls"] += 1; L["by_pass"]["test"] = L["by_pass"].get("test", 0) + tok
    save_ledger(L)
    print("tokens", tok, "text chars", len(t)); print(json.dumps(ans, indent=1))


if __name__ == "__main__":
    test() if sys.argv[1] == "test" else run(sys.argv[1])
