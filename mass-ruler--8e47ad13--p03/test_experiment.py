import csv
import gzip
import unittest
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import os

import numpy as np
from scipy.stats import wasserstein_distance
from experiment import choice, distances, exact_case, histograms, simulate, summarize

EVIDENCE = Path(os.environ.get("MASS_RULER_DATA", Path(__file__).parent/"evidence"))


class DistanceTests(unittest.TestCase):
    def test_scipy_oracle_including_duplicate_values_and_empty_bins(self):
        rng = np.random.default_rng(580)
        grid = np.arange(25)
        for unused in range(100):
            p, q = rng.multinomial(12, np.full(25, .04), size=2)
            w, tv = distances(p, q)
            self.assertAlmostEqual(w / 12, wasserstein_distance(grid, grid, p, q))
            self.assertAlmostEqual(tv / 24, 1 - np.minimum(p, q).sum()/12)

    def test_irregular_grid_external_check(self):
        # Repeating bins over integer gaps gives the same CDF integral on either support.
        grid = np.array([0, 1, 9, 25])
        a, b = np.array([2, 0, 3, 1]), np.array([0, 4, 0, 2])
        p, q = np.zeros((2, 26), dtype=int)
        p[grid], q[grid] = a, b
        expected = wasserstein_distance(grid, grid, a, b)
        self.assertAlmostEqual(distances(p, q)[0] / 6, expected)

    def test_permutation_and_rescaling(self):
        # Reference at 0, S at 1, C at 3. Swapping labels 1 and 3 reverses W1.
        p, s, c = np.eye(4, dtype=int)[[0, 1, 3]]
        for bins, rank in [([0,1,2,3],"S"), ([0,3,2,1],"C")]:
            ws, ts = distances(p[bins],s[bins])
            wc, tc = distances(p[bins],c[bins])
            self.assertEqual((choice(wc-ws), choice(tc-ts)), (rank,"tie"))
        self.assertAlmostEqual(wasserstein_distance([0], [7]), 7*distances(p,s)[0])

    def test_boundaries_and_endpoints(self):
        for d, pred in [(8,"C"), (16,"tie"), (32,"S")]:
            self.assertEqual(exact_case(4,1,d,Fraction(1,16))["W1"],pred)
        self.assertEqual(exact_case(4,1,16,Fraction(1,4))["TV"],"tie")
        for e in (Fraction(0),Fraction(1)):
            vectors = histograms(4,6,4,e)
            self.assertEqual(len(set(int(h.sum()) for h in vectors)),1)
            exact_case(4,6,4,e)

    def test_paired_monte_carlo(self):
        trial = simulate(4,1,32,Fraction(1,16),1,80,31)
        self.assertEqual(set(trial[2]), {0,1})
        self.assertEqual(summarize(trial[0],"tie")["matches"], "")
        for a,b in zip(trial, simulate(4,1,32,Fraction(1,16),1,80,31)):
            np.testing.assert_array_equal(a,b)

    def test_aggregate_raw_trials(self):
        accumulated = defaultdict(lambda: defaultdict(int))
        with gzip.open(EVIDENCE/"trials.csv.gz","rt") as stream:
            for r in csv.DictReader(stream):
                for metric in ("W1","TV"):
                    key = (r["distance"], r["fraction"], r["n"], metric)
                    bins = accumulated[key]
                    bins[choice(int(r[metric+"_margin_num"]))] += 1
                    bins["miss"] += int(r["remote"]) == 0
        with (EVIDENCE/"summary.csv").open() as stream:
            summaries = list(csv.DictReader(stream))
        self.assertEqual(len(summaries),84)
        self.assertEqual(len(accumulated),84)
        for r in summaries:
            bins = accumulated[(r["distance"], r["fraction"], r["n"], r["metric"])]
            for k in ("S","C","tie"):
                self.assertEqual(bins[k],int(r[k]))
            self.assertEqual(bins["miss"],int(r["remote_misses"]))
            self.assertEqual(int(r["reps"]),sum(bins[k] for k in ("S","C","tie")))
            self.assertEqual(r["matches"], "" if r["population"] == "tie" else r[r["population"]])


if __name__ == "__main__":
    unittest.main()
