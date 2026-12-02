"""Exact small-frame experiment, intentionally independent of the vectorized simulator."""
import csv
import itertools
import pathlib
import sys
from fractions import Fraction as F

population = (1, 1, 4)
groups = list(itertools.product(population, repeat=2))
mu = F(sum(population), len(population))
srs_mse = sum((F(x) - mu) ** 2 for x in population) / (2 * len(population))
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["shuffle_p", "groups_per_measure", "bias_exact", "rss_mse", "srs_mse", "ratio"])
for shuffle in (F(0), F(1, 2), F(1)):
    total_bias = total_mse = F(0)
    for a, b in itertools.product(groups, repeat=2):
        for a_order, b_order in itertools.product([0, 1], repeat=2):
            # Swapping occurs with probability p/2 under a uniform permutation.
            pa = shuffle / 2 if a_order else 1 - shuffle / 2
            pb = shuffle / 2 if b_order else 1 - shuffle / 2
            error = F(sorted(a)[a_order] + sorted(b)[1-b_order], 2) - mu
            weight = pa * pb / len(groups) ** 2
            total_bias += weight * error
            total_mse += weight * error ** 2
    out.writerow([shuffle, "1 independent", total_bias, total_mse, srs_mse, total_mse/srs_mse])
assert total_bias == 0 and total_mse == srs_mse
