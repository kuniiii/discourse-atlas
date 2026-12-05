#!/usr/bin/env python3
"""Ask Jev (TypeSafe, jev-1.14.0) the v2 codebook question. Reuses the v1 runner's pieces
(../../alternatives/A-codebook-jev/jev_run.py: key, ledger, polite call settings) and its text (common.item_text).

  python jev_v2.py sample              write out/sample.json: a stratified pilot, all v1 no-home works, a repeat set
  python jev_v2.py test VER            one call, prints tokens and the answer
  python jev_v2.py ask VER pilot       the pilot works (stratified 1,500 plus every v1 no-home work)
  python jev_v2.py ask VER all         every item of the corpus
  python jev_v2.py ask VER repeat      the 300 repeat works again, into a separate store (Jev is not deterministic)

Budget (Peter, 2 Dec 2026: "you can use jev up to 5 dollar"): the shared ledger out/jev-ledger.json of the study had
$1.01; the hard cap for ledger plus calls in flight is CAP_USD = 6.00. Before every call the runner reserves a
worst-case token count for it and refuses the call if ledger + reservations would pass the cap.

Answers are cached per codebook version in out/jev-VER.json, keyed by the sha1 of the exact text sent; the store also
records the fingerprint of the question, and a run refuses a store whose fingerprint differs (a changed codebook must
get a new version name). The key is read from ~/.config/jev/env at run time and never written anywhere.
"""
import hashlib, json, os, pathlib, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
ALT = HERE.parent.parent / "alternatives" / "A-codebook-jev"
ROOT = HERE.parent.parent.parent.parent
OUT = HERE / "out"
sys.path.insert(0, str(ALT))
sys.path.insert(0, str(HERE))
import common  # noqa: E402  item_text, text_hash, v1 codebook
import jev_run as V1  # noqa: E402  key(), ledger(), save_ledger(), PRICE, URL, MODEL, polite
import codebook_v2 as CB  # noqa: E402

AGENT = "discourse-atlas/0.5 (+https://github.com/kuniiii/discourse-atlas) (codebook v2)"
CAP_USD = 6.00
RESERVE_TOKENS = 4000          # worst case per call; real calls are about 1,300 to 1,700
SEED = 20261202
N_PILOT = 1500
N_REPEAT = 300


def items():
    out = {}
    for line in open(ROOT / "corpus" / "items.jsonl"):
        r = json.loads(line)
        out[r["id"]] = r
    return out


def stream(it):
    if it["lens"] == "research":
        return "arxiv" if it["source_group"] == "arXiv" else "venue"
    return it["lens"]


# ---------------------------------------------------------------- v1 answers per work (dots)

def v1_probs(its):
    A = json.load(open(ALT / "out" / "jev-main.json"))["answers"]
    opts = common.names("main")
    return {i: [A[common.text_hash(common.item_text(r))]["p"][o] for o in opts] for i, r in its.items()}


def band(v, k):
    """v: K region probabilities then none. Same order of checks as build.py."""
    top = max(v)
    if v.index(top) == k and top > max(v[:k]):
        return "none"
    if top >= 0.7:
        return "clear"
    s = sorted(v[:k], reverse=True)
    if s[0] + s[1] >= 0.8:
        return "split"
    if top < 0.5:
        return "nohome"
    return "lean"


def make_sample():
    its = items()
    dots = [i for i, r in its.items() if not r.get("twin_of")]
    P1 = v1_probs(its)
    K1 = common.K
    strata = {}
    for i in dots:
        v = P1[i]
        top = max(range(K1 + 1), key=lambda j: v[j])
        strata.setdefault((stream(its[i]), top), []).append(i)
    # proportional allocation, largest remainder
    tot = len(dots)
    quota = {s: N_PILOT * len(m) / tot for s, m in strata.items()}
    alloc = {s: int(q) for s, q in quota.items()}
    rest = N_PILOT - sum(alloc.values())
    for s in sorted(quota, key=lambda s: (-(quota[s] - alloc[s]), str(s)))[:rest]:
        alloc[s] += 1
    rng = random.Random(SEED)
    strat = []
    for s in sorted(strata, key=str):
        m = sorted(strata[s])
        strat += rng.sample(m, alloc[s])
    nohome = sorted(i for i in dots if band(P1[i], K1) in ("nohome", "none"))
    rep = rng.sample(sorted(strat), N_REPEAT)
    S = {"seed": SEED, "strat": sorted(strat), "nohome": nohome, "repeat": sorted(rep),
         "note": "strat: proportional stratified sample of works (dots) by stream x v1 top option; nohome: every v1 work "
                 "with no clear home or None on top; repeat: 300 of strat, asked twice for stability"}
    OUT.mkdir(exist_ok=True)
    json.dump(S, open(OUT / "sample.json", "w"), indent=0)
    u = set(strat) | set(nohome)
    print(f"strat {len(strat)}, nohome {len(nohome)}, overlap {len(set(strat) & set(nohome))}, unique {len(u)}, repeat {len(rep)}")


# ---------------------------------------------------------------- asking

def question(ver):
    ins, opts = CB.codebook(ver)
    return {"region": {"type": "choice", "instructions": ins, "criteria": dict(opts)}}


def fingerprint(ver):
    return hashlib.sha1(json.dumps(question(ver), sort_keys=True).encode()).hexdigest()[:12]


def ask(text, ver, k):
    body = json.dumps({"model": V1.MODEL, "state": {"item": text}, "questions": question(ver)}).encode()
    res = json.loads(V1.polite.get(V1.URL, agent=AGENT, data=body, method="POST", timeout=60,
                                   headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
    a = res["answers"]["region"]
    return ({"p": {o: round(float(p), 4) for o, p in a["probabilities"].items()}, "conf": a.get("confidence"),
             "model": res.get("model")}, (res.get("usage") or {}).get("input_tokens", 0))


def store_path(ver, which):
    return OUT / (f"jev-{ver}-repeat.json" if which == "repeat" else f"jev-{ver}.json")


def load_store(ver, which):
    p = store_path(ver, which)
    if p.exists():
        st = json.load(open(p))
        assert st["fingerprint"] == fingerprint(ver), f"{p.name}: codebook {ver} changed since it was asked; use a new version name"
        return st
    return {"version": ver, "fingerprint": fingerprint(ver), "model": V1.MODEL, "answers": {}}


class Budget:
    """Ledger plus reservations for calls in flight must stay under CAP_USD."""
    def __init__(self, L):
        self.L, self.inflight, self.lock, self.stopped = L, 0, threading.Lock(), False

    def reserve(self):
        with self.lock:
            if self.stopped:
                return False
            if (self.L["input_tokens"] + (self.inflight + 1) * RESERVE_TOKENS) * V1.PRICE > CAP_USD:
                self.stopped = True
                return False
            self.inflight += 1
            return True

    def settle(self, tok, pass_name):
        with self.lock:
            self.inflight -= 1
            if tok:
                self.L["input_tokens"] += tok
                self.L["calls"] += 1
                self.L["by_pass"][pass_name] = self.L["by_pass"].get(pass_name, 0) + tok


def run(ver, which):
    its = items()
    if which == "all":
        ids = list(its)
    else:
        S = json.load(open(OUT / "sample.json"))
        ids = sorted(set(S["strat"]) | set(S["nohome"])) if which == "pilot" else S["repeat"]
    st = load_store(ver, which)
    texts = [common.item_text(its[i]) for i in ids]
    todo = list(dict.fromkeys(t for t in texts if common.text_hash(t) not in st["answers"]))
    L = V1.ledger()
    pass_name = f"v2:{ver}:{which}"
    print(f"{pass_name}: {len(texts)} texts, {len(todo)} to ask; ledger {L['input_tokens']} tokens ${L['input_tokens'] * V1.PRICE:.4f}; cap ${CAP_USD}", flush=True)
    B = Budget(L)
    k, blocked = V1.key(), []
    path = store_path(ver, which)

    def one(t):
        if blocked or not B.reserve():
            return t, None
        tok = 0
        try:
            ans, tok = ask(t, ver, k)
            return t, ans
        except V1.polite.Blocked as e:
            blocked.append(str(e))
        except Exception as e:  # noqa: BLE001  (no answer: asked again next run)
            print("  error", str(e)[:120], flush=True)
        finally:
            B.settle(tok, pass_name)
        return t, None

    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        for n, (t, ans) in enumerate(ex.map(one, todo)):
            if ans:
                st["answers"][common.text_hash(t)] = ans
            if n % 250 == 0:
                with B.lock:
                    json.dump(st, open(path, "w")); V1.save_ledger(L)
                print(f"  {n}/{len(todo)} ledger ${L['input_tokens'] * V1.PRICE:.4f} {time.time() - t0:.0f} s", flush=True)
    json.dump(st, open(path, "w")); V1.save_ledger(L)
    missing = sum(1 for t in texts if common.text_hash(t) not in st["answers"])
    print(f"{pass_name} done: store {len(st['answers'])}, missing {missing}, ledger {L['input_tokens']} tokens "
          f"${L['input_tokens'] * V1.PRICE:.4f}, {time.time() - t0:.0f} s", flush=True)
    if B.stopped:
        print("BUDGET STOP: the next call would pass the cap", flush=True)
    if blocked:
        sys.exit(f"stopped: {blocked[0]}")


def test(ver):
    its = items()
    S = json.load(open(OUT / "sample.json"))
    t = common.item_text(its[S["strat"][0]])
    L = V1.ledger()
    assert (L["input_tokens"] + RESERVE_TOKENS) * V1.PRICE <= CAP_USD
    ans, tok = ask(t, ver, V1.key())
    L["input_tokens"] += tok; L["calls"] += 1
    L["by_pass"][f"v2:{ver}:test"] = L["by_pass"].get(f"v2:{ver}:test", 0) + tok
    V1.save_ledger(L)
    print("tokens", tok, "text chars", len(t)); print(json.dumps(ans, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "sample":
        make_sample()
    elif cmd == "test":
        test(sys.argv[2])
    else:
        run(sys.argv[2], sys.argv[3])
