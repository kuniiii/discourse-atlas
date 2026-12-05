"""Jev (TypeSafe) for the corpus scripts: the endpoint, model and price, the key, the paid-run guard, and the one
call-and-cache loop that jev_ai_test.py, jev_contribution.py and jev_trial.py label share.

This file is the source of truth for URL, MODEL and PRICE_PER_TOKEN (jev-compass/precompute.py imports them;
jev-compass/worker/src/index.ts keeps its own copy and names this file).

Jev steps cost money (cents per run; the price is per input token). A script that has something to ask refuses to
start unless it is given --allow-paid, and it stops before a call that would take the run past --budget-usd (default
0.50), estimated from the request size. A run with nothing left to ask needs no flag and no key: it rewrites the cache
as it was.

The key: JEV_API_KEY from the environment, or a line JEV_API_KEY=... (or TYPESAFE_API_KEY=...) in the file named by
JEV_ENV_FILE (default ~/.config/jev/env). It is read at run time and never written anywhere.
"""
import json
import os
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)

URL = "https://api.typesafe.ai/v1/systemone"
MODEL = "jev-1.14.0"
PRICE_PER_TOKEN = 0.042e-6      # USD per input token
DEFAULT_BUDGET = 0.50           # USD per run, unless --budget-usd says otherwise
FAIL_MAX = 0.05                 # a run where more than this share of calls failed exits non-zero


def key():
    k = os.environ.get("JEV_API_KEY", "").strip()
    if k:
        return k
    p = os.path.expanduser(os.environ.get("JEV_ENV_FILE") or "~/.config/jev/env")
    if os.path.exists(p):
        m = re.search(r"^\s*(?:export\s+)?(?:JEV|TYPESAFE)_API_KEY\s*=\s*[\"']?([^\"'\s]+)", open(p).read(), re.M)
        if m:
            return m.group(1)
    raise SystemExit("set JEV_API_KEY to run the Jev steps (or JEV_ENV_FILE to a file with a JEV_API_KEY= line)")


def jev_prompt_text(r):
    """The item as Jev sees it: a kind line, the title, then the first 600 characters of one-liner plus text.
    Every cached answer was asked on this exact text: change it and the cache no longer matches its inputs."""
    head = {"talks": "Conference talk title", "research": f"Research paper ({r.get('venue')})", "news": f"News item ({r['source_label']})",
            "yc": "Y Combinator company", "podcasts": f"Podcast episode ({r['source_label']})"}[r["lens"]]
    body = r.get("one_liner", "") + (". " if r.get("one_liner") else "") + (r.get("text") or "")
    return f"{head}: {r['title']}" + (f"\n{body[:600]}" if body.strip() else "")


def paid_flags(argv):
    """(allow_paid, budget_usd, argv without the two flags)."""
    rest, allow, budget = [], False, DEFAULT_BUDGET
    it = iter(argv)
    for a in it:
        if a == "--allow-paid":
            allow = True
        elif a == "--budget-usd":
            budget = float(next(it))
        elif a.startswith("--budget-usd="):
            budget = float(a.split("=", 1)[1])
        else:
            rest.append(a)
    return allow, budget, rest


def body(state, questions):
    return json.dumps({"model": MODEL, "state": state, "questions": questions}).encode()


def estimate(b):
    """Cost of one request before it is sent: bytes / 3 tokens (above the measured tokens per byte) times the price."""
    return len(b) / 3.0 * PRICE_PER_TOKEN


class Budget:
    def __init__(self, usd):
        self.usd, self.spent, self.held, self.lock, self.stop = usd, 0.0, 0.0, threading.Lock(), None

    def take(self, est):
        with self.lock:
            if self.stop:
                return False
            if self.spent + self.held + est > self.usd:
                self.stop = f"budget: stopped before a call that would pass ${self.usd:.2f} (spent ${self.spent:.4f})"
                return False
            self.held += est
            return True

    def settle(self, est, tokens):
        with self.lock:
            self.held -= est
            self.spent += tokens * PRICE_PER_TOKEN


def ask_many(todo, request, pick, cache, path, *, agent, allow_paid, budget_usd, threads=6, save_every=300,
             store=None, label="to ask"):
    """Ask Jev for every id in `todo`, caching answers in cache["answers"] and saving the cache to `path` as it goes.

    request(id) -> (state, questions); pick(id, response) -> the answer to store (KeyError or TypeError: a failed call).
    store(cache, id, answer) puts it in the cache (default: cache["answers"][id] = answer). Stops for good on
    polite.Blocked and before the budget would be passed; ids not answered are asked on a later run.
    Returns {"asked", "answered", "failed", "stop"}; the caller reports them with report().
    """
    store = store or (lambda c, i, a: c["answers"].__setitem__(i, a))
    out = {"asked": 0, "answered": 0, "failed": 0, "stop": None}
    if todo and not allow_paid:
        est = sum(estimate(body(*request(i))) for i in todo)
        raise SystemExit(f"{len(todo)} {label} need Jev answers (about ${est:.2f} at ${PRICE_PER_TOKEN * 1e6:.3f} per "
                         "million input tokens). This costs money: rerun with --allow-paid [--budget-usd USD].")
    k = key() if todo else None
    bud = Budget(budget_usd)
    blocked = []  # the first polite.Blocked message: no more calls once Jev has refused us

    def ask(i):
        if blocked:
            return i, None, 0, False
        b = body(*request(i))
        est = estimate(b)
        if not bud.take(est):
            return i, None, 0, False
        tok = 0
        try:
            res = json.loads(polite.get(URL, agent=agent, data=b, method="POST", timeout=60,
                                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
            tok = (res.get("usage") or {}).get("input_tokens", 0)
            return i, pick(i, res), tok, True
        except polite.Blocked as e:  # Jev refused us: stop asking, never retry; the answers so far are saved
            blocked.append(str(e))
            return i, None, 0, False
        except Exception:  # noqa: BLE001  (no answer: counted as failed, and the item is asked next run)
            return i, None, tok, True
        finally:
            bud.settle(est, tok)

    with ThreadPoolExecutor(threads) as ex:
        for n, (i, a, tok, sent) in enumerate(ex.map(ask, todo)):
            out["asked"] += sent
            if a:
                store(cache, i, a)
                cache["input_tokens"] += tok
                out["answered"] += 1
            elif sent:
                out["failed"] += 1
            if n % save_every == 0:
                json.dump(cache, open(path, "w"))
                print(f"  {n}/{len(todo)} tokens {cache['input_tokens']}", flush=True)
    cache["cost_usd"] = round(cache["input_tokens"] * PRICE_PER_TOKEN, 4)
    json.dump(cache, open(path, "w"))
    out["stop"] = (f"Jev refused us: {blocked[0]}" if blocked else bud.stop)
    return out


def report(stats, path):
    """Print the failed calls and the stop reason; exit non-zero when Jev refused us, the budget stopped the run, or
    more than FAIL_MAX of the calls failed."""
    if stats["asked"]:
        print(f"calls: {stats['asked']} sent, {stats['answered']} answered, {stats['failed']} failed")
    if stats["stop"]:
        sys.exit(f"stopped: {stats['stop']}\nThe answers so far are saved in {path}; the rest are asked on a later run.")
    if stats["asked"] and stats["failed"] > FAIL_MAX * stats["asked"]:
        sys.exit(f"{stats['failed']} of {stats['asked']} calls failed (over {FAIL_MAX:.0%}); the answers so far are saved "
                 f"in {path}; rerun to ask the rest")
