"""Log-odds with a flat prior and its z-score (Monroe et al. 2008 style), numpy- and umap-free so the tests can load it.
build_map.py uses it for each region's and cluster's distinctive phrases; atlas-v3/build.py has its own informative-prior
version (log_odds_z) for the cell labels."""
import math


def log_odds(cin, nin, cout, nout, a=0.5):
    """z-score of the log-odds ratio of a phrase inside a group (cin of nin items) against outside (cout of nout)."""
    l1 = math.log((cin + a) / (nin - cin + a)); l2 = math.log((cout + a) / (nout - cout + a))
    var = 1 / (cin + a) + 1 / (nin - cin + a) + 1 / (cout + a) + 1 / (nout - cout + a)
    return (l1 - l2) / math.sqrt(var)
