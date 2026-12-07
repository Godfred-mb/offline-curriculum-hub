"""Statistics for the ladder and the null plan (tested against textbook values in tests/test_stats.py):
exact McNemar, Holm, strand-stratified paired bootstrap, equivalence by two one-sided tests (90% interval),
Cohen's kappa and Krippendorff's alpha (nominal, ordinal, interval)."""
from collections import defaultdict
from math import comb

import numpy as np


def mcnemar_exact(a, b):
    """Two-sided exact McNemar p for paired binary outcomes a (main) and b (rung). Returns (b01, b10, p)."""
    a, b = np.asarray(a, int), np.asarray(b, int)
    n10 = int(((a == 1) & (b == 0)).sum())   # main right, rung wrong
    n01 = int(((a == 0) & (b == 1)).sum())
    n = n10 + n01
    if n == 0:
        return n01, n10, 1.0
    k = min(n10, n01)
    p = 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return n01, n10, min(1.0, p)


def holm(pvals):
    """Holm (1979) step-down adjusted p-values, same order as input."""
    p = np.asarray(pvals, float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * p[idx])
        adj[idx] = min(1.0, running)
    return adj


def paired_bootstrap(a, b, strata, n_boot=2000, seed=0, level=0.95):
    """Mean of (a - b) with a percentile interval; resamples items within strata (the replicate unit)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    diff = a - b
    groups = defaultdict(list)
    for i, s in enumerate(strata):
        groups[s].append(i)
    idx = [np.asarray(v) for v in groups.values()]
    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot)
    for k in range(n_boot):
        pick = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in idx])
        boots[k] = diff[pick].mean()
    lo, hi = np.percentile(boots, [(1 - level) / 2 * 100, (1 + level) / 2 * 100])
    return float(diff.mean()), float(lo), float(hi)


def tost(a, b, strata, margin, n_boot=2000, seed=0):
    """Equivalence if the 90% bootstrap interval of the paired difference lies inside +/- margin."""
    d, lo, hi = paired_bootstrap(a, b, strata, n_boot, seed, level=0.90)
    return {"diff": d, "lo90": lo, "hi90": hi, "equivalent": bool(lo > -margin and hi < margin)}


def cohen_kappa(x, y):
    x, y = list(x), list(y)
    cats = sorted(set(x) | set(y))
    n = len(x)
    po = sum(i == j for i, j in zip(x, y)) / n
    pe = sum((x.count(c) / n) * (y.count(c) / n) for c in cats)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def krippendorff_alpha(units, level="ordinal"):
    """units: list of lists of ratings for each unit (missing values simply absent).
    Values must be numeric for ordinal and interval. Follows Krippendorff (2011), coincidence-matrix method."""
    units = [[v for v in u if v is not None] for u in units]
    units = [u for u in units if len(u) >= 2]
    values = sorted({v for u in units for v in u})
    ix = {v: i for i, v in enumerate(values)}
    K = len(values)
    o = np.zeros((K, K))
    for u in units:
        m = len(u)
        for i in range(m):
            for j in range(m):
                if i != j:
                    o[ix[u[i]], ix[u[j]]] += 1.0 / (m - 1)
    nc = o.sum(axis=1)
    n = nc.sum()

    def delta(c, k):
        if level == "nominal":
            return 0.0 if c == k else 1.0
        if level == "interval":
            return (values[c] - values[k]) ** 2
        lo, hi = min(c, k), max(c, k)                      # ordinal
        return (nc[lo:hi + 1].sum() - (nc[c] + nc[k]) / 2.0) ** 2

    D = np.array([[delta(c, k) for k in range(K)] for c in range(K)])
    do = (o * D).sum()
    de = (np.outer(nc, nc) * D).sum() / (n - 1)
    return 1.0 if de == 0 else 1.0 - do / de
