"""Order-statistic moments from a discrete sampling frame, including tied proxies."""
from collections import defaultdict
import csv
from fractions import Fraction
from math import comb
from pathlib import Path

import numpy as np


class FiniteFrame:
    def __init__(self, targets, proxies=None):
        if not isinstance(targets, list) or not targets:
            raise ValueError("a finite frame needs a nonempty list of target values")
        exact = [Fraction(str(x)) for x in targets]
        self.origin = min(exact)
        centered = [v-self.origin for v in exact]
        self.size = len(centered)
        self.mean = sum(centered) / self.size
        self.variance = sum((v-self.mean)**2 for v in centered) / self.size
        self.values = np.asarray(centered, dtype=float)
        if not self.variance or not 0 < float(self.variance) < float("inf"):
            raise ValueError("population variance must be positive and finite for MSE ratios")
        keys = exact if proxies is None else [Fraction(str(y)) for y in proxies]
        if len(keys) != self.size:
            raise ValueError("each target requires one proxy value")
        # Sorted integer levels preserve even proxy differences smaller than absolute binary64 precision.
        levels = {key:i for i, key in enumerate(sorted(set(keys)))}
        self.levels = np.array([levels[key] for key in keys])
        self.proxy = proxies is not None
        self.bins = defaultdict(lambda: [0, Fraction(0)])
        for key, value in zip(self.levels, centered):
            self.bins[key][0] += 1
            self.bins[key][1] += value

    def analyze(self, k, probability):
        # F_j(t) = Pr[at least j of k keys fall in the first t rows].
        # Integer numerators all share denominator N**k. Mass in each tied level
        # multiplies its mean target since arrival order is independent of target.
        n = self.size
        denominator = n ** k
        previous = [0] * k
        rank_sums = [Fraction(0)] * k
        cumulative = 0
        for key in sorted(self.bins):
            count, outcome_sum = self.bins[key]
            cumulative += count
            tail = 0
            group_mean = outcome_sum / count
            for j in range(k, 0, -1):
                tail += comb(k, j) * cumulative**j * (n-cumulative)**(k-j)
                rank_sums[j-1] += (tail - previous[j-1]) * group_mean
                previous[j-1] = tail
        p = Fraction(str(probability))
        rank_means = [(1-p)*v/denominator + p*self.mean for v in rank_sums]
        between = sum((v-self.mean)**2 for v in rank_means) / k
        ratio = 1 - between / self.variance
        diagnostics = dict(frame_rows=n, distinct_ranking_levels=len(self.bins),
                           pair_tie_probability=sum(v[0]**2 for v in self.bins.values())/n**2,
                           centered_rank_means=[float(x) for x in rank_means])
        return ratio, diagnostics


def read_paired(spec, base_dir):
    path = Path(base_dir) / spec["csv"]
    with path.open(newline="", encoding="utf-8") as file:
        rows = csv.DictReader(file)
        fields = rows.fieldnames or []
        target, proxy = spec["target"], spec["proxy"]
        if target not in fields or proxy not in fields:
            raise ValueError("CSV requires the configured target and proxy columns")
        targets, proxies = [], []
        for i, row in enumerate(rows, 2):
            try:
                targets.append(Fraction(row[target]))
                proxies.append(Fraction(row[proxy]))
            except (TypeError, ValueError, ZeroDivisionError):
                raise ValueError(f"invalid numeric target or proxy on CSV line {i}") from None
    return FiniteFrame(targets, proxies)
