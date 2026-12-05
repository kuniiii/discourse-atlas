"""The quarter-balanced cap sample, shared by build_corpus.py (which items are fitted) and build_currents.py (each
consensus run's arXiv draw).

A stream larger than `cap` is cut to exactly `cap` items, spread over its quarters in proportion to their size (largest
remainder). Each quarter's draw is seeded with f"{seed}|{quarter}", so the same seed always gives the same set.
"""
import random


def quarter_sample(ids_by_quarter, cap, seed):
    """ids_by_quarter: {quarter: [ids]}. Returns a sorted list of at most `cap` ids (all ids when there are no more
    than `cap`). Quarters with equal remainders keep the order of ids_by_quarter (the callers' item order)."""
    total = sum(len(v) for v in ids_by_quarter.values())
    if total <= cap:
        return sorted(i for v in ids_by_quarter.values() for i in v)
    raw = {q: cap * len(v) / total for q, v in ids_by_quarter.items()}
    alloc = {q: int(a) for q, a in raw.items()}
    for q in sorted(ids_by_quarter, key=lambda q: -(raw[q] - alloc[q]))[:cap - sum(alloc.values())]:
        alloc[q] += 1
    out = set()
    for q in sorted(ids_by_quarter):
        out |= set(random.Random(f"{seed}|{q}").sample(sorted(ids_by_quarter[q]), alloc[q]))
    return sorted(out)
