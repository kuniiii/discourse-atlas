"""fix_stranded.strand and recount on synthetic arrays."""
import numpy as np

from fix_stranded import recount, strand


def unit(v):
    v = np.asarray(v, dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def world(n=40, seed=0):
    """Two text topics, each laid out in its own region of the map; the caller strands work 0 (topic A) in region 1."""
    rng = np.random.default_rng(seed)
    topic = np.array([0] * (n // 2) + [1] * (n - n // 2))
    S = unit(np.eye(8)[topic] * 5 + rng.normal(0, 0.1, (n, 8)))
    X = np.where(topic[:, None] == 0, [0.2, 0.2], [0.8, 0.8]) + rng.normal(0, 0.01, (n, 2))
    R = topic.copy(); C = topic.copy()
    ids = [f"w{i}" for i in range(n)]
    return S, X, R, C, ids


def run(S, X, R, C, ids, twin=None, twin_of=None, **kw):
    n = len(ids)
    twin = np.zeros(n, bool) if twin is None else twin
    twin_of = np.full(n, -1) if twin_of is None else twin_of
    return strand(S, X, R, C, twin, twin_of, ids, {0: 0, 1: 1}, **kw)


def test_a_far_work_moves_to_its_text_neighbours():
    S, X, R, C, ids = world()
    X[0], R[0], C[0] = [0.8, 0.8], 1, 1          # topic A by text, placed among topic B
    r = run(S, X, R, C, ids, k=5)
    assert r["stranded"].tolist() == [True] + [False] * (len(ids) - 1)
    assert (r["R"][0], r["C"][0]) == (0, 0)
    assert np.hypot(*(r["X"][0] - [0.2, 0.2])) < 0.02


def test_a_work_with_enough_same_region_neighbours_stays():
    S, X, R, C, ids = world()
    X[0] = [0.8, 0.8]                              # far from its neighbours, but they share its region
    r = run(S, X, R, C, ids, k=5)
    assert not r["stranded"][0]


def test_twins_are_never_neighbours_and_move_with_their_paper():
    S, X, R, C, ids = world()
    X[0], R[0], C[0] = [0.8, 0.8], 1, 1
    S[1] = S[0]; X[1], R[1], C[1] = X[0], 1, 1      # work 1: the preprint of work 0, on top of it
    twin = np.zeros(len(ids), bool); twin[1] = True
    twin_of = np.full(len(ids), -1); twin_of[1] = 0
    r = run(S, X, R, C, ids, twin=twin, twin_of=twin_of, k=5)
    assert 1 not in r["NN"].ravel()
    assert r["stranded"][0] and not r["stranded"][1]
    assert np.array_equal(r["X"][1], r["X"][0]) and r["C"][1] == r["C"][0]


def test_the_offset_is_fixed_by_id():
    S, X, R, C, ids = world()
    X[0], R[0], C[0] = [0.8, 0.8], 1, 1
    a, b = run(S, X, R, C, ids, k=5), run(S, X.copy(), R.copy(), C.copy(), ids, k=5)
    assert np.array_equal(a["X"], b["X"])
    ids2 = ["other"] + ids[1:]
    assert not np.array_equal(run(S, X, R, C, ids2, k=5)["X"][0], a["X"][0])


def test_a_map_smaller_than_k_does_not_crash():
    S, X, R, C, ids = world(n=6)
    r = run(S, X, R, C, ids)                       # K is 15
    assert r["NN"].shape == (6, 5)


def test_an_emptied_group_keeps_its_centre():
    clusters = [{"level": "cluster", "id": 0, "x": 0.1, "y": 0.1}, {"level": "cluster", "id": 1, "x": 0.9, "y": 0.9}]
    X = np.array([[0.2, 0.2], [0.3, 0.3]])
    C = np.array([0, 0]); R = np.array([0, 0])
    emptied = recount(clusters, X, R, C, np.zeros(2, bool), np.ones(2, bool), np.array(["a", "b"]), np.array(["p", "p"]))
    assert emptied == [("cluster", 1)]
    assert clusters[1]["n"] == 0 and (clusters[1]["x"], clusters[1]["y"]) == (0.9, 0.9)
    assert (clusters[0]["x"], clusters[0]["y"]) == (0.25, 0.25) and clusters[0]["n"] == 2
