"""Shared pieces for alternative E: the graph on the fitted items, Louvain at a resolution, placing the other items,
aligning partitions. Read-only on corpus/; used by explore.py and method.py.

The graph: each fitted item linked to its K nearest fitted items by cosine on the centred embedding (the same space
build_map.py fits UMAP on). Weights are either the cosine ("cos") or UMAP's fuzzy membership strengths ("fuzzy",
locally scaled, the graph UMAP itself starts from). Louvain (networkx) on that graph, at modularity resolution gamma.
"""
import numpy as np
import scipy.sparse as sp

K = 30            # neighbours in the graph, as UMAP's n_neighbors in build_map.py
K_PLACE = 15      # fitted neighbours that place an item outside the fit
MIN_GROUP = 15    # fitted items: a smaller Louvain community is merged into the group it links to most


def knn_rows(E, Q, k, exclude_self_offset=None, chunk=1000):
    """For every row of Q, the k nearest rows of E by cosine (E, Q normalised). Returns idx, sim (nearest first).
    exclude_self_offset: if Q is E itself, pass 0 so a row never finds itself."""
    n = Q.shape[0]
    idx = np.zeros((n, k), dtype=np.int32)
    sim = np.zeros((n, k), dtype=np.float32)
    for a in range(0, n, chunk):
        S = Q[a:a + chunk] @ E.T
        if exclude_self_offset is not None:
            S[np.arange(S.shape[0]), np.arange(a, a + S.shape[0]) + exclude_self_offset] = -9
        nn = np.argpartition(-S, k, axis=1)[:, :k]
        v = np.take_along_axis(S, nn, 1)
        o = np.argsort(-v, axis=1)
        idx[a:a + chunk], sim[a:a + chunk] = np.take_along_axis(nn, o, 1), np.take_along_axis(v, o, 1)
    return idx, sim


def build_graph(Ef, weights="cos", k=K, seed=0):
    """Symmetric weighted kNN graph over the fitted rows (Ef = their normalised vectors)."""
    idx, sim = knn_rows(Ef, Ef, k, exclude_self_offset=0)
    n = Ef.shape[0]
    if weights == "cos":
        G = sp.csr_matrix((sim.ravel().astype(np.float64), (np.repeat(np.arange(n), k), idx.ravel())), shape=(n, n))
        G = G.maximum(G.T)
    elif weights == "fuzzy":
        from umap.umap_ import fuzzy_simplicial_set
        ki = np.hstack([np.arange(n)[:, None], idx]).astype(np.int64)
        kd = np.hstack([np.zeros((n, 1), np.float32), 1 - sim]).astype(np.float32)
        G, _, _ = fuzzy_simplicial_set(np.zeros((n, 1)), k + 1, np.random.RandomState(seed), "cosine",
                                       knn_indices=ki, knn_dists=kd)
        G = G.tocsr()
    else:
        raise ValueError(weights)
    G.eliminate_zeros()
    return G


def louvain(G, gamma, seed):
    """Louvain (networkx) at resolution gamma; labels 0..k-1, largest group first. Tiny communities merged."""
    import networkx as nx
    g = nx.from_scipy_sparse_array(G)
    comms = nx.community.louvain_communities(g, weight="weight", resolution=gamma, seed=seed, threshold=1e-7)
    lab = np.zeros(G.shape[0], dtype=np.int64)
    for c, members in enumerate(comms):
        lab[list(members)] = c
    return tidy(lab, G)


def tidy(lab, G, min_size=MIN_GROUP):
    """Merge communities under min_size into the community they share most edge weight with; relabel by size."""
    lab = lab.copy()
    while True:
        sizes = np.bincount(lab)
        small = [c for c in np.where((sizes > 0) & (sizes < min_size))[0]]
        if not small or (sizes > 0).sum() <= 1:
            break
        c = small[int(np.argmin(sizes[small]))]
        rows = np.where(lab == c)[0]
        sub = G[rows]
        tw = np.bincount(lab[sub.indices], weights=sub.data, minlength=lab.max() + 1)
        tw[c] = 0
        if tw.sum() == 0:                                  # isolated: join the largest group
            tw = sizes.astype(float); tw[c] = 0
        lab[rows] = int(np.argmax(tw))
    u, inv = np.unique(lab, return_inverse=True)
    order = np.argsort(-np.bincount(inv), kind="stable")
    remap = np.empty_like(order); remap[order] = np.arange(len(order))
    return remap[inv]


class Placer:
    """Each row's K_PLACE + 1 nearest fitted rows by cosine, computed once per fit and reused for every partition."""

    def __init__(self, E, fit_rows, twin, k=K_PLACE):
        self.n, self.fit_rows, self.twin = E.shape[0], np.asarray(fit_rows), np.asarray(twin)
        self.idx, sim = knn_rows(E[fit_rows], E, k + 1)
        self.pos = np.full(self.n, -1)
        self.pos[fit_rows] = np.arange(len(fit_rows))
        self.w = np.clip(sim, 0, None).astype(np.float64)
        self.w[self.idx == self.pos[:, None]] = 0.0          # a fitted row does not vote for itself here

    def soft(self, lab_fit):
        """n x k memberships: the cosine-weighted share of the row's nearest fitted rows' groups; a fitted row adds
        its own group with as much weight as all its neighbours together. Rows sum to 1."""
        kg = int(lab_fit.max()) + 1
        M = np.zeros((self.n, kg))
        for j in range(self.idx.shape[1]):
            np.add.at(M, (np.arange(self.n), lab_fit[self.idx[:, j]]), self.w[:, j])
        has = self.pos >= 0
        M[np.where(has)[0], lab_fit[self.pos[has]]] += M[has].sum(1)
        M /= M.sum(1, keepdims=True)
        t = np.where(self.twin >= 0)[0]
        M[t] = M[self.twin[t]]                                # a preprint sits with its venue paper
        return M

    def hard(self, lab_fit):
        """Hard labels: a fitted row keeps its group, another row its neighbours' weighted majority, a preprint its
        venue paper's group."""
        M = self.soft(lab_fit)
        lab = M.argmax(1)
        lab[self.fit_rows] = lab_fit
        t = np.where(self.twin >= 0)[0]
        lab[t] = lab[self.twin[t]]
        return lab, M


def jaccard_best(la, lb):
    """For each group of la, the best Jaccard with any group of lb (top-1 member sets). la, lb aligned arrays."""
    ka, kb = la.max() + 1, lb.max() + 1
    C = np.zeros((ka, kb))
    np.add.at(C, (la, lb), 1)
    na, nb = C.sum(1), C.sum(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        J = np.nan_to_num(C / (na[:, None] + nb[None, :] - C))
    return J.max(1), J


def align(ref, other, k_ref):
    """Hungarian alignment of other's groups to ref's groups on overlap (aligned arrays). Returns a map
    other_group -> ref_group or -1, and the Jaccard of each matched pair."""
    from scipy.optimize import linear_sum_assignment
    kb = other.max() + 1
    C = np.zeros((k_ref, kb))
    np.add.at(C, (ref, other), 1)
    na, nb = C.sum(1), C.sum(0)
    r, c = linear_sum_assignment(-C)
    m = np.full(kb, -1)
    jac = np.zeros(kb)
    for i, j in zip(r, c):
        if C[i, j] > 0:
            m[j] = i
            jac[j] = C[i, j] / (na[i] + nb[j] - C[i, j])
    return m, jac
