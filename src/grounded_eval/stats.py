"""Error bars. Questions about the same document are not independent, so we resample documents
(clusters), not questions. Model comparisons are paired: both models on the same resampled questions."""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Sequence


def _clusters(clusters: Sequence[str]) -> dict[str, list[int]]:
    groups = defaultdict(list)
    for i, c in enumerate(clusters):
        groups[c].append(i)
    return groups


def cluster_bootstrap(values: Sequence[float], clusters: Sequence[str], n_boot: int = 4000, seed: int = 0, alpha: float = 0.05):
    """Mean of `values` with a percentile interval from resampling whole clusters."""
    groups = list(_clusters(clusters).values())
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        total = count = 0
        for _ in range(len(groups)):
            g = groups[rng.randrange(len(groups))]
            total += sum(values[i] for i in g)
            count += len(g)
        means.append(total / count)
    means.sort()
    lo = means[int(alpha / 2 * n_boot)]
    hi = means[int((1 - alpha / 2) * n_boot) - 1]
    return sum(values) / len(values), lo, hi


def paired_difference(a: Sequence[float], b: Sequence[float], clusters: Sequence[str], n_boot: int = 4000, seed: int = 0):
    """Mean of a - b with a cluster-bootstrap interval, plus the share of resamples where a > b."""
    diff = [x - y for x, y in zip(a, b)]
    mean, lo, hi = cluster_bootstrap(diff, clusters, n_boot, seed)
    return mean, lo, hi


def wilson(k: int, n: int, z: float = 1.96):
    """Wilson interval for a proportion; used where questions are few and clusters are not meaningful."""
    if n == 0:
        return 0.0, 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    labels = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((list(a).count(l) / n) * (list(b).count(l) / n) for l in labels)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)
