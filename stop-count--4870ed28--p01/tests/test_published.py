"""Check delivered cost controls against rational binomial oracles."""
import csv
import gzip
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
from math import comb, isclose
from pathlib import Path
import unittest

DATA = Path(__file__).resolve().parents[1] / 'data'


@lru_cache(maxsize=None)
def fixed_masses(n, p):
    return [comb(n,k) * p**k * (1-p)**(n-k) for k in range(n+1)]


def key(row):
    return row['design'], int(row['r']), int(row['cap'] or 0), F(row['p'])


class PublishedControls(unittest.TestCase):
    def test_every_matched_design(self):
        with (DATA/'matched.csv').open() as f:
            summaries = list(csv.DictReader(f))
        states = defaultdict(list)
        with gzip.open(DATA/'matched-states.csv.gz','rt') as f:
            for row in csv.DictReader(f):
                states[key(row)].append(row)
        self.assertEqual(len(summaries), 54)
        self.assertEqual(len(states), 54)
        self.assertEqual(sum(map(len,states.values())), 1194)
        for item in summaries:
            design,r,cap,p = condition = key(item)
            with self.subTest(condition=condition):
                # Survival-sum identity, independent of summing terminal costs.
                mean = (F(r)/p if design=='inverse' else
                        sum(sum(fixed_masses(t,p)[:r]) for t in range(cap)))
                self.assertTrue(isclose(float(item['mean_trials']),float(mean),rel_tol=2e-13))
                lower = int(mean)
                prob_up = mean-lower
                self.assertEqual(int(item['n_low']), lower)
                self.assertEqual(int(item['n_high']), lower+bool(prob_up))
                self.assertAlmostEqual(float(item['prob_high']),float(prob_up),places=12)
                risk = p*(1-p)*((1-prob_up)/lower+prob_up/(lower+1))
                self.assertAlmostEqual(float(item['mse_proportion']),float(risk),places=13)
                exact_coverage = F(0)
                for row in states[condition]:
                    n,k = int(row['t']),int(row['k'])
                    self.assertIn(n, {lower,lower+bool(prob_up)})
                    masses = fixed_masses(n,p)
                    w = prob_up if n>lower else 1-prob_up
                    self.assertTrue(isclose(float(row['mixed_mass']),float(w*masses[k]),
                                            rel_tol=2e-11,abs_tol=1e-15))
                    covers = min(sum(masses[:k+1]),sum(masses[k:])) >= F(1,40)
                    self.assertEqual(int(row['fixed_cp_covers']),covers)
                    exact_coverage += w*masses[k]*covers
                self.assertAlmostEqual(float(item['cover_fixed_cp']),float(exact_coverage),places=12)
