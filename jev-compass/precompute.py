"""The Jev compass precompute (4 Dec 2026; needs a Jev key and costs dollars, capped at CAP).

For every one of the phrase map's 3,475 phrases, taken as the query:
  pool    the nearest N phrases by meaning (N = 250 by default): cosine between phrase vectors, where a phrase's vector
          is the mean of its works' rows in the map's space (space-gemma-rich-full-coral0.3), as prep.py and
          probe_multiplayer.py do. This is the trial's recipe ("widen the free pool to the nearest 250 phrases and let
          Jev mark the neighbours"; research/jev-query/notes.md).
  jev     one call: a 3-level Score per pool phrase (unrelated / neighbouring / same topic), the exact question of the
          trial (TERM_LEVELS in research/jev-query/trial.py).
  works   the embedding's nearest works to the phrase vector (works only, no preprint twins).

  .venv/bin/python -I jev-compass/precompute.py local      (heavy: run it inside the memory cap, README)
  ... precompute.py pilot [20] --allow-paid      the first Jev calls, on a fixed sample; prints cost per call and the extrapolation
  ... precompute.py run [--pool N] --allow-paid  every phrase not yet done; refuses to start if the extrapolation passes the cap
  ... precompute.py stamp                adds the phrase key and pool hash to cached answers that lack them (once,
                                         after checking that a new pools.json has the same pool lists as the old one)
  ... precompute.py assemble             writes jev-compass/compass.json from the local pools and the Jev cache
  ... precompute.py fixed [--check]      writes worker/src/fixed.json (the worker's vocabulary and regions) from
                                         compass.json and labels/names-map.json; --check only compares (pipeline/parity.py)

Each cached answer records its phrase key and a short hash of the pool it was asked about. An answer whose key or pool
no longer matches pools.json is ignored and asked again, so a new map or phrase list cannot reuse stale answers.

Resumable: every answer is appended to work/jev-raw.jsonl as it arrives, and done phrases are skipped. The key comes
from JEV_API_KEY (or JEV_ENV_FILE) at run time and is never written anywhere (scripts/corpus/jev.py). Every call goes
through scripts/net/polite.py. Cost = input tokens x jev.PRICE_PER_TOKEN; output tokens are logged too.
"""
import collections, hashlib, json, math, os, re, shutil, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import paths  # noqa: E402  the area (areas/<name>/; --area or DAP_AREA)
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)
WORK = os.path.join(HERE, "work")
os.makedirs(WORK, exist_ok=True)
RAW = os.path.join(WORK, "jev-raw.jsonl")
POOLS = os.path.join(WORK, "pools.json")
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import jev  # noqa: E402  endpoint, model, price and key (scripts/corpus/jev.py), and the polite limiter

AGENT = "discourse-atlas/0.5 (+https://github.com/kuniiii/discourse-atlas) (jev compass precompute)"
URL, MODEL, PRICE = jev.URL, jev.MODEL, jev.PRICE_PER_TOKEN
CAP = 4.90          # the precompute's share of the $5.00 task cap; $0.10 is left for the worker's tests
THREADS = 6         # polite's jev bucket allows 6 in flight
TERM_LEVELS = ["Unrelated to the query, or only shares a word with it",
               "A neighbouring topic: not what the query asks for, but useful to someone exploring it",
               "The same topic as the query, or a part of it"]
N_WORKS = 12        # nearest works stored per phrase
N_WORK_PH = 3       # nearest phrases stored per work


def phrases():
    return [p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]
            if p["keep"] and p["type"] in ("topic", "product", "method") and p["df"] >= 5]


# ---------------------------------------------------------------- local, free
def local():
    import numpy as np
    W = os.path.join(ROOT, "corpus", "work")
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    ids = json.load(open(os.path.join(W, "space-gemma-rich-full-coral0.3.ids.json")))
    row = {i: n for n, i in enumerate(ids)}
    S = np.load(os.path.join(W, "space-gemma-rich-full-coral0.3.npy"))[[row[r["id"]] for r in items]].astype(np.float32)
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    idx = {r["id"]: n for n, r in enumerate(items)}
    work = np.array([not r.get("twin_of") for r in items])
    PH = phrases()
    pv = np.zeros((len(PH), S.shape[1]), dtype=np.float32)
    for k, p in enumerate(PH):
        rows = [idx[i] for i in p["ids"] if i in idx and work[idx[i]]]
        pv[k] = S[rows].mean(0) if rows else 0
    pv /= np.maximum(np.linalg.norm(pv, axis=1, keepdims=True), 1e-9)
    sim = pv @ pv.T
    np.fill_diagonal(sim, -9)
    near = np.argsort(-sim, axis=1)[:, :250]
    wrows = np.where(work)[0]
    Sw = S[wrows]
    pw = pv @ Sw.T                                   # 3,475 x 16,057
    nw = np.argsort(-pw, axis=1)[:, :N_WORKS]
    wp = np.argsort(-pw.T, axis=1)[:, :N_WORK_PH]    # each work's nearest phrases
    M = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "corpus", "map.json")))["items"]}
    # each region's and cluster's nearest phrases: to the centroid of its works
    grp = {}
    for kind in ("region", "cluster"):
        by = collections.defaultdict(list)
        for n in wrows:
            by[M[items[n]["id"]][kind]].append(n)
        grp[kind] = {}
        for g, rows in by.items():
            c = S[rows].mean(0)
            c /= np.linalg.norm(c)
            grp[kind][str(g)] = [int(k) for k in np.argsort(-(pv @ c))[:5]]
    out = {"made": time.strftime("%Y-%m-%d %H:%M"), "keys": [p["key"] for p in PH],
           "pool": [[int(k) for k in r] for r in near],
           "pool_cos": [[round(float(sim[i, k]), 3) for k in r] for i, r in enumerate(near)],
           "works": [[items[wrows[j]]["id"] for j in r] for r in nw],
           "work_phrases": {items[wrows[j]]["id"]: [int(k) for k in wp[j]] for j in range(len(wrows))},
           "groups": grp}
    json.dump(out, open(POOLS, "w"))
    print("pools", len(PH), "x 250; works", len(wrows), "->", POOLS)


# ---------------------------------------------------------------- Jev
def pool_hash(P, k, n):
    """Short hash of the first n pool phrases (by key) asked for phrase k: ties a cached answer to its question."""
    keys = [P["keys"][c] for c in P["pool"][k][:n]]
    return hashlib.sha1(json.dumps([P["keys"][k], keys]).encode()).hexdigest()[:12]


def raw_rows():
    if os.path.exists(RAW):
        for l in open(RAW):
            try:
                yield json.loads(l)
            except ValueError:
                continue  # a half-written last line after a kill


def done(P):
    """Cached answers that still match pools.json: same phrase key, same pool. Others are left out (asked again)."""
    out, stale = {}, 0
    for r in raw_rows():
        k = r["k"]
        if k < len(P["keys"]) and r.get("key") == P["keys"][k] and r.get("ph") == pool_hash(P, k, r["n"]):
            out[k] = r
        else:
            stale += 1
    if stale:
        print(f"note: {stale} cached answers do not match pools.json (other phrase or pool, or no hash: see stamp)")
    return out


def stamp(P):
    """Add key and pool hash to rows without them, in place (the old file is kept as jev-raw.before-stamp.jsonl)."""
    rows = list(raw_rows())
    todo = [r for r in rows if "ph" not in r]
    if not todo:
        print("every cached answer has a pool hash already"); return
    shutil.copy2(RAW, RAW[:-6] + ".before-stamp.jsonl")
    for r in todo:
        r["key"], r["ph"] = P["keys"][r["k"]], pool_hash(P, r["k"], r["n"])
    with open(RAW + ".tmp", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.replace(RAW + ".tmp", RAW)
    print(f"stamped {len(todo)} of {len(rows)} cached answers with the pools.json made {P['made']}")


def spent(D):
    return sum(r["tok"] for r in D.values()) * PRICE


def body(PH, P, k, n):
    q = PH[k]["display"]
    qs = {f"t{i}": {"type": "score", "instructions": f"How does the term \"{PH[c]['display']}\" relate to what `query` is looking for?",
                    "criteria": TERM_LEVELS} for i, c in enumerate(P["pool"][k][:n])}
    return json.dumps({"model": MODEL, "state": {"query": q}, "questions": qs}).encode()


class Runner:
    def __init__(self, PH, P, n, cap):
        self.polite, self.PH, self.P, self.n, self.cap = jev.polite, PH, P, n, cap
        self.K = jev.key()
        self.lock = threading.Lock()
        self.D = done(P)
        self.reserved = 0.0
        self.stop = None
        self.f = open(RAW, "a")

    def one(self, k):
        b = body(self.PH, self.P, k, self.n)
        est = len(b) / 3.0 * PRICE   # the trial's estimate (bytes / 3), above the measured tokens
        with self.lock:
            if self.stop:
                return
            if spent(self.D) + self.reserved + est > self.cap:
                self.stop = f"budget: stopping before phrase {k} (spent ${spent(self.D):.4f}, in flight ${self.reserved:.4f}, cap ${self.cap})"
                return
            self.reserved += est
        t0 = time.time()
        try:
            res = json.loads(self.polite.get(URL, agent=AGENT, data=b, method="POST", timeout=90,
                                             headers={"Authorization": f"Bearer {self.K}", "Content-Type": "application/json"}))
        except self.polite.Blocked as e:
            with self.lock:
                self.stop = f"Jev refused: {e}"
                self.reserved -= est
            return
        except Exception as e:  # noqa: BLE001
            with self.lock:
                self.reserved -= est
            print("error", k, str(e)[:200], flush=True)
            return
        ms = round((time.time() - t0) * 1000)
        u = res.get("usage") or {}
        A = res.get("answers") or {}
        p = []
        for i in range(min(self.n, len(self.P["pool"][k]))):
            a = A.get(f"t{i}") or {}
            pr = a.get("probabilities")
            p.append([round(pr.get(str(L), 0) * 1000) for L in range(3)] if pr else None)
        rec = {"k": k, "key": self.P["keys"][k], "ph": pool_hash(self.P, k, len(p)), "n": len(p), "p": p, "tok": u.get("input_tokens") or 0, "out": u.get("output_tokens") or 0,
               "ms": ms, "model": res.get("model"), "bytes": len(b), "t": time.strftime("%Y-%m-%d %H:%M:%S")}
        with self.lock:
            self.reserved -= est
            self.D[k] = rec
            self.f.write(json.dumps(rec) + "\n")
            self.f.flush()
            nd = len(self.D)
            if nd % 50 == 0:
                print(f"{nd} done, ${spent(self.D):.4f}", flush=True)

    def go(self, ks):
        ks = [k for k in ks if k not in self.D]
        with ThreadPoolExecutor(THREADS) as ex:
            list(ex.map(self.one, ks))
        self.f.close()
        return self.stop


def report(D, label):
    rs = list(D.values())
    tok = sum(r["tok"] for r in rs)
    ms = sorted(r["ms"] for r in rs)
    per = {}
    for r in rs:
        per.setdefault(r["n"], []).append(r["tok"])
    print(f"{label}: {len(rs)} calls, {tok} input tokens, {sum(r['out'] for r in rs)} output tokens, ${tok * PRICE:.4f}; "
          f"ms p50 {ms[len(ms) // 2]} max {ms[-1]}; tokens per call by pool size: "
          + ", ".join(f"{n}: {sum(v) / len(v):.0f}" for n, v in sorted(per.items())))
    return per


def pilot_sample(PH, m):
    keys = {p["key"]: k for k, p in enumerate(PH)}
    pick = [keys[x] for x in ("multiplayer agents", "vibe coding", "coding agents") if x in keys]
    step = len(PH) / (m - len(pick))
    pick += [int(i * step) for i in range(m - len(pick))]
    return list(dict.fromkeys(pick))[:m]


def extrapolate(PH, P, D, n):
    """Cost of the rest at pool size n, from the measured tokens per request byte."""
    rs = list(D.values())
    tpb = sum(r["tok"] for r in rs) / sum(r["bytes"] for r in rs)
    rest = [k for k in range(len(PH)) if k not in D]
    est = sum(len(body(PH, P, k, n)) for k in rest) * tpb * PRICE
    return spent(D), est, len(rest), tpb


FIXED = os.path.join(HERE, "worker", "src", "fixed.json")


def fixed(check=False):
    """The worker's fixed lists: every compass phrase as shown (sorted), and each region's name and line (by id)."""
    if not os.path.exists(os.path.join(HERE, "compass.json")):   # the compass is an optional plug-in; its built files are not shipped
        print("jev-compass/compass.json is not here (the compass files are not shipped): "
              + ("nothing to compare" if check else "run `precompute.py assemble` first"))
        return 0 if check else 1
    C = json.load(open(os.path.join(HERE, "compass.json")))
    names = json.load(open(os.path.join(LABELS, "names-map.json")))["regions"]
    out = json.dumps({"regions": {v["name"]: v["line"] for _, v in sorted(names.items(), key=lambda x: int(x[0]))},
                      "vocab": sorted(p[1] for p in C["phrases"])})
    now = open(FIXED).read() if os.path.exists(FIXED) else ""
    if check:
        if now != out:
            a, b = json.loads(now or "{}"), json.loads(out)
            print("fixed.json differs from what compass.json and names-map.json give:",
                  {k: (len(a.get(k) or []), len(b[k])) for k in b if a.get(k) != b[k]})
            return 1
        print("fixed.json matches compass.json and names-map.json")
        return 0
    open(FIXED, "w").write(out)
    print("wrote", FIXED)
    return 0


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "local":
        return local()
    if cmd == "fixed":
        sys.exit(fixed(check="--check" in sys.argv))
    PH = phrases()
    P = json.load(open(POOLS))
    assert P["keys"] == [p["key"] for p in PH], "pools.json is stale: run local again"
    if cmd in ("pilot", "run") and "--allow-paid" not in sys.argv:
        sys.exit(f"`{cmd}` calls Jev and costs money (cap ${CAP}): rerun with --allow-paid")
    if cmd == "pilot":
        m = int(sys.argv[2]) if len(sys.argv) > 2 else 20
        stop = Runner(PH, P, 250, cap=0.25).go(pilot_sample(PH, m))
        D = done(P)
        report(D, "pilot")
        for n in (250, 200, 150):
            s, e, nr, tpb = extrapolate(PH, P, D, n)
            print(f"pool {n}: spent ${s:.4f} + rest {nr} phrases ${e:.4f} = ${s + e:.4f} (tokens per byte {tpb:.3f})")
        if stop:
            print(stop)
    elif cmd == "run":
        n = int(sys.argv[sys.argv.index("--pool") + 1]) if "--pool" in sys.argv else 250
        D = done(P)
        s, e, nr, _ = extrapolate(PH, P, D, n)
        print(f"pool {n}: spent ${s:.4f}, rest {nr} phrases about ${e:.4f}, total about ${s + e:.4f}, cap ${CAP}")
        if s + e > CAP:
            sys.exit("refusing to start: the extrapolation passes the cap; pass a smaller --pool")
        stop = Runner(PH, P, n, cap=CAP).go(range(len(PH)))
        report(done(P), "all")
        if stop:
            print(stop)
    elif cmd == "stamp":
        stamp(P)
    elif cmd == "assemble":
        assemble(PH, P, allow_missing="--allow-missing" in sys.argv)
    else:
        print(__doc__)


# ---------------------------------------------------------------- compass.json
B64 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"   # phrase ids as two characters (64 x 64 = 4,096)
LEVEL = ("0123456789", "ABCDEFGHIJ", "abcdefghij")                    # unrelated / neighbouring / same, by weight decile


def enc_id(k):
    return B64[k // 64] + B64[k % 64]


def assemble(PH, P, allow_missing=False):
    D = done(P)
    missing = len(PH) - len(D)
    if missing and not allow_missing:
        sys.exit(f"refusing to assemble: {missing} of {len(PH)} phrases have no matching Jev answer; run `run` "
                 "(costs money) or pass --allow-missing to ship them without a compass ring")
    W = os.path.join(ROOT, "corpus", "work")
    names = json.load(open(os.path.join(LABELS, "names-map.json")))
    items = {}
    for l in open(os.path.join(ROOT, "corpus", "items.jsonl")):
        r = json.loads(l)
        if not r.get("twin_of"):
            items[r["id"]] = r
    M = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "corpus", "map.json")))["items"]}
    pool, lev = [], []
    stats = collections.Counter()
    for k in range(len(PH)):
        r = D.get(k)
        if not r:
            pool.append("")
            lev.append("")
            stats["missing"] += 1
            continue
        ids, ls = [], []
        for i, pr in enumerate(r["p"]):
            ids.append(enc_id(P["pool"][k][i]))
            if not pr:
                ls.append("-")
                stats["no_answer"] += 1
                continue
            un, ne, same = pr
            if same >= 500:      # inner ring: same topic; weight = p(same)
                L, w = 2, same
            elif un >= 500:      # hidden: unrelated; weight = p(unrelated)
                L, w = 0, un
            else:                # middle ring: the rest; weight = p(not unrelated)
                L, w = 1, ne + same
            stats[("hidden", "middle", "inner")[L]] += 1
            ls.append(LEVEL[L][min(9, w // 100)])
        pool.append("".join(ids))
        lev.append("".join(ls))
    wid = sorted({w for ws in P["works"] for w in ws} | set(P["work_phrases"]), key=lambda i: (i[0], int(re.sub(r"\D", "", i) or 0)))
    wix = {w: n for n, w in enumerate(wid)}
    lens_code = {"research": "r", "talks": "t", "news": "n", "yc": "y", "podcasts": "p"}
    srcs = collections.Counter(items[w].get("venue") or items[w].get("source_label") or "" for w in wid)
    src_list = [s for s, _ in srcs.most_common()]
    six = {s: n for n, s in enumerate(src_list)}
    works = []
    for w in wid:
        r = items[w]
        t = r["title"] if len(r["title"]) <= 90 else r["title"][:89].rstrip() + "\u2026"
        works.append([w, t, lens_code[r["lens"]], six[r.get("venue") or r.get("source_label") or ""], (r.get("month") or r.get("date") or "")[:7],
                      M[w]["region"], M[w]["cluster"], "".join(enc_id(k) for k in P["work_phrases"].get(w, []))])
    out = {
        "v": 2, "made": time.strftime("%Y-%m-%d %H:%M"), "model": MODEL,
        "about": "Jev compass. For each phrase of the phrase map taken as the query: the nearest 250 phrases by meaning "
                 "(the pool, nearest first), each scored by Jev 1.14.0 (TypeSafe) as same topic, neighbouring or unrelated. "
                 "Inner ring = same topic (p >= 0.5), hidden = unrelated (p >= 0.5), middle ring = the rest. "
                 "A model's reading, not a fact. near = the embedding's nearest works.",
        "fields": {"phrases": "[key, display, works]",
                   "pool": "per phrase: 250 phrase ids, 2 characters each in the alphabet B64, nearest by meaning first",
                   "lev": "per phrase: one character per pool entry: 0-9 hidden (unrelated), A-J middle, a-j inner; the digit or letter's place = weight decile; - = no answer",
                   "near": "the embedding's nearest works per phrase, as indexes into works",
                   "works": "[id, title, lens r/t/n/y/p, source index, month, region, cluster, nearest phrases as 2-character ids]"},
        "B64": B64,
        "phrases": [[p["key"], p["display"], p["df"]] for p in PH],
        "pool": pool, "lev": lev,
        "near": [[wix[w] for w in ws] for ws in P["works"]],
        "sources": src_list,
        "works": works,
        "regions": {k: [v["name"], P["groups"]["region"].get(k, [])] for k, v in names["regions"].items()},
        "clusters": {k: [v["name"], P["groups"]["cluster"].get(k, [])] for k, v in names["clusters"].items()},
        "cost": {"calls": len(D), "input_tokens": sum(r["tok"] for r in D.values()), "output_tokens": sum(r["out"] for r in D.values()),
                 "usd": round(spent(D), 4), "price_per_m_input": round(PRICE * 1e6, 6)},
    }
    path = os.path.join(HERE, "compass.json")
    json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
    print("compass.json", os.path.getsize(path), "bytes;", dict(stats), "works", len(works))


if __name__ == "__main__":
    main()
