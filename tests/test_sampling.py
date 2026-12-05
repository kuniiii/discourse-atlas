"""sampling.quarter_sample: the cap sample both build_corpus.py and build_currents.py draw."""
import math, random

from sampling import quarter_sample


def byq(sizes):
    return {q: [f"{q}-{i:03d}" for i in range(n)] for q, n in sizes.items()}


def test_small_stream_is_taken_whole():
    ids = byq({"2025-Q1": 3, "2025-Q2": 2})
    assert quarter_sample(ids, 10, "s") == sorted(i for v in ids.values() for i in v)


def test_total_is_cap_and_each_quarter_gets_floor_or_ceil():
    rnd = random.Random(7)
    for trial in range(50):
        sizes = {f"202{5 + q // 4}-Q{q % 4 + 1}": rnd.randint(1, 400) for q in range(rnd.randint(2, 8))}
        total = sum(sizes.values())
        cap = rnd.randint(1, total)
        ids = byq(sizes)
        got = quarter_sample(ids, cap, f"t{trial}")
        assert len(got) == min(cap, total) and len(set(got)) == len(got)
        if total > cap:
            for q, n in sizes.items():
                share = cap * n / total
                k = sum(1 for i in got if i.startswith(q + "-"))
                assert k in (math.floor(share), math.ceil(share)), (q, k, share)


def test_same_seed_same_set_other_seed_other_set():
    ids = byq({"2025-Q1": 200, "2025-Q2": 300, "2025-Q3": 100})
    assert quarter_sample(ids, 150, "run3") == quarter_sample(ids, 150, "run3")
    assert quarter_sample(ids, 150, "run3") != quarter_sample(ids, 150, "run4")


def test_result_is_sorted_list():
    got = quarter_sample(byq({"2025-Q1": 50, "2025-Q2": 50}), 20, "x")
    assert isinstance(got, list) and got == sorted(got)


def test_golden_draws():
    # fixed: changing the seed strings or the allocation changes every committed corpus and currents file
    ids = {"2025-Q1": [f"a{i}" for i in range(10)], "2025-Q2": [f"b{i}" for i in range(5)]}
    assert quarter_sample(ids, 6, "s") == ["a1", "a4", "a5", "a9", "b1", "b4"]
    assert quarter_sample(ids, 6, "cap|arxiv") == ["a3", "a5", "a6", "a7", "b1", "b3"]
